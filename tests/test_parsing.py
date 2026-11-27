from docx import Document
from standards_rag.models import Block, DocMeta
from standards_rag.parse_rfc import parse_rfc
from standards_rag.parse_spec import build_sections, classify_reference, parse_heading, parse_references, text_headings


def test_parse_heading_numbered_and_annex():
    assert parse_heading("4.3.2.2.1\tNon-roaming and Roaming with Local Breakout") == (
        "4.3.2.2.1", "Non-roaming and Roaming with Local Breakout")
    assert parse_heading("Annex A (normative):\nOpenAPI specification") == ("A", "OpenAPI specification")
    assert parse_heading("A.2\tNsmf_PDUSession API") == ("A.2", "Nsmf_PDUSession API")
    assert parse_heading("Foreword") == (None, "Foreword")
    assert parse_heading("5G System overview") == (None, "5G System overview")


def test_build_sections_drops_front_matter_and_links_parents():
    blocks = [
        Block("heading", "Foreword", "Heading 1"),
        Block("para", "This Technical Specification has been produced by 3GPP.", "Normal"),
        Block("heading", "4.3\tSession Management procedures", "Heading 2"),
        Block("para", "General text.", "Normal"),
        Block("heading", "4.3.2.2.1\tNon-roaming", "Heading 5"),
        Block("para", "1.\tFrom UE to AMF: NAS Message.", "B1"),
    ]
    sections = build_sections(blocks)
    assert [s.clause for s in sections] == ["4.3", "4.3.2.2.1"]
    assert sections[1].parent == "4.3.2.2"
    assert sections[0].blocks[0].text == "General text."


def test_text_headings_from_table_of_contents():
    """A .doc converted by textutil: every paragraph is "Normal"; the contents decide what is a heading."""
    blocks = [Block("para", t, "Normal") for t in [
        'TOC \\o "1-9" Foreword\t PAGEREF _Toc1 \\h 4',
        "1\tScope\t PAGEREF _Toc2 \\h 6",
        "4.1\tTraffic measurements\t PAGEREF _Toc3 \\h 11",
        "Annex A (informative):\tChange history\t PAGEREF _Toc4 \\h 29",
        "1\tpresented to TSG for information;",
        "1\tScope",
        "The present document describes.",
        "4.1\tTraffic measurements",
        "1\tLooks like a heading but is not in the contents",
        "Annex A (informative):\tChange history",
    ]]
    sections = build_sections(text_headings(blocks))
    assert [(s.clause, s.title) for s in sections] == [
        ("1", "Scope"), ("4.1", "Traffic measurements"), ("A", "Change history")]
    assert [b.text for b in sections[1].blocks] == ["1\tLooks like a heading but is not in the contents"]


def test_text_headings_without_contents():
    blocks = [Block("para", t, "Normal") for t in ["8.1\tNR_newRAT", "Decision: agreed.", "B.2\tTimers"]]
    assert [b.kind for b in text_headings(blocks)] == ["heading", "para", "heading"]


def test_references_clause():
    sections = build_sections([
        Block("heading", "2\tReferences", "Heading 1"),
        Block("para", "The following documents contain provisions ...", "Normal"),
        Block("para", '[1]\t3GPP TR 21.905: "Vocabulary for 3GPP Specifications".', "EX"),
        Block("para", '[14]\tIETF RFC 9113: "HTTP/2".', "EX"),
        Block("para", "[31]\tVoid", "EX"),
        Block("para", '[15]\tOpenAPI Initiative, "OpenAPI Specification Version 3.0.0".', "EX"),
    ])
    refs = {r.ref_no: r for r in parse_references(sections)}
    assert refs[1].target_doc == "TR 21.905" and refs[1].kind == "3gpp"
    assert refs[14].target_doc == "RFC 9113" and refs[14].kind == "rfc"
    assert 31 not in refs
    assert refs[15].target_doc is None and refs[15].kind == "other"


def test_classify_reference_draft():
    assert classify_reference("IETF draft-ietf-httpbis-foo-03: Foo") == (None, "draft")


RFC_TEXT = """\



Internet Engineering Task Force (IETF)                        M. Thomson
Request for Comments: 9999                                       Example
Category: Standards Track                                      June 2022


                              Example Protocol

Abstract

   This document describes an example protocol.

Status of This Memo

   This is an Internet Standards Track document.

Table of Contents

   1.  Introduction  . . . . . . . . . . . . . . . . . . . . . . .   2
   2.  Frames  . . . . . . . . . . . . . . . . . . . . . . . . . .   3

1.  Introduction

   The protocol is used between a client and a server.  It is
   specified in this document.

Thomson                      Standards Track                    [Page 1]

RFC 9999                    Example Protocol                   June 2022


2.  Frames

2.1.  Frame Format

   All frames begin with a fixed 9-octet header.

   +-----------------------------------------------+
   |                 Length (24)                   |
   +---------------+---------------+---------------+

Appendix A.  Change Log

   Initial version.
"""


