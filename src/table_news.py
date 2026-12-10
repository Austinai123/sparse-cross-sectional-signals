"""
Table VII: change in the LASSO's selection rate around news about a company.

Section 5.2 of the paper. For each novel revenue news event about stock n0 at
minute t, count how many of the day's target stocks the LASSO uses n0 to
forecast in each minute t + h, h = -30, ..., 30. Then regress that count on
dummies for buckets of event time, with h = 0 as the omitted reference and
event fixed effects (see `regress` for why), and cluster standard errors by
year, as the paper does, and by day as a robustness check. A positive coefficient for -10 <= h < 0 means
n0 is selected more often in the ten minutes before its news than at the news.

Inputs: the news events (`build_news_events.py`) and the LASSO output for the
sampled days (`run_lasso_day.py`): `forecasts_YYYYMMDD.parquet`, one row per
target and minute, and `selected_YYYYMMDD.parquet`, one row per selected
predictor. Events are kept only on days with LASSO output, in the window
chosen with `--window`: the paper's sample (2005-2012) by default, or the 2024
update window, whose table and estimate keys are kept apart from the paper's.

Choices the paper leaves open, or that our smaller design forces:

 - Units. The paper's dependent variable is a count out of 250 targets. We
   forecast fewer targets, so we count the share of targets that select n0
   and multiply by 250. A coefficient then reads as in the paper: extra
   selections per minute out of 250 forecasts.
 - The event stock as its own target. If n0 is one of the day's targets, its
   own lags are excluded: the question is whether *other* stocks' forecasts
   use n0. Its own forecasts are left out of the denominator too.
 - Several lags of n0 in one forecast count once: the paper counts forecasts
   that use n0, not coefficients.
 - Timing. The LASSO output labels each forecast by the minute it forecasts
   (`minutes[t + 1]` in run_lasso_day.py), and so does h: the count at h is
   for the forecasts *of* minute t + h, as in the paper ("its 1-minute-ahead
   return forecast for minute h"). Those forecasts use returns up to minute
   t + h - 1, so at h = 0 only the event stock's returns from before the
   filing minute can be selected; the filing minute's own return first enters
   at h = +1.
 - Missing is not zero. A minute with forecasts but no selection of n0 is a
   real zero and stays in. A minute with no forecasts (before 10:04 or after
   the close) has no observation and is dropped, so events near the open or
   close contribute fewer than 61 minutes, as in the paper.
 - Robustness. Besides the paper's two groups, Table VII is re-estimated on
   unscheduled news with specific items only (`narrow`: no 7.01/8.01-only
   filings) and on earnings 8-Ks on the firm's quarterly cycle (`on_cycle`);
   both flags come from build_news_events.py.
 - Clustering by year needs at least two years; with one (a demo run), the
   standard errors fall back to heteroskedasticity-robust, and the output says so.

Outputs: `_data/news_selection_panel.parquet` (one row per event and minute),
`_output/table_news.tex`, and the Table VII rows of
`_output/replication_estimates.csv` that `test_replication.py` reads. Outside
the paper window, the panel and table filenames and the estimate keys carry
the window suffix (see exhibits.windowed_name and exhibits.suffix_rows).
"""

import argparse
from pathlib import Path

import numpy as np
import pandas as pd
import statsmodels.api as sm

import exhibits
import paper_values as pv
from build_news_events import load_news_events
from settings import config

DATA_DIR = Path(config("DATA_DIR"))
OUTPUT_DIR = Path(config("OUTPUT_DIR"))

HORIZON = 30
PAPER_TARGETS = pv.SAMPLE["targets_per_day"]  # 250

# Buckets of event time, named as in paper_values.py; h = 0 is the reference.
FINE = {
    "-30<=h<-20": (-30, -21), "-20<=h<-10": (-20, -11), "-10<=h<0": (-10, -1),
    "10>=h>0": (1, 10), "20>=h>10": (11, 20), "30>=h>20": (21, 30),
}
COARSE = {"-30<=h<0": (-30, -1), "30>=h>0": (1, 30)}
PAPER = {
    ("scheduled", "fine"): pv.TABLE_VII_SCHEDULED_FINE,
    ("unscheduled", "fine"): pv.TABLE_VII_UNSCHEDULED_FINE,
    ("scheduled", "coarse"): pv.TABLE_VII_COARSE["scheduled"],
    ("unscheduled", "coarse"): pv.TABLE_VII_COARSE["unscheduled"],
}

PANEL_COLUMNS = ["accession", "permno", "symbol", "kind", "narrow", "on_cycle",
                 "date", "year", "h", "selections", "targets", "y"]

