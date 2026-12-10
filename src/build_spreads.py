"""
Per-stock-day bid-ask spreads, the trading cost in Tables IV and V.

Why this module exists
----------------------
`sprd_{n,t}` appears twice in the paper's strategy: as the screen that decides
whether a stock is traded at all, `|f_{n,t}| > sprd_{n,t}` (Equation 17), and
as the cost subtracted from every trade (Equation 18). It is therefore not a
detail -- it sets both the turnover and the sign of the net return. The
paper's AR(3) strategy loses money *because of* the spread, so getting this
wrong changes the headline finding.

The paper uses the quoted bid-ask spread from TAQ. **We do not have quotes.**
`pull_taq_minute_bars.py` pulls the trades tape (`taqm_<year>.ctm_<yyyymmdd>`)
and aggregates to `close, open, volume, n_trades, vwap` -- no high, no low, no
NBBO. So the spread has to be estimated from the data we do have, or a quote
pull has to be added. This module makes that choice explicit and swappable
rather than burying a constant in the strategy code.

Estimators
----------
`roll` (default)
    Roll (1984): with a bid-ask bounce and no information, consecutive price
    changes have covariance `-s^2/4`, so the effective proportional spread is
    `s = 2 * sqrt(-cov(r_t, r_{t-1}))`. It needs nothing but the minute return
    panel we already build, which is why it is the default. Its known failure
    is that the covariance is often positive -- for those stock-days there is
    no estimate and `fallback_bps` is used instead; the exhibit reports how
    often that happened, because a high fallback rate means the table is
    really being driven by the constant.
`constant`
    A flat spread in basis points for every stock-day. Not a serious estimate;
    it exists so the strategy's sensitivity to the cost assumption can be
    measured, which given the above is a result worth reporting.
`crsp_quoted`
    Closing quoted spread `(ask - bid) / midpoint` from the CRSP daily file.
    This is the closest thing to the paper's measure that does not need a new
    TAQ pull, but it needs `dlybid` and `dlyask` added to `CRSP_DAILY_COLUMNS`
    in `pull_crsp_daily.py`, and it is a daily close snapshot standing in for
    an intraday series.

None of these is the paper's measure. Whichever is used is recorded in the
output file and printed into the LaTeX caption, so no table can quietly imply
we had quote data.

No look-ahead
-------------
A spread estimated from a whole day's returns and then applied to that same
day's trades would let the `|f| > sprd` screen peek at the future: the
strategy would decline to trade exactly the stocks that turned out noisy.
Every estimate here is therefore **lagged by one sampled session**. The
`date` column is the day the spread *applies to*; the estimate behind it
comes from the previous session *present in the panel*, named in
`estimated_from`.

That lag is not one calendar day. `PANEL_FREQUENCY` is `monthly`, so the
panel holds one randomly drawn trading day per month and the preceding
sampled session is roughly a month earlier. The screen therefore uses a
spread that is stale by about twenty-one sessions. This removes the
look-ahead, which is the point, but it is a weaker claim than a
previous-close lag and exhibits should say so rather than imply the spread
was measured next door to the trade. Run with `--same-day` to measure what
the lag costs. The first sampled day has no prior session and is dropped;
`table_strategy.py` skips that day rather than scoring it as a flat zero.

Schema of `_data/spreads/spreads_daily.parquet`:
    date, symbol, spread, source, estimated_from
where `spread` is the round-trip proportional cost in decimals (0.0005 = 5
basis points), on the same scale as a one-minute return, and `date` is the
session the spread is used in, not the session it was measured on.
"""

import argparse
from pathlib import Path

import numpy as np
import pandas as pd

import exhibits

SPREAD_DIR = "spreads"
SPREADS_FILENAME = "spreads_daily.parquet"

DEFAULT_FALLBACK_BPS = 5.0
MIN_RETURNS_FOR_ROLL = 60   # a day with fewer usable minutes gets no Roll estimate
COLUMNS = ["date", "symbol", "spread", "source", "estimated_from"]

