"""Checks that the transcription in paper_values.py is internally consistent.

Every printed 95% CI must equal estimate +/- 1.96 se up to rounding; a typo in
either the estimate or the se breaks this. Runs in CI (no data needed).
"""
import pytest
import paper_values as pv

ROUNDING = 0.0035


def _ci_cells():
    for key, (est, se, lo, hi) in pv.TABLE_I.items():
        if lo is not None:
            yield f"I:{key}", est, se, lo, hi
    for row, cells in pv.TABLE_II.items():
        est, se, lo, hi = cells["dr2"]
        yield f"II:{row}", est, se, lo, hi


@pytest.mark.parametrize("name,est,se,lo,hi", list(_ci_cells()), ids=lambda v: str(v))
def test_confidence_interval_matches_estimate_and_se(name, est, se, lo, hi):
    assert lo < est < hi
    assert abs((est - lo) - 1.96 * se) < ROUNDING, name
    assert abs((hi - est) - 1.96 * se) < ROUNDING, name


def test_text_numbers_agree_with_tables():
    assert pv.TABLE_II["AR(3)"]["dr2"][0] == 1.185          # p. 16 text
    assert pv.TABLE_II["Market"]["dr2"][0] == 2.469         # p. 16 text
    assert pv.TABLE_I["r2"][0] == 2.467                     # p. 15 text
    assert pv.TABLE_II["AR(3)"]["bmk_r2"][0] == 7.365       # p. 16 text


def test_table_v_buy_orders_are_about_half_of_trades():
    for col in ("LASSO", "AR3"):
        ratio = (pv.TABLE_V_AGGREGATE["buy_orders"][col]
                 / pv.TABLE_V_AGGREGATE["trades"][col])
        assert 0.48 < ratio < 0.52