# Predictive influence extension

We investigate whether the same stocks consistently emerge as influential
predictors across sampled trading days, approximately one month apart.

Daily influence is the fraction of valid forecasts of other stocks in
which a stock is selected as a predictor. Multiple lags count once,
self-predictions are excluded, and missing forecasts are excluded from
the denominator. Valid forecasts selecting no predictors are retained.

Stocks never selected have zero influence when valid opportunities exist.
Influence is missing when no opportunities exist.

The historical sample contains 96 sampled trading days, with five target
stocks per day and a minimum of 200 observed returns for target eligibility.
We report the number of forecast opportunities, eligible target stocks
and distinct targets selecting each predictor.

Daily influence may be noisy given the small number of targets.
Subsequent analysis will compare persistence against a shuffled baseline
and examine its relationship with firm characteristics.

This measures selection frequency, not causality.

## Building the stock-day dataset

The builder uses the columns of each day's original minute-return panel
as its candidate universe. Missing input files raise errors rather than
silently dropping days.

To build from all available saved LASSO outputs without rerunning LASSO:

    python src/build_predictive_influence.py --data-dir _data

The output is `_data/predictive_influence.parquet`.

The `predictive_influence` doit task uses the dates configured by
`LASSO_DAYS`. The default demo contains three days. Running that task
replaces the output with the configured sample.

The historical build contains 129,106 stock-days over 96 days,
with 5,556 zero-influence observations and no missing influence.
Mean daily influence is 0.006577 (0.6577%).

There are 2,097 distinct ticker symbols, not necessarily 2,097
distinct securities. Before comparing influence across dates,
we must link each date-symbol pair to a permanent security identifier.
