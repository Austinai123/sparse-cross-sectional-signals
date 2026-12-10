"""
Unit tests for `table_news.py`, on made-up events and LASSO output.
"""

import numpy as np
import pandas as pd
import pytest
import statsmodels.api as sm

from table_news import (
    FINE,
    bucket_dummies,
    build_panel,
    day_panel,
    estimate_all,
    events_in_window,
    latex_table,
    news_panel_path,
    lasso_paths,
    overlap_report,
    regress,
    replication_rows,
    selection_counts,
    update_estimates,
)

DAY = pd.Timestamp("2010-06-01")


def minute(clock, day=DAY):
    return pd.Timestamp(f"{day.date()} {clock}")


def forecasts_for(targets, minutes):
    """Every target forecast in every minute."""
    return pd.DataFrame([{"date": m.normalize(), "symbol": s, "minute": m}
                         for m in minutes for s in targets])


def selected_rows(rows):
    """(target, minute, predictor, lag) tuples -> a selected frame."""
    columns = ["date", "symbol", "minute", "predictor", "lag", "coef"]
    return pd.DataFrame([(m.normalize(), s, m, p, lag, 0.1) for s, m, p, lag in rows],
                        columns=columns)


def event(symbol, clock, kind="unscheduled", accession="e1", day=DAY):
    return pd.DataFrame([{"permno": 1, "symbol": symbol, "date": day,
                          "event_minute": minute(clock, day), "accepted_et": minute(clock, day),
                          "accession": accession, "cik": "1", "items": "8.01", "kind": kind}])


def test_counts_distinct_targets_and_skips_own_lags():
    m = minute("11:00")
    sel = selected_rows([
        ("AAA", m, "NEWS", 1), ("AAA", m, "NEWS", 2),  # two lags, one forecast
        ("BBB", m, "NEWS", 1),
        ("NEWS", m, "NEWS", 1),                          # own lag: not counted
    ])
    assert selection_counts(sel).loc[(m, "NEWS")] == 2


def test_scaled_to_250_targets_and_event_stock_leaves_denominator():
    minutes = [minute("11:00")]
    targets = ["NEWS"] + [f"T{i}" for i in range(50)]   # 51 targets incl. the event stock
    fc = forecasts_for(targets, minutes)
    sel = selected_rows([(f"T{i}", minutes[0], "NEWS", 1) for i in range(10)])
    out = day_panel(event("NEWS", "11:00"), fc, sel)
    row = out[out["h"] == 0].iloc[0]
    assert row["targets"] == 50              # the event stock's own forecast left out
    assert row["selections"] == 10
    assert row["y"] == pytest.approx(250 * 10 / 50)


def test_minutes_without_forecasts_are_dropped():
    # Forecasts only from 10:04; an event at 10:10 has no rows before 10:04.
    minutes = pd.date_range(minute("10:04"), minute("10:40"), freq="1min")
    out = day_panel(event("NEWS", "10:10"), forecasts_for(["A", "B"], minutes),
                    selected_rows([]))
    assert out["h"].min() == -6 and out["h"].max() == 30


def _planted(effect=2.0, n_events=40, seed=0):
    """Events over several years; before unscheduled news (-10 <= h < 0), each of
    50 targets selects the event stock with a higher probability."""
    rng = np.random.default_rng(seed)
    base, boost = 0.02, effect / 250
    rows = []
    for i in range(n_events):
        day = pd.Timestamp(f"{2005 + i % 8}-06-01")
        kind = "unscheduled" if i % 2 else "scheduled"
        ev_minute = minute("12:00", day)
        for h in range(-30, 31):
            p = base + (boost if (kind == "unscheduled" and -10 <= h < 0) else 0)
            sel = int(rng.binomial(50, p))
            rows.append({"accession": f"e{i}", "permno": i, "symbol": f"N{i}", "kind": kind,
                         "narrow": kind == "unscheduled" and i % 4 == 1,
                         "on_cycle": kind == "scheduled" and i % 4 == 0,
                         "date": day, "year": day.year, "h": h, "selections": sel,
                         "targets": 50, "y": 250 * sel / 50})
    return pd.DataFrame(rows)


