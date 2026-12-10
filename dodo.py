"""Run or update the project. This file uses the `doit` Python package. It works
like a Makefile, but is Python-based

"""

#######################################
## Configuration and Helpers for PyDoit
#######################################
## Make sure the src folder is in the path
import sys

sys.path.insert(1, "./src/")

import shutil
from os import environ
from pathlib import Path

from settings import config
from trading_calendar import panel_dates

DOIT_CONFIG = {"backend": "sqlite3", "dep_file": "./.doit-db.sqlite"}


BASE_DIR = config("BASE_DIR")
DATA_DIR = config("DATA_DIR")
MANUAL_DATA_DIR = config("MANUAL_DATA_DIR")
OUTPUT_DIR = config("OUTPUT_DIR")
OS_TYPE = config("OS_TYPE")
USER = config("USER")

# Trading days the panel covers. Derived from the exchange calendar, so doit
# can build the task list before any data exists.
PANEL_DATES = panel_dates()

## Helpers for handling Jupyter Notebook tasks
environ["PYDEVD_DISABLE_FILE_VALIDATION"] = "1"


# fmt: off
## Helper functions for automatic execution of Jupyter notebooks
def jupyter_execute_notebook(notebook_path):
    return f"jupyter nbconvert --execute --to notebook --ClearMetadataPreprocessor.enabled=True --inplace {notebook_path}"
def jupyter_to_html(notebook_path, output_dir=OUTPUT_DIR):
    return f"jupyter nbconvert --to html --output-dir={output_dir} {notebook_path}"
def jupyter_to_md(notebook_path, output_dir=OUTPUT_DIR):
    """Requires jupytext"""
    return f"jupytext --to markdown --output-dir={output_dir} {notebook_path}"
def jupyter_clear_output(notebook_path):
    """Clear the output of a notebook"""
    return f"jupyter nbconvert --ClearOutputPreprocessor.enabled=True --ClearMetadataPreprocessor.enabled=True --inplace {notebook_path}"
# fmt: on


def mv(from_path, to_path):
    """Move a file to a folder"""
    from_path = Path(from_path)
    to_path = Path(to_path)
    to_path.mkdir(parents=True, exist_ok=True)
    if OS_TYPE == "nix":
        command = f"mv {from_path} {to_path}"
    else:
        command = f"move {from_path} {to_path}"
    return command


def copy_file(origin_path, destination_path, mkdir=True):
    """Create a Python action for copying a file."""

    def _copy_file():
        origin = Path(origin_path)
        dest = Path(destination_path)
        if mkdir:
            dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(origin, dest)

    return _copy_file


##################################
## Begin rest of PyDoit tasks here
##################################


def task_config():
    """Create empty directories for data and output if they don't exist"""
    return {
        "actions": ["python ./src/settings.py"],
        "targets": [DATA_DIR, OUTPUT_DIR],
        "file_dep": ["./src/settings.py"],
        "clean": [],
    }


def task_pull():
    """Pull raw data from WRDS."""
    yield {
        "name": "crsp_daily",
        "doc": "CRSP daily stock file and the CRSP-TAQ symbol link",
        "actions": ["python ./src/pull_crsp_daily.py"],
        "targets": [
            DATA_DIR / "crsp_daily.parquet",
            DATA_DIR / "taq_crsp_link.parquet",
        ],
        "file_dep": ["./src/settings.py", "./src/pull_crsp_daily.py"],
        "clean": True,
    }
    yield {
        "name": "edgar_8k",
        "doc": "permno-to-CIK link (WRDS) and 8-K filing timestamps (SEC EDGAR)",
        "actions": ["python ./src/pull_edgar_8k.py"],
        "targets": [
            DATA_DIR / "cik_link.parquet",
            DATA_DIR / "edgar_8k.parquet",
            DATA_DIR / "edgar_8k_by_permno.parquet",
            DATA_DIR / "edgar_timestamp_check.parquet",
        ],
        "file_dep": ["./src/settings.py", "./src/pull_edgar_8k.py"],
        "clean": True,
    }


