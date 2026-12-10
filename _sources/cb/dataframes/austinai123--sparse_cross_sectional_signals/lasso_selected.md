# Dataframe: `austinai123/sparse_cross_sectional_signals:lasso_selected` - LASSO selected predictors


```{raw} html
<p class="cb-freshness">Data updated <time class="cb-relative-time" datetime="2026-12-09T19:03:21+00:00" title="2026-12-09 19:03 UTC">2026-12-09</time></p>
```


Written by `src/run_lasso_day.py` (doit task `lasso_day`) next to *Rolling LASSO forecasts*. Read by Table VI (`table_predictor_characteristics.py`), Table VII (`table_news.py`), the selection figures (`figures_selection.py`) and the predictive influence extension.


## DataFrame Glimpse

```text
Rows: 1465998
Columns: 5
$ date      <datetime[μs]> 2005-01-05 00:00:00, 2005-01-05 00:00:00, 2005-01-05 00:00:00, 2005-01-05 00:00:00, 2005-01-05 00:00:00
$ symbol             <str> 'AWA', 'AWA', 'AWA', 'AWA', 'AWA'
$ minute    <datetime[ns]> 2005-01-05 10:04:00, 2005-01-05 10:04:00, 2005-01-05 10:04:00, 2005-01-05 10:04:00, 2005-01-05 10:04:00
$ predictor          <str> 'AIG', 'ARS', 'CYT', 'FDX', 'HRB'
$ lag                <i64> 1, 1, 1, 1, 1


```

## Parts

**96 files**, 3.7 MB in all, 1,465,998 rows.

| File | Size | Rows |
|------|------|------|
| `selected_20050105.parquet` | 42.2 KB | 16,222 |
| `selected_20050211.parquet` | 39.0 KB | 14,422 |
| `selected_20050324.parquet` | 38.6 KB | 14,259 |
| `selected_20050420.parquet` | 42.7 KB | 17,051 |
| `selected_20050511.parquet` | 41.4 KB | 15,967 |
| `selected_20050627.parquet` | 37.9 KB | 13,950 |
| `selected_20050726.parquet` | 38.5 KB | 14,267 |
| `selected_20050823.parquet` | 41.7 KB | 15,823 |
| `selected_20050908.parquet` | 43.8 KB | 17,586 |
| `selected_20051026.parquet` | 36.3 KB | 13,049 |
| `selected_20051123.parquet` | 41.5 KB | 16,246 |
| `selected_20051230.parquet` | 40.2 KB | 15,239 |
| `selected_20060104.parquet` | 38.2 KB | 14,156 |
| `selected_20060228.parquet` | 42.6 KB | 16,871 |
| `selected_20060321.parquet` | 44.1 KB | 17,702 |
| `selected_20060424.parquet` | 40.7 KB | 15,522 |
| `selected_20060522.parquet` | 39.8 KB | 15,121 |
| `selected_20060623.parquet` | 46.9 KB | 19,455 |
| `selected_20060718.parquet` | 40.7 KB | 15,631 |
| `selected_20060814.parquet` | 43.3 KB | 17,127 |
| `selected_20060914.parquet` | 41.4 KB | 16,214 |
| `selected_20061016.parquet` | 42.4 KB | 16,581 |
| `selected_20061113.parquet` | 48.0 KB | 19,976 |
| `selected_20061219.parquet` | 41.3 KB | 15,863 |
| `selected_20070110.parquet` | 41.2 KB | 16,223 |
| `selected_20070205.parquet` | 40.5 KB | 15,304 |
| `selected_20070323.parquet` | 40.9 KB | 15,792 |
| `selected_20070402.parquet` | 41.6 KB | 16,332 |
| `selected_20070525.parquet` | 39.7 KB | 15,132 |
| `selected_20070613.parquet` | 42.1 KB | 16,293 |
| `selected_20070716.parquet` | 44.5 KB | 18,097 |
| `selected_20070808.parquet` | 38.3 KB | 14,170 |
| `selected_20070910.parquet` | 39.5 KB | 14,843 |
| `selected_20071029.parquet` | 41.3 KB | 15,809 |
| `selected_20071105.parquet` | 36.7 KB | 13,339 |
| `selected_20071217.parquet` | 42.3 KB | 16,485 |
| `selected_20080115.parquet` | 36.3 KB | 13,339 |
| `selected_20080201.parquet` | 42.9 KB | 17,073 |
| `selected_20080326.parquet` | 38.8 KB | 14,757 |
| `selected_20080411.parquet` | 37.6 KB | 14,198 |
| `selected_20080529.parquet` | 40.0 KB | 15,589 |
| `selected_20080605.parquet` | 32.7 KB | 11,152 |
| `selected_20080703.parquet` | 25.2 KB | 8,899 |
| `selected_20080821.parquet` | 41.0 KB | 15,927 |
| `selected_20080902.parquet` | 35.0 KB | 13,038 |
| `selected_20081016.parquet` | 40.7 KB | 16,683 |
| `selected_20081113.parquet` | 32.9 KB | 12,861 |
| `selected_20081211.parquet` | 36.4 KB | 13,951 |
| `selected_20090122.parquet` | 39.9 KB | 15,573 |
| `selected_20090226.parquet` | 35.5 KB | 14,721 |

And 46 more: `assets.files("lasso_selected")` gives every file.




## Provenance



What this is, where it is, what made it and from what, as `index.json` records it.

| | |
|--------------------------------|--------------------------------------------------------------------------------------|
| What                           | Dataframe `austinai123/sparse_cross_sectional_signals:lasso_selected`, of pipeline `austinai123/sparse_cross_sectional_signals`     |
| Where                          | `./_data/lasso/selected_20[01]*.parquet`                                                                 |
| Content                        | `sha256:11d1670cacf1d1dd3453886a8934ab5bfe1c1989ae10f2de7e5f3debfa9f3fb7` · 3,885,246 bytes · 1,465,998 rows · 5 columns                                                               |
| Built by                       | `doit` in `austinai123/sparse_cross_sectional_signals`                                 |
| Series                         | 5 columns documented                                             |



**Used by:** `austinai123/sparse_cross_sectional_signals:chart/duration`



## Dataframe Manifest

| Dataframe Name                 | LASSO selected predictors                                                          |
|--------------------------------|--------------------------------------------------------------------------------------|
| Dataframe ID                   | [lasso_selected](../austinai123--sparse_cross_sectional_signals/lasso_selected.md)                                       |
| Sources                        | NYSE TAQ (WRDS), CRSP Daily Stock File (WRDS)                                          |
| Providers                      | NYSE, CRSP                                        |
| Provider Links                 | https://www.nyse.com/market-data/historical, https://www.crsp.org/                                   |
| Tags                           | Lasso, Selection                                             |
| Access Types                   | Subscription,Subscription                                      |
| How is data pulled?            | Derived: rolling LASSO estimated on the minute return panel                                                   |
| Dataframe Path                 | `./_data/lasso/selected_20[01]*.parquet`                                                        |


**Linked Charts:**


- [austinai123/sparse_cross_sectional_signals:chart/duration](../../charts/austinai123--sparse_cross_sectional_signals.duration.md)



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

