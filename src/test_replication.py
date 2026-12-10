"""
Replication tests: our estimates versus the paper, with tolerances fixed in
TOLERANCES.md before any result existed.

Contract: the exhibit code writes `_output/replication_estimates.csv` with
columns  table, row, column, estimate, se  (se = our stock-day clustered
standard error, blank if none). These tests skip when that file is absent, as
in CI without WRDS data.

Keys (table, row, column):
  I   : a_bar|b_bar|r2 , mean
  II  : <benchmark> , bmk_r2|dr2
  IV  : sharpe , SP500|LASSO|AR3 ;  <market|3factor|4factor> , alpha|mkt|hml|smb|mom
  V   : trades|buy_orders|successful , LASSO|AR3 -- as SHARE of targets
  VI  : <variable> , single|joint  (log-odds coefficient)
  VII : unscheduled_pre10 | scheduled_pre10 , coef  (qualitative only)
"""
from pathlib import Path

import pandas as pd
import pytest

import paper_values as pv

K_SE = 3.0  # TOLERANCES.md rule 1
ESTIMATES = Path(__file__).resolve().parents[1] / "_output" / "replication_estimates.csv"
N_PAPER_TARGETS = pv.SAMPLE["targets_per_day"]


@pytest.fixture(scope="module")
def est():
    if not ESTIMATES.exists():
        pytest.skip("replication_estimates.csv not built (needs LASSO output)")
    df = pd.read_csv(ESTIMATES)
    return df.set_index(["table", "row", "column"])


def _numeric_cells():
    """Every numeric cell of the paper's Tables I, II, IV, V and VI that
    is compared, as (table, row, column, paper value). Table V's counts become
    shares of the paper's targets, since we forecast fewer targets."""
    for key, (value, se, *_rest) in pv.TABLE_I.items():
        yield ("I", key, "mean", value)
    for row, cells in pv.TABLE_II.items():
        yield ("II", row, "bmk_r2", cells["bmk_r2"][0])
        yield ("II", row, "dr2", cells["dr2"][0])
    for row, cols in pv.TABLE_IV_ALPHA.items():
        for col, (value, _se) in cols.items():
            yield ("IV", row, col, value)
    for row, cols in pv.TABLE_V_AGGREGATE.items():
        for col, count in cols.items():
            yield ("V", row, col, count / N_PAPER_TARGETS)  # share of targets
    for row, cols in pv.TABLE_VI.items():
        for col, (value, _se, _marg) in cols.items():
            yield ("VI", row, col, value)


@pytest.mark.parametrize("table,row,col,paper", list(_numeric_cells()),
                         ids=lambda v: str(v))
def test_cell_within_k_standard_errors(est, table, row, col, paper):
    if (table, row, col) not in est.index:
        pytest.skip(f"{table}/{row}/{col} not replicated")
    ours, se = est.loc[(table, row, col), ["estimate", "se"]]
    assert pd.notna(se), "pipeline must report a standard error for this cell"
    assert abs(ours - paper) <= K_SE * se, (
        f"Table {table} {row}/{col}: ours {ours:.4g} vs paper {paper:.4g}, "
        f"tolerance {K_SE} x {se:.3g}")


def _get(est, table, row, col):
    if (table, row, col) not in est.index:
        pytest.skip(f"{table}/{row}/{col} not replicated")
    return float(est.loc[(table, row, col), "estimate"])


def test_lasso_r2_positive(est):
    assert _get(est, "I", "r2", "mean") > 0


def test_ar3_r2_exceeds_lasso_r2(est):
    assert _get(est, "II", "AR(3)", "bmk_r2") > _get(est, "I", "r2", "mean")


def test_lasso_improves_on_ar3(est):
    assert _get(est, "II", "AR(3)", "dr2") > 0


def test_market_improvement_exceeds_ar3_improvement(est):
    assert _get(est, "II", "Market", "dr2") > _get(est, "II", "AR(3)", "dr2")


def test_lasso_sharpe_exceeds_ar3_sharpe(est):
    assert _get(est, "IV", "sharpe", "LASSO") > _get(est, "IV", "sharpe", "AR3")


def test_ar3_strategy_loses_money(est):
    assert _get(est, "IV", "sharpe", "AR3") < 0


def test_ar3_trades_more_often_than_lasso(est):
    assert _get(est, "V", "trades", "AR3") > _get(est, "V", "trades", "LASSO")


def test_selection_rate_rises_before_unscheduled_news(est):
    unscheduled = _get(est, "VII", "unscheduled_pre10", "coef")
    scheduled = _get(est, "VII", "scheduled_pre10", "coef")
    assert unscheduled > 0 and unscheduled > scheduled