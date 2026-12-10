# Dataframe: `austinai123/sparse_cross_sectional_signals:panel_coverage` - Minute panel coverage


```{raw} html
<p class="cb-freshness">Data updated <time class="cb-relative-time" datetime="2026-12-10T02:34:28+00:00" title="2026-12-10 02:34 UTC">2026-12-10</time></p>
```


Written by `src/build_minute_panel.py` (doit task `minute_panel`) for each sampled day, next to that day's return panel. Feeds the panel summary table and the coverage chart.


## DataFrame Glimpse

```text
Rows: 144260
Columns: 13
$ date              <datetime[ms]> 2005-01-05 00:00:00, 2005-01-05 00:00:00, 2005-01-05 00:00:00, 2005-01-05 00:00:00, 2005-01-05 00:00:00
$ symbol                     <str> 'A', 'AA', 'AAI', 'AAP', 'ABC'
$ n_session_minutes          <i64> 390, 390, 390, 390, 390
$ n_traded_minutes           <i64> 386, 390, 388, 348, 373
$ n_filled_minutes           <i64> 3, 0, 2, 41, 15
$ n_returns                  <i64> 385, 389, 387, 347, 372
$ n_dropped_stale            <i64> 0, 0, 0, 0, 0
$ first_bar         <datetime[ns]> 2005-01-05 09:31:00, 2005-01-05 09:30:00, 2005-01-05 09:30:00, 2005-01-05 09:31:00, 2005-01-05 09:32:00
$ last_bar          <datetime[ns]> 2005-01-05 15:59:00, 2005-01-05 15:59:00, 2005-01-05 15:59:00, 2005-01-05 15:59:00, 2005-01-05 15:59:00
$ volume                     <f64> 2639000.0, 6425100.0, 3335700.0, 488900.0, 1255400.0
$ n_trades                   <i32> 3527, 6821, 3412, 1349, 2573
$ mean_return_bps            <f32> 0.08271542, -0.19072932, -1.1822269, 0.021324227, -0.09677678
$ sd_return_bps              <f32> 9.388708, 8.868329, 18.606205, 5.240143, 4.662927


```

## Parts

**108 files**, 5.7 MB in all, 144,260 rows.

