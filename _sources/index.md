# sparse cross sectional signals


```{raw} html
<p class="cb-freshness">Code updated <time class="cb-relative-time" datetime="2026-12-10T15:57:49+00:00" title="2026-12-10 15:57 UTC">2026-12-10</time></p>
```


Last updated: {sub-ref}`today`



```{toctree}
:maxdepth: 1
:caption: Project Notes

project_overview
```



## Table of Contents

```{toctree}
:maxdepth: 1
:caption: Notebooks 📖
A Tour of the Sparse Signals Replication <cb/notebooks/austinai123--sparse_cross_sectional_signals/01_project_tour>
```



```{toctree}
:maxdepth: 1
:caption: Pipeline Charts 📈
cb/charts.md
```

```{postlist}
:format: "{title}"
```


```{toctree}
:maxdepth: 1
:caption: Pipeline Dataframes 📊
cb/dataframes/austinai123--sparse_cross_sectional_signals/cik_link.md
cb/dataframes/austinai123--sparse_cross_sectional_signals/edgar_8k.md
cb/dataframes/austinai123--sparse_cross_sectional_signals/edgar_8k_by_permno.md
cb/dataframes/austinai123--sparse_cross_sectional_signals/edgar_timestamp_check.md
cb/dataframes/austinai123--sparse_cross_sectional_signals/factors_daily.md
cb/dataframes/austinai123--sparse_cross_sectional_signals/influence_concentration.md
cb/dataframes/austinai123--sparse_cross_sectional_signals/influence_concentration_benchmark.md
cb/dataframes/austinai123--sparse_cross_sectional_signals/influence_concentration_by_day.md
cb/dataframes/austinai123--sparse_cross_sectional_signals/influence_month_pairs.md
cb/dataframes/austinai123--sparse_cross_sectional_signals/influence_persistence_summary.md
cb/dataframes/austinai123--sparse_cross_sectional_signals/influence_regression_monthly.md
cb/dataframes/austinai123--sparse_cross_sectional_signals/influence_regression_summary.md
cb/dataframes/austinai123--sparse_cross_sectional_signals/influence_robust_regression_monthly.md
cb/dataframes/austinai123--sparse_cross_sectional_signals/influence_robust_regression_summary.md
cb/dataframes/austinai123--sparse_cross_sectional_signals/influence_run_lengths.md
cb/dataframes/austinai123--sparse_cross_sectional_signals/influence_shuffled.md
cb/dataframes/austinai123--sparse_cross_sectional_signals/lasso_forecasts.md
cb/dataframes/austinai123--sparse_cross_sectional_signals/lasso_selected.md
cb/dataframes/austinai123--sparse_cross_sectional_signals/minute_returns.md
cb/dataframes/austinai123--sparse_cross_sectional_signals/news_event_attrition.md
cb/dataframes/austinai123--sparse_cross_sectional_signals/news_events.md
cb/dataframes/austinai123--sparse_cross_sectional_signals/news_selection_panel.md
cb/dataframes/austinai123--sparse_cross_sectional_signals/panel_coverage.md
cb/dataframes/austinai123--sparse_cross_sectional_signals/predictive_influence.md
cb/dataframes/austinai123--sparse_cross_sectional_signals/replication_estimates.md
cb/dataframes/austinai123--sparse_cross_sectional_signals/spreads_daily.md
cb/dataframes/austinai123--sparse_cross_sectional_signals/universe.md
cb/dataframes/austinai123--sparse_cross_sectional_signals/universe_attrition.md
```









