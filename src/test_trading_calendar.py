"""Unit tests for the trading calendar: which days are sampled, and their sessions.

The full and half-day session grids are tested in `test_build_minute_panel.py`,
and the update window's listed days in `test_exhibits.py`. What is left is the
paper window's monthly draw, which every exhibit and the cluster's LASSO output
depend on, and the two irregular sessions the module docstring names.
"""

import pandas as pd

from trading_calendar import panel_dates, session_bounds, session_minute_grid, trading_days

# The first sampled days, which `doit lasso_day` builds in its demo and which
# the reported LASSO output was produced for. If the draw changes, a fresh
# build no longer covers the days the reported results came from.
FIRST_SAMPLED_DAYS = ["2005-01-05", "2005-02-11", "2005-03-24"]


def test_monthly_sample_is_one_trading_day_in_each_month_of_the_paper_window():
    days = panel_dates(frequency="monthly")
    months = {(d.year, d.month) for d in days}
    trading = set(trading_days("2005-01-01", "2012-12-31"))

    assert len(days) == 96
    assert len(months) == 96, "two draws landed in the same month"
    assert min(months) == (2005, 1) and max(months) == (2012, 12)
    assert set(days) <= trading


def test_monthly_sample_is_fixed_by_the_committed_seed():
    """Everyone building this commit must get the same days."""
    days = panel_dates(frequency="monthly")
    assert days == panel_dates(frequency="monthly")
    assert [d.strftime("%Y-%m-%d") for d in days[:3]] == FIRST_SAMPLED_DAYS
    assert panel_dates(frequency="monthly", seed=1) != days


def test_monthly_sample_is_not_the_turn_of_the_month():
    """The day is drawn at random so the sample avoids the turn-of-the-month
    anomaly. Taking the first trading day would make every pick one; a random
    draw from about 21 days makes roughly one in 21 one."""
    days = panel_dates(frequency="monthly")
    trading = trading_days("2005-01-01", "2012-12-31")
    firsts = set(trading.groupby([trading.dt.year, trading.dt.month]).min())
    assert sum(d in firsts for d in days) < len(days) / 4


def test_irregular_sessions_come_from_the_exchange_calendar():
    """On 2005-06-01 the NYSE closed at 15:56; on 2006-12-27 it opened at 09:32."""
    assert session_bounds("2005-06-01")[1] == pd.Timestamp("2005-06-01 15:56")
    assert session_bounds("2006-12-27")[0] == pd.Timestamp("2006-12-27 09:32")
    assert len(session_minute_grid("2005-06-01")) == 386
    assert len(session_minute_grid("2006-12-27")) == 388