# Event groups: the paper's two, then the robustness subsets. Each maps to the
# paper's group it is compared with.
GROUPS = {
    "scheduled": ("Scheduled", "scheduled"),
    "unscheduled": ("Unscheduled", "unscheduled"),
    "unscheduled_narrow": ("Unscheduled, specific items", "unscheduled"),
    "scheduled_on_cycle": ("Scheduled, on quarterly cycle", "scheduled"),
}


def with_flags(events):
    """Events built before the robustness flags existed get them as False."""
    for flag in ("narrow", "on_cycle"):
        if flag not in events.columns:
            events = events.assign(**{flag: False})
    return events


# An event is one filing about one stock. attach_permnos gives a filing to
# every stock its company is linked to (two share classes, or a parent and a
# listed subsidiary), so one accession can be several events, each with its own
# baseline selection rate (Jarin's review of #15).
EVENT_KEY = ["permno", "accession"]


def event_ids(panel):
    """One integer per (permno, accession) event."""
    return panel.groupby(EVENT_KEY, sort=False).ngroup().to_numpy()


def n_events(panel):
    return int(panel[EVENT_KEY].drop_duplicates().shape[0])


def group_rows(panel, group):
    """The panel rows that belong to an event group."""
    if group == "unscheduled_narrow":
        return panel[(panel["kind"] == "unscheduled") & panel["narrow"]]
    if group == "scheduled_on_cycle":
        return panel[(panel["kind"] == "scheduled") & panel["on_cycle"]]
    return panel[panel["kind"] == group]


# --------------------------------------------------------------------------
# Counting selections around each event
# --------------------------------------------------------------------------


def selection_counts(selected):
    """Number of distinct targets that use each predictor in each minute,
    leaving out targets that select their own lags."""
    other = selected[selected["symbol"] != selected["predictor"]]
    counts = other.groupby(["minute", "predictor"])["symbol"].nunique()
    return counts.rename("selections")


def event_minutes(events, horizon=HORIZON):
    """One row per event and event time h, with the minute t + h."""
    h = pd.DataFrame({"h": np.arange(-horizon, horizon + 1)})
    out = events.merge(h, how="cross")
    out["minute"] = out["event_minute"] + pd.to_timedelta(out["h"], unit="min")
    return out


def day_panel(events, forecasts, selected, horizon=HORIZON):
    """Selections of each event stock around its event, for one day.

    A forecast the LASSO could not make (NaN, about 3% of rows in 2005-2012)
    is not a forecast that declined to use the event stock, so it leaves the
    denominator, and any selections recorded with it are ignored.
    """
    if "forecast" in forecasts.columns:
        forecasts = forecasts[forecasts["forecast"].notna()]
    valid = forecasts[["minute", "symbol"]].drop_duplicates()
    selected = selected.merge(valid, on=["minute", "symbol"], how="inner")
    rows = event_minutes(with_flags(events), horizon)
    targets = forecasts.groupby("minute")["symbol"].nunique().rename("all_targets")
    rows = rows.merge(targets, left_on="minute", right_index=True, how="inner")

    # The event stock's own forecasts, if it is a target, leave the denominator.
    own = forecasts[["minute", "symbol"]].drop_duplicates().assign(own_target=1)
    rows = rows.merge(own, on=["minute", "symbol"], how="left")
    rows["targets"] = rows["all_targets"] - rows["own_target"].fillna(0).astype(int)

    counts = selection_counts(selected).reset_index()
    rows = rows.merge(counts, left_on=["minute", "symbol"],
                      right_on=["minute", "predictor"], how="left")
    rows["selections"] = rows["selections"].fillna(0).astype(int)
    rows = rows[rows["targets"] > 0].copy()
    rows["y"] = PAPER_TARGETS * rows["selections"] / rows["targets"]
    rows["year"] = rows["date"].dt.year
    return rows[PANEL_COLUMNS]


def lasso_paths(date, lasso_dir):
    stamp = pd.Timestamp(date).strftime("%Y%m%d")
    folder = Path(lasso_dir)
    return folder / f"forecasts_{stamp}.parquet", folder / f"selected_{stamp}.parquet"


def build_panel(events, lasso_dir):
    """Stack day panels for every event day that has LASSO output.

    Returns (panel, days_used, days_missing)."""
    frames, used, missing = [], [], []
    for date, day_events in with_flags(events).groupby("date"):
        fc_path, sel_path = lasso_paths(date, lasso_dir)
        if not (fc_path.exists() and sel_path.exists()):
            missing.append(date)
            continue
        frames.append(day_panel(day_events, pd.read_parquet(fc_path),
                                pd.read_parquet(sel_path)))
        used.append(date)
    panel = (pd.concat(frames, ignore_index=True) if frames
             else pd.DataFrame(columns=PANEL_COLUMNS))
    return panel, used, missing


