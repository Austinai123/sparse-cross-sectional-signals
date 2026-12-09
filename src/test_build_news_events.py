"""
Unit tests for `build_news_events.py`, on made-up filings and universes.
"""

import pandas as pd

from build_news_events import (
    build_news_events,
    classify,
    during_trading_hours,
    in_universe,
    novel,
    revenue_related,
)

START = "2005-01-01"


def filings(rows):
    """(permno, accession, accepted, items) tuples -> filings attached to permnos."""
    return pd.DataFrame([
        {"cik": "0000000001", "accession": a, "form": "8-K",
         "filing_date": pd.Timestamp(t).normalize(), "accepted_et": pd.Timestamp(t),
         "items": items, "permno": p}
        for p, a, t, items in rows
    ])


def universe(rows):
    """(date, permno) tuples -> a universe."""
    return pd.DataFrame([
        {"date": pd.Timestamp(d), "permno": p, "symbol": f"S{p}"} for d, p in rows
    ])


def test_classify_items():
    assert classify("2.02,9.01") == "scheduled"
    assert classify("8.01,9.01") == "unscheduled"
    assert classify("1.01") == "unscheduled"
    assert classify("2.02,8.01") == "scheduled"  # anchored to the earnings date
    assert classify("5.02,9.01") is None          # officer change: governance
    assert classify("9.01") is None               # exhibits only
    assert classify("") is None


def test_revenue_related_keeps_and_labels():
    df = filings([
        (1, "earn", "2010-06-01 11:00", "2.02,9.01"),
        (1, "deal", "2010-06-15 11:00", "1.01"),
        (1, "ceo", "2010-06-20 11:00", "5.02"),
    ])
    out = revenue_related(df).set_index("accession")["kind"].to_dict()
    assert out == {"earn": "scheduled", "deal": "unscheduled"}


def test_novelty_uses_filings_outside_trading_hours():
    # An 8 am earnings filing makes the same stock's 2 pm filing stale, even
    # though only the 2 pm one could ever be an in-session event.
    df = revenue_related(filings([
        (1, "premarket", "2010-06-01 08:00", "2.02"),
        (1, "afternoon", "2010-06-01 14:00", "8.01"),
        (1, "next_week", "2010-06-08 14:00", "8.01"),  # 7 days later: novel
        (2, "other_stock", "2010-06-01 14:00", "8.01"),  # different stock: novel
    ]))
    assert sorted(novel(df, sample_start=START)["accession"]) == [
        "next_week", "other_stock", "premarket"]


def test_novelty_window_is_five_days_and_same_second_counts_once():
    df = revenue_related(filings([
        (1, "a", "2010-06-01 11:00", "8.01"),
        (1, "just_inside", "2010-06-06 10:59", "8.01"),   # 4d 23h 59m later
        (2, "b", "2010-06-01 11:00", "8.01"),
        (2, "just_outside", "2010-06-06 11:01", "8.01"),  # 5d 1m later
        (3, "twin_1", "2010-06-01 11:00", "8.01"),
        (3, "twin_2", "2010-06-01 11:00", "1.01"),         # same second
    ]))
    kept = set(novel(df, sample_start=START)["accession"])
    assert "just_inside" not in kept and "just_outside" in kept
    assert len(kept & {"twin_1", "twin_2"}) == 1


def test_first_days_of_data_cannot_be_checked_so_are_dropped():
    df = revenue_related(filings([
        (1, "too_early", "2005-01-04 11:00", "8.01"),
        (1, "fine", "2005-01-20 11:00", "8.01"),
    ]))
    assert novel(df, sample_start=START)["accession"].tolist() == ["fine"]


def test_universe_screen_matches_stock_and_day():
    df = filings([
        (1, "in", "2010-06-01 11:00", "8.01"),
        (1, "not_that_day", "2010-06-02 11:00", "8.01"),
        (2, "not_that_stock", "2010-06-01 11:00", "8.01"),
        (1, "saturday", "2010-06-05 11:00", "8.01"),
    ])
    uni = universe([("2010-06-01", 1), ("2010-06-02", 3)])
    out = in_universe(df, uni)
    assert out["accession"].tolist() == ["in"]
    assert out["symbol"].tolist() == ["S1"]