def test_regression_recovers_a_planted_rise_before_unscheduled_news():
    results = estimate_all(_planted(effect=2.0, n_events=400))
    coef, se = results[("unscheduled", "fine")][0]["-10<=h<0"]
    assert coef == pytest.approx(2.0, abs=4 * se)
    assert coef > 4 * se
    sched, sched_se = results[("scheduled", "fine")][0]["-10<=h<0"]
    assert abs(sched) < 4 * sched_se


def test_replication_claim_holds_on_planted_data_and_rows_match_contract():
    rows = replication_rows(estimate_all(_planted(effect=2.0, n_events=400)))
    keys = {(t, r, c) for t, r, c, _, _ in rows}
    assert keys == {("VII", "unscheduled_pre10", "coef"), ("VII", "scheduled_pre10", "coef")}
    est = {r: e for _, r, _, e, _ in rows}
    assert est["unscheduled_pre10"] > 0 and est["unscheduled_pre10"] > est["scheduled_pre10"]


def test_one_year_falls_back_to_robust_errors():
    panel = _planted(n_events=40)
    one_year = panel[panel["year"] == 2005]
    _, info = regress(one_year, FINE)
    assert "robust" in info["errors"]


def test_update_estimates_keeps_other_tables_rows(tmp_path):
    path = tmp_path / "replication_estimates.csv"
    update_estimates(path, [("I", "r2", "mean", 1.0, 0.1)])
    update_estimates(path, [("VII", "unscheduled_pre10", "coef", 0.2, 0.1)])
    update_estimates(path, [("VII", "unscheduled_pre10", "coef", 0.3, 0.1)])  # replaces
    out = pd.read_csv(path).set_index(["table", "row", "column"])
    assert out.loc[("I", "r2", "mean"), "estimate"] == 1.0
    assert out.loc[("VII", "unscheduled_pre10", "coef"), "estimate"] == 0.3
    assert len(out) == 2


def test_build_panel_reads_lasso_files_and_reports_missing_days(tmp_path):
    m = minute("11:00")
    fc = forecasts_for(["A", "B"], [m])
    sel = selected_rows([("A", m, "NEWS", 1)])
    fc_path, sel_path = lasso_paths(DAY, tmp_path)
    fc.to_parquet(fc_path)
    sel.to_parquet(sel_path)
    other_day = pd.Timestamp("2010-06-02")
    events = pd.concat([event("NEWS", "11:00"),
                        event("NEWS", "11:00", accession="e2", day=other_day)])
    panel, used, missing = build_panel(events, tmp_path)
    assert used == [DAY] and missing == [other_day]
    assert panel.loc[panel["h"] == 0, "selections"].tolist() == [1]


def test_h_counts_forecasts_of_minute_t_plus_h():
    # The driver labels a forecast by the minute it forecasts. A selection in
    # the forecast *of* the filing minute is h = 0; of the next minute, h = +1.
    minutes = pd.date_range(minute("11:50"), minute("12:10"), freq="1min")
    fc = forecasts_for(["A", "B"], minutes)
    sel = selected_rows([("A", minute("12:00"), "NEWS", 1),
                         ("A", minute("12:01"), "NEWS", 1),
                         ("B", minute("12:01"), "NEWS", 2)])
    out = day_panel(event("NEWS", "12:00"), fc, sel).set_index("h")["selections"]
    assert out[0] == 1 and out[1] == 2 and out[-1] == 0


def test_zero_selections_kept_but_minutes_without_forecasts_absent():
    # Forecasts exist 11:40-12:20 except a gap at 12:05: that minute is missing,
    # while every other minute with no selection is a real zero.
    minutes = [m for m in pd.date_range(minute("11:40"), minute("12:20"), freq="1min")
               if m != minute("12:05")]
    out = day_panel(event("NEWS", "12:00"), forecasts_for(["A"], minutes),
                    selected_rows([("A", minute("12:00"), "NEWS", 1)]))
    hs = set(out["h"])
    assert 5 not in hs                                     # no forecasts: no row
    assert set(range(-20, 21)) - {5} == hs                 # every other minute present
    zeros = out[out["h"] != 0]
    assert (zeros["selections"] == 0).all() and (zeros["y"] == 0).all()


