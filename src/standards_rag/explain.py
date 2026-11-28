"""Structured explanation of a system procedure, following the 3GPP procedure layout.

For every leaf layer of the layout (e.g. "Session setup", "QoS", "Registration"):
1. Scope: the specs and clauses mapped to that layer (or to any of its parent layers) in specs.yaml.
2. Retrieve: hybrid search (vector + full text) for "<procedure> <layer> <hints>" inside that scope, plus
   one search per expansion term: mechanisms of this layer that the procedure relies on, curated in
   procedure_hints.yaml for known procedure families (with clauses that are always candidates) or else
   suggested by the LLM. The result lists are merged by reciprocal rank fusion and reranked; then the
   clauses that the best hits cite (within the layer's scope) are added and reranked too.
3. Gate: no LLM call if nothing is mapped or the nearest chunk is too far away. Then:
   - selective layers ([selective] in the layout: service layer, OAM, charging, lawful intercept) get an
     applicability decision, APPLICABLE or NOT_APPLICABLE with a one-sentence reason;
   - other layers, which take part in every procedure, get a yes/no check that the sources describe
     them for this procedure (a "no" means the text was not found, not that the layer does not apply).
4. Generate: one LangChain call writes the section from the retrieved sources.
5. Check: every message, service operation, spec and clause named in the section must appear in the
   sources or the interface map. On a miss the section is regenerated once with the offending terms;
   lines still naming them are removed and the removal is noted in the output.
The sections are assembled in layout order with section numbers, a coverage table, an applicability
summary for the selective layers, and one source list.
"""

from __future__ import annotations

import re
import time
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path

import yaml

from .embed import OllamaEmbedder
from .layout import Layout, LayoutNode
from .prompts import (
    APPLICABILITY_PROMPT, APPLICABILITY_SYSTEM_PROMPT, EXPAND_PROMPT, EXPAND_SYSTEM_PROMPT, JUDGE_PROMPT,
    JUDGE_SYSTEM_PROMPT, REGENERATE_FEEDBACK, SECTION_PROMPT, SYSTEM_PROMPT,
)
from .store_lance import ChunkStore, clause_filter, scope_filter
from .store_sqlite import SqliteStore
from .usage import Usage

# Frozen for the ingestion runs (bench comparison of 2026-11-21: 97% fully correct vs 82% for qwen2.5:7b-instruct,
# no invented names). A non-thinking model: answers come without <think> output.
DEFAULT_LLM_MODEL = "qwen3:4b-instruct-2507-q4_K_M"

# Section status
EXPLAINED, NOT_APPLICABLE, NOT_FOUND, NOT_MAPPED, NO_MATCH = (
    "explained", "not_applicable", "not_found", "not_mapped", "no_match")
STATUS_TEXT = {
    EXPLAINED: "Explained",
    NOT_APPLICABLE: "Not applicable",
    NOT_FOUND: "Not found in the retrieved text",
    NOT_MAPPED: "No specification mapped",
    NO_MATCH: "No relevant text found",
}
# Applicability of selective layers ("" for layers that are part of every procedure)
APPLICABLE, NOT_APPLICABLE_A, UNDETERMINED = "applicable", "not_applicable", "undetermined"
APPLICABILITY_TEXT = {
    "": "Always",
    APPLICABLE: "**Applicable**",
    NOT_APPLICABLE_A: "**Not applicable**",
    UNDETERMINED: "Undetermined",
}

CITATION_RE = re.compile(r"\[\s*((?:\d+|IM)(?:\s*(?:,|-|–|and)\s*(?:\d+|IM))*)\s*\]")
FTS_UNSAFE_RE = re.compile(r"[^\w\s.-]")
CLAUSE_LABEL_RE = re.compile(r"^(.+?)\s*§\s*(\S+)$")  # "TS 38.214 §6.1.2.1"

# Query expansion and cross-reference following
EXPAND_TERMS = 5        # search terms per layer
TERM_CANDIDATES = 10    # chunks retrieved per expansion term
CLAUSE_CANDIDATES = 3   # chunks retrieved per curated clause
RRF_K = 60              # reciprocal rank fusion constant, as in LanceDB
REF_SEEDS = 3           # best hits whose cited clauses are followed ...
REF_MIN_SCORE = 0.5     # ... if their reranker score is at least this
REF_CLAUSES = 6         # cited clauses followed per layer
# Spec clauses that never explain a procedure but match many queries: scope, references, definitions, change history
BOILERPLATE_FILTER = ("NOT (source_type = '3gpp_spec' AND (clause_path IN ('1', '2', '3') OR clause_path LIKE '3.%'"
                      " OR title LIKE '%hange history%'))")
