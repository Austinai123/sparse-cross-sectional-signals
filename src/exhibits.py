"""
Shared plumbing for the replication exhibits (Tables I-VII, Figures 4-6).

Every exhibit script in this project ends the same way: it turns its results
into rows of (table, row, column, estimate, se), merges them into the single
`_output/replication_estimates.csv` that `test_replication.py` checks against
`paper_values.py`, and writes a LaTeX fragment. That shared ending lives here
so each exhibit only has to contain its own econometrics.

Why one csv rather than one per table: the tolerance rule in
`docs_src/TOLERANCES.md` is `|ours - paper| <= 3 * se_ours`, so the test suite
needs OUR standard error next to every number. Keeping all exhibits in one
tidy file means the test is a single join against `paper_values.py` and a new
exhibit is automatically covered the moment it writes its rows.

The merge is by key, not by append: re-running one exhibit replaces exactly
its own (table, row, column) rows and leaves every other exhibit's rows alone.
That is what lets the exhibits run as independent doit tasks, in any order,
without a full rebuild.
"""

import base64
import pathlib
from pathlib import Path

import pandas as pd

ESTIMATE_COLUMNS = ["table", "row", "column", "estimate", "se"]


def write_chart_html(png_path):
    """Write `figure.html` next to `figure.png`, with the image embedded.

    ChartBook 0.6 shows every chart's `path` in an iframe as a web page, so a
    PNG registered directly in chartbook.toml renders as raw bytes. The report
    keeps using the PNG; chartbook.toml points at this page. The image is
    embedded rather than linked so the page still works once ChartBook copies
    it into the site under another name.
    """
    png_path = Path(png_path)
    encoded = base64.b64encode(png_path.read_bytes()).decode("ascii")
    html_path = png_path.with_suffix(".html")
    html_path.write_text(
        "<!doctype html>\n<html><head><meta charset=\"utf-8\">"
        f"<title>{png_path.stem}</title></head>\n"
        "<body style=\"margin:0;background:#fff\">"
        f"<img src=\"data:image/png;base64,{encoded}\" alt=\"{png_path.stem}\" "
        "style=\"display:block;margin:auto;max-width:100%;height:auto\">"
        "</body></html>\n",
        encoding="utf-8")
    return html_path
ESTIMATES_FILENAME = "replication_estimates.csv"


WINDOW_CHOICES = ("paper", "update", "both")
UPDATE_SUFFIX = "_update_window"


def add_window_argument(parser, default="paper"):
    """Add the `--window` flag every date-reading exhibit should accept.

    The default is `paper`, not `both`, deliberately. An exhibit that silently
    analyses whatever days happen to be in `_data` reports a number against a
    paper covering 2005-2012 while mixing in days from the update window, and
    does so without saying so anywhere in its output.
    """
    parser.add_argument(
        "--window", choices=list(WINDOW_CHOICES), default=default,
        help="which sample to analyse: the paper's 2005-2012 days, the update "
             "window after it, or both pooled (not recommended; see "
             "exhibits.select_window)")
    return parser


def window_bounds(window):
    """(start, end) of a named sample window, as Timestamps.

    Both windows are bounded explicitly. Defining `update` as "not the paper
    sample" would make it the complement of a range, which is unbounded on
    both sides: a stray 2004 or 2018 day would land in what every caption
    calls "the 2024 update window".
    """
    from settings import (PAPER_END_DATE, PAPER_START_DATE,
                          UPDATE_END_DATE, UPDATE_START_DATE)

    if window == "paper":
        return pd.Timestamp(PAPER_START_DATE), pd.Timestamp(PAPER_END_DATE)
    if window == "update":
        return pd.Timestamp(UPDATE_START_DATE), pd.Timestamp(UPDATE_END_DATE)
    raise ValueError(f"no bounds for window {window!r}")


def paper_window_bounds():
    """(start, end) of the paper's sample, as Timestamps."""
    return window_bounds("paper")


def in_window(dates, window):
    """Boolean mask: which of `dates` fall inside `window`."""
    start, end = window_bounds(window)
    dates = pd.to_datetime(pd.Series(list(dates)))
    return (dates >= start) & (dates <= end)


def in_paper_window(dates):
    """Boolean mask: which of `dates` fall inside the paper's sample."""
    return in_window(dates, "paper")


