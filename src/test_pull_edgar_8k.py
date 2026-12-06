"""
Unit tests for `pull_edgar_8k.py`.

Synthetic SEC responses, so these need no network, WRDS or SEC access and run
in CI.
"""

import json

import pandas as pd

from pull_edgar_8k import (
    acceptance_to_eastern,
    fetch_submissions,
    files_in_window,
    filings_frame,
    pad_cik,
    parse_header_acceptance,
    pull_edgar_8k,
)

START, END = "2005-01-01", "2012-12-31"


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

    def __init__(self, pages):
        self.pages, self.calls = pages, []

    def get(self, url, timeout=None, stream=False):
        self.calls.append(url)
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