LIST_LINE_RE = re.compile(r"^\s*(?:[-*+]|\d+[.)])\s")
# "2. AMF -> SMF: Nsmf_PDUSession_CreateSMContext Request (SUPI, ...) [3]" -> the message name
FLOW_LINE_RE = re.compile(r"^\s*\d+[.)]\s*[^:\n]*?(?:->|→)[^:\n]*:\s*([^(\[\n]+)", re.M)
MESSAGE_SUFFIX_RE = re.compile(r"\s+(?:request|response|req|rsp|message|notification)$", re.I)

# Names a small model tends to invent. Each match must occur verbatim in the sources or interface map.
TERM_PATTERNS = [
    re.compile(r"\b(?:TS|TR)\s*(\d{2}\.\d{3}(?:-\d+)?)"),                      # spec numbers
    re.compile(r"(?:§\s*|\bclauses?\s+)((?:[A-Z]\.)?\d+(?:\.\d+)+[a-z]?)"),     # clause numbers
    re.compile(r"\b([A-Z][A-Za-z0-9]*_[A-Za-z0-9_]*[A-Za-z0-9])\b"),           # service operations
    re.compile(r"\b([A-Z][a-z0-9]+(?:[A-Z][a-z0-9]+){2,})\b"),                 # CamelCase message names
    re.compile(r"\b([A-Z][a-z]+(?:-[A-Z][a-z]+){2,})\b"),                      # Hyphen-Case names
    re.compile(r"\b([A-Z]{3,}(?:[ -][A-Z]{3,}){1,6})\b"),                       # NAS/NGAP MESSAGE NAMES
]


@dataclass
class SectionResult:
    node: LayoutNode
    status: str
    body: str = ""
    note: str = ""
    sources: list[dict] = field(default_factory=list)
    scopes: list[tuple[str, str, str]] = field(default_factory=list)
    removed_lines: int = 0
    selective: bool = False
    applicability: str = ""  # APPLICABLE / NOT_APPLICABLE_A / UNDETERMINED for selective layers
    reason: str = ""  # one sentence behind the applicability decision, may cite [n]
    terms: list[str] = field(default_factory=list)  # expansion terms searched besides the procedure
    term_source: str = ""  # "curated" or "suggested by the model"


@dataclass
class Explanation:
    procedure: str
    release: str | None
    model: str
    layout: Layout
    sections: dict[str, SectionResult]

    def to_markdown(self) -> str:
        return render_markdown(self)


def _chain(ollama_url: str, model: str, system: str, human: str, num_ctx: int, num_predict: int,
           usage: Usage | None = None, stage: str = "LLM"):
    """prompt -> ChatOllama -> text; with usage, each call's tokens (as Ollama reports them) and time are added."""
    from langchain_core.output_parsers import StrOutputParser
    from langchain_core.prompts import ChatPromptTemplate
    from langchain_ollama import ChatOllama

    prompt = ChatPromptTemplate.from_messages([("system", system), ("human", human)])
    llm = ChatOllama(base_url=ollama_url, model=model, temperature=0.1, num_ctx=num_ctx, num_predict=num_predict)
    chain, parse = prompt | llm, StrOutputParser()

    def invoke(inputs: dict) -> str:
        started = time.monotonic()
        message = chain.invoke(inputs)
        if usage is not None:
            tokens = message.usage_metadata or {}
            usage.add(stage, tokens.get("input_tokens", 0), tokens.get("output_tokens", 0), time.monotonic() - started)
        return parse.invoke(message)

    return invoke


def make_section_chain(ollama_url: str, model: str, num_ctx: int = 8192,
                       usage: Usage | None = None) -> Callable[[dict], str]:
    """LCEL chain: section prompt -> local LLM (Ollama) -> text."""
    return _chain(ollama_url, model, SYSTEM_PROMPT, SECTION_PROMPT, num_ctx, 1200, usage, "LLM: section writer")


def make_judge_chain(ollama_url: str, model: str, num_ctx: int = 8192,
                     usage: Usage | None = None) -> Callable[[dict], str]:
    """LCEL chain: relevance question -> local LLM -> "YES" / "NO"."""
    return _chain(ollama_url, model, JUDGE_SYSTEM_PROMPT, JUDGE_PROMPT, num_ctx, 5, usage, "LLM: relevance judge")


