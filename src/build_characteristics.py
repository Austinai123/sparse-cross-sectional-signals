"""
Per-stock-day firm characteristics and their median splits.

Tables V and VI both sort stocks by the same four characteristics, so they are
built once, here, rather than twice with a risk of the two tables disagreeing
about which stocks are "large". Table V reports the LASSO strategy's trades
among large, high-volume, high-volatility and liquid stocks (PDF Table 6,
p. 32); Table VI regresses an indicator for "ever selected as a predictor" on
the same four, plus a same-industry dummy (PDF Table 7, p. 34).

Sources
-------
market_cap, volume, siccd
    Already in `_data/universe.parquet` (`dlycap`, `dlyvol` and `siccd` from
    the CRSP daily file), so nothing new has to be pulled.
volatility
    Standard deviation of the stock's one-minute returns that day, from the
    minute panel. The paper says only "return volatility"; a same-day
    realised volatility is the natural intraday reading and needs no extra
    data. It is contemporaneous, not lagged, which is fine for sorting stocks
    into groups but would be look-ahead if it were ever used as a predictor.
spread
    From `build_spreads.py`, which is a Roll (1984) estimate rather than the
    paper's TAQ quoted spread. See that module for why.

The median split
----------------
The paper writes its columns as ">50%ile Mkt Cap" and "<50%ile Spread"
without saying what the percentile is taken over. We take it within each
trading day, across every stock in that day's universe -- so "large" means
large relative to the market that day, not relative to the handful of stocks
we happen to draw as LASSO targets. `--split-within targets` switches to the
other reading so the choice can be shown not to drive the result.

Note the direction: `spread_low` is True *below* the median, because the
paper's column is liquid stocks, while the other three are True above it.

Schema of `_data/characteristics/characteristics_daily.parquet`:
    date, symbol, market_cap, volume, volatility, spread, siccd,
    mktcap_high, volume_high, volatility_high, spread_low
"""

import argparse
from pathlib import Path

import numpy as np
import pandas as pd

CHARACTERISTIC_DIR = "characteristics"
CHARACTERISTICS_FILENAME = "characteristics_daily.parquet"

# Indicator -> (underlying column, True above the median?). The paper's spread
# column is "<50%ile", i.e. liquid stocks, so it is the one False here.
INDICATORS = {
    "mktcap_high": ("market_cap", True),
    "volume_high": ("volume", True),
    "volatility_high": ("volatility", True),
    "spread_low": ("spread", False),
}

LEVEL_COLUMNS = ["market_cap", "volume", "volatility", "spread"]
COLUMNS = (["date", "symbol"] + LEVEL_COLUMNS + ["siccd"] + list(INDICATORS))

MIN_RETURNS_FOR_VOLATILITY = 60


def daily_volatility(panel, min_obs=MIN_RETURNS_FOR_VOLATILITY):
    """Realised volatility of each stock's one-minute returns for one day.

    Returns a Series indexed by symbol. Stocks with fewer than `min_obs`
    usable minutes get NaN, so a stock that barely traded is left out of the
    sort rather than being called low-volatility on three observations.
    """
    counts = panel.notna().sum()
    volatility = panel.std(ddof=1)
    return volatility.where(counts >= min_obs)


def median_split(frame, indicators=INDICATORS, within="universe",
                 subset_symbols=None):
    """Add the boolean indicator columns, splitting within each date.

    Parameters
    ----------
    frame : pandas.DataFrame
        Must have `date` and the underlying level columns.
    within : {"universe", "targets"}
        Which stocks the median is taken over. `"targets"` uses only
        `subset_symbols` to set the threshold, but still labels every row.
    subset_symbols : dict of date -> set of str, optional
        Required when `within="targets"`.

    Returns
    -------
    pandas.DataFrame
        A copy with one boolean column per indicator. A stock with a missing
        level gets `pd.NA`, never False, so "missing" cannot masquerade as
        "below the median" in a regression or a trade count.
    """
    if within not in {"universe", "targets"}:
        raise ValueError(f"unknown split basis {within!r}")
    out = frame.copy()
    for name, (column, high_is_true) in indicators.items():
        out[name] = pd.Series(pd.NA, index=out.index, dtype="boolean")
        for date, group in out.groupby("date", sort=False):
            values = group[column]
            if within == "targets":
                if subset_symbols is None:
                    raise ValueError("within='targets' needs subset_symbols")
                keep = group["symbol"].isin(subset_symbols.get(date, set()))
                reference = values[keep]
            else:
                reference = values
            threshold = reference.median()
            if not np.isfinite(threshold):
                continue
            # A constant characteristic has no median split: every value equals
            # the threshold, so a strict comparison would put the whole market
            # in the "low" half and report a confident zero. That is a property
            # of the input, not a finding, so the indicator stays missing and
            # the exhibit prints "--". `build_spreads.py --method constant`
            # produces exactly this, by design.
            if reference.nunique(dropna=True) <= 1:
                continue
            flag = values > threshold if high_is_true else values < threshold
            out.loc[group.index, name] = flag.where(values.notna()).astype("boolean")
    return out


