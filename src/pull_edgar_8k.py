"""
Pull 8-K filing timestamps from SEC EDGAR, for the news event study (Table VII).

The paper times news with Ravenpack's Dow Jones news flashes, which we do not
have. The substitute is the 8-K: the form a company must file with the SEC when
something material happens. EDGAR records the second each filing was accepted,
and lists the 8-K item numbers (2.02 = results of operations, 5.02 = officer
change, ...), so events can be classified without downloading any documents.

Three pieces, written to DATA_DIR:

 - `cik_link.parquet`: CRSP permno -> SEC CIK, through the CRSP-Compustat link
   (`crsp.ccmxpf_lnkhist`, permno -> gvkey) and Compustat (`comp.company`,
   gvkey -> CIK). Restricted to permnos that traded on NYSE during the sample.
 - `edgar_8k.parquet`: one row per (CIK, 8-K) with the acceptance time in
   US Eastern time and the item numbers.
 - `edgar_8k_by_permno.parquet`: the same filings attached to CRSP permnos,
   using only the link in force on the day each filing was accepted.

Source of the filings: the SEC submissions API, one JSON file per company at
data.sec.gov/submissions/CIK##########.json, plus continuation files for older
filings. The raw JSON is cached under DATA_DIR/edgar/submissions so a dropped
connection does not restart the pull from zero.

Choices the paper does not make for us (it uses a different news source):
 - Only form "8-K" is kept. Amendments (8-K/A) correct or extend an earlier
   filing, so they are not novel news.
 - The SEC asks automated users to identify themselves and to send at most 10
   requests per second. SEC_USER_AGENT in .env holds "Name email", and every
   request is followed by a pause of REQUEST_PAUSE seconds.
 - The API's acceptanceDateTime is labelled UTC. Some users report it is
   occasionally wrong by the Eastern-time offset, so `check_header_timestamps`
   compares a random sample against the <ACCEPTANCE-DATETIME> line inside the
   filings themselves (which is Eastern time), and saves the result for
   `test_validate_edgar_8k.py`. On the first full pull, 100 of 100 matched.
 - Trial runs (--max-companies N) write to separate *_trial files, so they can
   never overwrite the full pull.
"""

import argparse
import json
import time
from pathlib import Path

import pandas as pd
import requests
import wrds

from settings import END_DATE, START_DATE, config

DATA_DIR = Path(config("DATA_DIR"))
WRDS_USERNAME = config("WRDS_USERNAME", default="")
SEC_USER_AGENT = config("SEC_USER_AGENT", default="")

SUBMISSIONS_URL = "https://data.sec.gov/submissions/"
ARCHIVES_URL = "https://www.sec.gov/Archives/edgar/data/"
REQUEST_PAUSE = 0.15  # seconds; keeps us under the SEC's 10 requests/second
# On a rate-limit answer (429, or the 403 the SEC sends once it blocks a client)
# or a server error, wait and retry. The SEC lifts a block after about ten
# minutes, so the waits add up to a little over that before giving up.
RETRY_STATUSES = {403, 429, 500, 502, 503, 504}
RETRY_WAITS = (10, 30, 90, 180, 360)  # seconds
EASTERN = "America/New_York"
FORMS_KEPT = ("8-K",)

FILING_COLUMNS = ["cik", "accession", "form", "filing_date", "accepted_et", "items"]


# --------------------------------------------------------------------------
# permno -> CIK link (WRDS)
# --------------------------------------------------------------------------


def _connect(wrds_username, db):
    """Open a WRDS connection unless one was passed in."""
    if db is not None:
        return db, False
    if not wrds_username:
        raise ValueError(
            "No WRDS username. Set WRDS_USERNAME in .env (see .env.example) "
            "or pass wrds_username=."
        )
    return wrds.Connection(wrds_username=wrds_username), True


