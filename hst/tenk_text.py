"""Turn a 10-K HTML document into marked-up plain text and pull out its sections.

Line markers in the plain text:
  "[H] " a line whose text is fully bold or italic (a heading or a risk-factor caption)
  "[T] " a table row, cells joined by " | "
Everything else is narrative text, one paragraph per line.
"""
from __future__ import annotations

import gzip
import re
from dataclasses import dataclass

from bs4 import BeautifulSoup, NavigableString, Tag

BLOCK = {
    "p", "div", "br", "li", "ul", "ol", "h1", "h2", "h3", "h4", "h5", "h6",
    "tr", "table", "section", "article", "center", "blockquote", "pre",
}
_ws = re.compile(r"[ \t    ​]+")


def _is_emphasised(tag: Tag) -> bool:
    if tag.name in ("b", "strong", "i", "em", "u"):
        return True
    style = (tag.get("style") or "").replace(" ", "").lower()
    return (
        "font-weight:bold" in style
        or "font-weight:700" in style
        or "font-weight:600" in style
        or "font-style:italic" in style
        or "text-decoration:underline" in style
    )


def _emph_chars(node) -> tuple[int, int]:
    """(emphasised characters, total characters) of the visible text in node."""
    if isinstance(node, NavigableString):
        n = len(str(node).strip())
        return 0, n
    if not isinstance(node, Tag):
        return 0, 0
    if _is_emphasised(node):
        n = len(node.get_text(" ", strip=True))
        return n, n
    e = t = 0
    for c in node.children:
        ce, ct = _emph_chars(c)
        e += ce
        t += ct
    return e, t


def html_to_text(html: bytes | str) -> str:
    soup = BeautifulSoup(html, "lxml")
    for bad in soup(["script", "style", "head", "title"]):
        bad.decompose()
    # Inline XBRL keeps a hidden header full of machine data.
    for hdr in soup.find_all(re.compile(r"^ix:header$", re.I)):
        hdr.decompose()
    for hidden in soup.find_all(style=re.compile(r"display:\s*none", re.I)):
        hidden.decompose()

    lines: list[str] = []

    def emit(text: str, prefix: str = "") -> None:
        text = _ws.sub(" ", text).strip()
        if text:
            lines.append(prefix + text)

    def walk(node) -> None:
        if isinstance(node, NavigableString):
            return
        if not isinstance(node, Tag):
            return
        if node.name == "table":
            for tr in node.find_all("tr"):
                cells = [_ws.sub(" ", td.get_text(" ", strip=True)).strip() for td in tr.find_all(["td", "th"])]
                cells = [c for c in cells if c and c not in ("$", "%", ")", "(")]
                if cells:
                    emit(" | ".join(cells), "[T] ")
            return
        # A block whose children are all inline: emit it as one paragraph.
        child_blocks = [c for c in node.children if isinstance(c, Tag) and c.name in BLOCK]
        if node.name in BLOCK and not child_blocks:
            txt = node.get_text(" ", strip=True)
            if txt:
                e, t = _emph_chars(node)
                emit(txt, "[H] " if t and e / t > 0.9 else "")
            return
        # Mixed content: inline runs between child blocks become paragraphs.
        buf: list = []

        def flush() -> None:
            if not buf:
                return
            txt = " ".join(
                (b.get_text(" ", strip=True) if isinstance(b, Tag) else str(b)) for b in buf
            )
            e = t = 0
            for b in buf:
                be, bt = _emph_chars(b)
                e += be
                t += bt
            emit(txt, "[H] " if t and e / t > 0.9 else "")
            buf.clear()

        for c in node.children:
            if isinstance(c, Tag) and c.name in BLOCK:
                flush()
                walk(c)
            else:
                buf.append(c)
        flush()

    walk(soup.body or soup)
    # Drop bare page numbers and "Table of Contents" back-links.
    out = [
        ln for ln in lines
        if not re.fullmatch(r"(\[[HT]\] )?(page )?[-–—]?\s*\d{1,3}\s*[-–—]?", ln, re.I)
        and not re.fullmatch(r"(\[[HT]\] )?(back to |return to )?table of contents", ln, re.I)
    ]
    return "\n".join(out)


# ---------------------------------------------------------------- sections

ITEM_PATTERNS = {
    "item1": r"item\s*1\s*[\.\:\-–—]?\s*business",
    "item1a": r"item\s*1a\s*[\.\:\-–—]?\s*risk\s*factors",
    "item1b": r"item\s*1b\s*[\.\:\-–—]?\s*unresolved",
    "item1c": r"item\s*1c\s*[\.\:\-–—]?\s*cybersecurity",
    "item2": r"item\s*2\s*[\.\:\-–—]?\s*(description\s*of\s*)?propert",
    "item3": r"item\s*3\s*[\.\:\-–—]?\s*legal\s*proceedings",
    "item4": r"item\s*4\s*[\.\:\-–—]?\s*(mine\s*safety|submission|\(?removed|reserved)",
    "item5": r"item\s*5\s*[\.\:\-–—]?\s*market",
    "item6": r"item\s*6\s*[\.\:\-–—]?\s*(selected|\[?reserved)",
    "item7": r"item\s*7\s*[\.\:\-–—]?\s*management[’'`s\s]*\s*discussion",
    "item7a": r"item\s*7a\s*[\.\:\-–—]?\s*quantitative",
    "item8": r"item\s*8\s*[\.\:\-–—]?\s*financial\s*statements",
    "item9": r"item\s*9\s*[\.\:\-–—]?\s*changes\s*in",
}
ORDER = list(ITEM_PATTERNS)
SECTION_ENDS = {
    "item1": ["item1a", "item1b", "item1c", "item2"],
    "item1a": ["item1b", "item1c", "item2", "item3"],
    "item3": ["item4", "item5"],
    "item7": ["item7a", "item8"],
}
_compiled = {k: re.compile(r"(?im)^(\[[HT]\] )?\s*(part\s+i+\s*[\.,]?\s*)?" + v) for k, v in ITEM_PATTERNS.items()}


@dataclass
class Sections:
    item1: str = ""
    item1a: str = ""
    item3: str = ""
    item7: str = ""
    notes: str = ""

    def as_dict(self) -> dict:
        return {"item1": self.item1, "item1a": self.item1a, "item3": self.item3, "item7": self.item7}


def extract_sections(text: str) -> Sections:
    """Pick each section as the longest span between its heading and the next
    item heading. Table-of-contents hits are short, so the longest span wins."""
    starts = {k: [m.start() for m in rx.finditer(text)] for k, rx in _compiled.items()}
    out = Sections()
    notes = []
    for sec, enders in SECTION_ENDS.items():
        best = ""
        for s in starts.get(sec, []):
            ends = [e for k in enders for e in starts.get(k, []) if e > s]
            e = min(ends) if ends else min(len(text), s + 400_000)
            span = text[s:e]
            if len(span) > len(best):
                best = span
        if not best:
            notes.append(f"{sec}:missing")
        elif len(best.split()) < 250:
            notes.append(f"{sec}:short")
        setattr(out, sec, best)
    if re.search(r"incorporated\s+(herein\s+)?by\s+reference", out.item7[:3000], re.I) and len(out.item7.split()) < 1500:
        notes.append("item7:by_reference")
    out.notes = ";".join(notes)
    return out


def write_gz(path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(gzip.compress(text.encode("utf-8")))


def read_gz(path) -> str:
    return gzip.decompress(path.read_bytes()).decode("utf-8")
