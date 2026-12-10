"""
Pull the CRSP daily stock file and the CRSP-TAQ symbol link.

CRSP defines *which* stocks are in the sample; TAQ supplies their prices. This
module pulls both pieces and writes them to disk. The filters that turn them
into the paper's universe live in `build_universe.py`.

Two tables:
 - `crsp.dsf_v2` is the CRSP daily stock file in CIZ format. `dlyprevprc` is
   the previous trading day's price, which is exactly the paper's $5 screen.
 - `wrdsapps_link_crsp_taqm.taqmclink` maps permno to a TAQ sym_root/sym_suffix
   for each day, which is how a CRSP stock is matched to its TAQ prices. It
   starts 2003-09-10.

Only `primaryexch = 'N'` (NYSE) is filtered in SQL, because that is the paper's
stated scope. Share-type filters are applied in `build_universe.py` so they
show up in the filter attrition table rather than disappearing into a WHERE
clause.

Chunked pulls: asking WRDS for twenty years of daily data in one query makes
the server drop the connection ("server closed the connection unexpectedly").
Both pulls therefore request one date window at a time (a year for CRSP, a
quarter for the much larger link table), retry a failed window after a pause
with a fresh connection, and concatenate the windows. The result is identical
to a single query; only the transport changes.
"""

import time
from pathlib import Path

import pandas as pd
import wrds
from sqlalchemy.exc import InterfaceError, OperationalError

from settings import END_DATE, START_DATE, config

DATA_DIR = Path(config("DATA_DIR"))
WRDS_USERNAME = config("WRDS_USERNAME", default="")

CRSP_DAILY_COLUMNS = """
    permno, dlycaldt, ticker, primaryexch, sharetype, securitytype,
    securitysubtype, issuertype, usincflg, siccd,
    dlyprc, dlyprevprc, dlyclose, dlyopen, dlyvol, dlynumtrd,
    dlycap, shrout, dlyret, dlydelflg
"""

CRSP_CHUNK_MONTHS = 12  # one year of NYSE stock-days is a few hundred thousand rows
LINK_CHUNK_MONTHS = 3  # the link table covers every CRSP stock, so it is larger
MAX_ATTEMPTS = 5
RETRY_WAIT_SECONDS = 20
# Dropped connections surface as these; anything else (bad SQL) fails at once.
RETRYABLE_ERRORS = (OperationalError, InterfaceError)


def _pause(seconds):
    """Sleep between retries (a function so tests can replace it)."""
    time.sleep(seconds)


def _connect(wrds_username, db):
    """Open a WRDS connection unless one was passed in."""
    if db is not None:
        return db, False
    if not wrds_username:
        raise ValueError(
            "No WRDS username. Set WRDS_USERNAME in .env (see .env.example) "
            "or pass wrds_username=."
        )
    return wrds.Connection(wrds_username=wrds_username), True


def date_chunks(start_date, end_date, months):
    """Split [start_date, end_date] into consecutive windows of `months` months.

    Windows are inclusive on both ends, contiguous and non-overlapping, and the
    last one is cut off at `end_date`.

    Examples
    --------
    >>> [(a.date().isoformat(), b.date().isoformat())
    ...  for a, b in date_chunks("2005-01-01", "2006-06-30", 12)]
    [('2005-01-01', '2005-12-31'), ('2006-01-01', '2006-06-30')]
    """
    start = pd.Timestamp(start_date).normalize()
    end = pd.Timestamp(end_date).normalize()
    chunks = []
    low = start
    while low <= end:
        high = min(low + pd.DateOffset(months=months) - pd.Timedelta(days=1), end)
        chunks.append((low, high))
        low = high + pd.Timedelta(days=1)
    return chunks


class _Session:
    """A WRDS connection that retries dropped queries on a fresh connection."""

    def __init__(self, wrds_username, db):
        self.wrds_username = wrds_username
        self.db, self.owns_db = _connect(wrds_username, db)

    def raw_sql(self, query, date_cols, max_attempts=MAX_ATTEMPTS,
                wait_seconds=RETRY_WAIT_SECONDS):
        """Run one query, retrying dropped connections with growing pauses."""
        for attempt in range(1, max_attempts + 1):
            try:
                return self.db.raw_sql(query, date_cols=date_cols)
            except RETRYABLE_ERRORS as error:
                if attempt == max_attempts:
                    raise
                wait = wait_seconds * attempt
                print(f"  WRDS dropped the connection ({type(error).__name__}); "
                      f"retry {attempt}/{max_attempts - 1} in {wait}s")
                _pause(wait)
                self._reconnect()

    def _reconnect(self):
        """Replace a dead connection if we know how to make a new one."""
        if not self.wrds_username:
            return  # connection was passed in; all we can do is retry on it
        try:
            self.db.close()
        except Exception:
            pass  # the connection is already dead
        self.db = wrds.Connection(wrds_username=self.wrds_username)
        self.owns_db = True

    def close(self):
        """Close the connection if this session opened it."""
        if self.owns_db:
            try:
                self.db.close()
            except Exception:
                pass  # already dead after a dropped connection; nothing to release


