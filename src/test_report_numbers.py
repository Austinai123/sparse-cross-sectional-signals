"""
The report quotes no typed statistic: every number in its prose is a \\stat
macro written by `report_numbers.py`, and every macro it quotes is generated.
"""

import re
from pathlib import Path

import pytest

import report_numbers as rn

REPORT = Path(__file__).resolve().parents[1] / "reports" / "report.tex"

# Digits that are not statistics: years, clock times, the reference date, the
# names of exhibits and equations, and names that contain digits.
NOT_STATISTICS = [
    r"\\(?:label|ref|exhibit|updateexhibit|figureexhibit|citet|citep|stat|input)\{[^}]*\}",
    r"\\IfFileExists\{[^}]*\}",
    r"\b(?:19|20)\d\d(?:-\d\d-\d\d)?\b",
    r"\b\d{1,2}:\d\d\b",
    r"(?:Sections?|Tables?|Figures?|Equations?)[~\s]*\(?[\dIVX.A]+\)?"
    r"(?:[~\s]*(?:to|and|--)[~\s]*\(?[\dIVX]+\)?)?",
    r"AR\(\d\)",
    r"R\^2",
    r"8-K",
    r"\d*\.?\d+\\(?:linewidth|textwidth)",  # layout lengths
    r"S\\&P~?500",
]


def report_prose():
    """The report's body with comments, citations, cross-references, stat
    macros and dates removed, so any digit left is a typed statistic."""
    tex = REPORT.read_text(encoding="utf-8")
    body = tex[tex.index(r"\begin{document}"):tex.index(r"\begin{thebibliography}")]
    body = re.sub(r"(?m)(?<!\\)%.*$", "", body)        # comments, not \%
    for pattern in NOT_STATISTICS:
        body = re.sub(pattern, " ", body)
    return body


def test_the_report_prose_has_no_typed_statistics():
    """A typed number goes stale the first time the pipeline is rerun."""
    typed = [(m.group(), report_prose()[max(0, m.start() - 40):m.end() + 20].strip())
             for m in re.finditer(r"\d", report_prose())]
    assert not typed, "typed numbers in reports/report.tex: " + "; ".join(
        f"{d!r} in ...{context}..." for d, context in typed[:5])


def test_every_stat_the_report_quotes_is_generated():
    estimates = Path(rn.OUTPUT_DIR) / "replication_estimates.csv"
    if not estimates.exists():
        pytest.skip("estimates not built; run the pipeline first")
    numbers = rn.build_numbers()
    tex = REPORT.read_text(encoding="utf-8")
    body = tex[tex.index(r"\begin{document}"):]
    quoted = set(re.findall(r"\\stat\{(\w+)\}", body))
    assert quoted, "the report quotes no \\stat at all"
    undefined = sorted(quoted - set(numbers.values))
    assert not undefined, f"quoted but never generated: {undefined}"
    missing = {name: numbers.missing[name] for name in quoted & set(numbers.missing)}
    assert not missing, f"quoted but not computable from the current outputs: {missing}"


def test_a_number_that_cannot_be_computed_is_visible_not_stale():
    n = rn.Numbers()
    n.number("Something", float("nan"), 3)
    assert n.values["Something"] == rn.MISSING
    assert "Something" in n.missing


def test_macro_names_are_letters_only():
    with pytest.raises(ValueError):
        rn.Numbers().add("Bad2", "1")


def test_update_window_estimates_are_read_from_their_suffixed_keys():
    lookup = {("II", "AR(3)", "dr2"): (0.2, 0.07),
              ("II", "AR(3)_update_window", "dr2"): (0.3, 0.17)}
    assert rn.estimate(lookup, "II", "AR(3)", "dr2") == (0.2, 0.07)
    assert rn.estimate(lookup, "II", "AR(3)", "dr2", "update") == (0.3, 0.17)
    assert rn.estimate(lookup, "II", "Market", "dr2") == (None, None)


def test_the_latex_defines_one_macro_per_number():
    n = rn.Numbers()
    n.add("LassoRsq", "0.131")
    assert "\\newcommand{\\rnLassoRsq}{0.131}" in n.latex()


def test_the_target_screen_is_read_from_the_cluster_job(tmp_path):
    job = tmp_path / "job.sbatch"
    job.write_text('python src/run_lasso_day.py "$DAY" --n-targets 5 --min-target-returns 200\n')
    n = rn.Numbers()
    rn.add_screen(n, job)
    assert n.values["MinTargetReturns"] == "200"

    job.write_text('python src/run_lasso_day.py "$DAY" --n-targets 5\n')
    n = rn.Numbers()
    rn.add_screen(n, job)
    assert "MinTargetReturns" in n.missing


def test_an_unbuilt_extension_is_visible_not_stale(tmp_path):
    n = rn.Numbers()
    rn.add_extension(n, tmp_path)
    assert set(rn.EXTENSION_NAMES) <= set(n.missing)
    assert all(n.values[name] == rn.MISSING for name in rn.EXTENSION_NAMES)


def test_the_influence_table_reads_both_regression_summaries():
    import pandas as pd
    import table_influence

    def summary(rows):
        return pd.DataFrame(rows, columns=["model", "term", "coefficient", "se",
                                           "n_months", "mean_n_obs"])
    chars = summary([("current", "market_cap_rank", -0.2, 0.02, 95, 1272.5),
                     ("next_unadjusted", "influence_rank", 0.12, 0.018, 94, 1259.7),
                     ("next_adjusted", "influence_rank", 0.087, 0.013, 94, 1259.7)])
    robust = summary([("next_adjusted", "influence_rank", 0.081, 0.012, 94, 1259.7),
                      ("next_adjusted", "return_coverage_rank", -0.16, 0.029, 94, 1259.7)])
    tex = table_influence.build_table({"influence_characteristics": chars,
                                       "influence_robustness": robust})
    assert "Current influence & -- & 0.120 (0.018) & 0.087 (0.013) & 0.081 (0.012)" in tex
    assert "Return availability & -- & -- & -- & -0.160 (0.029)" in tex
    assert "\label{tab:influence_characteristics}" in tex