def pull_cik_link(
    start_date=START_DATE, end_date=END_DATE, wrds_username=WRDS_USERNAME, db=None
):
    """Pull permno -> gvkey -> CIK for NYSE stocks active during the sample.

    Uses the standard CRSP-Compustat link filters: link types LU and LC (links
    researched and confirmed by CRSP) and primary links P and C. A link with no
    end date is still active and is given the far-future date 2099-12-31.

    Rows whose Compustat record has no CIK are kept, with cik missing, so the
    event-building step can report how many stocks could not be linked.

    Returns
    -------
    pandas.DataFrame
        Columns permno, gvkey, cik, linkdt, linkenddt.
    """
    query = """
        SELECT DISTINCT l.lpermno AS permno, l.gvkey, c.cik,
               l.linkdt, COALESCE(l.linkenddt, '2099-12-31') AS linkenddt
        FROM crsp.ccmxpf_lnkhist AS l
        JOIN comp.company AS c ON c.gvkey = l.gvkey
        WHERE l.linktype IN ('LU', 'LC')
          AND l.linkprim IN ('P', 'C')
          AND l.linkdt <= %(end)s
          AND COALESCE(l.linkenddt, '2099-12-31') >= %(start)s
          AND l.lpermno IN (
              SELECT DISTINCT permno FROM crsp.dsf_v2
              WHERE primaryexch = 'N' AND dlycaldt BETWEEN %(start)s AND %(end)s
          )
        ORDER BY permno, linkdt
    """
    params = {
        "start": pd.Timestamp(start_date).date(),
        "end": pd.Timestamp(end_date).date(),
    }
    db, close_when_done = _connect(wrds_username, db)
    try:
        df = db.raw_sql(query, params=params, date_cols=["linkdt", "linkenddt"])
    finally:
        if close_when_done:
            db.close()
    df["permno"] = df["permno"].astype("int64")
    df["cik"] = df["cik"].map(pad_cik, na_action="ignore")
    return df


# --------------------------------------------------------------------------
# Filings (SEC submissions API)
# --------------------------------------------------------------------------


def pad_cik(cik):
    """CIK as the SEC's 10-digit zero-padded string: 21344 -> '0000021344'."""
    return str(int(cik)).zfill(10)


def make_session(user_agent=None):
    """A requests session carrying the User-Agent the SEC requires.

    Defaults to SEC_USER_AGENT from .env, read at call time.
    """
    user_agent = SEC_USER_AGENT if user_agent is None else user_agent
    if not user_agent:
        raise ValueError(
            'No SEC_USER_AGENT. Add SEC_USER_AGENT="Your Name you@email.com" to '
            ".env; the SEC rejects requests that do not identify themselves."
        )
    session = requests.Session()
    session.headers.update({"User-Agent": user_agent})
    return session


def _get(session, url, stream=False, pause=REQUEST_PAUSE, waits=RETRY_WAITS):
    """GET with the SEC's throttle and a retry with backoff.

    Every request is followed by `pause` seconds, which keeps us under 10 per
    second. A rate-limit or server-error status, a timeout or a dropped
    connection is retried after each wait in `waits`; a 404 is returned as is
    (the caller decides what a missing file means); anything else raises.
    """
    for attempt in range(len(waits) + 1):
        try:
            response = session.get(url, timeout=60, stream=stream)
        except (requests.ConnectionError, requests.Timeout) as error:
            response, problem = None, type(error).__name__
        else:
            problem = response.status_code
        time.sleep(pause)
        if response is not None and response.status_code not in RETRY_STATUSES:
            if response.status_code != 404:
                response.raise_for_status()
            return response
        if attempt == len(waits):
            raise RuntimeError(f"SEC request still failing ({problem}) after "
                               f"{len(waits)} retries: {url}")
        print(f"  SEC answered {problem}; waiting {waits[attempt]}s, then retrying")
        time.sleep(waits[attempt])


def cache_is_current(cache_file, end_date=END_DATE):
    """A cached company file is current only if it was downloaded after the
    sample ends. Moving END_DATE later therefore refetches it, so newer filings
    are not missed. (Continuation files hold old filings that never change, so
    they are always reused.)"""
    fetched = pd.Timestamp(Path(cache_file).stat().st_mtime, unit="s")
    # Compare calendar days rather than add a Timedelta: it says the same thing
    # and avoids a NumPy deprecation warning that would print once per company.
    return fetched.normalize() > pd.Timestamp(end_date).normalize()


