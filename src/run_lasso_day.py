"""
Driver: run the rolling LASSO for one trading day of the minute-return panel.

Input is one day's wide return panel (390 minutes x N stocks, row 0 = 09:30 and
always NaN) as written by build_minute_panel.py. For a seeded random draw of
target stocks, it forecasts each target's return for every minute from 10:04
to 15:59 (356 forecasts on a full day) with lasso_engine.forecast_one, using
ALL stocks in the panel as predictors.

Outputs, one pair of parquet files per day (so days can run as a job array):
    <data>/lasso/forecasts_YYYYMMDD.parquet  one row per target-minute:
        date, symbol, minute, forecast, realized, alpha, n_selected, n_train,
        intercept, forecast_1se, alpha_1se, n_selected_1se
    <data>/lasso/selected_YYYYMMDD.parquet   one row per selected predictor:
        date, symbol, minute, predictor, lag, coef
A run limited with --max-minutes is a trial: it writes to <data>/lasso_trial/,
so it can never be mistaken for a finished day.

Targets are drawn uniformly at random, seeded by --seed and the date, from every
stock in that day's panel. The paper draws 250 stocks before the day starts; we
draw few. We apply no activity screen: such a screen would use same-day
information that is not known when targets are chosen. Stocks that barely trade
simply produce missing forecasts, which the exhibits skip. (--min-target-returns
exists only for sensitivity checks.)
"""
import argparse
from pathlib import Path

import numpy as np
import pandas as pd
from joblib import Parallel, delayed

import lasso_engine as le

N_TARGETS = 5
DEFAULT_SEED = 20051203  # equal to settings.PANEL_SAMPLE_SEED; a test checks this

FORECAST_COLUMNS = [
    "date", "symbol", "minute", "forecast", "realized", "alpha", "n_selected",
    "n_train", "intercept", "forecast_1se", "alpha_1se", "n_selected_1se"]
SELECTED_COLUMNS = ["date", "symbol", "minute", "predictor", "lag", "coef"]


def forecast_times(n_rows):
    """Row positions t at which forecasts are made; each predicts row t + 1.

    First t leaves a full 30-minute window of 3-lag predictors that never
    touches the NaN 09:30 row; last t predicts the final minute (15:59).
    On a 390-row day this gives 356 forecasts (targets 10:04 ... 15:59).
    """
    return list(range(le.WINDOW + le.N_LAGS, n_rows - 1))


def choose_targets(returns, date, n_targets=N_TARGETS, seed=DEFAULT_SEED, min_returns=0):
    """Seeded random draw of target column positions for one day.

    With the default min_returns=0 every stock in the panel can be drawn.
    """
    eligible = np.flatnonzero(returns.notna().sum().to_numpy() >= min_returns)
    rng = np.random.default_rng([seed, int(pd.Timestamp(date).strftime("%Y%m%d"))])
    k = min(n_targets, len(eligible))
    return sorted(rng.choice(eligible, size=k, replace=False).tolist())


def _run_target(R, j, times):
    """All forecasts for one target column; returns plain lists of results."""
    return j, [(t, le.forecast_one(R, j, t)) for t in times]


def run_day_from_returns(returns, date, n_targets=N_TARGETS, seed=DEFAULT_SEED,
                         max_minutes=None, n_jobs=1, min_target_returns=0):
    """Run the LASSO for one day. Returns (forecasts, selected) DataFrames."""
    R = returns.to_numpy(dtype="float64")
    symbols = list(returns.columns)
    n_stocks = len(symbols)
    minutes = returns.index
    times = forecast_times(len(R))
    if max_minutes is not None:
        times = times[:max_minutes]
    targets = choose_targets(returns, date, n_targets=n_targets, seed=seed,
                             min_returns=min_target_returns)
    day = pd.Timestamp(date).normalize()

    results = Parallel(n_jobs=n_jobs)(delayed(_run_target)(R, j, times) for j in targets)

    fc_rows, sel_rows = [], []
    for j, outs in results:
        for t, out in outs:
            fc_rows.append((day, symbols[j], minutes[t + 1], out["forecast"],
                            R[t + 1, j], out["alpha"], len(out["selected"]),
                            out["n_train"], out["intercept"], out["forecast_1se"],
                            out["alpha_1se"], out["n_selected_1se"]))
            for col, coef in zip(out["selected"], out["coef"]):
                sel_rows.append((day, symbols[j], minutes[t + 1],
                                 symbols[col % n_stocks], col // n_stocks + 1,
                                 float(coef)))
    forecasts = pd.DataFrame(fc_rows, columns=FORECAST_COLUMNS)
    selected = pd.DataFrame(sel_rows, columns=SELECTED_COLUMNS)
    return forecasts, selected


