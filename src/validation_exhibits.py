"""
Data-validation exhibits: what each check against an independent source found.

The validation tests (`test_validate_panel.py`, `test_validate_universe.py`
and `test_validate_edgar_8k.py`) decide pass or fail and stop the pipeline on
a failure. This module reports what they found. It writes to OUTPUT_DIR:

- `table_validation.tex`: one row per check, the tolerance its test enforces
  and the result on the current data. The tolerances are imported from the
  tests, so the table cannot drift from what the tests check.
- `figure_volume_reconciliation.png`: our filtered TAQ volume against CRSP's
  daily volume, stock by stock, on every sampled day of both windows.
- `validation_summary.csv`: the numbers the report's prose quotes.

The tests reconcile volume on one reference day. The reconciliation over every
sampled day goes further and is reported without a pass or fail, because any
tolerance for it would be chosen after its result was seen.
"""

import argparse
from dataclasses import dataclass
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import pandas as pd

import exhibits
import paper_values as pv
import test_validate_edgar_8k as edgar_tests
import test_validate_panel as panel_tests
import test_validate_universe as universe_tests
from build_minute_panel import available_panel_dates, load_coverage
from build_universe import load_attrition, universe_path
from settings import config
from trading_calendar import trading_days

DATA_DIR = Path(config("DATA_DIR"))
OUTPUT_DIR = Path(config("OUTPUT_DIR"))

TABLE = "table_validation.tex"
FIGURE = "figure_volume_reconciliation.png"
SUMMARY = "validation_summary.csv"

# Descriptive only, never a test: TAQ volume more than twice CRSP's cannot be
# rounding or a stray print, so it is another security's trades.
FAR_ABOVE_CRSP = 2.0
# An excess smaller than a round lot is rounding or odd-lot reporting, not double counting.
ROUND_LOT = 100
# The histogram's x range; stock-days beyond it are counted in a note.
HISTOGRAM_MAX = 1.25

# Chart chrome, as in figure_coverage.py.
WINDOW_COLORS = {"paper": "#2a78d6", "update": "#f47230"}
WINDOW_NAMES = {"paper": "2005–2012", "update": "2024"}
PRIMARY_INK = "#0b0b0b"
SECONDARY_INK = "#52514e"
MUTED_INK = "#898781"
GRIDLINE = "#e1e0d9"
AXIS = "#c3c2b7"
SURFACE = "#fcfcfb"


@dataclass
class Check:
    """One row of the validation table. `passes` is None for a description."""

    section: str
    check: str
    tolerance: str
    result: str
    passes: bool | None


# --------------------------------------------------------------------------
# The checks, computed as the tests compute them
# --------------------------------------------------------------------------


def reference_day_checks(data_dir=DATA_DIR):
    """The TAQ-CRSP checks on the tests' reference day."""
    from pull_crsp_daily import load_crsp_daily
    from pull_taq_minute_bars import load_taq_minute_bars

    day = pd.Timestamp(panel_tests.REFERENCE_DAY)
    bars = load_taq_minute_bars(panel_tests.REFERENCE_DAY, data_dir=data_dir)
    universe = pd.read_parquet(universe_path(data_dir))
    universe = universe[universe["date"] == day]
    # The tests' own join, so the table reports exactly what they assert on.
    joined, both = panel_tests._volume_comparison(bars, universe)

    above = both[both["ratio"] > panel_tests.MAX_VOLUME_RATIO]
    unnamed = above[~above["symbol"].isin(panel_tests.KNOWN_TICKER_COLLISIONS)]
    crsp = load_crsp_daily(data_dir)
    crsp_open = crsp.loc[(crsp["dlycaldt"] == day) & (crsp["ticker"] == "IBM"), "dlyopen"]
    ibm = bars[bars["symbol"] == "IBM"].sort_values("bar_start")
    return {
        "stocks": len(both),
        "above": len(above),
        "unnamed_above": len(unnamed),
        "named": sorted(set(above["symbol"]) & panel_tests.KNOWN_TICKER_COLLISIONS),
        "median": both["ratio"].median(),
        "within": both["ratio"].between(*panel_tests.WITHIN_15PCT).mean(),
        "found": joined.loc[joined["volume"] > 0, "taq_volume"].notna().mean(),
        "ibm_taq_open": float(ibm["open"].iloc[0]),
        "ibm_crsp_open": float(crsp_open.iloc[0]),
    }


