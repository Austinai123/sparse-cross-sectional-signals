"""
Tables I and II of Chinco, Clark-Joseph and Ye (2019): out-of-sample fit.

For every stock-day with LASSO forecasts (files written by run_lasso_day.py)
this script measures, with the paper's regressions (Equations 9-11):

  * the adjusted R2 of the LASSO forecast alone (Table I),
  * the adjusted R2 of a benchmark forecast alone, and the increase in adjusted
    R2 when the LASSO forecast is added to it (Table II).

Benchmarks are OLS forecasts re-estimated every minute on the previous 30
minutes (the paper's rolling window), with an intercept: AR(1)-AR(5) in the
stock's own lagged returns, 3 lags of the market, and AR(3) plus market.
Estimates are means over stock-days; the standard error is the standard
deviation across stock-days divided by sqrt(number of stock-days), i.e.
clustered by stock-day as in the paper and in docs_src/TOLERANCES.md.

Choices the paper does not fully pin down, or that our data forces:
  * Market = equal-weighted mean return of every stock in that day's panel, not
    the iShares ETF the paper uses (we have no ETF returns).
  * Not replicated: AR(h*) (BIC lag choice) and the industry, size and value
    benchmarks (need SIC codes and ETF returns). Table I's a-bar and b-bar are
    not replicated: the paper reports them in "% per month" without saying how a
    minute-level coefficient is converted.
  * All three regressions for a benchmark use the same minutes: those where the
    realized return, the LASSO forecast and the benchmark forecast all exist.
  * R2 does not depend on the scale of the forecast, so forecasts are not
    standardized (the paper standardizes to compare slope coefficients).

Outputs: _output/replication_estimates.csv (merged with other exhibits' rows,
columns table,row,column,estimate,se) and _output/table_oos_fit.tex.
"""
import argparse
from pathlib import Path

import numpy as np
import pandas as pd

import exhibits

import paper_values as pv

WINDOW = 30
MIN_OBS = 50  # stock-days with fewer usable forecast minutes are skipped

# Row order follows the paper's Table II. Each spec lists (series, number of lags).
BENCHMARKS = {
    "AR(3)": [("own", 3)],
    "Market": [("mkt", 3)],
    "AR(3), Market": [("own", 3), ("mkt", 3)],
    "AR(1)": [("own", 1)],
    "AR(2)": [("own", 2)],
    "AR(4)": [("own", 4)],
    "AR(5)": [("own", 5)],
}


def lag_matrix(series, spec):
    """Predictors for every target row u: [x_{u-1}, ..., x_{u-n}] for each (name, n)."""
    columns = []
    for name, n_lags in spec:
        x = series[name]
        for k in range(1, n_lags + 1):
            column = np.full(len(x), np.nan)
            column[k:] = x[:-k]
            columns.append(column)
    return np.column_stack(columns)


def rolling_ols_forecast(y, X, positions, window=WINDOW):
    """OLS forecast of row s for each s in `positions`, using only rows before s.

    For target row s the model is fitted on rows s-window .. s-1 (target y_u,
    predictors X[u], which hold returns up to u-1) and applied to X[s], which
    holds returns up to s-1. Rows with a missing value are dropped; if too few
    remain, or X[s] is incomplete, the forecast is NaN.
    """
    out = np.full(len(positions), np.nan)
    n_regressors = X.shape[1]
    for i, s in enumerate(positions):
        low = s - window
        if low < 0 or not np.isfinite(X[s]).all():
            continue
        X_train, y_train = X[low:s], y[low:s]
        ok = np.isfinite(y_train) & np.isfinite(X_train).all(axis=1)
        if ok.sum() < n_regressors + 3:
            continue
        design = np.column_stack([np.ones(ok.sum()), X_train[ok]])
        beta = np.linalg.lstsq(design, y_train[ok], rcond=None)[0]
        out[i] = beta[0] + X[s] @ beta[1:]
    return out


def adjusted_r2_pct(y, regressors):
    """Adjusted R2, in percent, of an OLS regression of y on regressors plus a constant."""
    n, k = len(y), regressors.shape[1]
    design = np.column_stack([np.ones(n), regressors])
    beta = np.linalg.lstsq(design, y, rcond=None)[0]
    resid = y - design @ beta
    total = ((y - y.mean()) ** 2).sum()
    if total == 0:
        return np.nan
    r2 = 1.0 - (resid @ resid) / total
    return 100.0 * (1.0 - (1.0 - r2) * (n - 1) / (n - k - 1))


