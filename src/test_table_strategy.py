"""Tests for the Table IV strategy exhibit, on synthetic data with known answers."""

import numpy as np
import pandas as pd
import pytest

import table_strategy as ts


# ---------------------------------------------------------------- sigma

def test_trailing_volatility_uses_no_future_data():
    """Overwriting the future must not change an earlier sigma."""
    rng = np.random.default_rng(0)
    x = rng.normal(size=200)
    base = ts.trailing_volatility(x)
    y = x.copy()
    y[100:] = 1e6
    changed = ts.trailing_volatility(y)
    assert np.allclose(base[:100], changed[:100], equal_nan=True)


def test_trailing_volatility_excludes_the_current_observation():
    x = np.array([1.0] * 20 + [500.0])
    sigma = ts.trailing_volatility(x, window=30, min_obs=10)
    assert sigma[20] == pytest.approx(0.0)  # the 500 itself is not in its own window


def test_trailing_volatility_needs_min_obs():
    sigma = ts.trailing_volatility(np.arange(20.0), window=30, min_obs=10)
    assert np.isnan(sigma[:10]).all()
    assert np.isfinite(sigma[10:]).all()


# ---------------------------------------------------- Equation 17 weights

def test_weights_are_gross_normalised():
    w = ts.strategy_weights([0.01, -0.02, 0.03], [0.01, 0.01, 0.01], [0.0, 0.0, 0.0])
    assert np.abs(w).sum() == pytest.approx(1.0)
    assert w[1] < 0  # a negative forecast is a short


def test_forecasts_below_the_spread_are_not_traded():
    """The spread screen is the whole reason the AR(3) strategy loses money."""
    w = ts.strategy_weights([0.01, 0.0001], [0.01, 0.01], [0.001, 0.001])
    assert w[1] == 0.0
    assert w[0] == pytest.approx(1.0)


def test_no_tradable_stock_gives_a_flat_minute():
    w = ts.strategy_weights([0.0001, 0.0002], [0.01, 0.01], [0.01, 0.01])
    assert np.all(w == 0.0)
    assert ts.net_minute_return([0.5, 0.5], [0.0001, 0.0002], [0.01, 0.01], w) == 0.0


def test_low_volatility_forecasts_get_larger_weights():
    """The paper's own worked example: a 100x lower sigma is a 100x larger weight."""
    w = ts.strategy_weights([0.01, 0.01], [0.0002, 0.02], [0.0, 0.0])
    assert w[0] / w[1] == pytest.approx(100.0)


def test_missing_or_zero_sigma_is_not_traded():
    w = ts.strategy_weights([0.01, 0.01, 0.01], [np.nan, 0.0, 0.01], [0.0, 0.0, 0.0])
    assert w[0] == 0.0 and w[1] == 0.0
    assert w[2] == pytest.approx(1.0)


# ----------------------------------------------------- Equation 18 payoff

def test_a_correct_long_earns_the_return_less_the_spread():
    w = ts.strategy_weights([0.01], [0.01], [0.001])
    r = ts.net_minute_return([0.02], [0.01], [0.001], w)
    assert r == pytest.approx(0.02 - 0.001)


def test_a_correct_short_also_earns_money():
    """This is the reading of Equation (18) the module docstring defends.

    A negative forecast followed by a negative return is a correct call and
    must make money. Taking the printed equation literally -- signed weight
    times a brace that already contains Sign[f] -- would report a loss here.
    """
    w = ts.strategy_weights([-0.01], [0.01], [0.001])
    r = ts.net_minute_return([-0.02], [-0.01], [0.001], w)
    assert r == pytest.approx(0.02 - 0.001)
    assert r > 0


def test_a_wrong_call_loses_the_move_and_the_spread():
    w = ts.strategy_weights([0.01], [0.01], [0.001])
    r = ts.net_minute_return([-0.02], [0.01], [0.001], w)
    assert r == pytest.approx(-0.02 - 0.001)


def test_a_perfect_forecast_still_loses_if_the_spread_eats_the_move():
    """Right direction, but the move is smaller than the cost."""
    w = ts.strategy_weights([0.0012], [0.001], [0.001])
    r = ts.net_minute_return([0.0005], [0.0012], [0.001], w)
    assert r < 0


# -------------------------------------------------------------- counting

