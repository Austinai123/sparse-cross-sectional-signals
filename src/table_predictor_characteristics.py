"""
Table VI of Chinco, Clark-Joseph and Ye (2019): what the LASSO's selected
predictors look like (PDF Table 7, printed p. 34).

The question is whether the LASSO is just rediscovering the lead-lag effects
already in the literature -- big stocks leading small ones (DeMiguel et al.,
2014), high-volume leading low-volume (Chordia and Swaminathan, 2000), large
firms leading small ones within an industry (Hou, 2007). The answer in the
paper is no: four firm characteristics are uncorrelated with being chosen,
and the one significant coefficient goes the *wrong* way -- the LASSO is
1.15% **less** likely to pick a stock from the same industry.

The regression (p. 32-34)
-------------------------
One observation per (day d, target stock n, candidate predictor stock n').
The paper's sample is 250 targets against all 2,191 NYSE stocks, so 547,750
observations a day. The dependent variable is

    ever_selected = 1 if stock n' was used by the LASSO as a predictor in
                      ANY of the 356 forecasts for stock n on day d

which, as the paper notes, summarises all three lags of n' into one
indicator. A logit of that on characteristics **of the predictor n'**:

    Mkt Cap > 50%ile      n' had above-median market cap on day d
    Volume > 50%ile       n' had above-median volume on day d
    Volatility > 50%ile   n' had above-median 1-minute return volatility
    Spread < 50%ile       n' had a below-median average spread
    In Same Industry      n and n' share a 3-digit SIC code

Six columns: five one-variable regressions and one with everything. Point
estimates are log-odds. Standard errors are clustered two ways, by day and by
predictor n', which `statsmodels` supports directly by passing a two-column
`groups`. Square brackets in the paper are marginal effects in percent; for a
logit the average marginal effect is `coef * mean(p * (1 - p))`, which
reproduces the paper's own numbers (0.046 x 0.25 = 1.15%).

Note the asymmetry worth keeping straight: four regressors describe the
predictor n' alone, but `same_industry` is a property of the *pair*, so it
cannot come from the characteristics table unchanged.

Choices the paper does not pin down
-----------------------------------
  * The candidate set. The paper regresses over every NYSE-listed stock,
    whether or not the LASSO could have chosen it. We use the stocks present
    in that day's minute panel, which is our equivalent of "listed and
    trading", so a stock the LASSO had no chance to pick is not counted
    against it.
  * Marginal effects are reported as absolute values, as the paper prints
    them (it shows 0.13% for a coefficient of -0.005).

Outputs: `_output/replication_estimates.csv` (rows merged in by key) and
`_output/table_predictor_characteristics.tex`.
"""

import argparse
import warnings
from pathlib import Path

import numpy as np
import pandas as pd

import build_characteristics as bc
import exhibits
import paper_values as pv

# Row order follows the paper's Table 7, top to bottom.
REGRESSORS = ["mktcap_high", "volume_high", "volatility_high", "spread_low",
              "same_industry"]
DEPENDENT = "ever_selected"

# The paper's marginal effects divided by p(1-p) = 0.25 imply a candidate is
# ever selected in roughly this share (%) of target-day pairs.
IMPLIED_EVER_SELECTED_PCT = (40.0, 50.0)