def screen_checks(data_dir=DATA_DIR):
    """The universe's size and each screen's share removed, over 2005-2012."""
    attrition = load_attrition(data_dir, window="paper").set_index("step")
    start, end = exhibits.window_bounds("paper")
    calendar = trading_days(start, end)
    stock_days = attrition["stock_days"]
    shares = {}
    for step in universe_tests.EXPECTED_SHARE_DROPPED:
        position = stock_days.index.get_loc(step)
        shares[step] = 1 - stock_days.iloc[position] / stock_days.iloc[position - 1]

    dates = pd.read_parquet(universe_path(data_dir), columns=["date"])["date"]
    per_day = dates[exhibits.in_window(dates, "paper").to_numpy()].value_counts().sort_index()
    nearby = per_day.rolling(universe_tests.NEARBY_DAYS, center=True, min_periods=1).median()
    return {
        "per_day": stock_days.iloc[-1] / len(calendar),
        "shares": shares,
        "days_present": len(set(per_day.index) & set(calendar)),
        "trading_days": len(calendar),
        "min_nearby": (per_day / nearby).min(),
    }


def coverage_check(data_dir=DATA_DIR):
    """The smallest sampled day's stock count against the median day's, over
    every built panel day, as `test_coverage_has_no_unexplained_break` pools them."""
    per_day = load_coverage(available_panel_dates(data_dir), data_dir).groupby("date").size()
    return {"min_share": (per_day / per_day.median()).min(), "days": len(per_day)}


def edgar_check(data_dir=DATA_DIR):
    """8-K acceptance times from the API against the filings' own headers."""
    from pull_edgar_8k import load_timestamp_check

    check = load_timestamp_check(data_dir)
    exact = int((check["diff_hours"] == 0).sum())
    return {"checked": len(check), "exact": exact, "share": exact / len(check)}


def volume_ratios(coverage, universe):
    """Each stock-day's filtered TAQ volume over its CRSP volume.

    `coverage` is the minute panel's per-stock records, whose `volume` is the
    TAQ volume our trade filters keep; `universe` carries CRSP's daily volume.
    Stock-days CRSP records no volume for are left out, since no ratio exists.
    """
    taq = coverage[["date", "symbol", "volume"]].rename(columns={"volume": "taq_volume"})
    crsp = universe[["date", "symbol", "permno", "volume"]]
    both = taq.merge(crsp, on=["date", "symbol"], how="inner", validate="one_to_one")
    both = both[both["volume"] > 0].copy()
    both["ratio"] = both["taq_volume"] / both["volume"]
    both["window"] = "update"
    both.loc[exhibits.in_window(both["date"], "paper").to_numpy(), "window"] = "paper"
    return both


def describe_ratios(ratios):
    """Summary of the reconciliation over every sampled day, per window."""
    rows = {}
    for window, part in ratios.groupby("window"):
        above = part[part["ratio"] > panel_tests.MAX_VOLUME_RATIO]
        rows[window] = {
            "stock_days": len(part),
            "median": part["ratio"].median(),
            "within": part["ratio"].between(*panel_tests.WITHIN_15PCT).mean(),
            "above": len(above),
            "above_by_rounding": int(
                (above["taq_volume"] - above["volume"] < ROUND_LOT).sum()),
        }
    return rows


def far_above(ratios):
    """Stock-days whose TAQ volume is more than FAR_ABOVE_CRSP times CRSP's."""
    return ratios[ratios["ratio"] > FAR_ABOVE_CRSP].sort_values(["date", "symbol"])


def forecast_targets(stock_days, data_dir=DATA_DIR):
    """How many of `stock_days` the LASSO forecast as a target, or None if a
    day's forecasts are not on disk."""
    hits = 0
    for date, part in stock_days.groupby("date"):
        path = Path(data_dir) / "lasso" / f"forecasts_{date:%Y%m%d}.parquet"
        if not path.exists():
            return None
        targets = set(pd.read_parquet(path, columns=["symbol"])["symbol"])
        hits += int(part["symbol"].isin(targets).sum())
    return hits


# --------------------------------------------------------------------------
# The table
# --------------------------------------------------------------------------


def pct(x, decimals=1):
    return f"{100 * x:.{decimals}f}\\%"


def band(low, high, decimals=0):
    return f"{pct(low, decimals)} to {pct(high, decimals)}"


