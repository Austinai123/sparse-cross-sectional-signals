"""
Figures 5-7 of Chinco, Clark-Joseph and Ye (2019): what the LASSO selects.

Three figures, all arguing that the LASSO's predictors are *sparse* and
*short-lived* rather than the steady firm characteristics the asset-pricing
literature studies:

  Figure 5 (p. 35)  The cross-validated penalty lambda_n, monthly mean and
                    95% band. Sample average 2.5% per month: the LASSO
                    ignores any predictor weaker than that.
  Figure 6 (p. 36)  Survival curve of predictor *duration* on a log y-axis.
                    Fewer than 5% of predictors last beyond 14.2 consecutive
                    minutes, fewer than 1% beyond 25.2.
  Figure 7 (p. 38)  The number of predictors S_n per forecast, monthly mean
                    and 95% band. Sample average 12.7 out of about 6,000.

Figure numbering
----------------
The two circulating versions number these differently, and neither is wrong.
The NBER working paper in `reports/` has them as Figures **5, 6 and 7**, which
is what this module and `paper_values.FIGURES` use. The published Journal of
Finance version and the course PDF, which `docs_src/TOLERANCES.md` follows,
have the same three figures as **4, 5 and 6**. Both numbers are given here so
nobody has to guess which document a reference points at.

Duration (p. 35-36)
-------------------
The paper defines it by example: if stock n' is a predictor for n at 10:04
but not at 10:05, that is a duration of 1 minute; if it is used from 10:04 up
to but not including 10:14, that is 10 minutes. So a duration is the length
of a run of *consecutive* minutes in which the same (target, predictor) pair
appears. One pair can have several runs in a day, and each counts separately.
All three lags collapse to one appearance, as in Table VI.

The paper then says it repeats "this same calculation for each of the LASSO's
remaining 355 forecasts", and that sentence is ambiguous:

  run-once           each uninterrupted run contributes one number, its
                     length. A pair held 10:04-10:13 and again at 10:20
                     gives [10, 1]. This is what `predictor_durations`
                     computes and what this module plots.
  forward-from-each  the duration is measured again from every forecast
                     minute, so a 10-minute run contributes 10, 9, ..., 1.
                     Each run enters once per minute rather than once, so
                     long runs dominate the sample. `forward_durations`
                     computes it and `main` records its quantiles alongside.
                     The direction is not universal -- with every run the
                     same length the forward mean is lower -- which is why
                     both readings are reported rather than one declared
                     more generous.

The choice is not what separates us from the paper. On our sample p95 is 5
minutes run-once and 6 forward, against the paper's 14.2, so the gap survives
both readings and something else explains it.

The units of lambda
-------------------
This is the one number here the paper does not let us reproduce mechanically.
`lasso_engine.forecast_one` standardises predictors inside each window, so
sklearn's `alpha` is a threshold on the coefficient of a one-standard-
deviation predictor move, in units of **return per minute**. The paper
reports lambda in **percent per month** and never says how it converted.

We multiply by the number of trading minutes in a month and by 100, i.e. we
read "2.5% per month" as the return a predictor at the threshold would
generate if it fired every minute for a month. `MINUTES_PER_MONTH` is
390 x 21 = 8,190, and `--minutes-per-month` changes it. Because the
conversion is a guess, Figure 5's level is **not** a replication test: a
different reading rescales the whole series. The shape over time, and the
fact that lambda is far above the strength of known weekly and monthly
predictors, are what the figure is for.

One alternative reading worth recording: `glmnet`, which the paper is most
likely to have used, standardises `y` internally when building its lambda
path, so the paper's lambda may be relative to each target's return standard
deviation rather than in raw return units. That does not reconcile the levels
either. Our raw conversion averages 332%/month against the paper's 2.5 (133x
too high); rescaling by the per-target-day return standard deviation gives
0.50%/month (5x too low). The paper's units therefore remain unexplained,
and the disclaimer above stands on its own rather than pending a fix.

Outputs: `_output/figure_penalty.png`, `figure_duration.png`,
`figure_n_predictors.png`, and the headline numbers merged into
`replication_estimates.csv`.
"""

