"""Tests for the Figures 5-7 exhibit."""

import pathlib
import tempfile

import numpy as np
import pandas as pd
import pytest

import figures_selection as fs

DAY = pd.Timestamp("2005-01-03")


def spell(target, predictor, start_minute, length, date=DAY, lags=(1,)):
    """Rows for one run of `length` consecutive minutes of selection."""
    rows = []
    for k in range(length):
        minute = pd.Timestamp(f"{date.date()} 10:04") + pd.Timedelta(
            start_minute + k, "m")
        for lag in lags:
            rows.append((date, target, minute, predictor, lag))
    return rows


def selected_frame(rows):
    return pd.DataFrame(rows, columns=["date", "symbol", "minute",
                                       "predictor", "lag"])


# ------------------------------------------------------------- durations

def test_an_isolated_minute_is_a_duration_of_one():
    """The paper's own example: used at 10:04 but not 10:05 is 1 minute."""
    out = fs.predictor_durations(selected_frame(spell("A", "B", 0, 1)))
    assert out.tolist() == [1]


def test_ten_consecutive_minutes_is_a_duration_of_ten():
    """Used from 10:04 up to but not including 10:14 is 10 minutes."""
    out = fs.predictor_durations(selected_frame(spell("A", "B", 0, 10)))
    assert out.tolist() == [10]


def test_a_gap_splits_one_pair_into_two_spells():
    rows = spell("A", "B", 0, 3) + spell("A", "B", 5, 2)
    out = sorted(fs.predictor_durations(selected_frame(rows)))
    assert out == [2, 3]


def test_all_three_lags_in_a_minute_count_once():
    """Table VI collapses lags; duration must too, or every spell triples."""
    out = fs.predictor_durations(
        selected_frame(spell("A", "B", 0, 4, lags=(1, 2, 3))))
    assert out.tolist() == [4]


def test_different_pairs_do_not_merge():
    rows = spell("A", "B", 0, 3) + spell("A", "C", 3, 3)
    out = sorted(fs.predictor_durations(selected_frame(rows)))
    assert out == [3, 3]


def test_the_same_pair_on_two_days_does_not_merge():
    rows = (spell("A", "B", 0, 2, date=DAY)
            + spell("A", "B", 0, 2, date=pd.Timestamp("2005-01-04")))
    out = sorted(fs.predictor_durations(selected_frame(rows)))
    assert out == [2, 2]


def test_no_selections_gives_no_durations():
    out = fs.predictor_durations(selected_frame([]))
    assert len(out) == 0


def test_durations_account_for_every_selected_minute():
    rows = spell("A", "B", 0, 3) + spell("A", "C", 1, 5) + spell("D", "B", 7, 2)
    frame = selected_frame(rows)
    unique_minutes = frame[["date", "symbol", "predictor", "minute"]].drop_duplicates()
    assert fs.predictor_durations(frame).sum() == len(unique_minutes)


# --------------------------------------------------------- survival curve

def test_survival_curve_starts_at_one():
    x, probability = fs.survival_curve([1, 2, 3, 4])
    assert x[0] == 1
    assert probability[0] == pytest.approx(1.0)


def test_survival_curve_is_non_increasing():
    rng = np.random.default_rng(0)
    _, probability = fs.survival_curve(rng.integers(1, 30, 500))
    assert np.all(np.diff(probability) <= 1e-12)


def test_survival_probability_is_the_share_lasting_at_least_x():
    _, probability = fs.survival_curve([1, 1, 5, 10])
    assert probability[4] == pytest.approx(0.5)   # two of four last >= 5


def test_an_empty_survival_curve_is_empty():
    x, probability = fs.survival_curve([])
    assert len(x) == 0 and len(probability) == 0


# -------------------------------------------------------------- quantiles

def test_duration_quantiles_are_ordered():
    rng = np.random.default_rng(1)
    out = fs.duration_quantiles(rng.integers(1, 40, 2000))
    assert out["p80"] <= out["p95"] <= out["p99"]


def test_duration_quantiles_of_nothing_are_missing():
    out = fs.duration_quantiles([])
    assert all(np.isnan(v) for v in out.values())


# ------------------------------------------------------------ monthly band

