"""Unit tests for validation_exhibits.py, which reports what the validation found.

The validation tests decide pass or fail on the real data; this module only
tabulates. These tests check, on made-up data, the two places it could
mislead: the volume ratios it describes, and the verdicts it prints, which must
say a check fails when its result is outside the test's tolerance.
"""

import pandas as pd

import validation_exhibits as ve


def coverage_and_universe():
    """Four stock-days: one normal, one rounding excess, one collision and one
    CRSP recorded no volume for, across a paper day and a 2024 day."""
    days = pd.to_datetime(["2005-01-05", "2005-01-05", "2024-01-05", "2024-01-05"])
    coverage = pd.DataFrame({"date": days, "symbol": ["A", "B", "C", "D"],
                             "volume": [950.0, 650.0, 50_000.0, 10.0]})
    universe = pd.DataFrame({"date": days, "symbol": ["A", "B", "C", "D"],
                             "permno": [1, 2, 3, 4], "volume": [1_000.0, 600.0, 1_000.0, 0.0]})
    return coverage, universe


def test_ratios_describe_rounding_and_collisions_by_window():
    ratios = ve.volume_ratios(*coverage_and_universe())
    assert set(ratios["symbol"]) == {"A", "B", "C"}, "no ratio exists without CRSP volume"
    assert dict(zip(ratios["symbol"], ratios["window"])) == {
        "A": "paper", "B": "paper", "C": "update"}

    summary = ve.describe_ratios(ratios)
    assert summary["paper"]["above"] == 1 and summary["paper"]["above_by_rounding"] == 1
    assert summary["update"]["above"] == 1 and summary["update"]["above_by_rounding"] == 0
    assert list(ve.far_above(ratios)["symbol"]) == ["C"]
    assert ve.collision_names(ve.far_above(ratios)) == "C in 2024"


def checks(median):
    """Inputs for validation_rows with every result inside its tolerance,
    except the reference day's median volume ratio, which is `median`."""
    reference = {"stocks": 100, "above": 0, "unnamed_above": 0, "named": [],
                 "median": median, "within": 0.95, "found": 1.0,
                 "ibm_taq_open": 98.97, "ibm_crsp_open": 98.97}
    screens = {"per_day": 2_000, "days_present": 10, "trading_days": 10, "min_nearby": 0.95,
               "shares": {"Previous close >= $5": 0.05, "Has a CRSP ticker": 0.0,
                          "Matched to a TAQ symbol": 0.02}}
    coverage = {"min_share": 0.8, "days": 10}
    edgar = {"checked": 100, "exact": 100, "share": 1.0}
    empty = pd.DataFrame(columns=["date", "symbol"])
    return ve.validation_rows(reference, screens, coverage, edgar, {}, empty)


def test_a_result_outside_its_tolerance_is_printed_as_failing():
    passing = checks(median=0.95)
    assert all(row.passes for row in passing if row.passes is not None)

    failing = checks(median=0.5)
    verdicts = {row.check: row.passes for row in failing}
    assert verdicts["Median TAQ to CRSP volume ratio, same day"] is False
    assert "\\textbf{no}" in ve.latex_validation_table(failing, "A caption.")
