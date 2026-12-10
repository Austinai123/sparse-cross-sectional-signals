"""
Table V of Chinco, Clark-Joseph and Ye (2019): how often the forecast-implied
strategies trade (PDF Table 6, printed p. 32).

Two panels. The top panel counts, per minute, the trades the LASSO- and
AR(3)-implied strategies make: how many trades, how many of those are buy
orders, and how many made money after the spread. The paper's headline is
that AR(3) trades about twice as often as the LASSO (17.643 vs 8.624 per
minute) and still loses money, which is the companion fact to Table IV. The
bottom panel splits the LASSO strategy's trades by firm characteristic and
shows it is more active in large, liquid, frequently traded stocks.

What counts as a trade
----------------------
Exactly what Equation (17) says is traded: a stock whose forecast beats its
spread, `|f| > sprd`. That screen is not re-implemented here -- the counts
come from `table_strategy.minute_trade_stats`, which is the same function the
Table IV returns are built from, so the two tables cannot disagree about what
a trade is. A trade is "successful" when `r * Sign[f] - sprd > 0`.

Counts versus shares
--------------------
The paper's numbers are counts per minute out of 250 target stocks. We draw
far fewer targets per day, so a raw count is not comparable; tolerance rule 3
in `docs_src/TOLERANCES.md` compares **shares** instead, paper count / 250
against our count / number of targets. Everything written to
`replication_estimates.csv` is therefore a share, and the LaTeX table prints
the paper's count, the implied paper share and our share side by side.

The characteristic split uses the same denominator as the aggregate -- all
targets, not just those in the group -- so that the high and low halves still
add up to the aggregate row, as they do in the paper (5.188 of 8.624 trades
happen in above-median market-cap stocks).

Outputs: `_output/replication_estimates.csv` (rows merged in by key) and
`_output/table_trade_frequency.tex`.
"""

import argparse
from pathlib import Path

import numpy as np
import pandas as pd

import benchmarks as bm
import build_characteristics as bc
import exhibits
import paper_values as pv
import table_strategy as ts

METRICS = ["trades", "buy_orders", "successful"]
PAPER_TARGETS = pv.SAMPLE["targets_per_day"]
CHARACTERISTICS = list(bc.INDICATORS)


