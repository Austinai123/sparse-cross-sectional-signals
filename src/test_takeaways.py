"""
Tests for the takeaway sentences that open the generated tables' captions.

Each takeaway is computed from the exhibit's own results, so it must say what
the numbers say and change when they change. These tests feed planted numbers
in and check the sentence that comes out.
"""

import numpy as np
import pandas as pd

import paper_values as pv


def test_attrition_takeaway_orders_screens_by_what_they_remove():
    from table_universe_attrition import takeaway

    attrition = pd.DataFrame({
        "step": ["NYSE-listed stock-days (CRSP)", "Common shares, ADRs and closed-end funds",
                 "Previous close >= $5", "Has a CRSP ticker", "Matched to a TAQ symbol"],
        "stock_days": [1000, 900, 600, 600, 590],
        "stocks": [10, 9, 6, 6, 5],
        "dropped": [0, 100, 300, 0, 10],
        "pct_dropped": [0.0, 10.0, 33.3, 0.0, 1.7],
    })
    text = takeaway(attrition)
    assert text.startswith("The \\$5 price screen removes 33.3\\%")
    assert text.index("security-type") < text.index("TAQ-match")
    assert "CRSP-ticker" not in text  # removed nothing
    assert "59\\% of NYSE-listed stock-days survive" in text


def _lookup(**cells):
    return {key: (value, se) for key, (value, se) in cells.items()}


def test_trade_frequency_takeaway_states_both_multiples_and_success_rates():
    from table_trade_frequency import PAPER_TARGETS, frequency_takeaway

    paper = pv.TABLE_V_AGGREGATE
    ours = {
        ("V", "trades", "LASSO"): (4 * paper["trades"]["LASSO"] / PAPER_TARGETS, 0.01),
        ("V", "trades", "AR3"): (paper["trades"]["AR3"] / PAPER_TARGETS, 0.01),
        ("V", "successful", "LASSO"): (paper["successful"]["LASSO"] / PAPER_TARGETS, 0.01),
    }
    text = frequency_takeaway(ours)
    assert "far more often" in text and "(4.0 times)" in text and "(1.0 times)" in text
    assert "succeed" in text


def test_split_takeaway_names_only_the_halves_that_differ():
    from table_trade_frequency import split_takeaway

    paper = pv.TABLE_V_AGGREGATE["trades"]["LASSO"]
    ours = {("V", "trades", "LASSO"): (1.0, 0.1)}
    for group, count in pv.TABLE_V_BY_CHARACTERISTIC["trades"].items():
        ours[("V", "trades", group)] = (count / paper, 0.1)  # same shares as the paper
    assert "every half is within" in split_takeaway(ours)
    ours[("V", "trades", "volume_high")] = (0.95, 0.1)
    text = split_takeaway(ours)
    assert "volume" in text and "except" in text and "mktcap" not in text


def test_characteristics_takeaway_reads_significance_and_same_industry():
    from table_predictor_characteristics import REGRESSORS, characteristics_takeaway

    ours = {("VI", name, "joint"): (0.0, 1.0) for name in REGRESSORS}
    assert characteristics_takeaway(ours).startswith("As in the paper, no characteristic")

    ours[("VI", "mktcap_high", "joint")] = (-0.2, 0.02)
    ours[("VI", "volatility_high", "joint")] = (0.1, 0.02)
    text = characteristics_takeaway(ours)
    assert "away from large stocks" in text and "toward high-volatility stocks" in text
    assert "is not significant here" in text

    ours[("VI", "same_industry", "joint")] = (np.sign(pv.TABLE_VI["same_industry"]["joint"][0]) * 0.1, 0.01)
    assert "with the same sign" in characteristics_takeaway(ours)


def test_influence_takeaway_reports_persistence_and_its_drop():
    from table_influence import takeaway

    def summary(rows):
        return pd.DataFrame(rows, columns=["model", "term", "coefficient", "se"])

    summaries = {
        "influence_characteristics": summary([
            ("current", "market_cap_rank", -0.2, 0.02),
            ("current", "volume_rank", 0.01, 0.02),
            ("next_unadjusted", "influence_rank", 0.10, 0.01),
            ("next_adjusted", "influence_rank", 0.08, 0.01),
        ]),
        "influence_robustness": summary([("next_adjusted", "influence_rank", 0.07, 0.01)]),
    }
    text = takeaway(summaries)
    assert "influential stocks are smaller" in text and "volume" not in text
    assert "significant in every column" in text
    assert "lower it by 20\\%" in text


def test_coverage_takeaway_names_the_extremes():
    from table_panel_summary import coverage_takeaway

    summary = pd.DataFrame({"Stocks/day": [1500.0, 1200.0, 1300.0],
                            "Minutes traded (\\%)": [70.0, 88.0, 75.0]},
                           index=pd.Index([2005, 2009, 2012], name="year"))
    text = coverage_takeaway(summary)
    assert "1,200 to 1,500 stocks" in text and "fewest in 2009" in text
    assert "70\\% to 88\\%" in text and "most in 2009" in text


def test_news_event_time_figure_is_drawn(tmp_path):
    from table_news import event_time_means, plot_event_time

    h = np.arange(-30, 31)
    panel = pd.DataFrame({
        "kind": np.repeat(["scheduled", "unscheduled"], len(h)),
        "h": np.tile(h, 2),
        "y": np.r_[np.ones(len(h)), np.where((h >= -10) & (h < 0), 3.0, 1.0)],
    })
    means = event_time_means(panel)
    assert means.loc[-5, "unscheduled"] == 3.0 and means.loc[-5, "scheduled"] == 1.0
    path = plot_event_time(panel, tmp_path / "figure_news_event_time.png")
    assert path.exists() and path.stat().st_size > 0
