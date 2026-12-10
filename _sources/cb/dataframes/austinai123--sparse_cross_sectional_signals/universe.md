# Dataframe: `austinai123/sparse_cross_sectional_signals:universe` - Sample universe


```{raw} html
<p class="cb-freshness">Data updated <time class="cb-relative-time" datetime="2026-12-10T02:09:57+00:00" title="2026-12-10 02:09 UTC">2026-12-10</time></p>
```


Built by `src/build_universe.py` (doit task `universe`) from the CRSP daily stock file and the CRSP-TAQ link, both pulled by `src/pull_crsp_daily.py` (`pull:crsp_daily_paper`, `pull:crsp_daily_update`). Each screen is applied day by day; what each removes is in *Sample screen attrition*. Downstream: the minute panel, the 8-K event sample and the stock characteristics all start from this file.


## DataFrame Glimpse

```text
Rows: 4400867
Columns: 11
$ date         <datetime[ns]> 2005-01-03 00:00:00, 2005-01-03 00:00:00, 2005-01-03 00:00:00, 2005-01-03 00:00:00, 2005-01-03 00:00:00
$ permno                <i64> 10051, 10065, 10085, 10092, 10108
$ symbol                <str> 'HGR', 'ADX', 'UCI', 'KDE', 'SDS'
$ sym_root              <str> 'HGR', 'ADX', 'UCI', 'KDE', 'SDS'
$ sym_suffix            <str> '', '', '', '', ''
$ ticker                <str> 'HGR', 'ADX', 'UCI', 'KDE', 'SDS'
$ prev_close            <f64> 8.1, 13.12, 33.9, 21.02, 28.33
$ market_cap            <f64> 174358.32, 1088516.0, 1500335.68, 269637.45, 8102831.55
$ volume                <f64> 447800.0, 193100.0, 242900.0, 422000.0, 1858400.0
$ siccd                 <i64> 4813, 6722, 6321, 7922, 7374
$ match_method          <str> 'ticker', 'ticker', 'ticker', 'ticker', 'ticker'


```



## Provenance



What this is, where it is, what made it and from what, as `index.json` records it.

| | |
|--------------------------------|--------------------------------------------------------------------------------------|
| What                           | Dataframe `austinai123/sparse_cross_sectional_signals:universe`, of pipeline `austinai123/sparse_cross_sectional_signals`     |
| Where                          | `./_data/universe.parquet`                                                                 |
| Content                        | `sha256:5d9f0fa5e9989ddc03b7d1712e03401771633b1d3d5606eb1eff1a4d37c1c886` · 74,076,319 bytes · 4,400,867 rows · 11 columns                                                               |
| Built by                       | `doit` in `austinai123/sparse_cross_sectional_signals`                                 |
| Series                         | 10 columns documented                                             |





## Dataframe Manifest

| Dataframe Name                 | Sample universe                                                          |
|--------------------------------|--------------------------------------------------------------------------------------|
| Dataframe ID                   | [universe](../austinai123--sparse_cross_sectional_signals/universe.md)                                       |
| Sources                        | CRSP Daily Stock File (WRDS), CRSP-TAQ Link (WRDS)                                          |
| Providers                      | CRSP, WRDS                                        |
| Provider Links                 | https://www.crsp.org/, https://wrds-www.wharton.upenn.edu/                                   |
| Tags                           | Universe, Crsp, Nyse                                             |
| Access Types                   | Subscription,Subscription                                      |
| How is data pulled?            | SQL via the wrds Python package                                                   |
| Data available up to (min)     | N/A (large file)                                                             |
| Data available up to (max)     | N/A (large file)                                                             |
| Dataframe Path                 | `./_data/universe.parquet`                                                        |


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