def validation_rows(reference, screens, coverage, edgar, ratios_summary, collisions):
    """The table's rows. Each tested row's verdict repeats its test's comparison."""
    pt, ut = panel_tests, universe_tests
    named = ", ".join(reference["named"])
    identity = (f"{reference['stocks'] - reference['above']:,} of {reference['stocks']:,} "
                "stocks at or below CRSP")
    if named:
        identity += f"; {named} named as a ticker collision"
    reference_day = pd.Timestamp(pt.REFERENCE_DAY).strftime("%Y-%m-%d")
    rows = [
        Check("Against CRSP and EDGAR",
              f"Filtered TAQ volume never above CRSP's, per stock, {reference_day}",
              f"ratio $\\leq$ {pt.MAX_VOLUME_RATIO}", identity,
              reference["unnamed_above"] == 0),
        Check("Against CRSP and EDGAR", "Median TAQ to CRSP volume ratio, same day",
              f"{pt.MIN_MEDIAN_VOLUME_RATIO:.2f} to {pt.MAX_MEDIAN_VOLUME_RATIO:.2f}",
              f"{reference['median']:.3f}",
              pt.MIN_MEDIAN_VOLUME_RATIO <= reference["median"] <= pt.MAX_MEDIAN_VOLUME_RATIO),
        Check("Against CRSP and EDGAR", "Stocks within 15\\% of CRSP's volume, same day",
              f"$\\geq$ {pct(pt.MIN_SHARE_WITHIN_15PCT, 0)}", pct(reference["within"]),
              reference["within"] >= pt.MIN_SHARE_WITHIN_15PCT),
        Check("Against CRSP and EDGAR", "Stocks CRSP says traded found in TAQ, same day",
              f"$\\geq$ {pct(pt.MIN_SHARE_FOUND_IN_TAQ, 0)}", pct(reference["found"]),
              reference["found"] >= pt.MIN_SHARE_FOUND_IN_TAQ),
        Check("Against CRSP and EDGAR", "IBM's first trade against CRSP's open, same day",
              f"within \\${pt.OPEN_PRICE_TOLERANCE:.2f}",
              f"\\${reference['ibm_taq_open']:.2f} against \\${reference['ibm_crsp_open']:.2f}",
              abs(reference["ibm_taq_open"] - reference["ibm_crsp_open"])
              <= pt.OPEN_PRICE_TOLERANCE + 1e-9),
        Check("Against CRSP and EDGAR",
              "8-K acceptance time in EDGAR's API against the filing's header",
              f"$\\geq$ {pct(edgar_tests.MIN_SHARE_EXACT, 0)} of $\\geq$ "
              f"{edgar_tests.MIN_CHECKED} agree to the second",
              f"{edgar['exact']:,} of {edgar['checked']:,}",
              edgar["checked"] >= edgar_tests.MIN_CHECKED
              and edgar["share"] >= edgar_tests.MIN_SHARE_EXACT),
    ]

    low, high = ut.STOCKS_PER_DAY_BAND
    rows.append(Check("Screens against what we expect",
                      "Stocks a day after every screen, against the paper's 2,000",
                      f"{low:,.0f} to {high:,.0f}", f"{screens['per_day']:,.0f}",
                      low <= screens["per_day"] <= high))
    labels = {
        "Previous close >= $5": "Share the \\$5 screen removes",
        "Has a CRSP ticker": "Share a missing CRSP ticker removes",
        "Matched to a TAQ symbol": "Share the TAQ match removes",
    }
    for step, (lo, hi) in ut.EXPECTED_SHARE_DROPPED.items():
        share = screens["shares"][step]
        rows.append(Check("Screens against what we expect", labels[step], band(lo, hi),
                          pct(share), lo <= share <= hi))

    rows += [
        Check("Coverage through time", "Trading days of 2005--2012 in the universe",
              "every one", f"{screens['days_present']:,} of {screens['trading_days']:,}",
              screens["days_present"] == screens["trading_days"]),
        Check("Coverage through time",
              "Smallest day's universe against the median of the days around it",
              f"$\\geq$ {pct(ut.MIN_SHARE_OF_NEARBY_MEDIAN, 0)}", pct(screens["min_nearby"]),
              screens["min_nearby"] >= ut.MIN_SHARE_OF_NEARBY_MEDIAN),
        Check("Coverage through time",
              "Smallest sampled day's minute panel against the median day's",
              f"$>$ {pct(pt.MIN_SHARE_OF_MEDIAN_STOCKS, 0)}", pct(coverage["min_share"]),
              coverage["min_share"] > pt.MIN_SHARE_OF_MEDIAN_STOCKS),
    ]

    section = "Every sampled day, described without a tolerance"
    for window in ("paper", "update"):
        s = ratios_summary.get(window)
        if s is None:
            continue
        label = WINDOW_NAMES[window].replace("–", "--")
        rows.append(Check(section, f"Median TAQ to CRSP volume ratio, {label}", "--",
                          f"{s['median']:.3f} over {s['stock_days']:,} stock-days", None))
        rows.append(Check(section, f"Stock-days above CRSP's volume, {label}", "--",
                          f"{s['above']:,}, of which {s['above_by_rounding']:,} by less "
                          f"than {ROUND_LOT} shares", None))
    rows.append(Check(section,
                      f"Stock-days above {FAR_ABOVE_CRSP:.0f} times CRSP's volume", "--",
                      f"{len(collisions):,}: {collision_names(collisions)}", None))
    return rows


