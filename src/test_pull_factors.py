"""Tests for the factor pull. No network and no WRDS: the download itself is
not tested, only the unit conversion, the SQL and the output schema, which are
where a silent error would corrupt every alpha in Table IV."""

import pandas as pd
import pytest

import pull_factors as pf


def test_percent_columns_become_decimals():
    """Ken French publishes percent per day; a missed /100 moves alpha by 100x."""
    frame = pd.DataFrame({"mkt": [1.0, -0.5]})
    out = pf._to_decimal(frame)
    assert out["mkt"].tolist() == [0.01, -0.005]


def test_index_query_covers_the_requested_window():
    sql = pf.build_index_query("2005-01-03", "2012-12-31")
    assert "2005-01-03" in sql and "2012-12-31" in sql
    assert "sprtrn" in sql
    assert pf.CRSP_INDEX_TABLE in sql


def test_index_query_orders_by_date():
    assert "ORDER BY caldt" in pf.build_index_query("2005-01-03", "2005-12-31")


def test_combine_produces_the_documented_schema():
    dates = pd.date_range("2005-01-03", periods=3, freq="B", name="date")
    factors = pd.DataFrame({"mkt": [0.001] * 3, "smb": [0.0] * 3,
                            "hml": [0.0] * 3, "mom": [0.0] * 3,
                            "rf": [1e-5] * 3}, index=dates)
    sp500 = pd.DataFrame({"sp500": [0.002] * 3}, index=dates)
    out = pf.combine(factors, sp500)
    assert list(out.columns) == pf.COLUMNS
    assert len(out) == 3


def test_combine_tolerates_a_missing_sp500_pull():
    """A machine without WRDS must still be able to refresh the French factors."""
    dates = pd.date_range("2005-01-03", periods=2, freq="B", name="date")
    factors = pd.DataFrame({"mkt": [0.001] * 2, "smb": [0.0] * 2,
                            "hml": [0.0] * 2, "mom": [0.0] * 2,
                            "rf": [1e-5] * 2}, index=dates)
    empty = pd.DataFrame({"sp500": []}, index=pd.DatetimeIndex([], name="date"))
    out = pf.combine(factors, empty)
    assert list(out.columns) == pf.COLUMNS
    assert out["sp500"].isna().all()


def test_load_factors_explains_how_to_create_the_file(tmp_path):
    with pytest.raises(SystemExit, match="pull_factors"):
        pf.load_factors(tmp_path)


def test_round_trip_through_parquet(tmp_path):
    dates = pd.date_range("2005-01-03", periods=4, freq="B", name="date")
    factors = pd.DataFrame({"mkt": [0.001] * 4, "smb": [0.0] * 4,
                            "hml": [0.0] * 4, "mom": [0.0] * 4,
                            "rf": [1e-5] * 4}, index=dates)
    sp500 = pd.DataFrame({"sp500": [0.002] * 4}, index=dates)
    path = pf.factors_path(tmp_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    pf.combine(factors, sp500).to_parquet(path, index=False)
    loaded = pf.load_factors(tmp_path)
    assert loaded.index.name == "date"
    assert loaded["sp500"].iloc[0] == pytest.approx(0.002)
