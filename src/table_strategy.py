"""
Table IV of Chinco, Clark-Joseph and Ye (2019): forecast-implied strategy
performance net of trading costs (PDF Table 5, printed p. 31).

The table has two panels. The top panel is three annualized Sharpe ratios: a
buy-and-hold S&P 500 position, the LASSO-implied strategy, and the same
strategy driven by AR(3) forecasts instead. The bottom panel regresses the
LASSO strategy's daily excess returns on the market, the Fama-French (1993)
3-factor model and the Carhart (1997) 4-factor model, and reports the
annualized alpha and the factor loadings.

The strategy (PDF pp. 28-29)
----------------------------
A stock is traded in minute t only when the forecast beats the round-trip
cost, `|f_{n,t}| > sprd_{n,t}`. Among the stocks that pass, Equation (17)
weights each one by its forecast scaled by that forecast's own volatility,
normalised so the gross investment (long plus short) is one dollar:

    w_{n,t}  = (1 / sigma_{n,t}) * f_{n,t} * 1{|f_{n,t}| > sprd_{n,t}}
    omega    = w_{n,t} / sum_n' |w_{n',t}|

The absolute value in the denominator is deliberate and the paper explains
why: NYSE settlement is longer than a minute, so offsetting long and short
positions cannot be netted out at a 1-minute horizon. If no stock passes the
spread screen, every weight is zero and the strategy sits in cash.

Equation (18) is then the strategy's net return:

    r_{t+1} = sum_n { r_{n,t+1} * Sign[f_{n,t}] - sprd_{n,t} } * omega_{n,t}

Reading Equation (18): the printed equation multiplies the signed weight
`omega` by a brace that already contains `Sign[f]`, which would apply the
direction of the trade twice and make a correct short look like a loss. We
read it the way the surrounding text describes the strategy, using the
magnitude |omega| of the weight: the brace carries the direction, the weight
carries the size. Equivalently `sum_n {r_{n,t+1} - sprd_{n,t} * Sign[f_{n,t}]}
* omega_{n,t}`. With this reading `sum_n |omega| = 1`, a correct call earns
|r| less the spread, and the "successful trades" row of Table V is exactly
the count of trades with `r * Sign[f] - sprd > 0`, which is how the paper
describes it.

Choices the paper does not pin down
-----------------------------------
  * `sigma_{n,t}`, the "forecast volatility", is never defined. We use the
    trailing standard deviation of that stock's own forecast series over the
    previous `VOL_WINDOW` minutes of the same day, which uses no future data.
    Set by `--vol-window`.
  * Minute returns are compounded within a day to a daily return, and the
    riskless rate is subtracted once per day, matching the paper's "borrow $1
    at the riskless rate prior to the beginning of each trading day".
  * Annualization uses 252 trading days. Sharpe ratios are scale-invariant,
    so the "same average excess return as the S&P 500" rescaling (p. 30)
    changes only the alphas, not the Sharpe ratios.

Outputs: `_output/replication_estimates.csv` (rows merged in by key) and
`_output/table_strategy.tex`.
"""

import argparse
from pathlib import Path

import numpy as np
import pandas as pd

import benchmarks as bm
import exhibits
import paper_values as pv

VOL_WINDOW = 30         # minutes of trailing forecasts used for sigma_{n,t}
MIN_VOL_OBS = 10        # fewer trailing forecasts than this leaves sigma undefined
TRADING_DAYS = 252
FACTOR_COLUMNS = {"market": ["mkt"],
                  "3factor": ["mkt", "smb", "hml"],
                  "4factor": ["mkt", "smb", "hml", "mom"]}


def trailing_volatility(values, window=VOL_WINDOW, min_obs=MIN_VOL_OBS):
    """Standard deviation of the previous `window` entries, excluding the current one.

    Position i gets the sample standard deviation of entries
    `max(0, i-window) .. i-1`, so sigma for minute t never sees minute t's own
    forecast. Positions with fewer than `min_obs` usable predecessors get NaN
    and are therefore not traded.
    """
    values = np.asarray(values, dtype="float64")
    out = np.full(len(values), np.nan)
    for i in range(len(values)):
        past = values[max(0, i - window):i]
        past = past[np.isfinite(past)]
        if len(past) >= min_obs:
            out[i] = past.std(ddof=1)
    return out


