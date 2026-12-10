# Dataframe: `austinai123/sparse_cross_sectional_signals:spreads_daily` - Per-stock-day bid-ask spreads


```{raw} html
<p class="cb-freshness">Data updated <time class="cb-relative-time" datetime="2026-12-10T07:46:37+00:00" title="2026-12-10 07:46 UTC">2026-12-10</time></p>
```


Built by `src/build_spreads.py` (doit task `spreads`, one subtask per window) from the minute return panel. Read by `src/table_strategy.py` and `src/table_trade_frequency.py` (Tables IV and V) and by `src/build_characteristics.py`.


## DataFrame Glimpse

```text
Rows: 127798
Columns: 5
$ date           <datetime[ns]> 2005-02-11 00:00:00, 2005-02-11 00:00:00, 2005-02-11 00:00:00, 2005-02-11 00:00:00, 2005-02-11 00:00:00
$ symbol                  <str> 'A', 'AA', 'AAI', 'AAP', 'ABC'
$ spread                  <f64> 0.000491460610472242, 0.000517050002707037, 0.0005, 0.0003080623886968618, 0.000367017778628951
$ source                  <str> 'roll', 'roll', 'roll_fallback', 'roll', 'roll'
$ estimated_from <datetime[ns]> 2005-01-05 00:00:00, 2005-01-05 00:00:00, 2005-01-05 00:00:00, 2005-01-05 00:00:00, 2005-01-05 00:00:00


```



## Provenance



What this is, where it is, what made it and from what, as `index.json` records it.

| | |
|--------------------------------|--------------------------------------------------------------------------------------|
| What                           | Dataframe `austinai123/sparse_cross_sectional_signals:spreads_daily`, of pipeline `austinai123/sparse_cross_sectional_signals`     |
| Where                          | `./_data/spreads/spreads_daily.parquet`                                                                 |
| Content                        | `sha256:d40dee943f6815ecf0997df7c99af2a87c3e770c17980d768729f97dd0fa0fa1` · 1,144,143 bytes · 127,798 rows · 5 columns                                                               |
| Built by                       | `doit` in `austinai123/sparse_cross_sectional_signals`                                 |
| Series                         | 4 columns documented                                             |





## Dataframe Manifest

| Dataframe Name                 | Per-stock-day bid-ask spreads                                                          |
|--------------------------------|--------------------------------------------------------------------------------------|
| Dataframe ID                   | [spreads_daily](../austinai123--sparse_cross_sectional_signals/spreads_daily.md)                                       |
| Sources                        | NYSE TAQ (WRDS)                                          |
| Providers                      | NYSE, WRDS                                        |
| Provider Links                 | https://www.nyse.com/market-data/historical, https://wrds-www.wharton.upenn.edu/                                   |
| Tags                           | Trading Costs, Spreads, Roll 1984, Table Iv, Table V                                             |
| Access Types                   | Subscription,Subscription                                      |
| How is data pulled?            | Derived from the minute return panel                                                   |
| Data available up to (min)     | 2012-12-28 00:00:00                                                             |
| Data available up to (max)     | 2012-12-28 00:00:00                                                             |
| Dataframe Path                 | `./_data/spreads/spreads_daily.parquet`                                                        |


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