def day_counts(forecasts, spreads, characteristics, forecast_column="forecast",
               vol_window=ts.VOL_WINDOW):
    """Trade counts for one day, in total and within each characteristic group.

    Parameters
    ----------
    forecasts : pandas.DataFrame
        One day of `symbol`, `minute`, `realized` and `forecast_column`.
    spreads : pandas.DataFrame
        `symbol`, `spread` for that day.
    characteristics : pandas.DataFrame
        One row per symbol for that day, with the boolean indicator columns.
        A symbol missing from this frame is still traded and still counted in
        the aggregate; it is simply absent from every group.

    Returns
    -------
    dict
        `n_minutes`, `n_targets`, the three aggregate counts, and
        `<metric>__<characteristic>` for each group.
    """
    spread_by_symbol = spreads.set_index("symbol")["spread"]
    flags = characteristics.set_index("symbol")

    frame = forecasts.sort_values(["symbol", "minute"]).copy()
    frame["sigma"] = (frame.groupby("symbol", sort=False)[forecast_column]
                      .transform(lambda s: ts.trailing_volatility(
                          s.to_numpy(), window=vol_window)))
    frame["spread"] = frame["symbol"].map(spread_by_symbol)

    # Two different kinds of missing indicator, which must not be conflated:
    #
    #   * the whole column is NA for this day, because the characteristic was
    #     constant and `build_characteristics.median_split` refused to invent a
    #     split. There is no group to count, so the count is undefined (NaN)
    #     and the day drops out of the cross-day mean.
    #   * a single stock is NA, because it is absent from the characteristics
    #     file or lacks that input. It belongs to no group, but the group count
    #     is still meaningful, so it is treated as False below.
    #
    # Returning 0 in the first case would report a confident "the LASSO never
    # trades liquid stocks" when the truth is "we could not tell which stocks
    # were liquid". `build_spreads.py --method constant` produces exactly that.
    usable = {c: c in flags.columns and bool(flags[c].notna().any())
              for c in CHARACTERISTICS}

    totals = {metric: 0 for metric in METRICS}
    by_group = {f"{m}__{c}": (0 if usable[c] else np.nan)
                for m in METRICS for c in CHARACTERISTICS}
    minutes = 0

    for _, group in frame.groupby("minute", sort=True):
        weights = ts.strategy_weights(group[forecast_column], group["sigma"],
                                      group["spread"])
        traded = np.abs(weights) > 0
        if traded.any():
            counts = ts.minute_trade_stats(group["realized"], group[forecast_column],
                                           group["spread"], weights)
            for metric, value in zip(METRICS, counts):
                totals[metric] += value

            # Per-stock success, so trades can be attributed to groups.
            payoff = (group["realized"].to_numpy() * np.sign(group[forecast_column].to_numpy())
                      - group["spread"].to_numpy())
            is_buy = group[forecast_column].to_numpy() > 0
            is_success = np.isfinite(payoff) & (payoff > 0)
            symbols = group["symbol"].to_numpy()
            for characteristic in CHARACTERISTICS:
                if not usable[characteristic]:
                    continue
                # Here NA means this one stock is unclassified, not that the
                # split is undefined, so it belongs to no group and the count
                # stands. The all-NA case was excluded by `usable` above.
                membership = (flags[characteristic].reindex(symbols)
                              .astype("boolean").fillna(False))
                member = traded & membership.to_numpy(dtype=bool)
                by_group[f"trades__{characteristic}"] += int(member.sum())
                by_group[f"buy_orders__{characteristic}"] += int((member & is_buy).sum())
                by_group[f"successful__{characteristic}"] += int((member & is_success).sum())
        minutes += 1

    return {"n_minutes": minutes, "n_targets": frame["symbol"].nunique(),
            **totals, **by_group}


def per_minute_shares(day):
    """Convert one day's counts into shares of targets traded per minute."""
    if day["n_minutes"] == 0 or day["n_targets"] == 0:
        return {}
    scale = day["n_minutes"] * day["n_targets"]
    out = {metric: day[metric] / scale for metric in METRICS}
    for metric in METRICS:
        for characteristic in CHARACTERISTICS:
            key = f"{metric}__{characteristic}"
            if key in day:
                out[key] = day[key] / scale
    return out


def mean_and_se(values):
    """Mean across days and its standard error, the unit of variation here."""
    values = np.asarray([v for v in values if np.isfinite(v)], dtype="float64")
    if len(values) == 0:
        return np.nan, np.nan
    if len(values) == 1:
        return float(values[0]), np.nan
    return float(values.mean()), float(values.std(ddof=1) / np.sqrt(len(values)))


def summarize(lasso_days, ar3_days):
    """Turn per-day shares into (table, row, column, estimate, se) rows.

    Aggregate rows use columns `LASSO` and `AR3`; characteristic rows use the
    characteristic name as the column and are LASSO-only, matching
    `paper_values.TABLE_V_AGGREGATE` and `TABLE_V_BY_CHARACTERISTIC`.
    """
    rows = []
    for metric in METRICS:
        for label, days in (("LASSO", lasso_days), ("AR3", ar3_days)):
            estimate, se = mean_and_se([d.get(metric, np.nan) for d in days])
            rows.append(("V", metric, label, estimate, se))
        for characteristic in CHARACTERISTICS:
            key = f"{metric}__{characteristic}"
            estimate, se = mean_and_se([d.get(key, np.nan) for d in lasso_days])
            rows.append(("V", metric, characteristic, estimate, se))
    return rows


def _often(ratio):
    return ("far more often than" if ratio >= 1.5 else "more often than" if ratio > 1.1
            else "about as often as" if ratio >= 0.9 else "less often than")


