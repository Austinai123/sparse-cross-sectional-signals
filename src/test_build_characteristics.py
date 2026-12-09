"""Tests for the per-stock-day characteristics and their median splits."""

import numpy as np
import pandas as pd
import pytest

import build_characteristics as bc

DAY = pd.Timestamp("2005-01-03")


def make_universe(n=5, date=DAY):
    return pd.DataFrame({
        "date": [date] * n,
        "symbol": [f"S{i:02d}" for i in range(n)],
        "market_cap": [10.0, 20.0, 30.0, 40.0, 50.0][:n],
        "volume": [100.0, 200.0, 300.0, 400.0, 500.0][:n],
        "siccd": [2011, 2013, 3714, 6021, 6022][:n],
    })


def make_side(column, values, n=5, date=DAY):
    return pd.DataFrame({"date": [date] * n,
                         "symbol": [f"S{i:02d}" for i in range(n)],
                         column: values[:n]})


# ------------------------------------------------------------- volatility

def test_daily_volatility_is_the_std_of_minute_returns():
    index = pd.date_range("2005-01-03 09:30", periods=100, freq="min")
    panel = pd.DataFrame({"A": np.linspace(-0.01, 0.01, 100)}, index=index)
    assert bc.daily_volatility(panel)["A"] == pytest.approx(panel["A"].std(ddof=1))


def test_thinly_traded_stocks_get_no_volatility():
    """Three observations must not make a stock look low-volatility."""
    index = pd.date_range("2005-01-03 09:30", periods=100, freq="min")
    panel = pd.DataFrame({"A": np.r_[[0.001] * 3, [np.nan] * 97]}, index=index)
    assert np.isnan(bc.daily_volatility(panel)["A"])


# ----------------------------------------------------------- median split

def test_median_split_labels_the_upper_half():
    frame = make_universe()
    frame["volatility"] = [1.0, 2.0, 3.0, 4.0, 5.0]
    frame["spread"] = [5.0, 4.0, 3.0, 2.0, 1.0]
    out = bc.median_split(frame)
    assert out["mktcap_high"].tolist() == [False, False, False, True, True]


def test_spread_low_is_inverted():
    """The paper's spread column is the liquid half, unlike the other three."""
    frame = make_universe()
    frame["volatility"] = [1.0, 2.0, 3.0, 4.0, 5.0]
    frame["spread"] = [5.0, 4.0, 3.0, 2.0, 1.0]
    out = bc.median_split(frame)
    assert out["spread_low"].tolist() == [False, False, False, True, True]
    # S04 has the smallest spread and the largest cap, so it is in both groups.
    assert bool(out.loc[4, "spread_low"]) and bool(out.loc[4, "mktcap_high"])


def test_a_constant_characteristic_has_no_split():
    """A flat spread must not put the whole market in the liquid half.

    `build_spreads.py --method constant` produces exactly this input, so a
    strict `<` against the median would report a confident zero for every
    spread_low cell rather than admitting there is no split to make.
    """
    frame = make_universe()
    frame["volatility"] = 1.0
    frame["spread"] = 2e-4          # identical for every stock
    out = bc.median_split(frame)
    assert out["spread_low"].isna().all()
    assert out["volatility_high"].isna().all()
    assert out["mktcap_high"].notna().all()   # market cap still varies


def test_a_missing_level_is_na_not_false():
    """`missing` must not masquerade as `below the median` in a regression."""
    frame = make_universe()
    frame["volatility"] = [1.0, 2.0, np.nan, 4.0, 5.0]
    frame["spread"] = [5.0, 4.0, 3.0, 2.0, 1.0]
    out = bc.median_split(frame)
    assert pd.isna(out.loc[2, "volatility_high"])
    assert out["volatility_high"].notna().sum() == 4


def test_the_split_is_taken_within_each_day():
    """A stock can be large on a day when the market is small, and vice versa."""
    day1 = make_universe(date=DAY)
    day2 = make_universe(date=pd.Timestamp("2005-01-04"))
    day2["market_cap"] = [1000.0, 2000.0, 3000.0, 4000.0, 5000.0]
    frame = pd.concat([day1, day2], ignore_index=True)
    frame["volatility"] = 1.0
    frame["spread"] = 1.0
    out = bc.median_split(frame)
    # S04 is above the median on both days even though day 2 is 100x larger.
    assert bool(out[(out["symbol"] == "S04")]["mktcap_high"].all())
    # Each day splits roughly in half rather than one day dominating.
    for _, group in out.groupby("date"):
        assert group["mktcap_high"].sum() == 2


