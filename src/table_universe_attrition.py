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
from build_universe import load_attrition
from settings import config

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


def caption(window):
    return (
        f"Sample screens and what each removes, over {WINDOW_LABELS[window]}. "
        "Starting from every NYSE-listed security in CRSP, the security-type "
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
        caption=caption(window),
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
