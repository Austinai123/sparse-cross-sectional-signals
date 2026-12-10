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
    # Our days drawn from the paper's period, not the paper's own sample.
    assert paper.startswith("Our days from the paper's sample period") and "2 days" in paper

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


# ------------------------------- windows are bounded on both sides

def test_a_day_before_the_paper_sample_is_in_no_window():
    """`update` was the complement of the paper range, so it caught 2004 too.

    The complement of a range is unbounded on both sides, and every caption
    calls this window "the 2024 update window", so a stray earlier day was
    being pooled into an out-of-sample claim.
    """
    stray = pd.Timestamp("2004-11-15")
    assert exhibits.select_window([stray], "paper", quiet=True) == []
    assert exhibits.select_window([stray], "update", quiet=True) == []
    assert exhibits.select_window([stray], "both", quiet=True) == []


def test_a_day_between_the_windows_is_in_no_window():
    gap = pd.Timestamp("2018-03-01")
    assert exhibits.select_window([gap], "update", quiet=True) == []
    assert exhibits.select_window([gap], "both", quiet=True) == []


def test_both_keeps_only_days_in_a_named_window():
    days = [pd.Timestamp("2004-11-15"), pd.Timestamp("2010-06-01"),
            pd.Timestamp("2018-03-01"), pd.Timestamp("2024-01-05")]
    assert exhibits.select_window(days, "both", quiet=True) == [days[1], days[3]]


def test_excluded_days_are_reported(capsys):
    """Silently dropping a day is the failure mode this guards against."""
    exhibits.select_window([pd.Timestamp("2018-03-01")], "paper")
    assert "fall outside the paper window" in capsys.readouterr().out


# ------------------------------------------- per-window output filenames

def test_windowed_name_leaves_the_paper_window_alone():
    assert exhibits.windowed_name("table_strategy.tex", "paper") == "table_strategy.tex"


def test_windowed_name_separates_the_other_windows():
    assert exhibits.windowed_name("table_strategy.tex", "update") == \
        "table_strategy_update_window.tex"
    assert exhibits.windowed_name("spreads_daily.parquet", "both") == \
        "spreads_daily_pooled.parquet"


def test_window_bounds_rejects_the_pooled_pseudo_window():
    with pytest.raises(ValueError, match="no bounds for window"):
        exhibits.window_bounds("both")


# ------------------------------- the update window is listed, not drawn

def test_the_update_window_days_are_the_committed_list():
    """A seeded draw cannot reproduce them, so they are pinned.

    `panel_dates` consumes one RNG across months in order, so the days it
    returns for a month depend on how many months precede it in the requested
    range: asking for 2024 alone and asking for 2005-2025 give different 2024
    days. Listing them is what makes the window reproducible.
    """
    from settings import UPDATE_PANEL_DATES
    from trading_calendar import panel_dates

    days = panel_dates(window="update")
    assert [d.strftime("%Y-%m-%d") for d in days] == list(UPDATE_PANEL_DATES)
    assert all(exhibits.in_window(days, "update"))


def test_the_draw_is_range_dependent_which_is_why_update_is_listed():
    """Pins the hazard itself, so a future change to the draw is noticed."""
    import pandas as pd
    from trading_calendar import panel_dates

    full = panel_dates(start_date=pd.Timestamp("2005-01-01"),
                       end_date=pd.Timestamp("2025-12-31"))
    only = panel_dates(start_date=pd.Timestamp("2024-01-01"),
                       end_date=pd.Timestamp("2024-12-31"))
    full_2024 = [d for d in full if d.year == 2024]
    assert full_2024 != only


def test_an_unknown_panel_window_is_rejected():
    from trading_calendar import panel_dates

    with pytest.raises(ValueError, match="unknown window"):
        panel_dates(window="whatever")


# ---------------------- each window's doit tasks read only that window

def _dodo():
    """Import dodo.py from the repository root, so tests can inspect its tasks."""
    import importlib
    import sys

    sys.path.insert(0, ".")
    return importlib.import_module("dodo")


def _deps(task):
    return [str(d).replace("\\\\", "/") for d in task["file_dep"]]