def test_trade_stats_count_direction_and_success():
    forecast = [0.01, -0.01, 0.01, 0.00001]
    spread = [0.001, 0.001, 0.001, 0.001]
    realized = [0.02, -0.02, -0.02, 0.5]
    w = ts.strategy_weights(forecast, [0.01] * 4, spread)
    trades, buys, successful = ts.minute_trade_stats(realized, forecast, spread, w)
    assert trades == 3          # the fourth forecast is inside the spread
    assert buys == 2            # two positive forecasts among the traded
    assert successful == 2      # the third is traded but wrong


# -------------------------------------------------------------- full day

def make_forecasts(n_minutes=120, n_stocks=4, skill=1.0, seed=0):
    """A day of forecasts where `skill` controls how much of the return is foreseen."""
    rng = np.random.default_rng(seed)
    minutes = pd.date_range("2005-01-03 10:04", periods=n_minutes, freq="min")
    rows = []
    for j in range(n_stocks):
        noise = rng.normal(scale=0.002, size=n_minutes)
        signal = rng.normal(scale=0.002, size=n_minutes)
        realized = skill * signal + noise
        for i, minute in enumerate(minutes):
            rows.append((f"S{j:02d}", minute, signal[i], realized[i]))
    return pd.DataFrame(rows, columns=["symbol", "minute", "forecast", "realized"])


def test_a_skilful_strategy_makes_money_with_no_costs():
    day = ts.run_day(make_forecasts(skill=3.0), spreads=0.0)
    assert day["net_return"] > 0
    assert day["trades"] > 0


def test_the_same_strategy_loses_once_the_spread_is_large():
    """Table IV's whole point: fit does not survive trading costs."""
    forecasts = make_forecasts(skill=3.0)
    free = ts.run_day(forecasts, spreads=0.0)
    costly = ts.run_day(forecasts, spreads=0.01)
    assert costly["net_return"] < free["net_return"]
    assert costly["trades"] == 0  # a 100 bp spread screens out every forecast


def test_a_worthless_forecast_does_not_make_money():
    day = ts.run_day(make_forecasts(skill=0.0, seed=7), spreads=0.0005)
    assert day["net_return"] < 0.01


def test_run_day_accepts_a_spread_table():
    forecasts = make_forecasts()
    spreads = pd.DataFrame({"symbol": [f"S{j:02d}" for j in range(4)],
                            "spread": [0.0, 0.0, 1.0, 1.0]})
    day = ts.run_day(forecasts, spreads)
    assert day["trades"] > 0  # S02 and S03 are priced out, S00 and S01 are not


# ------------------------------------------------------------ statistics

def test_annualized_sharpe_matches_a_hand_computation():
    x = pd.Series([0.001, -0.0005, 0.002, 0.0, 0.0015])
    expected = x.mean() / x.std(ddof=1) * np.sqrt(252)
    assert ts.annualized_sharpe(x) == pytest.approx(expected)


def test_scale_to_target_hits_the_paper_s_excess_return():
    rng = np.random.default_rng(1)
    excess = pd.Series(rng.normal(loc=1e-5, scale=1e-4, size=500))
    scale = ts.scale_to_target(excess)
    scaled_annual_pct = (excess * scale).mean() * 252 * 100
    assert scaled_annual_pct == pytest.approx(2.719, rel=1e-9)


def test_sharpe_is_invariant_to_the_scaling():
    rng = np.random.default_rng(2)
    excess = pd.Series(rng.normal(loc=1e-5, scale=1e-4, size=300))
    scale = ts.scale_to_target(excess)
    assert ts.annualized_sharpe(excess * scale) == pytest.approx(
        ts.annualized_sharpe(excess))


def test_factor_regression_recovers_a_planted_alpha_and_beta():
    rng = np.random.default_rng(3)
    n = 1000
    dates = pd.date_range("2005-01-03", periods=n, freq="B")
    factors = pd.DataFrame({"mkt": rng.normal(scale=0.01, size=n),
                            "smb": rng.normal(scale=0.01, size=n),
                            "hml": rng.normal(scale=0.01, size=n),
                            "mom": rng.normal(scale=0.01, size=n)}, index=dates)
    daily_alpha = 0.02 / 252  # 2% per year
    y = pd.Series(daily_alpha + 0.3 * factors["mkt"], index=dates)
    fit = ts.factor_regression(y, factors, ["mkt"])
    assert fit["alpha"] == pytest.approx(2.0, abs=1e-6)   # percent per year
    assert fit["mkt"] == pytest.approx(0.3, abs=1e-9)


