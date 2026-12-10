# Dataframe: `austinai123/sparse_cross_sectional_signals:news_selection_panel` - Selections around news


```{raw} html
<p class="cb-freshness">Data updated <time class="cb-relative-time" datetime="2026-12-10T07:50:16+00:00" title="2026-12-10 07:50 UTC">2026-12-10</time></p>
```


Built by `src/table_news.py` (doit task `table_news:paper`) from *News event sample*, *Rolling LASSO forecasts* and *LASSO selected predictors*. Table VII regresses `y` on event-time buckets with event fixed effects.


## DataFrame Glimpse

```text
Rows: 72873
Columns: 12
$ accession           <str> '0000882289-05-000015', '0000882289-05-000015', '0000882289-05-000015', '0000882289-05-000015', '0000882289-05-000015'
$ permno              <i64> 76653, 76653, 76653, 76653, 76653
$ symbol              <str> 'AHG', 'AHG', 'AHG', 'AHG', 'AHG'
$ kind                <str> 'scheduled', 'scheduled', 'scheduled', 'scheduled', 'scheduled'
$ narrow             <bool> False, False, False, False, False
$ on_cycle           <bool> False, False, False, False, False
$ date       <datetime[ns]> 2005-02-11 00:00:00, 2005-02-11 00:00:00, 2005-02-11 00:00:00, 2005-02-11 00:00:00, 2005-02-11 00:00:00
$ year                <i32> 2005, 2005, 2005, 2005, 2005
$ h                   <i64> 0, 1, 2, 3, 4
$ selections          <i64> 0, 0, 0, 0, 0
$ targets             <i64> 5, 5, 5, 5, 5
$ y                   <f64> 0.0, 0.0, 0.0, 0.0, 0.0


```



## Provenance



What this is, where it is, what made it and from what, as `index.json` records it.

| | |
|--------------------------------|--------------------------------------------------------------------------------------|
| What                           | Dataframe `austinai123/sparse_cross_sectional_signals:news_selection_panel`, of pipeline `austinai123/sparse_cross_sectional_signals`     |
| Where                          | `./_data/news_selection_panel.parquet`                                                                 |
| Content                        | `sha256:5c6bf093448c7c664a46a3c1493a6cc005db86a6c3ad570b213dd9741bbb4e36` · 60,231 bytes · 72,873 rows · 12 columns                                                               |
| Built by                       | `doit` in `austinai123/sparse_cross_sectional_signals`                                 |
| Series                         | 11 columns documented                                             |



**Used by:** `austinai123/sparse_cross_sectional_signals:chart/news_event_time`



## Dataframe Manifest

| Dataframe Name                 | Selections around news                                                          |
|--------------------------------|--------------------------------------------------------------------------------------|
| Dataframe ID                   | [news_selection_panel](../austinai123--sparse_cross_sectional_signals/news_selection_panel.md)                                       |
| Sources                        | SEC EDGAR submissions API, NYSE TAQ (WRDS), CRSP Daily Stock File (WRDS)                                          |
| Providers                      | SEC, NYSE, CRSP                                        |
| Provider Links                 | https://www.sec.gov/search-filings/edgar-application-programming-interfaces, https://www.nyse.com/market-data/historical, https://www.crsp.org/                                   |
| Tags                           | News, Lasso, Table Vii                                             |
| Access Types                   | Public,Subscription,Subscription                                      |
| How is data pulled?            | Derived from the news events and the LASSO output                                                   |
| Data available up to (min)     | 2012-12-28 00:00:00                                                             |
| Data available up to (max)     | 2012-12-28 00:00:00                                                             |
| Dataframe Path                 | `./_data/news_selection_panel.parquet`                                                        |


**Linked Charts:**


- [austinai123/sparse_cross_sectional_signals:chart/news_event_time](../../charts/austinai123--sparse_cross_sectional_signals.news_event_time.md)



## Pipeline Manifest

