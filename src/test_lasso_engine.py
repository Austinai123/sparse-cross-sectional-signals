"""Unit tests for lasso_engine: alignment, no look-ahead, planted signal, outputs."""
import numpy as np
import pytest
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


def test_no_lookahead_even_the_value_being_forecast():
    R = make_planted()
    t = 200
    base = le.forecast_one(R, 1, t)
    R2 = R.copy()
    R2[t + 1:, :] = 999.0  # destroy row t+1 (the realized return) and everything after
    after = le.forecast_one(R2, 1, t)
    assert after["forecast"] == base["forecast"]
    assert after["forecast_1se"] == base["forecast_1se"]


def test_selects_planted_signal():
    R = make_planted()
    hits = 0
    for t in range(100, 160):
        sel = le.forecast_one(R, 1, t)["selected"]
        hits += 0 in sel  # column 0 = stock 0 at lag 1
    assert hits / 60 > 0.8


def test_first_forecast_is_t_33_and_earlier_windows_are_refused():
    R = make_planted(T=100)
    R[0, :] = np.nan  # the panel's 09:30 row is always missing
    assert np.isfinite(le.forecast_one(R, 1, 33)["forecast"])
    with pytest.raises(ValueError):
        le.forecast_one(R, 1, 32)  # its window would reach back into row 0


def test_target_minutes_with_missing_returns_are_dropped_from_the_window():
    R = make_planted()
    R[180:190, 1] = np.nan  # 10 of the 30 window rows (171..200) for target 1
    out = le.forecast_one(R, 1, 200)
    assert out["n_train"] == 20 and np.isfinite(out["forecast"])


def test_predictor_returns_that_are_missing_count_as_zero():
    R = make_planted()
    R_nan, R_zero = R.copy(), R.copy()
    R_nan[150:160, 5] = np.nan
    R_zero[150:160, 5] = 0.0
    assert (le.forecast_one(R_nan, 1, 170)["forecast"]
            == le.forecast_one(R_zero, 1, 170)["forecast"])


def test_forecast_needs_at_least_min_train_rows():
    R = make_planted()
    t = 200
    for usable, expect_forecast in ((le.MIN_TRAIN_ROWS - 1, False), (le.MIN_TRAIN_ROWS, True)):
        R2 = R.copy()
        R2[t - le.WINDOW + 1: t + 1, 1] = np.nan
        R2[t - usable + 1: t + 1, 1] = R[t - usable + 1: t + 1, 1]  # keep the last `usable` rows
        out = le.forecast_one(R2, 1, t)
        assert out["n_train"] == usable
        assert np.isfinite(out["forecast"]) == expect_forecast


def test_forecast_is_intercept_plus_coefficients_times_lagged_returns():
    R = make_planted()
    t = 200
    out = le.forecast_one(R, 1, t)
    x_new = le.lagged_predictors(np.nan_to_num(R), [t + 1])[0]
    rebuilt = out["intercept"] + out["coef"] @ x_new[out["selected"]]
    assert abs(rebuilt - out["forecast"]) < 1e-10
    assert len(out["coef"]) == len(out["selected"])


def test_one_standard_error_penalty_is_at_least_the_minimizing_penalty():
    R = make_planted()
    out = le.forecast_one(R, 1, 200)
    assert out["alpha_1se"] >= out["alpha"]
    assert np.isfinite(out["forecast_1se"])
    assert out["n_selected_1se"] >= 0


def test_too_few_usable_minutes_gives_missing_forecast_with_all_keys():
    R = make_planted()
    R[:, 1] = np.nan
    out = le.forecast_one(R, 1, 200)
    assert np.isnan(out["forecast"]) and np.isnan(out["forecast_1se"])
    assert out["selected"].size == 0 and out["coef"].size == 0