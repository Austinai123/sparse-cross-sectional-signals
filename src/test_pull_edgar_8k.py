"""
Unit tests for `pull_edgar_8k.py`.

Synthetic SEC responses, so these need no network, WRDS or SEC access and run
in CI.
"""

import json
import os

import pandas as pd
import pytest

import pull_edgar_8k as edgar_module
from pull_edgar_8k import (
    _get,
    acceptance_to_eastern,
    attach_permnos,
    edgar_8k_path,
    fetch_submissions,
    files_in_window,
    filings_frame,
    main,
    pad_cik,
    parse_header_acceptance,
    pull_edgar_8k,
    timestamp_check_path,
)

START, END = "2005-01-01", "2012-12-31"


@pytest.fixture(autouse=True)
def no_sleeping(monkeypatch):
    """The throttle and the retry waits are real sleeps; skip them in tests."""
    monkeypatch.setattr(edgar_module.time, "sleep", lambda seconds: None)


def block(rows):
    """Build a submissions block (parallel arrays) from a list of row dicts."""
    keys = ["accessionNumber", "form", "filingDate", "acceptanceDateTime", "items"]
    return {k: [r[k] for r in rows] for k in keys}


def row(acc, form="8-K", date="2010-06-01", accepted="2010-06-01T15:30:00.000Z",
        items="8.01"):
    return {"accessionNumber": acc, "form": form, "filingDate": date,
            "acceptanceDateTime": accepted, "items": items}


class FakeResponse:
    def __init__(self, payload, status=200):
        self.payload, self.status_code = payload, status
        self.text = json.dumps(payload)

    def json(self):
        return self.payload

    def raise_for_status(self):
        if self.status_code >= 400:
            raise RuntimeError(self.status_code)


class FakeSession:
    """Serves canned JSON by URL suffix and records every request made."""

    def __init__(self, pages, statuses=()):
        # `statuses`: status codes to answer with, in order, before serving pages.
        self.pages, self.calls, self.statuses = pages, [], list(statuses)

    def get(self, url, timeout=None, stream=False):
        """Answer with the queued status codes first, then with the page whose key
        ends the URL, and otherwise 404."""
        self.calls.append(url)
        if self.statuses:
            return FakeResponse({}, status=self.statuses.pop(0))
        for suffix, payload in self.pages.items():
            if url.endswith(suffix):
                return FakeResponse(payload)
        return FakeResponse({}, status=404)


def test_pad_cik():
    assert pad_cik(21344) == "0000021344"
    assert pad_cik("0000021344") == "0000021344"


def test_acceptance_converted_to_eastern_in_summer_and_winter():
    # Checked by hand against filing headers: EDT is UTC-4, EST is UTC-5.
    out = acceptance_to_eastern(
        ["2012-10-16T11:54:41.000Z", "2012-02-21T21:43:00.000Z"]
    )
    assert out[0] == pd.Timestamp("2012-10-16 07:54:41")
    assert out[1] == pd.Timestamp("2012-02-21 16:43:00")
    assert out.dt.tz is None  # naive, like the minute panel


def test_filings_frame_keeps_only_8k_in_window_and_stays_aligned():
    b = block([
        row("A-1", items="2.02,9.01", accepted="2010-06-01T15:30:00.000Z"),
        row("A-2", form="8-K/A"),                                  # amendment
        row("A-3", form="10-Q"),                                   # not an 8-K
        row("A-4", date="2004-12-30", accepted="2004-12-30T15:00:00.000Z"),
        row("A-5", items="5.02", date="2011-03-01",
            accepted="2011-03-01T17:00:00.000Z"),
    ])
    out = filings_frame(21344, [b], START, END)
    assert out["accession"].tolist() == ["A-1", "A-5"]
    # Each filing keeps its own items and time: the parallel arrays did not shift.
    assert out.set_index("accession").loc["A-5", "items"] == "5.02"
    assert out.set_index("accession").loc["A-5", "accepted_et"] == pd.Timestamp(
        "2011-03-01 12:00:00")
    assert (out["cik"] == "0000021344").all()


def test_filings_frame_handles_no_filings():
    out = filings_frame(1, [block([])], START, END)
    assert out.empty and "accepted_et" in out.columns


def test_continuation_files_chosen_by_date_overlap():
    files = [
        {"name": "old.json", "filingFrom": "1994-01-01", "filingTo": "2004-12-31"},
        {"name": "mid.json", "filingFrom": "2003-01-01", "filingTo": "2008-06-30"},
        {"name": "in.json", "filingFrom": "2009-01-01", "filingTo": "2012-12-31"},
    ]
    assert files_in_window(files, START, END) == ["mid.json", "in.json"]


def test_fetch_follows_continuations_and_uses_cache(tmp_path):
    main = {"filings": {
        "recent": block([row("R-1", date="2020-01-02",
                             accepted="2020-01-02T15:00:00.000Z")]),
        "files": [{"name": "CIK0000000007-submissions-001.json",
                   "filingFrom": "2005-01-01", "filingTo": "2012-12-31"}],
    }}
    older = block([row("O-1")])
    session = FakeSession({
        "CIK0000000007.json": main,
        "CIK0000000007-submissions-001.json": older,
    })
    blocks = fetch_submissions(7, session, tmp_path, START, END)
    assert len(blocks) == 2 and len(session.calls) == 2
    fetch_submissions(7, session, tmp_path, START, END)
    assert len(session.calls) == 2  # second run read the cache, no new requests


def test_pull_reports_ciks_unknown_to_sec(tmp_path):
    main = {"filings": {"recent": block([row("X-1")]), "files": []}}
    session = FakeSession({"CIK0000000007.json": main})
    filings, missing = pull_edgar_8k([7, 8], session, tmp_path, START, END,
                                     progress_every=0)
    assert filings["accession"].tolist() == ["X-1"]
    assert missing == ["0000000008"]