| Pipeline Name                   | sparse cross sectional signals                       |
|---------------------------------|--------------------------------------------------------|
| Pipeline ID                     | [austinai123/sparse_cross_sectional_signals](../../../index.md)              |
| Maintainer                      | Jarin Sutton               |
| Contributors                    | Jarin Sutton, Spyros Notis, Michal Czaplinski, Austin Ai |
| Repository                     | https://github.com/Austinai123/sparse-cross-sectional-signals                  |
| Pipeline Web Page               | <a href="file:///C:/Users/wsq/Desktop/Uchicago/Finm32800/sparse-cross-sectional-signals/docs/index.html">Pipeline Web Page</a> |
| OS Compatibility                | Windows, Linux, macOS |
| Linked Dataframes               |  [austinai123/sparse_cross_sectional_signals:cik_link](../../dataframes/austinai123--sparse_cross_sectional_signals/cik_link.md)<br>  [austinai123/sparse_cross_sectional_signals:edgar_8k](../../dataframes/austinai123--sparse_cross_sectional_signals/edgar_8k.md)<br>  [austinai123/sparse_cross_sectional_signals:edgar_8k_by_permno](../../dataframes/austinai123--sparse_cross_sectional_signals/edgar_8k_by_permno.md)<br>  [austinai123/sparse_cross_sectional_signals:edgar_timestamp_check](../../dataframes/austinai123--sparse_cross_sectional_signals/edgar_timestamp_check.md)<br>  [austinai123/sparse_cross_sectional_signals:factors_daily](../../dataframes/austinai123--sparse_cross_sectional_signals/factors_daily.md)<br>  [austinai123/sparse_cross_sectional_signals:influence_concentration](../../dataframes/austinai123--sparse_cross_sectional_signals/influence_concentration.md)<br>  [austinai123/sparse_cross_sectional_signals:influence_concentration_benchmark](../../dataframes/austinai123--sparse_cross_sectional_signals/influence_concentration_benchmark.md)<br>  [austinai123/sparse_cross_sectional_signals:influence_concentration_by_day](../../dataframes/austinai123--sparse_cross_sectional_signals/influence_concentration_by_day.md)<br>  [austinai123/sparse_cross_sectional_signals:influence_month_pairs](../../dataframes/austinai123--sparse_cross_sectional_signals/influence_month_pairs.md)<br>  [austinai123/sparse_cross_sectional_signals:influence_persistence_summary](../../dataframes/austinai123--sparse_cross_sectional_signals/influence_persistence_summary.md)<br>  [austinai123/sparse_cross_sectional_signals:influence_regression_monthly](../../dataframes/austinai123--sparse_cross_sectional_signals/influence_regression_monthly.md)<br>  [austinai123/sparse_cross_sectional_signals:influence_regression_summary](../../dataframes/austinai123--sparse_cross_sectional_signals/influence_regression_summary.md)<br>  [austinai123/sparse_cross_sectional_signals:influence_robust_regression_monthly](../../dataframes/austinai123--sparse_cross_sectional_signals/influence_robust_regression_monthly.md)<br>  [austinai123/sparse_cross_sectional_signals:influence_robust_regression_summary](../../dataframes/austinai123--sparse_cross_sectional_signals/influence_robust_regression_summary.md)<br>  [austinai123/sparse_cross_sectional_signals:influence_run_lengths](../../dataframes/austinai123--sparse_cross_sectional_signals/influence_run_lengths.md)<br>  [austinai123/sparse_cross_sectional_signals:influence_shuffled](../../dataframes/austinai123--sparse_cross_sectional_signals/influence_shuffled.md)<br>  [austinai123/sparse_cross_sectional_signals:lasso_forecasts](../../dataframes/austinai123--sparse_cross_sectional_signals/lasso_forecasts.md)<br>  [austinai123/sparse_cross_sectional_signals:lasso_selected](../../dataframes/austinai123--sparse_cross_sectional_signals/lasso_selected.md)<br>  [austinai123/sparse_cross_sectional_signals:minute_returns](../../dataframes/austinai123--sparse_cross_sectional_signals/minute_returns.md)<br>  [austinai123/sparse_cross_sectional_signals:news_event_attrition](../../dataframes/austinai123--sparse_cross_sectional_signals/news_event_attrition.md)<br>  [austinai123/sparse_cross_sectional_signals:news_events](../../dataframes/austinai123--sparse_cross_sectional_signals/news_events.md)<br>  [austinai123/sparse_cross_sectional_signals:news_selection_panel](../../dataframes/austinai123--sparse_cross_sectional_signals/news_selection_panel.md)<br>  [austinai123/sparse_cross_sectional_signals:panel_coverage](../../dataframes/austinai123--sparse_cross_sectional_signals/panel_coverage.md)<br>  [austinai123/sparse_cross_sectional_signals:predictive_influence](../../dataframes/austinai123--sparse_cross_sectional_signals/predictive_influence.md)<br>  [austinai123/sparse_cross_sectional_signals:replication_estimates](../../dataframes/austinai123--sparse_cross_sectional_signals/replication_estimates.md)<br>  [austinai123/sparse_cross_sectional_signals:spreads_daily](../../dataframes/austinai123--sparse_cross_sectional_signals/spreads_daily.md)<br>  [austinai123/sparse_cross_sectional_signals:universe](../../dataframes/austinai123--sparse_cross_sectional_signals/universe.md)<br>  [austinai123/sparse_cross_sectional_signals:universe_attrition](../../dataframes/austinai123--sparse_cross_sectional_signals/universe_attrition.md)<br>  |


**Build Commands:**
```
doit
```