def _get_json(session, url, cache_file, end_date=None, pause=REQUEST_PAUSE,
              waits=RETRY_WAITS):
    """Fetch JSON from `url`, reading and writing a cache file.

    With `end_date`, a cache file downloaded before the sample ended is treated
    as stale and refetched. Returns None if the SEC has no such file (404).
    """
    cache_file = Path(cache_file)
    if cache_file.exists() and (end_date is None or cache_is_current(cache_file, end_date)):
        return json.loads(cache_file.read_text())
    response = _get(session, url, pause=pause, waits=waits)
    if response.status_code == 404:
        return None
    cache_file.parent.mkdir(parents=True, exist_ok=True)
    cache_file.write_text(response.text)
    return response.json()


def files_in_window(files, start_date=START_DATE, end_date=END_DATE):
    """Names of continuation files whose date range overlaps the sample."""
    start, end = pd.Timestamp(start_date), pd.Timestamp(end_date)
    return [
        f["name"]
        for f in files
        if pd.Timestamp(f["filingFrom"]) <= end and pd.Timestamp(f["filingTo"]) >= start
    ]


def fetch_submissions(cik, session, cache_dir, start_date=START_DATE, end_date=END_DATE):
    """All filing blocks for one CIK: the recent block plus any continuation
    files that overlap the sample. Each block is a dict of parallel arrays.

    Returns an empty list if the SEC has no record of the CIK.
    """
    cik = pad_cik(cik)
    cache_dir = Path(cache_dir)
    main = _get_json(
        session, f"{SUBMISSIONS_URL}CIK{cik}.json", cache_dir / f"CIK{cik}.json",
        end_date=end_date,
    )
    if main is None:
        return []
    blocks = [main["filings"]["recent"]]
    for name in files_in_window(main["filings"].get("files", []), start_date, end_date):
        extra = _get_json(session, f"{SUBMISSIONS_URL}{name}", cache_dir / name)
        if extra is not None:
            blocks.append(extra)
    return blocks


def acceptance_to_eastern(values):
    """Convert the API's UTC acceptance times to naive US Eastern times.

    Naive (no time zone attached) because the minute panel's timestamps are
    naive Eastern clock times, so the two line up directly.
    """
    utc = pd.to_datetime(pd.Series(values), utc=True, format="ISO8601")
    return utc.dt.tz_convert(EASTERN).dt.tz_localize(None)


def filings_frame(cik, blocks, start_date=START_DATE, end_date=END_DATE, forms=FORMS_KEPT):
    """Turn a CIK's filing blocks into one tidy frame of 8-Ks in the sample.

    The SEC stores filings as parallel arrays (row i of every array is one
    filing), so each block becomes a DataFrame before any filtering, which keeps
    the arrays aligned.
    """
    columns = ["accessionNumber", "form", "filingDate", "acceptanceDateTime", "items"]
    frames = [pd.DataFrame({c: block.get(c, []) for c in columns}) for block in blocks]
    frames = [f for f in frames if len(f)]
    if not frames:
        return pd.DataFrame(columns=FILING_COLUMNS)
    df = pd.concat(frames, ignore_index=True)
    df = df[df["form"].isin(forms)]
    filing_date = pd.to_datetime(df["filingDate"])
    df = df[filing_date.between(pd.Timestamp(start_date), pd.Timestamp(end_date))]
    out = pd.DataFrame(
        {
            "cik": pad_cik(cik),
            "accession": df["accessionNumber"].to_numpy(),
            "form": df["form"].to_numpy(),
            "filing_date": pd.to_datetime(df["filingDate"]).to_numpy(),
            "accepted_et": acceptance_to_eastern(df["acceptanceDateTime"]).to_numpy(),
            "items": df["items"].fillna("").to_numpy(),
        }
    )
    return out.drop_duplicates("accession").reset_index(drop=True)


