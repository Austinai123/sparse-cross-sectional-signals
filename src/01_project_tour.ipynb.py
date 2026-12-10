# ---
# jupyter:
#   jupytext:
#     text_representation:
#       extension: .py
#       format_name: percent
#       format_version: '1.3'
#       jupytext_version: 1.18.1
#   kernelspec:
#     display_name: Python 3
#     language: python
#     name: python3
# ---

# %% [markdown]
# # A Tour of the Sparse Signals Replication
#
# This notebook walks through the data and the analysis behind our replication
# of Chinco, Clark-Joseph and Ye (2019), *Sparse Signals in the Cross-Section
# of Returns*. The paper hands the LASSO the entire cross-section of lagged
# one-minute NYSE returns and asks it to forecast each stock's next-minute
# return, with no prior about which stocks should matter. It finds that the
# LASSO improves both forecast fit and trading performance by picking
# predictors that are **unexpected, short-lived and sparse**, and that those
# predictors tend to be stocks with fresh news.
#
# Everything shown here is read from files the pipeline (`doit`) has already
# built; the notebook computes nothing that matters. Each section names the
# module that does the real work, so you can go from a number here to the code
# that produced it.
#
# | Step | What it produces | Module | doit task |
# |---|---|---|---|
# | 1 | Sample universe: eligible NYSE stock-days | `build_universe.py` | `universe` |
# | 2 | One-minute return panel for each sampled day | `build_minute_panel.py` | `minute_panel` |
# | 3 | Rolling LASSO forecasts and selected predictors | `run_lasso_day.py` | `lasso_day` |
# | 4 | Tables I-VI and the selection figures | `table_*.py`, `figures_selection.py` | `oos_fit`, `strategy_exhibits`, ... |
# | 5 | 8-K news events and Table VII | `pull_edgar_8k.py`, `build_news_events.py`, `table_news.py` | `pull:edgar_8k`, `news_events`, `table_news` |
# | 6 | 2024 update window; extension: predictive influence | `exhibits.py`, `influence_persistence.py`, `influence_characteristics.py`, `influence_robustness.py` | `*:update`, `influence_persistence`, `influence_characteristics`, `influence_robustness` |
#
# **A note on scale.** The paper runs 250 target stocks on every trading day
# from 2005 to 2012: 2,013 days x 250 targets x 356 forecasts, about 179
# million cross-validated LASSO fits. We keep the estimator (every stock in the
# minute panel as a candidate predictor, a 30-minute window, 3 lags, 10-fold
# cross-validation, 356 forecasts a day) and shrink the sample: one random
# trading day per month (96 days) and 5 targets per day. Averages should come
# out similar; standard errors are much wider.
#
# **Three departures to keep in mind**, as in the README and the report:
#
# - The minute panels behind the LASSO output hold **common stock only**
#   (about 1,350 stocks a day). They were built before the universe was widened
#   to ADRs and closed-end funds, so they are narrower than the universe in
#   section 1.
# - **5 targets a day** instead of 250.
# - The run behind the reported results drew its targets only from stocks
#   with **at least 200 one-minute returns that day**. That screen uses
#   same-day information the paper's design avoids. The pipeline no longer
#   applies it by default, but the full sample was not rerun without it.

# %%
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from IPython.display import Image

import exhibits
import paper_values as pv
import table_news as tn
import test_replication as rep
from build_news_events import load_news_events
from build_universe import load_attrition, load_universe
from pull_edgar_8k import load_edgar_8k, load_timestamp_check
from settings import PAPER_END_DATE, PAPER_START_DATE, config

DATA_DIR = Path(config("DATA_DIR"))
OUTPUT_DIR = Path(config("OUTPUT_DIR"))
PAPER = (pd.Timestamp(PAPER_START_DATE), pd.Timestamp(PAPER_END_DATE))

# %% [markdown]
# ## 1. The sample universe
#
# The paper uses every NYSE-listed stock priced at $5 or more at the previous
# close. `build_universe.py` applies those screens day by day to the CRSP daily
# file and matches each stock to its TAQ symbol. The result is one row per
# eligible stock-day.

# %%
universe = load_universe()
paper_universe = universe[universe["date"].between(*PAPER)]
paper_universe.head()