def test_parse_header_acceptance():
    header = ("<SEC-HEADER>0000021344-12-000048.hdr.sgml : 20121016\n"
              "<ACCEPTANCE-DATETIME>20121016075441\nACCESSION NUMBER: ...")
    assert parse_header_acceptance(header) == pd.Timestamp("2012-10-16 07:54:41")
    assert parse_header_acceptance("no header here") is None


def test_rate_limit_is_retried_then_succeeds():
    session = FakeSession({"x.json": {"ok": 1}}, statuses=[429, 403, 503])
    response = _get(session, "https://sec/x.json", waits=(1, 1, 1, 1))
    assert response.json() == {"ok": 1}
    assert len(session.calls) == 4  # three refusals, then the answer


def test_persistent_rate_limit_gives_up_with_a_clear_error():
    session = FakeSession({}, statuses=[429] * 10)
    with pytest.raises(RuntimeError, match="still failing"):
        _get(session, "https://sec/x.json", waits=(1, 1))
    assert len(session.calls) == 3  # first try plus two retries


def test_missing_file_is_not_retried():
    session = FakeSession({})
    assert _get(session, "https://sec/none.json").status_code == 404
    assert len(session.calls) == 1


def test_company_file_cached_before_sample_end_is_refetched(tmp_path):
    main = {"filings": {"recent": block([row("N-1")]), "files": []}}
    cache = tmp_path / "CIK0000000007.json"
    cache.write_text(json.dumps({"filings": {"recent": block([]), "files": []}}))
    # Pretend the cached copy was downloaded in mid-2012, before END.
    old = pd.Timestamp("2012-06-30").timestamp()
    os.utime(cache, (old, old))
    session = FakeSession({"CIK0000000007.json": main})
    blocks = fetch_submissions(7, session, tmp_path, START, END)
    assert len(session.calls) == 1  # stale, so it asked the SEC again
    assert filings_frame(7, blocks, START, END)["accession"].tolist() == ["N-1"]


def test_trial_runs_write_to_separate_files(tmp_path):
    assert edgar_8k_path(tmp_path, trial=True) != edgar_8k_path(tmp_path)
    assert timestamp_check_path(tmp_path, trial=True) != timestamp_check_path(tmp_path)


def filings_table(rows):
    """(cik, accession, accepted_et) tuples -> a filings frame."""
    return pd.DataFrame(
        [{"cik": c, "accession": a, "form": "8-K",
          "filing_date": pd.Timestamp(t).normalize(), "accepted_et": pd.Timestamp(t),
          "items": "8.01"} for c, a, t in rows]
    )


def link_table(rows):
    """(cik, permno, linkdt, linkenddt) tuples -> a link frame."""
    return pd.DataFrame(
        [{"permno": p, "gvkey": "g" + c, "cik": c, "linkdt": pd.Timestamp(s),
          "linkenddt": pd.Timestamp(e)} for c, p, s, e in rows]
    )


def test_filing_goes_to_the_stock_linked_at_the_time_after_a_merger():
    # One company (one CIK) traded as permno 100 until a 2008 merger, then as
    # permno 200. Each filing must go to the stock of its own date.
    link = link_table([
        ("0000000001", 100, "2000-01-01", "2008-03-31"),
        ("0000000001", 200, "2008-04-01", "2099-12-31"),
    ])
    filings = filings_table([
        ("0000000001", "before", "2007-05-01 11:00"),
        ("0000000001", "after", "2009-05-01 11:00"),
    ])
    out = attach_permnos(filings, link).set_index("accession")["permno"]
    assert out.to_dict() == {"before": 100, "after": 200}


def test_link_dates_are_inclusive_and_gaps_drop_the_filing():
    link = link_table([("0000000001", 100, "2006-01-02", "2006-12-29")])
    filings = filings_table([
        ("0000000001", "first_day", "2006-01-02 15:00"),
        ("0000000001", "last_day", "2006-12-29 15:00"),
        ("0000000001", "too_early", "2005-12-30 15:00"),
        ("0000000001", "too_late", "2007-01-03 15:00"),
    ])
    assert sorted(attach_permnos(filings, link)["accession"]) == ["first_day", "last_day"]


def test_two_share_classes_both_get_the_filing():
    link = link_table([
        ("0000000001", 100, "2000-01-01", "2099-12-31"),
        ("0000000001", 101, "2000-01-01", "2099-12-31"),
    ])
    out = attach_permnos(filings_table([("0000000001", "x", "2010-06-01 11:00")]), link)
    assert sorted(out["permno"]) == [100, 101]


def test_joint_filing_counted_once_per_stock():
    # Parent and subsidiary file one 8-K jointly; both CIKs map to permno 100.
    link = link_table([
        ("0000000001", 100, "2000-01-01", "2099-12-31"),
        ("0000000002", 100, "2000-01-01", "2099-12-31"),
    ])
    filings = filings_table([
        ("0000000001", "joint", "2010-06-01 11:00"),
        ("0000000002", "joint", "2010-06-01 11:00"),
    ])
    out = attach_permnos(filings, link)
    assert len(out) == 1 and out["permno"].tolist() == [100]


def test_missing_sec_identity_fails_before_any_wrds_query(monkeypatch):
    def wrds_called(*args, **kwargs):
        raise AssertionError("WRDS was queried before checking SEC_USER_AGENT")

    monkeypatch.setattr(edgar_module, "SEC_USER_AGENT", "")
    monkeypatch.setattr(edgar_module, "pull_cik_link", wrds_called)
    with pytest.raises(ValueError, match="SEC_USER_AGENT"):
        main([])
