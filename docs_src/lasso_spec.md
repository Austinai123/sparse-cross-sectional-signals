# LASSO specification (Chinco, Clark-Joseph and Ye)

Page numbers refer to the working-paper PDF (alexchinco.com version). `reports/Paper.pdf`
is the later NBER version; it paginates differently and its table numbers differ (our
Table IV is Table 5 there).

| Item | Paper's spec | Page |
|---|---|---|
| Target stocks | 250 NYSE stocks drawn at random before each trading day | 11, 13 |
| Predictors | Lagged returns of all NYSE-listed stocks, 3 lags each, including the target itself (3N, about 6,000) | 7, 11 |
| Estimation window | Rolling L = 30 minutes, refit every minute | 11 (Fig. 1) |
| Penalty | Chosen per stock per window by 10-fold CV (cv.glmnet default) | 12 |
| Standardization | Predictors standardized to mean 0, variance 1 in the window; intercept included | 7, 10 |
| Forecast times | First 10:04am, last 3:59pm, 356 per stock-day | 13 |
| Benchmarks | OLS in the same 30-minute windows, 3 lags; AR(h*) uses BIC | 12, 17 |
| Missing returns | NOT STATED in the paper | none |

## Our choices where the paper is silent
All of these live in `src/lasso_engine.py` and `src/run_lasso_day.py`.

- **Missing predictor returns are set to 0** (a quiet minute means no price move).
- **Training minutes where the target's return is missing are dropped** from the window,
  so a window can hold fewer than 30 observations (`n_train` records how many).
- **`MIN_TRAIN_ROWS = 15`**: a forecast needs at least 15 usable training minutes,
  otherwise it is missing (NaN). This floor is ours. It means a thinly traded target is
  fitted on a window shorter than 30 minutes instead of getting no forecast.
- **First forecast at row t = 33** (information through 10:03, forecasting 10:04).
  The engine refuses earlier t, because those windows would reach into the always-missing
  09:30 row.
- **Penalty**: sklearn `LassoCV` (10 folds, shuffled, seed 0) instead of R `cv.glmnet`.
  The paper's "lambda + s.e." variant is also reported (`forecast_1se`).
- **Targets**: a seeded uniform draw of 5 stocks per day (the paper draws 250).