SOURCE_NOTES = {
    "roll": ("Spreads are Roll (1984) effective spreads estimated from the minute "
             "return panel, not TAQ quoted spreads, which we do not have."),
    "constant": ("Spreads are a flat assumed cost for every stock-day, not an "
                 "estimate; this run measures sensitivity to the cost assumption."),
    "crsp_quoted": ("Spreads are CRSP closing quoted spreads, a daily snapshot "
                    "standing in for the paper's intraday TAQ quoted spread."),
}


def roll_spread(returns, min_obs=MIN_RETURNS_FOR_ROLL):
    """Roll (1984) effective proportional spread from one stock-day of returns.

    Returns NaN when there are too few observations or when the first-order
    autocovariance is non-negative, which is the estimator's well-known
    failure mode rather than a bug to paper over.
    """
    r = np.asarray(returns, dtype="float64")
    r = r[np.isfinite(r)]
    if len(r) < min_obs:
        return np.nan
    cov = np.cov(r[1:], r[:-1], ddof=1)[0, 1]
    if cov >= 0:
        return np.nan
    return float(2.0 * np.sqrt(-cov))


def spreads_from_panel(panel, date, fallback_bps=DEFAULT_FALLBACK_BPS,
                       min_obs=MIN_RETURNS_FOR_ROLL):
    """Roll spreads for every stock in one day's return panel.

    Parameters
    ----------
    panel : pandas.DataFrame
        Wide (minutes x symbols) returns as written by `build_minute_panel.py`.
    date : datetime-like
        The trading day.
    fallback_bps : float
        Used where the Roll estimate is undefined.

    Returns
    -------
    pandas.DataFrame
        Columns `date`, `symbol`, `spread`, `source`, where `source` is
        `"roll"` or `"roll_fallback"` per row, so the fallback rate is
        recoverable from the file.
    """
    fallback = fallback_bps / 10_000.0
    rows = []
    for symbol in panel.columns:
        estimate = roll_spread(panel[symbol].to_numpy(), min_obs=min_obs)
        if np.isfinite(estimate):
            rows.append((pd.Timestamp(date), symbol, estimate, "roll",
                         pd.Timestamp(date)))
        else:
            rows.append((pd.Timestamp(date), symbol, fallback, "roll_fallback",
                         pd.Timestamp(date)))
    return pd.DataFrame(rows, columns=COLUMNS)


def constant_spreads(symbols, date, bps):
    """A flat spread for every symbol on one day."""
    return pd.DataFrame({
        "date": pd.Timestamp(date), "symbol": list(symbols),
        "spread": bps / 10_000.0, "source": "constant",
        "estimated_from": pd.Timestamp(date)})


def crsp_quoted_spreads(crsp):
    """Closing quoted spread `(ask - bid) / midpoint` from the CRSP daily file.

    Expects columns `dlycaldt`, `symbol`, `dlybid`, `dlyask`. Rows with a
    missing or crossed quote are dropped rather than clipped, so a caller can
    see the coverage it actually got.
    """
    required = {"dlycaldt", "symbol", "dlybid", "dlyask"}
    missing = required - set(crsp.columns)
    if missing:
        raise ValueError(
            f"CRSP frame is missing {sorted(missing)}; add dlybid and dlyask to "
            "CRSP_DAILY_COLUMNS in pull_crsp_daily.py and re-pull")
    bid = pd.to_numeric(crsp["dlybid"], errors="coerce").abs()
    ask = pd.to_numeric(crsp["dlyask"], errors="coerce").abs()
    midpoint = (bid + ask) / 2.0
    spread = (ask - bid) / midpoint
    out = pd.DataFrame({
        "date": pd.to_datetime(crsp["dlycaldt"]), "symbol": crsp["symbol"],
        "spread": spread, "source": "crsp_quoted",
        "estimated_from": pd.to_datetime(crsp["dlycaldt"])})
    return out[np.isfinite(out["spread"]) & (out["spread"] > 0)].reset_index(drop=True)