def strategy_weights(forecast, sigma, spread):
    """Equation (17): signed portfolio weights for one minute across stocks.

    Parameters
    ----------
    forecast, sigma, spread : array
        One entry per candidate stock in this minute. `spread` is the
        round-trip cost in return units (so 0.0005 is 5 basis points).

    Returns
    -------
    numpy.ndarray
        Signed weights summing in absolute value to 1, or all zeros when no
        stock clears its spread. Stocks with a missing forecast, a missing or
        non-positive sigma, or a missing spread get weight zero.
    """
    forecast = np.asarray(forecast, dtype="float64")
    sigma = np.asarray(sigma, dtype="float64")
    spread = np.asarray(spread, dtype="float64")

    tradable = (np.isfinite(forecast) & np.isfinite(sigma) & (sigma > 0)
                & np.isfinite(spread) & (np.abs(forecast) > spread))
    raw = np.zeros(len(forecast))
    raw[tradable] = forecast[tradable] / sigma[tradable]
    gross = np.abs(raw).sum()
    if gross == 0:
        return raw
    return raw / gross


def net_minute_return(realized_next, forecast, spread, weights):
    """Equation (18): the strategy's net return for one minute.

    The brace carries the direction of the trade and `|weights|` carries its
    size; see the module docstring on reading Equation (18). Stocks with a
    zero weight contribute nothing, so a missing realised return for an
    untraded stock is harmless.
    """
    realized_next = np.asarray(realized_next, dtype="float64")
    forecast = np.asarray(forecast, dtype="float64")
    spread = np.asarray(spread, dtype="float64")
    weights = np.asarray(weights, dtype="float64")

    size = np.abs(weights)
    traded = size > 0
    if not traded.any():
        return 0.0
    payoff = realized_next[traded] * np.sign(forecast[traded]) - spread[traded]
    if not np.isfinite(payoff).all():
        # A traded stock with no realised return cannot be priced; drop it and
        # renormalise, rather than silently treating the minute as flat.
        ok = np.isfinite(payoff)
        if not ok.any():
            return 0.0
        return float((payoff[ok] * size[traded][ok]).sum() / size[traded][ok].sum())
    return float((payoff * size[traded]).sum())


def minute_trade_stats(realized_next, forecast, spread, weights):
    """Trade counts for one minute: (trades, buy orders, successful trades).

    These are the three rows of the paper's Table V top panel. They are
    produced here because they are defined by exactly the same screen that
    Equation (17) applies, so computing them anywhere else would risk the two
    tables disagreeing about what a trade is.
    """
    realized_next = np.asarray(realized_next, dtype="float64")
    forecast = np.asarray(forecast, dtype="float64")
    spread = np.asarray(spread, dtype="float64")
    traded = np.abs(np.asarray(weights, dtype="float64")) > 0

    n_trades = int(traded.sum())
    n_buys = int((traded & (forecast > 0)).sum())
    payoff = realized_next * np.sign(forecast) - spread
    n_success = int((traded & np.isfinite(payoff) & (payoff > 0)).sum())
    return n_trades, n_buys, n_success