import argparse
import textwrap
from pathlib import Path

import matplotlib
import matplotlib.dates
import matplotlib.ticker
import numpy as np
import pandas as pd

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402  (must follow the Agg backend)

import exhibits  # noqa: E402
import paper_values as pv  # noqa: E402

MINUTES_PER_MONTH = 390 * 21
DURATION_QUANTILES = {"p80": 0.80, "p95": 0.95, "p99": 0.99}

# One series per figure, so there is no categorical palette here and nothing
# for a colourblind-safety check to compare: the line is ink, the band is a
# light grey of the same hue, and the paper's own figures are monochrome.
# Grid and axes are deliberately recessive so the data is the darkest thing
# on the page.
INK = "#1a1a1a"
BAND = "#c9c9c9"
REFERENCE = "#8a8a8a"
GRID = "#e4e4e4"


def _style(ax):
    """Hairline, recessive chrome: the data should be the darkest ink."""
    ax.grid(True, color=GRID, linewidth=0.6, zorder=0)
    ax.set_axisbelow(True)
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    for side in ("left", "bottom"):
        ax.spines[side].set_color(REFERENCE)
        ax.spines[side].set_linewidth(0.8)
    ax.tick_params(colors=INK, labelsize=9, length=3, width=0.8)


def monthly_mean_ci(frame, column, date_column="date", z=1.96):
    """Monthly mean of `column` and its 95% band, clustered by trading day.

    Returns a DataFrame indexed by month start with `mean`, `low`, `high`,
    `n` (forecasts) and `n_days` (day clusters).

    The band is the standard error of the monthly mean computed *across the
    days in that month*, not across the individual forecasts. Minutes within a
    day are not independent draws -- consecutive estimation windows overlap by
    all but one minute, and all of a day's forecasts share the same market --
    so an iid band is far too narrow. Our sampling makes this stark: one day
    per month, so most months contain a single day cluster and honestly have
    no band at all. That is the correct answer rather than a defect; a band
    drawn from hundreds of correlated minutes inside one day would assert a
    precision the design cannot deliver.
    """
    data = frame[[date_column, column]].dropna()
    if data.empty:
        return pd.DataFrame(columns=["mean", "low", "high", "n", "n_days"])
    # Months with no data are kept as NaN rows rather than omitted. Without
    # them matplotlib joins the last month before a gap to the first month
    # after it with a straight line, which draws a trend through years we have
    # no observations for -- our sample skips 2013-2023 entirely.
    day = pd.to_datetime(data[date_column])
    month = day.dt.to_period("M").dt.to_timestamp()
    grouped = data.groupby(month)[column]
    out = pd.DataFrame({"mean": grouped.mean(), "n": grouped.size()})

    per_day = data.assign(_month=month, _day=day).groupby(["_month", "_day"])[column].mean()
    day_stats = per_day.groupby(level="_month").agg(["std", "size"])
    out["n_days"] = day_stats["size"].reindex(out.index).fillna(0).astype(int)
    se = (day_stats["std"] / np.sqrt(day_stats["size"])).reindex(out.index)
    out["low"] = out["mean"] - z * se
    out["high"] = out["mean"] + z * se
    out.loc[out["n_days"] < 2, ["low", "high"]] = np.nan
    full = pd.date_range(out.index.min(), out.index.max(), freq="MS")
    out = out.reindex(full)
    out["n"] = out["n"].fillna(0).astype(int)
    out["n_days"] = out["n_days"].fillna(0).astype(int)
    return out[["mean", "low", "high", "n", "n_days"]]


