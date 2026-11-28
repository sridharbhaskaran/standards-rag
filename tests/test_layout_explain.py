import re

import pytest

from standards_rag.config import load_spec_list
from standards_rag.explain import (
    APPLICABLE, EXPLAINED, NO_MATCH, NOT_APPLICABLE, NOT_APPLICABLE_A, NOT_FOUND, NOT_MAPPED, UNDETERMINED,
    ProcedureExplainer, ProcedureHints, fuse, parse_applicability, parse_terms, strip_unsupported, unsupported_terms,
)
from standards_rag.layout import parse_layout, slug
from standards_rag.store_lance import scope_filter
from standards_rag.store_sqlite import SqliteStore

LAYOUT_MD = """\
# 3gpp Procedure Layout

> Layers marked [selective] are not part of every procedure.

system procedure
  - access stratum procedure (radio access procedure)
    - RRC procedures
    - RAN to core interface procedure
  - non access stratum procedure
    - session management procedures
      - control path
        - session setup
      - data path
        - GTPU tunnel setup
  - service layer procedure [selective]
    - ims service layer procedures
  - charging procedures [selective]
  - legal intercept procedures [selective]
"""


def test_parse_layout_tree_and_numbering():
    layout = parse_layout(LAYOUT_MD)
    assert [n.id for n in layout.leaves()] == [
        "rrc-procedures", "ran-to-core-interface-procedure", "session-setup", "gtpu-tunnel-setup",
        "ims-service-layer-procedures", "charging-procedures", "legal-intercept-procedures"]
    assert layout.nodes["session-setup"].parent == "control-path"
    assert layout.path("gtpu-tunnel-setup") == (
        "non access stratum procedure > session management procedures > data path > GTPU tunnel setup")
    numbers = layout.numbering()
    assert numbers["access-stratum-procedure-radio-access-procedure"] == "1"
    assert numbers["session-setup"] == "2.1.1.1"
    assert numbers["ran-to-core-interface-procedure"] == "1.2"
    assert numbers["ims-service-layer-procedures"] == "3.1"
    assert numbers["legal-intercept-procedures"] == "5"
    assert layout.subtree("data-path") == {"data-path", "gtpu-tunnel-setup"}


def test_selective_marker_and_inheritance():
    layout = parse_layout(LAYOUT_MD)
    assert layout.nodes["service-layer-procedure"].name == "service layer procedure"  # marker removed
    assert layout.nodes["service-layer-procedure"].selective
    assert layout.is_selective("ims-service-layer-procedures")      # inherited from its parent
    assert layout.is_selective("legal-intercept-procedures")
    assert not layout.is_selective("session-setup")
    assert not layout.is_selective("ran-to-core-interface-procedure")


def test_parse_applicability():
    assert parse_applicability("APPLICABLE: The SMF reports usage [2].") == (APPLICABLE, "The SMF reports usage [2].")
    assert parse_applicability("**NOT_APPLICABLE**: only general LI text") == (NOT_APPLICABLE_A, "only general LI text")
    assert parse_applicability("Not applicable: no") == (NOT_APPLICABLE_A, "no")
    assert parse_applicability("Maybe") == (UNDETERMINED, "Maybe")


def test_resolve_by_name_or_id():
    layout = parse_layout(LAYOUT_MD)
    assert layout.resolve("GTPU Tunnel Setup").id == "gtpu-tunnel-setup"
    assert layout.resolve("gtpu-tunnel-setup").id == "gtpu-tunnel-setup"
    with pytest.raises(KeyError, match="unknown procedure layer"):
        layout.resolve("handover")
    assert slug("Access stratum procedure (radio access procedure)") == "access-stratum-procedure-radio-access-procedure"


def test_duplicate_layer_names_rejected():
    with pytest.raises(ValueError, match="duplicate"):
        parse_layout("root\n  - qos\n  - QoS\n")


def test_repeated_names_under_different_parents():
    layout = parse_layout("root\n  - mobility management\n    - event exposure\n"
                          "  - control path\n    - event exposure\n")
    assert [n.id for n in layout.leaves()] == ["mobility-management-event-exposure", "control-path-event-exposure"]
    assert layout.resolve("control path > event exposure").id == "control-path-event-exposure"
    assert layout.resolve("root --> Mobility Management --> Event Exposure").id == "mobility-management-event-exposure"
    assert layout.resolve("control-path-event-exposure").id == "control-path-event-exposure"
    assert layout.ref("control-path-event-exposure") == "control path > event exposure"
    with pytest.raises(KeyError, match="ambiguous"):
        layout.resolve("event exposure")