def build_pairs(selected, characteristics, targets, industry=None, candidates=None):
    """One row per (target, candidate predictor) for a single day.

    Parameters
    ----------
    selected : pandas.DataFrame
        That day's `selected_*.parquet`: `symbol` (the target n), `predictor`
        (the stock n' whose lagged return was used) and `lag`. Collapsed to
        unique (target, predictor) pairs here, which is the paper's
        "ever used ... in any of the 356 forecasts".
    characteristics : pandas.DataFrame
        One row per symbol for that day, with the boolean indicator columns
        and `siccd`.
    targets : sequence of str
        The stocks the LASSO forecast that day. Taken from the forecast file
        rather than from `selected`, so a target that happened to select
        nothing still contributes its zeros.
    industry : pandas.Series, optional
        Symbol -> industry code. Defaults to 3-digit SIC from
        `characteristics`.
    candidates : sequence of str, optional
        The stocks the LASSO could have selected from on this day, which is
        the columns of that day's minute panel. This must not default to the
        characteristics table: that is built from `universe.parquet`, the CRSP
        cross-section, and a stock with no minute data was never a candidate
        at all. Including those stocks would add rows that are zero by
        construction, and they are not a random sample -- a stock absent from
        the panel is typically small, thin and wide-spread, which is precisely
        what the regressors measure, so the structural zeros would load onto
        the coefficients and not merely the intercept. Defaults to the
        characteristics index with a warning, which is wrong for real data and
        exists only so a caller can build a pairs frame without a panel.

    Returns
    -------
    pandas.DataFrame
        Columns `target`, `predictor`, `ever_selected`, the four predictor
        characteristics and `same_industry`. Rows where the predictor is the
        target itself are excluded; see the note in the body. A candidate whose
        characteristics are missing keeps its row and its `ever_selected`
        value, with NA regressors, so the regression drops it rather than
        the trade count silently changing.
    """
    flags = characteristics.set_index("symbol")
    if industry is None:
        industry = pd.Series(bc.industry_code(characteristics).to_numpy(),
                             index=characteristics["symbol"])
    if candidates is None:
        warnings.warn(
            "build_pairs got no candidate list and is falling back to the "
            "characteristics table; pass the day's minute-panel columns, "
            "because a stock with no minute data was never selectable",
            RuntimeWarning, stacklevel=2)
        candidates = list(flags.index)
    else:
        candidates = list(dict.fromkeys(candidates))

    # A target is itself a column of the minute panel, so it appears in its own
    # candidate list. Those self-pairs are dropped: Table VI asks which *other*
    # stocks the LASSO borrows information from, and a stock's own lags are the
    # AR terms, not a cross-stock predictor -- the paper's n' is a different
    # stock throughout, and the AR(3) benchmark exists precisely to separate
    # own-lag information from the cross-section. Keeping them would also put
    # one row per target into the same-industry group, which is only a few dozen
    # rows, and whose coefficient is the paper's one significant result.
    frame = pd.DataFrame(
        [(t, p) for t in targets for p in candidates if p != t],
        columns=["target", "predictor"])

    chosen = set(zip(selected["symbol"], selected["predictor"]))
    frame[DEPENDENT] = [int((t, p) in chosen)
                        for t, p in zip(frame["target"], frame["predictor"])]

    for name in bc.INDICATORS:
        frame[name] = flags[name].reindex(frame["predictor"]).to_numpy()

    target_industry = industry.reindex(frame["target"]).to_numpy(dtype="float64")
    predictor_industry = industry.reindex(frame["predictor"]).to_numpy(dtype="float64")
    same = target_industry == predictor_industry
    frame["same_industry"] = pd.Series(
        np.where(np.isnan(target_industry) | np.isnan(predictor_industry), pd.NA, same),
        dtype="boolean")
    return frame


def fit_logit(frame, columns, cluster_columns=("date", "predictor")):
    """Logit of `ever_selected` on `columns`, with two-way clustered errors.

    Returns
    -------
    dict
        For each regressor: the log-odds coefficient, its standard error and
        the average marginal effect in percent (absolute value, as printed).
        Empty if the regression cannot be identified -- for instance when the
        dependent variable never varies, which happens on a sample too small
        for a stock ever to be selected.
    """
    import statsmodels.api as sm

    needed = list(columns) + [DEPENDENT] + [c for c in cluster_columns if c in frame]
    data = frame[needed].dropna()
    if data.empty or data[DEPENDENT].nunique() < 2:
        return {}
    for column in columns:
        if data[column].nunique() < 2:
            return {}

    y = data[DEPENDENT].to_numpy(dtype="float64")
    X = sm.add_constant(data[list(columns)].to_numpy(dtype="float64"), has_constant="add")

    # Perfect collinearity has to be caught here rather than left to the
    # optimiser: a singular design makes the fit fail in a way that is hard to
    # tell apart from "nothing was ever selected", and the joint column of
    # Table VI is exactly where two characteristics could coincide.
    if np.linalg.matrix_rank(X) < X.shape[1]:
        warnings.warn(
            f"collinear regressors {list(columns)}; the joint column cannot be "
            "identified and is left out of the table", RuntimeWarning)
        return {}

    groups = None
    available = [c for c in cluster_columns if c in data]
    if available:
        codes = [pd.factorize(data[c])[0] for c in available]
        if all(len(np.unique(c)) > 1 for c in codes):
            groups = np.column_stack(codes)

    model = sm.Logit(y, X)
    try:
        if groups is not None:
            fit = model.fit(disp=0, cov_type="cluster",
                            cov_kwds={"groups": groups, "use_correction": True})
        else:
            fit = model.fit(disp=0)
    except (np.linalg.LinAlgError, ValueError, RuntimeError) as error:
        # Separation or a failure to converge. Report it rather than returning
        # an empty dict that looks exactly like "the sample was too small".
        warnings.warn(f"logit on {list(columns)} failed: {error}", RuntimeWarning)
        return {}

    probability = fit.predict()
    scale = float(np.mean(probability * (1.0 - probability)))
    out = {}
    for i, name in enumerate(columns, start=1):
        coefficient = float(fit.params[i])
        out[name] = {
            "coef": coefficient,
            "se": float(fit.bse[i]),
            "margeff_pct": abs(coefficient * scale) * 100.0,
        }
    return out