def make_expand_chain(ollama_url: str, model: str, num_ctx: int = 8192,
                      usage: Usage | None = None) -> Callable[[dict], str]:
    """LCEL chain: procedure and layer -> local LLM -> search terms, one per line."""
    return _chain(ollama_url, model, EXPAND_SYSTEM_PROMPT, EXPAND_PROMPT, num_ctx, 80, usage, "LLM: search-term expansion")


def make_applicability_chain(ollama_url: str, model: str, num_ctx: int = 8192,
                             usage: Usage | None = None) -> Callable[[dict], str]:
    """LCEL chain: applicability question -> local LLM -> "APPLICABLE: ..." / "NOT_APPLICABLE: ..."."""
    return _chain(ollama_url, model, APPLICABILITY_SYSTEM_PROMPT, APPLICABILITY_PROMPT, num_ctx, 150, usage, "LLM: applicability")


def format_sources(hits: list[dict]) -> str:
    def stage(hit: dict) -> str:
        return f"Stage {hit['stage']} | " if hit.get("stage", -1) and hit.get("stage", -1) > 0 else ""

    return "\n\n".join(f"[{i}] {stage(hit)}{hit['text']}" for i, hit in enumerate(hits, 1))


def format_interface_map(rows, hits: list[dict] | None = None) -> str:
    """Interface map rows; with hits, only rows whose producer and a consumer both appear in the sources."""
    text = " ".join(h["text"] for h in hits) if hits is not None else None
    lines = []
    for r in rows:
        consumers = [c.strip() for c in re.findall(r'"([^"]+)"', r["consumers"] or "")]
        if text is not None:
            named = lambda nf: re.search(rf"\b{re.escape(nf)}\b", text) is not None
            if not (r["producer"] and named(r["producer"]) and any(named(c) for c in consumers)):
                continue
        extra = f", OpenAPI {r['openapi']}" if r["openapi"] else ""
        lines.append(f"- {r['interface']} {r['service']}: producer {r['producer']}, consumers "
                     f"{', '.join(consumers)}, {r['protocol'] or ''}; Stage 2 {r['stage2_spec'] or '-'}, "
                     f"Stage 3 {r['stage3_spec'] or '-'}{extra}")
    return "\n".join(lines) or "(no matching entries)"


def source_label(hit: dict) -> str:
    if hit.get("source_type") in ("3gpp_tdoc", "3gpp_report", "trace", "log"):  # the chunk prefix says what it is
        return hit["text"].split("\n", 1)[0]
    clause = hit["clause_path"]
    where = f"§{clause} {hit['title']}" if clause != hit["title"] else hit["title"]
    doc = f"{hit['doc_id']} v{hit['version']} ({hit['release']})" if hit["version"] else hit["doc_id"]
    steps = f", step {hit['steps']}" if hit.get("steps") else ""
    return f"{doc} {where}{steps}"


def _norm(text: str) -> str:
    return " ".join(text.lower().replace("_", " ").split())


def unsupported_terms(answer: str, evidence: str) -> list[str]:
    """Names in the answer that do not occur in the evidence text, in order of appearance.

    Checks spec, clause, service-operation and message-like names anywhere, and the message name of
    every "sender -> receiver: message" line (case-insensitive, with or without a Request/Response suffix).
    """
    found: list[str] = []
    for pattern in TERM_PATTERNS:
        for m in pattern.finditer(answer):
            term = m.group(1)
            if term not in evidence and term not in found:
                found.append(term)
    norm_evidence = _norm(evidence)
    for m in FLOW_LINE_RE.finditer(answer):
        name = m.group(1).replace("*", "").replace("`", "").strip().rstrip(".,;")
        candidates = {_norm(name), _norm(MESSAGE_SUFFIX_RE.sub("", name))}
        if name and not any(c and c in norm_evidence for c in candidates) and name not in found:
            found.append(name)
    return found


def strip_unsupported(answer: str, terms: list[str]) -> tuple[str, int]:
    """Drop list lines that name unsupported terms; mark them in prose. Returns (text, lines removed)."""
    kept, removed = [], 0
    for line in answer.splitlines():
        bad = [t for t in terms if t in line]
        if not bad:
            kept.append(line)
        elif LIST_LINE_RE.match(line):
            removed += 1
        else:
            for t in bad:
                line = line.replace(t, f"[unverified: {t}]")
            kept.append(line)
    return "\n".join(kept), removed