def run_day(forecasts, spreads, forecast_column="forecast",
            vol_window=VOL_WINDOW, min_vol_obs=MIN_VOL_OBS):
    """Run the strategy over one trading day of forecasts.

    Parameters
    ----------
    forecasts : pandas.DataFrame
        Long frame with columns `symbol`, `minute`, `realized` and the column
        named by `forecast_column`. `minute` is the minute being forecast, and
        `realized` is that minute's actual return, which is the convention
        `run_lasso_day.py` writes.
    spreads : pandas.DataFrame or float
        Either a frame with `symbol` and `spread` (one constant per stock for
        the day, which is all our data supports) or a single number applied to
        every stock.
    forecast_column : str
        Lets the same code run the LASSO and the AR(3) strategies.

    Returns
    -------
    dict
        `net_return` (the day's compounded net return), `n_minutes`, and the
        summed `trades`, `buy_orders` and `successful` counts.
    """
    if isinstance(spreads, (int, float)):
        spread_by_symbol = None
        constant_spread = float(spreads)
    else:
        spread_by_symbol = spreads.set_index("symbol")["spread"]
        constant_spread = None

    frame = forecasts.sort_values(["symbol", "minute"]).copy()
    frame["sigma"] = (frame.groupby("symbol", sort=False)[forecast_column]
                      .transform(lambda s: trailing_volatility(
                          s.to_numpy(), window=vol_window, min_obs=min_vol_obs)))
    if constant_spread is not None:
        frame["spread"] = constant_spread
    else:
        frame["spread"] = frame["symbol"].map(spread_by_symbol)

    gross = 1.0
    totals = {"trades": 0, "buy_orders": 0, "successful": 0}
    minutes = 0
    for _, group in frame.groupby("minute", sort=True):
        weights = strategy_weights(group[forecast_column], group["sigma"], group["spread"])
        r = net_minute_return(group["realized"], group[forecast_column],
                              group["spread"], weights)
        gross *= 1.0 + r
        n_trades, n_buys, n_success = minute_trade_stats(
            group["realized"], group[forecast_column], group["spread"], weights)
        totals["trades"] += n_trades
        totals["buy_orders"] += n_buys
        totals["successful"] += n_success
        minutes += 1
    return {"net_return": gross - 1.0, "n_minutes": minutes, **totals}


def annualized_sharpe(excess_returns, trading_days=TRADING_DAYS):
    """Annualized Sharpe ratio of a series of daily excess returns."""
    x = np.asarray(excess_returns, dtype="float64")
    x = x[np.isfinite(x)]
    if len(x) < 2 or x.std(ddof=1) == 0:
        return np.nan
    return float(x.mean() / x.std(ddof=1) * np.sqrt(trading_days))


def sharpe_standard_error(excess_returns, trading_days=TRADING_DAYS):
    """Lo (2002) standard error of an annualized Sharpe ratio, assuming iid returns.

    `se(SR) = sqrt((1 + SR^2 / 2) / T)` on the per-period Sharpe, scaled up by
    `sqrt(trading_days)`. The paper reports no standard error for its Sharpe
    ratios because its 2,013 days make one unnecessary; at our sample size it
    is the whole story. With 96 days the standard error is about 1.6, so even
    the paper's own 1.791 would sit near one standard error from zero -- which
    is why tolerance rule 4 tests only sign and ordering.

    The iid assumption is optimistic for a minute-level strategy compounded to
    daily returns, so treat this as a lower bound on the true uncertainty.
    """
    x = np.asarray(excess_returns, dtype="float64")
    x = x[np.isfinite(x)]
    if len(x) < 2 or x.std(ddof=1) == 0:
        return np.nan
    sharpe_per_period = x.mean() / x.std(ddof=1)
    variance = (1.0 + 0.5 * sharpe_per_period ** 2) / len(x)
    return float(np.sqrt(variance) * np.sqrt(trading_days))


def scale_to_target(excess_returns, target_annual_pct=pv.SP500_EXCESS_RETURN_PCT_PER_YEAR,
                    trading_days=TRADING_DAYS):
    """Scale factor making the mean annualized excess return hit the paper's target.

    The LASSO strategy is zero-cost, so the paper is free to choose the size
    of the initial investment; it picks the size that matches the S&P 500's
    2.719% average annual excess return (p. 30) before reporting alphas.
    Returns NaN unless the mean excess return is positive, in which case the
    alphas cannot be put on the paper's scale and `summarize` reports them
    unscaled. A non-positive mean matters more than it sounds: `target /
    mean_annual` would be *negative*, and multiplying the return series by it
    reverses the sign of every daily return, so a strategy that lost money on
    every single day would be reported with an alpha of exactly +2.719% per
    year -- the target itself -- and with all its factor loadings flipped. The
    t-statistic would flip with them, so the one diagnostic meant to catch a
    worthless strategy would read positive too. There is no size of a losing
    position that earns the S&P 500's excess return; the scaling is simply
    undefined, and saying so is the only honest answer.
    """
    x = np.asarray(excess_returns, dtype="float64")
    x = x[np.isfinite(x)]
    mean_annual = x.mean() * trading_days
    target = target_annual_pct / 100.0
    if not np.isfinite(mean_annual) or mean_annual <= 0:
        return np.nan
    return float(target / mean_annual)


