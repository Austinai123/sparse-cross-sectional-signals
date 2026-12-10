"""
Summary tables for the one-minute return panel.

Writes `table_panel_summary.tex` to OUTPUT_DIR: the panel year by year -- how
many stocks, how many minute returns, how much of the session each stock
actually traded in, and the size of the returns themselves.

It is built from the small per-day coverage records written by
`build_minute_panel.py`, not from the return panel itself, so it does not need
to read the full panel. The sample-screen attrition table, which used to be
written here too, is `table_universe_attrition.py`.
"""

from pathlib import Path

import pandas as pd

from build_minute_panel import available_panel_dates, load_coverage
from settings import config

OUTPUT_DIR = Path(config("OUTPUT_DIR"))


def summarise_by_year(coverage):
    """Aggregate per-stock-day coverage records into one row per year.

    Parameters
    ----------
    coverage : pandas.DataFrame
        Concatenated coverage records from `build_minute_panel.load_coverage`.

    Returns
    -------
    pandas.DataFrame
        Indexed by year, one column per reported statistic.
    """
    df = coverage.copy()
    df["year"] = pd.to_datetime(df["date"]).dt.year
    df["pct_traded"] = 100.0 * df["n_traded_minutes"] / df["n_session_minutes"]

    grouped = df.groupby("year")
    summary = pd.DataFrame(
        {
            "Days": grouped["date"].nunique(),
            "Stocks/day": grouped.apply(
                lambda g: g.groupby("date").size().mean(), include_groups=False
            ),
            "Stock-days": grouped.size(),
            "Returns (m)": grouped["n_returns"].sum() / 1e6,
            "Minutes traded (\\%)": grouped["pct_traded"].mean(),
            "Stale dropped (\\%)": 100.0
            * grouped["n_dropped_stale"].sum()
            / grouped["n_traded_minutes"].sum(),
            "Mean ret (bps)": grouped["mean_return_bps"].mean(),
            "SD ret (bps)": grouped["sd_return_bps"].mean(),
            "Volume/min": grouped["volume"].sum() / grouped["n_traded_minutes"].sum(),
        }
    )
    return summary


def write_latex_table(df, path, caption, label, float_format="{:,.2f}".format):
    """Write a DataFrame as a LaTeX tabular with a caption and label."""
    body = df.to_latex(
        escape=False,
        float_format=float_format,
        caption=caption,
        label=label,
        position="htbp",
    )
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(body, encoding="utf-8")
    return path


def coverage_takeaway(summary):
    """The caption's first sentence: how much the panel's size and coverage move by year."""
    stocks, traded = summary["Stocks/day"], summary["Minutes traded (\\%)"]
    if len(summary) < 2:
        return (f"The panel holds {stocks.iloc[0]:,.0f} stocks a day, which trade in "
                f"{traded.iloc[0]:.0f}\\% of the session's minutes. ")
    return (f"The panel holds {stocks.min():,.0f} to {stocks.max():,.0f} stocks a day "
            f"depending on the year, fewest in {stocks.idxmin()}, and the average stock "
            f"trades in {traded.min():.0f}\\% to {traded.max():.0f}\\% of the session's "
            f"minutes, most in {traded.idxmax()}. ")


def main(argv=None):
    """Build the panel summary table for one sample window."""
    import argparse

    import exhibits

    parser = argparse.ArgumentParser(description=__doc__.split(chr(10) + chr(10))[0])
    exhibits.add_window_argument(parser)
    args = parser.parse_args(argv)

    # The summary is reported by year, so pooling does not merely blur it: it
    # appends 2024 rows to a table captioned as the paper's sample.
    dates = exhibits.select_window(available_panel_dates(), args.window)
    if not dates:
        raise SystemExit(
            f"No panel days in the {args.window} window. Run "
            "build_minute_panel.py for some dates first."
        )
    print(exhibits.describe_window(args.window, dates))

    coverage = load_coverage(dates)
    summary = summarise_by_year(coverage)

    write_latex_table(
        summary,
        OUTPUT_DIR / exhibits.windowed_name("table_panel_summary.tex", args.window),
        caption=(
            coverage_takeaway(summary)
            + "One-minute return panel, by year. "
            "\\emph{Stocks/day} is the average number of stocks in the minute "
            "panel, which is narrower than the universe in the attrition table "
            "when the panel was built before the universe was widened. "
            "\\emph{Minutes traded} is the share of "
            "the trading session in which the average stock actually traded; the "
            "remainder has no price and therefore no return. "
            "\\emph{Stale dropped} is the share of traded minutes whose return "
            "was discarded because the previous price was more than five minutes "
            "old."
        ),
        label="tab:panel_summary",
    )

    print(summary.round(2).to_string())
    print()
    print(f"written to {OUTPUT_DIR}")


if __name__ == "__main__":
    main()
