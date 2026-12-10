"""Unit tests for build_predictive_influence.py, which assembles daily influence.

It combines each LASSO day's forecasts, selections and minute panel into one
panel of every candidate stock's influence. The tests build tiny days on disk
and check that never-selected stocks are kept at zero, that a missing or
mismatched input file is an error rather than a silently skipped day, and
that the 2024 update window is never pooled into the paper's sample.
"""

import pandas as pd
import pytest

from build_predictive_influence import build_influence_panel, main


def write_day(root, date, candidates=("A", "B", "C")):
    """Write one LASSO day to disk: two forecasts of A, one selecting B, and a
    minute panel whose columns are the candidate predictors."""
    day = pd.Timestamp(date)
    stamp = day.strftime("%Y%m%d")
    minutes = pd.date_range(
        day + pd.Timedelta(hours=10, minutes=4),
        periods=2, freq="min"
    )

    forecasts = pd.DataFrame({
        "date": [day, day],
        "symbol": ["A", "A"],
        "minute": minutes,
        "forecast": [0.1, 0.0],
        "n_selected": [1, 0],
    })

    selected = pd.DataFrame({
        "date": [day],
        "symbol": ["A"],
        "minute": [minutes[0]],
        "predictor": ["B"],
        "lag": [1],
    })

    (root / "lasso").mkdir(exist_ok=True)
    (root / "minute_panel").mkdir(exist_ok=True)

    forecasts.to_parquet(
        root / "lasso" / f"forecasts_{stamp}.parquet"
    )
    selected.to_parquet(
        root / "lasso" / f"selected_{stamp}.parquet"
    )
    pd.DataFrame(
        0.0, index=minutes, columns=list(candidates)
    ).to_parquet(
        root / "minute_panel" / f"returns_{stamp}.parquet"
    )


def test_combines_days_and_retains_never_selected_stocks(tmp_path):
    write_day(tmp_path, "2005-02-11", ("A", "B", "D"))
    write_day(tmp_path, "2005-01-05")

    out = build_influence_panel(tmp_path)

    assert len(out) == 6
    assert not out.duplicated(["date", "symbol"]).any()
    assert out["date"].is_monotonic_increasing

    jan = out[out.date == pd.Timestamp("2005-01-05")].set_index("symbol")

    assert jan.loc["B", "influence"] == 0.5
    assert jan.loc["C", "influence"] == 0
    assert pd.isna(jan.loc["A", "influence"])

    assert set(
        out[out.date == pd.Timestamp("2005-02-11")].symbol
    ) == {"A", "B", "D"}


@pytest.mark.parametrize("missing", [
    "lasso/selected_20050105.parquet",
    "lasso/forecasts_20050105.parquet",
    "minute_panel/returns_20050105.parquet",
])
def test_missing_input_is_not_silently_skipped(tmp_path, missing):
    write_day(tmp_path, "2005-01-05")
    (tmp_path / missing).unlink()

    with pytest.raises(FileNotFoundError, match="20050105"):
        build_influence_panel(tmp_path)


def test_rejects_forecast_file_with_wrong_date(tmp_path):
    write_day(tmp_path, "2005-01-05")
    path = tmp_path / "lasso" / "forecasts_20050105.parquet"

    fc = pd.read_parquet(path)
    fc["date"] = pd.Timestamp("2005-01-06")
    fc.to_parquet(path)

    with pytest.raises(ValueError, match="date"):
        build_influence_panel(tmp_path)


def test_explicit_dates_and_parquet_output(tmp_path):
    write_day(tmp_path, "2005-01-05")
    write_day(tmp_path, "2005-02-11")

    output = tmp_path / "influence.parquet"

    main([
        "--data-dir", str(tmp_path),
        "--output", str(output),
        "--dates", "2005-02-11",
    ])

    out = pd.read_parquet(output)

    assert out.date.unique().tolist() == [pd.Timestamp("2005-02-11")]
    assert len(out) == 3

    with pytest.raises(FileNotFoundError, match="20050324"):
        build_influence_panel(tmp_path, dates=["2005-03-24"])


def test_no_lasso_outputs_is_an_error(tmp_path):
    with pytest.raises(FileNotFoundError, match="LASSO"):
        build_influence_panel(tmp_path)


def test_extra_unestimated_minute_panel_day_is_not_included(tmp_path):
    write_day(tmp_path, "2005-01-05")
    write_day(tmp_path, "2005-02-11")

    for prefix in ("forecasts", "selected"):
        (tmp_path / "lasso" / f"{prefix}_20050211.parquet").unlink()

    out = build_influence_panel(tmp_path)

    assert out.date.nunique() == 1


def test_discovery_does_not_pool_update_window(tmp_path):
    write_day(tmp_path, "2005-01-05")
    write_day(tmp_path, "2024-01-05")

    out = build_influence_panel(tmp_path)

    assert out.date.unique().tolist() == [pd.Timestamp("2005-01-05")]


def test_default_cli_matches_configured_dates(tmp_path, monkeypatch):
    import build_predictive_influence as builder

    write_day(tmp_path, "2005-01-05")
    write_day(tmp_path, "2005-02-11")

    monkeypatch.setattr(
        builder, "configured_dates",
        lambda: [pd.Timestamp("2005-01-05")],
        raising=False
    )

    main(["--data-dir", str(tmp_path)])

    out = pd.read_parquet(tmp_path / "predictive_influence.parquet")

    assert out.date.unique().tolist() == [pd.Timestamp("2005-01-05")]


def test_all_missing_predictor_is_not_an_opportunity(tmp_path):
    write_day(tmp_path, "2005-01-05", ("A", "B", "C", "D"))

    path = tmp_path / "minute_panel" / "returns_20050105.parquet"
    panel = pd.read_parquet(path)
    panel["D"] = float("nan")
    panel.to_parquet(path)

    out = build_influence_panel(tmp_path).set_index("symbol")

    assert "D" not in out.index
    assert out.loc["C", "influence"] == 0