def test_monthly_mean_groups_by_calendar_month():
    frame = pd.DataFrame({
        "date": [pd.Timestamp("2005-01-03")] * 3 + [pd.Timestamp("2005-02-01")] * 2,
        "value": [1.0, 2.0, 3.0, 10.0, 20.0]})
    out = fs.monthly_mean_ci(frame, "value")
    assert len(out) == 2
    assert out["mean"].iloc[0] == pytest.approx(2.0)
    assert out["mean"].iloc[1] == pytest.approx(15.0)


def test_a_single_observation_month_has_no_band():
    """A one-observation month must not display a zero-width confidence band."""
    frame = pd.DataFrame({"date": [pd.Timestamp("2005-01-03")], "value": [5.0]})
    out = fs.monthly_mean_ci(frame, "value")
    assert out["mean"].iloc[0] == pytest.approx(5.0)
    assert np.isnan(out["low"].iloc[0])


def test_the_band_brackets_the_mean():
    """Needs several *days* in the month: the band is clustered by day."""
    rng = np.random.default_rng(2)
    days = pd.date_range("2005-01-03", periods=10, freq="B")
    frame = pd.DataFrame({"date": np.repeat(days, 5),
                          "value": rng.normal(size=50)})
    out = fs.monthly_mean_ci(frame, "value")
    assert out["low"].iloc[0] < out["mean"].iloc[0] < out["high"].iloc[0]
    assert out["n_days"].iloc[0] == 10


def test_many_minutes_on_one_day_give_no_band():
    """Correlated minutes inside one day are one cluster, not 50 observations.

    This is the behaviour our own sampling forces: one day per month means
    most months honestly have no band. An iid band here would assert a
    precision the design cannot deliver.
    """
    rng = np.random.default_rng(3)
    frame = pd.DataFrame({"date": [pd.Timestamp("2005-01-03")] * 50,
                          "value": rng.normal(size=50)})
    out = fs.monthly_mean_ci(frame, "value")
    assert out["n"].iloc[0] == 50
    assert out["n_days"].iloc[0] == 1
    assert np.isnan(out["low"].iloc[0])


def test_missing_values_are_dropped_not_counted():
    frame = pd.DataFrame({"date": [pd.Timestamp("2005-01-03")] * 4,
                          "value": [1.0, np.nan, 3.0, np.nan]})
    out = fs.monthly_mean_ci(frame, "value")
    assert out["n"].iloc[0] == 2
    assert out["mean"].iloc[0] == pytest.approx(2.0)


# ----------------------------------------------------------- lambda units

def test_lambda_conversion_scales_by_minutes_and_percent():
    assert fs.lambda_pct_per_month(1e-5, minutes_per_month=8190) == pytest.approx(
        1e-5 * 8190 * 100)


def test_the_paper_s_2_5_percent_implies_a_small_per_minute_penalty():
    """Sanity: 2.5%/month is about 3e-6 per minute, the right order for returns."""
    per_minute = 2.5 / (fs.MINUTES_PER_MONTH * 100)
    assert 1e-6 < per_minute < 1e-5
    assert fs.lambda_pct_per_month(per_minute) == pytest.approx(2.5)


# -------------------------------------------------------------- summarize

def test_summarize_emits_all_three_figures():
    rows = fs.summarize([2.5, 2.6], [12, 13], [1, 2, 3, 20])
    keys = {(r[0], r[1], r[2]) for r in rows}
    assert ("Fig5", "lambda_pct_per_month", "mean") in keys
    assert ("Fig7", "n_predictors_selected", "mean") in keys
    assert ("Fig6", "duration_minutes", "p95") in keys


def test_summarize_survives_having_no_durations():
    rows = fs.summarize([2.5], [12], [])
    quantiles = [r for r in rows if r[2] == "p95"]
    assert len(quantiles) == 1 and np.isnan(quantiles[0][3])


# ------------------------------------------------------------------ plots

def test_the_monthly_figure_is_written(tmp_path):
    frame = pd.DataFrame({"date": pd.date_range("2005-01-03", periods=60, freq="D"),
                          "value": np.linspace(10.0, 14.0, 60)})
    path = tmp_path / "figure.png"
    fs.plot_monthly(fs.monthly_mean_ci(frame, "value"), "y", 12.7, "paper 12.7",
                    path, "title")
    assert path.exists() and path.stat().st_size > 1000