def test_trading_hours_edges_and_early_close():
    df = filings([
        (1, "10:03", "2010-06-01 10:03:59", "8.01"),
        (1, "10:04", "2010-06-01 10:04:00", "8.01"),
        (1, "15:59", "2010-06-01 15:59:59", "8.01"),
        (1, "16:00", "2010-06-01 16:00:00", "8.01"),
        # 2006-07-03 closed at 13:00, so 13:30 is after the close.
        (1, "early_close_12:30", "2006-07-03 12:30:00", "8.01"),
        (1, "early_close_13:30", "2006-07-03 13:30:00", "8.01"),
    ]).assign(date=lambda d: d["accepted_et"].dt.normalize())
    out = during_trading_hours(df)
    assert sorted(out["accession"]) == ["10:04", "15:59", "early_close_12:30"]
    # h = 0 is the bar containing the filing: the time rounded down.
    minute = out.set_index("accession").loc["15:59", "event_minute"]
    assert minute == pd.Timestamp("2010-06-01 15:59")


def test_build_runs_screens_in_order_and_counts_attrition():
    df = filings([
        (1, "event", "2010-06-01 11:00", "8.01"),
        (1, "governance", "2010-06-10 11:00", "5.02"),
        (1, "stale", "2010-06-02 11:00", "8.01"),
        (2, "not_in_universe", "2010-06-01 11:00", "8.01"),
        (3, "after_close", "2010-06-01 17:00", "2.02"),
    ])
    uni = universe([("2010-06-01", 1), ("2010-06-02", 1), ("2010-06-01", 3)])
    events, attrition = build_news_events(df, uni)
    assert events["accession"].tolist() == ["event"]
    assert events.loc[0, "kind"] == "unscheduled"
    assert attrition["filings"].tolist() == [5, 4, 3, 2, 1]
    assert attrition["dropped"].tolist() == [0, 1, 1, 1, 1]


def test_narrow_flag_marks_specific_unscheduled_items_only():
    df = revenue_related(filings([
        (1, "catch_all", "2010-06-01 11:00", "8.01,9.01"),
        (1, "deal", "2010-06-02 11:00", "1.01,9.01"),
        (1, "deal_and_pr", "2010-06-03 11:00", "1.01,8.01"),
        (1, "earnings_with_deal", "2010-06-04 11:00", "2.02,1.01"),  # scheduled
    ])).set_index("accession")["narrow"]
    assert df.to_dict() == {"catch_all": False, "deal": True, "deal_and_pr": True,
                            "earnings_with_deal": False}


def test_on_cycle_flag_needs_a_previous_earnings_filing_one_quarter_earlier():
    df = revenue_related(filings([
        (1, "q1", "2010-01-20 08:00", "2.02"),          # first: cannot be checked
        (1, "q2", "2010-04-21 12:00", "2.02"),          # 91 days later: on cycle
        (1, "restatement", "2010-05-10 12:00", "2.02"),  # 19 days later: off cycle
        (1, "q3", "2010-07-21 12:00", "2.02,9.01"),     # 72 days after the restatement
        (1, "deal", "2010-08-01 12:00", "1.01"),        # unscheduled: never on cycle
        (2, "other_stock", "2010-04-21 12:00", "2.02"),  # its own first 2.02
    ])).set_index("accession")["on_cycle"]
    assert df.to_dict() == {"q1": False, "q2": True, "restatement": False, "q3": True,
                            "deal": False, "other_stock": False}


def test_flags_survive_to_the_event_sample():
    df = filings([(1, "event", "2010-06-01 11:00", "1.01")])
    events, _ = build_news_events(df, universe([("2010-06-01", 1)]))
    assert bool(events.loc[0, "narrow"]) and not bool(events.loc[0, "on_cycle"])
