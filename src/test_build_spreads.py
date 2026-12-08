"""Tests for the spread estimators that supply the trading cost in Tables IV-V."""

import numpy as np
import pandas as pd
import pytest

import build_spreads as bs


def bounce_returns(n=2000, spread=0.002, seed=0):
    """Returns from a pure bid-ask bounce around a flat efficient price.

    The price alternates randomly between bid and ask, so the Roll estimator
    should recover `spread` with no efficient-price noise to confuse it.
    """
    rng = np.random.default_rng(seed)
    side = rng.choice([-0.5, 0.5], size=n + 1)
    log_price = side * spread
    return np.diff(log_price)


def test_roll_recovers_a_planted_spread():
    r = bounce_returns(n=20000, spread=0.002)
    assert bs.roll_spread(r) == pytest.approx(0.002, rel=0.05)


def test_roll_is_undefined_for_positive_autocovariance():
    """Trending prices give a positive covariance; the estimator must decline."""
    r = np.r_[np.full(200, 0.001)] + np.linspace(0, 1e-6, 200)
    assert np.isnan(bs.roll_spread(r))


def test_roll_needs_enough_observations():
    assert np.isnan(bs.roll_spread(bounce_returns(n=10), min_obs=60))


def test_roll_ignores_nan_minutes():
    r = bounce_returns(n=5000, spread=0.001)
    holed = r.copy()
    holed[::7] = np.nan
    assert bs.roll_spread(holed) == pytest.approx(bs.roll_spread(r), rel=0.2)


def make_panel(n_minutes=390, n_stocks=3, spread=0.001, seed=0):
    index = pd.date_range("2005-01-03 09:30", periods=n_minutes, freq="min")
    data = {f"S{j:02d}": bounce_returns(n=n_minutes, spread=spread, seed=seed + j)
            for j in range(n_stocks)}
    return pd.DataFrame(data, index=index)


def test_spreads_from_panel_covers_every_symbol():
    panel = make_panel()
    out = bs.spreads_from_panel(panel, "2005-01-03")
    assert list(out.columns) == bs.COLUMNS
    assert set(out["symbol"]) == set(panel.columns)
    assert (out["spread"] > 0).all()


def test_undefined_estimates_fall_back_and_are_labelled():
    """A fallback must be visible in the file, not silently indistinguishable."""
    panel = make_panel(n_stocks=1)
    panel["TREND"] = np.linspace(0.0, 0.01, len(panel))
    out = bs.spreads_from_panel(panel, "2005-01-03", fallback_bps=7.0)
    trend = out[out["symbol"] == "TREND"].iloc[0]
    assert trend["source"] == "roll_fallback"
    assert trend["spread"] == pytest.approx(7e-4)


def test_constant_spreads_are_flat_and_labelled():
    out = bs.constant_spreads(["A", "B"], "2005-01-03", bps=5.0)
    assert (out["spread"] == 5e-4).all()
    assert (out["source"] == "constant").all()


def test_crsp_quoted_spread_is_a_proportion_of_the_midpoint():
    crsp = pd.DataFrame({"dlycaldt": ["2005-01-03"], "symbol": ["A"],
                         "dlybid": [19.95], "dlyask": [20.05]})
    out = bs.crsp_quoted_spreads(crsp)
    assert out["spread"].iloc[0] == pytest.approx(0.10 / 20.0)


def test_crsp_quoted_spread_names_the_missing_columns():
    crsp = pd.DataFrame({"dlycaldt": ["2005-01-03"], "symbol": ["A"]})
    with pytest.raises(ValueError, match="dlybid"):
        bs.crsp_quoted_spreads(crsp)


def test_crsp_quoted_drops_crossed_quotes():
    crsp = pd.DataFrame({"dlycaldt": ["2005-01-03"] * 2, "symbol": ["A", "B"],
                         "dlybid": [19.95, 20.10], "dlyask": [20.05, 20.00]})
    out = bs.crsp_quoted_spreads(crsp)
    assert list(out["symbol"]) == ["A"]


def test_round_trip_through_parquet(tmp_path):
    panel = make_panel()
    out = bs.spreads_from_panel(panel, "2005-01-03")
    path = bs.spreads_path(tmp_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    out.to_parquet(path, index=False)
    loaded = bs.load_spreads(tmp_path)
    assert len(loaded) == len(out)
    assert pd.api.types.is_datetime64_any_dtype(loaded["date"])


def test_describe_source_mentions_that_these_are_not_quoted_spreads(tmp_path):
    panel = make_panel(n_stocks=1)
    panel["TREND"] = np.linspace(0.0, 0.01, len(panel))
    out = bs.spreads_from_panel(panel, "2005-01-03")
    path = bs.spreads_path(tmp_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    out.to_parquet(path, index=False)
    note = bs.describe_source(tmp_path)
    assert "Roll" in note
    assert "not TAQ quoted spreads" in note
    assert "fall back" in note
