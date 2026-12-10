"""Sampling-noise concentration benchmark and return-availability control."""
import argparse
from pathlib import Path

import numpy as np
import pandas as pd

import influence_characteristics as ic
from settings import config
from influence_persistence import top_decile_share
from figures_selection import predictor_runs

KEYS = ["date", "symbol"]


def noise_benchmark(frame, draws=199, seed=42, block=1):
    """Equal rates with perfect dependence within independent blocks.

    This sensitivity model is not a literal time-block bootstrap.
    """
    if block < 1 or int(block) != block or draws < 1:
        raise ValueError("positive integer block length and draws required")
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
        rates = g.influence.to_numpy(dtype=float)[valid]
        if not np.allclose(rates, counts / n, rtol=1e-10, atol=1e-12):
            raise ValueError("influence disagrees with counts")

        p = counts.sum() / n.sum()
        sims = block * rng.binomial(n // block, p, size=(draws, len(n)))
        if block > 1:
            sims += (n % block) * rng.binomial(1, p, size=sims.shape)
        sims = sims / n

        totals = sims.sum(axis=1)
        sims = sims[totals > 0]
        totals = totals[totals > 0]

        rows.append({
            "date": date,
            "observed_top_decile_share":
                top_decile_share(rates),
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
    """Merge in each stock-day's return coverage and add its within-day
    percentile rank. Raises if a matched stock-day has no coverage record."""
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
    """Command-line entry point: compute predictor run lengths, the noise
    benchmark for concentration and the regressions with a return-coverage
    control, and write them under OUTPUT_DIR/influence_robustness."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data-dir", type=Path, default=config("DATA_DIR"))
    parser.add_argument("--universe", type=Path)
    parser.add_argument("--output-dir", type=Path, default=config("OUTPUT_DIR"))
    args = parser.parse_args(argv)
    data = args.data_dir

    source = args.universe or universe_path(data)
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

    coverage = []
    lengths = []

    for date in sorted(frame.date.unique()):
        stamp = pd.Timestamp(date).strftime("%Y%m%d")
        returns = pd.read_parquet(
            data / "minute_panel" / f"returns_{stamp}.parquet"
        )
        coverage.append(return_coverage(returns, date))
        selected = pd.read_parquet(data / "lasso" / f"selected_{stamp}.parquet")
        cross = selected.loc[selected.symbol != selected.predictor]
        lengths.append(predictor_runs(cross).length.to_numpy(dtype=int))

    frame = add_coverage(
        frame, pd.concat(coverage, ignore_index=True)
    )

    runs = np.concatenate(lengths)
    if not len(runs) or runs.sum() != frame.n_selected.sum():
        raise ValueError("cross-stock run counts disagree with influence panel")

    effective = np.square(runs.astype(float)).sum() / runs.sum()
    print(f"Cross-stock runs: {len(runs):,}; mean {runs.mean():.3f}; "
          f"effective length {effective:.3f}; max {runs.max()}")

    blocks = sorted({1, 3, 4, 10, 30, max(1, int(np.floor(effective))),
                     int(np.ceil(effective))})
    benchmark = pd.concat([
        noise_benchmark(frame, block=b).assign(block_minutes=b)
        for b in blocks
    ], ignore_index=True)

    ranks = ic.RANKS + ["return_coverage_rank"]
    monthly = ic.estimate(frame, ranks=ranks)
    no_spread = ic.estimate(
        frame, ranks=[r for r in ranks if r != "spread_rank"]
    )
    no_spread["model"] += "_no_spread"
    monthly = pd.concat([monthly, no_spread], ignore_index=True)
    print("Missing characteristics:",
          frame[ic.CHARACTERISTICS].isna().sum().to_dict())

    summary = ic.summarize(monthly)

    out = args.output_dir / "influence_robustness"
    out.mkdir(parents=True, exist_ok=True)

    benchmark.to_csv(out / "concentration_by_day.csv", index=False)

    means = benchmark.groupby("block_minutes", as_index=False)[
        ["observed_top_decile_share", "noise_benchmark"]
    ].mean()

    pd.DataFrame([{
        "n_runs": len(runs),
        "mean_length": runs.mean(),
        "effective_length": effective,
        "max_length": runs.max()
    }]).to_csv(out / "run_lengths.csv", index=False)

    means.to_csv(out / "concentration_benchmark.csv", index=False)
    monthly.to_csv(out / "monthly_coefficients.csv", index=False)
    summary.to_csv(out / "regression_summary.csv", index=False)

    print(means.to_string(index=False))
    print(summary[summary.term != "intercept"].to_string(index=False))


if __name__ == "__main__":
    main()
