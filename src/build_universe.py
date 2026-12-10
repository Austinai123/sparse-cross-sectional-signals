"""
Apply the paper's sample filters to decide which stocks are in on each day.

Section II.A of Chinco, Clark-Joseph and Ye (2019):
    "We obtain data on the one-minute returns of NYSE-listed stocks from the
     Trade and Quote (TAQ) database. Our sample includes every trading day from
     January 2005 to December 2012. We remove stocks with prices below $5 at
     the previous day's close."

So three screens: NYSE-listed, a security-type screen, and a previous close of
at least $5. The paper does not restrict to common stock, and says it has
"roughly N = 2,000 NYSE-listed stocks", so the security-type screen keeps
anything that trades like a stock -- common shares, ADRs, closed-end funds --
and drops only ETFs, preferreds, units and similar. A fourth is ours rather than the paper's: a stock is only usable if CRSP
can be matched to a TAQ symbol, because otherwise there are no prices to use.

Every screen is applied in sequence and counted, so `filter_attrition` reports
how many stock-days each one removes. That table is a deliverable: a screen
that removes far more or far less than expected is how you find out a filter is
wrong.
"""

from pathlib import Path

import pandas as pd

import exhibits
from settings import config

DATA_DIR = Path(config("DATA_DIR"))

MIN_PREVIOUS_CLOSE = 5.0

# Dual-class stocks share one CRSP ticker across two permnos, and TAQ separates
# them by sym_suffix. The obvious fix -- take the suffix from the WRDS link
# table -- is wrong: that suffix can name a *preferred* issue rather than a
# share class. Constellation Brands resolves to 'STZ PRA', whose TAQ volume on
# 2005-01-03 is 5,400 shares against CRSP's 535,200, because PR means preferred.
# Rather than silently attach the wrong security's prices, these stock-days are
# dropped. They are 1.7% of the sample, and the attrition table reports them.
# Set True only with a volume reconciliation in place to verify each match.
RESOLVE_DUAL_CLASS = False

# CRSP CIZ codes for the securities that count as "NYSE-listed stocks".
#
# The paper never says it restricts to common stock, and its count of roughly
# 2,000 stocks a day is well above the 1,394 that ordinary US common stock
# gives (share codes 10 and 11 in the older SIZ format). So the screen is
# deliberately wide: common shares of any issuer, US or foreign, plus ADRs and
# closed-end funds. Each column is screened independently, so a security must
# match one allowed value in every column.
#
#   sharetype        NS ordinary shares, AD ADRs
#   securitytype     EQTY equity, FUND funds (narrowed to closed-end below)
#   securitysubtype  COM common, CEF closed-end fund; ETFs ('ETF') are dropped,
#                    since they track baskets of the stocks already in the
#                    cross-section rather than being separate predictors
#
# No issuertype or usincflg screen: REITs, foreign issuers and every other
# issuer type stay in. Measured over 2005-2012 this gives 2,015 stocks a day
# after the $5 screen and 1,962 after the TAQ match, against the paper's 2,000.
#
# sharetype deliberately excludes 'SB' (shares of beneficial interest), which is
# how CRSP codes about half of NYSE closed-end funds and fifty REITs. Including
# it would give 2,266 a day and overshoot the paper.
SECURITY_TYPE_FILTERS = {
    "sharetype": ["NS", "AD"],
    "securitytype": ["EQTY", "FUND"],
    "securitysubtype": ["COM", "CEF"],
}

UNIVERSE_COLUMNS = [
    "date",
    "permno",
    "symbol",
    "sym_root",
    "sym_suffix",
    "ticker",
    "prev_close",
    "market_cap",
    "volume",
    "siccd",
    "match_method",
]


def apply_security_type_filter(crsp, filters=SECURITY_TYPE_FILTERS):
    """Keep common shares, ADRs and closed-end funds; drop ETFs and the rest."""
    mask = pd.Series(True, index=crsp.index)
    for column, allowed in filters.items():
        mask &= crsp[column].isin(allowed)
    return crsp[mask]


def apply_price_filter(crsp, min_previous_close=MIN_PREVIOUS_CLOSE):
    """Keep stocks whose previous close was at least `min_previous_close`.

    CRSP reports a negative price when the value is a bid-ask midpoint rather
    than a trade. The sign is a flag, not a price, so compare on magnitude.
    Rows with no previous price at all (a stock's first day) are dropped.
    """
    prev = pd.to_numeric(crsp["dlyprevprc"], errors="coerce").abs()
    return crsp[prev.notna() & (prev >= min_previous_close)]