def predictor_durations(selected, freq_minutes=1):
    """Lengths, in minutes, of every run of consecutive selection.

    Parameters
    ----------
    selected : pandas.DataFrame
        `date`, `symbol` (the target), `predictor`, `minute`. Lags are
        ignored: a predictor used at any lag in a minute counts once.

    Returns
    -------
    numpy.ndarray
        One entry per run. A pair selected in a single isolated minute
        contributes a 1, matching the paper's own worked example.

    Notes
    -----
    Runs are cut off at the edges of the trading day -- the first forecast
    minute (10:04) and the last (15:59) -- and at any minute whose forecast
    failed, since a failed minute contributes no selections and therefore
    breaks the run. A pair genuinely selected across such a boundary is
    recorded as two shorter runs. The paper has the same edge effect.

    See `forward_durations` for the other reading of the paper's definition.
    """
    if selected.empty:
        return np.array([], dtype="int64")
    return predictor_runs(selected, freq_minutes=freq_minutes)["length"].to_numpy()


def predictor_runs(selected, freq_minutes=1):
    """Every run of consecutive selection, with the day it belongs to.

    Same construction as `predictor_durations`, but keeps the `date`, `symbol`
    and `predictor` of each run so runs can be counted and so a bootstrap can
    resample whole days. Returns a DataFrame with those three columns plus
    `length` in minutes.
    """
    empty = pd.DataFrame(columns=["date", "symbol", "predictor", "length"])
    if selected.empty:
        return empty
    pairs = (selected[["date", "symbol", "predictor", "minute"]]
             .drop_duplicates()
             .sort_values(["date", "symbol", "predictor", "minute"]))
    minute = pd.to_datetime(pairs["minute"])
    step = minute.diff().dt.total_seconds() / 60.0
    same_pair = (pairs[["date", "symbol", "predictor"]]
                 == pairs[["date", "symbol", "predictor"]].shift())
    # A run continues only within one pair and across exactly one minute.
    continues = same_pair.all(axis=1) & np.isclose(step, freq_minutes)
    run_id = (~continues).cumsum()
    runs = (pairs.assign(_run=run_id.to_numpy())
            .groupby("_run")
            .agg(date=("date", "first"), symbol=("symbol", "first"),
                 predictor=("predictor", "first"), length=("minute", "size"))
            .reset_index(drop=True))
    return runs


def forward_durations(runs):
    """The same runs measured forward from every forecast minute.

    The paper defines duration by example (10:04 to 10:14 is 10 minutes) and
    then says it repeats "this same calculation for each of the LASSO's
    remaining 355 forecasts". That sentence admits two readings:

      run-once          each uninterrupted run contributes one number, its
                        length. `predictor_durations` does this.
      forward-from-each a run of length L is measured again from each of its
                        minutes, contributing L, L-1, ..., 1.

    Under the second, each run enters once per minute instead of once, so long
    runs dominate. Which way that moves a given statistic depends on the run
    distribution: on our right-skewed sample the mean rises from 1.74 to 2.10
    and p95 from 5 to 6, but a degenerate distribution with every run the same
    length moves the mean the other way.

    Neither reading reproduces the paper's level: p95 is 5 minutes run-once and
    6 forward, against the paper's 14.2. The choice is not what explains the
    gap, which is why both are reported.
    """
    runs = np.asarray(runs, dtype="int64")
    runs = runs[runs > 0]
    if len(runs) == 0:
        return np.array([], dtype="int64")
    return np.concatenate([np.arange(length, 0, -1) for length in runs])


def survival_curve(durations, max_minutes=None):
    """Pr(duration >= x) for x = 1, 2, ... — the curve Figure 6 plots.

    Returns (x, probability). The paper reads quantiles off this curve: the
    95th percentile is the largest x with Pr(duration >= x) >= 5%.
    """
    durations = np.asarray(durations, dtype="float64")
    durations = durations[np.isfinite(durations)]
    if len(durations) == 0:
        return np.array([]), np.array([])
    top = int(max_minutes or durations.max())
    x = np.arange(1, top + 1)
    probability = np.array([(durations >= value).mean() for value in x])
    return x, probability


