"""Split Item 1A into individual risk factors, match them year to year, and
measure two new signals:

* tense shift: a risk factor that used to be written as something that *could*
  happen now says it *has* happened ("we have experienced", "in 2023 we ...").
* foreshadowing: each risk factor gets topic tags, and each topic maps to the
  8-K item that would report the risk coming true.
"""
from __future__ import annotations

import math
import re
from collections import Counter

from .text_features import sentences, words

# ------------------------------------------------------------------ splitting

CATEGORY_HINT = re.compile(r"^(risks?|general|other)\b.*\b(related|relating|associated|risks?|factors?)\b", re.I)


def split_risk_factors(section: str) -> list[dict]:
    """Risk factors are the emphasised caption lines ('[H] ') followed by body text.
    Short captions with no body before the next caption are category headers."""
    lines = section.splitlines()
    if lines and re.match(r"(\[H\] )?\s*item\s*1a", lines[0], re.I):
        lines = lines[1:]
    items: list[dict] = []
    cur = None
    category = ""
    for ln in lines:
        if ln.startswith("[T] "):
            continue
        if ln.startswith("[H] "):
            cap = ln[4:].strip()
            if len(cap.split()) < 3:
                continue
            if cur is not None and not cur["body"]:
                # previous caption had no body: it was a category header
                if len(cur["caption"].split()) <= 12 or CATEGORY_HINT.match(cur["caption"]):
                    category = cur["caption"]
                    cur = None
                else:
                    # caption continued over two emphasised lines
                    cur["caption"] += " " + cap
                    continue
            if cur is not None:
                items.append(cur)
            cur = {"caption": cap, "body": [], "category": category}
        elif cur is not None:
            cur["body"].append(ln)
    if cur is not None and cur["body"]:
        items.append(cur)
    out = []
    for it in items:
        body = "\n".join(it["body"]).strip()
        if len(body.split()) < 15:
            continue
        out.append({"caption": it["caption"], "body": body, "category": it["category"]})
    if len(out) >= 3:
        return out
    # Fallback for filings without emphasised captions: paragraphs as units.
    paras = [p for p in (l for l in lines if not l.startswith("[T] ")) if len(p.split()) > 40]
    return [{"caption": p.split(".")[0][:300], "body": p, "category": "", "fallback": True} for p in paras]


# ------------------------------------------------------------------ matching

def _vec(text: str) -> Counter:
    stop = {"the", "of", "and", "to", "a", "in", "or", "our", "we", "be", "could", "may", "for",
            "that", "is", "on", "by", "with", "as", "are", "an", "us", "which", "if", "its", "this",
            "these", "from", "have", "has", "not", "can", "other", "such", "any", "would", "will"}
    return Counter(w for w in words(text) if w not in stop and len(w) > 2)


def _cos(a: Counter, b: Counter) -> float:
    if not a or not b:
        return 0.0
    dot = sum(v * b.get(k, 0) for k, v in a.items())
    return dot / (math.sqrt(sum(v * v for v in a.values())) * math.sqrt(sum(v * v for v in b.values())))


def match(prev: list[dict], cur: list[dict], threshold: float = 0.45) -> list[tuple[int | None, int | None, float]]:
    """Greedy one-to-one matching on caption (weighted 2x) plus body words."""
    pv = [_vec(p["caption"] * 2 + " " + p["body"][:1500]) for p in prev]
    cv = [_vec(c["caption"] * 2 + " " + c["body"][:1500]) for c in cur]
    pairs = sorted(
        ((_cos(cv[j], pv[i]), i, j) for i in range(len(prev)) for j in range(len(cur))),
        reverse=True,
    )
    used_p, used_c, out = set(), set(), []
    for s, i, j in pairs:
        if s < threshold:
            break
        if i in used_p or j in used_c:
            continue
        used_p.add(i)
        used_c.add(j)
        out.append((i, j, s))
    out += [(i, None, 0.0) for i in range(len(prev)) if i not in used_p]
    out += [(None, j, 0.0) for j in range(len(cur)) if j not in used_c]
    return out


# ------------------------------------------------------------------ tense

REALIZED = re.compile(
    r"\b(we|the company|it|they)\s+(have|has|had)\s+(recently\s+|previously\s+|in the past\s+)?"
    r"(experienced|been\s+(subject|affected|impacted|named|required|unable|the target|the victim)|"
    r"incurred|recorded|identified|suffered|received|lost|failed|reduced|terminated|faced|seen)\b"
    r"|\b(we|the company)\s+(experienced|incurred|recorded|identified|suffered|received|lost|failed|"
    r"recognized|were\s+(subject|affected|impacted|named|required|unable)|terminated|reduced|announced)\b"
    r"|\b(this|these|such)\s+(has|have)\s+(adversely|negatively|materially)\s+(affected|impacted)\b"
    r"|\b(has|have)\s+(adversely|negatively|materially)\s+(affected|impacted)\s+(our|us)\b"
    r"|\bresulted in\s+(a\s+)?(loss|charge|impairment|decline|reduction|write)",
    re.I,
)
DATED = re.compile(
    r"\b(in|during|since)\s+(fiscal\s+(year\s+)?)?(19|20)\d{2}\b|\b(first|second|third|fourth)\s+quarter\s+of\s+(fiscal\s+)?(19|20)\d{2}\b",
    re.I,
)
PAST = re.compile(r"\b(was|were|had|has been|have been)\b|\b[a-z]{3,}ed\b", re.I)
HYPOTHETICAL = re.compile(r"\b(could|may|might|would|if|potential(ly)?|possible|possibly)\b", re.I)