def lasso_paths(date, data_dir, trial=False):
    """Output paths (forecasts, selected) for one day; trials get their own folder."""
    stamp = pd.Timestamp(date).strftime("%Y%m%d")
    folder = Path(data_dir) / ("lasso_trial" if trial else "lasso")
    return folder / f"forecasts_{stamp}.parquet", folder / f"selected_{stamp}.parquet"


def write_lasso_day(forecasts, selected, date, data_dir, trial=False):
    """Write a day's outputs to their canonical paths."""
    fc_path, sel_path = lasso_paths(date, data_dir, trial=trial)
    fc_path.parent.mkdir(parents=True, exist_ok=True)
    forecasts.to_parquet(fc_path, index=False)
    selected.to_parquet(sel_path, index=False)
    return fc_path, sel_path


def panel_file(date, data_dir):
    """Path of one day's return panel, as written by build_minute_panel.py."""
    stamp = pd.Timestamp(date).strftime("%Y%m%d")
    return Path(data_dir) / "minute_panel" / f"returns_{stamp}.parquet"


def panel_days(data_dir):
    """Trading days that have a return panel under `data_dir`."""
    folder = Path(data_dir) / "minute_panel"
    stems = sorted(p.stem.removeprefix("returns_") for p in folder.glob("returns_*.parquet"))
    return [pd.Timestamp(s) for s in stems]


def main(argv=None):
    """Command line: run one day (or every available day) and write results.

    With --data-dir the driver reads and writes plain parquet files under that
    folder and imports nothing from the rest of the project, so it runs on a
    cluster that only has numpy, pandas, scikit-learn, pyarrow and joblib.
    """
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("date", nargs="?", help="Trading day, e.g. 2005-01-03")
    parser.add_argument("--all", action="store_true", help="every day with a panel")
    parser.add_argument("--n-targets", type=int, default=N_TARGETS)
    parser.add_argument("--seed", type=int, default=DEFAULT_SEED)
    parser.add_argument("--min-target-returns", type=int, default=0,
                        help="sensitivity only: require this many returns that day")
    parser.add_argument("--max-minutes", type=int, default=None,
                        help="trial run of the first N forecasts; writes to lasso_trial/")
    parser.add_argument("--jobs", type=int, default=1)
    parser.add_argument("--force", action="store_true", help="recompute existing days")
    parser.add_argument("--data-dir", default=None,
                        help="folder holding minute_panel/ and receiving lasso/ "
                             "(default: the project's DATA_DIR)")
    args = parser.parse_args(argv)
    if not args.all and not args.date:
        parser.error("give a date or --all")

    if args.data_dir:
        data_dir = Path(args.data_dir)
    else:
        from build_minute_panel import DATA_DIR
        data_dir = Path(DATA_DIR)

    trial = args.max_minutes is not None
    dates = panel_days(data_dir) if args.all else [pd.Timestamp(args.date)]
    for date in dates:
        fc_path, sel_path = lasso_paths(date, data_dir, trial=trial)
        if fc_path.exists() and sel_path.exists() and not args.force:
            print(f"skip {date.date()} (done)")
            continue
        returns = pd.read_parquet(panel_file(date, data_dir))
        forecasts, selected = run_day_from_returns(
            returns, date, n_targets=args.n_targets, seed=args.seed,
            max_minutes=args.max_minutes, n_jobs=args.jobs,
            min_target_returns=args.min_target_returns)
        write_lasso_day(forecasts, selected, date, data_dir, trial=trial)
        print(f"{date.date()}: {len(forecasts)} forecasts, {len(selected)} selections")


if __name__ == "__main__":
    main()