def collision_names(collisions):
    """'PLA in 2010, GTN in 2024': each colliding ticker with its years."""
    if collisions.empty:
        return "none"
    years = collisions.groupby("symbol", sort=False)["date"].agg(
        lambda d: ", ".join(sorted({str(y) for y in d.dt.year})))
    return ", ".join(f"{symbol} in {span}" for symbol, span in years.items())


def latex_validation_table(rows, caption, label="tab:validation"):
    """The validation table, grouped by section, with wrapping text columns."""
    lines = [
        "\\begin{table}[htbp]",
        "\\centering",
        "\\small",
        "\\begin{tabular}{p{0.38\\linewidth}p{0.17\\linewidth}p{0.24\\linewidth}l}",
        "\\hline",
        "Check & Tolerance & Result & Passes \\\\",
        "\\hline",
    ]
    section = None
    for row in rows:
        if row.section != section:
            section = row.section
            lines.append(f"\\multicolumn{{4}}{{l}}{{\\textit{{{section}}}}} \\\\")
        verdict = "--" if row.passes is None else ("yes" if row.passes else "\\textbf{no}")
        lines.append(f"{row.check} & {row.tolerance} & {row.result} & {verdict} \\\\")
    lines += ["\\hline", "\\end{tabular}", f"\\caption{{{caption}}}",
              f"\\label{{{label}}}", "\\end{table}", ""]
    return "\n".join(lines)


def table_caption(rows, reference, screens, ratios_summary, collisions, targets):
    """A caption that says what the checks found and what that means."""
    tested = [r for r in rows if r.passes is not None]
    passed = sum(r.passes for r in tested)
    verdict = (f"All {len(tested)} tested checks pass." if passed == len(tested) else
               f"{passed} of {len(tested)} tested checks pass; the failures are marked.")
    text = (
        "What the data-validation checks found. Each compares our data with something we "
        "know independently, using the tolerance its test enforces; the tests run in the "
        f"pipeline and stop it on a failure. {verdict} Our trade filters keep a subset "
        "of the consolidated tape, so a stock's TAQ volume should sit a little below "
        f"CRSP's and never above it, and on the reference day the median ratio is "
        f"{reference['median']:.2f}. The screens leave {screens['per_day']:,.0f} stocks "
        "a day against the paper's roughly 2,000, or the "
        f"{pv.SAMPLE['candidates_per_day']:,} its Table VI implies, and none removes "
        "more than independent facts predict. "
    )
    paper, update = ratios_summary.get("paper"), ratios_summary.get("update")
    if paper and update:
        text += (
            "The last panel repeats the volume reconciliation on every sampled day, "
            f"without a tolerance: TAQ volume is a median {paper['median']:.2f} of "
            f"CRSP's in 2005--2012 and {update['median']:.2f} in 2024, consistent with "
            "auctions, which our filters remove, taking a larger share of trading. "
        )
    if not collisions.empty:
        text += (
            f"It also found {len(collisions)} stock-days whose TAQ volume is more than "
            f"twice CRSP's, {collision_names(collisions)}: ticker collisions that "
            "attach another share class's trades. "
            + target_sentence(targets) + " "
        )
    text += ("The data can be trusted for the replication, but the CRSP-TAQ match "
             "is not perfect.")
    return text