def summarize(pairs, regressors=REGRESSORS):
    """Run the paper's six columns and emit (table, row, column, estimate, se) rows.

    Each regressor gets a `single` row from its own one-variable logit and a
    `joint` row from the regression with all five, matching the keys in
    `paper_values.TABLE_VI`. Marginal effects ride along as `*_margeff` rows
    with no standard error, since the csv carries only two numbers per key.
    """
    rows = []
    for name in regressors:
        fit = fit_logit(pairs, [name])
        if name in fit:
            rows.append(("VI", name, "single", fit[name]["coef"], fit[name]["se"]))
            rows.append(("VI", name, "single_margeff",
                         fit[name]["margeff_pct"], np.nan))

    joint = fit_logit(pairs, regressors)
    for name in regressors:
        if name in joint:
            rows.append(("VI", name, "joint", joint[name]["coef"], joint[name]["se"]))
            rows.append(("VI", name, "joint_margeff",
                         joint[name]["margeff_pct"], np.nan))
    return rows


def usable_targets(forecasts):
    """Targets with at least one finite forecast on the day.

    A target the LASSO never produced a usable forecast for was not really a
    target: it had no opportunity to select a predictor, so all of its rows
    are zeros that carry no information about which stocks the LASSO prefers,
    while still counting towards the pair total and diluting the selection
    rate.

    Returns the usable targets and how many were dropped, so the caller can
    report the drop rather than let the sample shrink quietly.
    """
    usable = forecasts.dropna(subset=["forecast"])["symbol"].unique()
    dropped = forecasts["symbol"].nunique() - len(usable)
    return usable, dropped


def sample_counts(pairs):
    """The sample sizes a reader needs to judge the two-way clustered errors.

    A logit on hundreds of thousands of rows looks precise until you notice the
    clusters: the standard errors lean on the number of days and the number of
    distinct predictors, not on the row count, and our day count is 96 against
    the paper's 2,013. Reported so nobody reads our standard errors as if they
    rested on the rows.
    """
    return {"pairs": len(pairs),
            "target_days": int(pairs.groupby("date")["target"].nunique().sum()),
            "days": int(pairs["date"].nunique()),
            "predictors": int(pairs["predictor"].nunique()),
            "selection_rate": float(pairs[DEPENDENT].mean())}


#: How each regressor reads in a caption sentence ("tilt toward ...").
PLAIN_NAMES = {
    "mktcap_high": "large stocks",
    "volume_high": "high-volume stocks",
    "volatility_high": "high-volatility stocks",
    "spread_low": "low-spread stocks",
    "same_industry": "the target's own industry",
}


def _significant(ours, name, spec, z=1.96):
    """+1 / -1 if our coefficient is significant at about 5%, else 0."""
    estimate, se = ours.get(("VI", name, spec), (np.nan, np.nan))
    if not (np.isfinite(estimate) and np.isfinite(se) and se > 0):
        return 0
    return int(np.sign(estimate)) if abs(estimate / se) >= z else 0


def characteristics_takeaway(ours, spec="joint"):
    """First sentence of the caption, from which of our joint coefficients are significant."""
    if not any(np.isfinite(ours.get(("VI", n, spec), (np.nan,))[0]) for n in REGRESSORS):
        return ""
    signs = {name: _significant(ours, name, spec) for name in REGRESSORS}
    toward = [PLAIN_NAMES.get(n, n) for n, s in signs.items() if s > 0]
    away = [PLAIN_NAMES.get(n, n) for n, s in signs.items() if s < 0]

    def listed(items):
        return items[0] if len(items) == 1 else ", ".join(items[:-1]) + " and " + items[-1]

    if not toward and not away:
        text = ("As in the paper, no characteristic is significant at 5\\% once all "
                "are controlled for jointly. ")
    else:
        clauses = ([f"away from {listed(away)}"] if away else []) + \
                  ([f"toward {listed(toward)}"] if toward else [])
        text = ("Unlike the paper, the predictors the LASSO selects differ by "
                f"characteristic: controlling for all jointly, they tilt {' and '.join(clauses)} "
                "(significant at 5\\%). ")
    paper_coef = pv.TABLE_VI["same_industry"][spec][0]
    ours_sign = signs.get("same_industry", 0)
    if ours_sign == 0:
        text += "The paper's one significant coefficient, \\texttt{same industry}, is not significant here. "
    elif ours_sign == np.sign(paper_coef):
        text += ("The paper's one significant coefficient, \\texttt{same industry}, is "
                 "significant here too, with the same sign. ")
    else:
        text += ("The paper's one significant coefficient, \\texttt{same industry}, is "
                 "significant here with the opposite sign. ")
    return text


