"""Ingestion pipeline: crawl specs, parse, chunk, embed and store; then meeting documents and cited RFCs."""

from __future__ import annotations

import json
import logging
import re
import time
import zipfile
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import unquote, urljoin, urlparse

from .chunk import make_chunks
from .config import MeetingSelection, SpecList, SpecRequest
from .crawl import FetchError, _cached, fetch_rfc, fetch_spec, is_zip
from .embed import DEFAULT_DIMENSIONS, DEFAULT_MODEL, OllamaEmbedder
from .http import PoliteClient
from .meetings import (
    DocFinder, Entry, find_group_folder, find_meeting_folder, is_cr, keep_report_section, list_dir,
    meeting_label, pick_report, read_tdoc_list, referenced_tdocs, select_tdocs, tdoc_label, TDOC_LIST_RE,
)
from .models import DocMeta, ParsedDoc
from .parse_rfc import parse_rfc
from .parse_spec import CONVERTED_EXTENSIONS, extract_zip, parse_spec, parse_word_document
from .store_lance import ChunkStore, scope_filter
from .store_sqlite import SqliteLogHandler, SqliteStore
from .versions import encode_version, release_of, spec_doc_id

log = logging.getLogger("standards_rag.pipeline")

STAGE_IN_TITLE_RE = re.compile(r"\bStage\s+([123])\b", re.I)
EMBED_LOG_EVERY = 256


@dataclass
class Options:
    data_dir: Path
    ollama_url: str = "http://localhost:11434"
    embed_model: str = DEFAULT_MODEL
    embed_dim: int = DEFAULT_DIMENSIONS
    batch_size: int = 32
    max_tokens: int = 800
    min_tokens: int = 400
    embed: bool = True
    rfcs: bool = True
    meetings: bool = True
    force: bool = False