def survival_ci(runs, max_minutes=None, draws=400, z=0.95, seed=0):
    """Bootstrap band for the survival curve, resampling whole trading days.

    The paper's Figure 6 prints a 95% confidence interval and ours did not, so
    this supplies one. Runs are *not* independent: all of a day's runs share
    one market, and runs for the same target overlap in time, so resampling
    individual runs would produce a band far too tight. Days are the unit
    resampled instead.

    With one sampled day per month the band is wide, which is the honest
    answer at this sample size rather than a defect of the estimator.

    Parameters
    ----------
    runs : pandas.DataFrame
        From `predictor_runs`: needs `date` and `length`.

    Returns
    -------
    (x, low, high), or three empty arrays when there is nothing to resample.
    """
    if len(runs) == 0:
        empty = np.array([])
        return empty, empty, empty
    lengths = runs["length"].to_numpy(dtype="float64")
    top = int(max_minutes or lengths.max())
    x = np.arange(1, top + 1)
    days = runs["date"].to_numpy()
    unique_days = np.unique(days)
    if len(unique_days) < 2:
        nan = np.full(len(x), np.nan)
        return x, nan, nan
    by_day = {day: lengths[days == day] for day in unique_days}

    rng = np.random.default_rng(seed)
    curves = np.empty((draws, len(x)), dtype="float64")
    for draw in range(draws):
        picked = rng.choice(unique_days, size=len(unique_days), replace=True)
        sample = np.concatenate([by_day[day] for day in picked])
        curves[draw] = [(sample >= value).mean() for value in x]
    tail = (1.0 - z) / 2.0
    return (x,
            np.quantile(curves, tail, axis=0),
            np.quantile(curves, 1.0 - tail, axis=0))


def duration_quantiles(durations, quantiles=DURATION_QUANTILES):
    """Duration quantiles in minutes, e.g. p95 = 'fewer than 5% last longer'."""
    durations = np.asarray(durations, dtype="float64")
    durations = durations[np.isfinite(durations)]
    if len(durations) == 0:
        return {name: np.nan for name in quantiles}
    return {name: float(np.quantile(durations, q)) for name, q in quantiles.items()}


def lambda_pct_per_month(alpha, minutes_per_month=MINUTES_PER_MONTH):
    """Convert a per-minute LASSO penalty to the paper's percent-per-month.

    See the module docstring: the conversion is our reading, not the paper's,
    so the resulting level is reported but not tested.
    """
    return np.asarray(alpha, dtype="float64") * minutes_per_month * 100.0


# ------------------------------------------------------------------ figures

def _note(figure, text):
    """Print a sample-size footnote under a figure.

    The reviewers asked for the counts behind each figure to be stated rather
    than left to the reader; a PNG has no caption, so the figure carries it.
    """
    if not text:
        return
    # Wrap by hand: figure.text does not, and an unwrapped note runs straight
    # off the right edge of the canvas where nobody will ever read it.
    wrapped = textwrap.fill(text, width=118)
    figure.text(0.01, 0.01, wrapped, fontsize=7, color=INK, va="bottom", ha="left")
    figure.subplots_adjust(bottom=0.12 + 0.055 * wrapped.count(chr(10)))