def task_universe():
    """Apply the paper's sample screens to pick the stocks in each day."""
    return {
        "actions": ["python ./src/build_universe.py"],
        "targets": [
            DATA_DIR / "universe.parquet",
            DATA_DIR / "universe_attrition.parquet",
        ],
        "file_dep": [
            "./src/settings.py",
            "./src/build_universe.py",
            DATA_DIR / "crsp_daily.parquet",
            DATA_DIR / "taq_crsp_link.parquet",
        ],
        "clean": True,
    }


def task_news_events():
    """Turn 8-K filings into the paper's news event sample (Table VII)."""
    return {
        "actions": ["python ./src/build_news_events.py"],
        "targets": [
            DATA_DIR / "news_events.parquet",
            DATA_DIR / "news_event_attrition.parquet",
        ],
        "file_dep": [
            "./src/settings.py",
            "./src/build_news_events.py",
            DATA_DIR / "edgar_8k_by_permno.parquet",
            DATA_DIR / "universe.parquet",
        ],
        "clean": True,
    }


def task_table_news():
    """Table VII: the LASSO's selection rate around 8-K news.

    Reads whatever LASSO output exists (the demo days by default), so it
    always reruns; it takes seconds.
    """
    return {
        "actions": ["python ./src/table_news.py"],
        "file_dep": [
            "./src/settings.py",
            "./src/paper_values.py",
            "./src/table_news.py",
            DATA_DIR / "news_events.parquet",
        ],
        "uptodate": [False],
        "verbosity": 2,
    }


def task_minute_panel():
    """Build the one-minute return panel, one task per trading day.

    One task per day so that a failed or added day rebuilds on its own instead
    of re-pulling the whole sample, and so the same tasks can be farmed out to
    a cluster job array.
    """
    for date in PANEL_DATES:
        stamp = date.strftime("%Y%m%d")
        yield {
            "name": stamp,
            "actions": [f"python ./src/run_minute_panel.py {date:%Y-%m-%d}"],
            "targets": [
                DATA_DIR / "minute_panel" / f"returns_{stamp}.parquet",
                DATA_DIR / "minute_panel" / f"coverage_{stamp}.parquet",
            ],
            "file_dep": [
                "./src/settings.py",
                "./src/build_minute_panel.py",
                "./src/run_minute_panel.py",
                "./src/pull_taq_minute_bars.py",
                DATA_DIR / "universe.parquet",
            ],
            "clean": True,
        }


def task_panel_exhibits():
    """Summary tables and the coverage figure for the minute panel."""
    coverage_files = [
        DATA_DIR / "minute_panel" / f"coverage_{d:%Y%m%d}.parquet" for d in PANEL_DATES
    ]
    yield {
        "name": "summary_table",
        "actions": ["python ./src/table_panel_summary.py"],
        "targets": [
            OUTPUT_DIR / "table_panel_summary.tex",
            OUTPUT_DIR / "table_universe_attrition.tex",
        ],
        "file_dep": [
            "./src/table_panel_summary.py",
            DATA_DIR / "universe_attrition.parquet",
            *coverage_files,
        ],
        "clean": True,
    }
    yield {
        "name": "staleness_sensitivity",
        "doc": "Measures what the stale-price cutoff costs the panel",
        "actions": ["python ./src/table_staleness_sensitivity.py"],
        "targets": [OUTPUT_DIR / "table_staleness_sensitivity.tex"],
        "file_dep": [
            "./src/table_staleness_sensitivity.py",
            "./src/build_minute_panel.py",
            DATA_DIR / "universe.parquet",
        ],
        "clean": True,
    }
    yield {
        "name": "coverage_figure",
        "actions": ["python ./src/figure_coverage.py"],
        "targets": [OUTPUT_DIR / "figure_coverage.png"],
        "file_dep": ["./src/figure_coverage.py", *coverage_files],
        "clean": True,
    }


def task_factors():
    """Pull the daily risk factors, riskless rate and S&P 500 return (Table IV)."""
    return {
        "actions": ["python ./src/pull_factors.py"],
        "targets": [DATA_DIR / "factors" / "factors_daily.parquet"],
        "file_dep": ["./src/pull_factors.py"],
        "clean": True,
    }


