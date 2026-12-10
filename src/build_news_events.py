"""
Build the news event sample for Table VII from 8-K filings.

Section 5.1 of the paper keeps Ravenpack news flashes that are about a firm's
revenues, novel, and timed during the trading day. We apply the same screens to
8-K filings, in the paper's order, and count what each removes:

 1. Revenue-related. The paper splits news into scheduled and unscheduled
    events. For 8-Ks the item numbers say what happened:
      - scheduled: item 2.02, results of operations (earnings), which firms
        announce on a calendar the market knows in advance;
      - unscheduled: items that can move revenue expectations without warning
        (1.01 and 1.02 material agreements, 2.01 acquisitions or disposals,
        2.05 restructuring costs, 2.06 impairments, 7.01 Regulation FD
        disclosures, 8.01 other events, which is where most press releases go);
      - everything else is dropped: governance (5.xx), auditor and accounting
        (4.xx), securities and financing (3.xx, 2.03-2.04), exhibits only (9.01).
    A filing listing both kinds counts as scheduled, because it is anchored to
    the earnings date the market expected.
 2. Novel. Dropped if the same stock (permno, so a company's share classes
    and joint filings are handled per stock) had another revenue-related 8-K
    in the previous 5 calendar days (5 x 24 hours before acceptance), at any
    time of day: an
    8 am earnings filing makes a 2 pm filing that day stale. So this screen runs
    on all revenue-related filings, before the trading-hours screen. Two
    filings in the same second count as one event.
 3. In the sample. The stock is in the universe (NYSE, priced at $5 or more)
    on the filing's day, which also drops weekend and holiday filings.
 4. During trading hours. The event minute (the acceptance time rounded down
    to the minute, so h = 0 is the bar containing the filing) is from 10:04 to
    15:59, as in the paper, and before the close on early-close days.

One difference from the paper to keep in mind when reading the results. A news
flash is a journalist's report, so for unscheduled news it can lag the actual
announcement by several minutes, which is the paper's explanation for the rise
in selections before h = 0. An 8-K is the company's own filing, and it often
comes after the company's press release. So with 8-Ks we would expect activity
before h = 0 for scheduled news too, whenever the filing follows the release.
"""

from pathlib import Path

import pandas as pd
import pandas_market_calendars as mcal

from pull_edgar_8k import DATA_DIR, load_edgar_8k_by_permno
from settings import START_DATE
from trading_calendar import EXCHANGE_CALENDAR, EXCHANGE_TIMEZONE

SCHEDULED_ITEMS = frozenset({"2.02"})
UNSCHEDULED_ITEMS = frozenset({"1.01", "1.02", "2.01", "2.05", "2.06", "7.01", "8.01"})
# Robustness subsets (Spyros's review of #12). Unscheduled news limited to the
# specific items, leaving out the 7.01 and 8.01 catch-alls; and earnings 8-Ks
# that arrive on the firm's quarterly cycle, i.e. 70 to 110 days after the
# stock's previous 2.02.
NARROW_UNSCHEDULED_ITEMS = frozenset({"1.01", "1.02", "2.01", "2.05", "2.06"})
CYCLE_DAYS = (70, 110)
NOVELTY_WINDOW = pd.Timedelta(days=5)
FIRST_EVENT_MINUTE = "10:04"
LAST_EVENT_MINUTE = "15:59"

EVENT_COLUMNS = [
    "permno", "symbol", "date", "event_minute", "accepted_et",
    "accession", "cik", "items", "kind", "narrow", "on_cycle",
]


def parse_items(items):
    """'2.02,9.01' -> {'2.02', '9.01'}."""
    return {item.strip() for item in str(items).split(",") if item.strip()}


def classify(items):
    """'scheduled', 'unscheduled', or None for an 8-K's item list."""
    found = parse_items(items)
    if found & SCHEDULED_ITEMS:
        return "scheduled"
    if found & UNSCHEDULED_ITEMS:
        return "unscheduled"
    return None


def revenue_related(filings):
    """Keep filings with a revenue-related item, labelled by kind and by the
    two robustness flags."""
    out = filings.assign(kind=filings["items"].map(classify))
    return label_robustness(out[out["kind"].notna()].copy())


def label_robustness(filings, cycle_days=CYCLE_DAYS):
    """Add two flags used for robustness checks in table_news.py.

    narrow: unscheduled news with one of the specific items, not only the 7.01
        or 8.01 catch-alls, which also carry dividends, investor presentations
        and conference notices.
    on_cycle: scheduled news whose stock filed its previous 2.02 between 70 and
        110 days earlier, i.e. one quarter on. A 2.02 off that pattern (a
        restatement, a preliminary result) is less likely to be scheduled. The
        previous 2.02 can be at any hour and need not pass the other screens.
        A stock's first 2.02 in the data cannot be checked and is not flagged.
    """
    items = filings["items"].map(parse_items)
    has_narrow = items.map(lambda found: bool(found & NARROW_UNSCHEDULED_ITEMS))
    out = filings.assign(narrow=(filings["kind"] == "unscheduled") & has_narrow,
                         on_cycle=False)
    earnings = out[out["kind"] == "scheduled"].sort_values(["permno", "accepted_et"])
    gap = earnings.groupby("permno")["accepted_et"].diff().dt.days
    lo, hi = cycle_days
    out.loc[earnings.index[(gap >= lo) & (gap <= hi)], "on_cycle"] = True
    return out


