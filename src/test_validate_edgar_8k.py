"""
Data validation for the 8-K pull: checks against sources we did not build.

`test_pull_edgar_8k.py` checks the code against made-up SEC responses; these
check the pulled *data*. The strongest is a reconciliation between two records
of the same event that EDGAR stores separately: the API's acceptanceDateTime
and the <ACCEPTANCE-DATETIME> line inside each filing's own header.

They need the pulled data on disk, so they skip rather than fail when it is
absent, which is how they behave in CI, where there are no credentials.

Tolerances are stated with the mechanism that justifies them, not tuned to the
result:

 - Timestamps. Both records come from EDGAR's acceptance system, so they either
   agree to the second or differ by a whole time-zone offset (the reported
   failure mode is 4 or 5 hours). A shift of that kind would move events in and
   out of the 10:04-15:59 window, so the bar is near-total agreement: at least
   99% of at least 100 randomly checked filings must match to the second.
 - Filing date. EDGAR dates a filing accepted after 17:30 with the next
   business day, so acceptance day minus filing date is 0 during business hours
   and negative after hours: -1 overnight, -3 over a weekend, -4 over a weekend
   plus a Monday holiday. Anything outside [-5, 0] is unexplained; at most 0.1%
   may be.
"""

import datetime
from pathlib import Path

import pandas as pd
import pytest

from pull_edgar_8k import (
    cik_link_path,
    edgar_8k_by_permno_path,
    edgar_8k_path,
    load_cik_link,
    load_edgar_8k,
    load_edgar_8k_by_permno,
    load_timestamp_check,
    timestamp_check_path,
)
from settings import END_DATE, START_DATE

MIN_CHECKED = 100
MIN_SHARE_EXACT = 0.99
MAX_SHARE_UNEXPLAINED_LAG = 0.001
EXPLAINED_LAGS = range(-5, 1)  # acceptance day minus filing date, in days


def _require(path, what):
    """Skip the test when a pulled input is missing."""
    if not Path(path).exists():
        pytest.skip(f"{what} not on disk; run `doit pull:edgar_8k` first")


def test_api_timestamps_match_filing_headers():
    _require(timestamp_check_path(), "8-K timestamp check")
    check = load_timestamp_check()
    assert len(check) >= MIN_CHECKED
    assert check["header_et"].notna().all(), "some headers had no acceptance time"
    exact = (check["diff_hours"] == 0).mean()
    assert exact >= MIN_SHARE_EXACT, f"only {exact:.1%} of timestamps match"


def test_every_8k_has_a_timestamp_inside_the_sample():
    _require(edgar_8k_path(), "8-K filings")
    filings = load_edgar_8k()
    assert filings["accepted_et"].notna().all()
    # A filing dated on the sample's first business day can have been accepted
    # the previous evening, hence the five-day allowance at the start.
    earliest = pd.Timestamp(START_DATE).date() - datetime.timedelta(days=5)
    assert filings["accepted_et"].min() >= pd.Timestamp(earliest)
    assert filings["accepted_et"].max().normalize() <= pd.Timestamp(END_DATE)


def test_acceptance_and_filing_dates_differ_only_as_edgar_rules_allow():
    _require(edgar_8k_path(), "8-K filings")
    filings = load_edgar_8k()
    lag = (filings["accepted_et"].dt.normalize() - filings["filing_date"]).dt.days
    unexplained = (~lag.isin(EXPLAINED_LAGS)).mean()
    assert unexplained <= MAX_SHARE_UNEXPLAINED_LAG, (
        f"{unexplained:.3%} of 8-Ks have an acceptance date EDGAR's dating rule "
        "does not explain"
    )


def test_each_filing_attached_once_per_stock_and_only_while_linked():
    _require(edgar_8k_by_permno_path(), "8-Ks attached to permnos")
    _require(cik_link_path(), "permno-CIK link")
    by_permno = load_edgar_8k_by_permno()
    assert not by_permno.duplicated(["permno", "accession"]).any()
    # Re-derive from the link: every row must sit inside one of its CIK's link
    # periods for that permno.
    link = load_cik_link().dropna(subset=["cik"])
    merged = by_permno.merge(link, on=["cik", "permno"], how="left")
    day = merged["accepted_et"].dt.normalize()
    merged["in_force"] = (merged["linkdt"] <= day) & (day <= merged["linkenddt"])
    assert merged.groupby(["permno", "accession"])["in_force"].any().all()
