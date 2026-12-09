"""
Unit tests for `table_news.py`, on made-up events and LASSO output.
"""

import numpy as np
import pandas as pd
import pytest

from table_news import (
    FINE,
    build_panel,
    day_panel,
    estimate_all,
    lasso_paths,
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
