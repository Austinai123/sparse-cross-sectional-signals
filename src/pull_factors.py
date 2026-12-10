"""
Pull the daily risk factors, riskless rate and S&P 500 return for Table IV.

Table IV needs three things this project did not previously have:

  * a riskless rate, to turn the strategy's daily return into the excess
    return on a zero-cost portfolio funded by borrowing $1 each morning;
  * the Fama-French (1993) and Carhart (1997) daily factors, for the
    abnormal-return panel;
  * the S&P 500's daily total return, for the buy-and-hold column of the
    Sharpe panel.

The factors and the riskless rate come from Ken French's data library through
`pandas_datareader`, which needs no credentials, so this half runs in CI. The
S&P 500 return comes from CRSP, which does need WRDS. The two are pulled by
separate functions and cached as separate files for that reason: a machine
without WRDS can still refresh the factors.

Units
-----
Ken French publishes factors in **percent per day**. Everything this module
writes is converted to **decimals** (0.0001 = 1 basis point), because the rest
of the pipeline works in decimal returns and a silent percent/decimal mix-up
would move an annualized alpha by a factor of 100. The conversion happens once,
here, and `test_pull_factors.py` checks it.

Schema of `_data/factors/factors_daily.parquet`, one row per trading day:
    date, mkt, smb, hml, mom, rf, sp500
where `mkt` is the excess market return (Mkt-RF), `rf` is the daily riskless
rate, and `sp500` is the S&P 500 total return.
"""

import argparse
from pathlib import Path

import pandas as pd

FACTOR_DIR = "factors"
FACTORS_FILENAME = "factors_daily.parquet"

FF_DAILY_DATASET = "F-F_Research_Data_Factors_daily"
MOMENTUM_DAILY_DATASET = "F-F_Momentum_Factor_daily"

# CRSP daily stock-market index file. `sprtrn` is the S&P 500 composite return
# including dividends; `date` is the trading date. Verified 2026-12-09 against
# WRDS: the legacy `crsp.dsi` (columns date, vwretd, ..., sprtrn), with data
# through 2024-12-31, which covers both sample windows.
CRSP_INDEX_TABLE = "crsp.dsi"

COLUMNS = ["date", "mkt", "smb", "hml", "mom", "rf", "sp500"]


def _to_decimal(frame):
    """Convert Ken French percent columns to decimals."""
    return frame.astype("float64") / 100.0


def fetch_french_factors(start_date, end_date):
    """Download the daily FF 3 factors, momentum and the riskless rate.

    Returns a DataFrame indexed by date with `mkt`, `smb`, `hml`, `mom`, `rf`
    in decimals. Momentum is published as a separate file with its own
    coverage, so it is joined with a left join and may be NaN at the edges;
    the 4-factor regression drops those days rather than filling them.
    """
    from pandas_datareader.famafrench import FamaFrenchReader

    ff = FamaFrenchReader(FF_DAILY_DATASET, start=start_date, end=end_date).read()[0]
    ff = ff.rename(columns={"Mkt-RF": "mkt", "SMB": "smb", "HML": "hml", "RF": "rf"})
    ff = _to_decimal(ff[["mkt", "smb", "hml", "rf"]])

    mom = FamaFrenchReader(MOMENTUM_DAILY_DATASET, start=start_date, end=end_date).read()[0]
    mom.columns = [c.strip() for c in mom.columns]
    mom = _to_decimal(mom[[mom.columns[0]]]).rename(columns={mom.columns[0]: "mom"})

    out = ff.join(mom, how="left")
    # Newer pandas-datareader returns a daily PeriodIndex, which to_datetime
    # refuses; older versions return datetimes or strings.
    if isinstance(out.index, pd.PeriodIndex):
        out.index = out.index.to_timestamp()
    else:
        out.index = pd.to_datetime(out.index)
    out.index.name = "date"
    return out


def build_index_query(start_date, end_date, table=CRSP_INDEX_TABLE):
    """SQL for the S&P 500 daily return over the sample window."""
    return f"""
        SELECT date, sprtrn AS sp500
        FROM {table}
        WHERE date BETWEEN '{pd.Timestamp(start_date).date()}'
                        AND '{pd.Timestamp(end_date).date()}'
        ORDER BY date
    """


def fetch_sp500(start_date, end_date, db=None, table=CRSP_INDEX_TABLE):
    """Download the S&P 500 daily total return from CRSP.

    `db` is an open `wrds.Connection`; when None one is opened and closed here.
    Returns a DataFrame indexed by date with a single `sp500` column in
    decimals (CRSP already reports returns as decimals, so no conversion).
    """
    query = build_index_query(start_date, end_date, table=table)
    if db is not None:
        frame = db.raw_sql(query, date_cols=["date"])
    else:
        import wrds
        from settings import require_config
        connection = wrds.Connection(wrds_username=require_config("WRDS_USERNAME"))
        try:
            frame = connection.raw_sql(query, date_cols=["date"])
        finally:
            connection.close()
    frame["date"] = pd.to_datetime(frame["date"])
    return frame.set_index("date")[["sp500"]].astype("float64")


def combine(factors, sp500):
    """Join the French factors and the S&P 500 return into the output schema."""
    out = factors.join(sp500, how="left").reset_index()
    for column in COLUMNS:
        if column not in out.columns:
            out[column] = pd.NA
    return out[COLUMNS].sort_values("date").reset_index(drop=True)


def factors_path(data_dir):
    """Path of the cached factor file."""
    return Path(data_dir) / FACTOR_DIR / FACTORS_FILENAME


def load_factors(data_dir):
    """Read the cached factors, indexed by date, for use by the exhibits."""
    path = factors_path(data_dir)
    if not path.exists():
        raise SystemExit(
            f"no factor file at {path}; run `python src/pull_factors.py` first")
    return pd.read_parquet(path).set_index("date").sort_index()


def main(argv=None):
    """Download the factors and the index return and cache them to parquet."""
    from settings import END_DATE, START_DATE, config

    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--data-dir", default=None)
    parser.add_argument("--start-date", default=START_DATE)
    parser.add_argument("--end-date", default=END_DATE)
    parser.add_argument("--skip-sp500", action="store_true",
                        help="skip the CRSP pull (no WRDS credentials needed)")
    args = parser.parse_args(argv)
    data_dir = Path(args.data_dir) if args.data_dir else Path(config("DATA_DIR"))

    factors = fetch_french_factors(args.start_date, args.end_date)
    print(f"Ken French: {len(factors)} days, {factors.index.min().date()} "
          f"to {factors.index.max().date()}")

    if args.skip_sp500:
        sp500 = pd.DataFrame({"sp500": []}, index=pd.DatetimeIndex([], name="date"))
    else:
        sp500 = fetch_sp500(args.start_date, args.end_date)
        print(f"CRSP S&P 500: {len(sp500)} days")

    out = combine(factors, sp500)
    path = factors_path(data_dir)
    path.parent.mkdir(parents=True, exist_ok=True)
    out.to_parquet(path, index=False)
    print(f"wrote {len(out)} rows to {path}")


if __name__ == "__main__":
    main()
