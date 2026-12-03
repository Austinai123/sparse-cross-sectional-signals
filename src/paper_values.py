"""
Published numbers from Chinco, Clark-Joseph and Ye (2019), "Sparse Signals in
the Cross-Section of Returns", Journal of Finance 74(1). Working-paper PDF.

DATA ONLY. This module imports nothing from the pipeline, so it can be read as
a standalone reference and diffed against the PDF.

TRANSCRIPTION HAZARD -- read before editing:
  * Transcribe from the PDF, never from our own output.
  * Units differ by table. Each block says its unit; do not convert here.
    - Table I: a_bar and b_bar are % per month, R2 is percent.
    - Table II: R2 levels in percent, delta R2 in percentage points.
    - Table IV: Sharpe ratios annualized; alphas in % per year.
    - Table V: average number of trades per minute OUT OF 250 target stocks.
      Our design has fewer targets, so tests compare shares, not counts.
  * (value, se) pairs: se is the paper's standard error clustered by stock-day.
  * Do not edit a value after seeing pipeline results. Change it only in a PR
    that cites the PDF page, and have a second person re-check the page.
  * test_paper_values.py checks every confidence interval against its point
    estimate and standard error, which catches most typos.
"""

SAMPLE = {
    "start": "2005-01-03",
    "end": "2012-12-31",
    "n_days": 2013,
    "targets_per_day": 250,
    "forecasts_per_stock_day": 356,
    "window_minutes": 30,
    "n_lags": 3,
    "cv_folds": 10,
}

# Table I (p. 14): LASSO out-of-sample fit. (estimate, se, ci_low, ci_high)
TABLE_I = {
    "a_bar": (0.002, 0.002, None, None),   # % per month; no CI printed
    "b_bar": (1.433, 0.017, 1.399, 1.467),  # % per month
    "r2": (2.467, 0.027, 2.414, 2.520),     # percent
}

# Table II (p. 18): LASSO increase in out-of-sample fit over a benchmark.
# row -> {"bmk_r2": (est, se), "dr2": (est, se, ci_low, ci_high)}; p-values 0.000
TABLE_II = {
    "AR(3)": {"bmk_r2": (7.365, 0.076), "dr2": (1.185, 0.012, 1.162, 1.208)},
    "Market": {"bmk_r2": (0.311, 0.003), "dr2": (2.469, 0.027, 2.416, 2.522)},
    "AR(3), Market": {"bmk_r2": (5.553, 0.058), "dr2": (1.424, 0.015, 1.395, 1.453)},
    "AR(1)": {"bmk_r2": (6.061, 0.052), "dr2": (1.288, 0.013, 1.263, 1.314)},
    "AR(2)": {"bmk_r2": (7.309, 0.071), "dr2": (1.165, 0.012, 1.143, 1.188)},
    "AR(4)": {"bmk_r2": (7.174, 0.076), "dr2": (1.238, 0.012, 1.214, 1.262)},
    "AR(5)": {"bmk_r2": (6.725, 0.074), "dr2": (1.307, 0.013, 1.282, 1.332)},
    "AR(h*)": {"bmk_r2": (8.031, 0.080), "dr2": (1.134, 0.011, 1.113, 1.156)},
    "Market, Industry": {"bmk_r2": (0.314, 0.007), "dr2": (2.436, 0.027, 2.384, 2.489)},
    "Market, Size, Value": {"bmk_r2": (0.214, 0.003), "dr2": (2.443, 0.027, 2.390, 2.496)},
    "AR(3), Market, Industry, Size, Value": {
        "bmk_r2": (1.443, 0.015), "dr2": (2.232, 0.024, 2.184, 2.279)},
}

# Table IV (p. 26): forecast-implied strategies net of trading costs.
# Annualized Sharpe ratios (no standard errors printed).
TABLE_IV_SHARPE = {"SP500": 0.123, "LASSO": 1.791, "AR3": -0.662}
SP500_EXCESS_RETURN_PCT_PER_YEAR = 2.719  # p. 25
# Abnormal returns of the LASSO strategy: row -> {column: (estimate, se)}.
# alpha in % per year; factor loadings dimensionless.
TABLE_IV_ALPHA = {
    "market": {"alpha": (2.709, 0.034), "mkt": (0.004, 0.002)},
    "3factor": {"alpha": (2.713, 0.034), "mkt": (0.004, 0.002),
                "hml": (-0.004, 0.004), "smb": (0.000, 0.003)},
    "4factor": {"alpha": (2.707, 0.034), "mkt": (0.005, 0.002),
                "hml": (-0.004, 0.004), "smb": (0.003, 0.004),
                "mom": (0.003, 0.004)},
}