def _pull_in_chunks(build_query, date_col, start_date, end_date, months,
                    wrds_username, db, transform=None):
    """Run `build_query(low, high)` for each window and concatenate the rows.

    `transform` is applied to each window *before* the windows are joined.
    That matters for the link table: it is the whole CRSP cross-section, so a
    multi-year pull runs to tens of millions of rows, and a `.astype(str)` over
    the concatenated frame materialises that many Python string objects at
    once. Doing the same work per window keeps peak memory to one window's
    worth. A full-span link pull died here with a MemoryError at 26.1M rows.
    """
    session = _Session(wrds_username, db)
    frames = []
    try:
        windows = date_chunks(start_date, end_date, months)
        for number, (low, high) in enumerate(windows, start=1):
            frame = session.raw_sql(build_query(low, high), date_cols=[date_col])
            print(f"  window {number}/{len(windows)} "
                  f"{low.date()} to {high.date()}: {len(frame):,} rows")
            if transform is not None and not frame.empty:
                frame = transform(frame)
            frames.append(frame)
    finally:
        session.close()
    non_empty = [frame for frame in frames if not frame.empty]
    return pd.concat(non_empty or frames[:1], ignore_index=True)


def build_crsp_query(low, high, exchange="N"):
    """SQL for one window of the CRSP daily stock file."""
    return f"""
        SELECT {CRSP_DAILY_COLUMNS}
        FROM crsp.dsf_v2
        WHERE dlycaldt BETWEEN '{pd.Timestamp(low).date()}'
                           AND '{pd.Timestamp(high).date()}'
          AND primaryexch = '{exchange}'
        ORDER BY dlycaldt, permno
    """


def build_link_query(low, high):
    """SQL for one window of the CRSP-TAQ link table."""
    return f"""
        SELECT date, sym_root, sym_suffix, permno, ticker, match_lvl
        FROM wrdsapps_link_crsp_taqm.taqmclink
        WHERE date BETWEEN '{pd.Timestamp(low).date()}'
                       AND '{pd.Timestamp(high).date()}'
        ORDER BY date, permno
    """


def pull_crsp_daily(
    start_date=START_DATE,
    end_date=END_DATE,
    exchange="N",
    wrds_username=WRDS_USERNAME,
    db=None,
    chunk_months=CRSP_CHUNK_MONTHS,
):
    """Pull NYSE rows of the CRSP daily stock file.

    Parameters
    ----------
    start_date, end_date : datetime-like
        Inclusive date range. Defaults are the committed constants in
        settings.py.
    exchange : str
        CRSP `primaryexch` code. 'N' is NYSE.
    wrds_username : str
        WRDS login, read from .env by default.
    db : wrds.Connection, optional
        Reuse an open connection.
    chunk_months : int
        Months of data requested per query (see module docstring).

    Returns
    -------
    pandas.DataFrame
        One row per stock-day.
    """
    df = _pull_in_chunks(
        lambda low, high: build_crsp_query(low, high, exchange=exchange),
        "dlycaldt", start_date, end_date, chunk_months, wrds_username, db,
    )
    df["permno"] = df["permno"].astype("int64")
    return df


def pull_taq_crsp_link(
    start_date=START_DATE,
    end_date=END_DATE,
    wrds_username=WRDS_USERNAME,
    db=None,
    chunk_months=LINK_CHUNK_MONTHS,
):
    """Pull the daily CRSP-to-TAQ symbol link.

    `match_lvl` records how the match was made; level 1 is a direct CUSIP
    match. The column is kept so `build_universe.py` can report it rather than
    trusting every match equally.

    Returns
    -------
    pandas.DataFrame
        Columns date, sym_root, sym_suffix, permno, ticker, match_lvl.
    """
    return _pull_in_chunks(
        build_link_query, "date", start_date, end_date, chunk_months,
        wrds_username, db, transform=_clean_link_symbols,
    )


def _clean_link_symbols(df):
    """Normalise one window of the link table: int permno and a TAQ `symbol`.

    TAQ writes a root and an optional suffix; the paper's symbol is the two
    joined and trimmed, so a stock with no suffix keeps its bare root. The
    `fillna("")` before the join is load-bearing -- in pandas `"IBM" + " " +
    NaN` is NaN, and most stocks have no suffix, so without it the majority of
    symbols would come back missing rather than merely untidy.
    """
    df = df.copy()
    df["permno"] = df["permno"].astype("int64")
    df["sym_root"] = df["sym_root"].fillna("").astype(str).str.strip()
    df["sym_suffix"] = df["sym_suffix"].fillna("").astype(str).str.strip()
    df["symbol"] = (df["sym_root"] + " " + df["sym_suffix"]).str.strip()
    return df