def test_summarize_emits_the_expected_table_iv_keys():
    rng = np.random.default_rng(4)
    n = 300
    dates = pd.date_range("2005-01-03", periods=n, freq="B")
    daily = pd.DataFrame({"lasso": rng.normal(loc=2e-5, scale=1e-4, size=n),
                          "ar3": rng.normal(loc=-2e-5, scale=1e-4, size=n),
                          "sp500": rng.normal(loc=1e-4, scale=0.01, size=n),
                          "rf": np.full(n, 1e-5)}, index=dates)
    factors = pd.DataFrame({"mkt": rng.normal(scale=0.01, size=n),
                            "smb": rng.normal(scale=0.01, size=n),
                            "hml": rng.normal(scale=0.01, size=n),
                            "mom": rng.normal(scale=0.01, size=n)}, index=dates)
    rows = ts.summarize(daily, factors)
    keys = {(r[0], r[1], r[2]) for r in rows}
    assert ("IV", "sharpe", "LASSO") in keys
    assert ("IV", "sharpe", "SP500") in keys
    assert ("IV", "4factor", "mom") in keys
    assert ("IV", "3factor", "alpha") in keys
    assert all(r[0] == "IV" for r in rows)


def test_summarize_puts_the_alpha_on_the_paper_s_scale():
    """After rescaling, a strategy with no factor exposure has alpha 2.719%/yr."""
    rng = np.random.default_rng(5)
    n = 400
    dates = pd.date_range("2005-01-03", periods=n, freq="B")
    daily = pd.DataFrame({"lasso": rng.normal(loc=3e-5, scale=5e-5, size=n),
                          "ar3": np.zeros(n),
                          "sp500": np.zeros(n),
                          "rf": np.zeros(n)}, index=dates)
    factors = pd.DataFrame({"mkt": rng.normal(scale=0.01, size=n),
                            "smb": rng.normal(scale=0.01, size=n),
                            "hml": rng.normal(scale=0.01, size=n),
                            "mom": rng.normal(scale=0.01, size=n)}, index=dates)
    rows = {(r[1], r[2]): r[3] for r in ts.summarize(daily, factors)}
    assert rows[("market", "alpha")] == pytest.approx(2.719, abs=0.5)


# --------------------------------- precision diagnostics (review point 3-4)

def test_sharpe_standard_error_is_large_on_a_short_sample():
    """With ~96 days the Sharpe is barely distinguishable from zero."""
    rng = np.random.default_rng(10)
    excess = pd.Series(rng.normal(loc=1e-4, scale=1e-3, size=96))
    se = ts.sharpe_standard_error(excess)
    assert 1.0 < se < 2.5
    # The paper's own 1.791 would sit near one standard error from zero here.
    assert 1.791 / se < 2.0


def test_sharpe_standard_error_shrinks_with_more_days():
    rng = np.random.default_rng(11)
    short = pd.Series(rng.normal(loc=1e-4, scale=1e-3, size=96))
    long = pd.Series(rng.normal(loc=1e-4, scale=1e-3, size=2013))
    assert ts.sharpe_standard_error(long) < ts.sharpe_standard_error(short)


def test_sharpe_standard_error_matches_the_lo_formula():
    rng = np.random.default_rng(12)
    x = pd.Series(rng.normal(loc=1e-4, scale=1e-3, size=200))
    sr_period = x.mean() / x.std(ddof=1)
    expected = np.sqrt((1 + sr_period ** 2 / 2) / len(x)) * np.sqrt(252)
    assert ts.sharpe_standard_error(x) == pytest.approx(expected)


def test_factor_regression_reports_t_statistic_and_r_squared():
    rng = np.random.default_rng(13)
    n = 500
    dates = pd.date_range("2005-01-03", periods=n, freq="B")
    factors = pd.DataFrame({"mkt": rng.normal(scale=0.01, size=n)}, index=dates)
    y = pd.Series(0.02 / 252 + 0.3 * factors["mkt"], index=dates)
    fit = ts.factor_regression(y, factors, ["mkt"])
    assert fit["r_squared"] == pytest.approx(1.0, abs=1e-9)  # noiseless
    assert fit["n_days"] == n
    assert np.isfinite(fit["alpha_t"])