def parse_applicability(answer: str) -> tuple[str, str]:
    """"APPLICABLE: reason" / "NOT_APPLICABLE: reason" -> (APPLICABLE | NOT_APPLICABLE_A | UNDETERMINED, reason)."""
    text = answer.strip().splitlines()[0].strip() if answer.strip() else ""
    head, _, reason = text.partition(":")
    key = re.sub(r"[*`.\s]", "", head.upper().replace(" ", "_").replace("-", "_"))
    if key == "NOT_APPLICABLE":
        return NOT_APPLICABLE_A, reason.strip()
    if key == "APPLICABLE":
        return APPLICABLE, reason.strip()
    return UNDETERMINED, text


def parse_terms(answer: str, limit: int = EXPAND_TERMS) -> list[str]:
    """Search terms from the expansion answer: one per line (or comma-separated), bullets and numbers removed."""
    lines = [line for line in answer.splitlines() if line.strip()]
    if len(lines) == 1:
        lines = lines[0].split(",")
    terms: list[str] = []
    for line in lines:
        term = re.sub(r"^\s*(?:[-*•]|\d+[.)])\s*", "", line).strip(" *`.;")
        if term and term.upper() != "NONE" and len(term) <= 80 and term.lower() not in map(str.lower, terms):
            terms.append(term)
    return terms[:limit]


def fuse(lists: list[list[dict]]) -> list[dict]:
    """Reciprocal rank fusion of result lists by chunk_id; ties keep the order of the first list."""
    scores: dict[str, float] = {}
    first: dict[str, dict] = {}
    for hits in lists:
        for rank, hit in enumerate(hits):
            scores[hit["chunk_id"]] = scores.get(hit["chunk_id"], 0.0) + 1 / (RRF_K + rank + 1)
            first.setdefault(hit["chunk_id"], hit)
    return [first[c] for c in sorted(scores, key=scores.__getitem__, reverse=True)]


@dataclass
class LayerHint:
    terms: list[str]
    clauses: list[tuple[str, str]]  # (doc_id, clause); "" clause = the whole document


class ProcedureHints:
    """Curated expansion per procedure family (input/procedure_hints.yaml):

        voice call:
          match: [voice, vonr, volte]            # words or phrases in the procedure text
          layers:
            <layer name or path ending>:
              terms: [PUSCH repetition, ...]     # searched besides the procedure
              clauses: ["TS 38.214 §6.1.2.1"]    # always candidates, even outside the layer's mapped specs
    """

    def __init__(self, data: dict):
        self.entries = []
        for name, entry in (data or {}).items():
            words = entry.get("match") or [name]
            pattern = re.compile(r"\b(?:" + "|".join(re.escape(w) for w in words) + r")\b", re.I)
            layers = {}
            for layer, hint in (entry.get("layers") or {}).items():
                clauses = []
                for label in hint.get("clauses") or []:
                    m = CLAUSE_LABEL_RE.match(label.strip())
                    clauses.append((m.group(1), m.group(2)) if m else (label.strip(), ""))
                layers[layer] = LayerHint(list(hint.get("terms") or []), clauses)
            self.entries.append((name, pattern, layers))

    @classmethod
    def load(cls, path: Path) -> ProcedureHints:
        return cls(yaml.safe_load(path.read_text()))

    def check(self, layout: Layout) -> None:
        """Every layer named in the file must resolve to exactly one layer of the layout."""
        for _, _, layers in self.entries:
            for layer in layers:
                layout.resolve(layer)

    def for_layer(self, procedure: str, layout: Layout, node_id: str) -> LayerHint | None:
        """The curated terms and clauses for this layer, merged over the entries the procedure matches."""
        terms: list[str] = []
        clauses: list[tuple[str, str]] = []
        for _, pattern, layers in self.entries:
            if not pattern.search(procedure):
                continue
            for layer, hint in layers.items():
                if layout.resolve(layer).id == node_id:
                    terms += [t for t in hint.terms if t not in terms]
                    clauses += [c for c in hint.clauses if c not in clauses]
        return LayerHint(terms, clauses) if terms or clauses else None


