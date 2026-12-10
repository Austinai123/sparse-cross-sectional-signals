"""Build the stock-day influence panel from saved LASSO and return files."""

import argparse
from pathlib import Path

import numpy as np
import pandas as pd

from predictive_influence import daily_influence
from settings import (
    config, LASSO_DAYS, LASSO_DEMO_DAYS,
    PAPER_START_DATE, PAPER_END_DATE,
)
from trading_calendar import panel_dates


def input_paths(data_dir, date):
    root = Path(data_dir)
    stamp = pd.Timestamp(date).strftime("%Y%m%d")

    return (
        root / "lasso" / f"forecasts_{stamp}.parquet",
        root / "lasso" / f"selected_{stamp}.parquet",
        root / "minute_panel" / f"returns_{stamp}.parquet",
    )


def configured_dates():
    """Match the configured LASSO dates used by doit."""
    dates = panel_dates()
    return dates if LASSO_DAYS == "all" else dates[:LASSO_DEMO_DAYS]


def build_influence_panel(data_dir, dates=None):
    """Build historical influence, excluding stocks without usable returns."""
    discover = dates is None

    if discover:
        folder = Path(data_dir) / "lasso"
        dates = {
            path.stem.split("_", 1)[1]
            for prefix in ("forecasts", "selected")
            for path in folder.glob(f"{prefix}_*.parquet")
        }

    days = sorted({pd.Timestamp(d).normalize() for d in dates})

    start = pd.Timestamp(PAPER_START_DATE)
    end = pd.Timestamp(PAPER_END_DATE)

    if discover:
        days = [day for day in days if start <= day <= end]
    elif any(not start <= day <= end for day in days):
        raise ValueError("Influence dates must be within the paper window (2005-2012)")

    if not days:
        raise FileNotFoundError("No LASSO dates to process")

    frames = []

    for day in days:
        fc_path, sel_path, panel_path = input_paths(data_dir, day)

        for path in (fc_path, sel_path, panel_path):
            if not path.is_file():
                raise FileNotFoundError(f"Missing input: {path}")

        fc = pd.read_parquet(fc_path)
        sel = pd.read_parquet(sel_path)
        panel = pd.read_parquet(panel_path)

        if fc.empty or not pd.to_datetime(fc["date"]).eq(day).all():
            raise ValueError(f"Forecast date does not match {fc_path.name}")

        if not pd.to_datetime(sel["date"]).eq(day).all():
            raise ValueError(f"Selection date does not match {sel_path.name}")

        if panel.empty or not (
            pd.DatetimeIndex(panel.index).normalize() == day
        ).all():
            raise ValueError(f"Return panel date does not match {panel_path.name}")

        # Exclude stocks with no finite returns throughout the day.
        eligible = np.isfinite(panel.to_numpy(dtype=float)).any(axis=0)
        excluded = panel.columns[~eligible]

        if sel["predictor"].isin(excluded).any():
            raise ValueError(
                f"Selected predictor has no usable returns: {day.date()}"
            )

        daily = daily_influence(fc, sel, panel.columns)
        frames.append(daily.loc[eligible])

    return pd.concat(frames, ignore_index=True).sort_values(
        ["date", "symbol"], ignore_index=True
    )


def main(argv=None):
    """Command-line entry point: build the influence panel for the requested
    days, the configured LASSO days by default, and write it to parquet."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data-dir", type=Path, default=config("DATA_DIR"))
    parser.add_argument("--output", type=Path)

    sample = parser.add_mutually_exclusive_group()
    sample.add_argument("--dates", nargs="+")
    sample.add_argument("--full-paper", action="store_true")

    args = parser.parse_args(argv)

    output = args.output or args.data_dir / "predictive_influence.parquet"

    dates = (
        panel_dates() if args.full_paper else
        args.dates if args.dates is not None else
        configured_dates()
    )

    panel = build_influence_panel(args.data_dir, dates)

    output.parent.mkdir(parents=True, exist_ok=True)
    panel.to_parquet(output, index=False)

    print(
        f"Wrote {len(panel):,} stock-days across "
        f"{panel.date.nunique()} days to {output}"
    )


if __name__ == "__main__":
    main()
