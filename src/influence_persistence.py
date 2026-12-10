"""Measure concentration and persistence of predictive influence."""

import argparse
from pathlib import Path

import numpy as np
import pandas as pd

import exhibits
from settings import config, PAPER_START_DATE, PAPER_END_DATE


def match_securities(panel, universe):
    """Attach each stock-day's permanent CRSP identifier (permno) from the universe.

    Stock-days with no match are dropped, not imputed. Raises if a date and ticker
    map to more than one permno, or one permno to more than one ticker on a day."""
    keys = ["date", "symbol"]
    links = universe[keys + ["permno"]].dropna().drop_duplicates().copy()
    links["date"] = pd.to_datetime(links["date"])
    links = links.merge(panel[keys], on=keys, how="inner")

    if links.duplicated(keys).any():
        raise ValueError("ambiguous date-symbol to PERMNO match")

    out = panel.merge(links, on=keys, how="inner", validate="one_to_one")

    if out.duplicated(["date", "permno"]).any():
        raise ValueError("ambiguous multiple symbols for one security-day")

    return out


def correlation(a, b):
    """Pearson correlation of two equal-length arrays, or NaN if either is constant.

    Applied to ranks, as it is here, it is a Spearman rank correlation."""
    a = a - a.mean()
    b = b - b.mean()
    denom = np.linalg.norm(a) * np.linalg.norm(b)
    return float(a @ b / denom) if denom > 0 else np.nan


def top_decile_share(values):
    """Share of total influence belonging to the top 10% of stocks."""
    values = np.asarray(values, dtype=float)
    k = int(np.ceil(len(values) * .1))
    total = values.sum()
    return np.sort(values)[-k:].sum() / total if total > 0 else np.nan


def analyze(panel, identity, n_shuffle=199, seed=42):
    """Measure how persistent and how concentrated influence is.

    Ranks each day's influence within the day, then correlates the ranks of the
    securities common to each pair of adjacent sampled months. The baseline repeats
    that `n_shuffle` times with the ranks shuffled within each day. `identity` is
    the column that follows a security across days: "permno", or "symbol" for the
    ticker-only diagnostic.

    Returns the month-pair correlations, each day's top-decile share of influence,
    and the array of shuffled mean correlations."""
    if n_shuffle < 1:
        raise ValueError("at least one shuffle required")

    frame = panel[["date", identity, "influence"]].copy()
    frame["date"] = pd.to_datetime(frame["date"])

    if frame[["date", identity]].isna().any().any() or frame.duplicated(
        ["date", identity]
    ).any():
        raise ValueError("invalid or duplicate security-day keys")

    if not frame.date.between(PAPER_START_DATE, PAPER_END_DATE).all():
        raise ValueError("expected historical paper sample only")

    if not frame.influence.dropna().between(0, 1).all():
        raise ValueError("influence must be between zero and one")

    frame = frame.dropna(subset=["influence"])
    days = {}
    concentration = []

    for date, group in frame.groupby("date", sort=True):
        values = group.set_index(identity).influence.sort_index()
        days[date] = values.rank(method="average", pct=True)

        concentration.append({
            "date": date,
            "n_stocks": len(values),
            "top_decile_share": top_decile_share(values),
        })

    dates = list(days)

    if len({d.to_period("M") for d in dates}) != len(dates):
        raise ValueError("expected one sampled trading day per month")

    comparisons, rows = [], []

    for a, b in zip(dates[:-1], dates[1:]):
        if b.to_period("M").ordinal - a.to_period("M").ordinal != 1:
            continue

        common = days[a].index.intersection(days[b].index)

        if len(common) < 3:
            continue

        i = days[a].index.get_indexer(common)
        j = days[b].index.get_indexer(common)

        r = correlation(days[a].to_numpy()[i], days[b].to_numpy()[j])

        if not np.isfinite(r):
            continue

        comparisons.append((a, b, i, j))
        rows.append({
            "date": a,
            "next_date": b,
            "n_common": len(common),
            "rank_correlation": r,
        })

    if not rows:
        raise ValueError("no comparable adjacent-month pairs with varying ranks")

    rng = np.random.default_rng(seed)
    null = []

    for _ in range(n_shuffle):
        shuffled = {d: rng.permutation(v.to_numpy()) for d, v in days.items()}

        rs = [
            correlation(shuffled[a][i], shuffled[b][j])
            for a, b, i, j in comparisons
        ]

        finite = np.asarray(rs)[np.isfinite(rs)]
        null.append(float(finite.mean()) if len(finite) else np.nan)

    return pd.DataFrame(rows), pd.DataFrame(concentration), np.array(null)