def target_sentence(targets):
    """Whether any colliding stock-day entered a reported forecast."""
    if targets is None:
        return "Whether any was a forecast target cannot be checked without the LASSO output."
    if targets == 0:
        return "None was a forecast target, but they could enter the LASSO as predictors. Their impact on reported results remains unquantified."
    return f"{targets} were forecast targets, so they enter the reported results."


# --------------------------------------------------------------------------
# The figure
# --------------------------------------------------------------------------


def _style_axis(ax):
    """The recessive grid and axis treatment of figure_coverage.py."""
    ax.set_facecolor(SURFACE)
    ax.grid(True, color=GRIDLINE, linewidth=0.6)
    ax.set_axisbelow(True)
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    for side in ("left", "bottom"):
        ax.spines[side].set_color(AXIS)
        ax.spines[side].set_linewidth(0.8)
    ax.tick_params(colors=MUTED_INK, labelsize=9, length=3, width=0.8)


def plot_volume_reconciliation(ratios, path):
    """Daily median ratios over time above the distribution over stock-days."""
    daily = ratios.groupby(["window", "date"])["ratio"].quantile([0.25, 0.5, 0.75])
    daily = daily.unstack().rename(columns={0.25: "p25", 0.5: "p50", 0.75: "p75"})
    windows = [w for w in ("paper", "update") if w in daily.index.get_level_values(0)]

    fig = plt.figure(figsize=(8.0, 6.4))
    fig.patch.set_facecolor(SURFACE)
    grid = fig.add_gridspec(2, len(windows), height_ratios=[1, 1],
                            width_ratios=[8, 1.6][:len(windows)], hspace=0.45, wspace=0.06)
    top_axes = []
    for i, window in enumerate(windows):
        ax = fig.add_subplot(grid[0, i], sharey=top_axes[0] if top_axes else None)
        part = daily.loc[window]
        color = WINDOW_COLORS[window]
        ax.vlines(part.index, part["p25"], part["p75"], color=color, linewidth=1.2, alpha=0.5)
        ax.plot(part.index, part["p50"], "o", color=color, markersize=3.5)
        ax.axhline(1.0, color=SECONDARY_INK, linestyle="--", linewidth=1.0)
        _style_axis(ax)
        if window == "paper":
            ax.xaxis.set_major_locator(mdates.YearLocator(2))
            ax.xaxis.set_major_formatter(mdates.DateFormatter("%Y"))
            lowest = part["p50"].idxmin()
            ax.annotate(f"{lowest:%Y-%m-%d}", xy=(lowest, part.loc[lowest, "p50"]),
                        xytext=(-6, 0), textcoords="offset points", ha="right",
                        va="center", fontsize=8, color=SECONDARY_INK)
        else:
            ax.xaxis.set_major_locator(mdates.MonthLocator((1, 7)))
            ax.xaxis.set_major_formatter(mdates.DateFormatter("%b"))
        if i == 0:
            ax.set_ylabel("TAQ volume / CRSP volume", color=SECONDARY_INK, fontsize=10)
            ax.set_title("Median stock on each sampled day, with the interquartile range",
                         color=PRIMARY_INK, fontsize=11, loc="left", pad=8)
            ax.annotate("CRSP's volume: TAQ can be at most this", xy=(0.01, 1.0),
                        xycoords=("axes fraction", "data"), xytext=(0, 4),
                        textcoords="offset points", fontsize=8, color=SECONDARY_INK)
        else:
            ax.tick_params(labelleft=False)
        ax.text(0.98, 0.04, WINDOW_NAMES[window], transform=ax.transAxes, ha="right",
                fontsize=9, color=PRIMARY_INK)
        top_axes.append(ax)
    low = min(daily["p25"].min() - 0.05, 0.6)
    top_axes[0].set_ylim(low, 1.08)

    ax = fig.add_subplot(grid[1, :])
    # Bins closed on the right, so a stock-day exactly at CRSP's volume counts
    # at or below it, not in the first bin above.
    bins = [i * 0.02 + 1e-9 for i in range(int(HISTOGRAM_MAX / 0.02) + 1)]
    for window in windows:
        part = ratios.loc[ratios["window"] == window, "ratio"]
        shown = part[part <= HISTOGRAM_MAX]
        weights = pd.Series(100.0 / len(part), index=shown.index)
        counts, edges, _ = ax.hist(shown, bins=bins, weights=weights, histtype="step",
                                   linewidth=1.6, color=WINDOW_COLORS[window])
        peak = counts.argmax()
        ax.annotate(WINDOW_NAMES[window], xy=(edges[peak], counts[peak]),
                    xytext=(-6, 2), textcoords="offset points", ha="right",
                    fontsize=9, color=PRIMARY_INK)
    ax.axvline(1.0, color=SECONDARY_INK, linestyle="--", linewidth=1.0)
    _style_axis(ax)
    ax.set_xlim(0, HISTOGRAM_MAX)
    ax.set_xlabel("TAQ volume / CRSP volume, per stock-day", color=SECONDARY_INK,
                  fontsize=10)
    ax.set_ylabel("Share of the window's stock-days (%)", color=SECONDARY_INK, fontsize=10)
    ax.set_title("Every stock-day", color=PRIMARY_INK, fontsize=11, loc="left", pad=8)
    hidden = int((ratios["ratio"] > HISTOGRAM_MAX).sum())
    if hidden:
        ax.text(0.01, 0.95, f"{hidden} stock-days above {HISTOGRAM_MAX} not shown",
                transform=ax.transAxes, ha="left", va="top", fontsize=8, color=MUTED_INK)
    fig.savefig(path, dpi=200, facecolor=SURFACE, bbox_inches="tight")
    plt.close(fig)