class ProcedureExplainer:
    def __init__(self, sqlite: SqliteStore, store: ChunkStore, embedder: OllamaEmbedder,
                 generate: Callable[[dict], str], judge: Callable[[dict], str] | None = None,
                 applicability: Callable[[dict], str] | None = None,
                 model: str = "", k: int = 6, max_distance: float = 1.0, reranker=None, rerank_candidates: int = 30,
                 expand: Callable[[dict], str] | None = None, hints: ProcedureHints | None = None,
                 follow_refs: bool = True):
        """reranker: a rerank.Reranker; when set, rerank_candidates chunks are retrieved per layer and the k
        best by reranker score are kept.
        expand: LLM chain suggesting search terms per layer (make_expand_chain), used where hints has none.
        follow_refs: with a reranker, also consider the clauses that the best hits cite."""
        self.sqlite = sqlite
        self.store = store
        self.embedder = embedder
        self.generate = generate
        self.judge = judge
        self.applicability = applicability
        self.model = model
        self.k = k
        self.max_distance = max_distance
        self.reranker = reranker
        self.rerank_candidates = rerank_candidates
        self.expand = expand
        self.hints = hints
        self.follow_refs = follow_refs

    def _scopes(self, layout: Layout, node_id: str, rows) -> list[tuple[str, str, str]]:
        """Mappings to the layer itself or to any parent layer apply to it."""
        relevant = {node_id, *layout.ancestors(node_id)}
        return [(r["doc_id"], r["version"], r["clause_prefix"]) for r in rows if r["node_id"] in relevant]

    def _expansion(self, layout: Layout, leaf: LayoutNode,
                   procedure: str) -> tuple[list[str], str, list[tuple[str, str]]]:
        """Search terms (and curated clauses) for one layer: from the hints file if the procedure matches an
        entry for this layer, else suggested by the LLM."""
        hint = self.hints.for_layer(procedure, layout, leaf.id) if self.hints else None
        if hint:
            return hint.terms, "curated", hint.clauses
        if self.expand is None:
            return [], "", []
        answer = self.expand({"procedure": procedure, "layer_name": leaf.name, "layer_path": layout.path(leaf.id)})
        terms = parse_terms(answer)
        return terms, "suggested by the model" if terms else "", []

    def _retrieve(self, query: str, queries: list[str], vectors: list[list[float]], clauses: list[tuple[str, str]],
                  where: str, release: str | None) -> list[dict]:
        """One hybrid search per query (the first is the procedure query) plus the curated clauses, fused,
        then reranked against the procedure query."""
        pool = self.rerank_candidates if self.reranker is not None else self.k
        lists = [self.store.hybrid_search(vector, FTS_UNSAFE_RE.sub(" ", q), TERM_CANDIDATES if i else pool, where)
                 for i, (q, vector) in enumerate(zip(queries, vectors))]
        for doc_id, clause in clauses:
            lists.append(self.store.search(vectors[0], CLAUSE_CANDIDATES, clause_filter(doc_id, clause, release=release)))
        hits = fuse(lists)[:pool]
        if self.reranker is None:
            return hits[:self.k]
        if len(lists) == 1:
            hits = self.reranker.rerank(query, hits, self.k)
        else:
            # A mechanism clause rarely mentions the procedure ("PUSCH repetition" never says "voice call"), so
            # it is also scored against the term that found it (curated clauses: against every term).
            terms = list(range(1, len(queries))) or [0]
            found_by: dict[str, set[int]] = {}
            for i, found in enumerate(lists):
                for hit in found:
                    found_by.setdefault(hit["chunk_id"], set()).update([i] if i < len(queries) else terms)
            hits = self._rerank_multi(queries, hits, found_by)
        return self._add_cited(query, vectors[0], hits, where) if self.follow_refs else hits

    def _rerank_multi(self, queries: list[str], hits: list[dict], found_by: dict[str, set[int]]) -> list[dict]:
        """Score each hit against queries[0] and the queries that found it; keep its best score and the k best hits."""
        groups: dict[int, list[dict]] = {}
        for hit in hits:
            for i in {0} | found_by.get(hit["chunk_id"], set()):
                groups.setdefault(i, []).append(hit)
        best: dict[str, float] = {}
        for i, group in groups.items():
            for hit, score in zip(group, self.reranker.score(queries[i], [h["text"] for h in group])):
                best[hit["chunk_id"]] = max(best.get(hit["chunk_id"], 0.0), score)
        for hit in hits:
            hit["_rerank_score"] = best[hit["chunk_id"]]
        return sorted(hits, key=lambda h: h["_rerank_score"], reverse=True)[:self.k]

    def _add_cited(self, query: str, vector: list[float], hits: list[dict], where: str) -> list[dict]:
        """Add the clauses that the best hits cite (e.g. "see clause 12"), within the layer's scope, and keep the
        k best of old and new by reranker score."""
        targets: list[tuple[str, str]] = []
        for hit in hits[:REF_SEEDS]:
            if hit.get("_rerank_score", 0.0) >= REF_MIN_SCORE:
                targets += [t for t in self.sqlite.clause_refs(hit["doc_id"], hit["version"], hit["clause_path"])
                            if t not in targets]
        seen = {h["chunk_id"] for h in hits}
        extra = []
        for doc_id, clause in targets[:REF_CLAUSES]:
            for hit in self.store.search(vector, 2, f"({where}) AND {clause_filter(doc_id, clause)}"):
                if hit["chunk_id"] not in seen:
                    seen.add(hit["chunk_id"])
                    extra.append(hit)
        if not extra:
            return hits
        extra = self.reranker.rerank(query, extra, len(extra))
        return sorted(hits + extra, key=lambda h: h.get("_rerank_score", 0.0), reverse=True)[:self.k]

    def explain(self, procedure: str, release: str | None = None, layer: str | None = None,
                progress: Callable[[str], None] | None = None) -> Explanation:
        layout = self.sqlite.get_layout()
        if layout is None:
            raise RuntimeError("no procedure layout loaded: set 'procedure_layout' in specs.yaml and run ingest")
        if self.hints:
            self.hints.check(layout)
        rows = self.sqlite.get_procedure_map()
        interface_rows = self.sqlite.interface_rows()
        targets = layout.leaves()
        if layer:
            subtree = layout.subtree(layout.resolve(layer).id)
            targets = [n for n in targets if n.id in subtree]

        sections: dict[str, SectionResult] = {}
        for i, leaf in enumerate(targets, 1):
            if progress:
                progress(f"[{i}/{len(targets)}] {layout.path(leaf.id)}")
            sections[leaf.id] = self._section(layout, leaf, procedure, release, rows, interface_rows)
        return Explanation(procedure, release, self.model, layout, sections)

    def _section(self, layout: Layout, leaf: LayoutNode, procedure: str, release: str | None,
                 rows, interface_rows) -> SectionResult:
        selective = layout.is_selective(leaf.id)
        undetermined = UNDETERMINED if selective else ""
        scopes = self._scopes(layout, leaf.id, rows)
        if not scopes:
            return SectionResult(leaf, NOT_MAPPED, selective=selective, applicability=undetermined)
        where = f"({scope_filter(scopes, release)}) AND {BOILERPLATE_FILTER}"
        if self.store.count_where(where) == 0:
            return SectionResult(leaf, NO_MATCH, scopes=scopes, selective=selective, applicability=undetermined,
                                 note="the mapped clauses have no indexed text" + (f" in {release}" if release else ""))

        query = " ".join(filter(None, [procedure, leaf.name, leaf.hints]))
        terms, term_source, clauses = self._expansion(layout, leaf, procedure)
        expansion = dict(terms=terms, term_source=term_source)
        queries = [query, *terms]
        vectors = [self.embedder.embed_query(q) for q in queries]
        distances = [h["_distance"] for v in vectors for h in self.store.search(v, 1, where)]
        if not distances or min(distances) > self.max_distance:
            distance = min(distances) if distances else float("nan")
            if selective:  # nothing in the mapped specs comes close to this procedure
                return SectionResult(leaf, NOT_APPLICABLE, scopes=scopes, selective=True,
                                     applicability=NOT_APPLICABLE_A, **expansion,
                                     reason=f"no text in the mapped specifications relates this layer to the "
                                            f"procedure (nearest distance {distance:.2f})")
            return SectionResult(leaf, NO_MATCH, scopes=scopes, **expansion,
                                 note=f"closest mapped text is unrelated (distance {distance:.2f})")
        hits = self._retrieve(query, queries, vectors, clauses, where, release)
        sources = format_sources(hits)
        inputs = {
            "procedure": procedure,
            "layer_name": leaf.name,
            "layer_path": layout.path(leaf.id),
            "release": release or "all indexed releases",
            "sources": sources,
            "interface_map": format_interface_map(interface_rows, hits),
            "mechanisms": "; ".join(terms) or "none given",
            "feedback": "",
        }
        evidence = sources + "\n" + format_interface_map(interface_rows)
        base = dict(scopes=scopes, sources=hits, selective=selective, **expansion)

        applicability, reason = undetermined, ""
        if selective and self.applicability is not None:
            applicability, reason = parse_applicability(self.applicability(inputs))
            reason, _ = strip_unsupported(reason, unsupported_terms(reason, evidence))
            if applicability == NOT_APPLICABLE_A:
                return SectionResult(leaf, NOT_APPLICABLE, applicability=applicability, reason=reason, **base)
        elif not selective and self.judge is not None and term_source != "curated":
            # curated hints already assert that this layer takes part; the writer can still answer NOT_COVERED
            if not self.judge(inputs).strip().upper().startswith("YES"):
                return SectionResult(leaf, NOT_FOUND, **base,
                                     note="the retrieved text does not describe this layer for the procedure")

        answer = self.generate(inputs).strip()
        if answer.upper().startswith("NOT_COVERED"):
            note = answer.split(":", 1)[1].strip() if ":" in answer else ""
            if selective and applicability != APPLICABLE:  # no applicability call was made: the writer decides
                return SectionResult(leaf, NOT_APPLICABLE, applicability=NOT_APPLICABLE_A, reason=note, **base)
            if selective:  # judged applicable, but the sources do not describe how
                return SectionResult(leaf, NOT_FOUND, applicability=UNDETERMINED, reason=reason, note=note, **base)
            return SectionResult(leaf, NOT_FOUND, note=note, **base)

        terms = unsupported_terms(answer, evidence)
        if terms:
            retry = self.generate({**inputs, "feedback": REGENERATE_FEEDBACK.format(terms=", ".join(terms))}).strip()
            if not retry.upper().startswith("NOT_COVERED"):
                answer = retry
            terms = unsupported_terms(answer, evidence)
        removed = 0
        if terms:
            answer, removed = strip_unsupported(answer, terms)
        if selective and applicability == UNDETERMINED:  # explained without a separate decision
            applicability = APPLICABLE
        return SectionResult(leaf, EXPLAINED, body=answer, removed_lines=removed, applicability=applicability,
                             reason=reason, note=f"unverified terms: {', '.join(terms)}" if terms else "", **base)


