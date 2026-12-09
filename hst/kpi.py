"""KPI abandonment: operating metrics a company stops talking about.

From the MD&A (Item 7) we pull candidate metric names: phrases that sit right
before a number in narrative text, first cells of table rows, and a curated
list of well-known operating KPIs. A metric is 'dropped' when it was mentioned
at least MIN_PRIOR times last year and not at all this year.
"""
from __future__ import annotations

import re
from collections import Counter

CURATED = [
    "same-store sales", "same store sales", "comparable store sales", "comparable sales",
    "same-restaurant sales", "comparable restaurant sales", "subscribers", "subscriber",
    "paid memberships", "members", "monthly active users", "daily active users", "active users",
    "active customers", "active accounts", "average revenue per user", "arpu", "average revenue per unit",
    "churn", "net retention", "dollar-based net retention", "net revenue retention", "annual recurring revenue",
    "arr", "bookings", "net bookings", "backlog", "book-to-bill", "orders", "order intake",
    "remaining performance obligations", "revpar", "average daily rate", "occupancy", "load factor",
    "available seat miles", "revenue passenger miles", "yield", "utilization", "units shipped",
    "unit volume", "gross merchandise volume", "gross merchandise value", "gmv", "transactions",
    "total payment volume", "assets under management", "net flows", "net new assets", "net interest margin",
    "loan growth", "deposit growth", "combined ratio", "loss ratio", "expense ratio", "policies in force",
    "organic growth", "organic sales", "organic revenue", "store count", "new stores", "net store openings",
    "traffic", "average ticket", "average check", "conversion rate", "take rate", "installed base",
    "production volume", "proved reserves", "realized price", "lifting cost", "same-facility",
    "adjusted ebitda", "free cash flow", "adjusted earnings per share", "core earnings",
]
STOP = set("""
total net income revenue revenues sales cost costs expense expenses operating cash interest tax taxes
year years fiscal quarter period amount amounts million billion thousand percent increase decrease
compared prior primarily due our the a an of in to and for as was were by from with at million
change changes result results approximately respectively other others including include includes
""".split())

BEFORE_NUM = re.compile(
    r"([A-Za-z][A-Za-z\-]+(?:\s+[A-Za-z][A-Za-z\-]+){0,3})\s+(?:was|were|of|increased|decreased|grew|"
    r"declined|rose|fell|totaled|reached|improved)\s+(?:by\s+|to\s+|approximately\s+)?\$?\d",
)


def _clean(phrase: str) -> str | None:
    toks = [t for t in phrase.lower().split() if t]
    while toks and toks[0] in STOP:
        toks = toks[1:]
    if not toks or all(t in STOP for t in toks) or len(" ".join(toks)) < 4:
        return None
    return " ".join(toks)


def metric_mentions(section: str) -> Counter:
    c: Counter = Counter()
    low = section.lower()
    for k in CURATED:
        n = len(re.findall(r"(?<![a-z])" + re.escape(k) + r"(?![a-z])", low))
        if n:
            c["*" + k] += n  # '*' marks curated operating KPIs
    for ln in section.splitlines():
        if ln.startswith("[T] "):
            first = ln[4:].split(" | ")[0]
            if 1 <= len(first.split()) <= 6 and not re.search(r"\d", first):
                p = _clean(first)
                if p:
                    c["t:" + p] += 1
        else:
            for m in BEFORE_NUM.finditer(ln):
                p = _clean(m.group(1))
                if p:
                    c["n:" + p] += 1
    return c


MIN_PRIOR = 3


def compare(prev: Counter, cur: Counter) -> dict:
    dropped = [k for k, v in prev.items() if v >= MIN_PRIOR and cur.get(k, 0) == 0]
    added = [k for k, v in cur.items() if v >= MIN_PRIOR and prev.get(k, 0) == 0]
    cur_dropped = [k for k in dropped if k.startswith("*")]
    return {
        "kpi_tracked_prev": sum(1 for v in prev.values() if v >= MIN_PRIOR),
        "kpi_dropped": len(dropped),
        "kpi_added": len(added),
        "kpi_dropped_curated": len(cur_dropped),
        "kpi_dropped_share": len(dropped) / max(1, sum(1 for v in prev.values() if v >= MIN_PRIOR)),
        "kpi_dropped_list": "; ".join(sorted(k.split(":", 1)[-1].lstrip("*") for k in dropped))[:800],
        "kpi_dropped_curated_list": "; ".join(sorted(k.lstrip("*") for k in cur_dropped)),
    }
