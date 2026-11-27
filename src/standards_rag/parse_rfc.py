"""Parse an IETF RFC in plain-text format into numbered sections and blocks."""

from __future__ import annotations

import re

from .models import Block, DocMeta, ParsedDoc, Section

PAGE_FOOTER_RE = re.compile(r"\[Page \d+\]\s*$")
PAGE_HEADER_RE = re.compile(r"^RFC \d+\s{2,}.*\s{2,}\S.*\d{4}\s*$")
SECTION_RE = re.compile(r"^(\d+(?:\.\d+)*)\.?\s{1,4}(\S.{0,120})$")
APPENDIX_RE = re.compile(r"^Appendix\s+([A-Z])\.?\s+(\S.{0,120})$")
APPENDIX_SUB_RE = re.compile(r"^([A-Z](?:\.\d+)+)\.?\s{1,4}(\S.{0,120})$")
FIGURE_RE = re.compile(r"(\+[-=+]{2,}|\|.*\||-{4,}>|<-{3,}|^\s{8,}\S)")

KEEP_UNNUMBERED = {"abstract", "introduction"}
SKIP_UNNUMBERED = {
    "status of this memo", "copyright notice", "table of contents", "authors' addresses",
    "author's address", "authors addresses", "index", "acknowledgements", "acknowledgments",
    "contributors", "full copyright statement", "intellectual property",
}


def _strip_pagination(text: str) -> list[str]:
    lines = []
    for line in text.replace("\r\n", "\n").split("\n"):
        line = line.replace("\f", "")
        if PAGE_FOOTER_RE.search(line) or PAGE_HEADER_RE.match(line):
            continue
        lines.append(line.rstrip())
    return lines


def _heading(line: str) -> tuple[str | None, str] | None:
    """Return (clause, title) when a column-0 line is a section heading, else None."""
    if not line or line[0].isspace():
        return None
    for regex in (SECTION_RE, APPENDIX_RE, APPENDIX_SUB_RE):
        m = regex.match(line)
        if m and not m.group(2).endswith(("....", ".")):
            return m.group(1), m.group(2).strip()
    key = line.strip().lower()
    if key in KEEP_UNNUMBERED or key in SKIP_UNNUMBERED:
        return None, line.strip()
    return None


def _paragraph_blocks(lines: list[str]) -> list[Block]:
    """Split on blank lines. Diagrams and indented code keep their line breaks; prose is re-flowed."""
    blocks, buf = [], []

    def flush():
        if not buf:
            return
        indents = [len(l) - len(l.lstrip()) for l in buf if l.strip()]
        base = min(indents) if indents else 0
        dedented = [l[base:] for l in buf]
        if any(FIGURE_RE.search(l) for l in buf) or (indents and max(indents) - base >= 6):
            blocks.append(Block("code", "\n".join(dedented), "pre"))
        else:
            blocks.append(Block("para", " ".join(" ".join(buf).split()), "p"))
        buf.clear()

    for line in lines:
        if line.strip():
            buf.append(line)
        else:
            flush()
    flush()
    return blocks


def parse_rfc(text: str, meta: DocMeta) -> ParsedDoc:
    lines = _strip_pagination(text)
    sections: list[Section] = []
    current: Section | None = None
    skipping = False
    body: list[str] = []

    def close():
        if current is not None and not skipping:
            current.blocks = _paragraph_blocks(body)
            if current.blocks:
                sections.append(current)
        body.clear()

    for line in lines:
        head = _heading(line)
        if head is None:
            body.append(line)
            continue
        close()
        clause, title = head
        if clause is None:
            skipping = title.lower() in SKIP_UNNUMBERED
            current = Section(title, title, "")
        else:
            skipping = title.lower() in SKIP_UNNUMBERED
            parent = clause.rsplit(".", 1)[0] if "." in clause else ""
            current = Section(clause, title, parent)
    close()
    return ParsedDoc(meta=meta, sections=sections)
