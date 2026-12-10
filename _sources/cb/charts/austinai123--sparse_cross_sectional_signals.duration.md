---
date: "2026-12-10 01:47:10"
tags: "NYSE TAQ (WRDS), CRSP Daily Stock File (WRDS)"
category: "Lasso, Duration"
---

# Chart: How long predictors stay selected
The share of selected predictors still in use after x consecutive minutes (the paper's Figure 5 in the journal version, 6 in the working paper). Most predictors last only a few minutes: the "short-lived" in the paper's title.


```{raw} html
<p class="cb-freshness">Chart updated <time class="cb-relative-time" datetime="2026-12-10T07:47:10+00:00" title="2026-12-10 07:47 UTC">2026-12-10</time> · Data updated <time class="cb-relative-time" datetime="2026-12-09T19:03:21+00:00" title="2026-12-09 19:03 UTC">2026-12-09</time></p>
```


## Chart
```{raw} html
<iframe src="../../_static/austinai123--sparse_cross_sectional_signals/duration.html" height="500px" width="100%"></iframe>

<p style="text-align: center;">Sources: NYSE TAQ (WRDS), CRSP Daily Stock File (WRDS)</p>
```
[Full Screen Chart](../download_chart/austinai123--sparse_cross_sectional_signals/duration.html)




Drawn by `src/figures_selection.py` (doit task `selection_figures`) from *LASSO selected predictors*. The paper's wording allows two readings of duration, so both are shown; runs are cut at 10:04, 15:59 and at failed-forecast minutes.



## Provenance



What this is, where it is, what made it and from what, as `index.json` records it.

| | |
|--------------------------------|--------------------------------------------------------------------------------------|
| What                           | Chart `austinai123/sparse_cross_sectional_signals:chart/duration`, of pipeline `austinai123/sparse_cross_sectional_signals`     |
| Where                          | `./_output/figure_duration.html`                                                                 |
| Content                        | `sha256:ea2b23a7ac50f2b9cb2c807754f78a6913b5dca60349ee36d9d0357ad34b9972` · 110,994 bytes                                                               |
| Built by                       | `doit` in `austinai123/sparse_cross_sectional_signals`                                 |


**Made from:**

- `austinai123/sparse_cross_sectional_signals:lasso_selected`: now at `sha256:11d1670cacf1…`





## Chart Specs

| Chart Name             | How long predictors stay selected                                                   |
|------------------------|------------------------------------------------------------|
| Chart ID               | duration                                               |
| Tags                   | Lasso, Duration                                      |
| Data Frequency         | Intraday                                              |
| Observation Period     | Minute                                     |
| Lag in Data Release    | Not applicable: a fixed historical sample                                            |
| Data Release Timing    | Rebuilt when the pipeline is rerun                                         |
| Units                  | Share of predictors                                                  |
| Data Series            | Run once, Forward from every minute                                            |
| HTML Chart             | [HTML](../download_chart/austinai123--sparse_cross_sectional_signals/duration.html)    |


## Dataframe Manifest

| Dataframe Name                 | LASSO selected predictors                                                          |
|--------------------------------|--------------------------------------------------------------------------------------|
| Dataframe ID                   | [lasso_selected](../dataframes/austinai123--sparse_cross_sectional_signals/lasso_selected.md)                                       |
| Sources                        | NYSE TAQ (WRDS), CRSP Daily Stock File (WRDS)                                          |
| Providers                      | NYSE, CRSP                                        |
| Provider Links                 | https://www.nyse.com/market-data/historical, https://www.crsp.org/                                   |
| Tags                           | Lasso, Selection                                             |
| Access Types                   | Subscription,Subscription                                      |
| How is data pulled?            | Derived: rolling LASSO estimated on the minute return panel                                                   |
| Dataframe Path                 | `./_data/lasso/selected_20[01]*.parquet`                                                        |


**Linked Charts:**


- [austinai123/sparse_cross_sectional_signals:chart/duration](../charts/austinai123--sparse_cross_sectional_signals.duration.md)



## Pipeline Manifest

| Pipeline Name                   | sparse cross sectional signals                       |
|---------------------------------|--------------------------------------------------------|
| Pipeline ID                     | [austinai123/sparse_cross_sectional_signals](../../index.md)              |
| Maintainer                      | Jarin Sutton               |
| Contributors                    | Jarin Sutton, Spyros Notis, Michal Czaplinski, Austin Ai |
| Repository                     | https://github.com/Austinai123/sparse-cross-sectional-signals                  |
| Pipeline Web Page               | <a href="file:///C:/Users/wsq/Desktop/Uchicago/Finm32800/sparse-cross-sectional-signals/docs/index.html">Pipeline Web Page</a> |
| OS Compatibility                | Windows, Linux, macOS |
| Linked Dataframes               |  [austinai123/sparse_cross_sectional_signals:cik_link](../dataframes/austinai123--sparse_cross_sectional_signals/cik_link.md)<br>  [austinai123/sparse_cross_sectional_signals:edgar_8k](../dataframes/austinai123--sparse_cross_sectional_signals/edgar_8k.md)<br>  [austinai123/sparse_cross_sectional_signals:edgar_8k_by_permno](../dataframes/austinai123--sparse_cross_sectional_signals/edgar_8k_by_permno.md)<br>  [austinai123/sparse_cross_sectional_signals:edgar_timestamp_check](../dataframes/austinai123--sparse_cross_sectional_signals/edgar_timestamp_check.md)<br>  [austinai123/sparse_cross_sectional_signals:factors_daily](../dataframes/austinai123--sparse_cross_sectional_signals/factors_daily.md)<br>  [austinai123/sparse_cross_sectional_signals:influence_concentration](../dataframes/austinai123--sparse_cross_sectional_signals/influence_concentration.md)<br>  [austinai123/sparse_cross_sectional_signals:influence_concentration_benchmark](../dataframes/austinai123--sparse_cross_sectional_signals/influence_concentration_benchmark.md)<br>  [austinai123/sparse_cross_sectional_signals:influence_concentration_by_day](../dataframes/austinai123--sparse_cross_sectional_signals/influence_concentration_by_day.md)<br>  [austinai123/sparse_cross_sectional_signals:influence_month_pairs](../dataframes/austinai123--sparse_cross_sectional_signals/influence_month_pairs.md)<br>  [austinai123/sparse_cross_sectional_signals:influence_persistence_summary](../dataframes/austinai123--sparse_cross_sectional_signals/influence_persistence_summary.md)<br>  [austinai123/sparse_cross_sectional_signals:influence_regression_monthly](../dataframes/austinai123--sparse_cross_sectional_signals/influence_regression_monthly.md)<br>  [austinai123/sparse_cross_sectional_signals:influence_regression_summary](../dataframes/austinai123--sparse_cross_sectional_signals/influence_regression_summary.md)<br>  [austinai123/sparse_cross_sectional_signals:influence_robust_regression_monthly](../dataframes/austinai123--sparse_cross_sectional_signals/influence_robust_regression_monthly.md)<br>  [austinai123/sparse_cross_sectional_signals:influence_robust_regression_summary](../dataframes/austinai123--sparse_cross_sectional_signals/influence_robust_regression_summary.md)<br>  [austinai123/sparse_cross_sectional_signals:influence_run_lengths](../dataframes/austinai123--sparse_cross_sectional_signals/influence_run_lengths.md)<br>  [austinai123/sparse_cross_sectional_signals:influence_shuffled](../dataframes/austinai123--sparse_cross_sectional_signals/influence_shuffled.md)<br>  [austinai123/sparse_cross_sectional_signals:lasso_forecasts](../dataframes/austinai123--sparse_cross_sectional_signals/lasso_forecasts.md)<br>  [austinai123/sparse_cross_sectional_signals:lasso_selected](../dataframes/austinai123--sparse_cross_sectional_signals/lasso_selected.md)<br>  [austinai123/sparse_cross_sectional_signals:minute_returns](../dataframes/austinai123--sparse_cross_sectional_signals/minute_returns.md)<br>  [austinai123/sparse_cross_sectional_signals:news_event_attrition](../dataframes/austinai123--sparse_cross_sectional_signals/news_event_attrition.md)<br>  [austinai123/sparse_cross_sectional_signals:news_events](../dataframes/austinai123--sparse_cross_sectional_signals/news_events.md)<br>  [austinai123/sparse_cross_sectional_signals:news_selection_panel](../dataframes/austinai123--sparse_cross_sectional_signals/news_selection_panel.md)<br>  [austinai123/sparse_cross_sectional_signals:panel_coverage](../dataframes/austinai123--sparse_cross_sectional_signals/panel_coverage.md)<br>  [austinai123/sparse_cross_sectional_signals:predictive_influence](../dataframes/austinai123--sparse_cross_sectional_signals/predictive_influence.md)<br>  [austinai123/sparse_cross_sectional_signals:replication_estimates](../dataframes/austinai123--sparse_cross_sectional_signals/replication_estimates.md)<br>  [austinai123/sparse_cross_sectional_signals:spreads_daily](../dataframes/austinai123--sparse_cross_sectional_signals/spreads_daily.md)<br>  [austinai123/sparse_cross_sectional_signals:universe](../dataframes/austinai123--sparse_cross_sectional_signals/universe.md)<br>  [austinai123/sparse_cross_sectional_signals:universe_attrition](../dataframes/austinai123--sparse_cross_sectional_signals/universe_attrition.md)<br>  |


**Build Commands:**
```
doit
```
