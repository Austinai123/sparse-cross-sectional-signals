---
date: "2026-12-10 01:48:26"
tags: "NYSE TAQ (WRDS), CRSP Daily Stock File (WRDS)"
category: "Extension, Predictive Influence"
---

# Chart: Persistence of predictive influence
Whether the stocks the LASSO relies on in one sampled month are the same ones it relies on the next, against a shuffled benchmark in which they could not be.


```{raw} html
<p class="cb-freshness">Chart updated <time class="cb-relative-time" datetime="2026-12-10T07:48:26+00:00" title="2026-12-10 07:48 UTC">2026-12-10</time> · Data updated <time class="cb-relative-time" datetime="2026-12-10T07:48:25+00:00" title="2026-12-10 07:48 UTC">2026-12-10</time></p>
```


## Chart
```{raw} html
<iframe src="../../_static/austinai123--sparse_cross_sectional_signals/influence_persistence.html" height="500px" width="100%"></iframe>

<p style="text-align: center;">Sources: NYSE TAQ (WRDS), CRSP Daily Stock File (WRDS)</p>
```
[Full Screen Chart](../download_chart/austinai123--sparse_cross_sectional_signals/influence_persistence.html)




Drawn by `src/influence_persistence.py` (doit task `influence_persistence`) from *Daily predictive influence*.



## Provenance



What this is, where it is, what made it and from what, as `index.json` records it.

| | |
|--------------------------------|--------------------------------------------------------------------------------------|
| What                           | Chart `austinai123/sparse_cross_sectional_signals:chart/influence_persistence`, of pipeline `austinai123/sparse_cross_sectional_signals`     |
| Where                          | `./_output/influence_persistence/persistence.html`                                                                 |
| Content                        | `sha256:9b8f72a9f245283c0aebe3f8ef55449c4d797ffda4bbbe4a60a7b65c055673ed` · 129,306 bytes                                                               |
| Built by                       | `doit` in `austinai123/sparse_cross_sectional_signals`                                 |


**Made from:**

- `austinai123/sparse_cross_sectional_signals:influence_month_pairs`: now at `sha256:251b9e27550c…`





## Chart Specs

| Chart Name             | Persistence of predictive influence                                                   |
|------------------------|------------------------------------------------------------|
| Chart ID               | influence_persistence                                               |
| Tags                   | Extension, Predictive Influence                                      |
| Data Frequency         | Monthly                                              |
| Observation Period     | Pair of consecutive sampled months                                     |
| Lag in Data Release    | Not applicable: a fixed historical sample                                            |
| Data Release Timing    | Rebuilt when the pipeline is rerun                                         |
| Units                  | Rank correlation                                                  |
| Data Series            | Observed, Shuffled                                            |
| HTML Chart             | [HTML](../download_chart/austinai123--sparse_cross_sectional_signals/influence_persistence.html)    |


## Dataframe Manifest

| Dataframe Name                 | Monthly influence rank correlations                                                          |
|--------------------------------|--------------------------------------------------------------------------------------|
| Dataframe ID                   | [influence_month_pairs](../dataframes/austinai123--sparse_cross_sectional_signals/influence_month_pairs.md)                                       |
| Sources                        | NYSE TAQ (WRDS), CRSP Daily Stock File (WRDS)                                          |
| Providers                      | NYSE, CRSP                                        |
| Provider Links                 | https://www.nyse.com/market-data/historical, https://www.crsp.org/                                   |
| Tags                           | Extension, Predictive Influence                                             |
| Access Types                   | Subscription,Subscription                                      |
| How is data pulled?            | Derived from LASSO selections and CRSP security identifiers                                                   |
| Dataframe Path                 | `./_output/influence_persistence/month_pairs.csv`                                                        |


**Linked Charts:**


- [austinai123/sparse_cross_sectional_signals:chart/influence_persistence](../charts/austinai123--sparse_cross_sectional_signals.influence_persistence.md)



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
