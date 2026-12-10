"""Unit tests for predictive_influence.py, which measures one day's influence.

A stock's influence is the share of valid forecasts of other stocks that
select it. The tests check the counting rules on hand-built forecasts: each
forecast counts once however many of the stock's lags it uses, a stock's own
forecasts are left out, missing forecasts leave the denominator, and
malformed selection files are rejected rather than counted.
"""

import numpy as np
import pandas as pd
import pytest

from predictive_influence import daily_influence

DAY = pd.Timestamp("2005-01-03")
MINUTES = pd.date_range("2005-01-03 10:04", periods=3, freq="min")


def forecasts(rows):
    return pd.DataFrame(
        [(DAY, s, MINUTES[t], f) for s, t, f in rows],
        columns=["date", "symbol", "minute", "forecast"]
    )


def selections(rows):
    return pd.DataFrame(
        [(DAY, s, MINUTES[t], p, lag) for s, t, p, lag in rows],
        columns=["date", "symbol", "minute", "predictor", "lag"]
    )


def test_counts_forecasts_not_lags_and_excludes_self_predictions():
    fc = forecasts([("A", 0, 0.1), ("A", 1, 0.1), ("B", 0, 0.1)])
    sel = selections([
        ("A", 0, "B", 1), ("A", 0, "B", 2),
        ("A", 1, "B", 1), ("B", 0, "B", 1),
        ("B", 0, "A", 1)
    ])
    out = daily_influence(fc, sel, ["A", "B", "C"]).set_index("symbol")
    assert out.loc["B", "n_selected"] == 2
    assert out.loc["B", "n_opportunities"] == 2
    assert out.loc["B", "influence"] == 1.0
    assert out.loc["B", "n_targets_selected"] == 1
    assert out.loc["A", "n_opportunities"] == 1
    assert out.loc["A", "n_selected"] == 1
    assert out.loc["C", "n_opportunities"] == 3
    assert out.loc["C", "influence"] == 0.0


def test_missing_forecasts_excluded_but_valid_zero_forecasts_count():
    fc = forecasts([("A", 0, np.nan), ("A", 1, 0.0), ("B", 0, 0.1)])
    sel = selections([("B", 0, "C", 1)])
    out = daily_influence(fc, sel, ["A", "B", "C"]).set_index("symbol")
    assert out.loc["C", "n_opportunities"] == 2
    assert out.loc["C", "influence"] == 0.5


def test_counts_distinct_targets_and_preserves_all_candidates():
    fc = forecasts([("A", 0, 0.1), ("B", 0, 0.1)])
    sel = selections([("A", 0, "C", 1), ("B", 0, "C", 3)])
    out = daily_influence(fc, sel, ["A", "B", "C", "D"]).set_index("symbol")
    assert out.loc["C", "n_targets_selected"] == 2
    assert out.loc["D", "n_selected"] == 0
    assert out.loc["D", "influence"] == 0.0


def test_no_opportunities_is_missing_not_zero():
    fc = forecasts([("A", 0, 0.1)])
    out = daily_influence(fc, selections([]), ["A", "B"]).set_index("symbol")
    assert out.loc["A", "n_opportunities"] == 0
    assert np.isnan(out.loc["A", "influence"])
    assert out.loc["B", "influence"] == 0.0


def test_rejects_selection_without_valid_corresponding_forecast():
    fc = forecasts([("A", 0, np.nan), ("A", 1, 0.1)])
    sel = selections([("A", 0, "B", 1)])
    with pytest.raises(ValueError, match="valid forecast"):
        daily_influence(fc, sel, ["A", "B"])


def test_rejects_duplicate_forecast_keys_and_unknown_predictors():
    fc = forecasts([("A", 0, 0.1), ("A", 0, 0.2)])
    with pytest.raises(ValueError, match="duplicate"):
        daily_influence(fc, selections([]), ["A", "B"])
    with pytest.raises(ValueError, match="candidate"):
        daily_influence(fc.iloc[:1], selections([("A", 0, "X", 1)]), ["A", "B"])


def test_rejects_incomplete_selection_file():
    fc = forecasts([("A", 0, 0.1), ("B", 0, 0.1)])
    fc["n_selected"] = [2, 0]
    sel = selections([("A", 0, "B", 1)])
    with pytest.raises(ValueError, match="counts disagree"):
        daily_influence(fc, sel, ["A", "B"])


def test_rejects_duplicate_predictor_lags():
    fc = forecasts([("A", 0, 0.1)])
    sel = selections([("A", 0, "B", 1), ("A", 0, "B", 1)])
    with pytest.raises(ValueError, match="duplicate predictor-lag"):
        daily_influence(fc, sel, ["A", "B"])


def test_with_lasso_driver_parquet_outputs(tmp_path):
    from run_lasso_day import run_day_from_returns, write_lasso_day
    from test_run_lasso_day import make_panel

    panel = make_panel(n_stocks=8)
    fc, sel = run_day_from_returns(panel, DAY, n_targets=8, max_minutes=2)
    fc_path, sel_path = write_lasso_day(fc, sel, DAY, tmp_path, trial=True)

    out = daily_influence(
        pd.read_parquet(fc_path), pd.read_parquet(sel_path), panel.columns
    ).set_index("symbol")

    assert len(out) == len(panel.columns)
    assert out["influence"].between(0, 1).all()
    assert (out["n_opportunities"] == 14).all()

    distinct = sel.loc[sel["symbol"] != sel["predictor"]].drop_duplicates(
        ["date", "symbol", "minute", "predictor"]
    )
    assert out["n_selected"].sum() == len(distinct)


def test_counts_eligible_other_targets_not_only_selected_targets():
    fc = forecasts([("A", 0, 0.1), ("A", 1, 0.1),
                    ("B", 0, 0.0), ("C", 0, np.nan)])
    sel = selections([("A", 0, "D", 1)])
    out = daily_influence(fc, sel, ["A", "B", "C", "D"]).set_index("symbol")
    assert out["n_target_opportunities"].to_dict() == {
        "A": 1, "B": 1, "C": 2, "D": 2
    }
    assert out.loc["D", "n_targets_selected"] == 1
    assert out.loc["D", "n_opportunities"] == 3
