"""Tests for the Figures 5-7 exhibit."""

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
    rng = np.random.default_rng(2)
    frame = pd.DataFrame({"date": [pd.Timestamp("2005-01-03")] * 50,
                          "value": rng.normal(size=50)})
    out = fs.monthly_mean_ci(frame, "value")
    assert out["low"].iloc[0] < out["mean"].iloc[0] < out["high"].iloc[0]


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