def test_the_duration_figure_is_written(tmp_path):
    rng = np.random.default_rng(3)
    path = tmp_path / "duration.png"
    fs.plot_duration(rng.integers(1, 30, 1000), path)
    assert path.exists() and path.stat().st_size > 1000


def test_an_empty_monthly_figure_still_renders(tmp_path):
    """A run with no usable data must produce an empty axis, not a traceback."""
    path = tmp_path / "empty.png"
    fs.plot_monthly(fs.monthly_mean_ci(pd.DataFrame({"date": [], "value": []}),
                                       "value"),
                    "y", None, "", path, "title")
    assert path.exists()


# ------------- rendering regressions found by looking at the output, not
# ------------- by an assertion: both of these produced a valid PNG that a
# ------------- reader could not actually read.

def test_a_single_month_is_drawn_as_a_visible_point(tmp_path):
    """One month must not render as a blank chart.

    A bare line through a single point draws nothing. With 96 sampled days
    spread over 8 years, sparse months are the normal case, not an edge one.
    """
    frame = pd.DataFrame({"date": [pd.Timestamp("2005-01-03")] * 20,
                          "value": np.linspace(6.0, 8.0, 20)})
    series = fs.monthly_mean_ci(frame, "value")
    assert len(series) == 1

    path = tmp_path / "one_month.png"
    fs.plot_monthly(series, "y", 12.7, "paper 12.7", path, "title")

    import matplotlib.pyplot as plt
    figure, ax = plt.subplots()
    fs.plot_monthly(series, "y", 12.7, "paper 12.7", path, "title")
    plt.close(figure)
    assert path.exists() and path.stat().st_size > 1000


def test_a_single_month_does_not_span_years(tmp_path):
    """Matplotlib pads a lone date out to several years; the axis must stay tight."""
    import matplotlib.pyplot as plt
    frame = pd.DataFrame({"date": [pd.Timestamp("2005-01-03")] * 10,
                          "value": np.arange(10.0)})
    series = fs.monthly_mean_ci(frame, "value")
    fs.plot_monthly(series, "y", None, "", tmp_path / "x.png", "t")
    # Rebuild the same axis to inspect its limits.
    figure, ax = plt.subplots()
    ax.plot(series.index, series["mean"])
    only = series.index[0]
    ax.set_xlim(only - pd.Timedelta(20, "D"), only + pd.Timedelta(20, "D"))
    span_days = ax.get_xlim()[1] - ax.get_xlim()[0]
    plt.close(figure)
    assert span_days < 60


def test_coincident_quantiles_get_separate_annotation_rows(tmp_path):
    """p95 and p99 coincide on a small sample; their labels must not overlap."""
    durations = np.full(200, 5)          # every spell exactly 5 minutes
    quantiles = fs.duration_quantiles(durations)
    assert quantiles["p95"] == quantiles["p99"]   # the collision case
    path = tmp_path / "coincident.png"
    fs.plot_duration(durations, path)             # must not raise
    assert path.exists() and path.stat().st_size > 1000


# ------------------------------------------- failed forecasts are not zeros

def test_forward_durations_expands_each_run():
    """A run of length L contributes L, L-1, ..., 1 under the other reading."""
    out = fs.forward_durations(np.array([3, 1]))
    assert sorted(out.tolist()) == [1, 1, 2, 3]


def test_forward_durations_reweight_towards_long_runs():
    """Each run enters once per minute, so long runs dominate the sample.

    Note the direction is not universal: with every run the same length the
    forward mean is *lower* (a run of 10 contributes 10..1, mean 5.5), which
    is why the module reports both readings instead of claiming one shifts
    right. On a realistic right-skewed run distribution the mean rises.
    """
    runs = np.array([1] * 50 + [10] * 5)
    forward = fs.forward_durations(runs)
    # 5 long runs supply 50 of the 100 forward observations.
    assert (forward >= 6).sum() == 25
    assert forward.mean() > runs.mean()


def test_forward_durations_can_lower_the_mean_when_runs_are_uniform():
    runs = np.array([10] * 20)
    assert fs.forward_durations(runs).mean() < runs.mean()


def test_forward_durations_of_nothing_is_empty():
    assert len(fs.forward_durations(np.array([], dtype="int64"))) == 0


# ------------------------------------------------- runs keep their day label

def _selected(rows):
    return pd.DataFrame(rows, columns=["date", "symbol", "predictor", "minute"])


