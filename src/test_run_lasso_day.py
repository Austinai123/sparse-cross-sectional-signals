"""Tests for run_lasso_day on a synthetic panel in the build_minute_panel format."""
import numpy as np
import pandas as pd
import pytest

import run_lasso_day as rd


def make_panel(n_stocks=40, n_rows=390, seed=3):
    """N x rows panel, row 0 NaN (09:30), stock S01 driven by lagged S00."""
    rng = np.random.default_rng(seed)
    idx = pd.date_range("2005-01-03 09:30", periods=n_rows, freq="min")
    R = rng.normal(scale=0.001, size=(n_rows, n_stocks))
    for s in range(2, n_rows):
        R[s, 1] = 0.9 * R[s - 1, 0] + 0.0003 * rng.normal()
    R[0, :] = np.nan
    return pd.DataFrame(R.astype("float32"), index=idx,
                        columns=[f"S{i:02d}" for i in range(n_stocks)])


def test_full_day_has_356_forecasts_10_04_to_15_59():
    panel = make_panel()
    times = rd.forecast_times(len(panel))
    assert len(times) == 356
    assert panel.index[times[0] + 1].strftime("%H:%M") == "10:04"
    assert panel.index[times[-1] + 1].strftime("%H:%M") == "15:59"


def test_targets_are_deterministic_and_seeded():
    panel = make_panel()
    a = rd.choose_targets(panel, "2005-01-03", n_targets=5)
    assert a == rd.choose_targets(panel, "2005-01-03", n_targets=5)
    assert a != rd.choose_targets(panel, "2005-01-04", n_targets=5)
    assert a != rd.choose_targets(panel, "2005-01-03", n_targets=5, seed=1)


def test_every_stock_can_be_drawn_even_one_that_never_trades():
    panel = make_panel(n_stocks=6)
    panel["S05"] = np.nan  # no returns all day
    assert rd.choose_targets(panel, "2005-01-03", n_targets=6) == [0, 1, 2, 3, 4, 5]
    assert 5 not in rd.choose_targets(panel, "2005-01-03", n_targets=6, min_returns=50)


def test_default_seed_matches_the_project_setting():
    try:
        from settings import PANEL_SAMPLE_SEED
    except ImportError:
        pytest.skip("project settings not importable here")
    assert rd.DEFAULT_SEED == PANEL_SAMPLE_SEED


def test_run_day_outputs_align_with_panel():
    panel = make_panel()
    fc, sel = rd.run_day_from_returns(panel, "2005-01-03", n_targets=2, max_minutes=3)
    assert len(fc) == 2 * 3
    assert list(fc.columns) == rd.FORECAST_COLUMNS
    assert list(sel.columns) == rd.SELECTED_COLUMNS
    row = fc.iloc[0]
    expected = panel.loc[row["minute"], row["symbol"]]
    assert row["realized"] == np.float64(expected)  # label = the return being forecast
    assert fc["n_selected"].sum() == len(sel)
    assert set(sel["predictor"]) <= set(panel.columns)
    assert set(sel["lag"]) <= {1, 2, 3}
    assert (fc["alpha_1se"] >= fc["alpha"]).all()


def test_planted_signal_is_selected():
    panel = make_panel(n_stocks=8)  # small panel so every stock is a target
    fc, sel = rd.run_day_from_returns(panel, "2005-01-03", n_targets=8, max_minutes=10)
    s01 = sel[(sel.symbol == "S01") & (sel.predictor == "S00") & (sel.lag == 1)]
    assert len(s01) >= 8
    assert (s01["coef"] > 0).all()  # S01 loads positively on lagged S00


def test_write_and_paths(tmp_path):
    panel = make_panel()
    fc, sel = rd.run_day_from_returns(panel, "2005-01-03", n_targets=1, max_minutes=2)
    fc_path, sel_path = rd.write_lasso_day(fc, sel, "2005-01-03", tmp_path)
    assert fc_path.name == "forecasts_20050103.parquet" and fc_path.exists()
    assert len(pd.read_parquet(fc_path)) == 2
    trial_fc, _ = rd.lasso_paths("2005-01-03", tmp_path, trial=True)
    assert trial_fc.parent.name == "lasso_trial" and trial_fc != fc_path


def _write_panel(tmp_path, day="2005-01-03", **kwargs):
    path = rd.panel_file(day, tmp_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    make_panel(**kwargs).to_parquet(path)


def test_trial_run_never_shadows_a_full_run(tmp_path):
    _write_panel(tmp_path, n_stocks=6)
    rd.main(["2005-01-03", "--data-dir", str(tmp_path), "--n-targets", "1", "--max-minutes", "2"])
    full_fc, _ = rd.lasso_paths("2005-01-03", tmp_path)
    trial_fc, _ = rd.lasso_paths("2005-01-03", tmp_path, trial=True)
    assert trial_fc.exists() and not full_fc.exists()  # a full run would not skip


def test_rerun_skips_only_a_day_with_both_files(tmp_path):
    _write_panel(tmp_path, n_stocks=6, n_rows=60)
    args = ["2005-01-03", "--data-dir", str(tmp_path), "--n-targets", "1"]
    rd.main(args)
    fc_path, sel_path = rd.lasso_paths("2005-01-03", tmp_path)
    assert fc_path.exists() and sel_path.exists()
    modified = fc_path.stat().st_mtime_ns
    rd.main(args)  # both files present: skipped
    assert fc_path.stat().st_mtime_ns == modified
    sel_path.unlink()
    rd.main(args)  # one file missing: recomputed
    assert sel_path.exists()


def test_panel_days_lists_available_files(tmp_path):
    folder = tmp_path / "minute_panel"
    folder.mkdir()
    for stamp in ("20050511", "20050420"):
        (folder / f"returns_{stamp}.parquet").write_bytes(b"")
    assert rd.panel_days(tmp_path) == [pd.Timestamp("2005-04-20"), pd.Timestamp("2005-05-11")]