def test_tab_indentation_rejected():
    with pytest.raises(ValueError, match="line 3: indent with spaces"):
        parse_layout("root\n  - control path\n\t- event exposure\n")


def _write_specs(tmp_path, procedures_yaml: str):
    (tmp_path / "layout.md").write_text(LAYOUT_MD)
    path = tmp_path / "specs.yaml"
    path.write_text(
        "base_url: https://example/archive\n"
        "procedure_layout: layout.md\n"
        "series:\n  - number: '23'\n    specs:\n"
        "      - spec: '23.502'\n        version: '18.14.0'\n"
        f"        procedures:\n{procedures_yaml}"
    )
    return path


def test_spec_procedures_long_and_short_form(tmp_path):
    path = _write_specs(tmp_path,
                        "          - layer: session setup\n            clauses: ['4.3.2', 'A.1']\n"
                        "          - legal intercept procedures\n")
    spec = load_spec_list(path).specs[0]
    assert [(m.layer, m.clauses) for m in spec.procedures] == [
        ("session-setup", ["4.3.2", "A.1"]), ("legal-intercept-procedures", [])]


def _write_rules(tmp_path, rules_yaml: str, specs_yaml: str):
    (tmp_path / "layout.md").write_text(LAYOUT_MD)
    path = tmp_path / "specs.yaml"
    path.write_text("base_url: https://example/archive\nprocedure_layout: layout.md\n"
                    f"procedure_rules:\n{rules_yaml}series:\n{specs_yaml}")
    return path


def test_procedure_rules_by_spec_pattern(tmp_path):
    path = _write_rules(
        tmp_path,
        "  - specs: ['38.4*', '36.4*']\n    layers: [RAN to core interface procedure]\n",
        "  - number: '38'\n    specs:\n"
        "      - {spec: '38.413', version: '18.11.0', procedures: [{layer: session setup, clauses: ['8.2']}]}\n"
        "      - {spec: '38.331', version: '18.7.0'}\n"
        "  - number: '36'\n    specs:\n      - {spec: '36.413', version: '18.3.0'}\n",
    )
    specs = {s.spec: [(m.layer, m.clauses) for m in s.procedures] for s in load_spec_list(path).specs}
    assert specs["38.413"] == [("session-setup", ["8.2"]), ("ran-to-core-interface-procedure", [])]
    assert specs["36.413"] == [("ran-to-core-interface-procedure", [])]
    assert specs["38.331"] == []                                   # 38.3xx does not match 38.4*


def test_procedure_rules_exclude(tmp_path):
    path = _write_rules(
        tmp_path,
        "  - specs: ['38.4*']\n    exclude: ['38.47*']\n    layers: [RAN to core interface procedure]\n",
        "  - number: '38'\n    specs:\n"
        "      - {spec: '38.413', version: '18.11.0'}\n      - {spec: '38.473', version: '18.11.0'}\n",
    )
    specs = {s.spec: [m.layer for m in s.procedures] for s in load_spec_list(path).specs}
    assert specs == {"38.413": ["ran-to-core-interface-procedure"], "38.473": []}


def test_procedure_rules_validation(tmp_path):
    with pytest.raises(ValueError, match="unknown procedure layer"):
        load_spec_list(_write_rules(tmp_path, "  - specs: ['38.4*']\n    layers: [NGAP]\n",
                                    "  - number: '38'\n    specs:\n      - {spec: '38.413', version: '18.11.0'}\n"))
    with pytest.raises(ValueError, match="needs 'specs'"):
        load_spec_list(_write_rules(tmp_path, "  - layers: [QoS]\n",
                                    "  - number: '38'\n    specs:\n      - {spec: '38.413', version: '18.11.0'}\n"))


def test_spec_procedures_validation(tmp_path):
    with pytest.raises(ValueError, match="unknown procedure layer 'handover'"):
        load_spec_list(_write_specs(tmp_path, "          - handover\n"))
    with pytest.raises(ValueError, match="bad clause"):
        load_spec_list(_write_specs(tmp_path, "          - layer: session setup\n            clauses: ['4.3.2 x']\n"))


