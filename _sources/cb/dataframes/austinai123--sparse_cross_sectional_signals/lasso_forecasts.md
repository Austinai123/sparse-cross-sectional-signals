# Dataframe: `austinai123/sparse_cross_sectional_signals:lasso_forecasts` - Rolling LASSO forecasts


```{raw} html
<p class="cb-freshness">Data updated <time class="cb-relative-time" datetime="2026-12-09T19:03:20+00:00" title="2026-12-09 19:03 UTC">2026-12-09</time></p>
```


Built by `src/run_lasso_day.py` (doit task `lasso_day`, one subtask per sampled day; on the cluster, `cluster/lasso_array.sbatch`) from the minute return panel, using the rolling LASSO in `src/lasso_engine.py`: a 30-minute window, 3 lags of every stock, 10-fold cross-validation. The `minute` column is the minute being forecast. Read by every exhibit: Tables I-II (`table_oos_fit.py`), IV-V, VI, VII (`table_news.py`) and the selection figures.


## DataFrame Glimpse

```text
Rows: 169980
Columns: 8
$ date       <datetime[μs]> 2005-01-05 00:00:00, 2005-01-05 00:00:00, 2005-01-05 00:00:00, 2005-01-05 00:00:00, 2005-01-05 00:00:00
$ symbol              <str> 'AWA', 'AWA', 'AWA', 'AWA', 'AWA'
$ minute     <datetime[ns]> 2005-01-05 10:04:00, 2005-01-05 10:05:00, 2005-01-05 10:06:00, 2005-01-05 10:07:00, 2005-01-05 10:08:00
$ forecast            <f64> 0.0025416842703695286, -0.0018901553813063378, -0.0012626773917356856, -0.001105969266005573, -0.0009744644256260524
$ realized            <f64> -0.0017123287543654442, 0.0017152659129351377, -0.0017123287543654442, 0.000514579762239009, 0.00291445222683251
$ alpha               <f64> 0.00013800791912042012, 0.0020607569258642676, 0.002230378715094217, 0.004176395889690313, 0.004508476373609263
$ n_selected          <i64> 27, 10, 9, 2, 1
$ n_train             <i64> 29, 30, 30, 30, 30


```

## Parts

**96 files**, 4.5 MB in all, 169,980 rows.