class _CitationMapper:
    """Renumbers each section's local [n] citations into one global source list."""

    def __init__(self):
        self.labels: list[str] = []
        self._index: dict[str, int] = {}
        self.used_interface_map = False
        self.invalid = 0

    def _global(self, hit: dict) -> int:
        label = source_label(hit)
        if label not in self._index:
            self.labels.append(label)
            self._index[label] = len(self.labels)
        return self._index[label]

    def rewrite(self, text: str, hits: list[dict]) -> str:
        def replace(m: re.Match) -> str:
            out: list[str] = []
            for a, b in re.findall(r"(\d+|IM)(?:\s*[-–]\s*(\d+))?", m.group(1)):
                if a == "IM":
                    self.used_interface_map = True
                    if "IM" not in out:
                        out.append("IM")
                    continue
                for n in range(int(a), int(b or a) + 1):
                    if 1 <= n <= len(hits):
                        g = str(self._global(hits[n - 1]))
                        if g not in out:
                            out.append(g)
                    else:
                        self.invalid += 1
            return f"[{', '.join(out)}]" if out else ""

        return CITATION_RE.sub(replace, text)


def _title(name: str) -> str:
    return name[:1].upper() + name[1:]


def _clean_body(text: str) -> str:
    """Keep the model's output inside its section: headings become bold lines."""
    return re.sub(r"^#{1,6}\s*(.+?)\s*#*$", r"**\1**", text, flags=re.M).strip()