# %% [markdown]
# How many stocks pass the screens on a typical day, year by year? The paper
# reports about 2,000 a day; our universe has about 1,960 in 2005-2012. The dip
# in 2009 is the $5 screen biting during the financial crisis. (The minute
# panels the LASSO actually ran on are narrower: common stock only, about
# 1,350 a day. See the note above.)

# %%
per_day = paper_universe.groupby("date")["permno"].size()
per_day.groupby(per_day.index.year).mean().round(0).rename("stocks per day").to_frame()

# %% [markdown]
# Each screen removes some stock-days. `universe_attrition` records how many,
# in the order the screens are applied, so a reader can see what each one did.

# %%
load_attrition()

# %% [markdown]
# ## 2. The minute panel and the LASSO
#
# For each sampled day, `build_minute_panel.py` turns TAQ trades into
# one-minute returns for every stock in the universe: a grid of 390 minutes by
# about 1,350 stocks (common stock only in the panels behind our results).
# `run_lasso_day.py` then picks 5 target stocks at random (in the reported run,
# among stocks with at least 200 returns that day) and, every minute from 10:04
# to 15:59, fits a LASSO of each target's return on the previous 3 minutes of
# returns for *every* stock in the panel, about 4,000 candidate predictors
# fitted on only 30 observations. The LASSO is what makes
# that possible: it sets almost every coefficient to exactly zero.
#
# Here is the output for one sampled day. `forecasts` has one row per target
# and minute; `selected` has one row per predictor the LASSO kept.

# %%
lasso_dir = DATA_DIR / "lasso"
one_day = sorted(lasso_dir.glob("forecasts_2*.parquet"))[0].stem.split("_")[1]
forecasts = pd.read_parquet(lasso_dir / f"forecasts_{one_day}.parquet")
selected = pd.read_parquet(lasso_dir / f"selected_{one_day}.parquet")
forecasts.head()

# %%
selected.head()

# %% [markdown]
# Sparsity in one line: out of thousands of candidates, how many predictors
# does each forecast use? (A forecast that could not be made, because the
# target had too few usable minutes, is left out.)

# %%
forecasts.loc[forecasts["forecast"].notna(), "n_selected"].describe().round(2)

# %% [markdown]
# `figures_selection.py` turns the full run into the paper's three selection
# figures. The penalty the LASSO chooses by cross-validation:

# %%
Image(filename=str(OUTPUT_DIR / "figure_penalty.png"))

# %% [markdown]
# How long a predictor stays selected, in consecutive minutes. Most last only
# a few minutes: the "short-lived" in the paper's title.

# %%
Image(filename=str(OUTPUT_DIR / "figure_duration.png"))

# %% [markdown]
# And how many predictors each forecast uses: a handful, out of thousands.

# %%
Image(filename=str(OUTPUT_DIR / "figure_n_predictors.png"))

# %% [markdown]
# ## 3. The replication scorecard
#
# Every exhibit writes its estimates to one shared file,
# `_output/replication_estimates.csv`, keyed by table, row and column. The
# tolerances were fixed before any LASSO result existed (`docs_src/TOLERANCES.md`):
# a numeric cell passes if it is within 3 of our standard errors of the paper's
# value. The cell list below is the one `test_replication.py` itself checks,
# so this table and the test suite can never disagree.

# %%
estimates = pd.read_csv(OUTPUT_DIR / "replication_estimates.csv")
indexed = estimates.set_index(["table", "row", "column"])

rows = []
for table, row, column, paper in rep._numeric_cells():
    if (table, row, column) not in indexed.index:
        continue
    ours, se = indexed.loc[(table, row, column), ["estimate", "se"]]
    rows.append({"table": table, "row": row, "column": column, "paper": paper,
                 "ours": ours, "se": se,
                 "within 3 SE": abs(ours - paper) <= rep.K_SE * se})
scorecard = pd.DataFrame(rows)
scorecard.round(4)

# %%
scorecard.groupby("table")["within 3 SE"].agg(cells="size", passing="sum")

