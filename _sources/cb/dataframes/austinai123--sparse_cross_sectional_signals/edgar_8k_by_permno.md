# Dataframe: `austinai123/sparse_cross_sectional_signals:edgar_8k_by_permno` - 8-K filings by stock


```{raw} html
<p class="cb-freshness">Data updated <time class="cb-relative-time" datetime="2026-12-10T02:20:13+00:00" title="2026-12-10 02:20 UTC">2026-12-10</time></p>
```


Built by `attach_permnos` in `src/pull_edgar_8k.py` (doit task `pull:edgar_8k`) from *8-K filings with acceptance times* and *CRSP permno to SEC CIK link*. The input to the news event sample.


## DataFrame Glimpse

```text
Rows: 495460
Columns: 7
$ cik                  <str> '0000722723', '0000722723', '0000722723', '0000722723', '0000722723'
$ accession            <str> '0000897069-05-000509', '0000897069-05-000571', '0000897069-05-001116', '0000897069-05-001564', '0000897069-05-001637'
$ form                 <str> '8-K', '8-K', '8-K', '8-K', '8-K'
$ filing_date <datetime[ns]> 2005-02-24 00:00:00, 2005-03-02 00:00:00, 2005-05-04 00:00:00, 2005-06-24 00:00:00, 2005-06-30 00:00:00
$ accepted_et <datetime[ns]> 2005-02-24 11:53:12, 2005-03-02 14:15:59, 2005-05-04 16:41:55, 2005-06-24 17:16:31, 2005-06-30 16:30:02
$ items                <str> '1.01,9.01', '2.02,9.01', '2.02,9.01', '5.02', '5.02'
$ permno               <i64> 10051, 10051, 10051, 10051, 10051


```



## Provenance



What this is, where it is, what made it and from what, as `index.json` records it.

| | |
|--------------------------------|--------------------------------------------------------------------------------------|
| What                           | Dataframe `austinai123/sparse_cross_sectional_signals:edgar_8k_by_permno`, of pipeline `austinai123/sparse_cross_sectional_signals`     |
| Where                          | `./_data/edgar_8k_by_permno.parquet`                                                                 |
| Content                        | `sha256:4bf595a7502c8c70bc945c5d8339f59bc9f0c1478a6cbde4a4dd8ae5a9cec6bc` · 9,634,125 bytes · 495,460 rows · 7 columns                                                               |
| Built by                       | `doit` in `austinai123/sparse_cross_sectional_signals`                                 |
| Series                         | 6 columns documented                                             |





## Dataframe Manifest

| Dataframe Name                 | 8-K filings by stock                                                          |
|--------------------------------|--------------------------------------------------------------------------------------|
| Dataframe ID                   | [edgar_8k_by_permno](../austinai123--sparse_cross_sectional_signals/edgar_8k_by_permno.md)                                       |
| Sources                        | SEC EDGAR submissions API, CRSP-Compustat Merged Link (WRDS), Compustat Company File (WRDS)                                          |
| Providers                      | SEC, CRSP, S&P Global                                        |
| Provider Links                 | https://www.sec.gov/search-filings/edgar-application-programming-interfaces, https://www.crsp.org/, https://www.spglobal.com/market-intelligence/en/solutions/compustat-financials                                   |
| Tags                           | News, 8-K, Table Vii                                             |
| Access Types                   | Public,Subscription,Subscription                                      |
| How is data pulled?            | Derived: date-aware join of filings to the link                                                   |
| Data available up to (min)     | 2025-12-31 00:00:00                                                             |
| Data available up to (max)     | 2025-12-31 00:00:00                                                             |
| Dataframe Path                 | `./_data/edgar_8k_by_permno.parquet`                                                        |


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