def test_split_within_targets_uses_only_the_target_median():
    frame = make_universe()
    frame["volatility"] = 1.0
    frame["spread"] = 1.0
    targets = {DAY: {"S00", "S01"}}
    out = bc.median_split(frame, within="targets", subset_symbols=targets)
    # Median of the targets' caps (10, 20) is 15, so S01 upward is "high".
    assert out["mktcap_high"].tolist() == [False, True, True, True, True]


def test_split_within_targets_needs_the_subset():
    frame = make_universe()
    frame["volatility"] = 1.0
    frame["spread"] = 1.0
    with pytest.raises(ValueError, match="subset_symbols"):
        bc.median_split(frame, within="targets")


def test_unknown_split_basis_is_rejected():
    with pytest.raises(ValueError, match="unknown split basis"):
        bc.median_split(make_universe(), within="sideways")


# ------------------------------------------------------------------ build

def test_build_produces_the_documented_schema():
    out = bc.build(make_universe(),
                   make_side("volatility", [1.0, 2.0, 3.0, 4.0, 5.0]),
                   make_side("spread", [5e-4, 4e-4, 3e-4, 2e-4, 1e-4]))
    assert list(out.columns) == bc.COLUMNS
    assert len(out) == 5


def test_build_keeps_stocks_with_no_spread_estimate():
    """Dropping them would silently shrink the universe the splits are taken over."""
    out = bc.build(make_universe(),
                   make_side("volatility", [1.0, 2.0, 3.0, 4.0, 5.0]),
                   make_side("spread", [5e-4, 4e-4], n=2))
    assert len(out) == 5
    assert out["spread"].isna().sum() == 3


# --------------------------------------------------------------- industry

def test_industry_defaults_to_three_digit_sic():
    """The Table 7 note (p. 34) says 3-digit SIC, not the more usual 2-digit."""
    out = bc.industry_code(make_universe())
    assert out.tolist() == [201.0, 201.0, 371.0, 602.0, 602.0]


def test_three_digit_sic_separates_what_two_digit_merges():
    universe = make_universe()
    universe["siccd"] = [6021, 6021, 6099, 6099, 6082]
    three = bc.industry_code(universe, digits=3)
    two = bc.industry_code(universe, digits=2)
    assert two.nunique() == 1          # all "62" at two digits
    assert three.nunique() == 3        # 602, 609, 621 at three


def test_other_sic_granularities_are_available():
    assert bc.industry_code(make_universe(), digits=4).tolist() == [
        2011.0, 2013.0, 3714.0, 6021.0, 6022.0]
    assert bc.industry_code(make_universe(), digits=2).tolist() == [
        20.0, 20.0, 37.0, 60.0, 60.0]


def test_a_bad_sic_granularity_is_rejected():
    with pytest.raises(ValueError, match="digits must be"):
        bc.industry_code(make_universe(), digits=5)


def test_missing_sic_stays_missing():
    universe = make_universe()
    universe.loc[0, "siccd"] = None
    assert pd.isna(bc.industry_code(universe).iloc[0])


# ------------------------------------------------------------------- disk

def test_round_trip_through_parquet(tmp_path):
    out = bc.build(make_universe(),
                   make_side("volatility", [1.0, 2.0, 3.0, 4.0, 5.0]),
                   make_side("spread", [5e-4, 4e-4, 3e-4, 2e-4, 1e-4]))
    path = bc.characteristics_path(tmp_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    out.to_parquet(path, index=False)
    loaded = bc.load_characteristics(tmp_path)
    assert loaded["mktcap_high"].tolist() == out["mktcap_high"].tolist()


def test_load_explains_how_to_create_the_file(tmp_path):
    with pytest.raises(SystemExit, match="build_characteristics"):
        bc.load_characteristics(tmp_path)