## Pipeline Specs
| Pipeline Name                   | sparse cross sectional signals                       |
|---------------------------------|--------------------------------------------------------|
| Pipeline ID                     | [austinai123/sparse_cross_sectional_signals](./index.md)              |
| Maintainer                      | Jarin Sutton               |
| Contributors                    | Jarin Sutton, Spyros Notis, Michal Czaplinski, Austin Ai |
| Repository                     | https://github.com/Austinai123/sparse-cross-sectional-signals                  |
| Pipeline Web Page               | <a href="file:///C:/Users/wsq/Desktop/Uchicago/Finm32800/sparse-cross-sectional-signals/docs/index.html">Pipeline Web Page</a> |
| Date of Last Code Update        | 2026-12-10 15:57:49 UTC           |
| OS Compatibility                | Windows, Linux, macOS |
| Linked Dataframes               |  [austinai123/sparse_cross_sectional_signals:cik_link](cb/dataframes/austinai123--sparse_cross_sectional_signals/cik_link.md)<br>  [austinai123/sparse_cross_sectional_signals:edgar_8k](cb/dataframes/austinai123--sparse_cross_sectional_signals/edgar_8k.md)<br>  [austinai123/sparse_cross_sectional_signals:edgar_8k_by_permno](cb/dataframes/austinai123--sparse_cross_sectional_signals/edgar_8k_by_permno.md)<br>  [austinai123/sparse_cross_sectional_signals:edgar_timestamp_check](cb/dataframes/austinai123--sparse_cross_sectional_signals/edgar_timestamp_check.md)<br>  [austinai123/sparse_cross_sectional_signals:factors_daily](cb/dataframes/austinai123--sparse_cross_sectional_signals/factors_daily.md)<br>  [austinai123/sparse_cross_sectional_signals:influence_concentration](cb/dataframes/austinai123--sparse_cross_sectional_signals/influence_concentration.md)<br>  [austinai123/sparse_cross_sectional_signals:influence_concentration_benchmark](cb/dataframes/austinai123--sparse_cross_sectional_signals/influence_concentration_benchmark.md)<br>  [austinai123/sparse_cross_sectional_signals:influence_concentration_by_day](cb/dataframes/austinai123--sparse_cross_sectional_signals/influence_concentration_by_day.md)<br>  [austinai123/sparse_cross_sectional_signals:influence_month_pairs](cb/dataframes/austinai123--sparse_cross_sectional_signals/influence_month_pairs.md)<br>  [austinai123/sparse_cross_sectional_signals:influence_persistence_summary](cb/dataframes/austinai123--sparse_cross_sectional_signals/influence_persistence_summary.md)<br>  [austinai123/sparse_cross_sectional_signals:influence_regression_monthly](cb/dataframes/austinai123--sparse_cross_sectional_signals/influence_regression_monthly.md)<br>  [austinai123/sparse_cross_sectional_signals:influence_regression_summary](cb/dataframes/austinai123--sparse_cross_sectional_signals/influence_regression_summary.md)<br>  [austinai123/sparse_cross_sectional_signals:influence_robust_regression_monthly](cb/dataframes/austinai123--sparse_cross_sectional_signals/influence_robust_regression_monthly.md)<br>  [austinai123/sparse_cross_sectional_signals:influence_robust_regression_summary](cb/dataframes/austinai123--sparse_cross_sectional_signals/influence_robust_regression_summary.md)<br>  [austinai123/sparse_cross_sectional_signals:influence_run_lengths](cb/dataframes/austinai123--sparse_cross_sectional_signals/influence_run_lengths.md)<br>  [austinai123/sparse_cross_sectional_signals:influence_shuffled](cb/dataframes/austinai123--sparse_cross_sectional_signals/influence_shuffled.md)<br>  [austinai123/sparse_cross_sectional_signals:lasso_forecasts](cb/dataframes/austinai123--sparse_cross_sectional_signals/lasso_forecasts.md)<br>  [austinai123/sparse_cross_sectional_signals:lasso_selected](cb/dataframes/austinai123--sparse_cross_sectional_signals/lasso_selected.md)<br>  [austinai123/sparse_cross_sectional_signals:minute_returns](cb/dataframes/austinai123--sparse_cross_sectional_signals/minute_returns.md)<br>  [austinai123/sparse_cross_sectional_signals:news_event_attrition](cb/dataframes/austinai123--sparse_cross_sectional_signals/news_event_attrition.md)<br>  [austinai123/sparse_cross_sectional_signals:news_events](cb/dataframes/austinai123--sparse_cross_sectional_signals/news_events.md)<br>  [austinai123/sparse_cross_sectional_signals:news_selection_panel](cb/dataframes/austinai123--sparse_cross_sectional_signals/news_selection_panel.md)<br>  [austinai123/sparse_cross_sectional_signals:panel_coverage](cb/dataframes/austinai123--sparse_cross_sectional_signals/panel_coverage.md)<br>  [austinai123/sparse_cross_sectional_signals:predictive_influence](cb/dataframes/austinai123--sparse_cross_sectional_signals/predictive_influence.md)<br>  [austinai123/sparse_cross_sectional_signals:replication_estimates](cb/dataframes/austinai123--sparse_cross_sectional_signals/replication_estimates.md)<br>  [austinai123/sparse_cross_sectional_signals:spreads_daily](cb/dataframes/austinai123--sparse_cross_sectional_signals/spreads_daily.md)<br>  [austinai123/sparse_cross_sectional_signals:universe](cb/dataframes/austinai123--sparse_cross_sectional_signals/universe.md)<br>  [austinai123/sparse_cross_sectional_signals:universe_attrition](cb/dataframes/austinai123--sparse_cross_sectional_signals/universe_attrition.md)<br>  |


**Build Commands:**
```
doit
```



Replication and extension of Chinco, Clark-Joseph and Ye (2019), "Sparse Signals
in the Cross-Section of Returns," *Journal of Finance* 74(1), 449-492.

## What the paper claims

Hand the LASSO the entire cross-section of lagged one-minute returns, with no
economic prior about which stocks should matter, and ask it to forecast each
stock's return one minute ahead. It works: out-of-sample fit and
forecast-implied Sharpe ratios both rise, and the predictors it picks are not
noise -- they tend to be stocks with fresh news about fundamentals.

## Extension: Predictive influence