def _one_suffix_per_stock_day(link):
    """Reduce the link to at most one share-class suffix per (date, permno).

    The link can list several TAQ symbols for one permno on one day, e.g. the
    common stock `NFS` and its preferred `NFS PRA`. Merged as is, it copies
    the CRSP row once per symbol. Preferred lines (suffix starting "PR") are
    not the share class we want, and a permno still left with more than one
    suffix is ambiguous, so it gets none and stays unresolved.
    """
    suffix = link[["date", "permno", "sym_suffix"]].rename(
        columns={"date": "dlycaldt", "sym_suffix": "link_suffix"})
    suffix["link_suffix"] = suffix["link_suffix"].fillna("").astype(str).str.strip()
    suffix = suffix[~suffix["link_suffix"].str.startswith("PR")].drop_duplicates()
    n = suffix.groupby(["dlycaldt", "permno"])["link_suffix"].transform("size")
    return suffix[n == 1]


def attach_taq_symbols(crsp, link, resolve_dual_class=RESOLVE_DUAL_CLASS):
    """Map each CRSP stock-day to its TAQ symbol.

    The primary key is the CRSP ticker, which equals TAQ's `sym_root` for
    99.9% of eligible NYSE stock-days. WRDS also ships a permno-to-symbol link
    table, but its daily version is missing whole categories of stock -- every
    REIT, and most closed-end funds and ADRs, including names as large as
    Simon Property and AvalonBay -- so using it as the primary match silently
    drops 37% of the widened sample (9% back when the universe was common
    stock only).

    The ticker is not unique for dual-class stocks: Berkshire, Brown-Forman,
    Molson Coors and about a dozen others have two permnos sharing one ticker,
    which TAQ separates by `sym_suffix`. Those are 1.3% of ticker-days, costing
    2.7% of stock-days, and are dropped by default; see RESOLVE_DUAL_CLASS.

    Adds `match_method` so the attrition table can report how each stock-day
    was matched rather than treating all matches as equally reliable.
    """
    crsp = crsp.copy()
    crsp["ticker"] = crsp["ticker"].fillna("").astype(str).str.strip()

    # A ticker is ambiguous on a day if more than one permno claims it.
    per_ticker = (
        crsp[crsp["ticker"] != ""]
        .groupby(["dlycaldt", "ticker"])["permno"]
        .transform("nunique")
    )
    crsp["ticker_is_unique"] = per_ticker.reindex(crsp.index).fillna(0).eq(1)

    # Share class from the link table, for the ambiguous ones. The link is only
    # a tie-breaker, so an empty or absent one must still leave ticker matching
    # working rather than raising.
    # Skipped entirely when dual-class resolution is off, since nothing reads it.
    if (not resolve_dual_class or link is None or link.empty
            or "sym_suffix" not in link.columns):
        crsp["link_suffix"] = ""
    else:
        crsp = crsp.merge(_one_suffix_per_stock_day(link),
                          on=["dlycaldt", "permno"], how="left")
    crsp["link_suffix"] = crsp["link_suffix"].fillna("").astype(str).str.strip()

    unique = crsp["ticker_is_unique"]
    resolved = (
        ~unique & (crsp["link_suffix"] != "")
        if resolve_dual_class
        else pd.Series(False, index=crsp.index)
    )

    crsp["sym_root"] = crsp["ticker"]
    crsp["sym_suffix"] = ""
    crsp.loc[resolved, "sym_suffix"] = crsp.loc[resolved, "link_suffix"]

    crsp["match_method"] = "unresolved"
    crsp.loc[unique, "match_method"] = "ticker"
    crsp.loc[resolved, "match_method"] = "ticker+share_class"

    crsp["symbol"] = (crsp["sym_root"] + " " + crsp["sym_suffix"]).str.strip()
    crsp.loc[crsp["match_method"] == "unresolved", "symbol"] = ""
    if crsp.duplicated(["dlycaldt", "permno"]).any():
        raise ValueError("attach_taq_symbols produced duplicate (date, permno) rows")
    return crsp.drop(columns=["ticker_is_unique", "link_suffix"])


def build_universe(
    crsp,
    link,
    min_previous_close=MIN_PREVIOUS_CLOSE,
    security_type_filters=SECURITY_TYPE_FILTERS,
):
    """Build the eligible universe and the filter attrition record.

    Parameters
    ----------
    crsp : pandas.DataFrame
        CRSP daily stock file from `pull_crsp_daily`, already restricted to
        NYSE.
    link : pandas.DataFrame
        CRSP-TAQ link from `pull_taq_crsp_link`.
    min_previous_close : float
        The paper's $5 screen.
    security_type_filters : dict
        CRSP CIZ codes defining which securities count as stocks.

    Returns
    -------
    universe : pandas.DataFrame
        One row per eligible stock-day, columns UNIVERSE_COLUMNS.
    attrition : pandas.DataFrame
        One row per sample window and screen, with the stock-days and stocks
        surviving it (see `attrition_by_window`).
    """
    steps = [("NYSE-listed stock-days (CRSP)", crsp)]

    stocks = apply_security_type_filter(crsp, filters=security_type_filters)
    steps.append(("Common shares, ADRs and closed-end funds", stocks))

    priced = apply_price_filter(stocks, min_previous_close=min_previous_close)
    steps.append((f"Previous close >= ${min_previous_close:,.0f}", priced))

    has_ticker = priced[priced["ticker"].notna() & (priced["ticker"] != "")]
    steps.append(("Has a CRSP ticker", has_ticker))

    linked = attach_taq_symbols(has_ticker, link)
    matched = linked[linked["symbol"] != ""]
    steps.append(("Matched to a TAQ symbol", matched))

    attrition = attrition_by_window(steps)

    universe = matched.rename(
        columns={
            "dlycaldt": "date",
            "dlyprevprc": "prev_close",
            "dlycap": "market_cap",
            "dlyvol": "volume",
        }
    )
    universe["prev_close"] = universe["prev_close"].abs()
    universe = universe[UNIVERSE_COLUMNS].sort_values(["date", "permno"])
    return universe.reset_index(drop=True), attrition