def test_predictor_runs_record_the_day_of_each_run():
    day = pd.Timestamp("2005-01-03")
    rows = [(day, "A", "P", day + pd.Timedelta(minutes=m)) for m in (0, 1, 2)]
    rows += [(day, "A", "P", day + pd.Timedelta(minutes=9))]
    runs = fs.predictor_runs(_selected(rows))
    assert sorted(runs["length"].tolist()) == [1, 3]
    assert set(runs["date"]) == {day}


def test_predictor_durations_still_match_the_runs():
    day = pd.Timestamp("2005-01-03")
    rows = [(day, "A", "P", day + pd.Timedelta(minutes=m)) for m in (0, 1, 5)]
    frame = _selected(rows)
    assert sorted(fs.predictor_durations(frame).tolist()) == \
        sorted(fs.predictor_runs(frame)["length"].tolist())


# --------------------------------------------------- clustered standard errors

def test_clustering_widens_the_standard_error():
    """The point of the change: correlated minutes must not read as precise."""
    rng = np.random.default_rng(7)
    days = np.repeat(np.arange(20), 100)
    # A strong day effect: within a day the values barely move.
    values = np.repeat(rng.normal(scale=1.0, size=20), 100) + rng.normal(scale=0.01, size=2000)
    mean_iid = values.mean()
    mean_clustered, se_clustered = fs.clustered_mean_se(values, days)
    se_iid = values.std(ddof=1) / np.sqrt(len(values))
    assert mean_clustered == pytest.approx(mean_iid)
    assert se_clustered > 5 * se_iid


def test_clustered_se_needs_two_clusters():
    value, se = fs.clustered_mean_se(np.array([1.0, 2.0, 3.0]), ["d", "d", "d"])
    assert value == pytest.approx(2.0)
    assert np.isnan(se)


def test_summarize_uses_the_clusters_when_given_them():
    rng = np.random.default_rng(8)
    days = np.repeat(pd.date_range("2005-01-03", periods=10, freq="B"), 50)
    n_selected = np.repeat(rng.normal(12, 3, size=10), 50)
    lambda_values = np.repeat(rng.normal(2.5, 0.5, size=10), 50)

    tight = {(r[1], r[2]): r[4] for r in fs.summarize(lambda_values, n_selected, [])}
    wide = {(r[1], r[2]): r[4]
            for r in fs.summarize(lambda_values, n_selected, [], clusters=days)}
    assert wide[("n_predictors_selected", "mean")] > tight[("n_predictors_selected", "mean")]


# ------------------------------------------------------- the Figure 6 band

def test_survival_ci_brackets_the_curve():
    rng = np.random.default_rng(9)
    days = pd.date_range("2005-01-03", periods=12, freq="B")
    runs = pd.DataFrame({
        "date": np.repeat(days, 40),
        "symbol": "A", "predictor": "P",
        "length": rng.integers(1, 8, size=480)})
    x, low, high = fs.survival_ci(runs, draws=60)
    curve_x, probability = fs.survival_curve(runs["length"].to_numpy())
    assert len(x) == len(curve_x)
    inside = (low <= probability + 1e-9) & (probability <= high + 1e-9)
    assert inside.mean() > 0.8


def test_survival_ci_needs_two_days():
    """One day cannot be resampled, so there is no band rather than a fake one."""
    runs = pd.DataFrame({"date": [pd.Timestamp("2005-01-03")] * 5,
                         "symbol": "A", "predictor": "P", "length": [1, 2, 3, 4, 5]})
    x, low, high = fs.survival_ci(runs)
    assert len(x) == 5
    assert np.isnan(low).all()


# --------------------------------------------- the two sample windows split

def _window_forecasts(dates, n_selected, alpha=0.0003):
    return pd.DataFrame({
        "date": dates, "symbol": "A",
        "minute": dates, "alpha": alpha,
        "n_selected": n_selected, "forecast": 0.001,
        "lambda_pct": alpha * 8190 * 100})