# --------------------------------------------------------------------------
# Regression
# --------------------------------------------------------------------------


def bucket_dummies(h, buckets):
    """One 0/1 column per bucket; h = 0 is in none of them (the reference)."""
    return pd.DataFrame(
        {name: ((h >= lo) & (h <= hi)).astype(float) for name, (lo, hi) in buckets.items()},
        index=h.index,
    )


def bucket_support(panel, buckets):
    """Event-minutes and events behind h = 0 and each bucket (Spyros's review
    of #15): how much each coefficient rests on. A bucket with no rows has no
    coefficient."""
    rows = [{"bucket": "h=0", "event_minutes": int((panel["h"] == 0).sum()),
             "events": n_events(panel[panel["h"] == 0])}]
    for name, (lo, hi) in buckets.items():
        inside = panel["h"].between(lo, hi)
        rows.append({"bucket": name, "event_minutes": int(inside.sum()),
                     "events": n_events(panel[inside])})
    return pd.DataFrame(rows)


def _clustered(y, X, groups):
    """OLS standard errors clustered on `groups`; robust if only one group."""
    model = sm.OLS(y, X)
    if pd.Series(groups).nunique() >= 2:
        return model.fit(cov_type="cluster", cov_kwds={"groups": np.asarray(groups)})
    return model.fit(cov_type="HC1")


def regress(panel, buckets):
    """y on event-time bucket dummies with event fixed effects.

    Why fixed effects (Austin's review of #15): windows are unbalanced, since
    events near the open lose negative h and events near the close lose
    positive h. Pooled OLS then compares each bucket with an h = 0 averaged
    over a *different* set of events, so any link between an event's place in
    the session and its baseline selection rate shows up as a spurious slope in
    event time. Demeaning y and the dummies within each event compares every
    event only with its own h = 0, which is what Table VII means.

    Buckets with no observations are dropped up front and reported, rather
    than left in a rank-deficient design that statsmodels would solve with a
    pseudo-inverse and return nonsense for. Standard errors are clustered by
    year, as in the paper, and also by day as a robustness check, since with
    at most 8 year clusters the year-clustered errors are unreliable.

    Returns {bucket: (coef, se_year)} and a dict of facts about the fit,
    including the day-clustered errors and any empty buckets.
    """
    dummies = bucket_dummies(panel["h"], buckets)
    empty = [name for name in buckets if dummies[name].sum() == 0]
    dummies = dummies.drop(columns=empty)
    if dummies.shape[1] == 0:
        raise ValueError("no event-time bucket has any observations")

    events = event_ids(panel)
    y = panel["y"].astype(float)
    y = y - y.groupby(events).transform("mean")
    X = dummies - dummies.groupby(events).transform("mean")
    if np.linalg.matrix_rank(X.to_numpy()) < X.shape[1]:
        raise ValueError(f"event-time buckets {list(X.columns)} are collinear within events")

    by_year = _clustered(y, X, panel["year"])
    by_day = _clustered(y, X, panel["date"])
    n_years, n_days = panel["year"].nunique(), panel["date"].nunique()
    coefs = {name: (float(by_year.params[name]), float(by_year.bse[name]))
             for name in X.columns}
    info = {
        "n_events": n_events(panel), "n_obs": len(panel),
        "n_years": n_years, "n_days": n_days,
        "errors": (f"clustered by year ({n_years} clusters)" if n_years >= 2
                   else "robust (one year only, cannot cluster by year)"),
        "se_day": {name: float(by_day.bse[name]) for name in X.columns},
        "empty_buckets": empty,
        "support": bucket_support(panel, buckets),
        "h0_mean": float(panel.loc[panel["h"] == 0, "y"].mean()),
    }
    return coefs, info


def estimate_all(panel):
    """Fine and coarse regressions for every event group with two or more events."""
    results = {}
    for group in GROUPS:
        part = group_rows(panel, group)
        if n_events(part) < 2:
            continue
        for spec, buckets in (("fine", FINE), ("coarse", COARSE)):
            results[(group, spec)] = regress(part, buckets)
    return results


