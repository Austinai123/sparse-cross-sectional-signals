"""
Rolling LASSO forecast engine for Chinco, Clark-Joseph and Ye (2019).

Takes a (minutes x stocks) matrix of one-minute returns and, for one target
stock and one minute t, estimates a LASSO on the previous L = 30 minutes using
3 lags of every stock's return as predictors, then forecasts the target's
return in minute t + 1 (paper Section I.B, Figure 1, Equations 7-8).

Two penalty choices are reported for every forecast:
  * the penalty that minimizes the 10-fold cross-validation error (the paper's
    main specification), and
  * the largest penalty whose cross-validation error is within one standard
    error of that minimum (the paper's "lambda + s.e." robustness row,
    Table CI), which selects fewer predictors.

Choices the paper does not state (documented in docs_src/lasso_spec.md):
  * Missing (NaN) predictor returns are set to 0 (no trade = no price move).
  * Training minutes where the TARGET return is missing are dropped.
  * Predictors are standardized inside each window; constant columns are
    dropped. The penalty is chosen by sklearn LassoCV, which mirrors R's
    cv.glmnet but is not numerically identical.
  * Coefficients are reported in raw-return units, so that
    forecast = intercept + coef . (lagged returns of the selected predictors).

This file only does estimation. Data loading lives elsewhere.
"""
import numpy as np
from sklearn.linear_model import Lasso, LassoCV
from sklearn.model_selection import KFold

WINDOW = 30
N_LAGS = 3
N_FOLDS = 10
MIN_TRAIN_ROWS = 15  # fewer usable minutes than this -> no forecast (our floor; the
# paper does not say. It means a thinly traded target is fitted on fewer than 30 minutes.)


def lagged_predictors(returns, target_rows, n_lags=N_LAGS):
    """Predictors for targets at `target_rows`: returns at s-1, ..., s-n_lags.

    Column j holds stock (j % N) at lag (j // N) + 1. Using only rows strictly
    before each target row is what rules out look-ahead bias.
    """
    target_rows = np.asarray(target_rows)
    blocks = [returns[target_rows - k - 1] for k in range(n_lags)]
    return np.hstack(blocks)


def one_standard_error_alpha(model):
    """Largest penalty whose mean CV error is within one s.e. of the minimum."""
    folds = model.mse_path_
    mean_cv = folds.mean(axis=1)
    se_cv = folds.std(axis=1, ddof=1) / np.sqrt(folds.shape[1])
    best = int(np.argmin(mean_cv))
    within = mean_cv <= mean_cv[best] + se_cv[best]
    return float(model.alphas_[within].max())


def _empty_result(n_train):
    """What a forecast looks like when there are too few usable minutes."""
    return {"forecast": np.nan, "alpha": np.nan, "intercept": np.nan,
            "selected": np.array([], dtype=int), "coef": np.array([]),
            "forecast_1se": np.nan, "alpha_1se": np.nan, "n_selected_1se": 0,
            "n_train": int(n_train)}


def forecast_one(returns, target_idx, t, window=WINDOW, n_lags=N_LAGS, seed=0):
    """Forecast stock `target_idx`'s return in minute t+1 using data up to t.

    Returns a dict with: forecast, alpha (the CV-minimizing penalty), intercept,
    selected (column indices with nonzero coefficients), coef (their coefficients
    in raw-return units), forecast_1se, alpha_1se and n_selected_1se (the
    one-standard-error variant), and n_train. Forecasts are NaN if too few
    usable rows.
    """
    first_row = t - window + 1
    # Row 0 of a day's panel (09:30) is always missing and carries no return, so
    # no window may use it: the earliest legal window starts at row n_lags + 1.
    if first_row - n_lags < 1:
        raise ValueError("Not enough history before t for this window and lag count")
    filled = np.nan_to_num(returns, nan=0.0)  # predictors: missing -> 0
    train_rows = np.arange(first_row, t + 1)
    y = returns[train_rows, target_idx]
    keep = ~np.isnan(y)
    if keep.sum() < MIN_TRAIN_ROWS:
        return _empty_result(keep.sum())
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
    nonzero = np.flatnonzero(model.coef_)
    selected = live_idx[nonzero]
    # Undo the standardization: intercept_std + sum b_std (x - mu) / sd
    #                         = [intercept_std - sum b_std mu / sd] + sum (b_std / sd) x
    coef_raw = model.coef_[nonzero] / sd[selected]
    intercept_raw = float(model.intercept_ - np.sum(model.coef_ * mu[live] / sd[live]))

    alpha_1se = one_standard_error_alpha(model)
    refit = Lasso(alpha=alpha_1se, fit_intercept=True, max_iter=5000).fit(Z, y)
    return {"forecast": float(model.predict(z_new)[0]), "alpha": float(model.alpha_),
            "intercept": intercept_raw, "selected": selected, "coef": coef_raw,
            "forecast_1se": float(refit.predict(z_new)[0]), "alpha_1se": alpha_1se,
            "n_selected_1se": int(np.count_nonzero(refit.coef_)),
            "n_train": int(len(y))}
