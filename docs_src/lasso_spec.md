\# LASSO specification (Chinco, Clark-Joseph and Ye, working paper PDF)



| Item | Paper's spec | PDF page |

|---|---|---|

| Target stocks | 250 NYSE stocks drawn at random before each trading day | 11, 13 |

| Predictors | Lagged returns of all NYSE-listed stocks, 3 lags each, including the target itself (3N, about 6,000) | 7, 11 |

| Estimation window | Rolling L = 30 minutes, refit every minute | 11 (Fig. 1) |

| Penalty | Chosen per stock per window by 10-fold CV (cv.glmnet default) | 12 |

| Standardization | Predictors standardized to mean 0, variance 1 in the window; intercept included | 7, 10 |

| Forecast times | First 10:04am, last 3:59pm, 356 per stock-day | 13 |

| Benchmarks | OLS in the same 30-minute windows, 3 lags; AR(h\*) uses BIC | 12, 17 |

| Missing returns | NOT STATED in the paper | none |



\## Our choices where the paper is silent

\- Missing predictor returns: (decide as a team, e.g. fill with 0)

\- Software: sklearn LassoCV instead of R glmnet

