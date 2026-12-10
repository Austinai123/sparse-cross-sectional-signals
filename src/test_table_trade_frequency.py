"""Tests for the Table V trading-frequency exhibit."""

import numpy as np
import pandas as pd
import pytest

import table_trade_frequency as tf

DAY = pd.Timestamp("2005-01-03")
SYMBOLS = ["S00", "S01", "S02", "S03"]


def make_forecasts(n_minutes=80, forecast=0.01, realized=0.02, symbols=SYMBOLS):
    """A day where every stock has the same constant forecast and outcome."""
    minutes = pd.date_range(f"{DAY.date()} 10:04", periods=n_minutes, freq="min")
    rng = np.random.default_rng(0)
    rows = []
    for symbol in symbols:
        for minute in minutes:
            # Jitter keeps the trailing volatility of the forecast positive,
            # which Equation (17) needs in order to trade at all.
            rows.append((symbol, minute, forecast * (1 + rng.normal(scale=0.01)),
                         realized))
    return pd.DataFrame(rows, columns=["symbol", "minute", "forecast", "realized"])


def make_spreads(spread=0.001, symbols=SYMBOLS):
    return pd.DataFrame({"symbol": symbols, "spread": spread})


def make_characteristics(high=("S02", "S03"), symbols=SYMBOLS):
    flags = pd.DataFrame({"symbol": symbols})
    for name in tf.CHARACTERISTICS:
        flags[name] = flags["symbol"].isin(high)
    return flags


def test_every_stock_trades_when_the_forecast_beats_the_spread():
    day = tf.day_counts(make_forecasts(), make_spreads(), make_characteristics())
    assert day["n_targets"] == 4
    # The first minutes have no trailing volatility yet, so not every minute trades.
    assert day["trades"] > 0
    assert day["trades"] <= day["n_minutes"] * day["n_targets"]


def test_nothing_trades_when_the_spread_swallows_the_forecast():
    day = tf.day_counts(make_forecasts(), make_spreads(spread=0.5),
                        make_characteristics())
    assert day["trades"] == 0
    assert day["successful"] == 0


def test_buy_orders_count_only_positive_forecasts():
    day = tf.day_counts(make_forecasts(forecast=-0.01), make_spreads(),
                        make_characteristics())
    assert day["trades"] > 0
    assert day["buy_orders"] == 0


def test_successful_trades_need_to_beat_the_spread_not_just_the_direction():
    """Right direction, move smaller than the cost: a trade, but not a success."""
    day = tf.day_counts(make_forecasts(forecast=0.01, realized=0.0005),
                        make_spreads(spread=0.001), make_characteristics())
    assert day["trades"] > 0
    assert day["successful"] == 0


def test_group_counts_sum_to_the_aggregate():
    """The paper's halves add to its aggregate row; ours must too."""
    high = ("S02", "S03")
    flags = make_characteristics(high=high)
    day = tf.day_counts(make_forecasts(), make_spreads(), flags)
    low_flags = flags.copy()
    for name in tf.CHARACTERISTICS:
        low_flags[name] = ~low_flags[name]
    low = tf.day_counts(make_forecasts(), make_spreads(), low_flags)
    assert day["trades__mktcap_high"] + low["trades__mktcap_high"] == day["trades"]


def test_a_stock_outside_every_group_still_counts_in_the_aggregate():
    flags = make_characteristics(high=())
    day = tf.day_counts(make_forecasts(), make_spreads(), flags)
    assert day["trades"] > 0
    assert day["trades__mktcap_high"] == 0


def test_a_symbol_missing_from_the_characteristics_is_not_dropped():
    flags = make_characteristics(symbols=["S00", "S01"])
    day = tf.day_counts(make_forecasts(), make_spreads(), flags)
    assert day["n_targets"] == 4
    assert day["trades__mktcap_high"] == 0  # S00, S01 are False in this fixture


# -------------------------------------------------------------- shares

def test_shares_are_per_target_per_minute():
    day = {"n_minutes": 10, "n_targets": 5, "trades": 25,
           "buy_orders": 10, "successful": 5}
    shares = tf.per_minute_shares(day)
    assert shares["trades"] == pytest.approx(0.5)
    assert shares["buy_orders"] == pytest.approx(0.2)


def test_shares_of_an_empty_day_are_empty():
    assert tf.per_minute_shares({"n_minutes": 0, "n_targets": 5}) == {}


def test_the_paper_s_counts_convert_to_comparable_shares():
    """Tolerance rule 3: ours is count/targets, the paper's is count/250."""
    import paper_values as pv
    share = pv.TABLE_V_AGGREGATE["trades"]["LASSO"] / tf.PAPER_TARGETS
    assert share == pytest.approx(8.624 / 250)
    assert 0 < share < 1


# ----------------------------------------------------------- summarize

def make_day_shares(trades=0.03, successful=0.01):
    out = {"trades": trades, "buy_orders": trades / 2, "successful": successful}
    for characteristic in tf.CHARACTERISTICS:
        out[f"trades__{characteristic}"] = trades * 0.6
        out[f"buy_orders__{characteristic}"] = trades * 0.3
        out[f"successful__{characteristic}"] = successful * 0.6
    return out


def test_summarize_emits_the_expected_table_v_keys():
    rows = tf.summarize([make_day_shares()] * 5, [make_day_shares(0.07)] * 5)
    keys = {(r[0], r[1], r[2]) for r in rows}
    assert ("V", "trades", "LASSO") in keys
    assert ("V", "trades", "AR3") in keys
    assert ("V", "successful", "mktcap_high") in keys
    assert all(r[0] == "V" for r in rows)


