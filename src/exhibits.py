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

from pathlib import Path

import pandas as pd

ESTIMATE_COLUMNS = ["table", "row", "column", "estimate", "se"]
ESTIMATES_FILENAME = "replication_estimates.csv"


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