def build(universe, volatility, spreads, within="universe", subset_symbols=None):
    """Join the sources and add the median-split indicators.

    Parameters
    ----------
    universe : pandas.DataFrame
        `date`, `symbol`, `market_cap`, `volume`, `siccd`.
    volatility : pandas.DataFrame
        `date`, `symbol`, `volatility`.
    spreads : pandas.DataFrame
        `date`, `symbol`, `spread`.

    Returns
    -------
    pandas.DataFrame
        Columns `COLUMNS`, one row per stock-day in `universe`.
    """
    frame = universe[["date", "symbol", "market_cap", "volume", "siccd"]].copy()
    frame["date"] = pd.to_datetime(frame["date"])
    for other, column in ((volatility, "volatility"), (spreads, "spread")):
        piece = other[["date", "symbol", column]].copy()
        piece["date"] = pd.to_datetime(piece["date"])
        frame = frame.merge(piece, on=["date", "symbol"], how="left")
    frame = median_split(frame, within=within, subset_symbols=subset_symbols)
    return frame[COLUMNS].sort_values(["date", "symbol"]).reset_index(drop=True)


SIC_DIGITS = 3  # the paper's Table 7 note: "the same 3-digit SIC industry"


def industry_code(characteristics, digits=SIC_DIGITS):
    """Map each stock-day to its industry code, for Table VI's same-industry dummy.

    The paper is explicit in the Table 7 note (p. 34): two stocks are in the
    same industry when they share a **3-digit** SIC code. CRSP's `siccd` is
    four digits, so the default drops the last one. `digits=4` keeps the full
    code and `digits=2` gives the coarser division, for sensitivity.
    """
    siccd = pd.to_numeric(characteristics["siccd"], errors="coerce")
    if digits not in (2, 3, 4):
        raise ValueError(f"digits must be 2, 3 or 4, got {digits!r}")
    divisor = 10 ** (4 - digits)
    return (siccd // divisor).where(siccd.notna())


def characteristics_path(data_dir):
    """Path of the cached characteristics file."""
    return Path(data_dir) / CHARACTERISTIC_DIR / CHARACTERISTICS_FILENAME


def load_characteristics(data_dir):
    """Read the cached characteristics for use by the exhibits."""
    path = characteristics_path(data_dir)
    if not path.exists():
        raise SystemExit(
            f"no characteristics at {path}; run `python src/build_characteristics.py`")
    frame = pd.read_parquet(path)
    frame["date"] = pd.to_datetime(frame["date"])
    return frame


def main(argv=None):
    """Build the characteristics table from the universe, panels and spreads."""
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--data-dir", default=None)
    parser.add_argument("--split-within", choices=["universe", "targets"],
                        default="universe",
                        help="stocks the median threshold is taken over")
    args = parser.parse_args(argv)

    if args.data_dir:
        data_dir = Path(args.data_dir)
    else:
        from settings import config
        data_dir = Path(config("DATA_DIR"))

    import build_spreads

    universe = pd.read_parquet(data_dir / "universe.parquet")
    # Every window's spreads, not just the paper's: this output is keyed by
    # date and the exhibits each take their own window from it, so it has to
    # cover every day it has inputs for.
    spreads = build_spreads.load_all_spreads(data_dir)

    rows = []
    for path in sorted((data_dir / "minute_panel").glob("returns_*.parquet")):
        stamp = path.stem.removeprefix("returns_")
        panel = pd.read_parquet(path)
        volatility = daily_volatility(panel)
        rows.append(pd.DataFrame({"date": pd.Timestamp(stamp),
                                  "symbol": volatility.index,
                                  "volatility": volatility.to_numpy()}))
    if not rows:
        raise SystemExit(f"no minute panels in {data_dir / 'minute_panel'}")
    volatility = pd.concat(rows, ignore_index=True)

    subset = None
    if args.split_within == "targets":
        subset = {}
        for path in sorted((data_dir / "lasso").glob("forecasts_*.parquet")):
            stamp = path.stem.removeprefix("forecasts_")
            symbols = pd.read_parquet(path, columns=["symbol"])["symbol"]
            subset[pd.Timestamp(stamp)] = set(symbols.unique())

    out = build(universe, volatility, spreads,
                within=args.split_within, subset_symbols=subset)
    path = characteristics_path(data_dir)
    path.parent.mkdir(parents=True, exist_ok=True)
    out.to_parquet(path, index=False)

    covered = {name: f"{100 * out[name].notna().mean():.1f}%" for name in INDICATORS}
    print(f"wrote {len(out)} stock-days to {path}")
    print(f"non-missing indicator coverage: {covered}")


if __name__ == "__main__":
    main()
