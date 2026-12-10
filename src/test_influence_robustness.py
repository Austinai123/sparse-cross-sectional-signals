"""Unit tests for influence_robustness.py, the checks behind the extension.

One check asks how concentrated influence would look from sampling noise
alone; the other controls for how many minutes a stock has an observed return.
The tests check that the noise benchmark is reproducible and grows as
selections are treated as dependent within longer blocks, and that return
coverage counts only finite returns.
"""

import numpy as np
import pandas as pd
import pytest

from influence_robustness import (
    add_coverage, noise_benchmark, return_coverage
)


def test_equal_influence_benchmark_is_reproducible():
    frame = pd.DataFrame({
        "date": pd.Timestamp("2005-01-05"),
        "n_opportunities": [100] * 100,
        "n_selected": [5] * 100,
        "influence": [.05] * 100,
    })

    a = noise_benchmark(frame)

    pd.testing.assert_frame_equal(a, noise_benchmark(frame))

    assert a.observed_top_decile_share.iloc[0] == pytest.approx(.1)
    assert .1 < a.noise_benchmark.iloc[0] < 1


def test_coverage_counts_only_finite_returns():
    date = pd.Timestamp("2005-01-05")

    coverage = return_coverage(
        pd.DataFrame({"A": [0., np.nan], "B": [1., np.inf]}),
        date
    )

    assert coverage.return_coverage.tolist() == [.5, .5]

    frame = pd.DataFrame({
        "date": [date, date],
        "symbol": ["A", "C"]
    })

    with pytest.raises(ValueError, match="missing return coverage"):
        add_coverage(frame, coverage)

    assert add_coverage(
        frame.iloc[:1], coverage
    ).return_coverage_rank.iloc[0] == 1


def test_blocks_increase_noise_and_preserve_observed_share():
    frame = pd.DataFrame({
        "date": pd.Timestamp("2005-01-05"),
        "n_opportunities": [101] * 100,
        "n_selected": [5] * 100,
        "influence": [5 / 101] * 100,
    })
    a = noise_benchmark(frame, block=1)
    b = noise_benchmark(frame, block=10)
    assert a.observed_top_decile_share.iloc[0] == pytest.approx(
        b.observed_top_decile_share.iloc[0])
    assert b.noise_benchmark.iloc[0] > a.noise_benchmark.iloc[0]
    with pytest.raises(ValueError, match="block"):
        noise_benchmark(frame, block=0)