def test_scope_filter():
    where = scope_filter([("TS 23.502", "18.14.0", "4.3.2"), ("TS 29.502", "18.12.0", "")], "Rel-18")
    assert where == ("((doc_id = 'TS 23.502' AND version = '18.14.0' AND (clause_path = '4.3.2' OR "
                     "clause_path LIKE '4.3.2.%')) OR (doc_id = 'TS 29.502' AND version = '18.12.0')) "
                     "AND release = 'Rel-18'")


def test_unsupported_terms_and_strip():
    evidence = ("[1] Stage 2 | TS 23.502 v18.14.0 (Rel-18) §4.3.2.2.1 ... 3. From AMF to SMF: "
                "Nsmf_PDUSession_CreateSMContext Request (SUPI, GEO Satellite ID) see TS 29.502")
    answer = (
        "**Message flow.**\n"
        "1. AMF -> SMF: Nsmf_PDUSession_CreateSMContext Request (SUPI) [1]\n"
        "2. SMF -> UDM: Get-Subs-Data (SUPI) [1]\n"
        "3. SMF -> PCF: Policy Rule Evaluation Request [1]\n"
        "**Specifications.** TS 23.502 §4.3.2.2.1 and TS 29.999 §7.1.1. [1]"
    )
    terms = unsupported_terms(answer, evidence)
    assert terms == ["29.999", "7.1.1", "Get-Subs-Data", "Policy Rule Evaluation Request"]
    text, removed = strip_unsupported(answer, terms)
    assert removed == 2 and "Nsmf_PDUSession_CreateSMContext" in text
    assert "[unverified: 29.999]" in text


class FakeEmbedder:
    def embed_query(self, text):
        return [0.0]


class FakeStore:
    """Chunks per (doc_id, clause); filters are matched on the doc_id and clause text only."""

    def __init__(self, hits, distance=0.4):
        self.hits = hits
        self.distance = distance

    def _matching(self, where):
        prefixes = re.findall(r"clause_path = '([^']+)'", where)
        return [h for h in self.hits if f"'{h['doc_id']}'" in where and any(
            h["clause_path"] == p or h["clause_path"].startswith(p + ".") for p in prefixes)]

    def count_where(self, where):
        return len(self._matching(where))

    def search(self, vector, limit, where=None):
        return [{**h, "_distance": self.distance} for h in self._matching(where)][:limit]

    def hybrid_search(self, vector, text, limit, where=None):
        return self._matching(where)[:limit]


def _hit(clause, text):
    return {"chunk_id": f"c{clause}", "doc_id": "TS 23.502", "version": "18.14.0", "release": "Rel-18", "stage": 2,
            "clause_path": clause, "title": "PDU Session Establishment", "steps": "3",
            "text": f"TS 23.502 v18.14.0 (Rel-18) §{clause} {text}"}