def factor_regression(excess_returns, factors, columns, trading_days=TRADING_DAYS):
    """Regress daily excess returns on factors; annualize the alpha.

    Parameters
    ----------
    excess_returns : pandas.Series
        Indexed by date, in decimals (0.001 = 10 basis points).
    factors : pandas.DataFrame
        Indexed by date, in decimals, with the columns named in `columns`.
    columns : list of str
        Factor columns for this specification.

    Returns
    -------
    dict
        `alpha` and `alpha_se` in percent per year, and for each factor its
        dimensionless loading and standard error. Standard errors are the
        usual OLS ones; the paper does not say it clusters this regression.
    """
    joined = pd.concat([excess_returns.rename("y"), factors[columns]], axis=1).dropna()
    if len(joined) <= len(columns) + 1:
        return {}
    y = joined["y"].to_numpy(dtype="float64")
    X = np.column_stack([np.ones(len(joined)), joined[columns].to_numpy(dtype="float64")])
    beta, *_ = np.linalg.lstsq(X, y, rcond=None)
    resid = y - X @ beta
    dof = len(joined) - X.shape[1]
    sigma2 = (resid @ resid) / dof
    cov = sigma2 * np.linalg.inv(X.T @ X)
    se = np.sqrt(np.diag(cov))

    total = ((y - y.mean()) ** 2).sum()
    r_squared = float(1.0 - (resid @ resid) / total) if total > 0 else np.nan

    out = {"alpha": float(beta[0] * trading_days * 100.0),
           "alpha_se": float(se[0] * trading_days * 100.0),
           # Scaling cancels in the ratio, so the t-statistic is the honest
           # read on whether there is any alpha at all.
           "alpha_t": float(beta[0] / se[0]) if se[0] > 0 else np.nan,
           "r_squared": r_squared,
           "n_days": int(len(joined))}
    for i, name in enumerate(columns, start=1):
        out[name] = float(beta[i])
        out[f"{name}_se"] = float(se[i])
    return out


def summarize(daily, factors, trading_days=TRADING_DAYS):
    """Turn daily strategy returns and factors into estimate rows for Table IV.

    Parameters
    ----------
    daily : pandas.DataFrame
        Indexed by date with columns `lasso`, `ar3` (net daily returns),
        `sp500` (daily total return on the index) and `rf` (daily riskless
        rate), all in decimals.
    factors : pandas.DataFrame
        Indexed by date with `mkt`, `smb`, `hml`, `mom` in decimals.

    Returns
    -------
    list of tuple
        Rows of (table, row, column, estimate, se). Sharpe ratios carry the
        Lo (2002) standard error; the paper prints none, but at 96 days it is
        the whole story, so tolerance rule 4 still tests only sign and
        ordering.
    """
    rows = []
    excess = pd.DataFrame({
        "SP500": daily["sp500"] - daily["rf"],
        "LASSO": daily["lasso"] - daily["rf"],
        "AR3": daily["ar3"] - daily["rf"],
    })
    for name in ("SP500", "LASSO", "AR3"):
        rows.append(("IV", "sharpe", name,
                     annualized_sharpe(excess[name], trading_days),
                     sharpe_standard_error(excess[name], trading_days)))
        # The three columns can rest on different numbers of days if the
        # index return or the riskless rate is missing somewhere; say so
        # rather than letting the reader assume they match.
        rows.append(("IV", "n_days", name,
                     float(np.isfinite(excess[name]).sum()), np.nan))

    scale = scale_to_target(excess["LASSO"], trading_days=trading_days)
    # NaN means the strategy's mean excess return was not positive, so the
    # paper's rescaling is undefined and the alphas below are raw. Recorded as
    # a row rather than left implicit: a raw alpha and a rescaled one are not
    # comparable, so the table has to be able to say which one it is showing.
    rows.append(("IV", "alpha_scale", "LASSO", scale, np.nan))
    scaled = excess["LASSO"] * (scale if np.isfinite(scale) else 1.0)
    for spec, columns in FACTOR_COLUMNS.items():
        fit = factor_regression(scaled, factors, columns, trading_days=trading_days)
        if not fit:
            continue
        rows.append(("IV", spec, "alpha", fit["alpha"], fit["alpha_se"]))
        rows.append(("IV", spec, "alpha_t", fit["alpha_t"], np.nan))
        rows.append(("IV", spec, "r_squared", fit["r_squared"], np.nan))
        rows.append(("IV", spec, "n_days", float(fit["n_days"]), np.nan))
        for name in columns:
            rows.append(("IV", spec, name, fit[name], fit[f"{name}_se"]))
    return rows


