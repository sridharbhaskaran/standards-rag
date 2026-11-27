"""Parse a 3GPP specification (.docx) into numbered clauses, blocks and its References list."""

from __future__ import annotations

import posixpath
import re
import shutil
import subprocess
import zipfile
from html.parser import HTMLParser
from pathlib import Path

from docx import Document
from docx.oxml.ns import qn
from docx.text.paragraph import Paragraph

from .models import Block, DocMeta, ParsedDoc, Reference, Section

ANNEX_RE = re.compile(r"^Annex\s+([A-Z]{1,2})\b\s*(?:\([^)]*\))?\s*:?\s*(.*)$")
CLAUSE_HEADING_RE = re.compile(r"^([A-Z]{1,2}\.\d+(?:\.\d+)*|\d+(?:\.\d+)*[a-z]?)\s+(\S.*)$")
REF_ENTRY_RE = re.compile(r"^\[(\d+)\]\s*(.+)$")
SPEC_MENTION_RE = re.compile(r"\b(TS|TR)\s*(\d{2}\.\d{3}(?:-\d+)?)")
RFC_MENTION_RE = re.compile(r"\bRFC\s*(\d{1,5})\b")

CODE_STYLES = {"PL"}
CAPTION_STYLES = {"TH", "TF"}
DOC_EXTENSIONS = {".docx", ".docm", ".doc", ".rtf"}  # .docm: .docx with macros (RAN1 reports 2018); .rtf: RAN3#121-bis report
HTML_EXTENSIONS = {".htm", ".html"}  # SA2 e-meeting reports (2020-21) are Word pages saved as HTML
# "Strict Open XML" .docx (rare, e.g. S2-1901287) uses these namespaces; python-docx reads only the usual
# "Transitional" ones (http://schemas.openxmlformats.org/<part>/2006/...).
STRICT_NS_RE = re.compile(rb"http://purl\.oclc\.org/ooxml/([A-Za-z]+)/")
MACRO_MAIN_TYPE = b"application/vnd.ms-word.document.macroEnabled.main+xml"
DOCX_MAIN_TYPE = b"application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"
RELATIONSHIP_RE = re.compile(rb"<Relationship\b[^>]*?/>")
# Converting .doc or .rtf with textutil loses the paragraph styles; a heading is then a short
# "8.1<TAB>Title" paragraph. The table of contents survives as "4.1<TAB>Title<TAB> PAGEREF _Toc… \h 12".
TEXT_HEADING_RE = re.compile(r"^(?:\d+(?:\.\d+)*[a-z]?|[A-Z]\.\d+(?:\.\d+)*)\t\S")
TOC_ENTRY_RE = re.compile(r'^(?:TOC\s+(?:\\\w\s+"[^"]*"\s*)*)?(.+?)\t\s*PAGEREF\b')
CONVERTED_EXTENSIONS = {".doc", ".rtf"}
ATTACHMENT_EXTENSIONS = {".yaml", ".yml", ".json", ".abnf", ".asn", ".asn1", ".txt"}


def clean(text: str) -> str:
    """Normalise the non-breaking spaces 3GPP uses between "clause" / "TS" and the number."""
    return text.replace("\xa0", " ").replace("‑", "-").strip()


def parse_heading(text: str) -> tuple[str | None, str]:
    """Split "4.3.2.2.1<TAB>Title" or "Annex A (normative):<LF>Title" into (clause, title)."""
    t = " ".join(text.split())
    m = ANNEX_RE.match(t)
    if m:
        return m.group(1), m.group(2) or f"Annex {m.group(1)}"
    m = CLAUSE_HEADING_RE.match(t)
    if m:
        return m.group(1), m.group(2)
    return None, t


def parent_of(clause: str) -> str:
    return clause.rsplit(".", 1)[0] if "." in clause else ""


def extract_zip(zip_path: Path, dest: Path) -> tuple[list[Path], list[str]]:
    """Extract the Word file(s) and attachments by basename only, so archive paths cannot escape dest.

    An archive without a Word file but with HTML pages (SA2 e-meeting reports) returns the pages instead,
    leaving out an annex page when there is a main one.
    """
    dest.mkdir(parents=True, exist_ok=True)
    docs, pages, attachments = [], [], []
    with zipfile.ZipFile(zip_path) as zf:
        for info in zf.infolist():
            if info.is_dir():
                continue
            name = Path(info.filename).name
            ext = Path(name).suffix.lower()
            # "~$..." is a Word lock file left in the archive, not a document
            if not name or name.startswith((".", "~$")) or ext not in DOC_EXTENSIONS | HTML_EXTENSIONS | ATTACHMENT_EXTENSIONS:
                continue
            target = dest / name
            with zf.open(info) as src, target.open("wb") as out:
                shutil.copyfileobj(src, out)
            if ext in DOC_EXTENSIONS:
                docs.append(target)
            elif ext in HTML_EXTENSIONS:
                pages.append(target)
            else:
                attachments.append(name)
    if not docs:
        main = [p for p in pages if "annex" not in p.name.lower()]
        docs = main or pages
    return sorted(docs), sorted(attachments)