def overlap_report(events, panel):
    """How many events survive onto LASSO days, by group, and how many targets
    each minute's count is out of (Spyros's review of #12)."""
    rows = []
    for group, (label, _) in GROUPS.items():
        rows.append({"group": label,
                     "events_in_window": len(group_rows(events, group)),
                     "on_lasso_days": n_events(group_rows(panel, group))})
    targets = panel.groupby(["date", "h"] + EVENT_KEY)["targets"].first()
    return pd.DataFrame(rows), float(targets.median()) if len(targets) else 0.0


# --------------------------------------------------------------------------
# Outputs
# --------------------------------------------------------------------------


def update_estimates(path, new_rows):
    """Merge rows into replication_estimates.csv, replacing rows with the same
    key. Same contract as `update_estimates` in table_oos_fit.py (#10); once
    both are merged they can share one helper."""
    columns = ["table", "row", "column", "estimate", "se"]
    new = pd.DataFrame(new_rows, columns=columns)
    path = Path(path)
    if path.exists():
        old = pd.read_csv(path)
        keys = set(map(tuple, new[["table", "row", "column"]].to_numpy()))
        keep = [tuple(k) not in keys for k in old[["table", "row", "column"]].to_numpy()]
        new = pd.concat([old[keep], new], ignore_index=True)
    path.parent.mkdir(parents=True, exist_ok=True)
    new.to_csv(path, index=False)
    return new


def replication_rows(results):
    """The Table VII keys test_replication.py reads: the -10 <= h < 0
    coefficient for each kind of news, from the fixed-effects regression, so
    the qualitative claim is judged on within-event changes and not on where
    events sit in the session."""
    rows = []
    for kind in ("unscheduled", "scheduled"):
        if "-10<=h<0" in results.get((kind, "fine"), ({}, {}))[0]:
            coef, se = results[(kind, "fine")][0]["-10<=h<0"]
            rows.append(("VII", f"{kind}_pre10", "coef", coef, se))
    return rows


def _cell(value, se):
    return f"{value:.3f} ({se:.3f})"


def latex_table(results, sample=""):
    """Our coefficients next to the paper's, one row per bucket.

    `sample` names the window the events come from (exhibits.describe_window),
    so a table built on the update window says so in its caption.
    """
    lines = [
        "\\begin{table}[htbp]", "\\centering", "\\small",
        "\\begin{tabular}{llrr}", "\\hline",
        "News & Event time & Paper & Ours \\\\", "\\hline",
    ]
    for group, (title, paper_kind) in GROUPS.items():
        for spec, buckets in (("coarse", COARSE), ("fine", FINE)):
            paper = PAPER[(paper_kind, spec)]
            ours = results.get((group, spec), ({}, {}))[0]
            for name in buckets:
                p = _cell(*paper[name])
                if name in ours:
                    se_day = results[(group, spec)][1]["se_day"][name]
                    o = f"{_cell(*ours[name])} [{se_day:.3f}]"
                else:
                    o = "--"
                label = "$" + name.replace("<=", "\\le ").replace(">=", "\\ge ") + "$"
                lines.append(f"{title} & {label} & {p} & {o} \\\\")
        lines.append("\\hline")
    notes = []
    for (group, spec), (_, info) in results.items():
        if spec == "fine":
            notes.append(f"{GROUPS[group][0].lower()}: {info['n_events']:,} events")
    first = next(iter(results.values()))[1] if results else {"errors": "clustered by year",
                                                               "n_days": 0}
    errors = (f"{first['errors']}; in brackets, clustered by day "
              f"({first['n_days']} clusters)")
    lines += [
        "\\end{tabular}",
        "\\caption{Change in the LASSO's selection rate around 8-K news, relative to "
        "the minute of the filing ($h=0$), in selections per minute out of 250 "
        "forecasts, with event fixed effects. Standard errors in parentheses, "
        f"{errors}; with so few year clusters those are unreliable. -- marks a "
        "bucket with no observations. Paper: Ravenpack news "
        "flashes, 2005--2012, 250 targets per minute. Ours: 8-K filings on the "
        "sampled LASSO days; " + "; ".join(notes) + "."
        + (f" {sample}" if sample else "") + "}",
        "\\label{tab:news}", "\\end{table}",
    ]
    return "\n".join(lines) + "\n"


def news_panel_path(data_dir=DATA_DIR, window="paper"):
    return Path(data_dir) / exhibits.windowed_name("news_selection_panel.parquet", window)


def events_in_window(events, window):
    """The events whose filing date falls in `window`."""
    days = pd.to_datetime(events["date"]).dt.normalize()
    kept = exhibits.select_window(days.unique(), window, quiet=True)
    return events[days.isin(kept).to_numpy()]