def latex_table(rows, n_days, spread_note, trade_note=""):
    """A self-contained LaTeX table comparing our Table IV numbers to the paper's."""
    ours = exhibits.estimate_lookup(rows)

    sharpe_rows = []
    for name, label in (("SP500", "S\\&P 500"), ("LASSO", "LASSO"), ("AR3", "AR(3)")):
        paper = pv.TABLE_IV_SHARPE[name]
        estimate, se = ours.get(("IV", "sharpe", name), (np.nan, np.nan))
        days = ours.get(("IV", "n_days", name), (np.nan, np.nan))[0]
        interval = "--"
        if not pd.isna(estimate) and not pd.isna(se):
            interval = f"[{estimate - 1.96 * se:.2f}, {estimate + 1.96 * se:.2f}]"
        sharpe_rows.append([label, f"{paper:.3f}",
                            exhibits.format_estimate(estimate, se),
                            interval,
                            "--" if pd.isna(days) else f"{days:.0f}"])
    lasso_se = ours.get(("IV", "sharpe", "LASSO"), (np.nan, np.nan))[1]
    precision = ""
    if not pd.isna(lasso_se) and lasso_se > 0:
        precision = (f" The standard error on our LASSO Sharpe ratio is "
                     f"{lasso_se:.2f}, so the paper's own "
                     f"{pv.TABLE_IV_SHARPE['LASSO']} would sit about "
                     f"{pv.TABLE_IV_SHARPE['LASSO'] / lasso_se:.1f} standard errors "
                     "from zero at this sample size.")
    sharpe = exhibits.latex_table(
        sharpe_rows,
        ["Strategy", "Sharpe (paper)", "ours (s.e.)", "95\\% interval", "days"],
        "Annualized Sharpe ratios of the forecast-implied strategies, net of trading "
        f"costs, over {n_days} sampled days. {spread_note}{trade_note} The spread "
        "applied to a day was estimated on the previous day in the sample, which "
        "under monthly sampling is about a month earlier, so it is stale as well "
        "as estimated; a day with no prior sampled session is excluded rather "
        "than scored flat. Standard "
        "errors are the Lo (2002) iid approximation, which is optimistic for a "
        "compounded minute-level strategy, so treat them as a lower bound on the "
        f"true uncertainty.{precision} Only the \\emph{{sign}} and the "
        "\\emph{ordering} of these ratios are interpretable at our sample size, "
        "per tolerance rule 4; the levels are not. Sharpe ratios are scale-invariant, "
        "so they do not depend on the size of the initial investment. The days "
        "column is reported per row because a missing index return or riskless rate "
        "can leave the three strategies on different samples.",
        "tab:strategy_sharpe")

    alpha_rows = []
    for spec, columns in FACTOR_COLUMNS.items():
        paper_spec = pv.TABLE_IV_ALPHA[spec]
        for key in ["alpha"] + columns:
            if ("IV", spec, key) not in ours:
                continue
            estimate, se = ours[("IV", spec, key)]
            paper_estimate, paper_se = paper_spec[key]
            alpha_rows.append([
                spec, key,
                exhibits.format_estimate(paper_estimate, paper_se),
                exhibits.format_estimate(estimate, se)])
        t_statistic = ours.get(("IV", spec, "alpha_t"), (np.nan, np.nan))[0]
        r_squared = ours.get(("IV", spec, "r_squared"), (np.nan, np.nan))[0]
        days = ours.get(("IV", spec, "n_days"), (np.nan, np.nan))[0]
        alpha_rows.append([spec, "alpha t-stat", "--",
                           exhibits.format_estimate(t_statistic, decimals=2)])
        alpha_rows.append([spec, "$R^2$", "--",
                           exhibits.format_estimate(r_squared, decimals=4)])
        alpha_rows.append([spec, "days", "--",
                           "--" if pd.isna(days) else f"{days:.0f}"])
    scale = ours.get(("IV", "alpha_scale", "LASSO"), (np.nan, np.nan))[0]
    if pd.isna(scale):
        scaling_note = (
            "Unlike the paper, $\\alpha$ here is \\emph{not} rescaled. The paper "
            "chooses the size of the initial investment so the strategy's average "
            "excess return equals the S\\&P 500's "
            f"{pv.SP500_EXCESS_RETURN_PCT_PER_YEAR}\\% per year, but our strategy's "
            "mean excess return is not positive, so no size of the position "
            "achieves that and the rescaling is undefined. Rescaling anyway would "
            "take a negative factor, reversing the sign of every daily return and "
            "manufacturing a positive $\\alpha$ out of a loss. The $\\alpha$ below "
            "is therefore in the strategy's own units and its level is not "
            "comparable to the paper's; the t-statistic, $R^2$ and the loadings "
            "are scale-free and remain comparable.")
    else:
        scaling_note = (
            "As in the paper, the size of the initial investment is chosen so the "
            "strategy's average excess return equals the S\\&P 500's "
            f"{pv.SP500_EXCESS_RETURN_PCT_PER_YEAR}\\% per year (a factor of "
            f"{scale:.4g}), which rescales $\\alpha$ but not the loadings, the "
            "t-statistic or the Sharpe ratio.")
    alpha = exhibits.latex_table(
        alpha_rows,
        ["Model", "Coefficient", "Paper (s.e.)", "Ours (s.e.)"],
        "Abnormal returns of the LASSO-implied strategy. $\\alpha$ is in percent "
        f"per year, factor loadings are dimensionless. {scaling_note}",
        "tab:strategy_alpha")
    return sharpe + "\n" + alpha