def stock_day_rows(day_forecasts, panel, date, benchmarks=BENCHMARKS):
    """Fit statistics for each stock in one day's forecast file.

    Returns tuples (date, symbol, benchmark, lasso_r2, bmk_r2, dr2), with R2 in
    percent and dr2 in percentage points. Each stock-day also gets one row with
    benchmark "LASSO" holding the LASSO-alone fit, so Table I's sample does not
    depend on any benchmark having enough usable minutes.
    """
    returns = panel.to_numpy(dtype="float64")
    market = np.nanmean(returns, axis=1)
    rows = []
    for symbol, group in day_forecasts.groupby("symbol"):
        group = group.sort_values("minute")
        column = panel.columns.get_loc(symbol)
        positions = panel.index.get_indexer(group["minute"])
        if (positions < 0).any():
            raise ValueError(f"{symbol} {date}: forecast minutes not found in the panel")
        y = group["realized"].to_numpy(dtype="float64")
        f_lasso = group["forecast"].to_numpy(dtype="float64")
        ok = np.isfinite(y) & np.isfinite(f_lasso)
        if ok.sum() < MIN_OBS:
            continue
        lasso_r2 = adjusted_r2_pct(y[ok], f_lasso[ok, None])
        rows.append((date, symbol, "LASSO", lasso_r2, np.nan, np.nan))
        series = {"own": returns[:, column], "mkt": market}
        for name, spec in benchmarks.items():
            X = lag_matrix(series, spec)
            f_bmk = rolling_ols_forecast(returns[:, column], X, positions)
            use = ok & np.isfinite(f_bmk)
            if use.sum() < MIN_OBS:
                continue
            r2_bmk = adjusted_r2_pct(y[use], f_bmk[use, None])
            r2_both = adjusted_r2_pct(y[use], np.column_stack([f_lasso[use], f_bmk[use]]))
            rows.append((date, symbol, name, lasso_r2, r2_bmk, r2_both - r2_bmk))
    return rows


def mean_and_se(values):
    """Mean across stock-days and its standard error (std / sqrt(n))."""
    values = np.asarray(values, dtype="float64")
    values = values[np.isfinite(values)]
    return float(values.mean()), float(values.std(ddof=1) / np.sqrt(len(values)))


def summarize(stat_rows, benchmarks=BENCHMARKS):
    """Turn per-stock-day rows into (table, row, column, estimate, se) estimates."""
    df = pd.DataFrame(stat_rows, columns=["date", "symbol", "benchmark", "lasso_r2", "bmk_r2", "dr2"])
    estimates = []
    lasso_only = df[df["benchmark"] == "LASSO"]
    estimate, se = mean_and_se(lasso_only["lasso_r2"])
    estimates.append(("I", "r2", "mean", estimate, se))
    for name in benchmarks:
        sub = df[df["benchmark"] == name]
        if sub.empty:
            continue
        for column in ("bmk_r2", "dr2"):
            estimate, se = mean_and_se(sub[column])
            estimates.append(("II", name, column, estimate, se))
    return estimates, lasso_only["date"].nunique(), lasso_only.shape[0]


def update_estimates(path, new_rows):
    """Merge rows into replication_estimates.csv, replacing rows with the same key."""
    columns = ["table", "row", "column", "estimate", "se"]
    new = pd.DataFrame(new_rows, columns=columns)
    path = Path(path)
    if path.exists():
        old = pd.read_csv(path)
        keys = set(map(tuple, new[["table", "row", "column"]].to_numpy()))
        keep = [tuple(k) not in keys for k in old[["table", "row", "column"]].to_numpy()]
        new = pd.concat([old[keep], new], ignore_index=True)
    path.parent.mkdir(parents=True, exist_ok=True)
    new.to_csv(path, index=False)
    return new


