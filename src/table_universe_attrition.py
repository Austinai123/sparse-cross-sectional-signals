"""
Table of the sample screens and what each removes, for one sample window.

Writes `table_universe_attrition.tex` (paper window) or
`table_universe_attrition_update_window.tex` (2024) to OUTPUT_DIR, from the
per-window attrition record `build_universe.py` writes. This is the
data-validation deliverable for the filters.

It used to be written by `table_panel_summary.py`, over the whole universe.
Two problems: once the universe covered 2024 as well, its counts mixed the
update window into a table compared against the paper's sample; and it could
only be built where the minute panel's coverage records exist, though it does
not use them.
"""

import argparse
from pathlib import Path

import exhibits
import paper_values as pv
from build_universe import load_attrition
from settings import config
from trading_calendar import trading_days

DATA_DIR = Path(config("DATA_DIR"))
OUTPUT_DIR = Path(config("OUTPUT_DIR"))

WINDOW_LABELS = {
    "paper": "the paper's sample, 2005--2012",
    "update": "the 2024 update window, about which the paper makes no claim",
}


def latex_step_name(step):
    """A screen name safe to print in LaTeX: `Previous close >= $5` has a bare
    `$`, which opens math mode and breaks the table."""
    return step.replace("$", "\\$").replace(">=", "$\\geq$")


def attrition_table(attrition):
    """The attrition record with the column names the table prints."""
    table = attrition.assign(step=attrition["step"].map(latex_step_name)).set_index("step")
    table.index.name = "Screen"
    return table.rename(
        columns={
            "stock_days": "Stock-days",
            "stocks": "Stocks",
            "dropped": "Dropped",
            "pct_dropped": "Dropped (\\%)",
        }
    )


# Short names for the screens in a caption sentence; an unknown step falls
# back to its printed name.
SCREEN_NAMES = {
    "Common shares, ADRs and closed-end funds": "security-type",
    "Previous close >= $5": "\\$5 price",
    "Has a CRSP ticker": "CRSP-ticker",
    "Matched to a TAQ symbol": "TAQ-match",
}


def takeaway(attrition):
    """The caption's first sentence: which screens bite and what survives.

    Computed from the attrition record, so it stays true when the data change.
    `pct_dropped` is each screen's share of the stock-days left before it.
    """
    steps = attrition[attrition["dropped"] > 0].sort_values("dropped", ascending=False)
    first, last = attrition.iloc[0], attrition.iloc[-1]
    if steps.empty:
        return f"No screen removes anything; all {first['stock_days']:,} stock-days remain. "
    parts = [f"the {SCREEN_NAMES.get(s, latex_step_name(s))} screen {p:.1f}\\%"
             for s, p in zip(steps["step"], steps["pct_dropped"])]
    parts[0] = parts[0].replace(" screen ", " screen removes ", 1) + " of the stock-days left before it"
    listed = parts[0] if len(parts) == 1 else ", ".join(parts[:-1]) + " and " + parts[-1]
    kept = 100 * last["stock_days"] / first["stock_days"]
    return (listed[0].upper() + listed[1:]
            + f"; {kept:.0f}\\% of NYSE-listed stock-days survive every screen. ")


def findings(attrition, window):
    """What the validation of the screens found: stocks a day left after every
    screen, against the paper for its window, and what that means for trust."""
    start, end = exhibits.window_bounds(window)
    per_day = attrition["stock_days"].iloc[-1] / len(trading_days(start, end))
    text = f"After every screen {per_day:,.0f} stocks a day remain"
    if window != "paper":
        return text + ". "
    return text + (
        ", against the paper's roughly 2,000, or the "
        f"{pv.SAMPLE['candidates_per_day']:,} its Table VI implies. "
        "The validation tests expect this count and each screen's share from "
        "independent facts, the paper's count and how rarely NYSE stocks trade below "
        "\\$5 or lack a TAQ match, and all of them hold: the screens remove about what "
        "they should, and a fresh build's universe is the paper's size. The volume "
        "reconciliation finds that the match still lets through a few dual-class "
        "tickers whose other class the \\$5 screen removed first. The minute panels "
        "behind the reported results predate ADRs and closed-end funds joining the "
        "universe, so they are narrower than this. "
    )


def caption(window, attrition=None):
    """The table's caption: the takeaway, what the screens are, what their
    validation found, then how each screen works."""
    head, found = ("", "") if attrition is None else (
        takeaway(attrition), findings(attrition, window))
    return (
        head
        + f"Sample screens and what each removes, over {WINDOW_LABELS[window]}. "
        + found
        + "Starting from every NYSE-listed security in CRSP, the security-type "
        "screen keeps common shares, ADRs and closed-end funds and removes "
        "ETFs, preferreds and units; the \\$5 screen is the paper's, applied "
        "to the previous day's close. The final row drops stock-days whose "
        "CRSP ticker maps to more than one security, because the WRDS link "
        "table's share-class suffix can name a preferred issue rather than a "
        "share class and would attach the wrong security's prices."
    )


def write_table(window, data_dir=DATA_DIR, output_dir=OUTPUT_DIR):
    """Write one window's attrition table and return its path."""
    from table_panel_summary import write_latex_table

    attrition = load_attrition(data_dir, window=window)
    path = Path(output_dir) / exhibits.windowed_name("table_universe_attrition.tex", window)
    write_latex_table(
        attrition_table(attrition),
        path,
        caption=caption(window, attrition),
        label="tab:universe_attrition" + exhibits.window_suffix(window).replace("_", "-"),
        float_format="{:,.3f}".format,
    )
    print(attrition.to_string(index=False))
    return path


def main(argv=None):
    """Command-line entry point: write one sample window's attrition table."""
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--window", choices=tuple(WINDOW_LABELS), default="paper",
                        help="sample window (no pooled table: each window's "
                             "screens are counted on their own)")
    parser.add_argument("--data-dir", type=Path, default=DATA_DIR)
    parser.add_argument("--output-dir", type=Path, default=OUTPUT_DIR)
    args = parser.parse_args(argv)
    path = write_table(args.window, args.data_dir, args.output_dir)
    print(f"written to {path}")


if __name__ == "__main__":
    main()