def spreads_for_date(spreads_all, date):
    """The `symbol`/`spread` rows a given trading day is allowed to use.

    Empty when the lagged spread file has nothing for that day, which happens
    for the first sampled session: `build_spreads.lag_one_session` drops it
    because there is no earlier session to estimate from.

    An empty result must not be handed to `run_day`. Nothing would fail: every
    spread would map to NaN, `|f| > sprd` would be False for every stock, and
    the day would come back as a well-formed flat zero with no trades -- a
    fabricated observation sitting inside the Sharpe ratio and dragging the
    reported trade rate down. `main` skips such a day instead.
    """
    rows = spreads_all[spreads_all["date"] == pd.Timestamp(date)]
    return rows[["symbol", "spread"]].reset_index(drop=True)


def trade_rate_note(daily, spreads):
    """A caption sentence giving the realised trade rate and the spread level.

    The paper's LASSO strategy trades 8.624 of 250 target stocks per minute,
    or 3.45%. Our rate should be the same order of magnitude; if it is not,
    the spread level is the first thing to suspect, so the two numbers are
    reported together as a plausibility check rather than left to the reader.
    """
    if "lasso_trades" not in daily or "minutes" not in daily:
        return ""
    possible = (daily["minutes"] * daily.get("n_targets", np.nan)).sum()
    if not np.isfinite(possible) or possible <= 0:
        traded = daily["lasso_trades"].sum()
        minutes = daily["minutes"].sum()
        rate = traded / minutes if minutes else np.nan
        rate_text = ("" if not np.isfinite(rate)
                     else f" We trade {rate:.2f} stocks per minute.")
    else:
        rate_text = (f" We trade {100 * daily['lasso_trades'].sum() / possible:.2f}\\% "
                     "of target stocks per minute.")
    paper_rate = 100 * pv.TABLE_V_AGGREGATE["trades"]["LASSO"] / pv.SAMPLE["targets_per_day"]
    mean_bps = spreads["spread"].mean() * 10_000 if len(spreads) else np.nan
    spread_text = ("" if not np.isfinite(mean_bps)
                   else f" The mean estimated spread is {mean_bps:.2f} basis points.")
    return (f"{rate_text}{spread_text} The paper trades {paper_rate:.2f}\\% of its "
            "250 targets per minute, so a rate far from that points at the spread "
            "level rather than at the forecasts.")


