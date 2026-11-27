"""Find references from a chunk of text to other specs, RFCs and clauses.

Handles the forms used in 3GPP text:
  "clause 5.18 of TS 23.501 [2]"      -> (TS 23.501, 5.18)
  "TS 23.501 [2], clause 5.18"        -> (TS 23.501, 5.18)
  "IETF RFC 9113 [14]"                -> (RFC 9113, "")
  "clause 6.1 of [14]"                -> resolved through the References list
  "see clause 4.2.2.2.1"              -> same document
"""

from __future__ import annotations

import re

from .models import Reference

CLAUSE_NUM = r"([A-Z]\.\d+(?:\.\d+)*|\d+(?:\.\d+)*[a-z]?)"
_NUM = r"(?:[A-Z]\.\d+(?:\.\d+)*|\d+(?:\.\d+)*[a-z]?)"
CLAUSE_LIST = rf"({_NUM}(?:\s*(?:,\s*and|,\s*or|,|and|or)\s*{_NUM})*)"
NUM_RE = re.compile(_NUM)
TARGET_RE = re.compile(
    r"(?:3GPP\s+)?\b(?P<typ>TS|TR)\s*(?P<spec>\d{2}\.\d{3}(?:-\d+)?)(?:\s*\[(?P<n1>\d+)\])?"
    r"|(?:IETF\s+)?\bRFC\s*(?P<rfc>\d{3,5})\b(?:\s*\[(?P<n2>\d+)\])?"
)
BEFORE_RE = re.compile(rf"\b(?:sub)?(?:clause|section)s?\s+{CLAUSE_LIST}\s+(?:of|in)\s+(?:the\s+)?\[?$", re.I)
AFTER_RE = re.compile(rf"^,?\s*(?:sub)?(?:clause|section)s?\s+{CLAUSE_LIST}", re.I)
BARE_REF_RE = re.compile(rf"(?:\b(?:clause|section)\s+{CLAUSE_NUM}\s+of\s+)?\[(\d+)\]", re.I)
SELF_CLAUSE_RE = re.compile(rf"\b(?:clause|subclause|section)\s+{CLAUSE_NUM}", re.I)


def _overlaps(start: int, end: int, spans: list[tuple[int, int]]) -> bool:
    return any(start < e and s < end for s, e in spans)


def extract_refs(text: str, self_doc: str, ref_map: dict[int, Reference]) -> list[tuple[str, str, str, int | None]]:
    """Return unique (to_doc, to_clause, kind, ref_no) tuples. kind is 3gpp | rfc | self."""
    found: list[tuple[str, str, str, int | None]] = []
    spans: list[tuple[int, int]] = []

    for m in TARGET_RE.finditer(text):
        if m.group("spec"):
            doc, kind, n = f"{m.group('typ')} {m.group('spec')}", "3gpp", m.group("n1")
        else:
            doc, kind, n = f"RFC {int(m.group('rfc'))}", "rfc", m.group("n2")
        start, end, clauses = m.start(), m.end(), [""]
        window_start = max(0, start - 150)
        before = BEFORE_RE.search(text[window_start:start])
        if before:
            clauses, start = NUM_RE.findall(before.group(1)), window_start + before.start()
        else:
            after = AFTER_RE.match(text[end:end + 150])
            if after:
                clauses, end = NUM_RE.findall(after.group(1)), end + after.end()
        spans.append((start, end))
        for clause in clauses:
            if doc != self_doc:
                found.append((doc, clause, kind, int(n) if n else None))
            elif clause:
                found.append((doc, clause, "self", None))

    for m in BARE_REF_RE.finditer(text):
        if _overlaps(m.start(), m.end(), spans):
            continue
        ref = ref_map.get(int(m.group(2)))
        if ref is None or ref.target_doc is None:
            continue
        spans.append((m.start(), m.end()))
        found.append((ref.target_doc, m.group(1) or "", ref.kind, ref.ref_no))

    for m in SELF_CLAUSE_RE.finditer(text):
        if not _overlaps(m.start(), m.end(), spans):
            found.append((self_doc, m.group(1), "self", None))

    unique, seen = [], set()
    for item in found:
        key = (item[0], item[1])
        if key not in seen:
            seen.add(key)
            unique.append(item)
    return unique


def ref_label(doc: str, clause: str) -> str:
    return f"{doc} §{clause}" if clause else doc