def plot_monthly(series, ylabel, reference, reference_label, path, title, note=""):
    """A monthly mean with its 95% band and the sample-average reference line."""
    figure, ax = plt.subplots(figsize=(7.2, 2.8))
    _style(ax)
    if not series.empty:
        ax.fill_between(series.index, series["low"], series["high"],
                        color=BAND, linewidth=0, zorder=2)
        # A marker, not just a line: over a short or sparsely sampled window a
        # month can be the only point, and a bare line draws nothing at all.
        ax.plot(series.index, series["mean"], color=INK, linewidth=1.6,
                marker="o" if len(series) <= 24 else None, markersize=3.5,
                zorder=3)
        if len(series) == 1:
            # Matplotlib pads a single date out to several years; keep the
            # axis close to the month we actually have.
            only = series.index[0]
            ax.set_xlim(only - pd.Timedelta(20, "D"), only + pd.Timedelta(20, "D"))
        mean = series["mean"].mean()
        ax.axhline(mean, color=INK, linestyle=":", linewidth=1.2, zorder=4)
        ax.annotate(f"our mean {mean:.2f}",
                    xy=(series.index[-1], mean), xytext=(-4, 5),
                    textcoords="offset points", ha="right", fontsize=8, color=INK)
    if reference is not None:
        ax.axhline(reference, color=REFERENCE, linestyle="--", linewidth=1.2, zorder=4)
        ax.annotate(reference_label, xy=(ax.get_xlim()[0], reference),
                    xytext=(4, 5), textcoords="offset points",
                    ha="left", fontsize=8, color=REFERENCE)
    # Dates need a locator that thins itself, or a short sample prints a tick
    # every few days and the labels run into each other.
    locator = matplotlib.dates.AutoDateLocator(minticks=3, maxticks=8)
    ax.xaxis.set_major_locator(locator)
    ax.xaxis.set_major_formatter(matplotlib.dates.ConciseDateFormatter(locator))
    ax.set_ylabel(ylabel, fontsize=9, color=INK)
    ax.set_title(title, fontsize=10, color=INK, loc="left", pad=14)
    figure.tight_layout()
    _note(figure, note)
    figure.savefig(path, dpi=200)
    plt.close(figure)
    exhibits.write_chart_html(path)


def plot_duration(durations, path, runs=None, note=""):
    """Figure 6: the survival curve, log y-axis, with the paper's tick marks.

    Pass `runs` (from `predictor_runs`) to draw the 95% bootstrap band the
    paper's figure has, resampled by trading day.
    """
    x, probability = survival_curve(durations)
    figure, ax = plt.subplots(figsize=(7.2, 3.0))
    _style(ax)
    if len(x):
        positive = probability > 0
        if runs is not None and len(runs):
            bx, low, high = survival_ci(runs, max_minutes=x.max())
            drawable = np.isfinite(low) & np.isfinite(high) & (high > 0)
            if drawable.any():
                ax.fill_between(bx[drawable],
                                np.clip(low[drawable], 1e-6, None),
                                high[drawable],
                                color=INK, alpha=0.15, linewidth=0, zorder=1)
        ax.plot(x[positive], probability[positive], color=INK, linewidth=1.6, zorder=3)
        ax.set_yscale("log")
        ax.set_yticks([0.01, 0.05, 0.20])
        ax.set_yticklabels(["1%", "5%", "20%"])
        ax.xaxis.set_major_locator(
            matplotlib.ticker.MaxNLocator(integer=True))  # durations are whole minutes
        ours = duration_quantiles(durations)
        # Stack the annotations on separate rows. p95 and p99 coincide
        # whenever the sample is small, and overlaid text is unreadable.
        for row, (name, label) in enumerate((("p95", "5%"), ("p99", "1%"))):
            value = ours[name]
            if np.isfinite(value):
                ax.axvline(value, color=REFERENCE, linestyle=":", linewidth=1.0,
                           zorder=2)
                ax.annotate(f"{label} last > {value:.1f} min",
                            xy=(value, ax.get_ylim()[1]),
                            xytext=(4, -12 - 12 * row),
                            textcoords="offset points", fontsize=8,
                            color=REFERENCE,
                            ha="right" if value >= 0.9 * x.max() else "left")
    ax.set_xlabel("x, consecutive minutes", fontsize=9, color=INK)
    ax.set_ylabel(r"Pr(duration $\geq$ x)", fontsize=9, color=INK)
    ax.set_title("Predictor duration", fontsize=10, color=INK,
                 loc="left", pad=8)
    figure.tight_layout()
    _note(figure, note)
    figure.savefig(path, dpi=200)
    plt.close(figure)
    exhibits.write_chart_html(path)


