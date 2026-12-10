"""Unit tests for influence_characteristics.py, the extension's regressions.

Each month's cross-section of influence ranks is regressed on ranks of firm
characteristics. On synthetic data the tests check that stocks with missing
characteristics stay missing rather than being filled, that next-month models
pair only adjacent sampled months on one common sample, and that a size
effect planted in the data is recovered.
"""

import numpy as np
import pandas as pd
import pytest

from influence_characteristics import prepare, estimate, summarize


def fixture():
    """Three sampled days of 80 stocks whose influence rises with the stock
    number, with random characteristics. Returns (influence, characteristics)."""
    rng = np.random.default_rng(9)
    rows = []

    for day in pd.to_datetime(["2005-01-05", "2005-02-11", "2005-04-20"]):
        for i in range(80):
            rows.append((
                day, str(i), i, i / 80,
                *rng.uniform(1, 100, 4)
            ))

    f = pd.DataFrame(rows, columns=[
        "date", "symbol", "permno", "influence",
        "market_cap", "volume", "volatility", "spread"
    ])

    return f[["date", "symbol", "influence"]], f


def test_matches_and_preserves_missing():
    panel, f = fixture()
    f.loc[0, "spread"] = np.nan
    out = prepare(panel, f, f)

    assert len(out) == len(panel)
    assert out.spread_rank.isna().sum() == 1
    assert out.influence_rank.between(0, 1).all()

    identical = pd.concat([f, f.iloc[[0]]])
    assert len(prepare(panel, f, identical)) == len(panel)

    conflicting = pd.concat([f, f.iloc[[0]].assign(market_cap=999)])
    with pytest.raises(ValueError, match="Conflicting"):
        prepare(panel, f, conflicting)


def test_adjacent_months_and_same_sample():
    panel, f = fixture()
    out = estimate(prepare(panel, f, f))
    future = out[out.model.str.startswith("next")]

    assert future.date.nunique() == 1
    assert future.n_obs.nunique() == 1

    slope = future.loc[
        (future.model == "next_unadjusted")
        & (future.term == "influence_rank"), "coefficient"
    ]

    assert slope.iloc[0] == pytest.approx(1)
    assert set(out.model) == {
        "current", "next_unadjusted", "next_adjusted"
    }


def test_recovers_size_effect():
    panel, f = fixture()
    f["market_cap"] = f["influence"] + 1

    rows = estimate(prepare(panel, f, f))
    size = rows[
        (rows.model == "current")
        & (rows.term == "market_cap_rank")
    ]

    assert np.allclose(size.coefficient, 1)
    summary = summarize(rows)
    assert summary.loc[
        summary.model == "current", "n_months"
    ].eq(3).all()
