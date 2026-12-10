# Dataframe: `austinai123/sparse_cross_sectional_signals:influence_robust_regression_summary` - Influence regressions with a return-coverage control


```{raw} html
<p class="cb-freshness">Data updated <time class="cb-relative-time" datetime="2026-12-10T07:49:12+00:00" title="2026-12-10 07:49 UTC">2026-12-10</time></p>
```


Written by `src/influence_robustness.py` (doit task `influence_robustness`) from *Daily predictive influence*, the minute return panels, the LASSO selections and the daily stock characteristics.


## DataFrame Glimpse

```text
Rows: 28
Columns: 6
$ model       <str> 'current', 'current', 'current', 'current', 'current'
$ term        <str> 'intercept', 'market_cap_rank', 'return_coverage_rank', 'spread_rank', 'volatility_rank'
$ coefficient <f64> 0.5854965993996596, -0.146736564671418, -0.252540819008356, 0.0196840765250291, -0.028686662957269914
$ se          <f64> 0.017722909012724275, 0.013948383056228442, 0.04065636594062406, 0.00584791683434902, 0.007108734923722953
$ n_months    <i64> 95, 95, 95, 95, 95
$ mean_n_obs  <f64> 1272.5473684210526, 1272.5473684210526, 1272.5473684210526, 1272.5473684210526, 1272.5473684210526


```



## Provenance



What this is, where it is, what made it and from what, as `index.json` records it.

| | |
|--------------------------------|--------------------------------------------------------------------------------------|
| What                           | Dataframe `austinai123/sparse_cross_sectional_signals:influence_robust_regression_summary`, of pipeline `austinai123/sparse_cross_sectional_signals`     |
| Where                          | `./_output/influence_robustness/regression_summary.csv`                                                                 |
| Content                        | `sha256:06dc936c596ce4557776c9530434b49949bc46e64241f0cb815b018604178638` · 2,708 bytes · 28 rows · 6 columns                                                               |
| Built by                       | `doit` in `austinai123/sparse_cross_sectional_signals`                                 |
| Series                         | 6 columns documented                                             |





## Dataframe Manifest

| Dataframe Name                 | Influence regressions with a return-coverage control                                                          |
|--------------------------------|--------------------------------------------------------------------------------------|
| Dataframe ID                   | [influence_robust_regression_summary](../austinai123--sparse_cross_sectional_signals/influence_robust_regression_summary.md)                                       |
| Sources                        | NYSE TAQ (WRDS), CRSP Daily Stock File (WRDS)                                          |
| Providers                      | NYSE, CRSP                                        |
| Provider Links                 | https://www.nyse.com/market-data/historical, https://www.crsp.org/                                   |
| Tags                           | Extension, Predictive Influence, Robustness                                             |
| Access Types                   | Subscription,Subscription                                      |
| How is data pulled?            | Derived from LASSO selections, the minute panel and stock characteristics                                                   |
| Dataframe Path                 | `./_output/influence_robustness/regression_summary.csv`                                                        |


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

