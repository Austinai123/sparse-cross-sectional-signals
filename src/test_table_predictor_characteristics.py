"""Tests for the Table VI predictor-characteristics logit."""

import numpy as np
import pandas as pd
import pytest

import table_predictor_characteristics as tp

DAY = pd.Timestamp("2005-01-03")
SYMBOLS = [f"S{i:02d}" for i in range(6)]


def make_characteristics(symbols=SYMBOLS, siccd=None):
    n = len(symbols)
    if siccd is None:
        siccd = [2011, 2011, 3714, 3714, 6021, 6021][:n]
    return pd.DataFrame({
        "date": [DAY] * n,
        "symbol": symbols,
        "market_cap": np.arange(1.0, n + 1),
        "volume": np.arange(1.0, n + 1),
        "volatility": np.arange(1.0, n + 1),
        "spread": np.arange(float(n), 0.0, -1.0),
        "siccd": siccd,
        "mktcap_high": [i >= n / 2 for i in range(n)],
        "volume_high": [i >= n / 2 for i in range(n)],
        "volatility_high": [i >= n / 2 for i in range(n)],
        "spread_low": [i >= n / 2 for i in range(n)],
    })


def make_selected(pairs):
    return pd.DataFrame([(DAY, t, p, 1) for t, p in pairs],
                        columns=["date", "symbol", "predictor", "lag"])


# ------------------------------------------------------------ build_pairs

def test_every_target_candidate_pair_gets_a_row():
    pairs = tp.build_pairs(make_selected([("S00", "S03")]),
                           make_characteristics(), targets=["S00", "S01"])
    assert len(pairs) == 2 * len(SYMBOLS)
    assert set(pairs["target"]) == {"S00", "S01"}


def test_ever_selected_marks_only_the_chosen_pairs():
    pairs = tp.build_pairs(make_selected([("S00", "S03"), ("S01", "S05")]),
                           make_characteristics(), targets=["S00", "S01"])
    chosen = pairs[pairs[tp.DEPENDENT] == 1]
    assert set(zip(chosen["target"], chosen["predictor"])) == {("S00", "S03"),
                                                               ("S01", "S05")}


def test_three_lags_of_one_stock_collapse_to_one_indicator():
    """The paper summarises all 3 lags into a single 'ever used' dummy."""
    selected = pd.DataFrame([(DAY, "S00", "S03", lag) for lag in (1, 2, 3)],
                            columns=["date", "symbol", "predictor", "lag"])
    pairs = tp.build_pairs(selected, make_characteristics(), targets=["S00"])
    assert pairs[tp.DEPENDENT].sum() == 1


def test_a_predictor_chosen_in_one_minute_counts_for_the_whole_day():
    selected = pd.DataFrame(
        [(DAY, "S00", "S03", 1)] * 5, columns=["date", "symbol", "predictor", "lag"])
    pairs = tp.build_pairs(selected, make_characteristics(), targets=["S00"])
    assert pairs[tp.DEPENDENT].sum() == 1


def test_a_target_that_selected_nothing_still_contributes_zeros():
    """Targets come from the forecast file, so an empty target is not dropped."""
    pairs = tp.build_pairs(make_selected([("S00", "S03")]),
                           make_characteristics(), targets=["S00", "S01"])
    assert (pairs[pairs["target"] == "S01"][tp.DEPENDENT] == 0).all()
    assert len(pairs[pairs["target"] == "S01"]) == len(SYMBOLS)


def test_same_industry_uses_three_digit_sic():
    pairs = tp.build_pairs(make_selected([]), make_characteristics(),
                           targets=["S00"])
    same = pairs.set_index("predictor")["same_industry"]
    assert bool(same["S01"])     # 2011 and 2011 share 201
    assert not bool(same["S02"])  # 3714 does not


def test_same_industry_separates_codes_that_two_digits_would_merge():
    characteristics = make_characteristics(siccd=[6021, 6099, 6082, 6021, 3714, 2011])
    pairs = tp.build_pairs(make_selected([]), characteristics, targets=["S00"])
    same = pairs.set_index("predictor")["same_industry"]
    assert bool(same["S03"])      # 6021 and 6021 -> 602
    assert not bool(same["S01"])  # 6099 -> 609, same 2-digit but not 3-digit
    assert not bool(same["S02"])  # 6082 -> 608


def test_a_stock_is_in_its_own_industry():
    pairs = tp.build_pairs(make_selected([]), make_characteristics(),
                           targets=["S00"])
    assert bool(pairs.set_index("predictor")["same_industry"]["S00"])


def test_missing_sic_gives_a_missing_same_industry():
    characteristics = make_characteristics()
    characteristics.loc[1, "siccd"] = None
    pairs = tp.build_pairs(make_selected([]), characteristics, targets=["S00"])
    assert pd.isna(pairs.set_index("predictor")["same_industry"]["S01"])


def test_a_candidate_with_missing_characteristics_keeps_its_row():
    characteristics = make_characteristics()
    characteristics["mktcap_high"] = characteristics["mktcap_high"].astype("boolean")
    characteristics.loc[2, "mktcap_high"] = pd.NA
    pairs = tp.build_pairs(make_selected([("S00", "S02")]), characteristics,
                           targets=["S00"])
    row = pairs[pairs["predictor"] == "S02"].iloc[0]
    assert row[tp.DEPENDENT] == 1       # the selection is not lost
    assert pd.isna(row["mktcap_high"])  # but it drops out of the regression