def latex_table(estimates, n_days, n_stock_days):
    """A self-contained LaTeX table (with caption) comparing our estimates to the paper."""
    ours = {(t, r, c): (e, s) for t, r, c, e, s in estimates}
    lines = [
        "\\begin{table}[htbp]",
        "\\centering",
        "\\begin{tabular}{lrrrr}",
        "\\hline",
        "Benchmark & $\\bar R^2_{Bmk}$ paper & ours & $\\Delta\\bar R^2$ paper & ours (s.e.) \\\\",
        "\\hline",
    ]
    for name in BENCHMARKS:
        if ("II", name, "dr2") not in ours:
            continue
        paper = pv.TABLE_II[name]
        b_est, _ = ours[("II", name, "bmk_r2")]
        d_est, d_se = ours[("II", name, "dr2")]
        lines.append(
            f"{name} & {paper['bmk_r2'][0]:.3f} & {b_est:.3f} & "
            f"{paper['dr2'][0]:.3f} & {d_est:.3f} ({d_se:.3f}) \\\\")
    lines += ["\\hline", "\\end{tabular}"]
    lasso_est, lasso_se = ours[("I", "r2", "mean")]
    ar3 = ours.get(("II", "AR(3)", "dr2"))
    takeaway = ""
    if ar3 is not None:
        sign = "adds" if ar3[0] > 0 else "does not add"
        takeaway = (f" Adding the LASSO forecast to an AR(3) benchmark {sign} "
                    f"{abs(ar3[0]):.2f} percentage points of adjusted $R^2$ "
                    f"(paper: {pv.TABLE_II['AR(3)']['dr2'][0]:.3f}).")
    lines.append(
        "\\caption{Out-of-sample fit, in percent, of rolling 30-minute OLS benchmarks and the "
        "increase in adjusted $R^2$ from adding the LASSO forecast. "
        f"The LASSO alone explains {lasso_est:.2f}\\% (s.e. {lasso_se:.2f}; paper "
        f"{pv.TABLE_I['r2'][0]:.3f}\\%).{takeaway} "
        f"Sample: {n_stock_days} stock-days over {n_days} days, versus about 503,000 "
        "stock-days in the paper, so standard errors are far larger. Market is the "
        "equal-weighted mean of all stocks in the panel, not an ETF.}")
    lines += ["\\label{tab:oos_fit}", "\\end{table}", ""]
    return "\n".join(lines)


def main(argv=None):
    """Read forecast and panel files, write estimates and the LaTeX table."""
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--data-dir", default=None, help="folder with minute_panel/ and lasso/")
    exhibits.add_window_argument(parser)
    parser.add_argument("--output-dir", default=None, help="folder for csv and tex output")
    args = parser.parse_args(argv)

    if args.data_dir:
        data_dir = Path(args.data_dir)
    else:
        from settings import config
        data_dir = Path(config("DATA_DIR"))
    if args.output_dir:
        output_dir = Path(args.output_dir)
    else:
        from settings import config
        output_dir = Path(config("OUTPUT_DIR"))

    stat_rows = []
    files = sorted((data_dir / "lasso").glob("forecasts_*.parquet"))
    wanted = set(exhibits.select_window(
        [pd.Timestamp(p.stem.removeprefix("forecasts_")) for p in files], args.window))
    files = [p for p in files
             if pd.Timestamp(p.stem.removeprefix("forecasts_")) in wanted]
    print(exhibits.describe_window(
        args.window,
        [pd.Timestamp(p.stem.removeprefix("forecasts_")) for p in files]))
    if not files:
        raise SystemExit(f"no forecast files in {data_dir / 'lasso'}")
    for path in files:
        stamp = path.stem.removeprefix("forecasts_")
        date = pd.Timestamp(stamp)
        panel = pd.read_parquet(data_dir / "minute_panel" / f"returns_{stamp}.parquet")
        stat_rows += stock_day_rows(pd.read_parquet(path), panel, date)
        print(f"{date.date()}: {len(stat_rows)} stock-day-benchmark rows so far")

    estimates, n_days, n_stock_days = summarize(stat_rows)
    update_estimates(output_dir / "replication_estimates.csv",
                     exhibits.suffix_rows(estimates, args.window))
    (output_dir / exhibits.windowed_name("table_oos_fit.tex", args.window)).write_text(latex_table(estimates, n_days, n_stock_days))
    print(f"{n_stock_days} stock-days over {n_days} days; wrote estimates and table to {output_dir}")


if __name__ == "__main__":
    main()