"""
Data validation for the sample screens: do they remove what we expect?

`test_build_universe.py` checks that each screen does what its code says on
inputs we made up. These check the screens' effect on the real CRSP data
against what we know independently: the paper's own count of about 2,000
stocks a day, and how rarely NYSE stocks trade below $5 or lack a ticker.

The bands were written down before the shares each screen removes were
computed, and each states the fact that justifies it. The one exception is the
final count, which the README already reported (1,962 a day) when this test
was written; its band comes from the paper, not from that number.

They need the pulled data on disk, so they skip rather than fail when it is
absent, as in CI.
"""

import pandas as pd
import pytest

from build_universe import attrition_path, load_attrition, universe_path
from settings import PAPER_END_DATE, PAPER_START_DATE
from trading_calendar import trading_days

# Section II.A: "roughly N = 2,000 NYSE-listed stocks". Ten percent either side.
# The paper's Table VI implies 2,191 (547,750 pairs over 250 targets), inside it.
PAPER_STOCKS_PER_DAY = 2_000
STOCKS_PER_DAY_BAND = (0.9 * PAPER_STOCKS_PER_DAY, 1.1 * PAPER_STOCKS_PER_DAY)

# Share of the previous step's stock-days each screen may remove. NYSE's own
# continued-listing floor is $1, and stocks below $5 are a small minority
# outside the 2008-09 crash, so the $5 screen should remove a few percent but
# never most of the sample. CRSP gives nearly every security a ticker, and the
# CRSP ticker equals TAQ's symbol root for nearly every stock, so the last two
# screens should remove little.
EXPECTED_SHARE_DROPPED = {
    "Previous close >= $5": (0.01, 0.15),
    "Has a CRSP ticker": (0.0, 0.01),
    "Matched to a TAQ symbol": (0.0, 0.05),
}

# Membership changes slowly: listings, delistings and stocks crossing $5. A day
# far below its neighbours means a day's data is missing, not a quiet market.
MIN_SHARE_OF_NEARBY_MEDIAN = 0.9
NEARBY_DAYS = 21


@pytest.fixture(scope="module")
def attrition():
    if not attrition_path().exists():
        pytest.skip("universe attrition record not on disk; run the pipeline first")
    return load_attrition(window="paper").set_index("step")


@pytest.fixture(scope="module")
def stocks_per_day():
    if not universe_path().exists():
        pytest.skip("universe not on disk; run the pipeline first")
    dates = pd.read_parquet(universe_path(), columns=["date"])["date"]
    dates = dates[dates.between(PAPER_START_DATE, PAPER_END_DATE)]
    return dates.value_counts().sort_index()


def test_universe_is_the_size_the_paper_reports(attrition):
    n_days = len(trading_days(PAPER_START_DATE, PAPER_END_DATE))
    per_day = attrition["stock_days"].iloc[-1] / n_days
    low, high = STOCKS_PER_DAY_BAND
    assert low <= per_day <= high, (
        f"{per_day:,.0f} stocks a day after every screen, outside [{low:,.0f}, "
        f"{high:,.0f}] around the paper's {PAPER_STOCKS_PER_DAY:,}")


@pytest.mark.parametrize("step", sorted(EXPECTED_SHARE_DROPPED))
def test_each_screen_removes_about_what_we_expect(attrition, step):
    assert step in attrition.index, f"no screen named {step!r} in the attrition record"
    position = attrition.index.get_loc(step)
    before = attrition["stock_days"].iloc[position - 1]
    share = 1 - attrition["stock_days"].iloc[position] / before
    low, high = EXPECTED_SHARE_DROPPED[step]
    assert low <= share <= high, (
        f"{step!r} removes {share:.1%} of stock-days, outside [{low:.0%}, {high:.0%}]")


def test_universe_has_every_trading_day_of_the_paper_sample(stocks_per_day):
    expected = set(trading_days(PAPER_START_DATE, PAPER_END_DATE))
    missing = sorted(expected - set(stocks_per_day.index))
    assert not missing, f"{len(missing)} trading days have no stocks, first {missing[:3]}"


def test_universe_size_has_no_unexplained_break(stocks_per_day):
    nearby = stocks_per_day.rolling(NEARBY_DAYS, center=True, min_periods=1).median()
    breaks = stocks_per_day[stocks_per_day < MIN_SHARE_OF_NEARBY_MEDIAN * nearby]
    assert breaks.empty, (
        f"{len(breaks)} days hold under {MIN_SHARE_OF_NEARBY_MEDIAN:.0%} of the stocks "
        f"of the days around them: {breaks.head().to_dict()}")