def test_the_t_statistic_does_not_depend_on_the_scaling():
    """Scaling to the S&P's mean excess return must not manufacture significance."""
    rng = np.random.default_rng(14)
    n = 300
    dates = pd.date_range("2005-01-03", periods=n, freq="B")
    factors = pd.DataFrame({"mkt": rng.normal(scale=0.01, size=n)}, index=dates)
    y = pd.Series(rng.normal(loc=3e-5, scale=1e-4, size=n), index=dates)
    plain = ts.factor_regression(y, factors, ["mkt"])
    scaled = ts.factor_regression(y * 37.0, factors, ["mkt"])
    assert scaled["alpha_t"] == pytest.approx(plain["alpha_t"])
    assert scaled["alpha"] != pytest.approx(plain["alpha"])


def test_summarize_reports_days_per_sharpe_column():
    """The three columns can rest on different samples; the table must say so."""
    rng = np.random.default_rng(15)
    n = 50
    dates = pd.date_range("2005-01-03", periods=n, freq="B")
    daily = pd.DataFrame({"lasso": rng.normal(scale=1e-4, size=n),
                          "ar3": rng.normal(scale=1e-4, size=n),
                          "sp500": rng.normal(scale=0.01, size=n),
                          "rf": np.full(n, 1e-5)}, index=dates)
    daily.loc[dates[:10], "sp500"] = np.nan   # index return missing early on
    factors = pd.DataFrame({"mkt": rng.normal(scale=0.01, size=n),
                            "smb": rng.normal(scale=0.01, size=n),
                            "hml": rng.normal(scale=0.01, size=n),
                            "mom": rng.normal(scale=0.01, size=n)}, index=dates)
    rows = {(r[1], r[2]): r[3] for r in ts.summarize(daily, factors)}
    assert rows[("n_days", "LASSO")] == 50
    assert rows[("n_days", "SP500")] == 40


# ------------------------------------------- the first sampled day has no spread

def _one_day_of_forecasts(date="2005-02-01", n_minutes=30):
    """Two stocks with forecasts that are perfectly right, so a traded day pays."""
    minutes = pd.date_range(f"{date} 09:35", periods=n_minutes, freq="min")
    rng = np.random.default_rng(0)
    rows = []
    for symbol in ("A", "B"):
        realized = rng.normal(0.0, 0.002, len(minutes))
        for minute, r in zip(minutes, realized):
            rows.append({"symbol": symbol, "minute": minute,
                         "forecast": r, "realized": r})
    return pd.DataFrame(rows)


def _lagged_spreads():
    """What `build_spreads` writes: the first sampled session is already gone."""
    return pd.DataFrame({
        "date": [pd.Timestamp("2005-02-01")] * 2,
        "symbol": ["A", "B"],
        "spread": [1e-4, 1e-4],
        "source": ["roll"] * 2,
        "estimated_from": [pd.Timestamp("2005-01-04")] * 2,
    })


def test_spreads_for_date_picks_out_the_day():
    out = ts.spreads_for_date(_lagged_spreads(), pd.Timestamp("2005-02-01"))
    assert list(out["symbol"]) == ["A", "B"]
    assert list(out.columns) == ["symbol", "spread"]


def test_the_first_sampled_day_has_no_spreads_to_trade_on():
    """The day dropped by the one-session lag must come back empty, not partial."""
    out = ts.spreads_for_date(_lagged_spreads(), pd.Timestamp("2005-01-04"))
    assert out.empty


def test_a_day_with_no_spreads_would_fabricate_a_flat_zero():
    """Why `main` skips such a day rather than running it.

    With no spread rows every spread is NaN, the `|f| > sprd` screen is False
    everywhere, and the day returns a well-formed zero with no trades. That is
    indistinguishable from a real flat day once it is in the Sharpe ratio, so
    the guard in `main` is load-bearing, not defensive.
    """
    forecasts = _one_day_of_forecasts()
    spreads = _lagged_spreads()

    traded = ts.run_day(forecasts, ts.spreads_for_date(spreads, "2005-02-01"))
    assert traded["trades"] > 0
    assert traded["net_return"] > 0

    empty = ts.run_day(forecasts, ts.spreads_for_date(spreads, "2005-01-04"))
    assert empty["trades"] == 0
    assert empty["net_return"] == 0.0
    # Same minute count as the real day, which is exactly what makes it
    # invisible downstream: only the absent spread rows give it away.
    assert empty["n_minutes"] == traded["n_minutes"]


# ----------------------------------------- the rescaling must refuse a loss

def test_scale_to_target_refuses_a_losing_strategy():
    """A negative mean has no valid scale: no position size earns +2.719%.

    The dangerous answer is not an exception, it is a negative factor, which
    would reverse the sign of every daily return.
    """
    assert np.isnan(ts.scale_to_target(pd.Series(np.full(100, -0.002))))


