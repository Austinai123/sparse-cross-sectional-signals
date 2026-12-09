# Predictive influence extension

We investigate whether the same stocks consistently emerge as
influential predictors across trading days.

Daily influence is calculated as the fraction of valid forecasts
of other stocks in which a stock is selected as a predictor.

Multiple lags count once per forecast, self-predictions are excluded,
and missing forecasts are excluded from the denominator.

Stocks that are never selected are retained with zero influence.
This measures selection frequency, not causality.