def clustered_mean_se(values, clusters):
    """Mean of `values` and the standard error of that mean, clustered.

    A target's forecasts in neighbouring minutes are strongly dependent: the
    estimation windows overlap by all but one minute, so treating each minute
    as an independent draw understates the standard error badly. On our own
    sample the iid standard error of the mean number of selected predictors is
    0.026 against 0.084 clustered by day, and for lambda it is 0.90 against
    17.8 -- a factor of three and of twenty.

    The estimator is the simple one that fits a mean: average within each
    cluster, then take the standard error across cluster means. It assumes the
    clusters are independent and roughly balanced, which days are here.
    """
    values = pd.Series(np.asarray(values, dtype="float64"))
    clusters = pd.Series(np.asarray(clusters)).reset_index(drop=True)
    ok = values.notna().to_numpy()
    values, clusters = values[ok], clusters[ok]
    if len(values) == 0:
        return np.nan, np.nan
    by_cluster = values.groupby(clusters.to_numpy()).mean()
    if len(by_cluster) < 2:
        return float(values.mean()), np.nan
    return (float(values.mean()),
            float(by_cluster.std(ddof=1) / np.sqrt(len(by_cluster))))


def summarize(lambda_values, n_selected, durations, clusters=None,
              duration_clusters=None):
    """Headline numbers for the three figures, as estimate rows.

    Keys line up with `paper_values.FIGURES`. Figure 5's level depends on our
    units guess, so its row is reported for comparison but is not a tolerance
    test.

    Pass `clusters` (one label per forecast, normally the trading day) and
    `duration_clusters` (one label per run) to get clustered standard errors.
    Without them the errors are iid across minutes, which reads far too tight
    for overlapping estimation windows; `clustered_mean_se` gives the numbers.
    """
    rows = []

    def mean_and_se(values, cluster_labels=None):
        """Mean and its standard error, clustered when `cluster_labels` is
        given. Non-finite values are dropped; the standard error is NaN for one value."""
        if cluster_labels is not None:
            return clustered_mean_se(values, cluster_labels)
        values = np.asarray(values, dtype="float64")
        values = values[np.isfinite(values)]
        if len(values) == 0:
            return np.nan, np.nan
        if len(values) == 1:
            return float(values[0]), np.nan
        return float(values.mean()), float(values.std(ddof=1) / np.sqrt(len(values)))

    estimate, se = mean_and_se(lambda_values, clusters)
    rows.append(("Fig5", "lambda_pct_per_month", "mean", estimate, se))
    estimate, se = mean_and_se(n_selected, clusters)
    rows.append(("Fig7", "n_predictors_selected", "mean", estimate, se))
    for name, value in duration_quantiles(durations).items():
        rows.append(("Fig6", "duration_minutes", name, value, np.nan))
    rows.append(("Fig6", "duration_minutes", "mean",
                 *mean_and_se(durations, duration_clusters)))
    return rows


PAPER_END = pd.Timestamp("2012-12-31")   # settings.PAPER_END_DATE; see render_window