def test_update_window_tasks_depend_on_no_paper_files():
    """They referenced the paper's forecasts, panels and spreads before.

    So doit could not tell when an update-window table was stale, and would
    not build the update spreads before the update strategy table.
    """
    dodo = _dodo()
    for factory in (dodo.task_spreads, dodo.task_strategy_exhibits,
                    dodo.task_trade_frequency_exhibits,
                    dodo.task_predictor_characteristics_exhibits,
                    dodo.task_oos_fit):
        for task in factory():
            deps = _deps(task)
            paper_days = [d for d in deps
                          if any(f"_{year}" in d for year in range(2005, 2013))]
            if task["name"] == "update":
                assert not paper_days, (factory.__name__, paper_days[:3])
            else:
                assert not any("_2024" in d for d in deps), factory.__name__


def test_each_window_charges_its_own_spread_file():
    dodo = _dodo()
    for task in dodo.task_strategy_exhibits():
        spread = [d for d in _deps(task) if "spreads_daily" in d]
        expected = ("spreads_daily_update_window.parquet" if task["name"] == "update"
                    else "spreads_daily.parquet")
        assert len(spread) == 1 and spread[0].endswith(expected)


def test_table_news_has_a_task_per_window_writing_its_own_table():
    dodo = _dodo()
    tasks = {t["name"]: t for t in dodo.task_table_news()}
    assert "paper" in tasks
    assert str(tasks["paper"]["targets"][0]).endswith("table_news.tex")
    assert "--window paper" in tasks["paper"]["actions"][0]
    if "update" in tasks:
        assert str(tasks["update"]["targets"][0]).endswith("table_news_update_window.tex")
        assert "--window update" in tasks["update"]["actions"][0]


def test_attrition_table_has_a_task_per_window_and_skips_the_coverage_files():
    dodo = _dodo()
    tasks = {t["name"]: t for t in dodo.task_universe_attrition()}
    assert set(tasks) == {"paper", "update"}
    assert str(tasks["update"]["targets"][0]).endswith(
        "table_universe_attrition_update_window.tex")
    for task in tasks.values():
        assert not any("coverage_" in d for d in _deps(task))
    for task in dodo.task_panel_exhibits():
        assert not any("universe_attrition" in str(t) for t in task.get("targets", []))


def test_chart_html_embeds_the_png_for_chartbook(tmp_path):
    """ChartBook frames a chart's path as a web page, so the PNG must be inside one."""
    import base64

    png = tmp_path / "figure_x.png"
    png.write_bytes(b"\x89PNG\r\n\x1a\nfake image bytes")
    html = exhibits.write_chart_html(png)
    assert html == tmp_path / "figure_x.html"
    text = html.read_text(encoding="utf-8")
    assert text.startswith("<!doctype html>")
    assert base64.b64encode(png.read_bytes()).decode("ascii") in text


def test_the_report_depends_on_every_exhibit_it_inputs():
    """reports/report.tex inputs these; a missing dependency would leave the
    PDF showing stale numbers after a table changes."""
    import re

    tex = open("reports/report.tex", encoding="utf-8").read()
    inputs = set(re.findall(r"exhibit\}?\{([\w.]+\.(?:tex|png))\}", tex))
    from pathlib import Path

    deps = {Path(d).name for d in _dodo().task_report()["file_dep"]}
    assert inputs and inputs <= deps, sorted(inputs - deps)


def test_influence_covers_every_paper_day_on_disk_not_just_the_demo():
    """LASSO_DAYS = "demo" keeps a clean clone cheap, but the reported LASSO
    output covers every sampled day; the extension must follow what is on
    disk, or a doit rerun would rebuild it on 3 days."""
    from build_predictive_influence import input_paths

    dodo = _dodo()
    dates = set(dodo._influence_dates())
    assert set(dodo._lasso_dates_by_window()["paper"]) <= dates
    on_disk = {d for d in dodo.PANEL_DATES_BY_WINDOW["paper"]
               if all(p.exists() for p in input_paths(dodo.DATA_DIR, d))}
    assert on_disk <= dates
    assert all(d.year <= 2012 for d in dates)