PULL_WINDOWS = ("paper", "update")


def _windowed(filename, window):
    """`crsp_daily.parquet` -> `crsp_daily_update_window.parquet`, etc."""
    import exhibits

    return exhibits.windowed_name(filename, window)


def crsp_daily_path(data_dir=DATA_DIR, window="paper"):
    """Path one sample window's CRSP daily file is written to."""
    return Path(data_dir) / _windowed("crsp_daily.parquet", window)


def taq_crsp_link_path(data_dir=DATA_DIR, window="paper"):
    """Path one sample window's CRSP-TAQ link is written to.

    Per window, not one file for the whole span. The link is the entire CRSP
    cross-section, so a single 2005-2025 file is tens of millions of rows --
    the full-span pull died with a MemoryError at 26.1M -- and with only one
    path, pulling the update window would overwrite the paper window's link.
    """
    return Path(data_dir) / _windowed("taq_crsp_link.parquet", window)


def _load_all_windows(path_for, data_dir, date_col, what):
    """Read every window's file that exists and combine them.

    `build_universe` is keyed by date and should cover every day we have, so
    it reads all windows; the exhibits then take their own window from the
    universe. The windows are disjoint by construction, so a date present in
    two files means they overlap, and that raises rather than keeping one copy.
    """
    frames = []
    for window in PULL_WINDOWS:
        path = path_for(data_dir, window)
        if path.exists():
            frames.append(pd.read_parquet(path))
    if not frames:
        raise SystemExit(
            f"no {what} file under {Path(data_dir)}; run "
            "`python src/pull_crsp_daily.py --window paper` first")
    if len(frames) > 1:
        days = [set(pd.to_datetime(frame[date_col]).dt.normalize()) for frame in frames]
        if days[0] & days[1]:
            raise ValueError(f"{what} files from different windows share dates; "
                             "the sample windows overlap")
    return pd.concat(frames, ignore_index=True)


def load_crsp_daily(data_dir=DATA_DIR):
    """Read back every window's CRSP daily file, combined."""
    return _load_all_windows(crsp_daily_path, data_dir, "dlycaldt", "CRSP daily")


def load_taq_crsp_link(data_dir=DATA_DIR):
    """Read back every window's CRSP-TAQ link, combined."""
    return _load_all_windows(taq_crsp_link_path, data_dir, "date", "CRSP-TAQ link")


def main(argv=None):
    """Pull both tables for one sample window and write them to DATA_DIR.

    Each pull opens and closes its own connection: a pull that had to reconnect
    leaves any shared connection object dead.
    """
    import argparse

    import exhibits

    parser = argparse.ArgumentParser(description=__doc__.split(chr(10) + chr(10))[0])
    parser.add_argument(
        "--window", choices=list(PULL_WINDOWS), default="paper",
        help="which sample window to pull. Sets the date range from settings "
             "(PAPER_* or UPDATE_*) and the output files, so the two windows "
             "never overwrite each other and no pull ever asks for the whole "
             "2005-2025 span")
    parser.add_argument(
        "--start-date", default=None,
        help="override the window's first date (rarely needed)")
    parser.add_argument(
        "--end-date", default=None,
        help="override the window's last date (rarely needed)")
    parser.add_argument(
        "--only", choices=["daily", "link"], default=None,
        help="pull just one of the two tables, so a failure in the second "
             "does not mean re-pulling the first")
    args = parser.parse_args(argv)

    window_start, window_end = exhibits.window_bounds(args.window)
    start = pd.Timestamp(args.start_date) if args.start_date else window_start
    end = pd.Timestamp(args.end_date) if args.end_date else window_end
    if not (window_start <= start <= end <= window_end):
        raise SystemExit(
            f"{start.date()} to {end.date()} is not inside the {args.window} "
            f"window ({window_start.date()} to {window_end.date()}); the output "
            "file is named for the window, so pulling outside it would label "
            "data as the wrong sample")

    tables = [
        ("daily", "CRSP daily", pull_crsp_daily,
         crsp_daily_path(window=args.window)),
        ("link", "CRSP-TAQ link", pull_taq_crsp_link,
         taq_crsp_link_path(window=args.window)),
    ]
    for key, name, puller, path in tables:
        if args.only is not None and key != args.only:
            print(f"Skipping {name} (--only {args.only})")
            continue
        print(f"Pulling {name} for the {args.window} window, "
              f"{start.date()} to {end.date()} ...")
        df = puller(start_date=start, end_date=end)
        path.parent.mkdir(parents=True, exist_ok=True)
        df.to_parquet(path, index=False)
        print(f"{name}: {len(df):,} rows written to {path}")
        # Release the frame before the next table. Both pulls are large, and
        # holding the first while the second accumulates is what pushed a
        # full-span run into a MemoryError.
        del df


if __name__ == "__main__":
    main()