def task_spreads():
    """Estimate the per-stock-day bid-ask spread used as the trading cost.

    NOT the paper's TAQ quoted spread, which needs a quote pull we do not
    have; see the docstring of src/build_spreads.py for what is used instead.
    """
    panel_files = [
        DATA_DIR / "minute_panel" / f"returns_{d:%Y%m%d}.parquet" for d in PANEL_DATES
    ]
    return {
        "actions": ["python ./src/build_spreads.py"],
        "targets": [DATA_DIR / "spreads" / "spreads_daily.parquet"],
        "file_dep": ["./src/build_spreads.py", *panel_files],
        "clean": True,
    }


def task_characteristics():
    """Per-stock-day firm characteristics and median splits (Tables V and VI)."""
    panel_files = [
        DATA_DIR / "minute_panel" / f"returns_{d:%Y%m%d}.parquet" for d in PANEL_DATES
    ]
    return {
        "actions": ["python ./src/build_characteristics.py"],
        "targets": [DATA_DIR / "characteristics" / "characteristics_daily.parquet"],
        "file_dep": [
            "./src/build_characteristics.py",
            DATA_DIR / "universe.parquet",
            DATA_DIR / "spreads" / "spreads_daily.parquet",
            *panel_files,
        ],
        "clean": True,
    }


def task_trade_frequency_exhibits():
    """Table V: how often the forecast-implied strategies trade."""
    return {
        "actions": ["python ./src/table_trade_frequency.py"],
        "targets": [OUTPUT_DIR / "table_trade_frequency.tex"],
        "file_dep": [
            "./src/table_trade_frequency.py",
            "./src/table_strategy.py",
            "./src/build_characteristics.py",
            "./src/benchmarks.py",
            "./src/exhibits.py",
            "./src/paper_values.py",
            DATA_DIR / "characteristics" / "characteristics_daily.parquet",
            DATA_DIR / "spreads" / "spreads_daily.parquet",
        ],
        "clean": True,
    }


def task_predictor_characteristics_exhibits():
    """Table VI: what the LASSO's selected predictors look like.

    The per-day inputs are named from `_lasso_dates()` rather than globbed, as
    in `task_oos_fit`. The difference matters: an expected path that does not
    exist yet is a target of `task_lasso_day`, so doit builds the LASSO output
    first and rebuilds this table when a day changes. A glob of existing files
    would be empty before the first LASSO run and would silently leave this
    task with nothing to depend on.

    The scope is `settings.LASSO_DAYS`, so with the default `demo` these are
    three days while `_data/lasso` may hold many more. `main` globs every file
    it finds, so doit's view of the inputs is narrower than the exhibit's: edit
    a day outside the demo and the table is not rebuilt. `task_oos_fit` has the
    same mismatch, so this is consistent rather than correct -- fixing it means
    deciding project-wide whether the exhibits should read only LASSO_DAYS.
    """
    dates = _lasso_dates()
    selected_files = [DATA_DIR / "lasso" / f"selected_{d:%Y%m%d}.parquet" for d in dates]
    forecast_files = [DATA_DIR / "lasso" / f"forecasts_{d:%Y%m%d}.parquet" for d in dates]
    panel_files = [DATA_DIR / "minute_panel" / f"returns_{d:%Y%m%d}.parquet" for d in dates]
    return {
        "actions": ["python ./src/table_predictor_characteristics.py"],
        "targets": [OUTPUT_DIR / "table_predictor_characteristics.tex"],
        "file_dep": [
            "./src/table_predictor_characteristics.py",
            "./src/build_characteristics.py",
            "./src/exhibits.py",
            "./src/paper_values.py",
            DATA_DIR / "characteristics" / "characteristics_daily.parquet",
            # The exhibit reads these directly: the selections are the
            # dependent variable, the forecasts define which stocks were
            # targets, and the panel's columns are the candidate predictors.
            *selected_files,
            *forecast_files,
            *panel_files,
        ],
        "clean": True,
    }