# %% [markdown]
# We disagree with the paper most on the size of the forecast fit: Tables I
# and II pass 1 of their 15 cells. The direction replicates (the LASSO adds
# fit over every benchmark), but our gains are several times smaller, and even
# the AR(3) benchmark, which involves no LASSO, fits far worse than the paper's.
#
# The trading results fail too. After trading costs our forecast-implied
# strategies lose money. The LASSO strategy trades about 12.8% of its targets
# each minute against the paper's 3.45%, nearly four times as often; the AR(3)
# strategy trades about 12.8% against 7.1%, nearly twice as often. Our spreads
# are Roll (1984) estimates from trades rather than the paper's TAQ quotes, and
# are measured a sampled month earlier, so trading costs are the least
# comparable part.

# %% [markdown]
# ## 4. What gets selected around news (Table VII)
#
# The paper's last result is that the LASSO selects a stock more often in the
# minutes *before* unscheduled news about it. The paper times news with Dow
# Jones news flashes, which we do not have; we use 8-K filings, which the SEC
# timestamps to the second.
#
# `pull_edgar_8k.py` pulls every 8-K for the sample's stocks from EDGAR. EDGAR
# records each filing's acceptance time twice, in its API and in the filing's
# own header, and a random sample of 100 filings is checked against each other:

# %%
check = load_timestamp_check()
check["diff_hours"].value_counts().rename("filings").to_frame()

# %% [markdown]
# Companies increasingly file outside trading hours, which is why in-session
# news is plentiful for the paper's period and scarce for a recent year:

# %%
filings = load_edgar_8k()
clock = filings["accepted_et"].dt.strftime("%H:%M")
in_session = (clock >= "10:04") & (clock <= "15:59")
in_session.groupby(filings["filing_date"].dt.year).mean().rename("share 10:04-15:59").to_frame().round(3)

# %% [markdown]
# `build_news_events.py` applies the paper's Section 5.1 screens, in the
# paper's order: revenue-related items, novelty (no other such 8-K for the
# stock in the previous 5 days, at any hour), the stock is in the universe that
# day, and the filing lands between 10:04 and 15:59. Item 2.02 (results of
# operations) counts as scheduled news; 1.01, 1.02, 2.01, 2.05, 2.06, 7.01 and
# 8.01 as unscheduled.

# %%
pd.read_parquet(DATA_DIR / "news_event_attrition.parquet")

# %%
events = load_news_events()
paper_events = events[events["date"].between(*PAPER)]
paper_events.groupby([paper_events["date"].dt.year, "kind"]).size().unstack()

# %% [markdown]
# `table_news.py` then counts, for each event on a LASSO day, how many of the
# day's targets use the event stock as a predictor in each minute from 30
# before to 30 after the filing, scaled to "out of 250 forecasts" so the
# numbers read in the paper's units. The raw event-time averages:

# %%
panel = pd.read_parquet(DATA_DIR / "news_selection_panel.parquet")
by_h = panel.groupby(["kind", "h"])["y"].mean().unstack("kind")

fig, ax = plt.subplots(figsize=(8, 4))
for kind in by_h.columns:
    ax.plot(by_h.index, by_h[kind], marker=".", label=kind.capitalize())
ax.axvline(0, color="grey", linewidth=0.8, linestyle="--")
ax.set_xlabel("Minutes relative to the 8-K filing (h)")
ax.set_ylabel("Selections per minute, out of 250 forecasts")
ax.set_title("How often the LASSO selects a stock around its 8-K news")
ax.legend()
fig.tight_layout()
fig.savefig(OUTPUT_DIR / "figure_news_event_time.png", dpi=150)
exhibits.write_chart_html(OUTPUT_DIR / "figure_news_event_time.png")
plt.show()

# %% [markdown]
# Raw averages mix events from different times of day, so Table VII in
# `table_news.py` compares each event only with its own minute of the filing
# (event fixed effects). Here is the whole table, every event-time bucket for
# every group of news, computed by the same `estimate_all` function from the
# same saved panel, so it matches `table_news.tex` in the report. Standard
# errors are clustered by year, as in the paper, and by day, since 8 year
# clusters are too few to trust. The paper's values are alongside.

# %%
results = tn.estimate_all(panel)
rows = []
for (group, spec), (coefs, info) in results.items():
    title, paper_kind = tn.GROUPS[group]
    for bucket, (coef, se) in coefs.items():
        paper_coef, paper_se = tn.PAPER[(paper_kind, spec)][bucket]
        rows.append({"news": title, "spec": spec, "bucket": bucket, "ours": coef,
                     "se (year)": se, "se (day)": info["se_day"][bucket],
                     "paper": paper_coef, "paper se": paper_se, "events": info["n_events"]})