def render_window(forecasts, runs, output_dir, suffix, minutes_per_month,
                  is_paper):
    """Write the three figures for one sample window and return its estimate rows.

    Called twice: once for the paper's 2005-2012 sample and once for the 2024
    update window, each to its own files. They are deliberately not pooled.
    The paper's Figures 5-7 are claims about 2005-2012, and our two windows sit
    at different levels -- mean predictors 8.92 against 10.99 -- so a pooled
    mean describes neither sample and drags the number we compare against
    `paper_values.FIGURES` toward the paper for a reason unrelated to the
    paper. Only `is_paper=True` rows carry the bare keys a tolerance test
    looks up; the update window's rows are suffixed so they can never be
    mistaken for a replication result.

    The update window is 12 days against 96, so its figures are thin: twelve
    monthly points, each a single day cluster, hence no confidence bands. That
    is honest rather than broken.
    """
    if not len(forecasts):
        return []
    durations = runs["length"].to_numpy() if len(runs) else np.array([], dtype="int64")
    target_days = int(forecasts.groupby("date")["symbol"].nunique().sum())
    n_days = int(forecasts["date"].nunique())
    zero_share = 100.0 * float((forecasts["n_selected"] == 0).mean())
    window = ("the paper's 2005-2012 sample" if is_paper
              else f"the update window after {PAPER_END.date()}")
    sample_note = (f"{len(forecasts):,} forecasts over {target_days:,} target-days "
                   f"and {n_days} sampled days (one per month) from {window}. "
                   "Bands are 95% and are clustered by trading day, so a month "
                   "with one day has none.")
    out_of_sample = ("" if is_paper else
                     " The paper makes no claim about this period; its reference "
                     "line is drawn for orientation only, not as a target.")

    plot_monthly(
        monthly_mean_ci(forecasts, "lambda_pct"),
        "$\\lambda_n$  [% per month]\n$=\\alpha \\times 8{,}190 \\times 100$",
        pv.FIGURES["penalty_lambda_pct_per_month_mean"],
        f"paper {pv.FIGURES['penalty_lambda_pct_per_month_mean']}",
        output_dir / f"figure_penalty{suffix}.png",
        "The LASSO's penalty parameter"
        + ("" if is_paper else " (update window)"),
        note=(sample_note + " The level depends on our unit conversion "
              f"(alpha x {minutes_per_month:,} minutes per month x 100) and is "
              "NOT a replication test; only the shape is comparable."
              + out_of_sample))
    plot_monthly(
        monthly_mean_ci(forecasts, "n_selected"),
        r"$S_{n,\lambda}$  [# per minute]",
        pv.FIGURES["n_predictors_selected_mean"],
        f"paper {pv.FIGURES['n_predictors_selected_mean']}",
        output_dir / f"figure_n_predictors{suffix}.png",
        "Predictor sparsity" + ("" if is_paper else " (update window)"),
        note=(sample_note + f" {zero_share:.1f}% of these forecasts selected no "
              "predictor at all, so the forecast is the window mean; forecasts "
              "that failed outright are excluded, not counted as zeros."
              + out_of_sample))
    if len(durations):
        plot_duration(
            durations, output_dir / f"figure_duration{suffix}.png", runs=runs,
            note=(f"{len(runs):,} uninterrupted (target, predictor) runs over "
                  f"{n_days} sampled days from {window}. A run is counted once, "
                  "not once per forecast minute; see the module docstring for the "
                  "paper's ambiguity and for the forward-measured quantiles. Runs "
                  "are cut at 10:04, at 15:59 and at any failed-forecast minute, "
                  "as in the paper. Band is a 95% bootstrap resampling whole days."
                  + out_of_sample))

    rows = summarize(forecasts["lambda_pct"], forecasts["n_selected"], durations,
                     clusters=forecasts["date"],
                     duration_clusters=(runs["date"].to_numpy() if len(runs) else None))
    for name, value in duration_quantiles(forward_durations(durations)).items():
        rows.append(("Fig6", "duration_minutes_forward", name, value, np.nan))
    if not is_paper:
        rows = [(table, f"{row}_update_window", column, estimate, se)
                for table, row, column, estimate, se in rows]
    return rows


def print_headline(ours, forecasts, runs, suffix, label):
    """Print one window's headline numbers beside the paper's.

    `suffix` selects that window's estimate keys, which is why this is
    parameterised rather than inlined: the paper-window keys are absent
    entirely from a run that covers only the update window.
    """
    print(f"{len(forecasts):,} forecasts and {len(runs):,} predictor spells "
          f"in the {label} ({forecasts['date'].nunique()} days)")
    lam = ours.get((f"lambda_pct_per_month{suffix}", "mean"))
    if lam is not None:
        print(f"  lambda {lam:.3f}%/month "
              f"(paper {pv.FIGURES['penalty_lambda_pct_per_month_mean']}; "
              "our unit conversion, not a test)")
    selected = ours.get((f"n_predictors_selected{suffix}", "mean"))
    if selected is not None:
        print(f"  predictors {selected:.2f} "
              f"(paper {pv.FIGURES['n_predictors_selected_mean']})")
    for name in ("p80", "p95", "p99"):
        key = f"duration_minutes_{name}"
        value = ours.get((f"duration_minutes{suffix}", name))
        if value is not None and key in pv.FIGURES:
            print(f"  duration {name} {value:.1f} min (paper {pv.FIGURES[key]})")
    if suffix:
        print("  (the paper makes no claim about this window; its numbers are "
              "shown for orientation only)")