class Pipeline:
    def __init__(self, spec_list: SpecList, structure: dict, opts: Options):
        self.specs = spec_list
        self.structure = structure
        self.opts = opts
        self.raw_dir = opts.data_dir / "raw"
        self.parsed_dir = opts.data_dir / "parsed"
        self.sqlite = SqliteStore(opts.data_dir / "rag.sqlite")
        self._log_handler = SqliteLogHandler(self.sqlite)
        logging.getLogger("standards_rag").addHandler(self._log_handler)
        c = spec_list.crawler
        self.client = PoliteClient(c.user_agent, c.min_interval_s, c.timeout_s, c.retries)
        self.embedder: OllamaEmbedder | None = None
        self.lance: ChunkStore | None = None
        if opts.embed:
            self.embedder = OllamaEmbedder(opts.ollama_url, opts.embed_model, opts.batch_size,
                                           dimensions=opts.embed_dim)
            self.lance = ChunkStore(opts.data_dir / "lancedb", self.embedder.dimension(), opts.embed_model)
        self.done_status = "indexed" if opts.embed else "parsed"
        self.failures: list[str] = []

    def close(self) -> None:
        logging.getLogger("standards_rag").removeHandler(self._log_handler)
        self.client.close()
        if self.embedder:
            self.embedder.close()
        self.sqlite.close()

    def run(self) -> None:
        self.sqlite.load_structure(self.structure)
        log.info("loaded spec structure: %d interfaces, %d series",
                 len(self.structure["interface_map"]), len(self.structure["series_map"]))
        self.load_procedure_map()
        for req in self.specs.specs:
            try:
                self.ingest_spec(req)
            except FetchError as exc:
                self.failures.append(str(exc))
                log.error("%s", exc, extra={"doc_id": spec_doc_id(req.spec)})
            except Exception as exc:
                self.failures.append(f"{req.spec} v{req.version}: {exc}")
                log.exception("failed %s v%s", req.spec, req.version, extra={"doc_id": spec_doc_id(req.spec)})
        if self.opts.meetings:
            for sel in self.specs.meetings.selections:
                for meeting in sel.meetings:
                    try:
                        self.ingest_meeting(sel, meeting)
                    except FetchError as exc:
                        self.failures.append(str(exc))
                        log.error("%s", exc)
                    except Exception as exc:
                        self.failures.append(f"{sel.label} meeting {meeting}: {exc}")
                        log.exception("failed %s meeting %s", sel.label, meeting)
            if self.specs.meetings.discussion_papers:
                self.ingest_discussion_papers()
        if self.opts.rfcs and self.specs.rfc.enabled:
            self.ingest_rfcs()
        if self.lance:
            log.info("building full-text and scalar indexes")
            self.lance.build_indexes()
            self.check_procedure_map()

    def _procedure_rows(self) -> list[tuple[str, str, str, str]]:
        rows = []
        for req in self.specs.specs:
            for m in req.procedures:
                for prefix in m.clauses or [""]:
                    rows.append((spec_doc_id(req.spec), req.version, m.layer, prefix))
        return rows

    def load_procedure_map(self) -> None:
        """Refresh the layout and the spec -> layer map on every run; no re-indexing is needed."""
        rows = self._procedure_rows()
        layout = self.specs.layout
        if layout is not None:
            for name, hints in (self.structure.get("layer_hints") or {}).items():
                try:
                    layout.resolve(str(name)).hints = str(hints or "")
                except KeyError as exc:
                    raise ValueError(f"spec_structure.yaml layer_hints: {exc.args[0]}") from None
        self.sqlite.load_procedures(layout, rows)
        if self.specs.layout is not None:
            log.info("loaded procedure layout (%d layers) and %d spec-to-layer mappings",
                     len(self.specs.layout), len(rows))

    def check_procedure_map(self) -> None:
        """Warn about mapped clauses that match no indexed chunk (usually a typo in specs.yaml)."""
        for doc_id, version, layer, prefix in self._procedure_rows():
            if self.lance.count_where(scope_filter([(doc_id, version, prefix)])) == 0:
                where = f" clause {prefix}" if prefix else ""
                log.warning("procedures: layer %s -> %s v%s%s matches no indexed chunks",
                            layer, doc_id, version, where, extra={"doc_id": doc_id})

    def _is_done(self, doc_id: str, version: str, sha256: str | None = None, retry_empty: bool = False) -> bool:
        """retry_empty: a document stored with no sections is processed again (an older parser found no headings)."""
        if self.opts.force:
            return False
        row = self.sqlite.registry_get(doc_id, version)
        if not row or (sha256 and row["sha256"] != sha256) or (retry_empty and not row["section_count"]):
            return False
        return row["status"] == self.done_status or (row["status"] == "indexed" and not self.opts.embed)

    def _resolve_stage_wg(self, req: SpecRequest, title: str) -> tuple[int | None, str]:
        series = self.structure["series_map"].get(req.series, {})
        override = self.structure["spec_overrides"].get(req.spec, {})
        title_stage = STAGE_IN_TITLE_RE.search(title)
        stage = (
            req.stage or override.get("stage")
            or (int(title_stage.group(1)) if title_stage else None) or series.get("stage")
        )
        return stage, req.wg or override.get("wg") or series.get("wg") or ""

    def ingest_spec(self, req: SpecRequest) -> None:
        doc_id = spec_doc_id(req.spec)
        zip_path, url, sha = fetch_spec(self.client, self.sqlite, self.specs.base_url, req, self.raw_dir)
        if self._is_done(doc_id, req.version, sha, retry_empty=True):
            log.info("unchanged, skipping %s v%s", doc_id, req.version, extra={"doc_id": doc_id})
            row = self.sqlite.registry_get(doc_id, req.version)
            self.sqlite.set_spec_tags(doc_id, req.version, req.wg or row["wg"] or "", req.covers)
            return

        doc_files, attachments = extract_zip(zip_path, zip_path.parent / zip_path.stem)
        if not doc_files:
            raise RuntimeError(f"{zip_path.name} contains no Word document")
        meta = DocMeta(
            doc_id=doc_id, source_type="3gpp_spec", number=req.spec, version=req.version,
            version_code=encode_version(req.version), release=release_of(req.version), series=req.series,
            url=url, local_path=str(zip_path), sha256=sha, covers=req.covers,
        )
        started = time.monotonic()
        parsed = parse_spec(doc_files, meta)
        parsed.attachments = attachments
        meta.stage, meta.wg = self._resolve_stage_wg(req, meta.title)
        log.info("parsed %s: %d clauses, %d references in %.0fs", meta.label, len(parsed.sections),
                 len(parsed.references), time.monotonic() - started, extra={"doc_id": doc_id})
        if not parsed.sections:
            raise RuntimeError(f"{zip_path.name}: no clause headings found, nothing to index")
        self._store(parsed)

    def ingest_rfcs(self) -> None:
        cited = [(n, c) for n, c in self.sqlite.cited_rfcs() if n not in self.specs.rfc.exclude]
        if self.specs.rfc.max_rfcs is not None:
            cited = cited[: self.specs.rfc.max_rfcs]
        log.info("%d cited RFCs to process", len(cited))
        for number, _ in cited:
            doc_id = f"RFC {number}"
            if self._is_done(doc_id, ""):
                continue
            try:
                path, url, title, sha = fetch_rfc(self.client, self.sqlite, self.specs.rfc.base_url, number, self.raw_dir)
                meta = DocMeta(doc_id=doc_id, source_type="ietf_rfc", number=str(number), title=title,
                               url=url, local_path=str(path), sha256=sha)
                parsed = parse_rfc(path.read_text(encoding="utf-8", errors="replace"), meta)
                if not parsed.sections:
                    raise RuntimeError("no sections found in the text")
                self._store(parsed)
            except Exception as exc:
                self.failures.append(f"{doc_id}: {exc}")
                log.error("failed %s: %s", doc_id, exc, extra={"doc_id": doc_id})

    def _download(self, url: str, dest: Path, refresh: bool = False, zip_only: bool = True) -> tuple[Path, str]:
        """Download url to dest (reused when unchanged, unless refresh). Returns (path, sha256)."""
        if not refresh:
            digest = _cached(self.sqlite, url, dest)
            if digest:
                return dest, digest
        status, ctype, digest, size = self.client.download(url, dest)
        if status != 200 or (zip_only and not is_zip(dest)):
            dest.unlink(missing_ok=True)
            self.sqlite.manifest_put(url, None, None, size, status, ctype, "missing")
            problem = "is not a complete ZIP" if status == 200 else "returned"
            raise FetchError(f"{url} {problem} (HTTP {status}, {ctype}, {size} bytes)")
        self.sqlite.manifest_put(url, dest, digest, size, status, ctype, "ok")
        return dest, digest

    def ingest_meeting(self, sel: MeetingSelection, meeting: str) -> None:
        """TDoc list -> selected TDocs -> meeting report, for one meeting of one group."""
        group = find_group_folder(self.client, self.specs.meetings.base_url, sel)
        folder = find_meeting_folder(self.client, group, meeting)
        local = self.raw_dir / "meetings" / sel.tsg.lower() / group.name / folder.name
        entries = {e.name.lower(): e for e in list_dir(self.client, folder.url)}
        if "docs" not in entries:
            raise FetchError(f"{folder.name}: no Docs folder")
        docs = list_dir(self.client, entries["docs"].url)
        lists = sorted((e for e in docs if TDOC_LIST_RE.match(e.name)), key=lambda e: e.name)
        if not lists:
            raise FetchError(f"{folder.name}: no TDoc list spreadsheet in Docs/")
        tdoc_list = lists[-1]
        path, _ = self._download(tdoc_list.url, local / tdoc_list.name, refresh=True, zip_only=False)
        rows = read_tdoc_list(path)
        meeting_id = meeting_label(tdoc_list.name, sel, meeting)
        selected = select_tdocs(rows, sel)
        log.info("%s: %d TDocs listed, %d selected (statuses %s; WIs %s; agenda items %s)", meeting_id, len(rows),
                 len(selected), ",".join(sel.statuses), ",".join(sel.work_items) or "-",
                 ",".join(sel.agenda_items) or "-")
        if len(selected) > sel.max_tdocs:
            log.warning("%s: %d TDocs selected, only the first %d are fetched (raise max_tdocs or narrow the "
                        "selection)", meeting_id, len(selected), sel.max_tdocs)
            selected = selected[: sel.max_tdocs]

        report_entry = None
        if sel.report and "report" in entries:
            report_entry = pick_report(list_dir(self.client, entries["report"].url))
        self.sqlite.save_meeting(meeting_id, sel.tsg, sel.group, meeting, folder.url, tdoc_list.url,
                                 report_entry.url if report_entry else None, rows, {r["tdoc"] for r in selected})

        indexed: list[str] = []
        finder = DocFinder(self.client, folder, docs)
        for row in selected:
            if self._ingest_tdoc(row, meeting_id, finder, local):
                indexed.append(row["tdoc"])

        if report_entry is not None:
            try:
                indexed.append(self.ingest_report(sel, meeting_id, report_entry, local, {r["tdoc"] for r in selected}))
            except Exception as exc:
                self.failures.append(f"{meeting_id} report: {exc}")
                log.exception("failed %s report", meeting_id)
        elif sel.report:
            log.warning("%s: no report zip in the Report folder", meeting_id)
        self.sqlite.replace_meeting_procedures(meeting_id, [(d, layer) for d in indexed for layer in sel.layers])

    def _ingest_tdoc(self, row: dict, meeting_id: str, finder: DocFinder, local: Path,
                     cited_by: list[str] | None = None) -> bool:
        """Fetch, parse and index one TDoc; for a CR, also record the TDocs it cites. True when indexed."""
        tdoc = row["tdoc"]
        try:
            if self._is_done(tdoc, ""):  # TDocs never change: a revision gets a new number
                if is_cr(row) and not self.sqlite.has_tdoc_references(tdoc):
                    self.sqlite.save_tdoc_references(tdoc, self._parsed_references(tdoc))
                return True
            entry = finder.find(tdoc)
            if entry is None:
                raise FetchError(f"{meeting_id}: {tdoc}.zip not found in Docs/ or the inbox folders")
            zip_path, sha = self._download(entry.url, local / "Docs" / entry.name)
            doc_files, others = extract_zip(zip_path, zip_path.parent / zip_path.stem)
            if not doc_files:
                log.warning("%s: no Word file in %s (%s); not indexed", meeting_id, entry.name,
                            ", ".join(others) or "other formats", extra={"doc_id": tdoc})
                return False
            meta = DocMeta(doc_id=tdoc, source_type="3gpp_tdoc", number=tdoc, release=row.get("release", ""),
                           wg=meeting_id.split("#")[0], title=row.get("title", ""), url=entry.url,
                           local_path=str(zip_path), sha256=sha, label_text=tdoc_label(row, meeting_id, cited_by))
            parsed = parse_word_document(doc_files, meta, "Cover page and introduction")
            if is_cr(row):
                texts = [s.title for s in parsed.sections] + [b.text for s in parsed.sections for b in s.blocks]
                self.sqlite.save_tdoc_references(tdoc, referenced_tdocs(texts, tdoc))
            self._store(parsed)
            return True
        except FetchError as exc:
            self.failures.append(str(exc))
            log.error("%s", exc, extra={"doc_id": tdoc})
        except Exception as exc:
            self.failures.append(f"{tdoc}: {exc}")
            log.exception("failed %s", tdoc, extra={"doc_id": tdoc})
        return False

    def _parsed_references(self, tdoc: str) -> list[str]:
        """TDocs cited by a CR indexed before references were recorded, read from its JSONL copy."""
        path = parsed_path(self.parsed_dir, tdoc, "")
        if not path.exists():
            return []
        with path.open() as fh:
            return referenced_tdocs((json.loads(line)["text"] for line in fh), tdoc)

    def ingest_discussion_papers(self) -> None:
        """Discussion papers cited by the selected (agreed/approved/endorsed) CRs, whatever their own status.

        Only papers listed in a crawled meeting's TDoc list can be found (their type and folder are known
        from it); citations of other meetings or groups are counted and logged.
        """
        cited: dict[str, dict] = {}
        for r in self.sqlite.cited_discussion_papers():
            paper = cited.setdefault(r["tdoc"], {**dict(r), "cited_by": [], "cited_in": []})
            paper["cited_by"].append(r["cited_by"])
            paper["cited_in"].append(r["cited_in"])
        unresolved = self.sqlite.unresolved_tdoc_references()
        log.info("discussion papers cited by selected CRs: %d (%d other cited TDocs are in no crawled TDoc list)",
                 len(cited), unresolved)
        finders: dict[str, DocFinder] = {}
        for tdoc, row in cited.items():
            meeting_id = row["meeting_id"]
            tsg_folder, group, name = unquote(urlparse(row["folder_url"]).path).rstrip("/").split("/")[-3:]
            local = self.raw_dir / "meetings" / tsg_folder.removeprefix("tsg_") / group / name
            try:
                if meeting_id not in finders:
                    folder = Entry(name, row["folder_url"])
                    finders[meeting_id] = DocFinder(self.client, folder,
                                                    list_dir(self.client, urljoin(folder.url.rstrip("/") + "/", "Docs/")))
            except FetchError as exc:
                self.failures.append(str(exc))
                log.error("%s", exc, extra={"doc_id": tdoc})
                continue
            if self._ingest_tdoc(row, meeting_id, finders[meeting_id], local, sorted(set(row["cited_by"]))):
                self.sqlite.mark_discussion_paper(tdoc)
                for citing_meeting in set(row["cited_in"]):
                    self.sqlite.add_meeting_procedures(citing_meeting, tdoc)

    def ingest_report(self, sel: MeetingSelection, meeting_id: str, entry, local: Path, tdocs: set[str]) -> str:
        """Index the report sections (agenda items) that match the selection. Returns its doc_id."""
        doc_id = f"{meeting_id} report"
        zip_path, sha = self._download(entry.url, local / "Report" / entry.name)
        # a converted .doc/.rtf report stored with no sections predates the heading fallback: parse it again
        converted = any(Path(n).suffix.lower() in CONVERTED_EXTENSIONS for n in zipfile.ZipFile(zip_path).namelist())
        if self._is_done(doc_id, "", sha, retry_empty=converted):
            return doc_id
        doc_files, _ = extract_zip(zip_path, zip_path.parent / zip_path.stem)
        if not doc_files:
            raise RuntimeError(f"{entry.name} contains no Word document or HTML page")
        meta = DocMeta(doc_id=doc_id, source_type="3gpp_report", number=meeting_id, wg=meeting_id.split("#")[0],
                       title=f"{meeting_id} meeting report", url=entry.url, local_path=str(zip_path), sha256=sha,
                       label_text=f"{meeting_id} meeting report ({entry.name.rsplit('.', 1)[0]})")
        parsed = parse_word_document(doc_files, meta, "Front matter")
        total = len(parsed.sections)
        if all(s.clause == "front" for s in parsed.sections):
            raise RuntimeError(f"{entry.name}: no agenda headings found, nothing to index")
        parsed.sections = [s for s in parsed.sections
                           if keep_report_section(s.clause, s.title, " ".join(b.text for b in s.blocks), sel, tdocs)]
        log.info("%s: report %s, %d of %d agenda sections kept", meeting_id, entry.name, len(parsed.sections), total)
        self._store(parsed)
        return doc_id

    def _store(self, parsed: ParsedDoc) -> None:
        store_parsed(parsed, self.sqlite, self.lance, self.embedder, self.parsed_dir,
                     self.opts.max_tokens, self.opts.min_tokens)