def frequency_takeaway(ours):
    """First sentence of the aggregate caption, computed from our shares."""
    parts = []
    for label, name in (("LASSO", "LASSO"), ("AR3", "AR(3)")):
        share, _ = ours.get(("V", "trades", label), (np.nan, np.nan))
        paper = pv.TABLE_V_AGGREGATE["trades"][label] / PAPER_TARGETS
        if np.isfinite(share):
            parts.append((name, share, paper))
    if not parts:
        return ""
    lead = parts[0]
    text = (f"Our {lead[0]} strategy trades {_often(lead[1] / lead[2])} the paper's: "
            + "; ".join(f"{n} {100 * s:.1f}\\% of targets a minute against "
                        f"{100 * p:.1f}\\% ({s / p:.1f} times)" for n, s, p in parts) + ". ")
    won, _ = ours.get(("V", "successful", "LASSO"), (np.nan, np.nan))
    if np.isfinite(won) and lead[1] > 0:
        agg = pv.TABLE_V_AGGREGATE
        text += (f"The share of LASSO trades that succeed is {100 * won / lead[1]:.0f}\\%, "
                 f"against the paper's {100 * agg['successful']['LASSO'] / agg['trades']['LASSO']:.0f}\\%. ")
    return text


def split_takeaway(ours, tolerance=5.0):
    """First sentence of the split caption: shares of LASSO trades per half, against the paper's."""
    total, _ = ours.get(("V", "trades", "LASSO"), (np.nan, np.nan))
    if not np.isfinite(total) or total <= 0:
        return ""
    paper_total = pv.TABLE_V_AGGREGATE["trades"]["LASSO"]
    gaps = {}
    for group, count in pv.TABLE_V_BY_CHARACTERISTIC["trades"].items():
        share, _ = ours.get(("V", "trades", group), (np.nan, np.nan))
        if np.isfinite(share):
            gaps[group] = (100 * share / total, 100 * count / paper_total)
    if not gaps:
        return ""
    off = {g: v for g, v in gaps.items() if abs(v[0] - v[1]) >= tolerance}
    if not off:
        return (f"As shares of all LASSO trades, every half is within {tolerance:.0f} "
                "points of the paper's, so trades tilt toward the same stocks. ")
    detail = "; ".join(f"\\texttt{{{g.replace('_', chr(92) + '_')}}} {o:.0f}\\% against {p:.0f}\\%"
                       for g, (o, p) in off.items())
    return (f"As shares of all LASSO trades, the halves are within {tolerance:.0f} points "
            f"of the paper's except {detail}. ")


def latex_table(rows, n_days, n_targets):
    """Compare our shares to the paper's, converting the paper's counts to shares."""
    ours = exhibits.estimate_lookup(rows)

    aggregate = []
    for metric in METRICS:
        paper = pv.TABLE_V_AGGREGATE[metric]
        cells = [metric.replace("_", " ")]
        for label in ("LASSO", "AR3"):
            count = paper[label]
            estimate, se = ours.get(("V", metric, label), (np.nan, np.nan))
            cells += [f"{count:.3f}", f"{count / PAPER_TARGETS:.4f}",
                      exhibits.format_estimate(estimate, se, decimals=4)]
        aggregate.append(cells)
    top = exhibits.latex_table(
        aggregate,
        ["Metric", "LASSO \\#/min", "paper share", "our share",
         "AR(3) \\#/min", "paper share", "our share"],
        frequency_takeaway(ours)
        + "Trading frequency of the forecast-implied strategies. The paper's counts "
        f"are out of {PAPER_TARGETS} target stocks per day; ours are out of "
        f"{n_targets:.0f} on average, so per tolerance rule 3 the comparison is of "
        f"shares (count divided by targets), not counts. {n_days} sampled days. "
        "A trade is a stock whose forecast exceeds its spread; it is successful "
        "when the realised move in the forecast direction exceeds the spread.",
        "tab:trade_frequency")

    split = []
    for metric in METRICS:
        paper = pv.TABLE_V_BY_CHARACTERISTIC[metric]
        for characteristic in CHARACTERISTICS:
            if characteristic not in paper:
                continue
            count = paper[characteristic]
            estimate, se = ours.get(("V", metric, characteristic), (np.nan, np.nan))
            split.append([metric.replace("_", " "), characteristic.replace("_", " "),
                          f"{count:.3f}", f"{count / PAPER_TARGETS:.4f}",
                          exhibits.format_estimate(estimate, se, decimals=4)])
    bottom = exhibits.latex_table(
        split,
        ["Metric", "Group", "Paper \\#/min", "paper share", "our share"],
        split_takeaway(ours)
        + "LASSO-implied trades by firm characteristic. Groups are median splits "
        "taken within each day; \\texttt{spread\\_low} is the liquid half, the "
        "others are the upper half. The denominator is all targets, not just the "
        "group, so the two halves of a split add to the aggregate row above. "
        "Spreads are estimated, not quoted; see \\texttt{build\\_spreads.py}.",
        "tab:trade_frequency_split")
    return top + "\n" + bottom