def sentence_mode(s: str) -> str:
    """'realized' if the sentence reports something that already happened,
    'hypothetical' if it only says something could happen, else 'other'."""
    if REALIZED.search(s):
        return "realized"
    if DATED.search(s) and PAST.search(s) and not HYPOTHETICAL.search(s):
        return "realized"
    if HYPOTHETICAL.search(s):
        return "hypothetical"
    return "other"


def tense_profile(body: str) -> dict:
    ss = sentences(body)
    modes = Counter(sentence_mode(s) for s in ss)
    n = len(ss) or 1
    return {
        "n_sent": len(ss),
        "n_realized": modes["realized"],
        "n_hypothetical": modes["hypothetical"],
        "realized_share": modes["realized"] / n,
    }


def realized_sentences(body: str, limit: int = 3) -> list[str]:
    return [s for s in sentences(body) if sentence_mode(s) == "realized"][:limit]


# ------------------------------------------------------------------ topics

# topic -> (keyword pattern, 8-K items that would report the risk coming true)
TOPICS = {
    "cybersecurity": (r"cyber|data breach|security breach|hack|ransomware|unauthori[sz]ed access", ["1.05", "8.01"]),
    "going_concern_liquidity": (r"going concern|liquidity|sufficient cash|access to capital|refinanc", ["1.03", "2.04"]),
    "debt_covenants": (r"covenant|indebtedness|default under|credit agreement|acceleration", ["2.04", "1.03"]),
    "customer_concentration": (r"significant customers?|largest customers?|customer concentration|loss of (a|any|one) (major|key|significant) customer|small number of customers", ["1.02"]),
    "key_personnel": (r"key personnel|key employees|executive officers|management team|chief executive|succession", ["5.02"]),
    "internal_control": (r"internal control|material weakness|restat", ["4.02", "4.01"]),
    "impairment": (r"impairment|goodwill|write[- ]?down|write[- ]?off", ["2.06"]),
    "restructuring": (r"restructur|reorgani[sz]ation|exit activit|workforce reduction", ["2.05"]),
    "litigation_regulatory": (r"litigation|lawsuit|class action|investigation|subpoena|enforcement", ["8.01"]),
    "listing": (r"delist|listing standard|nyse|nasdaq", ["3.01"]),
    "supply_chain": (r"supplier|supply chain|sole source|single source|raw material", []),
    "tariffs_trade": (r"tariff|trade war|export control|sanction", []),
    "pandemic": (r"pandemic|covid|coronavirus|epidemic|public health", []),
    "ai_technology": (r"artificial intelligence|machine learning|\bai\b|generative", []),
    "climate": (r"climate change|greenhouse|carbon|extreme weather", []),
}
_topic_rx = {k: re.compile(v[0], re.I) for k, v in TOPICS.items()}


def topics_of(caption: str, body: str) -> list[str]:
    cap = caption.lower()
    head = body[:800].lower()
    return [k for k, rx in _topic_rx.items() if rx.search(cap) or len(rx.findall(head)) >= 2]


# ------------------------------------------------------------------ firm-year summary

def compare_years(prev_section: str, cur_section: str) -> tuple[dict, list[dict]]:
    """Firm-year risk-factor measures plus a row per current risk factor."""
    prev = split_risk_factors(prev_section) if prev_section else []
    cur = split_risk_factors(cur_section) if cur_section else []
    feats = {"rf_count": len(cur), "rf_fallback": int(bool(cur) and bool(cur[0].get("fallback")))}
    rows = []
    if not cur:
        return feats, rows
    pairs = match(prev, cur) if prev else [(None, j, 0.0) for j in range(len(cur))]
    added = removed = turned = 0
    realized_now = realized_before = 0
    added_topics: Counter = Counter()
    for i, j, s in pairs:
        if j is None:
            removed += 1
            continue
        c = cur[j]
        tp = tense_profile(c["body"])
        topics = topics_of(c["caption"], c["body"])
        row = {
            "caption": c["caption"][:300],
            "category": c["category"][:200],
            "words": len(words(c["body"])),
            "topics": ",".join(topics),
            "status": "added" if i is None else "kept",
            "match_score": round(s, 3),
            **tp,
        }
        if i is None:
            if prev:
                added += 1
                added_topics.update(topics)
        else:
            ptp = tense_profile(prev[i]["body"])
            body_sim = _cos(_vec(c["body"]), _vec(prev[i]["body"]))
            row["body_similarity"] = round(body_sim, 3)
            row["prev_n_realized"] = ptp["n_realized"]
            if body_sim < 0.9:
                row["status"] = "changed"
            if ptp["n_realized"] == 0 and tp["n_realized"] >= 1:
                turned += 1
                row["turned_realized"] = 1
                row["realized_examples"] = " || ".join(realized_sentences(c["body"]))[:1200]
            realized_now += tp["n_realized"]
            realized_before += ptp["n_realized"]
        rows.append(row)
    feats.update({
        "rf_added": added if prev else None,
        "rf_removed": removed if prev else None,
        "rf_added_share": added / len(cur) if prev else None,
        "rf_turned_realized": turned if prev else None,
        "rf_realized_sentences": sum(r["n_realized"] for r in rows),
        "rf_realized_delta_matched": (realized_now - realized_before) if prev else None,
        "rf_added_topics": ",".join(f"{k}:{v}" for k, v in added_topics.items()),
    })
    for t in TOPICS:
        feats[f"rf_topic_{t}"] = sum(1 for r in rows if t in r["topics"].split(","))
        feats[f"rf_added_topic_{t}"] = added_topics.get(t, 0)
    return feats, rows
