"""Polite, cached SEC EDGAR client (10 requests/second limit, declared User-Agent)."""
from __future__ import annotations

import gzip
import hashlib
import json
import threading
import time
from pathlib import Path

import requests

from . import config

_lock = threading.Lock()
_last = [0.0]
_session = requests.Session()
_session.headers.update({
    "User-Agent": config.SEC_USER_AGENT,
    "Accept-Encoding": "gzip, deflate",
})


class SecError(RuntimeError):
    pass


def _throttle() -> None:
    with _lock:
        gap = 1.0 / config.SEC_MAX_RPS
        wait = _last[0] + gap - time.monotonic()
        if wait > 0:
            time.sleep(wait)
        _last[0] = time.monotonic()


def _cache_path(url: str) -> Path:
    h = hashlib.sha1(url.encode()).hexdigest()
    return config.RAW / h[:2] / f"{h}.gz"


def get(url: str, *, use_cache: bool = True, retries: int = 4) -> bytes:
    """GET a SEC URL with throttling, retries and an on-disk gzip cache."""
    cp = _cache_path(url)
    if use_cache and cp.exists():
        return gzip.decompress(cp.read_bytes())
    err = None
    for attempt in range(retries):
        _throttle()
        try:
            r = _session.get(url, timeout=60)
        except requests.RequestException as e:  # network blip
            err = e
            time.sleep(2 ** attempt)
            continue
        if r.status_code == 200:
            cp.parent.mkdir(parents=True, exist_ok=True)
            cp.write_bytes(gzip.compress(r.content))
            return r.content
        if r.status_code == 404:
            raise SecError(f"404 {url}")
        if r.status_code == 403:
            raise SecError(
                f"403 from SEC for {url}. SEC may require a User-Agent with a "
                "contact address; set SEC_USER_AGENT."
            )
        err = SecError(f"HTTP {r.status_code} {url}")
        time.sleep(2 ** attempt + 1)
    raise SecError(str(err))


def get_json(url: str, **kw) -> dict:
    return json.loads(get(url, **kw))


def cik10(cik: int | str) -> str:
    return str(int(cik)).zfill(10)


def submissions(cik: int | str) -> dict:
    """Full submissions history, merging the paged 'files' archives."""
    base = get_json(f"https://data.sec.gov/submissions/CIK{cik10(cik)}.json")
    recent = base["filings"]["recent"]
    merged = {k: list(v) for k, v in recent.items()}
    for f in base["filings"].get("files", []):
        page = get_json(f"https://data.sec.gov/submissions/{f['name']}")
        for k in merged:
            merged[k].extend(page.get(k, [None] * len(page["accessionNumber"])))
    base["filings_all"] = merged
    return base


def companyfacts(cik: int | str) -> dict:
    return get_json(f"https://data.sec.gov/api/xbrl/companyfacts/CIK{cik10(cik)}.json")


def frame(taxonomy: str, tag: str, unit: str, period: str) -> dict:
    return get_json(f"https://data.sec.gov/api/xbrl/frames/{taxonomy}/{tag}/{unit}/{period}.json")


def archive_url(cik: int | str, accession: str, document: str) -> str:
    return (
        f"https://www.sec.gov/Archives/edgar/data/{int(cik)}/"
        f"{accession.replace('-', '')}/{document}"
    )