def novel(filings, window=NOVELTY_WINDOW, sample_start=START_DATE):
    """Drop a filing if its stock had another one within `window` before it.

    Filings in the first `window` of the data are dropped too, since their
    history cannot be checked.
    """
    df = filings.sort_values(["permno", "accepted_et", "accession"])
    gap = df.groupby("permno")["accepted_et"].diff()
    is_novel = gap.isna() | (gap > window)
    checkable = df["accepted_et"] >= pd.Timestamp(sample_start) + window
    return df[is_novel & checkable].copy()


def in_universe(filings, universe):
    """Keep filings whose stock is in the universe on the filing's day."""
    df = filings.assign(date=filings["accepted_et"].dt.normalize())
    eligible = universe[["date", "permno", "symbol"]].drop_duplicates(["date", "permno"])
    return df.merge(eligible, on=["date", "permno"], how="inner")


def session_closes(start, end, calendar_name=EXCHANGE_CALENDAR):
    """Closing time of each trading day from start to end, as naive Eastern
    timestamps indexed by date. Early closes (13:00) show up here."""
    schedule = mcal.get_calendar(calendar_name).schedule(start_date=start, end_date=end)
    close = pd.to_datetime(schedule["market_close"])
    if close.dt.tz is not None:
        close = close.dt.tz_convert(EXCHANGE_TIMEZONE).dt.tz_localize(None)
    close.index = pd.to_datetime(schedule.index).normalize()
    return close


def during_trading_hours(filings, first=FIRST_EVENT_MINUTE, last=LAST_EVENT_MINUTE):
    """Keep filings whose event minute is from `first` to `last` and before
    that day's close."""
    if filings.empty:
        return filings.assign(event_minute=pd.Series(dtype="datetime64[ns]"))
    df = filings.assign(event_minute=filings["accepted_et"].dt.floor("min"))
    clock = df["event_minute"].dt.strftime("%H:%M")
    closes = session_closes(df["date"].min(), df["date"].max())
    before_close = df["event_minute"] < df["date"].map(closes)
    return df[(clock >= first) & (clock <= last) & before_close].copy()


def build_news_events(filings, universe):
    """Apply the screens in order. Returns (events, attrition)."""
    steps = [("8-Ks attached to permnos", filings)]
    steps.append(("revenue-related item", revenue_related(steps[-1][1])))
    steps.append(("novel (no such 8-K in prior 5 days)", novel(steps[-1][1])))
    steps.append(("stock in universe that day", in_universe(steps[-1][1], universe)))
    steps.append(("10:04-15:59, before the close", during_trading_hours(steps[-1][1])))
    events = steps[-1][1][EVENT_COLUMNS].sort_values(["event_minute", "permno"])
    return events.reset_index(drop=True), event_attrition(steps)


def event_attrition(steps):
    """What each screen removed. Same layout as the universe attrition table,
    counting filings rather than stock-days."""
    rows, previous = [], None
    for name, frame in steps:
        n = len(frame)
        rows.append({
            "step": name,
            "filings": n,
            "stocks": frame["permno"].nunique(),
            "dropped": 0 if previous is None else previous - n,
            "pct_dropped": 0.0 if previous in (None, 0) else 100.0 * (previous - n) / previous,
        })
        previous = n
    return pd.DataFrame(rows)


def news_events_path(data_dir=DATA_DIR):
    return Path(data_dir) / "news_events.parquet"


def news_attrition_path(data_dir=DATA_DIR):
    return Path(data_dir) / "news_event_attrition.parquet"


def load_news_events(data_dir=DATA_DIR):
    return pd.read_parquet(news_events_path(data_dir))


def main():
    """Screen the 8-K filings into news events, write the events and the
    screen-by-screen attrition to DATA_DIR, and print a summary."""
    from build_universe import load_universe

    events, attrition = build_news_events(load_edgar_8k_by_permno(), load_universe())
    events.to_parquet(news_events_path(), index=False)
    attrition.to_parquet(news_attrition_path(), index=False)
    print(attrition.to_string(index=False))
    print()
    by_year = events.groupby([events["date"].dt.year, "kind"]).size().unstack(fill_value=0)
    print("events by year:")
    print(by_year.to_string())
    print(f"\nrobustness subsets: {int(events['narrow'].sum()):,} narrow unscheduled, "
          f"{int(events['on_cycle'].sum()):,} scheduled on the quarterly cycle")
    print(f"\nwritten to {news_events_path()}")


if __name__ == "__main__":
    main()
