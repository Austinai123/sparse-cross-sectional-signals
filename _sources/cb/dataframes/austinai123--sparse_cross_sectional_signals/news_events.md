# Dataframe: `austinai123/sparse_cross_sectional_signals:news_events` - News event sample


```{raw} html
<p class="cb-freshness">Data updated <time class="cb-relative-time" datetime="2026-12-10T02:21:04+00:00" title="2026-12-10 02:21 UTC">2026-12-10</time></p>
```


Built by `src/build_news_events.py` (doit task `news_events`) from *8-K filings by stock* and *Sample universe*, applying the paper's Section 5.1 screens in the paper's order. What each screen removes is in *News event screen attrition*. Read by `src/table_news.py`.


## DataFrame Glimpse

```text
Rows: 29378
Columns: 11
$ permno                <i64> 89216, 83333, 30382, 85348, 89896
$ symbol                <str> 'AYI', 'PSS', 'DG', 'YUM', 'JAS'
$ date         <datetime[ns]> 2005-01-06 00:00:00, 2005-01-06 00:00:00, 2005-01-06 00:00:00, 2005-01-06 00:00:00, 2005-01-06 00:00:00
$ event_minute <datetime[ns]> 2005-01-06 10:07:00, 2005-01-06 10:18:00, 2005-01-06 10:28:00, 2005-01-06 10:29:00, 2005-01-06 10:38:00
$ accepted_et  <datetime[ns]> 2005-01-06 10:07:35, 2005-01-06 10:18:04, 2005-01-06 10:28:42, 2005-01-06 10:29:18, 2005-01-06 10:38:10
$ accession             <str> '0001193125-05-002033', '0001275287-05-000035', '0000029534-05-000003', '0001041061-05-000008', '0001299933-05-000079'
$ cik                   <str> '0001144215', '0001060232', '0000029534', '0001041061', '0000034151'
$ items                 <str> '2.02,9.01', '7.01', '7.01,9.01', '1.01,9.01', '7.01'
$ kind                  <str> 'scheduled', 'unscheduled', 'unscheduled', 'unscheduled', 'unscheduled'
$ narrow               <bool> False, False, False, True, False
$ on_cycle             <bool> False, False, False, False, False


```



## Provenance



What this is, where it is, what made it and from what, as `index.json` records it.

| | |
|--------------------------------|--------------------------------------------------------------------------------------|
| What                           | Dataframe `austinai123/sparse_cross_sectional_signals:news_events`, of pipeline `austinai123/sparse_cross_sectional_signals`     |
| Where                          | `./_data/news_events.parquet`                                                                 |
| Content                        | `sha256:09a81918df6b5d9757df5beb3ff7a248706bc5031ba1110be1edb648228b829a` · 1,081,972 bytes · 29,378 rows · 11 columns                                                               |
| Built by                       | `doit` in `austinai123/sparse_cross_sectional_signals`                                 |
| Series                         | 10 columns documented                                             |





## Dataframe Manifest

| Dataframe Name                 | News event sample                                                          |
|--------------------------------|--------------------------------------------------------------------------------------|
| Dataframe ID                   | [news_events](../austinai123--sparse_cross_sectional_signals/news_events.md)                                       |
| Sources                        | SEC EDGAR submissions API, CRSP Daily Stock File (WRDS)                                          |
| Providers                      | SEC, CRSP                                        |
| Provider Links                 | https://www.sec.gov/search-filings/edgar-application-programming-interfaces, https://www.crsp.org/                                   |
| Tags                           | News, 8-K, Table Vii, Events                                             |
| Access Types                   | Public,Subscription                                      |
| How is data pulled?            | Derived from the 8-K filings and the universe                                                   |
| Data available up to (min)     | 2024-12-31 00:00:00                                                             |
| Data available up to (max)     | 2024-12-31 00:00:00                                                             |
| Dataframe Path                 | `./_data/news_events.parquet`                                                        |


**Linked Charts:**

- None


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