def test_explainer_statuses_and_rendering(tmp_path):
    sqlite = SqliteStore(tmp_path / "rag.sqlite")
    sqlite.load_structure({"tsg_structure": [], "series_map": {}, "interface_map": [
        {"interface": "N11", "service": "Nsmf_PDUSession", "producer": "SMF", "consumers": ["AMF"],
         "stage3_spec": "TS 29.502"}]})
    layout = parse_layout(LAYOUT_MD)
    sqlite.load_procedures(layout, [
        ("TS 23.502", "18.14.0", "ran-to-core-interface-procedure", "9.1"),
        ("TS 23.502", "18.14.0", "session-setup", "4.3.2"),
        ("TS 23.502", "18.14.0", "data-path", "4.4.1"),
        ("TS 23.502", "18.14.0", "charging-procedures", "4.4.4"),
        ("TS 23.502", "18.14.0", "legal-intercept-procedures", "5.2.7"),
    ])
    store = FakeStore([
        _hit("9.1", "NG Setup between gNB and AMF"),
        _hit("4.3.2.2.1", "From AMF to SMF: Nsmf_PDUSession_CreateSMContext Request (SUPI)"),
        _hit("4.4.4", "The SMF instructs the UPF to report usage for charging"),
        _hit("5.2.7", "Lawful Interception is out of scope"),
    ])

    def generate(inputs):
        if inputs["layer_name"] == "charging procedures":
            return "**Purpose.** The SMF has the UPF report usage. [1]"
        assert "SMF" in inputs["interface_map"]  # only map rows naming NFs from the sources
        return ("**Purpose.** The AMF asks the SMF to create an SM context. [1]\n\n"
                "**Message flow.**\n1. AMF -> SMF: Nsmf_PDUSession_CreateSMContext Request (SUPI) [1, 7]\n"
                "2. SMF -> AMF: Invented Thing Response [1]")

    judge = lambda inputs: "NO" if inputs["layer_name"] == "RAN to core interface procedure" else "YES"

    def applicability(inputs):
        assert inputs["layer_name"] in ("charging procedures", "legal intercept procedures")
        if inputs["layer_name"] == "charging procedures":
            return "APPLICABLE: The SMF starts usage reporting for the new PDU session [1]."
        return "NOT_APPLICABLE: The sources only describe lawful interception in general [1]."

    explainer = ProcedureExplainer(sqlite, store, FakeEmbedder(), generate, judge, applicability, model="fake")
    result = explainer.explain("PDU session establishment", "Rel-18")

    sections = result.sections
    assert {k: (v.status, v.applicability) for k, v in sections.items()} == {
        "rrc-procedures": (NOT_MAPPED, ""),                         # nothing mapped
        "ran-to-core-interface-procedure": (NOT_FOUND, ""),         # always-applicable layer, judge said NO
        "session-setup": (EXPLAINED, ""),                           # mapped directly
        "gtpu-tunnel-setup": (NO_MATCH, ""),                        # mapped via parent "data path", no chunks
        "ims-service-layer-procedures": (NOT_MAPPED, UNDETERMINED),  # selective, nothing mapped
        "charging-procedures": (EXPLAINED, APPLICABLE),             # selective, decided applicable
        "legal-intercept-procedures": (NOT_APPLICABLE, NOT_APPLICABLE_A),  # selective, decided not applicable
    }
    assert sections["session-setup"].removed_lines == 1  # the invented response line

    md = result.to_markdown()
    assert md.index("## 1 Access stratum") < md.index("##### 2.1.1.1 Session setup") < md.index("## 5 Legal")
    assert "| 2.1.1.1 | non access stratum procedure > session management procedures > control path > " \
           "session setup | Always | Explained |" in md
    assert "| 5 | legal intercept procedures | **Not applicable** | Not applicable |" in md
    assert "| 4 | charging procedures | **Applicable** | Explained |" in md
    assert "| 3.1 | service layer procedure > ims service layer procedures | Undetermined | No specification mapped |" in md

    summary = md.split("## Selectively applicable layers")[1].split("## 1 ")[0]
    assert "- **3.1 Ims service layer procedures:** **Applicability undetermined:** no indexed specification" in summary
    assert "- **4 Charging procedures:** **Applicable to this procedure.** The SMF starts usage reporting " \
           "for the new PDU session [1]." in summary
    assert "- **5 Legal intercept procedures:** **Not applicable, according to the indexed specifications.** The sources only " \
           "describe lawful interception in general [2]." in summary
    li_section = md.split("## 5 Legal intercept procedures")[1].split("## Sources")[0]
    assert li_section.strip().startswith("**Not applicable, according to the indexed specifications.**")
    assert "can be reported as not applicable although it applies" in md

    assert "_Not found in the retrieved text._ This layer takes part in every system procedure" in md
    assert "Nsmf_PDUSession_CreateSMContext Request (SUPI) [3]" in md      # [7] did not exist: removed
    assert "2. SMF -> AMF: Invented Thing" not in md                         # line removed ...
    assert "1 line(s) removed; unverified terms: Invented Thing Response" in md  # ... and reported
    assert "[3] TS 23.502 v18.14.0 (Rel-18) §4.3.2.2.1 PDU Session Establishment, step 3" in md
    assert "Citation check: 1 citation(s)" in md
    assert "_No indexed specification is mapped to this layer in specs.yaml._" in md