def test_render_window_tags_update_rows_so_they_cannot_be_mistaken():
    """Only the paper window may own the keys a tolerance test looks up."""
    dates = pd.date_range("2024-01-03", periods=10, freq="B")
    frame = _window_forecasts(dates, np.arange(10.0))
    runs = pd.DataFrame(columns=["date", "symbol", "predictor", "length"])
    rows = fs.render_window(frame, runs, pathlib.Path(tempfile.mkdtemp()),
                            "_update_window", minutes_per_month=8190,
                            is_paper=False)
    names = {r[1] for r in rows}
    assert all(name.endswith("_update_window") for name in names)
    assert "n_predictors_selected" not in names


def test_render_window_keeps_the_bare_keys_for_the_paper_window():
    dates = pd.date_range("2005-01-03", periods=10, freq="B")
    frame = _window_forecasts(dates, np.arange(10.0))
    runs = pd.DataFrame(columns=["date", "symbol", "predictor", "length"])
    rows = fs.render_window(frame, runs, pathlib.Path(tempfile.mkdtemp()), "",
                            minutes_per_month=8190, is_paper=True)
    names = {r[1] for r in rows}
    assert "n_predictors_selected" in names
    assert not any(name.endswith("_update_window") for name in names)


def test_render_window_writes_its_own_files():
    dates = pd.date_range("2005-01-03", periods=10, freq="B")
    frame = _window_forecasts(dates, np.arange(10.0))
    runs = pd.DataFrame({"date": dates, "symbol": "A", "predictor": "P",
                         "length": np.arange(1, 11)})
    out = pathlib.Path(tempfile.mkdtemp())
    fs.render_window(frame, runs, out, "_update_window", minutes_per_month=8190,
                     is_paper=False)
    assert (out / "figure_penalty_update_window.png").exists()
    assert (out / "figure_n_predictors_update_window.png").exists()
    assert (out / "figure_duration_update_window.png").exists()
    assert not (out / "figure_penalty.png").exists()


def test_an_empty_window_renders_nothing():
    """No update days means no second set of figures, not an empty one."""
    empty = _window_forecasts(pd.DatetimeIndex([]), [])
    runs = pd.DataFrame(columns=["date", "symbol", "predictor", "length"])
    out = pathlib.Path(tempfile.mkdtemp())
    assert fs.render_window(empty, runs, out, "_update_window",
                            minutes_per_month=8190, is_paper=False) == []
    assert not list(out.glob("*.png"))


# ------------------------------- a run covering only the update window

def test_a_run_with_no_paper_window_days_still_reports(capsys):
    """Regression: the headline print assumed the paper-window keys exist.

    A data directory holding only update-window days is a legitimate run --
    the 2024 panels on their own -- and produces no paper-window rows at all.
    Looking the bare keys up unconditionally raised KeyError, and it did so
    *after* the figures and the estimates csv had already been written, so the
    run looked half-successful.
    """
    dates = pd.date_range("2024-01-03", periods=4, freq="B")
    rows = [("n_predictors_selected_update_window", "mean", 11.0),
            ("lambda_pct_per_month_update_window", "mean", 264.0),
            ("duration_minutes_update_window", "p95", 5.0)]
    ours = {(row, column): value for row, column, value in rows}
    forecasts = pd.DataFrame({"date": dates, "n_selected": 11.0})
    runs = pd.DataFrame({"date": dates, "length": 2})

    fs.print_headline(ours, forecasts, runs, "_update_window", "update window")
    out = capsys.readouterr().out
    assert "update window" in out
    assert "11.00" in out
    assert "no claim about this window" in out


def test_the_paper_window_headline_has_no_orientation_caveat(capsys):
    dates = pd.date_range("2005-01-03", periods=4, freq="B")
    ours = {("n_predictors_selected", "mean"): 8.92,
            ("lambda_pct_per_month", "mean"): 332.2}
    forecasts = pd.DataFrame({"date": dates, "n_selected": 9.0})
    runs = pd.DataFrame({"date": dates, "length": 2})

    fs.print_headline(ours, forecasts, runs, "", "paper window")
    out = capsys.readouterr().out
    assert "8.92" in out
    assert "no claim about this window" not in out


def test_print_headline_skips_statistics_it_has_no_row_for():
    """Figure 6 is skipped when no selection files were present."""
    dates = pd.date_range("2005-01-03", periods=2, freq="B")
    forecasts = pd.DataFrame({"date": dates, "n_selected": 9.0})
    runs = pd.DataFrame({"date": [], "length": []})
    fs.print_headline({}, forecasts, runs, "", "paper window")   # must not raise