def test_characteristic_rows_are_lasso_only():
    """The paper's bottom panel has no AR(3) column; we must not invent one."""
    rows = tf.summarize([make_day_shares()] * 3, [make_day_shares(0.07)] * 3)
    columns_for_split = {r[2] for r in rows if r[2] in tf.CHARACTERISTICS}
    assert columns_for_split == set(tf.CHARACTERISTICS)
    lasso_trades = [r[3] for r in rows if r[1] == "trades" and r[2] == "mktcap_high"]
    assert lasso_trades == [pytest.approx(0.03 * 0.6)]  # from the LASSO days only


def test_standard_errors_come_from_variation_across_days():
    rows = tf.summarize([make_day_shares(0.02), make_day_shares(0.04)],
                        [make_day_shares(0.07)] * 2)
    estimate = [r for r in rows if r[1] == "trades" and r[2] == "LASSO"][0]
    assert estimate[3] == pytest.approx(0.03)
    assert estimate[4] > 0


def test_a_single_day_has_no_standard_error():
    rows = tf.summarize([make_day_shares()], [make_day_shares()])
    estimate = [r for r in rows if r[1] == "trades" and r[2] == "LASSO"][0]
    assert np.isnan(estimate[4])


def test_mean_and_se_ignores_missing_days():
    mean, se = tf.mean_and_se([0.02, np.nan, 0.04])
    assert mean == pytest.approx(0.03)
    assert np.isfinite(se)


# --------------------------------------------------------------- latex

def test_latex_shows_the_paper_count_and_both_shares():
    rows = tf.summarize([make_day_shares()] * 4, [make_day_shares(0.07)] * 4)
    out = tf.latex_table(rows, n_days=4, n_targets=5.0)
    assert "17.643" in out            # the paper's AR(3) trade count
    assert f"{8.624 / 250:.4f}" in out  # the implied paper share
    assert "tolerance rule 3" in out
    assert out.count("\\begin{table}") == 2


# ------------- missing vs zero, all the way to the table (review follow-up)

def all_na_characteristics(column="spread_low", symbols=SYMBOLS):
    """What build_characteristics emits when `column` was constant that day.

    `median_split` refuses to split a constant characteristic, so every stock
    gets pd.NA rather than being swept into one half.
    """
    flags = pd.DataFrame({"symbol": symbols})
    for name in tf.CHARACTERISTICS:
        flags[name] = pd.Series([True, True, False, False][:len(symbols)],
                                dtype="boolean")
    flags[column] = pd.Series([pd.NA] * len(symbols), dtype="boolean")
    return flags


def test_an_all_na_indicator_gives_an_undefined_count_not_zero():
    """The whole point: "we could not tell" must not read as "never happened"."""
    day = tf.day_counts(make_forecasts(), make_spreads(), all_na_characteristics())
    assert day["trades"] > 0                       # the day did trade
    assert np.isnan(day["trades__spread_low"])     # but the split is undefined
    assert day["trades__mktcap_high"] > 0          # other splits are unaffected


def test_a_partially_missing_indicator_still_counts():
    """One unclassified stock is not the same as an undefined split."""
    flags = make_characteristics(high=("S02", "S03"))
    flags["mktcap_high"] = pd.Series([True, pd.NA, True, False], dtype="boolean")
    day = tf.day_counts(make_forecasts(), make_spreads(), flags)
    assert day["trades__mktcap_high"] > 0
    assert not np.isnan(day["trades__mktcap_high"])


def test_undefined_counts_stay_undefined_through_the_shares():
    day = tf.day_counts(make_forecasts(), make_spreads(), all_na_characteristics())
    shares = tf.per_minute_shares(day)
    assert np.isnan(shares["trades__spread_low"])
    assert shares["trades"] > 0


def test_summarize_reports_an_undefined_group_as_missing():
    day = tf.per_minute_shares(
        tf.day_counts(make_forecasts(), make_spreads(), all_na_characteristics()))
    rows = {(r[1], r[2]): r[3] for r in tf.summarize([day] * 3, [day] * 3)}
    assert np.isnan(rows[("trades", "spread_low")])
    assert rows[("trades", "mktcap_high")] > 0


def test_a_day_with_no_split_drops_out_of_the_average():
    """A defined day and an undefined day must average to the defined one."""
    good = tf.per_minute_shares(
        tf.day_counts(make_forecasts(), make_spreads(), make_characteristics()))
    bad = tf.per_minute_shares(
        tf.day_counts(make_forecasts(), make_spreads(), all_na_characteristics()))
    rows = {(r[1], r[2]): r[3] for r in tf.summarize([good, bad], [good, bad])}
    assert rows[("trades", "spread_low")] == pytest.approx(
        good["trades__spread_low"])


def test_the_rendered_table_shows_a_dash_not_a_zero():
    """End to end: an undefined group must print as -- in the LaTeX output."""
    day = tf.per_minute_shares(
        tf.day_counts(make_forecasts(), make_spreads(), all_na_characteristics()))
    out = tf.latex_table(tf.summarize([day] * 3, [day] * 3), n_days=3, n_targets=4.0)
    spread_lines = [line for line in out.splitlines()
                    if line.startswith("trades & spread low")]
    assert len(spread_lines) == 1
    assert spread_lines[0].rstrip(" \\").endswith("--")
    assert "0.0000" not in spread_lines[0]
    # and a defined group on the same table still prints a number
    mktcap_line = [line for line in out.splitlines()
                   if line.startswith("trades & mktcap high")][0]
    assert not mktcap_line.rstrip(" \\").endswith("--")
