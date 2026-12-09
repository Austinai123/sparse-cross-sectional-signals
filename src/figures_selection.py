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
These are Figures **5, 6 and 7** in the PDF. `docs_src/TOLERANCES.md` calls
them "Figures 4-6", which is wrong: pp. 35-36 of the PDF show Figure 5 as the
penalty parameter and Figure 6 as predictor duration. `paper_values.FIGURES`
uses the correct numbering.

Duration (p. 35-36)
-------------------
The paper defines it by example: if stock n' is a predictor for n at 10:04
but not at 10:05, that is a duration of 1 minute; if it is used from 10:04 up
to but not including 10:14, that is 10 minutes. So a duration is the length
of a run of *consecutive* minutes in which the same (target, predictor) pair
appears. One pair can have several runs in a day, and each counts separately.
All three lags collapse to one appearance, as in Table VI.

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

Outputs: `_output/figure_penalty.png`, `figure_duration.png`,
`figure_n_predictors.png`, and the headline numbers merged into
`replication_estimates.csv`.
"""

import argparse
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
    """Monthly mean of `column` and its 95% band.

    Returns a DataFrame indexed by month start with `mean`, `low`, `high` and
    `n`. The band is the standard error of the monthly mean, so a month with
    one observation has no band rather than a fake zero-width one.
    """
    data = frame[[date_column, column]].dropna()
    if data.empty:
        return pd.DataFrame(columns=["mean", "low", "high", "n"])
    month = pd.to_datetime(data[date_column]).dt.to_period("M").dt.to_timestamp()
    grouped = data.groupby(month)[column]
    out = pd.DataFrame({"mean": grouped.mean(), "n": grouped.size(),
                        "std": grouped.std(ddof=1)})
    se = out["std"] / np.sqrt(out["n"])
    out["low"] = out["mean"] - z * se
    out["high"] = out["mean"] + z * se
    out.loc[out["n"] < 2, ["low", "high"]] = np.nan
    return out[["mean", "low", "high", "n"]]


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
    """
    if selected.empty:
        return np.array([], dtype="int64")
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
    return pairs.groupby(run_id).size().to_numpy()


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

def plot_monthly(series, ylabel, reference, reference_label, path, title):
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
    figure.savefig(path, dpi=200)
    plt.close(figure)


def plot_duration(durations, path):
    """Figure 6: the survival curve, log y-axis, with the paper's tick marks."""
    x, probability = survival_curve(durations)
    figure, ax = plt.subplots(figsize=(7.2, 3.0))
    _style(ax)
    if len(x):
        positive = probability > 0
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
    ax.set_title("Figure 6: predictor duration", fontsize=10, color=INK,
                 loc="left", pad=8)
    figure.tight_layout()
    figure.savefig(path, dpi=200)
    plt.close(figure)


def summarize(lambda_values, n_selected, durations):
    """Headline numbers for the three figures, as estimate rows.

    Keys line up with `paper_values.FIGURES`. Standard errors are across the
    underlying observations; Figure 5's level depends on our units guess, so
    its row is reported for comparison but is not a tolerance test.
    """
    rows = []

    def mean_and_se(values):
        values = np.asarray(values, dtype="float64")
        values = values[np.isfinite(values)]
        if len(values) == 0:
            return np.nan, np.nan
        if len(values) == 1:
            return float(values[0]), np.nan
        return float(values.mean()), float(values.std(ddof=1) / np.sqrt(len(values)))

    estimate, se = mean_and_se(lambda_values)
    rows.append(("Fig5", "lambda_pct_per_month", "mean", estimate, se))
    estimate, se = mean_and_se(n_selected)
    rows.append(("Fig7", "n_predictors_selected", "mean", estimate, se))
    for name, value in duration_quantiles(durations).items():
        rows.append(("Fig6", "duration_minutes", name, value, np.nan))
    rows.append(("Fig6", "duration_minutes", "mean",
                 *mean_and_se(durations)))
    return rows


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
        [pd.read_parquet(p, columns=["date", "symbol", "minute", "alpha", "n_selected"])
         for p in forecast_files], ignore_index=True)
    forecasts["lambda_pct"] = lambda_pct_per_month(
        forecasts["alpha"], args.minutes_per_month)

    selected_files = sorted((data_dir / "lasso").glob("selected_*.parquet"))
    if selected_files:
        selected = pd.concat([pd.read_parquet(p) for p in selected_files],
                             ignore_index=True)
        durations = predictor_durations(selected)
    else:
        print(f"WARNING: no selected_*.parquet in {data_dir / 'lasso'}; "
              "Figure 6 will be skipped")
        durations = np.array([], dtype="int64")

    plot_monthly(monthly_mean_ci(forecasts, "lambda_pct"),
                 r"$\lambda_n$  [% per month]",
                 pv.FIGURES["penalty_lambda_pct_per_month_mean"],
                 f"paper {pv.FIGURES['penalty_lambda_pct_per_month_mean']}",
                 output_dir / "figure_penalty.png",
                 "Figure 5: the LASSO's penalty parameter")
    plot_monthly(monthly_mean_ci(forecasts, "n_selected"),
                 r"$S_{n,\lambda}$  [# per minute]",
                 pv.FIGURES["n_predictors_selected_mean"],
                 f"paper {pv.FIGURES['n_predictors_selected_mean']}",
                 output_dir / "figure_n_predictors.png",
                 "Figure 7: predictor sparsity")
    if len(durations):
        plot_duration(durations, output_dir / "figure_duration.png")

    rows = summarize(forecasts["lambda_pct"], forecasts["n_selected"], durations)
    exhibits.update_estimates(output_dir / exhibits.ESTIMATES_FILENAME, rows)

    ours = {(r[1], r[2]): r[3] for r in rows}
    print(f"{len(forecasts):,} forecasts, {len(durations):,} predictor spells")
    print(f"lambda {ours[('lambda_pct_per_month', 'mean')]:.3f}%/month "
          f"(paper {pv.FIGURES['penalty_lambda_pct_per_month_mean']}; "
          "our unit conversion, not a test)")
    print(f"predictors {ours[('n_predictors_selected', 'mean')]:.2f} "
          f"(paper {pv.FIGURES['n_predictors_selected_mean']})")
    for name in ("p80", "p95", "p99"):
        key = f"duration_minutes_{name}"
        if key in pv.FIGURES:
            print(f"duration {name} {ours[('duration_minutes', name)]:.1f} min "
                  f"(paper {pv.FIGURES[key]})")
    print(f"wrote figures and estimates to {output_dir}")


if __name__ == "__main__":
    main()
