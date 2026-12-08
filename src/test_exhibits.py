"""Tests for the shared exhibit plumbing."""

import pandas as pd
import pytest

import exhibits


def test_update_estimates_creates_the_file_and_its_folder(tmp_path):
    path = tmp_path / "nested" / "replication_estimates.csv"
    exhibits.update_estimates(path, [("IV", "sharpe", "LASSO", 1.2, None)])
    assert path.exists()
    assert len(pd.read_csv(path)) == 1


def test_rerunning_an_exhibit_replaces_its_own_rows(tmp_path):
    path = tmp_path / "estimates.csv"
    exhibits.update_estimates(path, [("IV", "sharpe", "LASSO", 1.2, 0.1)])
    exhibits.update_estimates(path, [("IV", "sharpe", "LASSO", 1.9, 0.2)])
    out = pd.read_csv(path)
    assert len(out) == 1
    assert out["estimate"].iloc[0] == pytest.approx(1.9)


def test_updating_one_exhibit_leaves_the_others_alone(tmp_path):
    """Exhibits run as independent doit tasks, so this is the key guarantee."""
    path = tmp_path / "estimates.csv"
    exhibits.update_estimates(path, [("I", "r2", "mean", 2.4, 0.03)])
    exhibits.update_estimates(path, [("IV", "sharpe", "LASSO", 1.79, None)])
    out = pd.read_csv(path)
    assert len(out) == 2
    assert set(out["table"]) == {"I", "IV"}


def test_update_estimates_accepts_a_dataframe(tmp_path):
    path = tmp_path / "estimates.csv"
    frame = pd.DataFrame([("IV", "market", "alpha", 2.7, 0.03)],
                         columns=exhibits.ESTIMATE_COLUMNS)
    exhibits.update_estimates(path, frame)
    assert len(pd.read_csv(path)) == 1


def test_update_estimates_rejects_rows_missing_a_column(tmp_path):
    frame = pd.DataFrame([("IV", "market", 2.7)], columns=["table", "row", "estimate"])
    with pytest.raises(ValueError, match="missing columns"):
        exhibits.update_estimates(tmp_path / "estimates.csv", frame)


def test_read_estimates_of_a_missing_file_is_empty():
    out = exhibits.read_estimates("does_not_exist.csv")
    assert out.empty
    assert list(out.columns) == exhibits.ESTIMATE_COLUMNS


def test_estimate_lookup_from_tuples():
    lookup = exhibits.estimate_lookup([("IV", "sharpe", "LASSO", 1.79, None)])
    assert lookup[("IV", "sharpe", "LASSO")] == (1.79, None)


def test_format_estimate_handles_missing_values():
    assert exhibits.format_estimate(None) == "--"
    assert exhibits.format_estimate(1.23456) == "1.235"
    assert exhibits.format_estimate(1.23456, 0.05) == "1.235 (0.050)"


def test_latex_table_is_balanced_and_self_contained():
    out = exhibits.latex_table([["a", "1"], ["b", "2"]], ["Row", "Value"],
                               "A caption.", "tab:test")
    assert out.count("\\begin{table}") == 1 and out.count("\\end{table}") == 1
    assert out.count("\\begin{tabular}") == 1 and out.count("\\end{tabular}") == 1
    assert "\\label{tab:test}" in out
    assert out.count("\\\\") == 3  # header plus two body rows


def test_latex_table_rejects_a_ragged_row():
    with pytest.raises(ValueError, match="cells"):
        exhibits.latex_table([["a"]], ["Row", "Value"], "c", "tab:x")


def test_resolve_dirs_does_not_need_settings_when_both_are_given(tmp_path):
    data_dir, output_dir = exhibits.resolve_dirs(tmp_path / "d", tmp_path / "o")
    assert data_dir.name == "d" and output_dir.name == "o"
