"""Unit tests for influence_persistence.py, the month-to-month persistence measure.

Persistence is the rank correlation of a stock's influence across adjacent
sampled months. The tests check that stocks are followed by permanent CRSP
identifier through ticker changes, that a reused ticker is not treated as the
same security, that perfectly persistent and perfectly reversed rankings give
correlations of one and minus one, and that the shuffled baseline is
reproducible.
"""

import numpy as np
import pandas as pd
import pytest

from influence_persistence import match_securities, analyze, main


def panel():
    return pd.DataFrame([
        (date, symbol, value)
        for date, symbols in [
            ("2005-01-05", ["A", "B", "C", "D"]),
            ("2005-02-11", ["X", "B", "C", "D"]),
            ("2005-04-20", ["X", "B", "C", "D"]),
        ]
        for symbol, value in zip(symbols, [0., .1, .2, .4])
    ], columns=["date", "symbol", "influence"]).assign(
        date=lambda x: pd.to_datetime(x.date))


def mapping():
    return panel()[["date", "symbol"]].assign(
        permno=np.tile([1, 2, 3, 4], 3)
    )


def test_matches_renamed_security_and_rejects_ambiguity():
    out = match_securities(panel(), mapping())
    assert out.loc[out.permno == 1, "symbol"].tolist() == ["A", "X", "X"]
    bad = pd.concat([mapping(), mapping().iloc[[0]].assign(permno=99)])
    with pytest.raises(ValueError, match="ambiguous"):
        match_securities(panel(), bad)


def test_unmatched_not_imputed_and_reused_ticker_not_same_security():
    links = mapping().iloc[1:].copy()
    links.loc[links.date == pd.Timestamp("2005-02-11"), "permno"] += 10
    out = match_securities(panel(), links)
    assert len(out) == 11
    with pytest.raises(ValueError, match="comparable"):
        analyze(out, "permno", n_shuffle=19)


def test_rank_persistence_and_reproducible_shuffle():
    out = match_securities(panel(), mapping())
    pairs, concentration, null = analyze(out, "permno", n_shuffle=199)
    assert len(pairs) == 1
    assert pairs.n_common.iloc[0] == 4
    assert pairs.rank_correlation.iloc[0] == pytest.approx(1)
    assert concentration.top_decile_share.iloc[0] == pytest.approx(4 / 7)
    assert abs(null.mean()) < .2
    np.testing.assert_array_equal(
        null, analyze(out, "permno", n_shuffle=199)[2]
    )


def test_reverse_ranks_and_zero_influence():
    f = panel()
    f.loc[f.date == pd.Timestamp("2005-02-11"), "influence"] = [.4, .2, .1, 0]
    pairs, _, _ = analyze(
        match_securities(f, mapping()), "permno", n_shuffle=19
    )
    assert pairs.rank_correlation.iloc[0] == pytest.approx(-1)


def test_cli_outputs_and_ticker_mode_is_separate(tmp_path):
    panel().to_parquet(tmp_path / "predictive_influence.parquet")
    mapping().to_parquet(tmp_path / "universe.parquet")
    out = tmp_path / "out"
    main(["--data-dir", str(tmp_path), "--output-dir", str(out),
          "--shuffles", "19"])
    assert (out / "influence_persistence" / "summary.csv").exists()
    assert (out / "influence_persistence" / "persistence.png").stat().st_size > 1000
    main(["--data-dir", str(tmp_path), "--output-dir", str(out),
          "--ticker-only", "--shuffles", "19"])
    assert (out / "influence_ticker_diagnostics" / "summary.csv").exists()