def main(argv=None):
    """Read forecasts, spreads and characteristics; write estimates and the table."""
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--data-dir", default=None)
    exhibits.add_window_argument(parser)
    parser.add_argument("--output-dir", default=None)
    parser.add_argument("--vol-window", type=int, default=ts.VOL_WINDOW)
    args = parser.parse_args(argv)
    data_dir, output_dir = exhibits.resolve_dirs(args.data_dir, args.output_dir)

    import build_spreads

    spreads_all = build_spreads.load_spreads(data_dir, args.window)
    characteristics_all = bc.load_characteristics(data_dir)

    lasso_days, ar3_days, target_counts = [], [], []
    files = sorted((data_dir / "lasso").glob("forecasts_*.parquet"))
    wanted = set(exhibits.select_window(
        [pd.Timestamp(p.stem.removeprefix("forecasts_")) for p in files], args.window))
    files = [p for p in files
             if pd.Timestamp(p.stem.removeprefix("forecasts_")) in wanted]
    print(exhibits.describe_window(
        args.window,
        [pd.Timestamp(p.stem.removeprefix("forecasts_")) for p in files]))
    if not files:
        raise SystemExit(f"no forecast files in {data_dir / 'lasso'}")
    for path in files:
        stamp = path.stem.removeprefix("forecasts_")
        date = pd.Timestamp(stamp)
        forecasts = pd.read_parquet(path)
        panel = pd.read_parquet(data_dir / "minute_panel" / f"returns_{stamp}.parquet")

        positions = panel.index.get_indexer(forecasts["minute"].unique())
        ar3 = {s: pd.Series(bm.ar3_forecasts(panel, s, positions),
                            index=panel.index[positions])
               for s in forecasts["symbol"].unique()}
        forecasts["ar3"] = [ar3[s].get(m, np.nan)
                            for s, m in zip(forecasts["symbol"], forecasts["minute"])]

        day_spreads = spreads_all[spreads_all["date"] == date][["symbol", "spread"]]
        day_characteristics = characteristics_all[characteristics_all["date"] == date]

        lasso = day_counts(forecasts, day_spreads, day_characteristics,
                           "forecast", args.vol_window)
        ar3_day = day_counts(forecasts, day_spreads, day_characteristics,
                             "ar3", args.vol_window)
        lasso_days.append(per_minute_shares(lasso))
        ar3_days.append(per_minute_shares(ar3_day))
        target_counts.append(lasso["n_targets"])
        print(f"{date.date()}: LASSO {lasso['trades']} trades, "
              f"AR(3) {ar3_day['trades']} trades over {lasso['n_minutes']} minutes")

    rows = summarize(lasso_days, ar3_days)
    exhibits.update_estimates(output_dir / exhibits.ESTIMATES_FILENAME,
                              exhibits.suffix_rows(rows, args.window))
    (output_dir / exhibits.windowed_name("table_trade_frequency.tex", args.window)).write_text(
        latex_table(rows, len(lasso_days), float(np.mean(target_counts))))
    print(f"{len(lasso_days)} days; wrote estimates and table to {output_dir}")


if __name__ == "__main__":
    main()
