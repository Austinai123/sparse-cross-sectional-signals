"""Tests for the chunked, retrying WRDS pulls, using a fake database.

No WRDS connection is made. The fake can be told to drop its first few
queries, which is the failure seen on the full-sample pull.
"""
import re

import pandas as pd
import pytest
from sqlalchemy.exc import OperationalError

import pull_crsp_daily as pcd


class FakeDB:
    """Answers each query with one row stamped with the window's start date."""

    def __init__(self, drop_first=0):
        self.drop_first = drop_first
        self.queries = []
        self.closed = False

    def raw_sql(self, query, date_cols=None):
        self.queries.append(query)
        if len(self.queries) <= self.drop_first:
            raise OperationalError("SELECT", {}, Exception("server closed the connection"))
        low = re.search(r"BETWEEN '(\d{4}-\d{2}-\d{2})'", query).group(1)
        return pd.DataFrame({
            "permno": [1], "dlycaldt": [pd.Timestamp(low)], "date": [pd.Timestamp(low)],
            "sym_root": ["IBM"], "sym_suffix": [None], "ticker": ["IBM"], "match_lvl": [1],
        })

    def close(self):
        self.closed = True


@pytest.fixture(autouse=True)
def no_real_sleep(monkeypatch):
    monkeypatch.setattr(pcd, "_pause", lambda seconds: None)


def test_date_chunks_are_contiguous_and_cover_the_range():
    chunks = pcd.date_chunks("2005-01-01", "2025-12-31", 12)
    assert len(chunks) == 21
    assert chunks[0][0] == pd.Timestamp("2005-01-01")
    assert chunks[-1][1] == pd.Timestamp("2025-12-31")
    for (_, high), (low, _) in zip(chunks, chunks[1:]):
        assert low == high + pd.Timedelta(days=1)


def test_last_chunk_is_cut_at_end_date():
    chunks = pcd.date_chunks("2005-01-01", "2006-02-15", 12)
    assert chunks[-1] == (pd.Timestamp("2006-01-01"), pd.Timestamp("2006-02-15"))


def test_pull_makes_one_query_per_window_and_concatenates():
    db = FakeDB()
    df = pcd.pull_crsp_daily("2005-01-01", "2007-12-31", wrds_username="", db=db)
    assert len(db.queries) == 3
    assert len(df) == 3
    assert df["dlycaldt"].is_monotonic_increasing
    assert df["permno"].dtype == "int64"
    assert all("primaryexch = 'N'" in q for q in db.queries)


def test_dropped_connection_is_retried():
    db = FakeDB(drop_first=2)
    df = pcd.pull_crsp_daily("2005-01-01", "2005-12-31", wrds_username="", db=db)
    assert len(db.queries) == 3  # two dropped, third succeeds
    assert len(df) == 1


def test_gives_up_after_max_attempts():
    db = FakeDB(drop_first=99)
    with pytest.raises(OperationalError):
        pcd.pull_crsp_daily("2005-01-01", "2005-12-31", wrds_username="", db=db)
    assert len(db.queries) == pcd.MAX_ATTEMPTS


def test_reconnects_on_a_fresh_connection_after_a_drop(monkeypatch):
    first, second = FakeDB(drop_first=1), FakeDB()
    monkeypatch.setattr(pcd.wrds, "Connection", lambda wrds_username: second)
    df = pcd.pull_crsp_daily("2005-01-01", "2005-12-31", wrds_username="me", db=first)
    assert len(df) == 1 and len(second.queries) == 1
    assert first.closed and second.closed  # session opened the new one, so it closes it


def test_non_connection_errors_are_not_retried():
    class BadSQL(FakeDB):
        def raw_sql(self, query, date_cols=None):
            self.queries.append(query)
            raise ValueError("syntax error")

    db = BadSQL()
    with pytest.raises(ValueError):
        pcd.pull_crsp_daily("2005-01-01", "2005-12-31", wrds_username="", db=db)
    assert len(db.queries) == 1


