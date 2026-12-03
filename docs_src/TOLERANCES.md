\# Replication tolerances (fixed before any LASSO result exists)



Commit this file, `paper\_values.py` and the tests BEFORE the first real LASSO

run. The git history is the evidence that tolerances were not tuned afterwards.



\## Why not a flat percentage

The paper averages over about 503,000 stock-days (2,013 days x 250 targets).

We have about 480 (96 sampled days x 5 targets). The paper's standard error on

the LASSO R2 is 0.027 percentage points, which implies a per-stock-day standard

deviation of about 0.027 x sqrt(503,000) = 19 points. With 480 stock-days our

own standard error will be about 19 / sqrt(480) = 0.9 points, a third of the

estimate itself. A flat "within 5%" would fail by chance alone, and "within 25%"

would be arbitrary. The honest yardstick is our own sampling error.



\## The rules

1\. \*\*Numeric cells\*\* (Tables I, II, IV alphas, V shares, VI coefficients):

&#x20;  `|ours - paper| <= K \* se\_ours`, with \*\*K = 3\*\* and `se\_ours` the standard

&#x20;  error of OUR estimate clustered by stock-day, reported by our pipeline in

&#x20;  `\_output/replication\_estimates.csv`. K = 3 keeps the chance of a spurious

&#x20;  failure under 0.3% per cell; with about 50 cells that is a fair family-wise

&#x20;  risk. The paper's own se is ignored (it is about 30 times smaller than ours).

2\. \*\*Qualitative claims\*\* must hold exactly (sign or ordering), with no

&#x20;  tolerance: see `CLAIMS` in `paper\_values.py`. These are the most informative

&#x20;  tests at our sample size.

3\. \*\*Table V\*\* is compared as a share of targets (paper count / 250, ours

&#x20;  count / number of targets), because our design has fewer targets.

4\. \*\*Sharpe ratios\*\* have no se in the paper and 96 sampled days give an

&#x20;  annualized Sharpe standard error above 1, so only ordering and sign are

&#x20;  tested, not magnitude.

5\. \*\*Table VII\*\* uses EDGAR 8-K timestamps instead of Ravenpack/Dow Jones, so

&#x20;  no number is tested, only the qualitative claim that the selection rate

&#x20;  rises in the 10 minutes before unscheduled news and not before scheduled news.

6\. \*\*Figures 4-6 headline numbers\*\* (`FIGURES`): lambda mean, predictors per

&#x20;  forecast, and durations are tested to the same K \* se\_ours rule where we can

&#x20;  compute a se, and reported (not tested) otherwise.



\## Known sources of mismatch we do NOT use to loosen any tolerance

\- Universe: ordinary common stock only, about 1,350 stocks, versus 2,000+.

\- sklearn `LassoCV` instead of R `cv.glmnet`.

\- Missing predictor returns are filled with 0; the paper does not say.

\- 5 targets per day instead of 250, and 96 sampled days instead of 2,013.

\- ETF-based benchmarks and spreads need data not yet pulled; those cells are

&#x20; marked "not replicated" in the report rather than relaxed.



A failing test is reported as a finding. Changing K, a tolerance or a paper

value after seeing results requires a PR that explains why, reviewed by a

teammate, and is disclosed in the report.