def pull_edgar_8k(ciks, session, cache_dir, start_date=START_DATE, end_date=END_DATE,
                  progress_every=100):
    """Pull every 8-K in the sample for each CIK. Returns (filings, missing),
    where `missing` lists CIKs the SEC has no record of."""
    frames, missing = [], []
    ciks = sorted(set(pad_cik(c) for c in ciks))
    for i, cik in enumerate(ciks, start=1):
        blocks = fetch_submissions(cik, session, cache_dir, start_date, end_date)
        if not blocks:
            missing.append(cik)
            continue
        frames.append(filings_frame(cik, blocks, start_date, end_date))
        if progress_every and i % progress_every == 0:
            print(f"  {i:,} / {len(ciks):,} companies")
    frames = [f for f in frames if len(f)]
    filings = (
        pd.concat(frames, ignore_index=True) if frames
        else pd.DataFrame(columns=FILING_COLUMNS)
    )
    return filings, missing


# --------------------------------------------------------------------------
# Filings -> permnos, respecting the link's dates
# --------------------------------------------------------------------------


def attach_permnos(filings, link):
    """Attach each filing to the stock(s) its CIK was linked to on the day it
    was accepted.

    A CIK maps to a permno only while the CRSP-Compustat link is in force
    (linkdt <= acceptance day <= linkenddt). So after a merger or a change of
    listing, a filing goes to the stock the company was linked to *at the time*,
    not to whichever stock holds the link today.

    - A filing outside every link period for its CIK is dropped.
    - A company with two linked share classes (one gvkey, two permnos) gives
      both permnos the filing: the news is about the company, and both trade.
    - A joint filing (one accession under two CIKs) is kept once per permno, so
      a parent and subsidiary that map to the same stock do not double count.

    Returns the filings with a `permno` column; `accession` is unique within
    each permno.
    """
    link = link.dropna(subset=["cik"])[["cik", "permno", "linkdt", "linkenddt"]]
    merged = filings.merge(link, on="cik", how="inner")
    day = merged["accepted_et"].dt.normalize()
    in_force = (merged["linkdt"] <= day) & (day <= merged["linkenddt"])
    out = merged.loc[in_force].drop(columns=["linkdt", "linkenddt"])
    out = out.sort_values(["permno", "accepted_et", "accession"])
    return out.drop_duplicates(["permno", "accession"]).reset_index(drop=True)


# --------------------------------------------------------------------------
# Timestamp check against the filings' own headers
# --------------------------------------------------------------------------


def parse_header_acceptance(header_text):
    """The <ACCEPTANCE-DATETIME> in a filing header, as a naive Eastern time.
    Returns None if the header has no such line."""
    tag = "<ACCEPTANCE-DATETIME>"
    if tag not in header_text:
        return None
    return pd.Timestamp(header_text.split(tag, 1)[1][:14])


def header_acceptance(session, cik, accession, pause=REQUEST_PAUSE):
    """Read only the first few kilobytes of a filing and parse its acceptance
    time. iter_content (unlike response.raw) undoes the SEC's compression."""
    url = f"{ARCHIVES_URL}{int(cik)}/{accession.replace('-', '')}/{accession}.txt"
    response = _get(session, url, stream=True, pause=pause)
    if response.status_code == 404:
        return None
    try:
        head = next(response.iter_content(chunk_size=4000), b"")
    finally:
        response.close()
    return parse_header_acceptance(head.decode(errors="ignore"))


def check_header_timestamps(filings, session, n=100, seed=0):
    """Compare the API's time with the filing header's for a random sample.

    Returns one row per sampled filing with the difference in hours; 0 means
    the API is right.
    """
    sample = filings.sample(min(n, len(filings)), random_state=seed)
    rows = []
    for row in sample.itertuples():
        header_time = header_acceptance(session, row.cik, row.accession)
        diff = (
            (row.accepted_et - header_time).total_seconds() / 3600
            if header_time is not None else float("nan")
        )
        rows.append((row.cik, row.accession, row.accepted_et, header_time, diff))
    return pd.DataFrame(
        rows, columns=["cik", "accession", "api_et", "header_et", "diff_hours"]
    )


