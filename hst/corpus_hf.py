"""Fallback 10-K text source: EDGAR-CORPUS (Loukas et al. 2021) on Hugging Face.

Used when the SEC archive refuses our requests (www.sec.gov asks automated
clients for a User-Agent with a contact address; set SEC_USER_AGENT to use the
SEC directly). EDGAR-CORPUS holds 10-K sections already split by item for
filings from 1993 to 2020, Apache-2.0 licence. Its plain text has no bold
captions, so risk factors are split into paragraphs rather than captions.
"""
from __future__ import annotations

import gzip
import hashlib
import json
import re
import threading
import time
from concurrent.futures import ThreadPoolExecutor

import requests

from . import config

BASE = "https://huggingface.co/datasets/eloukas/edgar-corpus/resolve/main/{year}/{split}.jsonl"
DIR = config.SECTIONS / "hf"
_lock = threading.Lock()
# The cik key is not always near the start of a record, so search the whole line;
# the look-behind skips an escaped "cik" inside filing text.
_cik_rx = re.compile(r'(?<!\\)"cik"\s*:\s*"?0*(\d+)|(?<!\\)"filename"\s*:\s*"0*(\d+)_')


def path_for(cik: int, period_year: int):
    """EDGAR-CORPUS years are the year the reporting period ends, not the year the
    10-K was filed (a December 2013 year-end filed in 2014 is under 2013)."""
    return DIR / f"{int(cik)}_{int(period_year)}.json.gz"


def _fetch_split(y: int, split: str, ciks: set[int]) -> str:
    """Stream one year/split file and keep our companies' records. A marker file
    records a finished split so a re-run (with the Actions cache) skips it."""
    # The marker is tied to the set of companies, so a bigger sample re-reads the file.
    key = hashlib.sha1(",".join(map(str, sorted(ciks))).encode()).hexdigest()[:10]
    done = DIR / f"_done_v3_{key}_{y}_{split}"
    if done.exists():
        return f"{y}/{split}: cached"
    url = BASE.format(year=y, split=split)
    kept = n = 0
    t0 = time.time()
    try:
        with requests.get(url, stream=True, timeout=120) as r:
            if r.status_code != 200:
                return f"{y}/{split}: HTTP {r.status_code}"
            for raw in r.iter_lines(chunk_size=1 << 20):
                n += 1
                m = _cik_rx.search(raw.decode("utf-8", "ignore"))
                if not m or int(m.group(1) or m.group(2)) not in ciks:
                    continue
                rec = json.loads(raw)
                cik = int(m.group(1) or m.group(2))
                out = {
                    "item1": rec.get("section_1", "") or "",
                    "item1a": rec.get("section_1A", "") or "",
                    "item3": rec.get("section_3", "") or "",
                    "item7": rec.get("section_7", "") or "",
                    "filename": rec.get("filename"),
                    "source": "edgar-corpus",
                }
                p = path_for(cik, y)
                with _lock:
                    # Keep the longest record if a company has two in a year (e.g. a 10-K/A).
                    if p.exists():
                        old = json.loads(gzip.decompress(p.read_bytes()))
                        if len(old.get("item7", "")) + len(old.get("item1a", "")) >= len(out["item7"]) + len(out["item1a"]):
                            continue
                    p.write_bytes(gzip.compress(json.dumps(out).encode()))
                kept += 1
    except requests.RequestException as e:
        return f"{y}/{split}: error {str(e)[:80]}"
    done.write_text(str(kept))
    return f"{y}/{split}: {n} filings read, {kept} kept, {time.time() - t0:.0f}s"


def prefetch(ciks: set[int], years: range, workers: int = 8) -> list[str]:
    """Read every year/split file in parallel and keep only our companies."""
    DIR.mkdir(parents=True, exist_ok=True)
    jobs = [(y, sp) for y in years if y <= 2020 for sp in ("train", "validate", "test")]
    out = []
    with ThreadPoolExecutor(workers) as ex:
        for msg in ex.map(lambda j: _fetch_split(j[0], j[1], ciks), jobs):
            print("  EDGAR-CORPUS", msg, flush=True)
            out.append(msg)
    return out


def to_marked_text(s: str) -> str:
    """EDGAR-CORPUS text keeps line breaks unevenly. Normalise to one paragraph
    per line; very long lines are cut at sentence ends into ~120-word chunks."""
    s = s.replace("\r", "")
    paras = [re.sub(r"\s+", " ", p).strip() for p in re.split(r"\n\s*\n|\n(?=[A-Z])", s)]
    out = []
    for p in paras:
        if not p:
            continue
        ws = p.split()
        if len(ws) <= 250:
            out.append(p)
            continue
        sents = re.split(r"(?<=[\.\?\!])\s+(?=[A-Z])", p)
        buf: list[str] = []
        for snt in sents:
            buf.append(snt)
            if sum(len(x.split()) for x in buf) >= 120:
                out.append(" ".join(buf))
                buf = []
        if buf:
            out.append(" ".join(buf))
    return "\n".join(out)


def load(cik: int, period_year: int) -> dict | None:
    p = path_for(cik, period_year)
    if not p.exists():
        return None
    d = json.loads(gzip.decompress(p.read_bytes()))
    for k in ("item1", "item1a", "item3", "item7"):
        d[k] = to_marked_text(d.get(k, ""))
    return d