def ensure_docx(path: Path) -> Path:
    """Old specs ship as binary .doc. Convert with macOS textutil or LibreOffice when available.
    A .docx or .docm that python-docx cannot open as is gets a readable copy (see _readable)."""
    if path.suffix.lower() in {".docx", ".docm"}:
        return _readable(path)
    out = path.with_suffix(".docx")
    if out.exists():
        return out
    if shutil.which("textutil"):
        cmd = ["textutil", "-convert", "docx", "-output", str(out), str(path)]
    elif shutil.which("soffice"):
        cmd = ["soffice", "--headless", "--convert-to", "docx", "--outdir", str(path.parent), str(path)]
    else:
        raise RuntimeError(f"{path.name} is a .doc file; install LibreOffice (soffice) to convert it")
    subprocess.run(cmd, check=True, capture_output=True, timeout=600)
    return out


def _readable(path: Path) -> Path:
    """Return path, or a copy (<name>.readable.docx) that python-docx can open, for a file that:
    uses the Strict Open XML namespaces (S2-1901287); is a macro-enabled .docm (its main part has another
    content type); or has a relationship to a part missing from the archive (R1-2005160: image "NULL")."""
    with zipfile.ZipFile(path) as zf:
        names = set(zf.namelist())
        fixed: dict[str, bytes] = {}
        for name in names:
            if not name.endswith((".xml", ".rels")):
                continue
            data = original = zf.read(name)
            data = STRICT_NS_RE.sub(lambda m: b"http://schemas.openxmlformats.org/" + m.group(1) + b"/2006/", data)
            if name == "[Content_Types].xml":
                data = data.replace(MACRO_MAIN_TYPE, DOCX_MAIN_TYPE)
            if name.endswith(".rels"):
                data = RELATIONSHIP_RE.sub(lambda m: _drop_missing(m.group(0), name, names), data)
            if data != original:
                fixed[name] = data
        if not fixed:
            return path
        out = path.with_name(path.stem + ".readable.docx")
        with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as dst:
            for info in zf.infolist():
                dst.writestr(info, fixed.get(info.filename) or zf.read(info.filename))
    return out


def _drop_missing(rel: bytes, rels_name: str, names: set[str]) -> bytes:
    """An internal relationship whose target part is not in the archive is removed."""
    if b'TargetMode="External"' in rel:
        return rel
    m = re.search(rb'Target="([^"]*)"', rel)
    if not m:
        return rel
    target = m.group(1).decode("utf-8", "replace")
    if target.startswith("/"):
        part = target.lstrip("/")
    else:
        source_dir = posixpath.dirname(posixpath.dirname(rels_name))  # word/_rels/x.rels -> word
        part = posixpath.normpath(posixpath.join(source_dir, target))
    return rel if part in names else b""


class _HtmlBlocks(HTMLParser):
    """Blocks of a Word page saved as HTML: <h1> are numbered (agenda) headings, other headings and paragraphs
    are text, a table becomes one table block with " | " between cells."""

    BLOCK_TAGS = {"p", "h1", "h2", "h3", "h4", "h5", "h6", "li", "div"}
    SKIP_TAGS = {"head", "style", "script", "title"}

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.blocks: list[Block] = []
        self.text: list[str] = []
        self.tag = "p"
        self.skip = 0
        self.rows: list[list[str]] | None = None
        self.cell: list[str] | None = None

    def handle_starttag(self, tag, attrs):
        if tag in self.SKIP_TAGS:
            self.skip += 1
        elif tag == "table":
            self._flush()
            self.rows = []
        elif tag == "tr" and self.rows is not None:
            self.rows.append([])
        elif tag in ("td", "th") and self.rows is not None:
            self.cell = []
        elif tag == "br":
            self._add(" ")
        elif tag in self.BLOCK_TAGS and self.cell is None:
            self._flush()
            self.tag = tag

    def handle_endtag(self, tag):
        if tag in self.SKIP_TAGS:
            self.skip = max(0, self.skip - 1)
        elif tag in ("td", "th") and self.cell is not None:
            if self.rows:
                self.rows[-1].append(clean(" ".join("".join(self.cell).split())))
            self.cell = None
        elif tag == "table" and self.rows is not None:
            rows = [" | ".join(r) for r in self.rows if any(r)]
            if rows:
                self.blocks.append(Block("table", "\n".join(rows), "table"))
            self.rows = None
        elif tag in self.BLOCK_TAGS and self.cell is None:
            self._flush()

    def handle_data(self, data):
        if not self.skip:
            self._add(data)

    def _add(self, text: str) -> None:
        (self.cell if self.cell is not None else self.text).append(text)

    def _flush(self) -> None:
        text = clean(" ".join("".join(self.text).split()))
        if text:
            self.blocks.append(Block("heading" if self.tag == "h1" else "para", text, self.tag))
        self.text = []
        self.tag = "p"