def parsed_path(parsed_dir: Path, doc_id: str, version: str) -> Path:
    name = re.sub(r"[^\w.#-]", "_", doc_id) + (f"_v{version}" if version else "")
    return parsed_dir / f"{name}.jsonl"


def store_parsed(parsed: ParsedDoc, sqlite: SqliteStore, lance: ChunkStore | None, embedder: OllamaEmbedder | None,
                 parsed_dir: Path, max_tokens: int, min_tokens: int) -> None:
    """Chunk a parsed document, keep a JSONL copy, register it in SQLite and (with an embedder) index it."""
    meta = parsed.meta
    records, edges = make_chunks(parsed, max_tokens, min_tokens)
    parsed_dir.mkdir(parents=True, exist_ok=True)
    with parsed_path(parsed_dir, meta.doc_id, meta.version).open("w") as fh:  # for inspection and re-embedding
        for r in records:
            fh.write(json.dumps(r) + "\n")
    sqlite.save_document(meta, parsed.references, edges, parsed.attachments, len(parsed.sections), len(records),
                         "parsed")
    log.info("chunked %s: %d chunks, %d cross-reference edges", meta.label, len(records), len(edges),
             extra={"doc_id": meta.doc_id})
    if not lance:
        return
    started = time.monotonic()
    texts = [r["text"] for r in records]
    vectors: list[list[float]] = []
    for i in range(0, len(texts), EMBED_LOG_EVERY):
        vectors.extend(embedder.embed_documents(texts[i:i + EMBED_LOG_EVERY]))
        if len(texts) > EMBED_LOG_EVERY:
            log.info("embedded %d/%d chunks of %s", len(vectors), len(texts), meta.doc_id)
    for record, vector in zip(records, vectors):
        record["vector"] = vector
    lance.replace_document(meta.doc_id, meta.version, records)
    sqlite.set_status(meta.doc_id, meta.version, "indexed")
    log.info("indexed %s in %.0fs", meta.label, time.monotonic() - started, extra={"doc_id": meta.doc_id})