def _scope_text(scopes: list[tuple[str, str, str]]) -> str:
    return "; ".join(d + (f" v{v}" if v else "") + (f" §{p}" if p else "") for d, v, p in scopes)


def _terms_text(sec: SectionResult) -> str:
    return f"Search terms ({sec.term_source}): {'; '.join(sec.terms)}."


def _sentence(text: str) -> str:
    text = text.strip()
    return text if not text or text.endswith((".", "]", ")")) else text + "."


def _applicability_line(sec: SectionResult, cites: _CitationMapper) -> str:
    """One line stating whether a selective layer applies, and why."""
    reason = _sentence(cites.rewrite(sec.reason, sec.sources)) if sec.reason else ""
    if sec.applicability == APPLICABLE:
        return f"**Applicable to this procedure.** {reason}".strip()
    if sec.applicability == NOT_APPLICABLE_A:
        return f"**Not applicable, according to the indexed specifications.** {reason}".strip()
    if sec.status == NOT_MAPPED:
        why = "no indexed specification is mapped to this layer in specs.yaml."
    elif sec.status == NO_MATCH:
        why = "the mapped clauses have no indexed text."
    else:
        why = reason or "the sources do not show whether it takes part."
    return f"**Applicability undetermined:** {why}"


def render_markdown(exp: Explanation) -> str:
    layout = exp.layout
    numbers = layout.numbering()
    visible = set()
    for node_id in exp.sections:
        visible.add(node_id)
        visible.update(a for a in layout.ancestors(node_id) if layout.nodes[a].parent is not None)

    out = [
        f"# {_title(exp.procedure)}: structured explanation",
        "",
        f"**Release:** {exp.release or 'all indexed releases'} · **Model:** {exp.model or 'n/a'} · "
        f"**Generated:** {datetime.now().strftime('%Y-%m-%d %H:%M')}",
        "",
        "> Each section covers one layer of the 3GPP procedure layout. Statements cite the numbered "
        "sources at the end. This text is machine-generated: check it against the cited clauses before relying on it.",
        "",
        "## Layout coverage",
        "",
        "| Section | Layer | Applicability | Status |",
        "|---|---|---|---|",
    ]
    for node_id, sec in exp.sections.items():
        out.append(f"| {numbers.get(node_id, '')} | {layout.path(node_id)} | "
                   f"{APPLICABILITY_TEXT[sec.applicability]} | {STATUS_TEXT[sec.status]} |")
    out += ["", "_Applicability: \"Always\" layers take part in every system procedure; the others are "
                "selectively applicable and are decided per procedure from the retrieved specifications._", ""]
    if any(sec.applicability == NOT_APPLICABLE_A for sec in exp.sections.values()):
        out += ["_\"Not applicable\" means the indexed specifications do not show the layer taking part. A layer "
                "defined mainly in specifications that are not indexed (for example charging in TS 32.255, "
                "lawful interception in TS 33.127 and TS 33.128) can be reported as not applicable although it "
                "applies. Index those specifications and map them to the layer to decide it properly._", ""]

    cites = _CitationMapper()
    applicability = {node_id: _applicability_line(sec, cites)
                     for node_id, sec in exp.sections.items() if sec.selective}
    if applicability:
        out += ["## Selectively applicable layers", ""]
        for node_id, line in applicability.items():
            out.append(f"- **{numbers.get(node_id, '')} {_title(layout.nodes[node_id].name)}:** {line}")
        out.append("")

    for node in layout:
        if node.id not in visible:
            continue
        level = "#" * min(node.depth + 1, 6)
        out += [f"{level} {numbers.get(node.id, '')} {_title(node.name)}".replace("  ", " "), ""]
        sec = exp.sections.get(node.id)
        if sec is None:
            continue
        if sec.selective:
            out += [applicability[node.id], ""]
        if sec.status == EXPLAINED:
            out += [cites.rewrite(_clean_body(sec.body), sec.sources), ""]
            if sec.note:
                removed = f"{sec.removed_lines} line(s) removed; " if sec.removed_lines else ""
                out += [f"_Check: {removed}{sec.note} (not found in the sources)._", ""]
            if sec.terms:
                out += [f"_{_terms_text(sec)}_", ""]
            continue
        if sec.status == NOT_MAPPED:
            if not sec.selective:
                out += ["_No indexed specification is mapped to this layer in specs.yaml._", ""]
            continue
        if sec.status == NOT_FOUND and not sec.selective:
            out += ["_Not found in the retrieved text._ This layer takes part in every system procedure, so "
                    "the mapped clauses or the layer hints probably do not reach the text that describes it.", ""]
        elif sec.status == NO_MATCH and not sec.selective:
            out += ["_No relevant text found in the mapped specifications._", ""]
        details = [f"Searched: {_scope_text(sec.scopes)}."] if sec.scopes else []
        if sec.terms:
            details.append(_terms_text(sec))
        if sec.note:
            details.append(f"Note: {sec.note.rstrip('.')}.")
        if details:
            out += [" ".join(details), ""]

    out += ["## Sources", ""]
    out += [f"[{i}] {label}  " for i, label in enumerate(cites.labels, 1)]
    if cites.used_interface_map:
        out.append("[IM] Interface map (input/spec_structure.yaml)  ")
    if not cites.labels and not cites.used_interface_map:
        out.append("_No sources were cited._")
    if cites.invalid:
        out += ["", f"_Citation check: {cites.invalid} citation(s) to non-existent sources were removed._"]
    return "\n".join(out).rstrip() + "\n"