def lag_one_session(frame, sessions):
    """Move each day's estimate forward to the next session in `sessions`.

    The estimate measured on one session becomes the spread used on the next
    session *that exists in the panel*, so no trade is screened by
    information from its own day. The first session in `sessions` has no
    predecessor and is dropped; the last session's estimate has nothing to
    apply to and is dropped too.

    "Next session" means next sampled session, not next calendar session.
    Under the committed `PANEL_FREQUENCY = "monthly"` the panel holds one day
    per month, so the spread applied to a day was measured about a month
    before it. Callers that describe this to a reader should say stale, not
    merely lagged.

    Parameters
    ----------
    frame : pandas.DataFrame
        Rows with `date` equal to the session the spread was measured on.
    sessions : sequence of pandas.Timestamp
        The trading days present, in order. Calendar arithmetic is not used,
        so a weekend, a holiday, or a month-long sampling gap is handled by
        whatever days exist.

    Returns
    -------
    pandas.DataFrame
        The same rows with `date` advanced to the following session and
        `estimated_from` holding the session the estimate came from.
    """
    sessions = sorted(pd.Timestamp(d) for d in sessions)
    next_session = {d: sessions[i + 1] for i, d in enumerate(sessions[:-1])}
    out = frame.copy()
    out["estimated_from"] = out["date"]
    out["date"] = out["estimated_from"].map(next_session)
    return out[out["date"].notna()].reset_index(drop=True)


def lag_within_windows(frame, sessions, window):
    """Lag by one session, never across a gap between sample windows.

    `lag_one_session` walks whatever days it is given, so pooling the paper
    sample with the update window hands the first update day a spread measured
    on the last paper day -- 2012-12-28 applied to 2024-01-05, eleven years
    stale. Lagging each window separately and then combining keeps the lag
    inside a sample, at the cost of dropping the first day of each window
    rather than only the first day overall.
    """
    if window != "both":
        return lag_one_session(frame, sessions)

    pieces = []
    for name in ("paper", "update"):
        days = exhibits.select_window(sessions, name, quiet=True)
        if not days:
            continue
        part = frame[frame["date"].isin(days)]
        if part.empty:
            continue
        pieces.append(lag_one_session(part, days))
    if not pieces:
        return frame.iloc[0:0]
    return pd.concat(pieces, ignore_index=True).sort_values(
        ["date", "symbol"], ignore_index=True)


def spreads_path(data_dir, window="paper"):
    """Path of the cached spread file for one sample window.

    The window is in the filename so that building the update window cannot
    overwrite the paper window's costs. Every table that charges trading costs
    reads this file, so an overwrite here would quietly change four exhibits.
    """
    return (Path(data_dir) / SPREAD_DIR
            / exhibits.windowed_name(SPREADS_FILENAME, window))


def load_spreads(data_dir, window="paper"):
    """Read the cached per-stock-day spreads for use by the exhibits."""
    path = spreads_path(data_dir, window)
    if not path.exists():
        raise SystemExit(
            f"no spread file at {path}; run `python src/build_spreads.py` first")
    frame = pd.read_parquet(path)
    frame["date"] = pd.to_datetime(frame["date"])
    return frame


def load_all_spreads(data_dir):
    """Every window's spreads in one frame, for date-keyed builders.

    An exhibit reads one window's file. A builder whose output is keyed by date
    -- `build_characteristics` -- needs every day it covers, and reading only
    the paper file leaves the update window's days with no spread. The
    liquidity split then comes out missing for the whole of 2024, because
    `median_split` will not invent a split on a day where every value is NaN.

    The windows are disjoint by construction, so a (date, symbol) appearing in
    two files would mean the windows overlap; that raises rather than keeping
    one copy silently.
    """
    frames = []
    for window in ("paper", "update"):
        path = spreads_path(data_dir, window)
        if path.exists():
            frame = pd.read_parquet(path)
            frame["date"] = pd.to_datetime(frame["date"])
            frames.append(frame)
    if not frames:
        raise SystemExit(
            f"no spread files under {Path(data_dir) / SPREAD_DIR}; run "
            "`python src/build_spreads.py` first")
    out = pd.concat(frames, ignore_index=True)
    if out.duplicated(["date", "symbol"]).any():
        raise ValueError("spread files from different windows share a "
                         "(date, symbol); the sample windows overlap")
    return out


