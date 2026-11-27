from standards_rag.chunk import approx_tokens, make_chunks
from standards_rag.models import Block, DocMeta, ParsedDoc, Reference, Section
from standards_rag.xref import extract_refs

REF_MAP = {
    2: Reference(2, "TS 23.501", "3gpp", "3GPP TS 23.501"),
    3: Reference(3, "TS 23.502", "3gpp", "3GPP TS 23.502"),
    14: Reference(14, "RFC 9113", "rfc", "IETF RFC 9113"),
    15: Reference(15, None, "other", "OpenAPI"),
}


def refs(text, self_doc="TS 29.502"):
    return {(d, c, k) for d, c, k, _ in extract_refs(text, self_doc, REF_MAP)}


def test_clause_of_spec():
    assert refs("see clause 5.18 of TS 23.501 [2].") == {("TS 23.501", "5.18", "3gpp")}


def test_spec_then_clause():
    assert refs("as defined in 3GPP TS 23.502 [3], clause 4.3.2.") == {("TS 23.502", "4.3.2", "3gpp")}


def test_clause_list():
    assert refs("(see clauses 4.11.1, 4.23.12.3 and 4.23.12.7 of TS 23.502 [3])") == {
        ("TS 23.502", "4.11.1", "3gpp"), ("TS 23.502", "4.23.12.3", "3gpp"), ("TS 23.502", "4.23.12.7", "3gpp")}


def test_rfc_and_bare_reference():
    assert refs("HTTP/2 (IETF RFC 9113 [14]) and clause 8.1 of [14]") == {
        ("RFC 9113", "", "rfc"), ("RFC 9113", "8.1", "rfc")}


def test_rfc_style_citation():
    assert refs("as defined in Section 5.1 of [RFC9110].", self_doc="RFC 9113") == {("RFC 9110", "5.1", "rfc")}


def test_unresolvable_bare_reference_ignored():
    assert refs("the OpenAPI specification [15]") == set()


def test_self_clause_reference():
    assert refs("The AMF determines Access Type, see clause 4.2.2.2.1.") == {("TS 29.502", "4.2.2.2.1", "self")}


def _spec_meta():
    return DocMeta(doc_id="TS 23.502", source_type="3gpp_spec", number="23.502", version="18.14.0",
                   version_code="ie0", release="Rel-18", series="23", stage=2, wg="SA2")


def test_procedure_steps_stay_together_and_long_steps_keep_their_number():
    long_param_text = "\t" + " ".join(f"Parameter {i} is included when condition {i} holds." for i in range(400))
    sec = Section("4.3.2.2.1", "Non-roaming", "4.3.2.2", [
        Block("para", "The procedure assumes the UE is registered.", "Normal"),
        Block("para", "1.\tFrom UE to AMF: NAS Message (S-NSSAI(s), PDU Session ID).", "B1"),
        Block("para", "\tThe UE generates a new PDU Session ID.", "B1"),
        Block("para", "3.\tFrom AMF to SMF: Nsmf_PDUSession_CreateSMContext Request (SUPI, GEO Satellite ID).", "B1"),
        Block("para", long_param_text, "B1"),
        Block("caption", "Table 4.3.2.2.1-1: Parameters", "TH"),
        Block("table", "Name | Presence\nSUPI | M\nGEO Satellite ID | C", "table"),
    ])
    records, edges = make_chunks(ParsedDoc(_spec_meta(), [sec]), max_tokens=800, min_tokens=400)

    first = records[0]
    assert first["text"].startswith("TS 23.502 v18.14.0 (Rel-18) §4.3.2.2.1 Non-roaming")
    assert "From UE to AMF" in first["text"] and "new PDU Session ID" in first["text"]

    step3 = [r for r in records if r["steps"] == "3"]
    assert len(step3) >= 2, "a step longer than max_tokens is split, each piece tagged with its step"
    assert all(r["chunk_type"] == "procedure_step" and "Step 3" in r["text"].split("\n")[0] for r in step3)
    assert all(approx_tokens(r["text"]) <= 850 for r in records)

    table = [r for r in records if r["chunk_type"] == "table"]
    assert len(table) == 1 and "Table: Table 4.3.2.2.1-1" in table[0]["text"]
    assert len({r["chunk_id"] for r in records}) == len(records)


def test_chunk_ids_are_stable():
    sec = Section("5.1", "General", "5", [Block("para", "Text about TS 29.502 [4].", "Normal")])
    a, _ = make_chunks(ParsedDoc(_spec_meta(), [sec]))
    b, _ = make_chunks(ParsedDoc(_spec_meta(), [sec]))
    assert a[0]["chunk_id"] == b[0]["chunk_id"]
    assert a[0]["refs"] == ["TS 29.502"]


def test_rfc_numbered_lists_are_not_steps():
    meta = DocMeta(doc_id="RFC 9999", source_type="ietf_rfc", number="9999")
    sec = Section("3", "Rules", "", [Block("para", "1. A client sends a request.", "p")])
    records, _ = make_chunks(ParsedDoc(meta, [sec]))
    assert records[0]["chunk_type"] == "text" and records[0]["steps"] == ""