def plot_results(pairs, concentration, null, output, identity):
    """Draw the persistence figure and save it to `output`.

    Top panel: each sampled day's share of influence held by the top tenth of
    predictors. Bottom panel: the observed mean rank correlation against the
    distribution of shuffled means."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    fig, axes = plt.subplots(2, 1, figsize=(8, 6), constrained_layout=True)

    axes[0].plot(
        concentration.date,
        concentration.top_decile_share * 100,
        marker=".",
        linewidth=1,
    )

    axes[0].set(
        ylabel="Share of influence (%)",
        title="Top 10% of predictors each sampled day",
    )

    axes[1].hist(
        null[np.isfinite(null)],
        bins=20,
        color="0.65",
        label="Within-day shuffled ranks",
    )

    axes[1].axvline(
        pairs.rank_correlation.mean(),
        color="tab:blue",
        label="Observed mean",
    )

    axes[1].set(
        xlabel="Mean adjacent-month rank correlation",
        ylabel="Simulations",
        title=f"Predictor persistence ({identity})",
    )

    axes[1].legend()
    fig.savefig(output, dpi=150)
    plt.close(fig)
    exhibits.write_chart_html(output)


def main(argv=None):
    """Command-line entry point: match the influence panel to permnos, run
    `analyze`, and write the CSVs and the figure under OUTPUT_DIR."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data-dir", type=Path, default=config("DATA_DIR"))
    parser.add_argument("--output-dir", type=Path, default=config("OUTPUT_DIR"))
    parser.add_argument("--ticker-only", action="store_true")
    parser.add_argument("--shuffles", type=int, default=199)
    args = parser.parse_args(argv)

    panel = pd.read_parquet(args.data_dir / "predictive_influence.parquet")
    panel["date"] = pd.to_datetime(panel["date"])
    original = len(panel)

    if args.ticker_only:
        print("WARNING: ticker-only exploratory results.")
        identity = "symbol"
        name = "influence_ticker_diagnostics"
    else:
        identity = "permno"
        name = "influence_persistence"
        path = args.data_dir / "universe.parquet"

        if not path.is_file():
            raise FileNotFoundError(
                f"{path} is required for permanent IDs. "
                "Use --ticker-only for exploratory diagnostics."
            )

        panel = match_securities(
            panel,
            pd.read_parquet(path, columns=["date", "symbol", "permno"]),
        )

    print(f"Matched {len(panel):,} of {original:,} stock-days.", flush=True)

    pairs, concentration, null = analyze(panel, identity, args.shuffles)
    finite = null[np.isfinite(null)]

    if not len(finite):
        raise ValueError("no finite shuffled correlations")

    summary = pd.DataFrame([{
        "identity": identity,
        "n_input_stock_days": original,
        "n_matched_stock_days": len(panel),
        "n_month_pairs": len(pairs),
        "mean_rank_correlation": pairs.rank_correlation.mean(),
        "mean_top_decile_share": concentration.top_decile_share.mean(),
        "shuffle_mean": finite.mean(),
        "shuffle_p025": np.quantile(finite, .025),
        "shuffle_p975": np.quantile(finite, .975),
        "n_shuffles": len(finite),
    }])

    out = args.output_dir / name
    out.mkdir(parents=True, exist_ok=True)

    summary.to_csv(out / "summary.csv", index=False)
    pairs.to_csv(out / "month_pairs.csv", index=False)
    concentration.to_csv(out / "concentration.csv", index=False)

    pd.DataFrame({"mean_rank_correlation": null}).to_csv(
        out / "shuffled.csv", index=False
    )

    plot_results(pairs, concentration, null, out / "persistence.png", identity)

    print(summary.to_string(index=False))
    print(f"Wrote results to {out}")


if __name__ == "__main__":
    main()
