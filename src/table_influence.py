"""
The predictive-influence extension's regression table, for the report.

`influence_characteristics.py` and `influence_robustness.py` write their
monthly cross-sectional regressions, averaged with HAC standard errors, to
`regression_summary.csv`. This module lays the two side by side in one LaTeX
table: what explains a stock's influence this month, how much of next month's
influence this month's predicts with and without firm characteristics, and
the same adjusted regression with a control for how often the stock's minute
returns are observed.

Output: `_output/table_influence_characteristics.tex`.
"""

import argparse
from pathlib import Path

import pandas as pd

import exhibits
from settings import config

OUTPUT_DIR = Path(config("OUTPUT_DIR"))
TABLE = "table_influence_characteristics.tex"

TERMS = {
    "influence_rank": "Current influence",
    "market_cap_rank": "Market capitalization",
    "volume_rank": "Volume",
    "volatility_rank": "Volatility",
    "spread_rank": "Spread",
    "return_coverage_rank": "Return availability",
}
# (source directory, model) for each column of the table.
COLUMNS = {
    "This month": ("influence_characteristics", "current"),
    "Next month, unadjusted": ("influence_characteristics", "next_unadjusted"),
    "Next month, adjusted": ("influence_characteristics", "next_adjusted"),
    "Adjusted, with availability": ("influence_robustness", "next_adjusted"),
}


def read_summaries(output_dir=OUTPUT_DIR):
    """Every regression summary the table draws on, keyed by source directory."""
    found = {}
    for source in {s for s, _ in COLUMNS.values()}:
        path = Path(output_dir) / source / "regression_summary.csv"
        if not path.exists():
            raise FileNotFoundError(f"{path} missing; run `doit {source}` first")
        found[source] = pd.read_csv(path)
    return found


def cell(summary, model, term):
    row = summary[(summary.model == model) & (summary.term == term)]
    if row.empty:
        return "--"
    return exhibits.format_estimate(row.coefficient.iloc[0], row.se.iloc[0], decimals=3)


def model_stat(summary, model, column, fmt):
    rows = summary[summary.model == model]
    return fmt(rows[column].iloc[0]) if not rows.empty else "--"


def build_table(summaries):
    """Format the extension's regressions as the report's LaTeX table:
    one row per characteristic, one column per model, with the number of months
    and stocks per month at the foot."""
    rows = []
    for term, label in TERMS.items():
        rows.append([label] + [cell(summaries[s], m, term) for s, m in COLUMNS.values()])
    rows.append(["Months"] + [model_stat(summaries[s], m, "n_months", lambda v: f"{v:.0f}")
                              for s, m in COLUMNS.values()])
    rows.append(["Stocks per month"] + [
        model_stat(summaries[s], m, "mean_n_obs", lambda v: f"{v:,.0f}")
        for s, m in COLUMNS.values()])
    return exhibits.latex_table(
        rows, ["Explanatory variable", *COLUMNS],
        "What explains a stock's influence as a predictor, 2005--2012. Each month's "
        "cross-section regresses the within-day percentile rank of influence (the "
        "share of other stocks' forecasts that select the stock) on percentile ranks "
        "of the characteristics; coefficients are averaged over months, with HAC "
        "standard errors (three lags) in parentheses. The first column explains "
        "this month's influence; the others explain next month's, on one "
        "complete-case sample per column. The last column adds the share of the "
        "day's minutes with an observed return and takes size and volume from the "
        "LASSO universe.",
        "tab:influence_characteristics")


def main(argv=None):
    """Command-line entry point: read the regression summaries and write the
    table to OUTPUT_DIR."""
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--output-dir", type=Path, default=OUTPUT_DIR)
    args = parser.parse_args(argv)
    path = Path(args.output_dir) / TABLE
    path.write_text(build_table(read_summaries(args.output_dir)), encoding="utf-8")
    print(f"Wrote {path}")


if __name__ == "__main__":
    main()