# --------------------------------------------------------------------------
# Paths and command line
# --------------------------------------------------------------------------


def cik_link_path(data_dir=DATA_DIR):
    return Path(data_dir) / "cik_link.parquet"


def edgar_8k_path(data_dir=DATA_DIR, trial=False):
    """Trial runs (--max-companies) write to a separate file, so they can never
    overwrite the full pull."""
    name = "edgar_8k_trial.parquet" if trial else "edgar_8k.parquet"
    return Path(data_dir) / name


def edgar_8k_by_permno_path(data_dir=DATA_DIR, trial=False):
    """8-Ks attached to permnos; the input to the event sample (Table VII)."""
    name = "edgar_8k_by_permno_trial.parquet" if trial else "edgar_8k_by_permno.parquet"
    return Path(data_dir) / name


def timestamp_check_path(data_dir=DATA_DIR, trial=False):
    """API-versus-header timestamp check; read by test_validate_edgar_8k.py."""
    name = "edgar_timestamp_check_trial.parquet" if trial else "edgar_timestamp_check.parquet"
    return Path(data_dir) / name


def submissions_cache_dir(data_dir=DATA_DIR):
    return Path(data_dir) / "edgar" / "submissions"


def load_cik_link(data_dir=DATA_DIR):
    return pd.read_parquet(cik_link_path(data_dir))


def load_edgar_8k(data_dir=DATA_DIR):
    return pd.read_parquet(edgar_8k_path(data_dir))


def load_edgar_8k_by_permno(data_dir=DATA_DIR):
    return pd.read_parquet(edgar_8k_by_permno_path(data_dir))


def load_timestamp_check(data_dir=DATA_DIR):
    return pd.read_parquet(timestamp_check_path(data_dir))


def main(argv=None):
    """Pull the link and the filings, then spot-check timestamps."""
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--max-companies", type=int, default=None,
                        help="pull only the first N CIKs (for a quick trial run)")
    parser.add_argument("--check", type=int, default=100,
                        help="filings to check against their headers (0 to skip)")
    args = parser.parse_args(argv)

    # Fail at once, before the WRDS query, if the SEC identity is missing.
    session = make_session()

    link = pull_cik_link()
    cik_link_path().parent.mkdir(parents=True, exist_ok=True)
    link.to_parquet(cik_link_path(), index=False)
    n_permnos = link["permno"].nunique()
    n_no_cik = link.loc[link["cik"].isna(), "permno"].nunique()
    print(f"CIK link: {n_permnos:,} permnos, {n_no_cik:,} with no CIK in Compustat")

    ciks = sorted(link["cik"].dropna().unique())
    trial = bool(args.max_companies)
    if trial:
        ciks = ciks[: args.max_companies]
    print(f"Pulling 8-Ks for {len(ciks):,} companies (cached in {submissions_cache_dir()})")
    filings, missing = pull_edgar_8k(ciks, session, submissions_cache_dir())
    filings.to_parquet(edgar_8k_path(trial=trial), index=False)
    print(f"8-Ks: {len(filings):,} written to {edgar_8k_path(trial=trial)}; "
          f"{len(missing):,} CIKs unknown to the SEC")

    by_permno = attach_permnos(filings, link)
    by_permno.to_parquet(edgar_8k_by_permno_path(trial=trial), index=False)
    matched = filings["accession"].isin(by_permno["accession"]).mean() if len(filings) else 0
    print(f"Attached to permnos: {len(by_permno):,} rows for "
          f"{by_permno['permno'].nunique():,} stocks; {matched:.1%} of 8-Ks fall "
          "inside a link period")

    if args.check and len(filings):
        check = check_header_timestamps(filings, session, n=args.check)
        check.to_parquet(timestamp_check_path(trial=trial), index=False)
        print("API time minus header time, in hours (0 = correct):")
        print(check["diff_hours"].value_counts(dropna=False).to_string())


if __name__ == "__main__":
    main()