EVENT_TIME_FIGURE = "figure_news_event_time.png"
#: Ten-minute buckets drawn over the per-minute means, matching Table VII's.
FIGURE_BUCKETS = [(-30, -21), (-20, -11), (-10, -1), (1, 10), (11, 20), (21, 30)]


def event_time_means(panel):
    """Mean selections per minute (out of 250 forecasts) by news kind and minute h."""
    return panel.groupby(["kind", "h"])["y"].mean().unstack("kind").sort_index()


def plot_event_time(panel, path, sample=""):
    """Raw selection rates around the filing minute, by news kind.

    Per-minute means are noisy, so each kind's ten-minute bucket means are
    drawn over them; Table VII is the regression version, which compares
    each event with its own filing minute instead of pooling raw averages.
    """
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    means = event_time_means(panel)
    colors = {"scheduled": "#2a78d6", "unscheduled": "#d6612a"}
    fig, ax = plt.subplots(figsize=(8, 4))
    for kind in means.columns:
        color = colors.get(kind, "grey")
        ax.plot(means.index, means[kind], color=color, alpha=0.35, linewidth=1)
        for lo, hi in FIGURE_BUCKETS:
            level = means.loc[lo:hi, kind].mean()
            ax.hlines(level, lo - 0.5, hi + 0.5, color=color, linewidth=2.2)
        ax.plot([], [], color=color, linewidth=2.2,
                label=f"{kind.capitalize()} (thin: each minute; thick: ten-minute mean)")
    ax.axvline(0, color="grey", linewidth=0.8, linestyle="--")
    ax.set_xlabel("Minutes relative to the 8-K filing (h)")
    ax.set_ylabel("Selections per minute, out of 250 forecasts")
    ax.legend(fontsize=8, frameon=False, loc="upper left")
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    fig.tight_layout()
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path, dpi=200)
    plt.close(fig)
    print(f"Wrote {path}" + (f" ({sample})" if sample else ""))
    return path


def main(argv=None):
    """Command-line entry point for Table VII: count the LASSO's selections of
    each event stock around its 8-K, regress them on event-time buckets for every
    event group, print the results next to the paper's, and write the table and
    the replication estimates."""
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--lasso-dir", type=Path, default=DATA_DIR / "lasso")
    parser.add_argument("--output-dir", type=Path, default=OUTPUT_DIR)
    exhibits.add_window_argument(parser)
    args = parser.parse_args(argv)

    events = events_in_window(with_flags(load_news_events()), args.window)
    panel, used, missing = build_panel(events, args.lasso_dir)
    print(f"LASSO output found for {len(used)} event days "
          f"({len(missing)} event days in the {args.window} window have none)")
    if panel.empty:
        print("No events on days with LASSO output; nothing to estimate.")
        return
    # The panel holds only the sampled days with at least one event.
    sample = (exhibits.describe_window(args.window, sorted(set(panel["date"])))
              .replace(" days, ", " sampled days with at least one event, ", 1))
    print(sample)
    panel.to_parquet(news_panel_path(window=args.window), index=False)
    plot_event_time(panel, Path(args.output_dir)
                    / exhibits.windowed_name(EVENT_TIME_FIGURE, args.window), sample)

    overlap, median_targets = overlap_report(events, panel)
    print("\nevents surviving onto LASSO days:")
    print(overlap.to_string(index=False))
    print(f"median targets per minute (each count is out of this many): {median_targets:.0f}")

    results = estimate_all(panel)
    for (group, spec), (coefs, info) in results.items():
        print(f"\n{GROUPS[group][0]}, {spec}: {info['n_events']:,} events, event fixed "
              f"effects, {info['errors']}, [day clusters: {info['n_days']}]")
        print(info["support"].to_string(index=False))
        if info["empty_buckets"]:
            print(f"  no observations, so no coefficient: {info['empty_buckets']}")
        for name, (coef, se) in coefs.items():
            paper = PAPER[(GROUPS[group][1], spec)][name]
            print(f"  {name:>11}: {coef:7.3f} ({se:.3f}) [{info['se_day'][name]:.3f}]"
                  f"   paper {paper[0]:7.3f} ({paper[1]:.3f})")

    args.output_dir.mkdir(parents=True, exist_ok=True)
    (args.output_dir / exhibits.windowed_name("table_news.tex", args.window)).write_text(
        latex_table(results, sample))
    update_estimates(args.output_dir / "replication_estimates.csv",
                     exhibits.suffix_rows(replication_rows(results), args.window))
    print(f"\nwritten to {args.output_dir}")


if __name__ == "__main__":
    main()