def main(argv=None):
    """Read forecasts, spreads and factors; write estimate rows and the LaTeX table."""
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--data-dir", default=None,
                        help="folder with lasso/, minute_panel/ and factors/")
    exhibits.add_window_argument(parser)
    parser.add_argument("--output-dir", default=None, help="folder for csv and tex output")
    parser.add_argument("--vol-window", type=int, default=VOL_WINDOW,
                        help="minutes of trailing forecasts used for sigma")
    args = parser.parse_args(argv)
    data_dir, output_dir = exhibits.resolve_dirs(args.data_dir, args.output_dir)

    import build_spreads
    import pull_factors

    factors = pull_factors.load_factors(data_dir)
    spreads_all = build_spreads.load_spreads(data_dir, args.window)

    records = []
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
        ar3 = {}
        for symbol in forecasts["symbol"].unique():
            ar3[symbol] = pd.Series(
                bm.ar3_forecasts(panel, symbol, positions),
                index=panel.index[positions])
        forecasts["ar3"] = [ar3[s].get(m, np.nan)
                            for s, m in zip(forecasts["symbol"], forecasts["minute"])]

        day_spreads = spreads_for_date(spreads_all, date)
        if day_spreads.empty:
            # Spreads are lagged a session, so the first sampled day has none.
            # Running it anyway would not fail: every spread would be NaN, the
            # |f| > sprd screen would be False everywhere, and the day would
            # come back as a well-formed flat zero with no trades -- a
            # fabricated observation inside the Sharpe ratio. Drop it instead.
            print(f"{date.date()}: no lagged spread available; skipping this day")
            continue
        lasso = run_day(forecasts, day_spreads, "forecast", vol_window=args.vol_window)
        ar3_day = run_day(forecasts, day_spreads, "ar3", vol_window=args.vol_window)
        records.append({"date": date, "n_targets": forecasts["symbol"].nunique(),
                        "lasso": lasso["net_return"],
                        "ar3": ar3_day["net_return"],
                        "lasso_trades": lasso["trades"],
                        "lasso_buy_orders": lasso["buy_orders"],
                        "lasso_successful": lasso["successful"],
                        "ar3_trades": ar3_day["trades"],
                        "minutes": lasso["n_minutes"]})
        print(f"{date.date()}: LASSO {lasso['net_return']:+.5%}, "
              f"AR(3) {ar3_day['net_return']:+.5%}, {lasso['trades']} LASSO trades")

    daily = pd.DataFrame(records).set_index("date").sort_index()
    daily = daily.join(factors[["sp500", "rf"]], how="left")
    missing = int(daily["sp500"].isna().sum() + daily["rf"].isna().sum())
    if missing:
        print(f"WARNING: {missing} day-values missing from the factor file; those "
              "days drop out of the Sharpe and the regressions")

    rows = summarize(daily, factors)
    exhibits.update_estimates(output_dir / exhibits.ESTIMATES_FILENAME,
                              exhibits.suffix_rows(rows, args.window))
    note = build_spreads.describe_source(data_dir, args.window)
    trade_note = trade_rate_note(daily, spreads_all)
    print(trade_note.replace("\\%", "%"))
    (output_dir / exhibits.windowed_name("table_strategy.tex", args.window)).write_text(
        latex_table(rows, len(daily), note, trade_note))
    daily.to_csv(output_dir / exhibits.windowed_name(
        "strategy_daily_returns.csv", args.window))
    print(f"{len(daily)} days; wrote estimates and table to {output_dir}")


if __name__ == "__main__":
    main()
