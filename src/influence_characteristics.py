"""Explain influence and next-month persistence with firm characteristics."""

import argparse
from pathlib import Path

import numpy as np
import pandas as pd
import statsmodels.api as sm

from influence_persistence import match_securities
from settings import config, PAPER_START_DATE, PAPER_END_DATE

CHARACTERISTICS = ["market_cap", "volume", "volatility", "spread"]
RANKS = [c + "_rank" for c in CHARACTERISTICS]


def prepare(panel, universe, characteristics):
    """Match permanent IDs and rank within each sampled day."""
    panel = panel.copy()
    panel["date"] = pd.to_datetime(panel["date"])

    if not panel.date.between(PAPER_START_DATE, PAPER_END_DATE).all():
        raise ValueError("expected historical paper sample only")

    matched = match_securities(panel, universe)

    chars = characteristics[
        ["date", "symbol"] + CHARACTERISTICS
    ].copy()
    chars["date"] = pd.to_datetime(chars["date"])
    chars = chars.merge(
        matched[["date", "symbol"]], on=["date", "symbol"]
    )

    chars = chars.drop_duplicates()

    if chars.duplicated(["date", "symbol"]).any():
        raise ValueError("Conflicting characteristic values for a stock-date")

    f = matched.merge(
        chars, on=["date", "symbol"],
        how="left", validate="one_to_one"
    )

    for c in ["influence"] + CHARACTERISTICS:
        values = pd.to_numeric(f[c], errors="coerce")
        f[c + "_rank"] = values.where(
            np.isfinite(values)
        ).groupby(f.date).rank(pct=True, method="average")

    return f


def fit(frame, y, xs, date, model):
    """Estimate one cross-sectional OLS regression."""
    f = frame[[y] + xs].dropna()

    if len(f) < max(20, len(xs) + 2):
        return []

    x = np.column_stack([
        np.ones(len(f)), f[xs].to_numpy(dtype=float)
    ])

    if np.linalg.matrix_rank(x) != x.shape[1]:
        return []

    beta = np.linalg.lstsq(
        x, f[y].to_numpy(dtype=float), rcond=None
    )[0]

    return [
        {
            "date": date,
            "model": model,
            "term": term,
            "coefficient": b,
            "n_obs": len(f),
        }
        for term, b in zip(["intercept"] + xs, beta)
    ]


def estimate(frame, ranks=None):
    """Run the monthly cross-sectional regressions.

    For each sampled day, regresses the influence rank on the characteristic ranks
    ("current"). For each pair of consecutive months, regresses next month's
    influence rank on this month's, with the characteristics ("next_adjusted") and
    without ("next_unadjusted"), both on the same complete-case sample. Returns one
    row per month, model and term."""
    ranks = RANKS if ranks is None else list(ranks)
    days = {d: f for d, f in frame.groupby("date", sort=True)}
    dates = list(days)

    if len({d.to_period("M") for d in dates}) != len(dates):
        raise ValueError("expected one sampled day per month")

    rows = []

    for date in dates:
        rows += fit(
            days[date], "influence_rank", ranks, date, "current"
        )

    for a, b in zip(dates[:-1], dates[1:]):
        if b.to_period("M").ordinal - a.to_period("M").ordinal != 1:
            continue

        f = days[a].merge(
            days[b][["permno", "influence_rank"]].rename(
                columns={"influence_rank": "next_rank"}
            ),
            on="permno", validate="one_to_one"
        )

        controls = ["influence_rank"] + ranks
        f = f.dropna(subset=["next_rank"] + controls)

        # Compare both models on the same sample.
        adjusted = fit(
            f, "next_rank", controls, a, "next_adjusted"
        )

        if adjusted:
            rows += adjusted
            rows += fit(
                f, "next_rank", ["influence_rank"],
                a, "next_unadjusted"
            )

    if not rows:
        raise ValueError("no estimable monthly regressions")

    return pd.DataFrame(rows)


def summarize(rows):
    """Average monthly coefficients with HAC standard errors."""
    result = []

    for (model, term), group in rows.groupby(
        ["model", "term"], sort=True
    ):
        group = group.sort_values("date")
        b = group.coefficient.to_numpy()
        se = np.nan

        if len(b) > 1:
            se = sm.OLS(b, np.ones((len(b), 1))).fit(
                cov_type="HAC",
                cov_kwds={"maxlags": min(3, len(b) - 1)}
            ).bse[0]

        result.append({
            "model": model,
            "term": term,
            "coefficient": b.mean(),
            "se": se,
            "n_months": len(b),
            "mean_n_obs": group.n_obs.mean(),
        })

    return pd.DataFrame(result)


def main(argv=None):
    """Command-line entry point: match the influence panel to the universe and
    the characteristics, run `estimate`, and write the monthly coefficients and
    their summary under OUTPUT_DIR/influence_characteristics."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--data-dir", type=Path, default=config("DATA_DIR")
    )
    parser.add_argument(
        "--output-dir", type=Path, default=config("OUTPUT_DIR")
    )
    args = parser.parse_args(argv)
    data = args.data_dir

    panel = pd.read_parquet(data / "predictive_influence.parquet")

    universe = pd.read_parquet(
        data / "universe.parquet",
        columns=["date", "symbol", "permno"]
    )

    chars = pd.read_parquet(
        data / "characteristics" / "characteristics_daily.parquet",
        columns=["date", "symbol"] + CHARACTERISTICS
    )

    frame = prepare(panel, universe, chars)

    print(f"Matched {len(frame):,} of {len(panel):,} stock-days.",
          flush=True)
    print("Missing characteristics:",
          frame[CHARACTERISTICS].isna().sum().to_dict())

    monthly = estimate(frame)
    summary = summarize(monthly)

    out = args.output_dir / "influence_characteristics"
    out.mkdir(parents=True, exist_ok=True)

    monthly.to_csv(out / "monthly_coefficients.csv", index=False)
    summary.to_csv(out / "regression_summary.csv", index=False)

    print(summary[summary.term != "intercept"].to_string(index=False))
    print(f"Results written to {out}")


if __name__ == "__main__":
    main()