def select_window(dates, window, quiet=False):
    """Keep the dates belonging to `window`, in order.

    Every exhibit here discovers its days by globbing `_data`, so it analyses
    whatever windows are present rather than a sample it chose. With both the
    paper's 96 sampled days and the 12-day 2024 update window on disk, a
    glob yields 108 days and the exhibit reports a pooled figure against a
    paper that covers 2005-2012 only. The pooling is small but not neutral:
    on our data it moved the mean predictor count from 8.92 to 9.16, i.e.
    *towards* the paper's 12.7, so it flatters the replication.

    `table_news.py` already filtered on `PAPER_START_DATE`/`PAPER_END_DATE`;
    this is that idea made shared, so a new exhibit cannot reintroduce the
    problem by writing one more glob.
    """
    if window not in WINDOW_CHOICES:
        raise ValueError(f"window must be one of {WINDOW_CHOICES}, got {window!r}")
    ordered = sorted(pd.Timestamp(d) for d in dates)
    if not ordered:
        return []
    if window == "both":
        # Still bounded: a day in neither window belongs to no sample we can
        # name, and silently pooling it is the very thing this guards against.
        keep = (in_window(ordered, "paper") | in_window(ordered, "update")).to_numpy()
    else:
        keep = in_window(ordered, window).to_numpy()
    kept = [d for d, flag in zip(ordered, keep) if flag]
    dropped = len(ordered) - len(kept)
    if dropped and not quiet:
        print(f"note: {dropped} day(s) fall outside the {window} window and "
              "are excluded; widen PAPER_/UPDATE_ dates in settings.py to "
              "include them")
    return kept


def window_suffix(window):
    """Estimate-key suffix for `window`.

    The paper window keeps the bare keys, so a tolerance test comparing
    against `paper_values` can only ever read paper-window numbers. Anything
    else is suffixed and therefore cannot be mistaken for a replication
    result, which is the convention `figures_selection.py` established.
    """
    return "" if window == "paper" else UPDATE_SUFFIX if window == "update" else "_pooled"


def describe_window(window, dates):
    """One sentence naming the sample, for a caption or a log line."""
    dates = sorted(pd.Timestamp(d) for d in dates)
    if not dates:
        return f"No days in the {window} window."
    span = f"{dates[0]:%Y-%m-%d} to {dates[-1]:%Y-%m-%d}"
    if window == "paper":
        return (f"Our days from the paper's sample period (2005-2012): "
                f"{len(dates)} days, {span}.")
    if window == "update":
        return (f"The update window after the paper's sample: {len(dates)} days, "
                f"{span}. The paper makes no claim about this period.")
    return (f"The paper's sample and the update window pooled: {len(dates)} days, "
            f"{span}. The pooled figures describe neither sample on its own.")


def windowed_name(filename, window):
    """Insert the window suffix before a filename's extension.

    `table_strategy.tex` stays itself for the paper window and becomes
    `table_strategy_update_window.tex` for the update window, so running one
    window never overwrites the other's output. Without this a rerun with
    `--window update` silently replaces the historical tables with
    out-of-sample ones that look identical.
    """
    suffix = window_suffix(window)
    if not suffix:
        return filename
    path = pathlib.PurePosixPath(str(filename))
    return f"{path.stem}{suffix}{path.suffix}"


def suffix_rows(rows, window):
    """Tag estimate rows with the window they came from.

    The paper window keeps its keys untouched, so a tolerance test reading
    `paper_values` can only ever match paper-window numbers. Rows from any
    other window are renamed, which is what stops a pooled or out-of-sample
    figure from being silently compared against the paper.
    """
    suffix = window_suffix(window)
    if not suffix:
        return list(rows)
    return [(table, f"{row}{suffix}", column, estimate, se)
            for table, row, column, estimate, se in rows]


