"""
Rolling LASSO forecast engine for Chinco, Clark-Joseph and Ye (2019).

Takes a (minutes x stocks) matrix of one-minute returns and, for one target
stock and one minute t, estimates a LASSO on the previous L = 30 minutes using
3 lags of every stock's return as predictors, then forecasts the target's
return in minute t + 1 (paper Section I.B, Figure 1, Equations 7-8).

Choices the paper does not state (documented in docs_src/lasso_spec.md):
  * Missing (NaN) predictor returns are set to 0 (no trade = no price move).
  * Training minutes where the TARGET return is missing are dropped.
  * Predictors are standardized inside each window; constant columns are
    dropped. The penalty is chosen by 10-fold CV (sklearn LassoCV, which
    mirrors R's cv.glmnet but is not numerically identical).

This file only does estimation. Data loading lives elsewhere.
"""
import numpy as np
from sklearn.linear_model import LassoCV
from sklearn.model_selection import KFold

WINDOW = 30
N_LAGS = 3
N_FOLDS = 10
MIN_TRAIN_ROWS = 15  # fewer usable minutes than this -> no forecast


def lagged_predictors(returns, target_rows, n_lags=N_LAGS):
    """Predictors for targets at `target_rows`: returns at s-1, ..., s-n_lags.

    Column j holds stock (j % N) at lag (j // N) + 1. Using only rows strictly
    before each target row is what rules out look-ahead bias.
    """
    target_rows = np.asarray(target_rows)
    blocks = [returns[target_rows - k - 1] for k in range(n_lags)]
    return np.hstack(blocks)


def forecast_one(returns, target_idx, t, window=WINDOW, n_lags=N_LAGS, seed=0):
    """Forecast stock `target_idx`'s return in minute t+1 using data up to t.

    Returns a dict with: forecast, alpha (penalty), selected (column indices
    with nonzero coefficients), n_train. forecast is NaN if too few usable rows.
    """
    first_row = t - window + 1
    if first_row - n_lags < 0:
        raise ValueError("Not enough history before t for this window and lag count")
    filled = np.nan_to_num(returns, nan=0.0)  # predictors: missing -> 0
    train_rows = np.arange(first_row, t + 1)
    y = returns[train_rows, target_idx]
    keep = ~np.isnan(y)
    if keep.sum() < MIN_TRAIN_ROWS:
        return {"forecast": np.nan, "alpha": np.nan,
                "selected": np.array([], dtype=int), "n_train": int(keep.sum())}
    X = lagged_predictors(filled, train_rows[keep], n_lags)
    y = y[keep]
    x_new = lagged_predictors(filled, [t + 1], n_lags)

    mu, sd = X.mean(axis=0), X.std(axis=0)
    live = sd > 0
    Z = (X[:, live] - mu[live]) / sd[live]
    z_new = (x_new[:, live] - mu[live]) / sd[live]

    folds = KFold(n_splits=min(N_FOLDS, len(y)), shuffle=True, random_state=seed)
    model = LassoCV(cv=folds, fit_intercept=True, max_iter=5000).fit(Z, y)
    live_idx = np.flatnonzero(live)
    selected = live_idx[np.flatnonzero(model.coef_)]
    return {"forecast": float(model.predict(z_new)[0]), "alpha": float(model.alpha_),
            "selected": selected, "n_train": int(len(y))}