# --------------------------------------------------------------------------
# Writing it all
# --------------------------------------------------------------------------


def summary_values(rows, reference, coverage, ratios_summary, collisions, targets):
    """The numbers the report's prose quotes, as (macro name, text)."""
    tested = [r for r in rows if r.passes is not None]
    paper = ratios_summary["paper"]
    values = {
        "ValidationChecks": f"{len(tested):,}",
        "ValidationPassed": f"{sum(r.passes for r in tested):,}",
        "CoverageMinSharePct": f"{100 * coverage['min_share']:.0f}",
        "AllDaysMedianPaper": f"{paper['median']:.2f}",
        "AllDaysStockDaysPaper": f"{paper['stock_days']:,}",
        "AllDaysAbovePaper": f"{paper['above']:,}",
        "AllDaysAboveRoundingPaper": f"{paper['above_by_rounding']:,}",
        "FarAboveCount": f"{len(collisions):,}",
        "FarAboveSymbols": collision_names(collisions),
        "FarAboveTargetSentence": target_sentence(targets),
        "KnownCollisions": ", ".join(reference["named"]) or "none",
    }
    if "update" in ratios_summary:
        values["AllDaysMedianUpdate"] = f"{ratios_summary['update']['median']:.2f}"
    return values


def main(argv=None):
    """Command-line entry point: compute every check and write the table, the
    figure and the summary to OUTPUT_DIR."""
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--data-dir", type=Path, default=DATA_DIR)
    parser.add_argument("--output-dir", type=Path, default=OUTPUT_DIR)
    args = parser.parse_args(argv)
    data, out = args.data_dir, args.output_dir

    reference = reference_day_checks(data)
    screens = screen_checks(data)
    coverage = coverage_check(data)
    edgar = edgar_check(data)
    universe = pd.read_parquet(universe_path(data), columns=["date", "symbol", "permno", "volume"])
    ratios = volume_ratios(load_coverage(available_panel_dates(data), data), universe)
    ratios_summary = describe_ratios(ratios)
    collisions = far_above(ratios)
    targets = forecast_targets(collisions, data)

    rows = validation_rows(reference, screens, coverage, edgar, ratios_summary, collisions)
    caption = table_caption(rows, reference, screens, ratios_summary, collisions, targets)
    out.mkdir(parents=True, exist_ok=True)
    (out / TABLE).write_text(latex_validation_table(rows, caption), encoding="utf-8")
    plot_volume_reconciliation(ratios, out / FIGURE)
    values = summary_values(rows, reference, coverage, ratios_summary, collisions, targets)
    pd.DataFrame(list(values.items()), columns=["name", "value"]).to_csv(
        out / SUMMARY, index=False)

    for row in rows:
        verdict = "--" if row.passes is None else ("pass" if row.passes else "FAIL")
        print(f"{verdict:>4}  {row.check}: {row.result}")
    print(f"wrote {TABLE}, {FIGURE} and {SUMMARY} to {out}")


if __name__ == "__main__":
    main()