def describe_source(data_dir, window="paper"):
    """A caption sentence naming the spread estimator actually used.

    Exhibits call this so the LaTeX they emit always states the trading-cost
    assumption, including the Roll fallback rate when that is what ran.
    """
    try:
        frame = load_spreads(data_dir, window)
    except SystemExit:
        return ""
    kinds = frame["source"].value_counts()
    base = kinds.index[0].split("_")[0]
    note = SOURCE_NOTES.get(base, "")
    fallback = kinds.get("roll_fallback", 0)
    if fallback:
        share = 100.0 * fallback / len(frame)
        note += (f" The Roll covariance was non-negative for {share:.1f}\\% of "
                 "stock-days, which fall back to a flat assumed spread.")
    return note


def main(argv=None):
    """Build per-stock-day spreads from the minute panel and cache them."""
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--data-dir", default=None)
    parser.add_argument("--method", choices=["roll", "constant"], default="roll")
    parser.add_argument("--fallback-bps", type=float, default=DEFAULT_FALLBACK_BPS,
                        help="spread used where the Roll estimate is undefined")
    parser.add_argument("--constant-bps", type=float, default=DEFAULT_FALLBACK_BPS)
    exhibits.add_window_argument(parser)
    parser.add_argument("--same-day", action="store_true",
                        help="do NOT lag by a session; introduces look-ahead and "
                             "is for measuring what the lag costs, not for results")
    args = parser.parse_args(argv)

    if args.data_dir:
        data_dir = Path(args.data_dir)
    else:
        from settings import config
        data_dir = Path(config("DATA_DIR"))

    files = sorted((data_dir / "minute_panel").glob("returns_*.parquet"))
    if not files:
        raise SystemExit(f"no minute panels in {data_dir / 'minute_panel'}")

    # Restrict to one sample window before lagging. Pooling matters more here
    # than in an exhibit that merely averages two samples together: the lag
    # walks whichever days are present, so with the paper's sample and the
    # 2024 update window in one list the first update day is handed a spread
    # estimated on the last paper day -- eleven years stale -- and every table
    # that charges trading costs inherits that row.
    wanted = set(exhibits.select_window(
        [pd.Timestamp(p.stem.removeprefix("returns_")) for p in files], args.window))
    files = [p for p in files
             if pd.Timestamp(p.stem.removeprefix("returns_")) in wanted]
    if not files:
        raise SystemExit(
            f"no minute panels inside the {args.window} window; "
            "pass --window to choose a different sample")
    print(exhibits.describe_window(
        args.window, [pd.Timestamp(p.stem.removeprefix("returns_")) for p in files]))

    frames = []
    for path in files:
        stamp = path.stem.removeprefix("returns_")
        date = pd.Timestamp(stamp)
        panel = pd.read_parquet(path)
        if args.method == "constant":
            frames.append(constant_spreads(panel.columns, date, args.constant_bps))
        else:
            frames.append(spreads_from_panel(panel, date,
                                             fallback_bps=args.fallback_bps))
    out = pd.concat(frames, ignore_index=True)
    if not args.same_day:
        sessions = [pd.Timestamp(p.stem.removeprefix("returns_")) for p in files]
        out = lag_within_windows(out, sessions, args.window)
        if out.empty:
            raise SystemExit(
                "lagging by one session left no spreads; at least two trading "
                "days of minute panels are needed (or pass --same-day)")

    path = spreads_path(data_dir, args.window)
    path.parent.mkdir(parents=True, exist_ok=True)
    out.to_parquet(path, index=False)
    counts = out["source"].value_counts().to_dict()
    fallback = 100.0 * counts.get("roll_fallback", 0) / len(out)
    print(f"wrote {len(out)} stock-day spreads to {path}")
    print(f"mean {out['spread'].mean() * 10_000:.2f} bps, "
          f"median {out['spread'].median() * 10_000:.2f} bps, "
          f"fallback {fallback:.1f}%; sources {counts}")
    if args.same_day:
        print("WARNING: --same-day spreads use the same session they screen, "
              "which lets the trading rule see the future. Diagnostics only.")


if __name__ == "__main__":
    main()
