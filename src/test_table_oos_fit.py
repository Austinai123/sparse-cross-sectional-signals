"""Tests for the Tables I-II exhibit on synthetic panels with known structure."""
import numpy as np
import pandas as pd
import pytest

import table_oos_fit as tf


def make_panel(n_rows=390, n_stocks=6, seed=0, ar=0.0, lead_lag=0.0):
    """Returns with optional own-AR(1) (ar) and S01 driven by lagged S00 (lead_lag)."""
    rng = np.random.default_rng(seed)
    R = rng.normal(scale=0.001, size=(n_rows, n_stocks))
    for s in range(1, n_rows):
        R[s, 1] = ar * R[s - 1, 1] + lead_lag * R[s - 1, 0] + rng.normal(scale=0.001)
    R[0, :] = np.nan
    index = pd.date_range("2005-01-03 09:30", periods=n_rows, freq="min")
    return pd.DataFrame(R, index=index, columns=[f"S{i:02d}" for i in range(n_stocks)])


def forecasts_for(panel, symbol, forecast_fn):
    """A forecast file for one stock: targets are rows 34..end, forecast_fn(R, s) uses rows < s."""
    R = panel.to_numpy()
    j = panel.columns.get_loc(symbol)
    rows = range(34, len(panel))
    return pd.DataFrame({
        "symbol": symbol,
        "minute": [panel.index[s] for s in rows],
        "forecast": [forecast_fn(R, s) for s in rows],
        "realized": [R[s, j] for s in rows],
    })


def test_ols_forecast_recovers_an_ar1():
    panel = make_panel(ar=0.5, n_stocks=3)
    y = panel["S01"].to_numpy()
    X = tf.lag_matrix({"own": y}, [("own", 1)])
    positions = np.arange(40, 390)
    f = tf.rolling_ols_forecast(y, X, positions)
    ok = np.isfinite(f)
    r2 = tf.adjusted_r2_pct(y[positions][ok], f[ok, None])
    assert r2 > 10  # true AR(1) of 0.5 gives about 25 percent


def test_forecast_uses_no_future_data():
    panel = make_panel(ar=0.5, n_stocks=3)
    y = panel["S01"].to_numpy()
    X = tf.lag_matrix({"own": y}, [("own", 3)])
    base = tf.rolling_ols_forecast(y, X, [200])
    y2 = y.copy()
    y2[200:] = 999.0  # destroy row 200 and everything after it
    X2 = tf.lag_matrix({"own": y2}, [("own", 3)])
    assert tf.rolling_ols_forecast(y2, X2, [200]) == pytest.approx(base)


def test_adjusted_r2_matches_textbook_formula():
    rng = np.random.default_rng(1)
    x = rng.normal(size=200)
    y = 0.3 * x + rng.normal(size=200)
    r = np.corrcoef(x, y)[0, 1] ** 2
    expected = 100 * (1 - (1 - r) * 199 / 198)
    assert tf.adjusted_r2_pct(y, x[:, None]) == pytest.approx(expected)


def test_lasso_adds_fit_when_it_knows_something_the_benchmark_does_not():
    panel = make_panel(lead_lag=0.9, n_stocks=6)  # S01 driven by lagged S00; own lags useless
    perfect = lambda R, s: 0.9 * R[s - 1, 0]  # a stand-in "LASSO" that found the signal
    fc = forecasts_for(panel, "S01", perfect)
    rows = tf.stock_day_rows(fc, panel, pd.Timestamp("2005-01-03"))
    by_name = {r[2]: r for r in rows}
    assert by_name["AR(3)"][3] > 20          # LASSO alone fits well
    assert by_name["AR(3)"][4] < 3           # AR(3) alone fits almost nothing
    assert by_name["AR(3)"][5] > 15          # so the improvement is large


def test_lasso_adds_nothing_when_it_is_noise():
    panel = make_panel(n_stocks=6, seed=3)
    rng = np.random.default_rng(5)
    noise = lambda R, s: rng.normal(scale=0.001)
    fc = forecasts_for(panel, "S01", noise)
    rows = tf.stock_day_rows(fc, panel, pd.Timestamp("2005-01-03"))
    drs = [r[5] for r in rows if r[2] != "LASSO"]
    assert abs(np.mean(drs)) < 2  # adjusted R2 improvement is near zero


def test_summarize_and_estimates_file_merge(tmp_path):
    panel = make_panel(lead_lag=0.9)
    fc = forecasts_for(panel, "S01", lambda R, s: 0.9 * R[s - 1, 0])
    rows = []
    for day in ("2005-01-03", "2005-01-04", "2005-01-05"):
        rows += tf.stock_day_rows(fc, panel, pd.Timestamp(day))
    estimates, n_days, n_stock_days = tf.summarize(rows)
    assert (n_days, n_stock_days) == (3, 3)
    keys = {(t, r, c) for t, r, c, _, _ in estimates}
    assert ("I", "r2", "mean") in keys and ("II", "AR(3)", "dr2") in keys

    path = tmp_path / "replication_estimates.csv"
    other = [("IV", "sharpe", "LASSO", 1.5, 1.0)]
    tf.update_estimates(path, other)          # another exhibit's row is already there
    merged = tf.update_estimates(path, estimates)
    assert ("IV", "sharpe", "LASSO") in set(map(tuple, merged[["table", "row", "column"]].to_numpy()))
    again = tf.update_estimates(path, estimates)   # rerun replaces, never duplicates
    assert len(again) == len(merged)


def test_latex_table_has_caption_and_numbers():
    panel = make_panel(lead_lag=0.9)
    fc = forecasts_for(panel, "S01", lambda R, s: 0.9 * R[s - 1, 0])
    rows = []
    for day in ("2005-01-03", "2005-01-04", "2005-01-05"):
        rows += tf.stock_day_rows(fc, panel, pd.Timestamp(day))
    estimates, n_days, n_stock_days = tf.summarize(rows)
    text = tf.latex_table(estimates, n_days, n_stock_days)
    assert "\\caption" in text and "\\label{tab:oos_fit}" in text and "AR(3)" in text
    assert "adds" in text  # the caption states the takeaway from the computed number

def test_table_i_does_not_depend_on_the_benchmarks_surviving():
    panel = make_panel(lead_lag=0.9, n_stocks=6)
    panel.iloc[1::2, 1] = np.nan  # S01 trades only in even minutes: own lags always missing
    fc = forecasts_for(panel, "S01", lambda R, s: 0.9 * R[s - 1, 0])
    own_lags_only = {"AR(1)": [("own", 1)]}
    rows = tf.stock_day_rows(fc, panel, pd.Timestamp("2005-01-03"), benchmarks=own_lags_only)
    assert [r[2] for r in rows] == ["LASSO"]  # AR(1) never has a usable forecast
    estimates, n_days, n_stock_days = tf.summarize(rows, benchmarks=own_lags_only)
    assert n_stock_days == 1
    assert ("I", "r2", "mean") in {(t, r, c) for t, r, c, _, _ in estimates}