def filter_attrition(steps):
    """Count what each screen removed.

    Parameters
    ----------
    steps : list of (str, DataFrame)
        Screen name and the data surviving it, in order.

    Returns
    -------
    pandas.DataFrame
        Columns: step, stock_days, stocks, dropped, pct_dropped.
    """
    rows = []
    previous = None
    for name, frame in steps:
        n = len(frame)
        rows.append(
            {
                "step": name,
                "stock_days": n,
                "stocks": frame["permno"].nunique(),
                "dropped": 0 if previous is None else previous - n,
                "pct_dropped": 0.0
                if previous in (None, 0)
                else 100.0 * (previous - n) / previous,
            }
        )
        previous = n
    return pd.DataFrame(rows)


ATTRITION_WINDOWS = ("paper", "update")


def attrition_by_window(steps, windows=ATTRITION_WINDOWS):
    """`filter_attrition` run separately for each sample window.

    The universe covers every date we pulled, now the paper's 2005-2012 and the
    2024 update window. Counted over the whole universe, the attrition table
    and its stocks-per-day figure mix the two, and the paper's sample is what
    they are compared against. A window with no CRSP rows is left out.

    Returns the `filter_attrition` columns plus a leading `window` column.
    """
    # Only the date and permno are counted; slicing the full CRSP frames once
    # per window and step runs a 16 GB machine out of memory.
    slim = [(name, frame[["dlycaldt", "permno"]]) for name, frame in steps]
    frames = []
    for window in windows:
        start, end = exhibits.window_bounds(window)
        part = [(name, frame[pd.to_datetime(frame["dlycaldt"]).between(start, end)])
                for name, frame in slim]
        if part and len(part[0][1]):
            frames.append(filter_attrition(part).assign(window=window))
    columns = ["window", "step", "stock_days", "stocks", "dropped", "pct_dropped"]
    if not frames:
        return pd.DataFrame(columns=columns)
    return pd.concat(frames, ignore_index=True)[columns]


def universe_path(data_dir=DATA_DIR):
    """Path the universe is written to."""
    return Path(data_dir) / "universe.parquet"


def attrition_path(data_dir=DATA_DIR):
    """Path the filter attrition record is written to."""
    return Path(data_dir) / "universe_attrition.parquet"


def load_universe(data_dir=DATA_DIR):
    """Read back the universe."""
    return pd.read_parquet(universe_path(data_dir))


def load_attrition(data_dir=DATA_DIR, window="paper"):
    """Read back one sample window's filter attrition record."""
    attrition = pd.read_parquet(attrition_path(data_dir))
    if "window" not in attrition.columns:
        raise SystemExit(
            f"{attrition_path(data_dir)} predates the per-window attrition "
            "record; rerun build_universe.py")
    part = attrition[attrition["window"] == window]
    if part.empty:
        raise SystemExit(f"no attrition rows for the {window} window; does the "
                         "universe cover it?")
    return part.drop(columns="window").reset_index(drop=True)


def symbols_on(date, universe):
    """TAQ symbols eligible on one trading day, for restricting a TAQ pull."""
    day = pd.Timestamp(date).normalize()
    return sorted(universe.loc[universe["date"] == day, "sym_root"].unique())


def main():
    """Build the universe from the cached CRSP pulls and write it to DATA_DIR."""
    from pull_crsp_daily import load_crsp_daily, load_taq_crsp_link

    crsp = load_crsp_daily()
    link = load_taq_crsp_link()
    universe, attrition = build_universe(crsp, link)

    universe_path().parent.mkdir(parents=True, exist_ok=True)
    universe.to_parquet(universe_path(), index=False)
    attrition.to_parquet(attrition_path(), index=False)

    per_day = universe.groupby("date")["permno"].size()
    for window, part in attrition.groupby("window", sort=False):
        start, end = exhibits.window_bounds(window)
        days = per_day[(per_day.index >= start) & (per_day.index <= end)]
        print(f"\n{window} window:")
        print(part.drop(columns="window").to_string(index=False))
        print(f"{days.sum():,} stock-days over {len(days):,} trading days, "
              f"{days.mean():.0f} stocks per day on average")
    print(f"\nuniverse: {len(universe):,} stock-days, "
          f"{universe['permno'].nunique():,} stocks; written to {universe_path()}")


if __name__ == "__main__":
    main()
