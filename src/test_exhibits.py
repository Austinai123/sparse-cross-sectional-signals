"""Tests for the shared exhibit plumbing."""

import argparse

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


# ---------------------------------------------------------- sample windows

PAPER_DAY = pd.Timestamp("2005-01-05")
LAST_PAPER_DAY = pd.Timestamp("2012-12-28")
UPDATE_DAY = pd.Timestamp("2024-01-05")
DAYS = [PAPER_DAY, LAST_PAPER_DAY, UPDATE_DAY, pd.Timestamp("2024-12-31")]


def test_paper_window_keeps_only_the_paper_sample():
    assert exhibits.select_window(DAYS, "paper") == [PAPER_DAY, LAST_PAPER_DAY]


def test_update_window_is_everything_after_the_paper_sample():
    assert exhibits.select_window(DAYS, "update") == DAYS[2:]


def test_both_keeps_everything_in_order():
    assert exhibits.select_window(reversed(DAYS), "both") == DAYS


def test_the_boundary_day_belongs_to_the_paper():
    """2012-12-31 is the paper's last day, so it is in, not out."""
    edge = pd.Timestamp("2012-12-31")
    assert exhibits.select_window([edge], "paper") == [edge]
    assert exhibits.select_window([edge], "update") == []


def test_an_unknown_window_is_rejected():
    with pytest.raises(ValueError, match="window must be one of"):
        exhibits.select_window(DAYS, "everything")


def test_only_the_paper_window_owns_the_bare_estimate_keys():
    """The guarantee that stops a non-paper figure reaching a tolerance test."""
    rows = [("I", "r2", "mean", 0.15, 0.05)]
    assert exhibits.suffix_rows(rows, "paper") == rows
    assert exhibits.suffix_rows(rows, "update")[0][1] == "r2_update_window"
    assert exhibits.suffix_rows(rows, "both")[0][1] == "r2_pooled"


def test_suffixing_leaves_the_numbers_alone():
    rows = [("II", "AR(3)", "dr2", 0.217, 0.066)]
    out = exhibits.suffix_rows(rows, "update")[0]
    assert (out[0], out[2], out[3], out[4]) == ("II", "dr2", 0.217, 0.066)


def test_describe_window_names_the_sample_and_warns_off_the_pool():
    paper = exhibits.describe_window("paper", [PAPER_DAY, LAST_PAPER_DAY])
    assert "paper's sample" in paper and "2 sampled days" in paper

    update = exhibits.describe_window("update", DAYS[2:])
    assert "makes no claim" in update

    pooled = exhibits.describe_window("both", DAYS)
    assert "describe neither sample" in pooled


def test_describe_window_handles_an_empty_selection():
    assert "No days" in exhibits.describe_window("update", [])


def test_the_window_flag_defaults_to_the_paper_sample():
    """Default must not be `both`: pooling is the bug this exists to prevent."""
    parser = argparse.ArgumentParser()
    exhibits.add_window_argument(parser)
    assert parser.parse_args([]).window == "paper"
    assert parser.parse_args(["--window", "update"]).window == "update"