| File | Size | Rows |
|------|------|------|
| `coverage_20050105.parquet` | 59.6 KB | 1,487 |
| `coverage_20050211.parquet` | 59.9 KB | 1,491 |
| `coverage_20050324.parquet` | 59.9 KB | 1,489 |
| `coverage_20050420.parquet` | 59.6 KB | 1,478 |
| `coverage_20050511.parquet` | 59.6 KB | 1,479 |
| `coverage_20050627.parquet` | 59.4 KB | 1,483 |
| `coverage_20050726.parquet` | 60.1 KB | 1,498 |
| `coverage_20050823.parquet` | 60.1 KB | 1,499 |
| `coverage_20050908.parquet` | 60.0 KB | 1,493 |
| `coverage_20051026.parquet` | 60.1 KB | 1,490 |
| `coverage_20051123.parquet` | 59.9 KB | 1,491 |
| `coverage_20051230.parquet` | 59.1 KB | 1,490 |
| `coverage_20060104.parquet` | 59.9 KB | 1,489 |
| `coverage_20060228.parquet` | 59.9 KB | 1,488 |
| `coverage_20060321.parquet` | 59.4 KB | 1,486 |
| `coverage_20060424.parquet` | 59.4 KB | 1,484 |
| `coverage_20060522.parquet` | 59.2 KB | 1,474 |
| `coverage_20060623.parquet` | 58.9 KB | 1,473 |
| `coverage_20060718.parquet` | 59.1 KB | 1,476 |
| `coverage_20060814.parquet` | 59.1 KB | 1,471 |
| `coverage_20060914.parquet` | 59.1 KB | 1,471 |
| `coverage_20061016.parquet` | 59.0 KB | 1,471 |
| `coverage_20061113.parquet` | 59.2 KB | 1,476 |
| `coverage_20061219.parquet` | 59.4 KB | 1,481 |
| `coverage_20070110.parquet` | 59.0 KB | 1,468 |
| `coverage_20070205.parquet` | 59.1 KB | 1,470 |
| `coverage_20070323.parquet` | 59.2 KB | 1,464 |
| `coverage_20070402.parquet` | 58.3 KB | 1,456 |
| `coverage_20070525.parquet` | 58.7 KB | 1,459 |
| `coverage_20070613.parquet` | 58.3 KB | 1,454 |
| `coverage_20070716.parquet` | 57.9 KB | 1,448 |
| `coverage_20070808.parquet` | 55.5 KB | 1,427 |
| `coverage_20070910.parquet` | 56.7 KB | 1,420 |
| `coverage_20071029.parquet` | 56.5 KB | 1,404 |
| `coverage_20071105.parquet` | 55.9 KB | 1,404 |
| `coverage_20071217.parquet` | 55.9 KB | 1,389 |
| `coverage_20080115.parquet` | 55.5 KB | 1,376 |
| `coverage_20080201.parquet` | 55.4 KB | 1,383 |
| `coverage_20080326.parquet` | 55.5 KB | 1,373 |
| `coverage_20080411.parquet` | 55.5 KB | 1,368 |
| `coverage_20080529.parquet` | 55.2 KB | 1,369 |
| `coverage_20080605.parquet` | 55.1 KB | 1,369 |
| `coverage_20080703.parquet` | 52.5 KB | 1,332 |
| `coverage_20080821.parquet` | 55.0 KB | 1,338 |
| `coverage_20080902.parquet` | 53.8 KB | 1,333 |
| `coverage_20081016.parquet` | 49.6 KB | 1,222 |
| `coverage_20081113.parquet` | 46.8 KB | 1,130 |
| `coverage_20081211.parquet` | 47.7 KB | 1,147 |
| `coverage_20090122.parquet` | 47.2 KB | 1,126 |
| `coverage_20090226.parquet` | 45.0 KB | 1,064 |

And 58 more: `assets.files("panel_coverage")` gives every file.




## Provenance



What this is, where it is, what made it and from what, as `index.json` records it.

| | |
|--------------------------------|--------------------------------------------------------------------------------------|
| What                           | Dataframe `austinai123/sparse_cross_sectional_signals:panel_coverage`, of pipeline `austinai123/sparse_cross_sectional_signals`     |
| Where                          | `./_data/minute_panel/coverage_*.parquet`                                                                 |
| Content                        | `sha256:1bc3415891032751daf4e6671977689e5c95b08eb289700df9cd59018f9c085e` · 6,012,988 bytes · 144,260 rows · 13 columns                                                               |
| Built by                       | `doit` in `austinai123/sparse_cross_sectional_signals`                                 |
| Series                         | 12 columns documented                                             |



**Used by:** `austinai123/sparse_cross_sectional_signals:chart/coverage`



## Dataframe Manifest

| Dataframe Name                 | Minute panel coverage                                                          |
|--------------------------------|--------------------------------------------------------------------------------------|
| Dataframe ID                   | [panel_coverage](../austinai123--sparse_cross_sectional_signals/panel_coverage.md)                                       |
| Sources                        | NYSE TAQ (WRDS), CRSP Daily Stock File (WRDS)                                          |
| Providers                      | NYSE, CRSP                                        |
| Provider Links                 | https://www.nyse.com/market-data/historical, https://www.crsp.org/                                   |
| Tags                           | Taq, Coverage, Validation                                             |
| Access Types                   | Subscription,Subscription                                      |
| How is data pulled?            | TAQ trades aggregated to minute bars in SQL, then differenced                                                   |
| Dataframe Path                 | `./_data/minute_panel/coverage_*.parquet`                                                        |


**Linked Charts:**


- [austinai123/sparse_cross_sectional_signals:chart/coverage](../../charts/austinai123--sparse_cross_sectional_signals.coverage.md)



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

