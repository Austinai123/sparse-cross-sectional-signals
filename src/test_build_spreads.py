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


# ------------------------------------------- no look-ahead (review point 1)

def test_the_spread_used_on_a_day_comes_from_the_previous_session():
    """The screen |f| > sprd must not see the day it is screening.

    Same shape as the no-look-ahead tests for sigma and the rolling OLS:
    destroy a session and confirm only the *following* session's spread moves.
    """
    sessions = [pd.Timestamp(f"2005-01-0{d}") for d in (3, 4, 5)]
    frame = pd.DataFrame({
        "date": sessions,
        "symbol": ["A"] * 3,
        "spread": [1e-4, 2e-4, 3e-4],
        "source": ["roll"] * 3,
        "estimated_from": sessions,
    })
    out = bs.lag_one_session(frame, sessions).set_index("date")
    # The spread measured on the 3rd is the one used on the 4th.
    assert out.loc[sessions[1], "spread"] == pytest.approx(1e-4)
    assert out.loc[sessions[1], "estimated_from"] == sessions[0]
    assert out.loc[sessions[2], "spread"] == pytest.approx(2e-4)


def test_the_first_session_has_no_spread():
    """There is no prior session to estimate from, so it must be dropped."""
    sessions = [pd.Timestamp(f"2005-01-0{d}") for d in (3, 4, 5)]
    frame = pd.DataFrame({
        "date": sessions, "symbol": ["A"] * 3, "spread": [1e-4, 2e-4, 3e-4],
        "source": ["roll"] * 3, "estimated_from": sessions})
    out = bs.lag_one_session(frame, sessions)
    assert sessions[0] not in set(out["date"])
    assert len(out) == 2


def test_lagging_skips_weekends_without_calendar_arithmetic():
    """Friday's estimate applies to Monday; no non-trading day is invented."""
    sessions = [pd.Timestamp("2005-01-07"), pd.Timestamp("2005-01-10")]
    frame = pd.DataFrame({
        "date": sessions, "symbol": ["A"] * 2, "spread": [1e-4, 2e-4],
        "source": ["roll"] * 2, "estimated_from": sessions})
    out = bs.lag_one_session(frame, sessions)
    assert list(out["date"]) == [pd.Timestamp("2005-01-10")]
    assert list(out["estimated_from"]) == [pd.Timestamp("2005-01-07")]


def test_lagging_keeps_every_symbol_on_a_day():
    sessions = [pd.Timestamp("2005-01-03"), pd.Timestamp("2005-01-04")]
    frame = pd.DataFrame({
        "date": [sessions[0]] * 3 + [sessions[1]] * 3,
        "symbol": ["A", "B", "C"] * 2,
        "spread": [1e-4] * 6, "source": ["roll"] * 6,
        "estimated_from": [sessions[0]] * 3 + [sessions[1]] * 3})
    out = bs.lag_one_session(frame, sessions)
    assert set(out["symbol"]) == {"A", "B", "C"}
    assert len(out) == 3


# ------------------------------ the lag must not cross a window boundary

def test_the_lag_does_not_reach_across_the_window_gap():
    """Pooling handed 2024-01-05 a spread measured on 2012-12-28.

    Eleven years stale, and every table charging trading costs read it.
    """
    sessions = [pd.Timestamp("2012-12-20"), pd.Timestamp("2012-12-28"),
                pd.Timestamp("2024-01-05"), pd.Timestamp("2024-02-13")]
    frame = pd.DataFrame({"date": sessions, "symbol": "A",
                          "spread": [1e-4, 2e-4, 3e-4, 4e-4],
                          "source": "roll", "estimated_from": sessions})
    out = bs.lag_within_windows(frame, sessions, "both").set_index("date")
    assert out.loc[pd.Timestamp("2012-12-28"), "estimated_from"] == sessions[0]
    assert out.loc[pd.Timestamp("2024-02-13"), "estimated_from"] == sessions[2]
    # The first day of each window has no predecessor inside its own window.
    assert pd.Timestamp("2024-01-05") not in out.index
    assert pd.Timestamp("2012-12-20") not in out.index


def test_a_single_window_lags_exactly_as_before():
    sessions = [pd.Timestamp("2005-01-03"), pd.Timestamp("2005-01-04")]
    frame = pd.DataFrame({"date": sessions, "symbol": "A", "spread": [1e-4, 2e-4],
                          "source": "roll", "estimated_from": sessions})
    out = bs.lag_within_windows(frame, sessions, "paper")
    assert list(out["date"]) == [sessions[1]]


def test_the_spread_file_is_named_per_window(tmp_path):
    assert bs.spreads_path(tmp_path, "paper").name == "spreads_daily.parquet"
    assert bs.spreads_path(tmp_path, "update").name == \
        "spreads_daily_update_window.parquet"


# ------------------------- date-keyed builders need every window's spreads

def _write_spreads(path, dates, spread):
    path.parent.mkdir(parents=True, exist_ok=True)
    pd.DataFrame({"date": dates, "symbol": "A", "spread": spread,
                  "source": "roll", "estimated_from": dates}).to_parquet(path)


def test_load_all_spreads_combines_both_windows(tmp_path):
    """build_characteristics read only the paper file before.

    The update window's days then had no spread, the liquidity split was
    missing for all of 2024, and Tables V and VI lost a column silently.
    """
    _write_spreads(bs.spreads_path(tmp_path, "paper"),
                   [pd.Timestamp("2005-01-04")], 1e-4)
    _write_spreads(bs.spreads_path(tmp_path, "update"),
                   [pd.Timestamp("2024-02-13")], 2e-4)
    out = bs.load_all_spreads(tmp_path)
    assert set(out["date"]) == {pd.Timestamp("2005-01-04"), pd.Timestamp("2024-02-13")}


def test_load_all_spreads_works_with_only_the_paper_window(tmp_path):
    """A pure replication checkout has no update file; that is not an error."""
    _write_spreads(bs.spreads_path(tmp_path, "paper"),
                   [pd.Timestamp("2005-01-04")], 1e-4)
    assert len(bs.load_all_spreads(tmp_path)) == 1


def test_overlapping_windows_raise_rather_than_keep_one_copy(tmp_path):
    day = pd.Timestamp("2005-01-04")
    _write_spreads(bs.spreads_path(tmp_path, "paper"), [day], 1e-4)
    _write_spreads(bs.spreads_path(tmp_path, "update"), [day], 2e-4)
    with pytest.raises(ValueError, match="windows overlap"):
        bs.load_all_spreads(tmp_path)


def test_no_spread_files_is_a_clear_error(tmp_path):
    with pytest.raises(SystemExit, match="no spread files"):
        bs.load_all_spreads(tmp_path)