def task_selection_figures():
    """Figures 5-7: the LASSO's penalty, predictor duration and sparsity.

    The per-day inputs are named from `_lasso_dates()` rather than globbed, as
    in `task_oos_fit` and `task_predictor_characteristics_exhibits`. An
    expected path that does not exist yet is a target of `task_lasso_day`, so
    doit builds the LASSO output first; a glob of existing files is empty
    before the first LASSO run and leaves this task with nothing to depend on.

    Scope is `settings.LASSO_DAYS`, so with the default `demo` these are three
    days while `_data/lasso` may hold more, and `main` globs every file it
    finds. The same mismatch as the other two exhibits; consistent rather than
    correct.

    Only the paper-window figures are targets. The `*_update_window` files
    exist only when the data covers days after 2012, which a pure replication
    run does not, and naming them would make the task fail in that case.
    """
    dates = _lasso_dates()
    forecast_files = [DATA_DIR / "lasso" / f"forecasts_{d:%Y%m%d}.parquet" for d in dates]
    selected_files = [DATA_DIR / "lasso" / f"selected_{d:%Y%m%d}.parquet" for d in dates]
    return {
        "actions": ["python ./src/figures_selection.py"],
        "targets": [
            OUTPUT_DIR / "figure_penalty.png",
            OUTPUT_DIR / "figure_duration.png",
            OUTPUT_DIR / "figure_n_predictors.png",
        ],
        "file_dep": [
            "./src/figures_selection.py",
            "./src/exhibits.py",
            "./src/paper_values.py",
            # Read directly: the forecasts carry alpha and n_selected for
            # Figures 5 and 7, the selections give the runs behind Figure 6.
            *forecast_files,
            *selected_files,
        ],
        "clean": True,
    }


def task_strategy_exhibits():
    """Table IV: forecast-implied strategy performance net of trading costs."""
    return {
        "actions": ["python ./src/table_strategy.py"],
        "targets": [
            OUTPUT_DIR / "table_strategy.tex",
            OUTPUT_DIR / "strategy_daily_returns.csv",
        ],
        "file_dep": [
            "./src/table_strategy.py",
            "./src/benchmarks.py",
            "./src/exhibits.py",
            "./src/paper_values.py",
            DATA_DIR / "factors" / "factors_daily.parquet",
            DATA_DIR / "spreads" / "spreads_daily.parquet",
        ],
        "clean": True,
    }


notebook_tasks = {}


# fmt: off
def task_run_notebooks():
    """Preps the notebooks for presentation format.
    Execute notebooks if the script version of it has been changed.
    """
    for notebook in notebook_tasks:
        pyfile_path = Path(notebook_tasks[notebook]["path"])
        notebook_path = pyfile_path.with_suffix("")  # strips .py, leaves .ipynb
        notebook_name = notebook_path.stem  # e.g. "01_example_notebook_interactive"
        yield {
            "name": notebook,
            "actions": [
                """python -c "import sys; from datetime import datetime; print(f'Start """ + notebook + """: {datetime.now()}', file=sys.stderr)" """,
                f"jupytext --to notebook --output {notebook_path} {pyfile_path}",
                jupyter_execute_notebook(notebook_path),
                jupyter_to_html(notebook_path),
                mv(notebook_path, OUTPUT_DIR),
                """python -c "import sys; from datetime import datetime; print(f'End """ + notebook + """: {datetime.now()}', file=sys.stderr)" """,
            ],
            "file_dep": [
                pyfile_path,
                *notebook_tasks[notebook]["file_dep"],
            ],
            "targets": [
                OUTPUT_DIR / f"{notebook_name}.html",
                *notebook_tasks[notebook]["targets"],
            ],
            "clean": True,
        }
# fmt: on

###############################################################
## Task below is for LaTeX compilation
###############################################################