def latex_table(rows, counts):
    """Compare our log-odds and marginal effects to the paper's, column by column."""
    targets = pv.SAMPLE["targets_per_day"]
    candidates = pv.SAMPLE["candidates_per_day"]
    ours = exhibits.estimate_lookup(rows)
    body = []
    for name in REGRESSORS:
        paper = pv.TABLE_VI[name]
        cells = [name.replace("_", " ")]
        for spec in ("single", "joint"):
            paper_coef, paper_se, paper_margeff = paper[spec]
            cells.append(exhibits.format_estimate(paper_coef, paper_se))
            cells.append(f"[{paper_margeff:.2f}\\%]")
            estimate, se = ours.get(("VI", name, spec), (np.nan, np.nan))
            cells.append(exhibits.format_estimate(estimate, se))
            margeff = ours.get(("VI", name, f"{spec}_margeff"), (np.nan, np.nan))[0]
            cells.append("--" if pd.isna(margeff) else f"[{margeff:.2f}\\%]")
        body.append(cells)

    caption = (
        characteristics_takeaway(ours)
        + "Logit of whether stock $n'$ was ever used as a predictor for target $n$ on "
        "day $d$, on characteristics of $n'$. Point estimates are log-odds; "
        "parentheses are standard errors clustered by day and by predictor; square "
        "brackets are average marginal effects in percent. \\texttt{single} is a "
        "one-variable regression, \\texttt{joint} includes all five. Industries are "
        f"3-digit SIC, as in the paper. Candidate predictors are the columns of "
        "that day's minute panel, which is the set the LASSO could actually "
        "select from; stocks in the CRSP universe with no minute data were never "
        f"candidates and are excluded. Sample: {counts['pairs']:,} target-predictor "
        f"pairs from {counts['target_days']:,} target-days over {counts['days']} "
        f"days, of which {100 * counts['selection_rate']:.2f}\\% were ever "
        f"selected, against the paper's {targets * candidates:,} pairs per day over "
        f"{pv.SAMPLE['n_days']:,} days ({targets} targets against {candidates:,} "
        "candidates). The two-way clustered standard errors "
        f"rest on {counts['days']} day clusters and {counts['predictors']:,} "
        "predictor clusters, not on the pair count, which is the binding "
        "constraint on precision here. The "
        "paper's one significant coefficient is \\texttt{same industry}, which is "
        "negative: the LASSO is less likely to pick a stock from the target's own "
        "industry, so it is not simply recovering the Hou (2007) intra-industry "
        "lead-lag effect.")
    return exhibits.latex_table(
        body,
        ["Characteristic", "Paper single", "m.e.", "Ours single", "m.e.",
         "Paper joint", "m.e.", "Ours joint", "m.e."],
        caption, "tab:predictor_characteristics")