def test_link_pull_builds_symbol_and_uses_quarterly_windows():
    db = FakeDB()
    df = pcd.pull_taq_crsp_link("2005-01-01", "2005-12-31", wrds_username="", db=db)
    assert len(db.queries) == 4
    assert df["symbol"].tolist() == ["IBM"] * 4

def test_empty_windows_do_not_change_the_result():
    """The link table has no rows after 2024; empty windows must just be skipped."""

    class SparseDB(FakeDB):
        def raw_sql(self, query, date_cols=None):
            frame = super().raw_sql(query, date_cols)
            return frame.iloc[0:0] if "2006" in query else frame

    db = SparseDB()
    df = pcd.pull_crsp_daily("2005-01-01", "2006-12-31", wrds_username="", db=db)
    assert len(db.queries) == 2
    assert len(df) == 1


def test_close_survives_a_dead_connection():
    class DeadDB(FakeDB):
        def close(self):
            raise AttributeError("'NoneType' object has no attribute 'dispose'")

    session = pcd._Session("", DeadDB())
    session.owns_db = True
    session.close()  # must not raise


# ------------------------------------------ chunk-wise link normalisation

def test_clean_link_symbols_joins_root_and_suffix():
    frame = pd.DataFrame({"permno": [1.0, 2.0],
                          "sym_root": ["IBM", "BRK"],
                          "sym_suffix": [None, "B"]})
    out = pcd._clean_link_symbols(frame)
    assert list(out["symbol"]) == ["IBM", "BRK B"]
    assert out["permno"].dtype == "int64"


def test_a_missing_suffix_does_not_erase_the_symbol():
    """`"IBM" + " " + NaN` is NaN in pandas, and most stocks have no suffix.

    Without the fillna the majority of symbols would come back missing, which
    would silently empty the universe rather than fail loudly.
    """
    frame = pd.DataFrame({"permno": [1.0], "sym_root": ["IBM"],
                          "sym_suffix": [float("nan")]})
    assert pcd._clean_link_symbols(frame)["symbol"].iloc[0] == "IBM"


def test_clean_link_symbols_does_not_mutate_its_input():
    frame = pd.DataFrame({"permno": [1.0], "sym_root": ["IBM"],
                          "sym_suffix": [None]})
    before = frame.copy()
    pcd._clean_link_symbols(frame)
    pd.testing.assert_frame_equal(frame, before)


def test_the_transform_runs_per_window_not_on_the_joined_frame():
    """Peak memory is one window, which is why the full-span pull died.

    Recorded by counting calls: one per non-empty window, not one overall.
    """
    windows = []

    def fake_sql(query, date_cols=None):
        n = len(windows)
        windows.append(query)
        if n == 1:                       # one empty window in the middle
            return pd.DataFrame({"date": [], "permno": [], "sym_root": [],
                                 "sym_suffix": []})
        return pd.DataFrame({"date": [pd.Timestamp("2005-01-03")],
                             "permno": [1.0], "sym_root": ["IBM"],
                             "sym_suffix": [None]})

    calls = []

    def counting_transform(frame):
        calls.append(len(frame))
        return pcd._clean_link_symbols(frame)

    class FakeSession:
        raw_sql = staticmethod(fake_sql)

        def close(self):
            pass

    original = pcd._Session
    pcd._Session = lambda *a, **k: FakeSession()
    try:
        out = pcd._pull_in_chunks(
            lambda low, high: f"{low:%Y-%m-%d}", "date",
            pd.Timestamp("2005-01-01"), pd.Timestamp("2005-09-30"), 3,
            "user", None, transform=counting_transform)
    finally:
        pcd._Session = original

    assert len(windows) == 3
    assert calls == [1, 1]               # the empty window is not transformed
    assert list(out["symbol"]) == ["IBM", "IBM"]
