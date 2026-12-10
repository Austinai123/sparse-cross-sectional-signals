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

## Final historical results

All 128,833 stock-day observations matched permanent CRSP identifiers.

Across 95 adjacent-month comparisons, the average influence rank
correlation was 0.147734. The mean shuffled correlation was 0.000157,
with a 95% reference interval of [-0.004832, 0.005139].

The top 10% of predictors accounted for an average of 26.91% of
total daily influence.

## Firm characteristics and persistence

We estimate monthly cross-sectional regressions using percentile
ranks of influence, market capitalization, volume, volatility and
spread. Coefficients are averaged across months, with HAC standard
errors using three lags.

| Variable | Current influence | Next month, unadjusted | Next month, adjusted |
|---|---:|---:|---:|
| Current influence | -- | 0.1199 (0.0180) | 0.0874 (0.0128) |
| Market capitalization | -0.1918 (0.0184) | -- | -0.1072 (0.0150) |
| Volume | 0.0580 (0.0191) | -- | -0.0070 (0.0194) |
| Volatility | -0.0310 (0.0075) | -- | -0.0273 (0.0082) |
| Spread | 0.0235 (0.0059) | -- | 0.0314 (0.0049) |
| Months | 95 | 94 | 94 |

Standard errors are in parentheses. Both forward regressions use
the same complete-case sample.

Controlling for stock characteristics reduces the estimated
persistence coefficient by approximately 27%, but the remaining
association is positive. Observable characteristics therefore
explain part, but not all, of measured persistence.

These findings are descriptive rather than causal. Only five targets
are sampled per day, target sets change across months, and selection
opportunities do not account for predictor availability within each
individual estimation window.

Run the characteristics analysis with:

    python src/influence_characteristics.py --data-dir _data

Results are written to _output/influence_characteristics/.

## Robustness checks

The original LASSO universe shared by Spyros matches all 128,833
historical stock-days, with zero differences in PERMNO assignments
relative to the expanded universe.

Using 199 independent binomial simulations per sampled day, with
equal selection probabilities calibrated to the daily average rate,
the top-decile influence share averages 15.57%, compared with 26.91%
in the observed data. The independent benchmark understates noise under serial dependence.
We also simulate perfectly dependent blocks of 3, 4, 10 and 30
opportunities. Effective run length is measured from actual cross-stock
selections, after collapsing lags and removing own-stock selections.
Spyros's all-pair diagnostic was 3.21 minutes. This calibration is
illustrative, not a formal bootstrap, and does not capture cross-target
dependence. Excess concentration depends on the assumed noise model.

Using the original universe's size and volume and adding the
within-day percentile rank of finite minute-return availability
produces an adjusted persistence coefficient of 0.081281
(HAC standard error 0.011567). The unadjusted coefficient is 0.119884.
Both models use the same complete-case sample over 94 monthly
comparisons (mean 1,259.73 stocks). Missing spreads and volatility
may affect sample composition. Additional regressions omit the spread
control, comparing adjusted and unadjusted estimates on their own
common complete-case sample.

Return availability is observed for all stock-days. It is not
equivalent to actual trading frequency or eligibility in every
rolling estimation window.

Run these checks with:

    python src/influence_robustness.py --data-dir _data

For the reported historical results, place the original shared
universe_panel_days.parquet in _data. If absent, the script uses
universe.parquet and reports which input was used.

Results are written to _output/influence_robustness/.

### Serial dependence and sample sensitivity results

Across 835,276 cross-stock selection runs, mean duration is 1.739
minutes and effective run length is 3.207 minutes.

| Block length | Noise benchmark | Observed concentration |
|---:|---:|---:|
| 1 | 15.57% | 26.91% |
| 3 | 19.94% | 26.91% |
| 4 | 21.59% | 26.91% |
| 10 | 29.27% | 26.91% |
| 30 | 43.53% | 26.91% |

Observed concentration exceeds the benchmarks near the measured
effective run length, but not under stronger dependence assumptions.

Excluding the spread control increases the average forward regression
sample from 1,259.73 to 1,273.32 stocks and the number of monthly
comparisons from 94 to 95. The adjusted persistence coefficient is
0.081836 (HAC SE 0.011690), compared with 0.081281 (0.011567)
when spread is included. The persistence result is therefore insensitive
to this specification change.
