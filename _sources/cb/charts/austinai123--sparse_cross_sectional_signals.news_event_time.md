---
date: "2026-12-10 11:57:58"
tags: "SEC EDGAR submissions API, NYSE TAQ (WRDS), CRSP Daily Stock File (WRDS)"
category: "News, Table Vii"
---

# Chart: Selections around 8-K news
How often the LASSO selects a stock in each minute from 30 before to 30 after its 8-K filing, for scheduled and unscheduled news, in selections per minute out of 250 forecasts. Raw averages; Table VII's regression compares each event with its own filing minute instead.


```{raw} html
<p class="cb-freshness">Chart updated <time class="cb-relative-time" datetime="2026-12-10T17:57:58+00:00" title="2026-12-10 17:57 UTC">2026-12-10</time> · Data updated <time class="cb-relative-time" datetime="2026-12-10T08:54:37+00:00" title="2026-12-10 08:54 UTC">2026-12-10</time></p>
```


## Chart
```{raw} html
<iframe src="../../_static/austinai123--sparse_cross_sectional_signals/news_event_time.html" height="500px" width="100%"></iframe>

<p style="text-align: center;">Sources: SEC EDGAR submissions API, NYSE TAQ (WRDS), CRSP Daily Stock File (WRDS)</p>
```
[Full Screen Chart](../download_chart/austinai123--sparse_cross_sectional_signals/news_event_time.html)




Drawn by the project tour notebook (`src/01_project_tour.ipynb.py`) from *Selections around news*. The regression version, with event fixed effects and both year- and day-clustered errors, is Table VII in `src/table_news.py`.



## Provenance



What this is, where it is, what made it and from what, as `index.json` records it.

| | |
|--------------------------------|--------------------------------------------------------------------------------------|
| What                           | Chart `austinai123/sparse_cross_sectional_signals:chart/news_event_time`, of pipeline `austinai123/sparse_cross_sectional_signals`     |
| Where                          | `./_output/figure_news_event_time.html`                                                                 |
| Content                        | `sha256:69c2f1d41343a741e5160ff623b083bd56c2e2060b61f32ae605aa5e0c368e8d` · 150,900 bytes                                                               |
| Built by                       | `doit` in `austinai123/sparse_cross_sectional_signals`                                 |


**Made from:**

- `austinai123/sparse_cross_sectional_signals:news_selection_panel`: now at `sha256:5c6bf093448c…`





## Chart Specs

| Chart Name             | Selections around 8-K news                                                   |
|------------------------|------------------------------------------------------------|
| Chart ID               | news_event_time                                               |
| Tags                   | News, Table Vii                                      |
| Data Frequency         | Intraday                                              |
| Observation Period     | Minute relative to the filing                                     |
| Lag in Data Release    | Not applicable: a fixed historical sample                                            |
| Data Release Timing    | Rebuilt when the pipeline is rerun                                         |
| Units                  | Selections per minute, out of 250 forecasts                                                  |
| Data Series            | Scheduled, Unscheduled                                            |
| HTML Chart             | [HTML](../download_chart/austinai123--sparse_cross_sectional_signals/news_event_time.html)    |


## Dataframe Manifest

| Dataframe Name                 | Selections around news                                                          |
|--------------------------------|--------------------------------------------------------------------------------------|
| Dataframe ID                   | [news_selection_panel](../dataframes/austinai123--sparse_cross_sectional_signals/news_selection_panel.md)                                       |
| Sources                        | SEC EDGAR submissions API, NYSE TAQ (WRDS), CRSP Daily Stock File (WRDS)                                          |
| Providers                      | SEC, NYSE, CRSP                                        |
| Provider Links                 | https://www.sec.gov/search-filings/edgar-application-programming-interfaces, https://www.nyse.com/market-data/historical, https://www.crsp.org/                                   |
| Tags                           | News, Lasso, Table Vii                                             |
| Access Types                   | Public,Subscription,Subscription                                      |
| How is data pulled?            | Derived from the news events and the LASSO output                                                   |
| Dataframe Path                 | `./_data/news_selection_panel.parquet`                                                        |


**Linked Charts:**


- [austinai123/sparse_cross_sectional_signals:chart/news_event_time](../charts/austinai123--sparse_cross_sectional_signals.news_event_time.md)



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
