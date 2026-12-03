"""Unit tests for lasso_engine: alignment, no look-ahead, planted signal."""
import numpy as np
import lasso_engine as le


def make_planted(T=400, N=30, a=0, b=1, beta=0.9, seed=1):
    """Stock b's return = beta * stock a's return one minute earlier + noise."""
    rng = np.random.default_rng(seed)
    R = rng.normal(size=(T, N))
    for s in range(1, T):
        R[s, b] = beta * R[s - 1, a] + 0.3 * rng.normal()
    return R


def test_predictor_alignment():
    R = np.arange(20.0).reshape(10, 2)  # R[s, j] = 2s + j
    X = le.lagged_predictors(R, [5], n_lags=3)
    assert X.tolist() == [[8.0, 9.0, 6.0, 7.0, 4.0, 5.0]]  # rows 4, 3, 2


def test_no_lookahead():
    R = make_planted()
    t = 200
    base = le.forecast_one(R, 1, t)["forecast"]
    R2 = R.copy()
    R2[t + 1:, :] = 999.0  # destroy the future, but not row t+1 target itself
    R2[t + 1, 1] = R[t + 1, 1]  # the target's realized value is never an input
    # row t+1 predictors are rows t, t-1, t-2 only, so the forecast is unchanged
    assert le.forecast_one(R2, 1, t)["forecast"] == base


def test_selects_planted_signal():
    R = make_planted()
    hits = 0
    for t in range(100, 160):
        sel = le.forecast_one(R, 1, t)["selected"]
        hits += 0 in sel  # column 0 = stock 0 at lag 1
    assert hits / 60 > 0.8


def test_nan_target_rows_dropped_and_predictors_filled():
    R = make_planted()
    R[150:160, 5] = np.nan
    out = le.forecast_one(R, 1, 170)
    assert np.isfinite(out["forecast"])