def test_explain_single_layer(tmp_path):
    sqlite = SqliteStore(tmp_path / "rag.sqlite")
    sqlite.load_structure({"tsg_structure": [], "series_map": {}, "interface_map": []})
    sqlite.load_procedures(parse_layout(LAYOUT_MD), [])
    explainer = ProcedureExplainer(sqlite, FakeStore([]), FakeEmbedder(), lambda i: "")
    result = explainer.explain("PDU session establishment", layer="data path")
    assert list(result.sections) == ["gtpu-tunnel-setup"]
    md = result.to_markdown()
    assert "## 2 Non access stratum procedure" in md and "Access stratum" not in md.split("## 2 ")[1]


def test_explainer_reranks_candidates(tmp_path):
    sqlite = SqliteStore(tmp_path / "rag.sqlite")
    sqlite.load_structure({"tsg_structure": [], "series_map": {}, "interface_map": []})
    layout = parse_layout(LAYOUT_MD)
    sqlite.load_procedures(layout, [("TS 23.502", "18.14.0", "session-setup", "4.3.2")])
    store = FakeStore([_hit(f"4.3.2.{i}", f"step text {i}") for i in range(1, 6)])

    class FakeReranker:
        def __init__(self):
            self.seen = 0

        def rerank(self, query, hits, k):
            self.seen = len(hits)
            return list(reversed(hits))[:k]

    seen_sources = []

    def generate(inputs):
        seen_sources.append(inputs["sources"])
        return "**Purpose.** It sets up the session. [1]"

    reranker = FakeReranker()
    explainer = ProcedureExplainer(sqlite, store, FakeEmbedder(), generate, k=2, reranker=reranker,
                                   rerank_candidates=5)
    result = explainer.explain("PDU session establishment", layer="session setup")
    assert reranker.seen == 5
    hits = next(s.sources for s in result.sections.values() if s.sources)
    assert [h["clause_path"] for h in hits] == ["4.3.2.5", "4.3.2.4"]


def test_parse_terms():
    assert parse_terms("- PUSCH repetition\n2. slot aggregation\n\n**TTI bundling**") == [
        "PUSCH repetition", "slot aggregation", "TTI bundling"]
    assert parse_terms("ROHC, DRX, rohc") == ["ROHC", "DRX"]
    assert parse_terms("NONE") == []


def test_fuse_prefers_hits_found_by_several_queries():
    a, b, c = ({"chunk_id": x} for x in "abc")
    assert [h["chunk_id"] for h in fuse([[a, b], [b, c]])] == ["b", "a", "c"]
    assert fuse([[a, b, c]]) == [a, b, c]  # a single list keeps its order


class LoggingStore(FakeStore):
    def __init__(self, hits):
        super().__init__(hits)
        self.texts = []

    def hybrid_search(self, vector, text, limit, where=None):
        self.texts.append(text)
        return super().hybrid_search(vector, text, limit, where)


def _session_setup_db(tmp_path):
    sqlite = SqliteStore(tmp_path / "rag.sqlite")
    sqlite.load_structure({"tsg_structure": [], "series_map": {}, "interface_map": []})
    sqlite.load_procedures(parse_layout(LAYOUT_MD), [("TS 23.502", "18.14.0", "session-setup", "4.3.2")])
    return sqlite


def test_explainer_searches_suggested_terms(tmp_path):
    store = LoggingStore([_hit("4.3.2.1", "step text")])
    expand = lambda inputs: "IMS DNN\nP-CSCF discovery" if inputs["layer_name"] == "session setup" else "NONE"
    explainer = ProcedureExplainer(_session_setup_db(tmp_path), store, FakeEmbedder(),
                                   lambda i: "**Purpose.** It sets up the session. [1]", expand=expand)
    result = explainer.explain("voice call", layer="session setup")
    assert store.texts == ["voice call session setup", "IMS DNN", "P-CSCF discovery"]
    sec = result.sections["session-setup"]
    assert (sec.terms, sec.term_source) == (["IMS DNN", "P-CSCF discovery"], "suggested by the model")
    assert "_Search terms (suggested by the model): IMS DNN; P-CSCF discovery._" in result.to_markdown()