def task_compile_latex_docs():
    """Compile the LaTeX documents to PDFs"""
    file_dep = [
        "./reports/report_example.tex",
        "./reports/my_article_header.sty",
        "./reports/slides_example.tex",
        "./reports/my_beamer_header.sty",
        "./reports/my_common_header.sty",
        "./reports/report_simple_example.tex",
        "./reports/slides_simple_example.tex",
    ]
    targets = [
        "./reports/report_example.pdf",
        "./reports/slides_example.pdf",
        "./reports/report_simple_example.pdf",
        "./reports/slides_simple_example.pdf",
    ]

    return {
        "actions": [
            # My custom LaTeX templates
            "latexmk -xelatex -halt-on-error -cd ./reports/report_example.tex",  # Compile
            "latexmk -xelatex -halt-on-error -c -cd ./reports/report_example.tex",  # Clean
            "latexmk -xelatex -halt-on-error -cd ./reports/slides_example.tex",  # Compile
            "latexmk -xelatex -halt-on-error -c -cd ./reports/slides_example.tex",  # Clean
            # Simple templates based on small adjustments to Overleaf templates
            "latexmk -xelatex -halt-on-error -cd ./reports/report_simple_example.tex",  # Compile
            "latexmk -xelatex -halt-on-error -c -cd ./reports/report_simple_example.tex",  # Clean
            "latexmk -xelatex -halt-on-error -cd ./reports/slides_simple_example.tex",  # Compile
            "latexmk -xelatex -halt-on-error -c -cd ./reports/slides_simple_example.tex",  # Clean
        ],
        "targets": targets,
        "file_dep": file_dep,
        "clean": True,
    }


sphinx_targets = [
    "./docs/index.html",
]


def task_build_chartbook_site():
    """Compile Sphinx Docs"""
    notebook_scripts = [
        Path(notebook_tasks[notebook]["path"]) for notebook in notebook_tasks
    ]
    file_dep = [
        "./README.md",
        "./chartbook.toml",
        *notebook_scripts,
    ]

    return {
        "actions": [
            "chartbook docs build -f",
        ],  # Use docs as build destination
        "targets": sphinx_targets,
        "file_dep": file_dep,
        "task_dep": [
            "run_notebooks",
        ],
        "clean": True,
    }


def task_run_pytest():
    """Run pytest and save results to OUTPUT_DIR"""
    src_py_files = list(Path("./src").glob("*.py"))
    test_output = OUTPUT_DIR / "pytest_results.xml"

    def run_pytest():
        import subprocess

        result = subprocess.run(
            ["pytest", f"--junitxml={test_output}"],
            check=False,  # returncode is handled below
        )
        if result.returncode != 0:
            # Remove the XML so doit won't consider the target up-to-date
            Path(test_output).unlink(missing_ok=True)
            raise RuntimeError(f"pytest failed with exit code {result.returncode}")

    return {
        "actions": [run_pytest],
        "targets": [test_output],
        "file_dep": src_py_files,
        "clean": True,
        "verbosity": 2,
    }
def _lasso_dates():
    """Days the LASSO tasks cover: a small demo, or every sampled day (settings.LASSO_DAYS)."""
    from settings import LASSO_DAYS, LASSO_DEMO_DAYS

    if LASSO_DAYS == "all":
        return PANEL_DATES
    return PANEL_DATES[:LASSO_DEMO_DAYS]


def task_lasso_day():
    """Run the rolling LASSO for one trading day, one task per day.

    Days are independent, so they can run in parallel (`doit -n 8`) or as a
    cluster job array. --force is needed because the driver otherwise skips a
    day whose output already exists, even when the code or the panel changed.
    By default only a small demo of days is covered (settings.LASSO_DAYS).
    """
    for date in _lasso_dates():
        stamp = date.strftime("%Y%m%d")
        yield {
            "name": stamp,
            "actions": [f"python ./src/run_lasso_day.py {date:%Y-%m-%d} --force"],
            "targets": [
                DATA_DIR / "lasso" / f"forecasts_{stamp}.parquet",
                DATA_DIR / "lasso" / f"selected_{stamp}.parquet",
            ],
            "file_dep": [
                "./src/settings.py",
                "./src/lasso_engine.py",
                "./src/run_lasso_day.py",
                "./src/build_minute_panel.py",
                DATA_DIR / "minute_panel" / f"returns_{stamp}.parquet",
            ],
            "clean": True,
        }


