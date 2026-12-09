"""Build the stock-day influence panel from saved LASSO and return files."""

import argparse
from pathlib import Path

import pandas as pd

from predictive_influence import daily_influence
from settings import config


def input_paths(data_dir, date):
    root = Path(data_dir)
    stamp = pd.Timestamp(date).strftime("%Y%m%d")

    return (
        root / "lasso" / f"forecasts_{stamp}.parquet",
        root / "lasso" / f"selected_{stamp}.parquet",
        root / "minute_panel" / f"returns_{stamp}.parquet",
    )


def build_influence_panel(data_dir, dates=None):
    """Keep every candidate from each estimated day's actual return panel."""
    if dates is None:
        folder = Path(data_dir) / "lasso"
        dates = {
            path.stem.split("_", 1)[1]
            for prefix in ("forecasts", "selected")
            for path in folder.glob(f"{prefix}_*.parquet")
        }

    days = sorted({pd.Timestamp(d).normalize() for d in dates})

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

        frames.append(daily_influence(fc, sel, panel.columns))

    return pd.concat(frames, ignore_index=True).sort_values(
        ["date", "symbol"], ignore_index=True
    )


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data-dir", type=Path, default=config("DATA_DIR"))
    parser.add_argument("--output", type=Path)
    parser.add_argument("--dates", nargs="+", help="Explicit trading dates")

    args = parser.parse_args(argv)

    output = args.output or args.data_dir / "predictive_influence.parquet"
    panel = build_influence_panel(args.data_dir, args.dates)

    output.parent.mkdir(parents=True, exist_ok=True)
    panel.to_parquet(output, index=False)

    print(
        f"Wrote {len(panel):,} stock-days across "
        f"{panel.date.nunique()} days to {output}"
    )


if __name__ == "__main__":
    main()