def read_html_blocks(path: Path) -> list[Block]:
    raw = path.read_bytes()
    m = re.search(rb"charset=[\"']?([\w-]+)", raw[:4000], re.I)
    try:
        text = raw.decode(m.group(1).decode() if m else "windows-1252", errors="replace")
    except LookupError:
        text = raw.decode("windows-1252", errors="replace")
    parser = _HtmlBlocks()
    parser.feed(text)
    parser.close()
    parser._flush()
    return parser.blocks


def _paragraph_kind(style: str) -> str | None:
    lowered = style.lower()
    if lowered.startswith("toc") or style == "TT":
        return None  # table of contents
    if style.startswith("Heading"):
        return "heading"
    if style in CODE_STYLES:
        return "code"
    if style in CAPTION_STYLES:
        return "caption"
    return "para"


def _cell_text(tc) -> str:
    paras = []
    for p in tc.iter(qn("w:p")):
        paras.append("".join(t.text or "" for t in p.iter(qn("w:t"))))
    return clean(" ".join(p for p in paras if p.strip()))


_SKIPPED_REVISIONS = {qn("w:del"), qn("w:moveFrom")}


def _visible_text(el) -> str:
    """Paragraph text including tracked insertions and excluding tracked deletions.

    python-docx's Paragraph.text skips runs inside <w:ins>, which is where a CR's new text lives.
    """
    parts: list[str] = []

    def walk(node):
        for child in node:
            if child.tag in _SKIPPED_REVISIONS:
                continue
            if child.tag == qn("w:t"):
                parts.append(child.text or "")
            elif child.tag == qn("w:tab"):
                parts.append("\t")
            elif child.tag in (qn("w:br"), qn("w:cr")):
                parts.append("\n")
            else:
                walk(child)

    walk(el)
    return "".join(parts)


def read_docx_blocks(path: Path, include_insertions: bool = False) -> tuple[list[Block], str]:
    """Return the body as blocks in reading order, plus the title from the document properties.

    include_insertions: read paragraph text from the XML so tracked insertions are kept (CRs, TDocs).
    """
    doc = Document(str(path))
    style_names = {s.style_id: s.name for s in doc.styles}
    blocks: list[Block] = []
    for el in doc.element.body.iterchildren():
        if el.tag == qn("w:p"):
            ppr = el.find(qn("w:pPr"))
            pstyle = ppr.find(qn("w:pStyle")) if ppr is not None else None
            style = style_names.get(pstyle.get(qn("w:val")), "") if pstyle is not None else "Normal"
            kind = _paragraph_kind(style)
            if kind is None:
                continue
            raw = _visible_text(el) if include_insertions else Paragraph(el, doc).text
            text = raw.replace("\xa0", " ").rstrip() if kind == "code" else clean(raw)
            if text.strip():
                blocks.append(Block(kind, text, style))
        elif el.tag == qn("w:tbl"):
            rows = []
            for tr in el.findall(qn("w:tr")):
                cells = [_cell_text(tc) for tc in tr.findall(qn("w:tc"))]
                if any(cells):
                    rows.append(" | ".join(cells))
            if rows:
                blocks.append(Block("table", "\n".join(rows), "table"))
    title = clean(doc.core_properties.subject or "")
    title = re.sub(r"\s*\(Release \d+\)\s*$", "", title)
    return blocks, title


