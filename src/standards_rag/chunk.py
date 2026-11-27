"""Clause-aware chunking.

Rules (design section 5.3):
- A chunk never crosses a clause boundary.
- Prose is packed up to max_tokens, splitting only between paragraphs.
- A numbered procedure step ("3.<TAB>From AMF to SMF: ...") and its continuation paragraphs stay
  together; a step longer than max_tokens is split, and each piece keeps its step number.
- Tables and code (ASN.1, OpenAPI, ABNF) become their own chunks; long ones are split by row or line.
- Every chunk text starts with a prefix naming the document, version, release, clause and title.
"""

from __future__ import annotations

import hashlib
import re
from dataclasses import dataclass
from datetime import datetime, timezone

from .models import Block, ParsedDoc, Reference, Section
from .xref import extract_refs, ref_label

STEP_RE = re.compile(r"^(\d{1,2}[a-z]?)\.\s")
CONTINUATION_STYLES = {"B2", "B3", "B4", "B5", "NO", "NW", "EW", "EX", "EditorsNote", "Editor's Note"}
SENTENCE_SPLIT_RE = re.compile(r"(?<=[.;:])\s+")


def approx_tokens(text: str) -> int:
    """About 4 characters per token for English technical text; avoids loading a tokenizer."""
    return max(1, len(text) // 4)


@dataclass
class Unit:
    text: str
    step: str | None = None


@dataclass
class Edge:
    from_clause: str
    to_doc: str
    to_clause: str
    kind: str
    ref_no: int | None
    count: int = 1


def _prose_units(blocks: list[Block], detect_steps: bool) -> list[Unit]:
    units: list[Unit] = []
    for b in blocks:
        step = STEP_RE.match(b.text) if detect_steps else None
        if step:
            units.append(Unit(b.text, step.group(1)))
        elif units and (units[-1].step or b.style in CONTINUATION_STYLES):
            units[-1].text += "\n" + b.text
        else:
            units.append(Unit(b.text))
    return units


def _split_long(text: str, max_tokens: int) -> list[str]:
    pieces, cur = [], ""
    parts = [p for line in text.split("\n") for p in SENTENCE_SPLIT_RE.split(line)]
    for part in parts:
        while approx_tokens(part) > max_tokens:  # a single unbroken run of text
            cut = max_tokens * 4
            pieces.append(part[:cut])
            part = part[cut:]
        candidate = f"{cur} {part}".strip() if cur else part
        if cur and approx_tokens(candidate) > max_tokens:
            pieces.append(cur)
            cur = part
        else:
            cur = candidate
    if cur:
        pieces.append(cur)
    return pieces


def _pack(units: list[Unit], max_tokens: int, min_tokens: int) -> list[list[Unit]]:
    groups: list[list[Unit]] = []
    cur: list[Unit] = []
    cur_tokens = 0
    for u in units:
        t = approx_tokens(u.text)
        if t > max_tokens:
            if cur:
                groups.append(cur)
                cur, cur_tokens = [], 0
            groups.extend([Unit(piece, u.step)] for piece in _split_long(u.text, max_tokens))
            continue
        if cur and cur_tokens + t > max_tokens:
            groups.append(cur)
            cur, cur_tokens = [], 0
        cur.append(u)
        cur_tokens += t
    if cur:
        groups.append(cur)
    # Fold a short tail into the previous chunk when the result stays near the limit.
    if len(groups) > 1:
        tail = sum(approx_tokens(u.text) for u in groups[-1])
        prev = sum(approx_tokens(u.text) for u in groups[-2])
        if tail < min_tokens and prev + tail <= max_tokens * 1.25:
            groups[-2].extend(groups.pop())
    return groups


def _split_lines(text: str, max_tokens: int, header: str = "") -> list[str]:
    pieces, cur = [], []
    budget = max_tokens - approx_tokens(header)
    for line in text.split("\n"):
        if cur and approx_tokens("\n".join(cur + [line])) > budget:
            pieces.append("\n".join(([header] if header else []) + cur))
            cur = []
        cur.append(line)
    if cur:
        pieces.append("\n".join(([header] if header else []) + cur))
    return pieces


def _section_pieces(sec: Section, max_tokens: int, min_tokens: int, detect_steps: bool) -> list[tuple[str, str, list[str]]]:
    """Return (chunk_type, body, steps) tuples for one clause, in reading order."""
    out: list[tuple[str, str, list[str]]] = []
    prose: list[Block] = []
    code: list[str] = []
    caption = ""

    def flush_prose():
        if prose:
            for group in _pack(_prose_units(prose, detect_steps), max_tokens, min_tokens):
                steps = list(dict.fromkeys(u.step for u in group if u.step))
                body = "\n".join(u.text for u in group)
                out.append(("procedure_step" if steps else "text", body, steps))
            prose.clear()

    def flush_code():
        if code:
            for piece in _split_lines("\n".join(code), max_tokens):
                out.append(("code", piece, []))
            code.clear()

    for b in sec.blocks:
        if b.kind != "code":
            flush_code()
        if b.kind == "code":
            flush_prose()
            code.append(b.text)
        elif b.kind == "table":
            flush_prose()
            rows = b.text.split("\n")
            header = "\n".join(filter(None, [f"Table: {caption}" if caption else "", rows[0]]))
            for piece in _split_lines("\n".join(rows[1:]) or rows[0], max_tokens, header):
                out.append(("table", piece, []))
            caption = ""
        elif b.kind == "caption" and b.style == "TH":
            caption = b.text  # TH captions precede their table
        else:
            if caption:
                prose.append(Block("para", caption, "TH"))
                caption = ""
            prose.append(b)
    flush_code()
    flush_prose()
    return out


def chunk_id(doc_id: str, version: str, clause: str, seq: int) -> str:
    return hashlib.sha1(f"{doc_id}|{version}|{clause}|{seq}".encode()).hexdigest()[:20]


def make_chunks(doc: ParsedDoc, max_tokens: int = 800, min_tokens: int = 400) -> tuple[list[dict], list[Edge]]:
    """Return LanceDB-ready chunk records (without vectors) and the cross-reference edges."""
    meta = doc.meta
    ref_map: dict[int, Reference] = {r.ref_no: r for r in doc.references}
    # numbered lists in RFCs are not procedure steps; CRs in TDocs carry spec text with steps
    detect_steps = meta.source_type in ("3gpp_spec", "3gpp_tdoc")
    now = datetime.now(timezone.utc).isoformat(timespec="seconds")
    records: list[dict] = []
    edges: dict[tuple[str, str, str], Edge] = {}

    for sec in doc.sections:
        if sec.clause == "front":
            prefix = f"{meta.label} {sec.title}"
        elif sec.clause != sec.title:
            prefix = f"{meta.label} §{sec.clause} {sec.title}"
        else:
            prefix = f"{meta.label} {sec.title}"
        for seq, (ctype, body, steps) in enumerate(_section_pieces(sec, max_tokens, min_tokens, detect_steps)):
            refs = extract_refs(body, meta.doc_id, ref_map)
            for to_doc, to_clause, kind, ref_no in refs:
                key = (sec.clause, to_doc, to_clause)
                if key in edges:
                    edges[key].count += 1
                else:
                    edges[key] = Edge(sec.clause, to_doc, to_clause, kind, ref_no)
            step_note = f" Step {', '.join(steps)}" if steps else ""
            records.append({
                "chunk_id": chunk_id(meta.doc_id, meta.version, sec.clause, seq),
                "text": f"{prefix}{step_note}\n{body}",
                "source_type": meta.source_type,
                "doc_id": meta.doc_id,
                "version": meta.version,
                "release": meta.release,
                "series": meta.series,
                "stage": meta.stage if meta.stage is not None else -1,
                "wg": meta.wg,
                "clause_path": sec.clause,
                "parent_clause": sec.parent,
                "title": sec.title,
                "chunk_type": ctype,
                "steps": ",".join(steps),
                "seq": seq,
                "refs": [ref_label(d, c) for d, c, k, _ in refs if k != "self"],
                "url": meta.url,
                "ingested_at": now,
            })
    return records, list(edges.values())