# -------------------------------------------------------------- fit_logit

def planted_pairs(n_days=12, n_targets=6, n_candidates=60, effect=1.0, seed=0):
    """Pairs where `same_industry` genuinely lowers the selection probability."""
    rng = np.random.default_rng(seed)
    rows = []
    for d in range(n_days):
        date = DAY + pd.Timedelta(d, "D")
        for t in range(n_targets):
            for c in range(n_candidates):
                same = (t % 4) == (c % 4)
                big = (c % 2) == 0
                logit = -1.0 - effect * same
                probability = 1.0 / (1.0 + np.exp(-logit))
                rows.append((date, f"T{t}", f"C{c}",
                             int(rng.random() < probability), big, same))
    return pd.DataFrame(rows, columns=["date", "target", "predictor",
                                       tp.DEPENDENT, "mktcap_high",
                                       "same_industry"])


def with_all_regressors(pairs, seed=1):
    """Fill in the regressors the fixture does not plant, each varying separately.

    They must not be copies of one another: four identical columns are
    perfectly collinear and the joint regression is then unidentified, which
    is a property of the fixture rather than of the code under test.
    """
    rng = np.random.default_rng(seed)
    for name in tp.REGRESSORS:
        if name not in pairs:
            pairs[name] = rng.random(len(pairs)) < 0.5
    return pairs


def test_collinear_regressors_warn_rather_than_fail_silently():
    """An unidentified joint column must be visible, not an empty dict."""
    pairs = planted_pairs()
    pairs["volume_high"] = pairs["mktcap_high"]       # an exact copy
    with pytest.warns(RuntimeWarning, match="collinear"):
        fit = tp.fit_logit(pairs, ["mktcap_high", "volume_high"])
    assert fit == {}


def test_logit_recovers_a_planted_negative_coefficient():
    fit = tp.fit_logit(planted_pairs(effect=1.0), ["same_industry"])
    assert fit["same_industry"]["coef"] == pytest.approx(-1.0, abs=0.25)
    assert fit["same_industry"]["se"] > 0


def test_logit_finds_nothing_where_nothing_was_planted():
    fit = tp.fit_logit(planted_pairs(effect=1.0), ["mktcap_high"])
    coefficient = fit["mktcap_high"]["coef"]
    assert abs(coefficient) < 3 * fit["mktcap_high"]["se"]


def test_two_way_clustering_changes_the_standard_errors():
    """If clustering were silently ignored the two would be identical."""
    pairs = planted_pairs()
    clustered = tp.fit_logit(pairs, ["same_industry"])
    plain = tp.fit_logit(pairs, ["same_industry"], cluster_columns=())
    assert clustered["same_industry"]["se"] != pytest.approx(
        plain["same_industry"]["se"], rel=1e-6)


def test_marginal_effect_is_the_coefficient_times_mean_variance():
    """The paper's brackets: 0.046 log-odds at p=0.5 gives 1.15%."""
    fit = tp.fit_logit(planted_pairs(), ["same_industry"])
    entry = fit["same_industry"]
    assert entry["margeff_pct"] > 0                       # reported absolute
    assert entry["margeff_pct"] < abs(entry["coef"]) * 25  # bounded by coef/4


def test_a_constant_dependent_variable_returns_nothing():
    """A sample too small for anything to be selected must not fake a result."""
    pairs = planted_pairs()
    pairs[tp.DEPENDENT] = 0
    assert tp.fit_logit(pairs, ["same_industry"]) == {}


def test_a_constant_regressor_returns_nothing():
    pairs = planted_pairs()
    pairs["mktcap_high"] = True
    assert tp.fit_logit(pairs, ["mktcap_high"]) == {}


# -------------------------------------------------------------- summarize

def test_summarize_emits_single_and_joint_rows():
    pairs = with_all_regressors(planted_pairs())
    rows = tp.summarize(pairs)
    keys = {(r[1], r[2]) for r in rows}
    assert ("same_industry", "single") in keys
    assert ("same_industry", "joint") in keys
    assert ("same_industry", "single_margeff") in keys
    assert all(r[0] == "VI" for r in rows)


def test_marginal_effect_rows_carry_no_standard_error():
    pairs = with_all_regressors(planted_pairs())
    rows = tp.summarize(pairs)
    margeff = [r for r in rows if r[2].endswith("_margeff")]
    assert margeff and all(np.isnan(r[4]) for r in margeff)


def test_summarize_is_empty_when_nothing_is_identified():
    pairs = planted_pairs()
    pairs[tp.DEPENDENT] = 0
    assert tp.summarize(pairs, regressors=["same_industry"]) == []


# ------------------------------------------------------------------ latex

def test_latex_reports_the_paper_s_significant_industry_coefficient():
    pairs = with_all_regressors(planted_pairs())
    out = tp.latex_table(tp.summarize(pairs), n_days=12, n_observations=len(pairs),
                         selection_rate=0.3)
    assert "-0.046" in out        # the paper's same-industry log-odds
    assert "1.15\\%" in out       # and its marginal effect
    assert "3-digit SIC" in out
    assert out.count("\\begin{table}") == 1