def test_explainer_uses_curated_hints_and_their_clauses(tmp_path):
    ims = {**_hit("5.6.1", "P-CSCF forwards the INVITE"), "doc_id": "TS 23.228", "chunk_id": "ims"}
    store = LoggingStore([_hit("4.3.2.1", "step text"), ims])
    hints = ProcedureHints({"voice call": {"match": ["voice", "vonr"], "layers": {
        "control path > session setup": {"terms": ["IMS DNN"], "clauses": ["TS 23.228 §5.6"]}}}})

    def expand(inputs):
        raise AssertionError("curated terms replace the LLM suggestion")

    explainer = ProcedureExplainer(_session_setup_db(tmp_path), store, FakeEmbedder(),
                                   lambda i: "**Purpose.** It sets up the session. [1]", expand=expand, hints=hints)
    sec = explainer.explain("VoNR call", layer="session setup").sections["session-setup"]
    assert store.texts == ["VoNR call session setup", "IMS DNN"]
    assert sec.term_source == "curated"
    assert {h["doc_id"] for h in sec.sources} == {"TS 23.502", "TS 23.228"}  # the curated clause, outside the scope
    assert hints.for_layer("PDU session establishment", parse_layout(LAYOUT_MD), "session-setup") is None


def test_explainer_adds_cited_clauses(tmp_path):
    sqlite = _session_setup_db(tmp_path)
    sqlite.conn.execute("INSERT INTO xref_edges VALUES (?,?,?,?,?,?,?,?)",
                        ("TS 23.502", "18.14.0", "4.3.2.1", "TS 23.502", "4.3.2.9", "self", None, 1))
    store = FakeStore([_hit("4.3.2.1", "see clause 4.3.2.9"), _hit("4.3.2.9", "the cited clause")])

    class ScoringReranker:
        def rerank(self, query, hits, k):
            for h in hits:
                h["_rerank_score"] = {"4.3.2.1": 0.9, "4.3.2.9": 0.7}[h["clause_path"]]
            return sorted(hits, key=lambda h: h["_rerank_score"], reverse=True)[:k]

    explainer = ProcedureExplainer(sqlite, store, FakeEmbedder(), lambda i: "**Purpose.** Set up. [1]", k=2,
                                   reranker=ScoringReranker(), rerank_candidates=1)
    sec = explainer.explain("PDU session establishment", layer="session setup").sections["session-setup"]
    assert [h["clause_path"] for h in sec.sources] == ["4.3.2.1", "4.3.2.9"]
    explainer.follow_refs = False
    sec = explainer.explain("PDU session establishment", layer="session setup").sections["session-setup"]
    assert [h["clause_path"] for h in sec.sources] == ["4.3.2.1"]


def test_explainer_scores_term_hits_against_their_term(tmp_path):
    store = FakeStore([_hit("4.3.2.1", "mentions the procedure"), _hit("4.3.2.2", "PUSCH repetition")])

    class TermReranker:
        def score(self, query, texts):  # only the term finds the mechanism clause relevant
            return [0.9 if query == "PUSCH repetition" and "PUSCH" in t else 0.5 if "procedure" in t else 0.1
                    for t in texts]

    explainer = ProcedureExplainer(_session_setup_db(tmp_path), store, FakeEmbedder(),
                                   lambda i: "**Purpose.** Set up. [1]", k=2, reranker=TermReranker(),
                                   expand=lambda i: "PUSCH repetition", follow_refs=False)
    sec = explainer.explain("voice call", layer="session setup").sections["session-setup"]
    assert [(h["clause_path"], h["_rerank_score"]) for h in sec.sources] == [("4.3.2.2", 0.9), ("4.3.2.1", 0.5)]


def test_curated_layers_skip_the_relevance_judge(tmp_path):
    hints = ProcedureHints({"paging": {"match": ["paging"], "layers": {"session setup": {"terms": ["RRCSetup"]}}}})
    judged = []
    explainer = ProcedureExplainer(_session_setup_db(tmp_path), FakeStore([_hit("4.3.2.1", "step text")]),
                                   FakeEmbedder(), lambda i: "**Purpose.** Set up. [1]",
                                   judge=lambda i: judged.append(i) or "NO", hints=hints)
    assert explainer.explain("paging", layer="session setup").sections["session-setup"].status == EXPLAINED
    assert judged == []
    assert explainer.explain("PDU session establishment", layer="session setup").sections[
        "session-setup"].status == NOT_FOUND and len(judged) == 1