def test_scale_to_target_refuses_a_flat_strategy():
    assert np.isnan(ts.scale_to_target(pd.Series(np.zeros(100))))


def test_a_losing_strategy_does_not_get_a_positive_alpha():
    """End to end: the sign of the reported alpha must follow the returns.

    Scaling a loss by `target / mean` would report +2.719% per year -- the
    target itself -- on a strategy that lost money every day, with the factor
    loadings and the t-statistic flipped to match.
    """
    rng = np.random.default_rng(11)
    n = 200
    dates = pd.date_range("2005-01-03", periods=n, freq="B")
    factors = pd.DataFrame({"mkt": rng.normal(scale=0.01, size=n),
                            "smb": rng.normal(scale=0.01, size=n),
                            "hml": rng.normal(scale=0.01, size=n),
                            "mom": rng.normal(scale=0.01, size=n),
                            "rf": np.full(n, 0.00008),
                            "sp500": rng.normal(0.0002, 0.01, size=n)}, index=dates)
    # Noisy, not constant: a constant return series has zero residual variance,
    # which makes every standard error and t-statistic NaN and would let this
    # test pass for the wrong reason.
    daily = pd.DataFrame({
        "lasso": rng.normal(-0.002, 0.001, size=n),   # loses on average
        "ar3": rng.normal(-0.001, 0.001, size=n),
        "sp500": factors["sp500"],
        "rf": factors["rf"],
    }, index=dates)
    assert daily["lasso"].mean() < 0

    lookup = {(t, r, c): (e, s) for t, r, c, e, s in ts.summarize(daily, factors)}
    assert np.isnan(lookup[("IV", "alpha_scale", "LASSO")][0])
    for spec in ("market", "3factor", "4factor"):
        assert lookup[("IV", spec, "alpha")][0] < 0
        assert lookup[("IV", spec, "alpha_t")][0] < 0


def test_a_winning_strategy_is_still_scaled_to_the_paper_s_target():
    """The guard must not disable the rescaling when it is well defined."""
    rng = np.random.default_rng(12)
    n = 200
    dates = pd.date_range("2005-01-03", periods=n, freq="B")
    factors = pd.DataFrame({"mkt": rng.normal(scale=0.01, size=n),
                            "smb": rng.normal(scale=0.01, size=n),
                            "hml": rng.normal(scale=0.01, size=n),
                            "mom": rng.normal(scale=0.01, size=n),
                            "rf": np.full(n, 0.00008),
                            "sp500": rng.normal(0.0002, 0.01, size=n)}, index=dates)
    daily = pd.DataFrame({
        "lasso": np.full(n, 0.0005),
        "ar3": np.full(n, 0.0001),
        "sp500": factors["sp500"],
        "rf": factors["rf"],
    }, index=dates)

    lookup = {(t, r, c): (e, s) for t, r, c, e, s in ts.summarize(daily, factors)}
    scale = lookup[("IV", "alpha_scale", "LASSO")][0]
    assert scale > 0
    scaled_mean_annual_pct = (0.0005 - 0.00008) * scale * 252 * 100
    assert scaled_mean_annual_pct == pytest.approx(2.719, rel=1e-9)


def test_the_caption_says_when_the_alpha_is_unscaled():
    """A reader must be able to tell a raw alpha from a rescaled one."""
    rng = np.random.default_rng(13)
    n = 200
    dates = pd.date_range("2005-01-03", periods=n, freq="B")
    factors = pd.DataFrame({"mkt": rng.normal(scale=0.01, size=n),
                            "smb": rng.normal(scale=0.01, size=n),
                            "hml": rng.normal(scale=0.01, size=n),
                            "mom": rng.normal(scale=0.01, size=n),
                            "rf": np.full(n, 0.00008),
                            "sp500": rng.normal(0.0002, 0.01, size=n)}, index=dates)
    losing = pd.DataFrame({"lasso": np.full(n, -0.002), "ar3": np.full(n, -0.001),
                           "sp500": factors["sp500"], "rf": factors["rf"]}, index=dates)
    winning = losing.assign(lasso=np.full(n, 0.0005))

    unscaled = ts.latex_table(ts.summarize(losing, factors), n, "")
    assert "not} rescaled" in unscaled

    scaled = ts.latex_table(ts.summarize(winning, factors), n, "")
    assert "As in the paper, the size of the initial investment" in scaled