def task_oos_fit():
    """Tables I-II: out-of-sample fit of the LASSO and its gain over benchmarks.

    Needs the LASSO forecast file of every day covered by lasso_day (settings.LASSO_DAYS):
    produced by task lasso_day, or copied back from a cluster run into DATA_DIR/lasso.
    replication_estimates.csv is a side output shared with other exhibits (see
    update_estimates in table_oos_fit.py). It is deliberately not a doit target, so
    `doit clean oos_fit` cannot delete other exhibits' rows.
    """
    forecast_files = [DATA_DIR / "lasso" / f"forecasts_{d:%Y%m%d}.parquet" for d in _lasso_dates()]
    panel_files = [DATA_DIR / "minute_panel" / f"returns_{d:%Y%m%d}.parquet" for d in _lasso_dates()]
    return {
        "actions": [f'python ./src/table_oos_fit.py --data-dir "{DATA_DIR}" --output-dir "{OUTPUT_DIR}"'],
        "targets": [OUTPUT_DIR / "table_oos_fit.tex"],
        "file_dep": ["./src/table_oos_fit.py", "./src/paper_values.py", *forecast_files, *panel_files],
        "clean": True,
    }


def task_predictive_influence():
    """Build daily predictor influence from the configured LASSO days."""
    from build_predictive_influence import input_paths

    dates = _lasso_dates()
    date_args = " ".join(f"{day:%Y-%m-%d}" for day in dates)
    inputs = [path for day in dates for path in input_paths(DATA_DIR, day)]

    return {
        "actions": [
            f'python ./src/build_predictive_influence.py --data-dir "{DATA_DIR}" '
            f'--dates {date_args}'
        ],
        "targets": [DATA_DIR / "predictive_influence.parquet"],
        "file_dep": [
            "./src/settings.py",
            "./src/trading_calendar.py",
            "./src/predictive_influence.py",
            "./src/build_predictive_influence.py",
            *inputs,
        ],
        "clean": True,
    }


def task_influence_persistence():
    """Measure monthly predictor persistence and concentration."""
    out = OUTPUT_DIR / "influence_persistence"
    return {
        "actions": ["python ./src/influence_persistence.py"],
        "targets": [out / name for name in (
            "summary.csv", "month_pairs.csv", "concentration.csv",
            "shuffled.csv", "persistence.png",
        )],
        "file_dep": [
            "./src/influence_persistence.py",
            "./src/settings.py",
            DATA_DIR / "predictive_influence.parquet",
            DATA_DIR / "universe.parquet",
        ],
        "clean": True,
    }


def task_influence_characteristics():
    """Explain predictor persistence using stock characteristics."""
    out = OUTPUT_DIR / "influence_characteristics"

    return {
        "actions": ["python ./src/influence_characteristics.py"],
        "targets": [
            out / "monthly_coefficients.csv",
            out / "regression_summary.csv",
        ],
        "file_dep": [
            "./src/influence_characteristics.py",
            "./src/influence_persistence.py",
            "./src/settings.py",
            DATA_DIR / "predictive_influence.parquet",
            DATA_DIR / "universe.parquet",
            DATA_DIR / "characteristics" / "characteristics_daily.parquet",
        ],
        "clean": True,
    }


def task_influence_robustness():
    """Evaluate concentration noise and return availability."""
    original = DATA_DIR / "universe_panel_days.parquet"
    universe = original if original.exists() else DATA_DIR / "universe.parquet"

    out = OUTPUT_DIR / "influence_robustness"

    return {
        "actions": [f'python ./src/influence_robustness.py --universe "{universe}"'],
        "targets": [out / name for name in (
            "run_lengths.csv",
            "concentration_by_day.csv",
            "concentration_benchmark.csv",
            "monthly_coefficients.csv",
            "regression_summary.csv",
        )],
        "file_dep": [
            "./src/settings.py",
            "./src/influence_persistence.py",
            "./src/influence_characteristics.py",
            "./src/influence_robustness.py",
            "./src/figures_selection.py",
            DATA_DIR / "predictive_influence.parquet",
            universe,
            DATA_DIR / "characteristics" / "characteristics_daily.parquet",
            *sorted(
                {DATA_DIR / "minute_panel" / f"returns_{d:%Y%m%d}.parquet"
                 for d in _lasso_dates()}
                | set((DATA_DIR / "minute_panel").glob("returns_*.parquet"))
            ),
            *sorted(
                {DATA_DIR / "lasso" / f"selected_{d:%Y%m%d}.parquet"
                 for d in _lasso_dates()}
                | set((DATA_DIR / "lasso").glob("selected_*.parquet"))
            ),
        ],
        "clean": True,
    }