def main(argv=None):
    """Read LASSO output, write the three figures and their headline numbers."""
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--data-dir", default=None)
    parser.add_argument("--output-dir", default=None)
    parser.add_argument("--minutes-per-month", type=int, default=MINUTES_PER_MONTH,
                        help="trading minutes per month, for the lambda units")
    args = parser.parse_args(argv)
    data_dir, output_dir = exhibits.resolve_dirs(args.data_dir, args.output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    forecast_files = sorted((data_dir / "lasso").glob("forecasts_*.parquet"))
    if not forecast_files:
        raise SystemExit(f"no forecast files in {data_dir / 'lasso'}")

    forecasts = pd.concat(
        [pd.read_parquet(p, columns=["date", "symbol", "minute", "alpha",
                                     "n_selected", "forecast"])
         for p in forecast_files], ignore_index=True)

    # A forecast that failed (too few usable minutes in the window) is written
    # with n_selected = len([]) = 0, which is indistinguishable from a forecast
    # that ran and chose nothing. The two are not the same thing: the first is
    # an absent observation, the second is a real sparsity result. Counting the
    # failures as zeros biases Figure 7's mean down by the failure rate.
    failed = forecasts["forecast"].isna()
    n_failed = int(failed.sum())
    forecasts = forecasts[~failed].reset_index(drop=True)
    if n_failed:
        print(f"dropped {n_failed:,} failed forecasts "
              f"({100 * n_failed / (n_failed + len(forecasts)):.2f}% of rows); "
              "they carry n_selected = 0 and would bias Figure 7 down")

    forecasts["lambda_pct"] = lambda_pct_per_month(
        forecasts["alpha"], args.minutes_per_month)

    selected_files = sorted((data_dir / "lasso").glob("selected_*.parquet"))
    if selected_files:
        selected = pd.concat([pd.read_parquet(p) for p in selected_files],
                             ignore_index=True)
        runs = predictor_runs(selected)
        durations = runs["length"].to_numpy()
    else:
        print(f"WARNING: no selected_*.parquet in {data_dir / 'lasso'}; "
              "Figure 6 will be skipped")
        durations = np.array([], dtype="int64")
        runs = predictor_runs(pd.DataFrame(
            columns=["date", "symbol", "predictor", "minute"]))

    paper = forecasts[forecasts["date"] <= PAPER_END]
    update = forecasts[forecasts["date"] > PAPER_END]
    paper_runs = runs[runs["date"] <= PAPER_END] if len(runs) else runs
    update_runs = runs[runs["date"] > PAPER_END] if len(runs) else runs

    rows = render_window(paper, paper_runs, output_dir, "",
                         minutes_per_month=args.minutes_per_month, is_paper=True)
    if len(update):
        # Separate figures, not a pooled average. The paper's claim is about
        # 2005-2012; the update window is a different sample with a visibly
        # different level, so averaging the two describes neither and would
        # quietly move the number we compare against the paper.
        print(f"update window: {len(update):,} forecasts on "
              f"{update['date'].nunique()} days after {PAPER_END.date()}, "
              "written to a separate set of figures")
        rows += render_window(update, update_runs, output_dir, "_update_window",
                              minutes_per_month=args.minutes_per_month,
                              is_paper=False)
    exhibits.update_estimates(output_dir / exhibits.ESTIMATES_FILENAME, rows)

    ours = {(r[1], r[2]): r[3] for r in rows}
    # Report each window that actually produced rows. A data directory holding
    # only update-window days is a legitimate run -- the 2024 panels alone, say
    # -- and it has no paper-window keys at all, so looking the bare keys up
    # unconditionally raises KeyError after the figures have already been
    # written.
    for frame, window_runs, suffix, label in (
            (paper, paper_runs, "", "paper window"),
            (update, update_runs, "_update_window", "update window")):
        if not len(frame):
            continue
        print_headline(ours, frame, window_runs, suffix, label)
    print(f"wrote figures and estimates to {output_dir}")


if __name__ == "__main__":
    main()