| File | Size | Rows |
|------|------|------|
| `forecasts_20050105.parquet` | 48.1 KB | 1,780 |
| `forecasts_20050211.parquet` | 45.4 KB | 1,780 |
| `forecasts_20050324.parquet` | 44.2 KB | 1,780 |
| `forecasts_20050420.parquet` | 49.2 KB | 1,780 |
| `forecasts_20050511.parquet` | 49.5 KB | 1,780 |
| `forecasts_20050627.parquet` | 43.9 KB | 1,780 |
| `forecasts_20050726.parquet` | 43.8 KB | 1,780 |
| `forecasts_20050823.parquet` | 43.9 KB | 1,780 |
| `forecasts_20050908.parquet` | 46.3 KB | 1,780 |
| `forecasts_20051026.parquet` | 45.5 KB | 1,780 |
| `forecasts_20051123.parquet` | 46.9 KB | 1,780 |
| `forecasts_20051230.parquet` | 46.9 KB | 1,780 |
| `forecasts_20060104.parquet` | 50.1 KB | 1,780 |
| `forecasts_20060228.parquet` | 49.4 KB | 1,780 |
| `forecasts_20060321.parquet` | 50.1 KB | 1,780 |
| `forecasts_20060424.parquet` | 49.6 KB | 1,780 |
| `forecasts_20060522.parquet` | 49.3 KB | 1,780 |
| `forecasts_20060623.parquet` | 48.6 KB | 1,780 |
| `forecasts_20060718.parquet` | 46.8 KB | 1,780 |
| `forecasts_20060814.parquet` | 45.9 KB | 1,780 |
| `forecasts_20060914.parquet` | 45.9 KB | 1,780 |
| `forecasts_20061016.parquet` | 47.3 KB | 1,780 |
| `forecasts_20061113.parquet` | 47.5 KB | 1,780 |
| `forecasts_20061219.parquet` | 47.6 KB | 1,780 |
| `forecasts_20070110.parquet` | 48.4 KB | 1,780 |
| `forecasts_20070205.parquet` | 47.8 KB | 1,780 |
| `forecasts_20070323.parquet` | 45.9 KB | 1,780 |
| `forecasts_20070402.parquet` | 47.4 KB | 1,780 |
| `forecasts_20070525.parquet` | 45.7 KB | 1,780 |
| `forecasts_20070613.parquet` | 48.9 KB | 1,780 |
| `forecasts_20070716.parquet` | 44.5 KB | 1,780 |
| `forecasts_20070808.parquet` | 51.2 KB | 1,780 |
| `forecasts_20070910.parquet` | 51.0 KB | 1,780 |
| `forecasts_20071029.parquet` | 50.0 KB | 1,780 |
| `forecasts_20071105.parquet` | 46.8 KB | 1,780 |
| `forecasts_20071217.parquet` | 51.5 KB | 1,780 |
| `forecasts_20080115.parquet` | 47.4 KB | 1,780 |
| `forecasts_20080201.parquet` | 50.1 KB | 1,780 |
| `forecasts_20080326.parquet` | 46.5 KB | 1,780 |
| `forecasts_20080411.parquet` | 43.5 KB | 1,780 |
| `forecasts_20080529.parquet` | 47.3 KB | 1,780 |
| `forecasts_20080605.parquet` | 48.7 KB | 1,780 |
| `forecasts_20080703.parquet` | 28.8 KB | 880 |
| `forecasts_20080821.parquet` | 50.8 KB | 1,780 |
| `forecasts_20080902.parquet` | 48.7 KB | 1,780 |
| `forecasts_20081016.parquet` | 52.4 KB | 1,780 |
| `forecasts_20081113.parquet` | 54.1 KB | 1,780 |
| `forecasts_20081211.parquet` | 52.0 KB | 1,780 |
| `forecasts_20090122.parquet` | 52.0 KB | 1,780 |
| `forecasts_20090226.parquet` | 51.1 KB | 1,780 |

And 46 more: `assets.files("lasso_forecasts")` gives every file.




## Provenance



What this is, where it is, what made it and from what, as `index.json` records it.

| | |
|--------------------------------|--------------------------------------------------------------------------------------|
| What                           | Dataframe `austinai123/sparse_cross_sectional_signals:lasso_forecasts`, of pipeline `austinai123/sparse_cross_sectional_signals`     |
| Where                          | `./_data/lasso/forecasts_20[01]*.parquet`                                                                 |
| Content                        | `sha256:9457711e83db97f5facf7c4576822cfc1d544a9d07f91c211c42c768b43a3509` · 4,751,065 bytes · 169,980 rows · 8 columns                                                               |
| Built by                       | `doit` in `austinai123/sparse_cross_sectional_signals`                                 |
| Series                         | 8 columns documented                                             |



**Used by:** `austinai123/sparse_cross_sectional_signals:chart/n_predictors`, `austinai123/sparse_cross_sectional_signals:chart/penalty`



## Dataframe Manifest

| Dataframe Name                 | Rolling LASSO forecasts                                                          |
|--------------------------------|--------------------------------------------------------------------------------------|
| Dataframe ID                   | [lasso_forecasts](../austinai123--sparse_cross_sectional_signals/lasso_forecasts.md)                                       |
| Sources                        | NYSE TAQ (WRDS), CRSP Daily Stock File (WRDS)                                          |
| Providers                      | NYSE, CRSP                                        |
| Provider Links                 | https://www.nyse.com/market-data/historical, https://www.crsp.org/                                   |
| Tags                           | Lasso, Forecasts                                             |
| Access Types                   | Subscription,Subscription                                      |
| How is data pulled?            | Derived: rolling LASSO estimated on the minute return panel                                                   |
| Dataframe Path                 | `./_data/lasso/forecasts_20[01]*.parquet`                                                        |


**Linked Charts:**


- [austinai123/sparse_cross_sectional_signals:chart/n_predictors](../../charts/austinai123--sparse_cross_sectional_signals.n_predictors.md)

- [austinai123/sparse_cross_sectional_signals:chart/penalty](../../charts/austinai123--sparse_cross_sectional_signals.penalty.md)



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

