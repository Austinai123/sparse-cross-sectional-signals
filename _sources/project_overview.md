# Project Overview

A replication and extension of Chinco, Clark-Joseph and Ye (2019), *Sparse
Signals in the Cross-Section of Returns*, *Journal of Finance* 74(1).

## The paper's claim

Each minute, the paper regresses one NYSE stock's next-minute return on three
lags of *every* NYSE stock's return over the previous 30 minutes and lets a
cross-validated LASSO choose which predictors survive. It finds that:

1. the LASSO forecasts returns out of sample, adding fit over autoregressive
   and market benchmarks (its Tables I and II);
2. a strategy trading on the forecasts is profitable after costs (Tables IV and V);
3. the predictors it selects are sparse, short-lived and not systematically
   large, liquid or volatile (Table VI and Figures 5 to 7);
4. a stock is selected more often in the minutes before unscheduled news
   about it (Table VII).

## What we did

We rebuilt the whole pipeline from raw WRDS and SEC data and ran it on a
sample of the paper's period: one randomly drawn trading day per month of
2005-2012 (96 days) and 5 target stocks a day, against the paper's 250 targets
on every trading day. Every exhibit is also rerun on one day per month of 2024,
kept strictly apart from the paper's sample.

Three departures matter for reading the results (all listed in the README and
the report):

- The minute panels behind our LASSO output hold **common stock only**, so they
  are narrower than the sample universe, which also includes ADRs and
  closed-end funds.
- **5 targets a day** instead of 250, so our standard errors are much wider.
- The run behind the reported results drew its targets only from stocks with
  **at least 200 one-minute returns that day**, a screen that uses same-day
  information the paper's design avoids.

The news test uses SEC 8-K filing times in place of the paper's Dow Jones news
flashes, which we do not have.

## What we found

- **Fit: the direction replicates, the size does not.** The LASSO adds
  out-of-sample fit over an AR(3) benchmark, but our fit and gains are several
  times smaller than the paper's, and even the AR(3) benchmark, which involves
  no LASSO, fits far worse. The gap points at the panel (universe, price
  definitions, trade filters) rather than the LASSO step.
- **Trading:** the strategies lose money after our estimated costs and trade
  far more often than the paper's.
- **Selection:** the LASSO is sparse and its predictors short-lived, as in the
  paper.
- **News:** the ten minutes before unscheduled 8-Ks match the paper's sign, but
  the rest of Table VII does not, and nothing is reliably different from zero.
- **2024:** no evidence the effect has decayed, but little power to detect
  modest decay.
- **Extension:** whether the same stocks keep turning up as influential
  predictors from one sampled month to the next, against a shuffled benchmark.

The [project tour notebook](cb/notebooks/austinai123--sparse_cross_sectional_signals/01_project_tour.md)
walks through each of these with the data, and every number is checked against
the paper by `src/test_replication.py`, using tolerances committed before any
result existed (`docs_src/TOLERANCES.md`).

## How the data flows

Each step below has a dataframe page on this site, with its sources and the
module and `doit` task that build it.

1. **Raw pulls.** CRSP daily stock file and CRSP-TAQ link (WRDS); TAQ trades,
   aggregated to one-minute bars in SQL (WRDS); Fama-French factors (Ken French
   library) and the S&P 500 return (CRSP); 8-K filings with acceptance times
   (SEC EDGAR), linked to stocks through Compustat.
2. **Sample universe.** NYSE common shares, ADRs and closed-end funds priced at
   $5 or more at the previous close, matched to a TAQ symbol, with the
   attrition from each screen.
3. **Minute return panel.** One return per stock per minute for each sampled
   day, with a coverage record per stock-day.
4. **Rolling LASSO.** Forecasts and selected predictors for each target and
   minute from 10:04 to 15:59.
5. **Exhibits.** Tables I-VII and the selection figures, all writing their
   estimates to one shared file, *Replication estimates*.
6. **News.** 8-K filings screened into news events as in the paper's Section
   5.1, then matched to the LASSO's selections minute by minute.
7. **Extension.** Daily predictive influence and its month-to-month persistence.

The README covers how to rebuild everything with `doit`.