def test_robustness_groups_are_estimated_and_kept_out_of_the_replication_keys():
    results = estimate_all(_planted(effect=2.0, n_events=400))
    assert ("unscheduled_narrow", "fine") in results
    assert ("scheduled_on_cycle", "fine") in results
    narrow, se = results[("unscheduled_narrow", "fine")][0]["-10<=h<0"]
    assert narrow == pytest.approx(2.0, abs=4 * se)        # same planted rise
    keys = {r for _, r, _, _, _ in replication_rows(results)}
    assert keys == {"unscheduled_pre10", "scheduled_pre10"}


def test_overlap_report_counts_events_on_lasso_days():
    panel = _planted(n_events=40)
    events = panel.drop_duplicates("accession")[["accession", "kind", "narrow", "on_cycle"]]
    extra = events.head(3).assign(accession=["x1", "x2", "x3"])  # not on LASSO days
    report, median_targets = overlap_report(pd.concat([events, extra]), panel)
    row = report.set_index("group").loc["Unscheduled"]
    assert row["on_lasso_days"] == 20 and row["events_in_window"] >= 20
    assert median_targets == 50


def _session_position_bias(n_events=400, seed=0):
    """Austin's check on #15: no true effect at any h, but an event's baseline
    selection rate rises with its time of day, and windows are cut at the open
    (10:04) and the close (15:59). Pooled OLS turns that into a slope in h."""
    rng = np.random.default_rng(seed)
    first, last = 0, 355                      # minutes after 10:04
    rows = []
    for i in range(n_events):
        # Half the events in the first half hour (low baseline), half in the
        # last (high baseline): the windows of both are cut, in opposite ways.
        late = i % 2 == 1
        position = int(rng.integers(last - 29, last + 1) if late
                       else rng.integers(first, first + 30))
        baseline = 0.05 if late else 0.01
        day = pd.Timestamp(f"{2005 + i % 8}-06-{1 + i % 28:02d}")
        for h in range(-30, 31):
            if not first <= position + h <= last:          # outside the session
                continue
            sel = int(rng.binomial(50, baseline))
            rows.append({"accession": f"e{i}", "permno": i, "symbol": f"N{i}",
                         "kind": "unscheduled", "narrow": False, "on_cycle": False,
                         "date": day, "year": day.year, "h": h, "selections": sel,
                         "targets": 50, "y": 250 * sel / 50})
    return pd.DataFrame(rows)


def test_event_fixed_effects_remove_bias_from_session_position():
    panel = _session_position_bias()
    # The pooled design really is biased here, so the test is not vacuous.
    X = sm.add_constant(bucket_dummies(panel["h"], FINE))
    pooled = sm.OLS(panel["y"], X).fit(cov_type="cluster",
                                       cov_kwds={"groups": panel["year"]})
    # Late and early events differ in baseline by 250 * (0.05 - 0.01) = 10
    # selections. Negative h is mostly late events, so pooled OLS reads that
    # gap as selections falling through event time, when nothing happens at
    # all; most strongly in the far buckets, whose windows are cut most often.
    gap = 10.0
    assert pooled.params["-30<=h<-20"] > 0.25 * gap
    assert pooled.params["30>=h>20"] < -0.25 * gap
    assert pooled.params["-10<=h<0"] > 0       # a spurious "rise before the news"
    # Within events the gap cancels: every coefficient is near the true zero.
    coefs, _ = regress(panel, FINE)
    for name, (coef, _) in coefs.items():
        assert abs(coef) < 0.1 * gap, name


def test_empty_buckets_are_dropped_and_reported_not_estimated():
    # Keep only h <= 4, as if every event sat at 15:55: no later minutes.
    panel = _session_position_bias(n_events=60)
    panel = panel[panel["h"] <= 4]
    coefs, info = regress(panel, FINE)
    assert set(info["empty_buckets"]) == {"20>=h>10", "30>=h>20"}
    assert "20>=h>10" not in coefs and "30>=h>20" not in coefs
    assert all(abs(coef) < 1e3 for coef, _ in coefs.values())   # no 4e11
    support = info["support"].set_index("bucket")
    assert support.loc["30>=h>20", "event_minutes"] == 0


