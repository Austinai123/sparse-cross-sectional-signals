"""Tests for the shared rolling-OLS benchmark forecasts."""

import numpy as np
import pandas as pd
import pytest

import benchmarks as bm


def make_panel(n_rows=390, n_stocks=4, ar=0.0, seed=0):
    """A minute return panel of independent noise, except that stock S01
    follows an AR(1) with coefficient `ar`. The first row is NaN, as in a real panel."""
    rng = np.random.default_rng(seed)
    R = rng.normal(scale=0.001, size=(n_rows, n_stocks))
    for s in range(1, n_rows):
        R[s, 1] = ar * R[s - 1, 1] + rng.normal(scale=0.001)
    R[0, :] = np.nan
    index = pd.date_range("2005-01-03 09:30", periods=n_rows, freq="min")
    return pd.DataFrame(R, index=index, columns=[f"S{i:02d}" for i in range(n_stocks)])


def test_lag_matrix_shifts_by_one_minute():
    x = np.arange(10.0)
    X = bm.lag_matrix({"own": x}, [("own", 2)])
    assert np.isnan(X[0]).all()
    assert X[5, 0] == 4.0   # one lag
    assert X[5, 1] == 3.0   # two lags


def test_lag_matrix_stacks_several_series():
    X = bm.lag_matrix({"own": np.arange(5.0), "mkt": np.arange(5.0) * 10},
                      [("own", 1), ("mkt", 2)])
    assert X.shape == (5, 3)
    assert X[3, 0] == 2.0 and X[3, 1] == 20.0 and X[3, 2] == 10.0


def test_rolling_ols_recovers_an_ar1():
    panel = make_panel(ar=0.5)
    y = panel["S01"].to_numpy()
    X = bm.lag_matrix({"own": y}, [("own", 1)])
    positions = np.arange(40, 390)
    f = bm.rolling_ols_forecast(y, X, positions)
    ok = np.isfinite(f)
    corr = np.corrcoef(f[ok], y[positions][ok])[0, 1]
    assert corr > 0.2


def test_forecast_uses_no_future_data():
    """Destroying everything from row 200 on must not move the row-200 forecast."""
    panel = make_panel(ar=0.5)
    y = panel["S01"].to_numpy()
    X = bm.lag_matrix({"own": y}, [("own", 3)])
    base = bm.rolling_ols_forecast(y, X, [200])
    y2 = y.copy()
    y2[200:] = 999.0
    X2 = bm.lag_matrix({"own": y2}, [("own", 3)])
    assert bm.rolling_ols_forecast(y2, X2, [200])[0] == pytest.approx(base[0])


def test_forecast_is_nan_before_a_full_window():
    panel = make_panel()
    y = panel["S01"].to_numpy()
    X = bm.lag_matrix({"own": y}, [("own", 3)])
    assert np.isnan(bm.rolling_ols_forecast(y, X, [5])[0])


def test_market_return_is_the_cross_sectional_mean():
    panel = make_panel(n_stocks=3)
    market = bm.market_return(panel)
    assert market[100] == pytest.approx(np.nanmean(panel.to_numpy()[100]))


def test_market_return_tolerates_missing_stocks():
    panel = make_panel(n_stocks=3)
    panel.iloc[100, 0] = np.nan
    market = bm.market_return(panel)
    assert np.isfinite(market[100])


def test_ar3_forecasts_align_with_the_requested_rows():
    panel = make_panel(ar=0.4)
    positions = np.arange(50, 60)
    f = bm.ar3_forecasts(panel, "S01", positions)
    assert len(f) == len(positions)
    assert np.isfinite(f).all()