def update_estimates(path, new_rows):
    """Merge estimate rows into the shared csv, replacing rows with the same key.

    Parameters
    ----------
    path : str or pathlib.Path
        The csv to update. Created, with its parent folder, if absent.
    new_rows : iterable of tuple, or pandas.DataFrame
        Rows of (table, row, column, estimate, se).

    Returns
    -------
    pandas.DataFrame
        The full file after the merge, old rows first.

    Notes
    -----
    A row is identified by (table, row, column). Rows already in the file with
    one of the incoming keys are dropped before the new rows are appended, so
    re-running an exhibit never leaves a stale duplicate behind. Rows belonging
    to other exhibits are untouched.
    """
    new = new_rows if isinstance(new_rows, pd.DataFrame) else pd.DataFrame(
        list(new_rows), columns=ESTIMATE_COLUMNS)
    if new.empty:
        new = pd.DataFrame(columns=ESTIMATE_COLUMNS)
    missing = set(ESTIMATE_COLUMNS) - set(new.columns)
    if missing:
        raise ValueError(f"estimate rows are missing columns: {sorted(missing)}")
    # Fix the dtypes before any concat. `se` is legitimately all-NA for rows
    # like the Sharpe ratios, which the paper reports without one, and pandas
    # warns when it has to infer a dtype from an all-NA column.
    new = new[ESTIMATE_COLUMNS].astype(
        {"table": "string", "row": "string", "column": "string",
         "estimate": "float64", "se": "float64"})

    path = Path(path)
    if path.exists():
        old = pd.read_csv(path)
        keys = set(map(tuple, new[["table", "row", "column"]].astype(str).to_numpy()))
        keep = [tuple(k) not in keys
                for k in old[["table", "row", "column"]].astype(str).to_numpy()]
        old = old[keep].astype(
            {"table": "string", "row": "string", "column": "string",
             "estimate": "float64", "se": "float64"})
        parts = [p for p in (old, new) if not p.empty]
        new = pd.concat(parts, ignore_index=True) if parts else new
    path.parent.mkdir(parents=True, exist_ok=True)
    new.to_csv(path, index=False)
    return new


def read_estimates(path):
    """Read the shared estimates csv, or an empty frame if it does not exist."""
    path = Path(path)
    if not path.exists():
        return pd.DataFrame(columns=ESTIMATE_COLUMNS)
    return pd.read_csv(path)


def estimate_lookup(estimates):
    """Index estimate rows as {(table, row, column): (estimate, se)}.

    Accepts either a DataFrame or an iterable of 5-tuples, so an exhibit can
    look up its own freshly computed rows without a round trip through disk.
    """
    if isinstance(estimates, pd.DataFrame):
        records = estimates[ESTIMATE_COLUMNS].itertuples(index=False, name=None)
    else:
        records = estimates
    return {(t, r, c): (e, s) for t, r, c, e, s in records}


def format_estimate(value, se=None, decimals=3):
    """Render a number as `1.234` or `1.234 (0.056)`, with `--` for a missing value."""
    if value is None or pd.isna(value):
        return "--"
    text = f"{value:.{decimals}f}"
    if se is not None and not pd.isna(se):
        text += f" ({se:.{decimals}f})"
    return text


def latex_table(body_rows, header, caption, label, column_spec=None):
    """Assemble a self-contained LaTeX table from pre-formatted rows.

    Parameters
    ----------
    body_rows : list of list of str
        Already-formatted cells; this function adds no rounding of its own.
    header : list of str
        Column headings, LaTeX as written (math mode included by the caller).
    caption, label : str
        Caption text and the `\\label{...}` key.
    column_spec : str, optional
        Tabular column spec. Defaults to left-aligned first column and
        right-aligned remainder, which is what every exhibit here wants.

    Returns
    -------
    str
        A complete `table` environment, ending in a newline.
    """
    n_columns = len(header)
    if column_spec is None:
        column_spec = "l" + "r" * (n_columns - 1)
    lines = [
        "\\begin{table}[htbp]",
        "\\centering",
        f"\\begin{{tabular}}{{{column_spec}}}",
        "\\hline",
        " & ".join(header) + " \\\\",
        "\\hline",
    ]
    for row in body_rows:
        if len(row) != n_columns:
            raise ValueError(f"row has {len(row)} cells but the header has {n_columns}")
        lines.append(" & ".join(row) + " \\\\")
    lines += [
        "\\hline",
        "\\end{tabular}",
        f"\\caption{{{caption}}}",
        f"\\label{{{label}}}",
        "\\end{table}",
        "",
    ]
    return "\n".join(lines)


def resolve_dirs(data_dir=None, output_dir=None):
    """Resolve the data and output folders, falling back to the project settings.

    Exhibits take `--data-dir` and `--output-dir` so they can run on a cluster
    or against a test fixture without importing the project's configuration.
    Only when an argument is absent is `settings` imported, which keeps the
    exhibits usable where no `.env` exists.
    """
    if data_dir is None or output_dir is None:
        from settings import config
        if data_dir is None:
            data_dir = config("DATA_DIR")
        if output_dir is None:
            output_dir = config("OUTPUT_DIR")
    return Path(data_dir), Path(output_dir)
