---
date: "2026-12-10 01:50:21"
tags: "NYSE TAQ (WRDS), CRSP Daily Stock File (WRDS)"
category: "Taq, Coverage, Validation"
---

# Chart: Panel coverage through time
Stocks in the minute panel on each sampled day, and the share of the session in which they actually traded. The panels behind our results hold common stock only, so they are narrower than the sample universe. The cross-section thins through the 2008-2009 crisis, when more stocks fall below the $5 screen, and recovers after. The share of minutes traded rises to a peak around 2008 and then falls back. A single day falling off a cliff while its neighbours did not would point to a pipeline failure; neither series does that.


```{raw} html
<p class="cb-freshness">Chart updated <time class="cb-relative-time" datetime="2026-12-10T07:50:21+00:00" title="2026-12-10 07:50 UTC">2026-12-10</time> · Data updated <time class="cb-relative-time" datetime="2026-12-10T02:34:28+00:00" title="2026-12-10 02:34 UTC">2026-12-10</time></p>
```


## Chart
```{raw} html
<iframe src="../../_static/austinai123--sparse_cross_sectional_signals/coverage.html" height="500px" width="100%"></iframe>

<p style="text-align: center;">Sources: NYSE TAQ (WRDS), CRSP Daily Stock File (WRDS)</p>
```
[Full Screen Chart](../download_chart/austinai123--sparse_cross_sectional_signals/coverage.html)




Drawn by `src/figure_coverage.py` (doit task `panel_exhibits`) from *Minute panel coverage*, one file per sample window.



## Provenance



What this is, where it is, what made it and from what, as `index.json` records it.

| | |
|--------------------------------|--------------------------------------------------------------------------------------|
| What                           | Chart `austinai123/sparse_cross_sectional_signals:chart/coverage`, of pipeline `austinai123/sparse_cross_sectional_signals`     |
| Where                          | `./_output/figure_coverage.html`                                                                 |
| Content                        | `sha256:03201dd3f8454f0f9862b2a7052ff6d3d41b498b7d8d155d0fe6194e75a7850a` · 188,718 bytes                                                               |
| Built by                       | `doit` in `austinai123/sparse_cross_sectional_signals`                                 |


**Made from:**

- `austinai123/sparse_cross_sectional_signals:panel_coverage`: now at `sha256:1bc341589103…`





## Chart Specs

| Chart Name             | Panel coverage through time                                                   |
|------------------------|------------------------------------------------------------|
| Chart ID               | coverage                                               |
| Tags                   | Taq, Coverage, Validation                                      |
| Data Frequency         | Daily                                              |
| Observation Period     | Trading day                                     |
| Lag in Data Release    | Not applicable: a fixed historical sample                                            |
| Data Release Timing    | Rebuilt when the pipeline is rerun                                         |
| Units                  | Count; percent of session minutes                                                  |
| Data Series            | Stocks in sample, Session minutes traded                                            |
| HTML Chart             | [HTML](../download_chart/austinai123--sparse_cross_sectional_signals/coverage.html)    |


## Dataframe Manifest

| Dataframe Name                 | Minute panel coverage                                                          |
|--------------------------------|--------------------------------------------------------------------------------------|
| Dataframe ID                   | [panel_coverage](../dataframes/austinai123--sparse_cross_sectional_signals/panel_coverage.md)                                       |
| Sources                        | NYSE TAQ (WRDS), CRSP Daily Stock File (WRDS)                                          |
| Providers                      | NYSE, CRSP                                        |
| Provider Links                 | https://www.nyse.com/market-data/historical, https://www.crsp.org/                                   |
| Tags                           | Taq, Coverage, Validation                                             |
| Access Types                   | Subscription,Subscription                                      |
| How is data pulled?            | TAQ trades aggregated to minute bars in SQL, then differenced                                                   |
| Dataframe Path                 | `./_data/minute_panel/coverage_*.parquet`                                                        |


**Linked Charts:**


- [austinai123/sparse_cross_sectional_signals:chart/coverage](../charts/austinai123--sparse_cross_sectional_signals.coverage.md)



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