def test_parse_rfc_sections():
    doc = parse_rfc(RFC_TEXT, DocMeta(doc_id="RFC 9999", source_type="ietf_rfc", number="9999"))
    clauses = [s.clause for s in doc.sections]
    assert clauses == ["Abstract", "1", "2.1", "A"]  # "2" has no body; status and TOC are skipped
    intro = doc.sections[1]
    assert intro.blocks[0].text == "The protocol is used between a client and a server. It is specified in this document."
    frame = doc.sections[2]
    assert frame.parent == "2"
    assert [b.kind for b in frame.blocks] == ["para", "code"]
    assert "[Page" not in " ".join(b.text for s in doc.sections for b in s.blocks)


def test_html_report_pages(tmp_path):
    import zipfile as zf_mod

    from standards_rag.parse_spec import build_sections, extract_zip, read_html_blocks
    page = ("<html><head><style>p {color: red}</style></head><body>"
            "<div><h1>4.1<span>\t</span>Common issues</h1></div><h2>Papers with no incoming LS</h2>"
            "<p>TD S2-2005492 (CR) 23.502 &amp; more</p><table><tr><td>a</td><td>b</td></tr></table>"
            "<h1>5<span>\t</span>Maintenance</h1><p>x</p></body></html>")
    with zf_mod.ZipFile(tmp_path / "r.zip", "w") as z:
        z.writestr("S2-140E_AutoReport.htm", page)
        z.writestr("S2-140E_Report_Annexes.htm", "<p>annex</p>")
    docs, _ = extract_zip(tmp_path / "r.zip", tmp_path / "r")
    assert [d.name for d in docs] == ["S2-140E_AutoReport.htm"]
    secs = build_sections(read_html_blocks(docs[0]), "Front matter")
    assert [(s.clause, s.title) for s in secs] == [("4.1", "Common issues"), ("5", "Maintenance")]
    assert [b.text for b in secs[0].blocks] == ["Papers with no incoming LS", "TD S2-2005492 (CR) 23.502 & more", "a | b"]


def test_strict_open_xml_docx(tmp_path):
    import zipfile as zf_mod

    from standards_rag.parse_spec import ensure_docx, read_docx_blocks
    src = tmp_path / "normal.docx"
    Document().save(src)
    strict = tmp_path / "strict.docx"
    with zf_mod.ZipFile(src) as zin, zf_mod.ZipFile(strict, "w") as zout:
        for info in zin.infolist():
            data = zin.read(info.filename)
            if info.filename.endswith((".xml", ".rels")):
                for part in (b"officeDocument", b"wordprocessingml", b"drawingml"):
                    data = data.replace(b"http://schemas.openxmlformats.org/" + part + b"/2006/",
                                        b"http://purl.oclc.org/ooxml/" + part + b"/")
            zout.writestr(info, data)
    fixed = ensure_docx(strict)
    assert fixed.name == "strict.readable.docx"
    read_docx_blocks(fixed)  # opens without "no relationship of type ... officeDocument"
    assert ensure_docx(src) == src


def test_docm_and_missing_part_docx(tmp_path):
    import zipfile as zf_mod

    from standards_rag.parse_spec import ensure_docx, extract_zip, read_docx_blocks
    src = tmp_path / "normal.docx"
    doc = Document()
    doc.add_paragraph("minutes")
    doc.save(src)
    bad = tmp_path / "report.docm"  # macro-enabled main part, plus an image relationship to "NULL" (R1-2005160)
    with zf_mod.ZipFile(src) as zin, zf_mod.ZipFile(bad, "w") as zout:
        for info in zin.infolist():
            data = zin.read(info.filename)
            if info.filename == "[Content_Types].xml":
                data = data.replace(b"application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml",
                                    b"application/vnd.ms-word.document.macroEnabled.main+xml")
            if info.filename == "word/_rels/document.xml.rels":
                data = data.replace(b"</Relationships>", b'<Relationship Id="rId99" Type="http://schemas.'
                                    b'openxmlformats.org/officeDocument/2006/relationships/image" Target="NULL"/>'
                                    b"</Relationships>")
            zout.writestr(info, data)
    fixed = ensure_docx(bad)
    assert fixed.name == "report.readable.docx"
    blocks, _ = read_docx_blocks(fixed)
    assert [b.text for b in blocks] == ["minutes"]

    archive = tmp_path / "C4-212620.zip"  # a Word lock file in the archive is not a document
    with zf_mod.ZipFile(archive, "w") as zf:
        zf.write(src, "TS 29.556.docx")
        zf.writestr("~$ TS 29.556.docx", b"lock")
    docs, _ = extract_zip(archive, tmp_path / "out")
    assert [d.name for d in docs] == ["TS 29.556.docx"]