def build_sections(blocks: list[Block], front_title: str | None = None) -> list[Section]:
    """Group blocks under numbered headings.

    Front matter before the first numbered heading (a spec's cover and foreword) is dropped, unless
    front_title is given: then it becomes a section of its own (a TDoc's or CR's cover page).
    """
    sections: list[Section] = []
    current: Section | None = Section("front", front_title, "") if front_title else None
    if current is not None:
        sections.append(current)
    for b in blocks:
        if b.kind == "heading":
            clause, title = parse_heading(b.text)
            if clause is None:
                if current is not None and current.clause == "front":
                    current.blocks.append(Block("para", title, b.style))  # unnumbered heading on a cover
                    continue
                if not sections:
                    current = None  # Foreword / Introduction before clause 1
                    continue
                clause = title  # rare unnumbered heading inside the body
            current = Section(clause, title, parent_of(clause))
            sections.append(current)
        elif current is not None:
            current.blocks.append(b)
    return [s for s in sections if s.clause != "front" or s.blocks]


def classify_reference(text: str) -> tuple[str | None, str]:
    m = SPEC_MENTION_RE.search(text)
    if m and "3GPP" in text[: m.start() + 5]:
        return f"{m.group(1)} {m.group(2)}", "3gpp"
    m = RFC_MENTION_RE.search(text)
    if m:
        return f"RFC {int(m.group(1))}", "rfc"
    if re.search(r"\bdraft-[a-z0-9-]+", text, re.I):
        return None, "draft"
    if m := SPEC_MENTION_RE.search(text):
        return f"{m.group(1)} {m.group(2)}", "3gpp"
    return None, "other"


def parse_references(sections: list[Section]) -> list[Reference]:
    """Read the numbered list in clause 2 (References)."""
    refs: list[Reference] = []
    for sec in sections:
        if sec.clause != "2" or "reference" not in sec.title.lower():
            continue
        for b in sec.blocks:
            m = REF_ENTRY_RE.match(b.text)
            if not m:
                continue
            body = m.group(2).strip()
            if body.lower().startswith("void"):
                continue
            target, kind = classify_reference(body)
            refs.append(Reference(int(m.group(1)), target, kind, body))
    return refs


def text_headings(blocks: list[Block]) -> list[Block]:
    """Recover headings in a document converted without its paragraph styles (see TEXT_HEADING_RE).

    With a table of contents, a paragraph is a heading only if it repeats a contents entry, so numbered
    list items ("1<TAB>presented to TSG for information;") stay text. Without one, short paragraphs that
    look like "4.1<TAB>Title" or "Annex A …" are headings. Contents entries themselves are dropped.
    """
    def key(text: str) -> str:
        return " ".join(text.split()).rstrip(":").lower()

    toc = {key(m.group(1)) for b in blocks if b.kind == "para" and (m := TOC_ENTRY_RE.match(b.text))}
    out = []
    for b in blocks:
        if b.kind != "para":
            out.append(b)
        elif TOC_ENTRY_RE.match(b.text):
            continue
        elif toc and key(b.text) in toc:
            out.append(Block("heading", b.text, b.style))
        elif not toc and len(b.text) < 200 and (TEXT_HEADING_RE.match(b.text) or ANNEX_RE.match(b.text)):
            out.append(Block("heading", b.text, b.style))
        else:
            out.append(b)
    return out


def _word_blocks(path: Path, include_insertions: bool = False) -> tuple[list[Block], str]:
    blocks, title = read_docx_blocks(ensure_docx(path), include_insertions=include_insertions)
    if path.suffix.lower() in CONVERTED_EXTENSIONS and not any(b.kind == "heading" for b in blocks):
        blocks = text_headings(blocks)
    return blocks, title


def parse_spec(doc_paths: list[Path], meta: DocMeta) -> ParsedDoc:
    blocks: list[Block] = []
    title = ""
    for path in doc_paths:
        part_blocks, part_title = _word_blocks(path)
        blocks.extend(part_blocks)
        title = title or part_title
    if title and not meta.title:
        meta.title = title
    sections = build_sections(blocks)
    return ParsedDoc(meta=meta, sections=sections, references=parse_references(sections))


def parse_word_document(doc_paths: list[Path], meta: DocMeta, front_title: str) -> ParsedDoc:
    """A TDoc or meeting report: tracked insertions kept, text before the first heading kept as a section."""
    blocks: list[Block] = []
    for path in doc_paths:
        if path.suffix.lower() in HTML_EXTENSIONS:
            blocks.extend(read_html_blocks(path))
            continue
        blocks.extend(_word_blocks(path, include_insertions=True)[0])
    return ParsedDoc(meta=meta, sections=build_sections(blocks, front_title))