def main(argv=None):
    """Read selections and characteristics, fit the logits, write the table."""
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--data-dir", default=None)
    exhibits.add_window_argument(parser)
    parser.add_argument("--output-dir", default=None)
    parser.add_argument("--sic-digits", type=int, default=bc.SIC_DIGITS,
                        help="SIC granularity for the same-industry dummy")
    args = parser.parse_args(argv)
    data_dir, output_dir = exhibits.resolve_dirs(args.data_dir, args.output_dir)

    characteristics_all = bc.load_characteristics(data_dir)

    frames = []
    files = sorted((data_dir / "lasso").glob("selected_*.parquet"))
    wanted = set(exhibits.select_window(
        [pd.Timestamp(p.stem.removeprefix("selected_")) for p in files], args.window))
    files = [p for p in files
             if pd.Timestamp(p.stem.removeprefix("selected_")) in wanted]
    print(exhibits.describe_window(
        args.window,
        [pd.Timestamp(p.stem.removeprefix("selected_")) for p in files]))
    if not files:
        raise SystemExit(f"no selection files in {data_dir / 'lasso'}")
    for path in files:
        stamp = path.stem.removeprefix("selected_")
        date = pd.Timestamp(stamp)
        selected = pd.read_parquet(path)
        # The forecast file is required, not optional. Falling back to the
        # symbols present in `selected` would silently drop any target that
        # selected nothing all day -- and a target that chose no predictor is
        # a real observation about what the LASSO does, not an absent one.
        # Dropping exactly the targets whose dependent variable is all zeros
        # would bias the selection rate upward, which is the opposite of the
        # candidate-set bias fixed above and just as invisible.
        forecast_file = data_dir / "lasso" / f"forecasts_{stamp}.parquet"
        if not forecast_file.exists():
            raise SystemExit(
                f"no forecast file at {forecast_file}. It defines which stocks "
                "were targets on this day; inferring targets from the selection "
                "file instead would drop every target that selected nothing and "
                "bias the selection rate upward. Run the LASSO driver for this "
                "day, or remove its selection file.")
        # A target the LASSO never produced a usable forecast for was never
        # really a target: it had no opportunity to select, so its rows are
        # zeros that say nothing about which stocks the LASSO prefers.
        forecasts = pd.read_parquet(forecast_file, columns=["symbol", "forecast"])
        targets, dropped = usable_targets(forecasts)
        if dropped:
            print(f"{date.date()}: dropped {dropped} target(s) with no valid "
                  "forecast all day")
        if len(targets) == 0:
            print(f"{date.date()}: no target had a valid forecast, skipped")
            continue

        panel_file = data_dir / "minute_panel" / f"returns_{stamp}.parquet"
        if not panel_file.exists():
            raise SystemExit(
                f"no minute panel at {panel_file}; the panel's columns are the "
                "set of stocks the LASSO could have selected from, so the pairs "
                "cannot be built without it")
        candidates = pd.read_parquet(panel_file).columns

        day_characteristics = characteristics_all[characteristics_all["date"] == date]
        if day_characteristics.empty:
            print(f"{date.date()}: no characteristics, skipped")
            continue
        industry = pd.Series(
            bc.industry_code(day_characteristics, digits=args.sic_digits).to_numpy(),
            index=day_characteristics["symbol"])
        pairs = build_pairs(selected, day_characteristics, targets,
                            industry=industry, candidates=candidates)
        pairs["date"] = date
        frames.append(pairs)
        print(f"{date.date()}: {len(pairs):,} pairs, "
              f"{pairs[DEPENDENT].mean():.2%} ever selected")

    if not frames:
        raise SystemExit("no day produced any target-predictor pairs")
    pairs = pd.concat(frames, ignore_index=True)

    rows = summarize(pairs)
    if not rows:
        raise SystemExit(
            "the logit could not be identified; with few targets the dependent "
            "variable may never vary. Check the 'ever selected' rate printed above.")
    counts = sample_counts(pairs)
    # Plausibility check asked for in review: the paper's marginal effects
    # divided by p(1-p) = 0.25 imply a candidate is ever selected in roughly
    # 40-50% of target-day pairs. A rate far outside that band means the two
    # logits are not describing comparable experiments, whatever the
    # coefficients look like.
    rate = 100 * counts["selection_rate"]
    low, high = IMPLIED_EVER_SELECTED_PCT
    print(f"ever-selected rate {rate:.2f}% against the paper's implied "
          f"{low:.0f}-{high:.0f}%"
          + ("" if low <= rate <= high else "  <-- OUTSIDE the implied band"))
    # Saved so the report can quote it; not a paper_values key, so the
    # tolerance tests never read it.
    rows.append(("VI", "ever_selected", "pct", rate, np.nan))
    print(f"{counts['target_days']:,} target-days, {counts['days']} day clusters, "
          f"{counts['predictors']:,} predictor clusters")
    exhibits.update_estimates(output_dir / exhibits.ESTIMATES_FILENAME,
                              exhibits.suffix_rows(rows, args.window))
    (output_dir / exhibits.windowed_name("table_predictor_characteristics.tex", args.window)).write_text(
        latex_table(rows, counts))
    print(f"{len(pairs):,} pairs over {pairs['date'].nunique()} days; "
          f"wrote estimates and table to {output_dir}")


if __name__ == "__main__":
    main()
