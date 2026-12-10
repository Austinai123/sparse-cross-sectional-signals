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

Stocks without finite minute returns are excluded. The CLI and doit use the same configured dates by default.

To build the complete historical sample:

    python src/build_predictive_influence.py --data-dir _data --full-paper

The revised dataset contains 128,833 stock-days across 96 sampled days (2005-2012). The 2024 sample is excluded.

Persistence measures general predictor influence across changing target sets, not persistence of individual stock pairs.

## Concentration and persistence

We match each date-symbol pair to CRSP PERMNO using universe.parquet.
Unmatched observations are excluded and ambiguous matches raise errors.

We calculate daily influence percentile ranks and correlate them across
adjacent sampled months for securities present on both dates.
The reference distribution independently shuffles ranks within each
day 199 times using seed 42.

Concentration is measured as the share of total influence attributable
to the top 10% of predictors on each sampled day.

Preliminary ticker-based results (2005-2012):

- 128,833 stock-day observations.
- 95 adjacent-month comparisons.
- Mean rank correlation: 0.147729.
- Mean shuffled correlation: -0.000396.
- Mean top-decile influence share: 26.91%.

These results are preliminary because ticker changes and reuse are not
accounted for until permanent identifiers are matched.

The influence measure excludes stocks without usable daily returns,
but predictors with insufficient variation in individual estimation
windows may still enter the denominator. This may mechanically reduce
measured influence for less active stocks.

The unconditional shuffled baseline does not control for persistent
firm characteristics. The next stage investigates that explanation.

Run the permanent-identifier analysis with:

    python src/influence_persistence.py --data-dir _data

For exploratory ticker-based results:

    python src/influence_persistence.py --data-dir _data --ticker-only

The two modes write to separate output directories.