We examine whether stocks remain influential predictors across sampled
months, using saved LASSO outputs from 2005-2012.

The average monthly influence rank correlation is 0.148, compared
with approximately zero under a shuffled baseline. Persistence
remains positive after controlling for firm characteristics.

See [extension methodology and results](docs_src/predictive_influence.md)
for definitions, reproduction commands, regression results and limitations, and
the Extension section of the report for the write-up. The report is
`reports/report.pdf`, which `doit` compiles; PDFs are not committed, so build it
first (see [Running it](#running-it)).

## Requirements

- Python 3.12
- A WRDS account with access to TAQ (`taqm_*`) and CRSP (`crsp.dsf_v2`)
- A LaTeX distribution on your PATH, for the report
  ([Windows](https://tug.org/texlive/windows.html#install),
  [Mac](https://tug.org/mactex/mactex-download.html))

## Setup

```bash
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

Copy `.env.example` to `.env` and set `WRDS_USERNAME` to your WRDS login.
Then create the WRDS password file once, interactively:

```bash
python -c "import wrds; wrds.Connection(wrds_username='YOUR_USERNAME')"
```

Enter your password and answer `y` when it offers to create `.pgpass`.

Last, trust the project in ChartBook, once per machine. A plain `doit` builds the
documentation site, and ChartBook only runs the full build of a cloned project
you have trusted:

```bash
chartbook trust
```

The rest of the pipeline runs unattended after this.

Note that `START_DATE`, `END_DATE` and `PANEL_FREQUENCY` are committed constants
in `src/settings.py`, deliberately *not* read from `.env`, so that two people
with different `.env` files who build the same commit get the same output.

## Running it

```bash
doit
```

That runs, in order:

| Task | What it does | Roughly |
|---|---|---|
| `pull:crsp_daily_paper`, `pull:crsp_daily_update` | CRSP daily stock file and the CRSP-TAQ symbol link, one pull per sample window | minutes each |
| `pull:edgar_8k` | permno-to-CIK link, then every 8-K's acceptance time from SEC EDGAR | 1 hour the first time, seconds after |
| `factors` | Fama-French factors, momentum, riskless rate and the S&P 500 return (Table IV) | 1 min |
| `universe` | Applies the paper's sample screens, day by day | a few minutes |
| `universe_attrition` | What each screen removes, one table per window | seconds |
| `news_events` | 8-Ks screened into the paper's news events (Table VII) | seconds |
| `minute_panel` | TAQ trades to one-minute returns, one task per trading day | 45 s per day |
| `panel_exhibits` | Summary tables and the coverage figure | seconds |
| `validation_exhibits` | The data-validation table and the TAQ/CRSP volume reconciliation figure | under a minute |
| `lasso_day` | Rolling LASSO, one task per sampled day; only the first 3 days by default (`LASSO_DAYS` in `src/settings.py`) | minutes for the demo; about 47 core-hours for all 96 days |
| `spreads`, `characteristics` | Per-stock-day trading costs and firm characteristics (Tables IV-VI) | about a minute |
| `oos_fit` | Tables I-II from the LASSO forecasts | seconds |
| `strategy_exhibits`, `trade_frequency_exhibits` | Tables IV-V: strategy performance and how often it trades | seconds |
| `predictor_characteristics_exhibits` | Table VI: what the selected predictors look like | minutes |
| `table_news` | Table VII: selection rate around news, from the LASSO output | seconds |
| `report` | Compiles `reports/report.pdf` from every table and figure | seconds |
| `run_pytest` | Unit tests and data validation, then the replication comparison | a few minutes |

Every exhibit task has a `:paper` and an `:update` subtask: the paper's 2005-2012
sample and the 2024 update window are built, and reported, separately.

`PANEL_FREQUENCY = "monthly"` in `src/settings.py` builds one randomly chosen
trading day from each month, 96 days, which finishes in about an hour. The day
is drawn at random rather than taken as the first of the month, because
sampling the first trading day would select only turn-of-the-month days, which
carry a documented return and volume anomaly. The draw is seeded by
`PANEL_SAMPLE_SEED`, also a committed constant, so everyone gets the same days. Set it to `"all"` for
the paper's full 2,013-day sample; that is roughly 25 hours single-threaded and
is meant for a cluster job array, one task per day.

`pull:edgar_8k` needs `SEC_USER_AGENT` in `.env` (see `.env.example`) as well
as WRDS; without it the task stops at once with a message saying so, before any
query runs. It is only slow once: the SEC's responses are cached in
`_data/edgar/submissions/`, and doit skips the task while its outputs exist and
its code is unchanged. To build everything except it, name the tasks:
`doit config pull:crsp_daily_paper pull:crsp_daily_update universe minute_panel panel_exhibits run_pytest`. CI never
runs doit, only pytest, so it never touches WRDS or the SEC.

## The ChartBook site

The project's documentation site is built by the pipeline from `chartbook.toml`,
which registers every dataframe and chart with its sources and, in its `docs`
field, the module and doit task that build it and what it is built from. So a
reader can follow any table back through the exhibits, the LASSO output and the
minute panel to the raw WRDS and EDGAR pulls. The site also renders
`src/01_project_tour.ipynb.py`, a tour of the cleaned data and the analysis.

```bash
chartbook trust             # once per machine: lets ChartBook run this project's build
doit run_notebooks          # executes the tour notebook (after the exhibits it reads)
doit build_chartbook_site   # renders the site into docs/
chartbook docs open         # look at it locally
```

The notebook reads the LASSO output and every exhibit's results, so build the
site on a machine that has run the full pipeline. `chartbook run --check`
validates the manifest without building anything.

To publish it on GitHub Pages, push the built `docs/` folder to the `gh-pages`
branch (`docs/` itself is gitignored, so the site never lands on `main`):

```bash
pip install ghp-import
ghp-import -n -p -f docs
```

`-n` adds the `.nojekyll` file Sphinx's `_static/` folder needs, `-p` pushes and
`-f` replaces the previous version. Once, in the repository's Settings → Pages,
set the source to "Deploy from a branch", branch `gh-pages`, folder `/ (root)`.

## Data sources

| Source | Table | Used for |
|---|---|---|
| TAQ (WRDS) | `taqm_<year>.ctm_<yyyymmdd>` | Trades, aggregated to one-minute bars |
| CRSP (WRDS) | `crsp.dsf_v2` | Sample screens, and the volume reconciliation |
| CRSP-TAQ link (WRDS) | `wrdsapps_link_crsp_taqm.taqmclink` | Share class for dual-class tickers |
| CRSP-Compustat link and Compustat (WRDS) | `crsp.ccmxpf_lnkhist`, `comp.company` | permno to SEC CIK |
| SEC EDGAR | `data.sec.gov/submissions/` | 8-K acceptance times and item numbers, the stand-in for the paper's news flashes |

Each 8-K is attached to the stock its company was linked to *on the day it was
accepted* (`attach_permnos` in `src/pull_edgar_8k.py`), so after a merger or
relisting a filing goes to the stock of its own date. A company with two linked
share classes gives the filing to both; a joint filing by a parent and
subsidiary that map to the same stock counts once. Compustat stores one CIK per
company, so if a company's CIK changed while its Compustat record did not, its
filings under the old CIK are missed, never attached to the wrong stock.

## Sample definition

Section II.A of the paper: NYSE-listed stocks, every trading day from January
2005 to December 2012, dropping stocks priced below $5 at the previous day's
close. Our screens and what each removes are in
`_output/table_universe_attrition.tex`, counted over the paper's sample only;
the same screens over the 2024 update window are in
`_output/table_universe_attrition_update_window.tex`.

## Choices the paper does not make for us

The paper is silent on several things that materially affect the panel. Each is
recorded here, implemented in one place, and measured rather than assumed.

**Minute bars.** Bar `t` is the last trade price in `[t, t+1)`, labelled by its
starting minute. A full session is 390 bars (09:30-15:59) and 389 returns.
Labelling bars by their closing minute instead would shift every return by one
minute. Returns are simple, not log, and nothing is carried across days, so the
overnight return never enters.

**Minutes with no trade.** Prices are carried forward within the day, never
backward. A return is kept only if the stock actually traded in that minute --
a quiet minute is recorded as missing, not as a zero return -- and only if the
previous price is at most `MAX_STALENESS_MINUTES` (5) old. Past that the
"one-minute" return really spans several minutes. Five is a round number rather
than a derived one, so `table_staleness_sensitivity.tex` measures what it costs:
dropping the cutoff entirely recovers 0.67% of returns and moves their standard
deviation by 1.6%, so the choice is immaterial. Tightening it to one minute is
materially stricter, costing 4% of returns.

**Trade filters.** The paper does not state its trade filters. We keep
correction code `00` and drop about twenty sale conditions: auction prints,
average-price trades, next-day settlement, out-of-sequence reports and
extended-hours trading. Excluding the closing auction print is how the paper's
instruction to drop the last minute of each day is implemented.

**CRSP defines the universe, TAQ supplies the prices.** The paper takes
"NYSE-listed stocks from the TAQ database" and does not say which source decides
what is listed; its working-paper version counts stocks in TAQ itself. We decide
membership from CRSP instead, and use TAQ only for each day's minute prices,
for four reasons:

- **Security types.** CRSP classifies every security by share type, security
  type and subtype, which is what lets the universe keep ADRs and closed-end
  funds while dropping ETFs and preferreds. TAQ is a trade tape keyed by
  ticker, and its classification is much less reliable.
- **The $5 screen.** CRSP's `dlyprevprc` is the official previous close. A
  close rebuilt from TAQ would be the last continuous-session trade, because
  our trade filters drop the closing auction print, and that would move the
  screen's cutoff.
- **Identity over time.** A CRSP permno follows one security through ticker
  changes and delistings. TAQ tickers change and get reused by other companies,
  so a ticker-keyed universe can stitch two firms together across 2005-2012.
- **Everything else is keyed to CRSP.** The paper's controls (market cap,
  volume, SIC industry) come from CRSP, and the volume reconciliation in
  `test_validate_panel.py` is only a real check because CRSP is a source
  independent of TAQ.

The cost is twofold. Every stock-day must survive the CRSP-TAQ match below, and
those that do not are lost; the last row of the attrition table reports how many.
And the universe may not be exactly the paper's.

**Matching CRSP to TAQ.** The primary key is the CRSP ticker, which equals TAQ's
`sym_root` for 99.9% of eligible stock-days. WRDS's daily link table is *not*
used as the primary match: it omits whole categories of stock -- every REIT, and
most closed-end funds and ADRs -- and 37% of the widened universe is absent from
it, against the 9% it cost when the universe was common stock only. Dual-class
stocks, where two permnos share one ticker, are dropped rather than guessed at:
1.3% of ticker-days, costing 2.7% of stock-days because each ambiguous ticker
drops both permnos. They are dropped because the link table's share-class suffix
can name a preferred issue -- Constellation Brands resolves to `STZ PRA`, whose
volume is 1% of CRSP's.

**Universe breadth.** The paper says "roughly N = 2,000 NYSE-listed stocks"
and never restricts to common stock. Ordinary US common stock alone gives only
1,394 a day, so we keep common shares of any issuer, ADRs and closed-end funds,
and drop ETFs, preferreds and units. ETFs are left out because they track
baskets of stocks already in the cross-section. Measured over 2005-2012 that
gives 2,015 stocks a day after the $5 screen and 1,962 after the TAQ match,
against the paper's 2,000.

One judgment call sits inside that screen. CRSP codes roughly half of NYSE
closed-end funds, and fifty REITs, as `SB` (shares of beneficial interest)
rather than `NS`, and we keep only `NS` and `AD`. Admitting `SB` would be more
faithful to "keep closed-end funds" as written, but gives 2,266 stocks a day and
overshoots the paper; the narrower screen lands on 2,015. We treat the count the
paper reports as better evidence of its sample than our own reading of which
security types it must have included. The screen is a single dict,
`SECURITY_TYPE_FILTERS`, at the top of `src/build_universe.py`.

**News events (Table VII).** The paper uses Ravenpack news flashes about a
firm's revenues; we use 8-K filings, screened the same way in
`src/build_news_events.py`. Scheduled news is item 2.02 (results of
operations); unscheduled is 1.01, 1.02, 2.01, 2.05, 2.06, 7.01 and 8.01;
other items are not revenue news and are dropped. This revenue screen is loose:
it removes only about 20% of 8-Ks, because 7.01 and 8.01 are catch-alls that
also carry dividends, investor presentations and conference notices, while the
paper's finding is about unscheduled news on *revenues*. So each event also
carries a `narrow` flag (unscheduled with 1.01, 1.02, 2.01, 2.05 or 2.06) and an
`on_cycle` flag (a 2.02 filed 70 to 110 days after the stock's previous one,
i.e. on its quarterly pattern), and Table VII is re-estimated on both subsets.
Calling every 2.02 scheduled is a limitation: an off-cycle 2.02 (a restatement,
a preliminary result) may not be. A filing is stale if its stock (permno) had
another revenue-related 8-K in the previous 5 calendar days (5 x 24 hours) at
any hour, and only filings from 10:04 to 15:59 are kept. What each screen removes is in
`_data/news_event_attrition.parquet`. One caution for reading the results: a
news flash can lag an unscheduled announcement by minutes, which is the paper's
explanation for selections rising before h = 0, while an 8-K often lags the
company's own press release, so with 8-Ks a rise before h = 0 can appear for
scheduled news too.

`src/table_news.py` then counts, for each event, how many of the day's targets
the LASSO uses the event stock to forecast in each minute from h = -30 to 30,
scaled to selections out of 250 forecasts so coefficients read in the paper's
units, and regresses that on event-time buckets (h = 0 omitted) with event fixed
effects, so each event (one filing about one stock: a filing attached to two
share classes is two events) is compared with its own h = 0. Without them the
unbalanced windows (events near the open lose negative h, near the close
positive h) let an event's time of day masquerade as a change in event time.
Standard errors are clustered by year as in the paper, and by day as a
robustness check, since 8 year clusters are too few to trust. Forecasts the
LASSO could not make (NaN, about 3% of rows) leave the denominator. The count at h is for the LASSO's forecasts *of*
minute t + h, matching how `run_lasso_day.py` labels its output, so at h = 0 only
the event stock's returns from before the filing minute can be selected. Minutes
with forecasts but no selection are zeros; minutes with no forecasts (before
10:04, after the close) are left out. The script prints how many events survive
onto the LASSO days before it regresses, and repeats Table VII on the `narrow`
and `on_cycle` subsets. Expect wide confidence intervals: the 96 sampled days
hold about 1,260 events (950 unscheduled), roughly a twentieth of the paper's
sample, and we forecast fewer targets, so our standard errors should be several
times the paper's. That is why `TOLERANCES.md` tests Table VII only for the
paper's qualitative claim.

## Caching

Minute bars are kept in `_data/taq_bars/` as they are pulled, about 4 MB a day
against 45 seconds of WRDS time. Changing the return convention -- the
staleness rule, the bar labelling, simple against log returns -- then re-derives
the panel from cached bars in seconds rather than re-pulling the sample. Pass
`--no-cache` to `run_minute_panel.py` to force a fresh query.

## Validation

`src/test_validate_panel.py` checks the data against CRSP rather than against
our own code. The strongest check is an identity: because our trade filters keep
a strict subset of the consolidated tape, per-stock TAQ volume can never exceed
CRSP's. For IBM on 2005-01-03 the whole tape less corrected trades reconciles to
CRSP's daily volume exactly, 5,301,400 shares. Over all 129,103 stock-days of
the sampled 2005-2012 days the median TAQ/CRSP volume ratio is 0.95, the
shortfall being the auction and irregular-condition volume we remove on purpose;
in 2024 it is 0.76, consistent with auctions taking a larger share of trading.

The identity has caught three bad matches. On 2005-01-03 CRSP's ABV, an AmBev
ADR, closed at $52.50, but the TAQ trades under the same ticker are at $28.33 to
$28.81 on fifteen times CRSP's volume: TAQ's ABV is a different AmBev security.
No panel behind the reported results contains it, and the test names it in
`KNOWN_TICKER_COLLISIONS`, so any other stock above CRSP still fails. Over every
sampled day, PLA on 2010-08-23 and GTN on four 2024 days carry 25 to 2,000 times
CRSP's volume. Both are companies with two share classes under one CRSP ticker,
and the cause is the order of the screens: the liquid class closed below $5, so
the price screen removed it before `build_universe.py` looked for shared tickers,
and the other class then looked unique and was matched to the liquid class's
trades. Neither was a forecast target that day, but both could enter the LASSO
as predictors. Their impact remains unquantified, and
a rebuilt universe should look for shared tickers before the price screen.

`src/test_validate_universe.py` checks that each screen removes about what we
expect from independent facts, with bands written down before the shares were
computed: the universe holds 1,800 to 2,200 stocks a day around the paper's
roughly 2,000, the $5 screen removes 1% to 15% of stock-days, a missing ticker
at most 1% and the TAQ match at most 5%, and no trading day falls below 90% of
the days around it.

`src/validation_exhibits.py` (`doit validation_exhibits`) reports what all of
these checks found, for the report: `table_validation.tex` lists each check, its
test's tolerance and its result, and `figure_volume_reconciliation.png` plots the
TAQ/CRSP volume ratio on every sampled day. The tolerances are imported from the
tests, so the table cannot drift from what they check.

`src/test_validate_edgar_8k.py` does the same for the 8-Ks. EDGAR records each
filing's acceptance time twice, in the submissions API and in the filing's own
header; on a random sample of 100 filings the two must agree to the second for
at least 99%. On the first full pull all 100 agreed.

These tests skip, rather than fail, when the pulled data is absent, which is how
they behave in CI where there are no WRDS credentials.

## The LASSO stage

`src/lasso_engine.py` forecasts one stock's return in minute t+1 from a LASSO fitted on
the previous 30 minutes, with 3 lags of every stock as predictors, in-window
standardization and a 10-fold cross-validated penalty (sklearn `LassoCV`). It also
stores the one-standard-error penalty forecast, the intercept and the coefficients.
`src/run_lasso_day.py` runs it for one trading day (356 forecasts per target stock, 10:04
to 15:59) and writes `forecasts_YYYYMMDD.parquet` and `selected_YYYYMMDD.parquet` to
`_data/lasso/`. The choices the paper leaves open are in `docs_src/lasso_spec.md`.

Ways to run it, from cheapest:

- Trial (minutes): `python src/run_lasso_day.py 2005-04-20 --n-targets 2 --max-minutes 20`.
  Trials write to `_data/lasso_trial/`, so they can never be mistaken for finished days.
- The demo set: `doit lasso_day` covers the first 3 sampled days. `LASSO_DAYS = "all"` in
  `src/settings.py` (a committed constant) covers all 96, about 47 core-hours.
- Cluster: `sbatch cluster/lasso_array.sbatch` is a Slurm job array, one task per day,
  each 30 to 60 minutes. Its inputs and outputs live under `$DATA_DIR`.

**What produced the reported numbers.** Midway job 64482572 (tag `results-v1`, commit
55cd9e2; Python 3.11.9, numpy 2.4.6, pandas 3.1.2, scikit-learn 1.9.1): 96 sampled days,
5 target stocks per day, 356 forecasts each, with the screen `--min-target-returns 200`.
The 192 output files (about 9 MB) were copied back to `_data/lasso/`. New runs default to
the paper's design (every stock can be drawn); we did not have time to rerun the full
sample.

## Results and the gap with the paper

`src/table_oos_fit.py` computes Tables I and II (`doit oos_fit`). Adjusted R-squared in
percent, mean over stock-days, standard error in brackets, over 480 stock-days:

| | Paper | Ours |
|---|---|---|
| LASSO alone | 2.467 | 0.131 (0.052) |
| AR(3) alone | 7.365 | 0.485 (0.089) |
| LASSO adds to AR(3), points | 1.185 | 0.208 (0.071) |
| Market alone | 0.311 | 0.201 (0.037) |
| LASSO adds to Market, points | 2.469 | 0.090 (0.042) |

The direction replicates and the size does not. The LASSO forecast is positively
related to realized returns (mean correlation 0.009 over 480 stock-days, 53% positive)
and adds about 2.9 standard errors of fit over an AR(3) benchmark, but our magnitudes
are 6 to 27 times below the paper's, and even the AR(3) benchmark, which involves no
LASSO, is 15 times lower. Our standard errors imply a per-stock-day standard deviation of
about 1.1 points; the paper's imply about 19, so its averages come from far heavier tails.

The tolerances were committed before any result existed (`docs_src/TOLERANCES.md`: within
three of our own standard errors), so the numeric tests in `src/test_replication.py`
fail. We report that as a finding and did not loosen anything. For how many pass, fail
and are skipped, see the Validation section of the report, `reports/report.pdf`: it is
the one place the counts are kept, because `src/report_numbers.py` reruns the tests on
every build. `doit run_pytest` runs them after the unit tests and validation and
prints one line per failing comparison, but does not stop the pipeline on them: a
failing unit or validation test is a bug, a failing replication test is a finding.
The full results go to `_output/pytest_replication_results.xml`. The estimates
file is not committed, so in CI, which runs plain `pytest`, these tests skip.

Two explanations we ruled out with diagnostics: our target screen (at least 200 returns that
day) keeps 84% of all stocks, so it cannot account for the gap; and treating quiet minutes
as zero returns instead of missing changes the AR(3) fit only from 0.38 to 0.35 percent
(480 sampled stock-days; the paper's 7.365). Still untested: the universe (the paper's
ADRs and closed-end funds), its price definition, and its trade filters, none of which it
specifies. The screen itself uses same-day information, which the paper's design avoids,
so we state it as a departure.

## Update: 2024

To check whether the result persists in recent data, we reran the same design on 12 sampled
days of 2024 (one per month, drawn with the project's seed: 2024-01-05, 02-13, 03-22, 04-19,
05-13, 06-26, 07-26, 08-22, 09-09, 10-25, 11-22 and 12-31), with 5 target stocks a day, the
same screens and the same common-stock universe file as the main run (Midway job 64811391,
run from `main` at commit d3ffa36, with `--min-target-returns 200`). That is 60 stock-days
against 480 for 2005-2012, so only large changes are detectable.

The LASSO's adjusted R-squared is 0.32% (s.e. 0.13) against 0.13% (0.05) in 2005-2012, and
it adds 0.29 points over an AR(3) benchmark (s.e. 0.17) against 0.21 (0.07). No difference
between the periods exceeds two standard errors, so we find no evidence of decay, but also
no power to detect modest decay. The size gap with the paper (1.185 points over AR(3))
remains. Stocks drawn on the same day share market moves, so the true uncertainty is larger
than these stock-day standard errors. We chose 2024 because it is the most recent year with a
full year of data on WRDS.

To reproduce: build the 12 days with `python src/run_minute_panel.py YYYY-MM-DD`, run
`DATA_DIR=<folder> sbatch --array=0-11 cluster/lasso_array.sbatch` on a cluster with that
folder holding `minute_panel/`, then `python src/table_oos_fit.py --data-dir <folder>
--output-dir <out>`.

## Universe used for the reported results

The panels behind the numbers above were built before PR #7 widened the universe, so they
hold common stock only (1,478 stocks on 2005-04-20; 1,249 to 1,275 on the 2024 days). The
screen described under "Universe breadth" above, with ADRs and closed-end funds, is what
a fresh `doit` on `main` now builds (about 1,962 stocks a day), so a rebuilt panel will
differ from the one behind the reported numbers. We did not rerun the 96-day cluster stage.

## Departures from the paper

| Choice | Paper | Ours |
|---|---|---|
| Sample | every trading day 2005-2012 (2,013 days) | 96 randomly drawn days, one per month |
| Targets | 250 stocks a day | 5 stocks a day, with the 200-returns screen in the reported run |
| Universe | about 2,000 NYSE stocks | common stock only in the reported run |
| LASSO software | R `cv.glmnet` | sklearn `LassoCV` |
| Missing returns | not stated | predictors set to 0; target minutes dropped; at least 15 usable minutes |
| Market benchmark | iShares ETF return | equal-weighted mean of the panel |
| Not replicated | | AR(h*), industry, size and value benchmarks, Table I a-bar and b-bar |
| News (Table VII) | Dow Jones news flashes | SEC EDGAR 8-K acceptance times |

## Code layout

| File | Purpose |
|---|---|
| `src/settings.py` | Paths, credentials, and the committed analysis constants |
| `src/pull_crsp_daily.py` | CRSP daily file and the CRSP-TAQ link |
| `src/build_universe.py` | Sample screens and the filter attrition record |
| `src/trading_calendar.py` | NYSE session times and the sampled trading days |
| `src/pull_taq_minute_bars.py` | One day of TAQ trades, aggregated to minute bars in SQL |
| `src/build_minute_panel.py` | Bars to one-minute returns, plus per-day coverage |
| `src/run_minute_panel.py` | Driver: pull, screen, clean and write one day |
| `src/table_staleness_sensitivity.py` | What the stale-price cutoff costs |
| `src/table_panel_summary.py` | Summary and attrition tables |
| `src/figure_coverage.py` | Coverage figure |
| `src/validation_exhibits.py` | Data-validation table and volume reconciliation figure |
| `src/lasso_engine.py` | Rolling LASSO forecast for one stock and one minute |
| `src/run_lasso_day.py` | Driver: one trading day of forecasts, written to `_data/lasso/` |
| `cluster/lasso_array.sbatch` | Slurm job array, one task per day |
| `src/table_oos_fit.py` | Tables I-II: fit of the LASSO against rolling OLS benchmarks |
| `src/paper_values.py` | The paper's published numbers, transcribed (data only) |
| `src/test_replication.py` | Our estimates against the paper; tolerances in `docs_src/TOLERANCES.md` |
| `src/pull_edgar_8k.py` | 8-K timestamps from SEC EDGAR (Table VII) |
| `src/test_*.py` | Unit tests and data validation |

Data cleaning (`pull_*`, `build_*`) is kept separate from analysis
(`table_*`, `figure_*`).

### General Directory Structure

 - The `assets` folder is used for things like hand-drawn figures or other
   pictures that were not generated from code. These things cannot be easily
   recreated if they are deleted.

 - The `_output` folder, on the other hand, contains dataframes and figures that are
   generated from code. The entire folder should be able to be deleted, because
   the code can be run again, which would again generate all of the contents.

 - The `data_manual` is for data that cannot be easily recreated. This data
   should be version controlled. Anything in the `_data` folder or in
   the `_output` folder should be able to be recreated by running the code
   and can safely be deleted.

 - I'm using the `doit` Python module as a task runner. It works like `make` and
   the associated `Makefile`s. To rerun the code, install `doit`
   (https://pydoit.org/) and execute the command `doit` from the repository root. Note that doit is very flexible and can be used to run code
   commands from the command prompt, thus making it suitable for projects that
   use scripts written in multiple different programming languages.

 - I'm using the `.env` file as a container for absolute paths that are private
   to each collaborator in the project. You can also use it for private
   credentials, if needed. It should not be tracked in Git.

### Data and Output Storage

I'll often use a separate folder for storing data. Any data in the data folder
can be deleted and recreated by rerunning the PyDoit command (the pulls are in
the dodo.py file). Any data that cannot be automatically recreated should be
stored in the "data_manual" folder. Because of the risk of manually-created data
getting changed or lost, I prefer to keep it under version control if I can.
Thus, data in the "_data" folder is excluded from Git (see the .gitignore file),
while the "data_manual" folder is tracked by Git.

Output is stored in the "_output" directory. This includes dataframes, charts, and
rendered notebooks. When the output is small enough, I'll keep this under
version control. I like this because I can keep track of how dataframes change as my
analysis progresses, for example.

Of course, the _data directory and _output directory can be kept elsewhere on the
machine. To make this easy, I always include the ability to customize these
locations by defining the path to these directories in environment variables,
which I intend to be defined in the `.env` file, though they can also simply be
defined on the command line or elsewhere. The `settings.py` is responsible for
loading these environment variables and doing some preprocessing on them.
The `settings.py` file is the entry point for all other scripts to these
definitions. That is, all code that references these variables and others are
loaded by importing `config`.

### Naming Conventions

 - **`pull_` vs `load_`**: Files or functions that pull data from an external
 data source are prepended with "pull_", as in "pull_fred.py". Functions that
 load data that has been cached in the "_data" folder are prepended with "load_".
 For example, inside of the `pull_CRSP_Compustat.py` file there is both a
 `pull_compustat` function and a `load_compustat` function. The first pulls from
 the web, whereas the other loads cached data from the "_data" directory.


### Dependencies and Virtual Environments

#### Working with `pip` requirements

This project uses `pip` with a virtual environment. Install requirements with:
```bash
pip install -r requirements.txt
```

To update the requirements file after adding new packages:
```bash
pip freeze > requirements.txt
```