table7 = pd.DataFrame(rows)
fine = table7[table7["spec"] == "fine"]
fine.round(3)

# %% [markdown]
# The paper's claim is a rise in selections before *unscheduled* news and
# none before scheduled news, so the table should be read as a whole rather
# than cell by cell. For each group: how many buckets have the paper's sign,
# and the largest coefficient relative to its day-clustered standard error.

# %%
(fine.assign(same_sign=np.sign(fine["ours"]) == np.sign(fine["paper"]),
             abs_t=(fine["ours"] / fine["se (day)"]).abs())
 .groupby("news", sort=False)
 .agg(buckets=("bucket", "size"), same_sign_as_paper=("same_sign", "sum"),
      largest_abs_t=("abs_t", "max"))
 .round(2))

# %% [markdown]
# Three cautions for reading this. Our 96 days hold about 1,260 events, roughly
# a twentieth of the paper's sample, with 5 targets a day instead of 250, so our
# standard errors are several times the paper's. With this many coefficients,
# one or two about two standard errors from zero is what chance alone produces.
# And an 8-K is timestamped to the second but often follows the company's own
# press release, so the filing minute can lag the news, which would produce a
# rise before scheduled filings, unlike a journalist's news flash.

# %% [markdown]
# ## 5. The 2024 update and the extension
#
# **The 2024 update.** Every exhibit can be rerun on a 2024 update window
# (`--window update`), kept strictly apart from the paper's 2005-2012 sample:
# separate output files, and estimate keys suffixed `_update_window`, so a
# 2024 number can never be scored against the paper.

# %%
estimates[estimates["row"].str.endswith("_update_window")].head(10)

# %% [markdown]
# **The extension.** `influence_persistence.py` asks whether the same stocks
# keep turning up as predictors from one sampled month to the next, against a
# shuffled benchmark in which they could not.

# %%
pd.read_csv(OUTPUT_DIR / "influence_persistence" / "summary.csv")

# %%
Image(filename=str(OUTPUT_DIR / "influence_persistence" / "persistence.png"))

# %% [markdown]
# `influence_characteristics.py` asks what explains influence. Each sampled
# month, it regresses the cross-section of influence ranks on within-day ranks
# of market capitalization, volume, volatility and spread (model `current`),
# and asks whether this month's influence predicts next month's, with and
# without those characteristics (`next_adjusted`, `next_unadjusted`). The
# coefficients are averaged across months, with standard errors from their
# month-to-month variation.

# %%
characteristics = pd.read_csv(OUTPUT_DIR / "influence_characteristics" / "regression_summary.csv")
characteristics[characteristics["term"] != "intercept"].round(3)

# %% [markdown]
# `influence_robustness.py` runs two checks. First, how concentrated would
# influence look from sampling noise alone, if every predictor had the same
# selection rate? Selections within a block of minutes are treated as
# dependent, and the block lengths include the effective run length of a
# predictor.

# %%
pd.read_csv(OUTPUT_DIR / "influence_robustness" / "run_lengths.csv").round(2)

# %%
pd.read_csv(OUTPUT_DIR / "influence_robustness" / "concentration_benchmark.csv").round(3)

# %% [markdown]
# Second, a stock that trades in more minutes is available as a predictor more
# often. The regressions are rerun with the rank of its return coverage as a
# control; the influence and coverage terms are shown here, the full table is
# on the *Influence regressions with a return-coverage control* page.

# %%
robust = pd.read_csv(OUTPUT_DIR / "influence_robustness" / "regression_summary.csv")
robust[robust["term"].isin(["influence_rank", "return_coverage_rank"])].round(3)

# %% [markdown]
# ## Where to go from here
#
# Every dataframe and chart above is registered in `chartbook.toml`, with its
# sources, so each one has its own page on this site tracing it back to the raw
# WRDS and EDGAR pulls. The README covers how to rebuild everything with
# `doit`, and `docs_src/TOLERANCES.md` records the replication rules this
# scorecard applies.
