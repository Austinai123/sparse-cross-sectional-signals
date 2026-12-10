"""Sampling-noise concentration benchmark and return-availability control."""
import argparse
from pathlib import Path

import numpy as np
import pandas as pd

import influence_characteristics as ic
from settings import config

KEYS = ["date", "symbol"]


def noise_benchmark(frame, draws=199, seed=42):
    """Equal daily selection probabilities with independent binomial counts."""
    rng = np.random.default_rng(seed)
    rows = []

    for date, g in frame.groupby("date", sort=True):
        n = g.n_opportunities.to_numpy(dtype=int)
        counts = g.n_selected.to_numpy(dtype=int)

        valid = n > 0
        n, counts = n[valid], counts[valid]

        if not len(n) or not counts.sum():
            continue

        if np.any((counts < 0) | (counts > n)):
            raise ValueError("invalid selection counts")

        k = int(np.ceil(len(n) * .1))
        rates = counts / n

        sims = rng.binomial(
            n, counts.sum() / n.sum(),
            size=(draws, len(n))
        ) / n

        totals = sims.sum(axis=1)
        sims = sims[totals > 0]
        totals = totals[totals > 0]

        rows.append({
            "date": date,
            "observed_top_decile_share":
                np.sort(rates)[-k:].sum() / rates.sum(),
            "noise_benchmark":
                (np.sort(sims, axis=1)[:, -k:].sum(axis=1)
                 / totals).mean() if len(totals) else np.nan,
        })

    if not rows:
        raise ValueError("no positive-selection days")

    return pd.DataFrame(rows)


def return_coverage(returns, date):
    """Share of panel minutes with finite returns."""
    return pd.DataFrame({
        "date": pd.Timestamp(date),
        "symbol": returns.columns,
        "return_coverage": np.isfinite(returns).mean().to_numpy(),
    })


def add_coverage(frame, coverage):
    frame = frame.merge(
        coverage, on=KEYS, validate="one_to_one", how="left"
    )

    if frame.return_coverage.isna().any():
        raise ValueError("missing return coverage for matched stock-days")

    frame["return_coverage_rank"] = frame.groupby("date")[
        "return_coverage"
    ].rank(pct=True)

    return frame


def universe_path(data):
    original = data / "universe_panel_days.parquet"
    return original if original.exists() else data / "universe.parquet"


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data-dir", type=Path, default=config("DATA_DIR"))
    parser.add_argument("--output-dir", type=Path, default=config("OUTPUT_DIR"))
    args = parser.parse_args(argv)
    data = args.data_dir

    source = universe_path(data)
    print(f"Identifier and size/volume source: {source}")

    panel = pd.read_parquet(data / "predictive_influence.parquet")
    universe = pd.read_parquet(source)
    chars = pd.read_parquet(
        data / "characteristics/characteristics_daily.parquet"
    )

    for f in (panel, universe, chars):
        f["date"] = pd.to_datetime(f["date"])

    chars = chars[KEYS + ["volatility", "spread"]].drop_duplicates()
    chars = chars.merge(
        universe[KEYS + ["market_cap", "volume"]].drop_duplicates(),
        on=KEYS, validate="one_to_one"
    )

    frame = ic.prepare(panel, universe, chars)

    if len(frame) != len(panel):
        raise ValueError("not all influence stock-days matched permanent IDs")

    benchmark = noise_benchmark(frame)

    coverage = []

    for date in sorted(frame.date.unique()):
        stamp = pd.Timestamp(date).strftime("%Y%m%d")
        returns = pd.read_parquet(
            data / "minute_panel" / f"returns_{stamp}.parquet"
        )
        coverage.append(return_coverage(returns, date))

    frame = add_coverage(
        frame, pd.concat(coverage, ignore_index=True)
    )

    monthly = ic.estimate(
        frame, ranks=ic.RANKS + ["return_coverage_rank"]
    )

    summary = ic.summarize(monthly)

    out = args.output_dir / "influence_robustness"
    out.mkdir(parents=True, exist_ok=True)

    benchmark.to_csv(out / "concentration_by_day.csv", index=False)

    means = benchmark.drop(columns="date").mean().to_frame().T

    means.to_csv(out / "concentration_benchmark.csv", index=False)
    monthly.to_csv(out / "monthly_coefficients.csv", index=False)
    summary.to_csv(out / "regression_summary.csv", index=False)

    print(means.to_string(index=False))
    print(summary[summary.term != "intercept"].to_string(index=False))


if __name__ == "__main__":
    main()