def test_missing_forecasts_leave_the_denominator():
    m = minute("11:00")
    fc = forecasts_for(["A", "B", "C", "D"], [m]).assign(forecast=[0.1, 0.2, np.nan, np.nan])
    sel = selected_rows([("A", m, "NEWS", 1), ("C", m, "NEWS", 1)])  # C's forecast is NaN
    row = day_panel(event("NEWS", "11:00"), fc, sel).query("h == 0").iloc[0]
    assert row["targets"] == 2 and row["selections"] == 1
    assert row["y"] == pytest.approx(250 * 1 / 2)


def test_day_clustered_errors_and_cluster_counts_are_reported():
    _, info = regress(_planted(n_events=80), FINE)
    assert info["n_years"] == 8 and info["n_days"] == 8
    assert set(info["se_day"]) == set(FINE)
    assert "8 clusters" in info["errors"]


def test_one_filing_attached_to_two_stocks_is_two_events():
    # One 8-K (accession "joint") belongs to two share classes with different
    # baselines, and no true effect. Their windows differ: the first class has
    # forecasts only before the filing, the second only from it on. Grouping
    # fixed effects by accession alone would read the baseline gap as an effect.
    rows = []
    for permno, symbol, baseline, hs in [(1, "CLS_A", 1.0, range(-30, 1)),
                                         (2, "CLS_B", 10.0, range(0, 31))]:
        for h in hs:
            rows.append({"accession": "joint", "permno": permno, "symbol": symbol,
                         "kind": "unscheduled", "narrow": False, "on_cycle": False,
                         "date": DAY, "year": 2010, "h": h, "selections": 0,
                         "targets": 50, "y": baseline})
    # A second, ordinary event so there is more than one cluster of data.
    for h in range(-30, 31):
        rows.append({"accession": "other", "permno": 3, "symbol": "C", "kind": "unscheduled",
                     "narrow": False, "on_cycle": False, "date": DAY, "year": 2011,
                     "h": h, "selections": 0, "targets": 50, "y": 5.0})
    panel = pd.DataFrame(rows)
    coefs, info = regress(panel, FINE)
    assert info["n_events"] == 3
    for name, (coef, _) in coefs.items():
        assert abs(coef) < 1e-9, name


# ---------------------- the paper sample and the update window stay apart


def _events_on(dates):
    return pd.DataFrame({"accession": [f"a{i}" for i in range(len(dates))],
                         "date": pd.to_datetime(dates)})


def test_each_window_keeps_only_its_own_events():
    events = _events_on(["2004-12-31", "2008-03-03", "2012-12-31",
                         "2018-05-01", "2024-07-26", "2025-01-02"])
    assert events_in_window(events, "paper")["accession"].tolist() == ["a1", "a2"]
    assert events_in_window(events, "update")["accession"].tolist() == ["a4"]
    # Pooled is still bounded: 2004, 2018 and 2025 belong to no named sample.
    assert events_in_window(events, "both")["accession"].tolist() == ["a1", "a2", "a4"]


def test_events_keep_their_window_with_intraday_timestamps():
    events = _events_on(["2024-07-26 15:30", "2012-12-31 09:45"])
    assert events_in_window(events, "update")["accession"].tolist() == ["a0"]


def test_update_window_outputs_do_not_overwrite_the_papers(tmp_path):
    assert news_panel_path(tmp_path).name == "news_selection_panel.parquet"
    assert (news_panel_path(tmp_path, "update").name
            == "news_selection_panel_update_window.parquet")


def test_update_window_estimate_keys_never_reach_the_paper_tolerance_tests():
    import exhibits

    rows = exhibits.suffix_rows(replication_rows(estimate_all(_planted())), "update")
    assert rows and all(r[1].endswith("_update_window") for r in rows)


def test_the_caption_names_the_window():
    caption = latex_table(estimate_all(_planted()), "The update window after the "
                          "paper's sample: 12 days.")
    assert "The update window after the paper's sample" in caption