# Table V (p. 28): trades per minute out of 250 possible, no standard errors.
TABLE_V_AGGREGATE = {   # row -> {"LASSO": x, "AR3": y}
    "trades": {"LASSO": 8.624, "AR3": 17.643},
    "buy_orders": {"LASSO": 4.306, "AR3": 8.887},
    "successful": {"LASSO": 2.600, "AR3": 6.538},
}
TABLE_V_BY_CHARACTERISTIC = {  # LASSO only; columns as printed
    "trades": {"mktcap_high": 5.188, "volume_high": 5.115,
               "volatility_high": 4.821, "spread_low": 5.114},
    "buy_orders": {"mktcap_high": 2.592, "volume_high": 2.555,
                   "volatility_high": 2.407, "spread_low": 2.556},
    "successful": {"mktcap_high": 1.578, "volume_high": 1.533,
                   "volatility_high": 1.467, "spread_low": 1.550},
}

# Table VI (p. 30): logit of "ever selected". Coefficients are log-odds
# (estimate, se, marginal effect in percent). "single" = columns 1-5 (one
# variable at a time); "joint" = final column (all together).
# CHECK AGAINST PDF: column assignment was inferred from the text on pp. 28-29.
TABLE_VI = {
    "mktcap_high": {"single": (0.005, 0.004, 0.11), "joint": (0.003, 0.007, 0.07)},
    "volume_high": {"single": (0.004, 0.004, 0.09), "joint": (0.001, 0.006, 0.01)},
    "volatility_high": {"single": (-0.005, 0.004, 0.13), "joint": (-0.004, 0.004, 0.10)},
    "spread_low": {"single": (0.002, 0.004, 0.05), "joint": (0.006, 0.006, 0.15)},
    "same_industry": {"single": (-0.046, 0.006, 1.15), "joint": (-0.046, 0.006, 1.14)},
}

# Table VII (p. 36): selection-rate change around revenue news flashes, relative
# to minute h = 0. (estimate, se), standard errors clustered by year.
# Paper uses Ravenpack/Dow Jones; we can only use EDGAR 8-K, so these are NOT
# numerically tested. Qualitative claims only (see CLAIMS).
# CHECK AGAINST PDF: column assignment inferred from the text on p. 37.
TABLE_VII_COARSE = {
    "scheduled": {"-30<=h<0": (-0.115, 0.058), "30>=h>0": (-0.141, 0.054)},
    "unscheduled": {"-30<=h<0": (0.113, 0.101), "30>=h>0": (0.026, 0.091)},
}
TABLE_VII_UNSCHEDULED_FINE = {
    "-30<=h<-20": (-0.029, 0.120), "-20<=h<-10": (0.153, 0.124),
    "-10<=h<0": (0.203, 0.094), "10>=h>0": (0.008, 0.086),
    "20>=h>10": (0.001, 0.108), "30>=h>20": (0.069, 0.109),
}
TABLE_VII_SCHEDULED_FINE = {
    "-30<=h<-20": (-0.139, 0.072), "-20<=h<-10": (-0.124, 0.070),
    "-10<=h<0": (-0.086, 0.056), "10>=h>0": (-0.156, 0.050),
    "20>=h>10": (-0.126, 0.063), "30>=h>20": (-0.142, 0.066),
}

# Figures 4-6 and text (pp. 5, 29, 31-33): headline numbers.
FIGURES = {
    "penalty_lambda_pct_per_month_mean": 2.5,   # Fig. 4
    "n_predictors_selected_mean": 12.7,         # Fig. 6
    "duration_minutes_p95": 14.2,               # Fig. 5: <5% last longer
    "duration_minutes_p99": 25.2,               # Fig. 5: <1% last longer
    "duration_minutes_p80": 5.1,                # Fig. 5 x-axis tick at 20%
}

# Qualitative claims: the sturdiest tests given our much smaller sample.
CLAIMS = [
    "lasso_r2_positive",
    "ar3_r2_exceeds_lasso_r2",
    "lasso_improves_on_ar3",
    "market_improvement_exceeds_ar3_improvement",
    "lasso_sharpe_exceeds_ar3_sharpe",
    "ar3_strategy_loses_money",
    "ar3_trades_more_often_than_lasso",
    "selection_rate_rises_before_unscheduled_news",
]