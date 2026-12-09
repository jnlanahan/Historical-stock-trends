"""Section-level text measures: tone, change versus last year, and specificity."""
from __future__ import annotations

import math
import re
from collections import Counter
from functools import lru_cache

WORD = re.compile(r"[A-Za-z][A-Za-z'\-]+")
SENT_SPLIT = re.compile(r"(?<=[\.\?\!])\s+(?=[A-Z\(\"“])")


def narrative(section: str) -> str:
    """Narrative paragraphs only: drop table rows, keep headings as text."""
    out = []
    for ln in section.splitlines():
        if ln.startswith("[T] "):
            continue
        out.append(ln[4:] if ln.startswith("[H] ") else ln)
    return "\n".join(out)


def words(text: str) -> list[str]:
    return [w.lower().strip("'-") for w in WORD.findall(text)]


def sentences(text: str) -> list[str]:
    out = []
    for para in text.splitlines():
        out.extend(s.strip() for s in SENT_SPLIT.split(para) if len(s.split()) >= 4)
    return out


# ------------------------------------------------------------------ tone

@lru_cache(maxsize=1)
def lm_lists() -> dict[str, frozenset]:
    """Loughran-McDonald category word lists, read from the pysentiment2 package.

    Licence: the LM dictionary is free for academic research; commercial use
    needs permission from its authors. The dictionary is not copied into this
    repository. Returns empty lists if the package is not installed.
    """
    try:
        import csv
        import importlib.resources as ir
        path = ir.files("pysentiment2") / "static" / "LM.csv"
        cats = {"negative": set(), "positive": set(), "uncertainty": set(),
                "litigious": set(), "constraining": set(), "weak_modal": set(), "strong_modal": set()}
        with path.open(encoding="utf-8") as fh:
            for row in csv.DictReader(fh):
                w = row["Word"].lower()
                for col, cat in (("Negative", "negative"), ("Positive", "positive"),
                                 ("Uncertainty", "uncertainty"), ("Litigious", "litigious"),
                                 ("Constraining", "constraining")):
                    if row[col] not in ("0", ""):
                        cats[cat].add(w)
                if row["Modal"] == "3":
                    cats["weak_modal"].add(w)
                elif row["Modal"] == "1":
                    cats["strong_modal"].add(w)
        return {k: frozenset(v) for k, v in cats.items()}
    except Exception:  # package missing
        return {}


# Our own small hedging list, free of licence limits, for public display.
HEDGES = frozenset("""
approximately appear appears believe believes could estimate estimated expect expects
likely may might perhaps possible possibly potential potentially probable probably seem
seems should suggest uncertain uncertainty unclear unknown would anticipate anticipates
""".split())


def tone(text: str) -> dict:
    ws = words(text)
    n = len(ws) or 1
    c = Counter(ws)
    out = {"n_words": len(ws)}
    for cat, vocab in lm_lists().items():
        out[f"lm_{cat}"] = 1000 * sum(v for w, v in c.items() if w in vocab) / n
    out["hedge_rate"] = 1000 * sum(v for w, v in c.items() if w in HEDGES) / n
    if "lm_positive" in out:
        p, q = out["lm_positive"], out["lm_negative"]
        out["lm_net_tone"] = (p - q) / (p + q) if (p + q) else 0.0
    return out


# ------------------------------------------------------------------ change

def _cosine(a: Counter, b: Counter) -> float:
    if not a or not b:
        return float("nan")
    dot = sum(v * b.get(k, 0) for k, v in a.items())
    na = math.sqrt(sum(v * v for v in a.values()))
    nb = math.sqrt(sum(v * v for v in b.values()))
    return dot / (na * nb) if na and nb else float("nan")


def _norm_sent(s: str) -> str:
    s = re.sub(r"\d", "#", s.lower())
    return re.sub(r"[^a-z# ]", "", s).strip()


def change_vs_prior(cur: str, prev: str) -> dict:
    """Lazy-Prices style similarity plus a readable 'new sentences' share.
    Digits are masked so that updated figures alone do not count as change."""
    if not cur or not prev:
        return {}
    cw, pw = Counter(words(cur)), Counter(words(prev))
    cs = [_norm_sent(s) for s in sentences(cur)]
    ps = set(_norm_sent(s) for s in sentences(prev))
    new_share = sum(1 for s in cs if s not in ps) / len(cs) if cs else float("nan")
    return {
        "sim_cosine": _cosine(cw, pw),
        "sim_jaccard": len(set(cw) & set(pw)) / len(set(cw) | set(pw)) if (cw or pw) else float("nan"),
        "new_sentence_share": new_share,
        "length_change": (sum(cw.values()) - sum(pw.values())) / max(1, sum(pw.values())),
    }


# ------------------------------------------------------------------ specificity

NUM = re.compile(r"(?<![A-Za-z])\$?\d[\d,]*(\.\d+)?\s*(%|percent|million|billion|thousand)?", re.I)
YEAR = re.compile(r"\b(19|20)\d{2}\b")
MONTH = re.compile(r"\b(January|February|March|April|May|June|July|August|September|October|November|December)\b")
PROPER = re.compile(r"(?<=[a-z,;] )([A-Z][a-z]+(?: [A-Z][a-z]+)*)")


def specificity(text: str) -> dict:
    """Concrete detail per 1,000 words: numbers, dates and named things.
    The named-entity count is a cheap proxy (capitalised words mid-sentence)."""
    n = len(words(text)) or 1
    nums = len(NUM.findall(text))
    years = len(YEAR.findall(text))
    months = len(MONTH.findall(text))
    proper = len(PROPER.findall(text))
    return {
        "spec_numbers": 1000 * nums / n,
        "spec_dates": 1000 * (years + months) / n,
        "spec_names": 1000 * proper / n,
        "spec_total": 1000 * (nums + years + months + proper) / n,
    }


# ------------------------------------------------------------------ customers

CUSTOMER = re.compile(
    r"(?P<name>[A-Z][\w&\.\-]*(?:(?:,?\s|\s(?:of|and|&)\s)[A-Z][\w&\.\-]*){0,5})"
    r"[^\.]{0,80}?(?:accounted|represented|comprised)\s+for\s+(?:approximately\s+)?"
    r"(?P<pct>\d{1,2}(?:\.\d)?)\s?%\s+of\s+(?:our\s+|the\s+company'?s\s+)?(?:total\s+|consolidated\s+|net\s+)*"
    r"(?:revenue|revenues|sales|net sales)",
)
GENERIC_SUBJECTS = {"One", "Our", "No", "The", "Two", "Three", "Sales", "Revenue", "Revenues", "These",
                    "This", "Each", "Customer", "Customers", "Our Largest", "We", "In", "During", "Approximately"}


def major_customers(text: str) -> list[dict]:
    """Named customers disclosed at >=10% of revenue (ASC 280 disclosure)."""
    found = {}
    for m in CUSTOMER.finditer(narrative(text)):
        name = m.group("name").strip(" ,")
        pct = float(m.group("pct"))
        if pct < 5 or name.split(" ")[0] in GENERIC_SUBJECTS or len(name) < 3:
            continue
        found[name] = max(pct, found.get(name, 0))
    return [{"customer": k, "pct": v} for k, v in found.items()]
