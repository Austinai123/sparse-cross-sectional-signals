"""
Rolling OLS benchmark forecasts, shared by the fit and strategy exhibits.

Chinco, Clark-Joseph and Ye (2019) compare the LASSO against OLS forecasts
re-estimated every minute on the previous 30 minutes (p. 12, and Figure 1's
timeline). Table II uses those forecasts to measure fit; Table 5's third
column feeds the AR(3) forecast into the same trading strategy as the LASSO.
Both need identical forecasts, so the construction lives in one place.

The single rule that matters here is that a forecast for minute s may use
returns realised strictly before s. Every function below is written so that
violating it requires changing an index, not just a default, and
`test_benchmarks.py` checks it by overwriting the future with nonsense and
confirming the forecasts do not move.
"""

import warnings

import numpy as np

WINDOW = 30  # paper's rolling estimation window, in minutes (p. 11)


def lag_matrix(series, spec):
    """Build the predictor matrix for a rolling regression.

    Parameters
    ----------
    series : dict of str -> array
        Named return series, all the same length and on the same minute grid.
        `"own"` is the target stock; `"mkt"` is the market proxy.
    spec : list of (str, int)
        Which series to use and how many lags of each, e.g.
        `[("own", 3), ("mkt", 3)]` for the paper's "AR(3), Market" benchmark.

    Returns
    -------
    numpy.ndarray
        Shape (len(series), total lags). Row u holds
        `[x_{u-1}, ..., x_{u-n}]` for each requested series, so a model whose
        target is row u never sees row u itself. The first rows are NaN where
        a lag runs off the start of the day.
    """
    columns = []
    for name, n_lags in spec:
        x = np.asarray(series[name], dtype="float64")
        for k in range(1, n_lags + 1):
            column = np.full(len(x), np.nan)
            column[k:] = x[:-k]
            columns.append(column)
    return np.column_stack(columns)


def rolling_ols_forecast(y, X, positions, window=WINDOW):
    """One-step-ahead OLS forecasts at the given rows, using only earlier rows.

    For target row s the model is fitted on rows s-window .. s-1 (target y_u,
    predictors X[u], which by construction hold returns up to u-1) and then
    applied to X[s], which holds returns up to s-1. Training rows with any
    missing value are dropped; if too few remain, or X[s] itself is
    incomplete, the forecast is NaN rather than a guess.

    Parameters
    ----------
    y : array
        The target stock's returns, indexed by row on the minute grid.
    X : numpy.ndarray
        Predictors from `lag_matrix`.
    positions : sequence of int
        Rows to forecast.
    window : int
        Training window length in minutes.

    Returns
    -------
    numpy.ndarray
        One forecast per entry of `positions`, NaN where not computable.
    """
    y = np.asarray(y, dtype="float64")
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


def market_return(panel):
    """Equal-weighted mean return across the stocks in one day's panel.

    The paper uses the iShares NYSE Composite ETF as its market proxy
    (p. 17). We have no ETF returns, so every exhibit in this project uses the
    equal-weighted cross-sectional mean of the panel instead, and says so.

    Row 0 of a day's panel is all NaN by construction (09:30 has no previous
    minute to difference against), so an empty-slice mean there is expected
    and yields NaN rather than a warning.
    """
    values = np.asarray(panel, dtype="float64")
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", RuntimeWarning)
        return np.nanmean(values, axis=1)


def ar3_forecasts(panel, symbol, positions, window=WINDOW):
    """AR(3) forecasts for one stock at the given rows of one day's panel.

    Convenience wrapper for the benchmark that Table 5 trades on. `panel` is a
    wide (minutes x symbols) DataFrame as written by `build_minute_panel.py`.
    """
    returns = panel.to_numpy(dtype="float64")
    column = panel.columns.get_loc(symbol)
    y = returns[:, column]
    X = lag_matrix({"own": y}, [("own", 3)])
    return rolling_ols_forecast(y, X, positions, window=window)
