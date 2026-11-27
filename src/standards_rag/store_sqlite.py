"""SQLite store: crawl manifest, spec registry, references, cross-reference graph, spec structure and logs."""

from __future__ import annotations

import json
import logging
import sqlite3
from datetime import datetime, timezone
from pathlib import Path

from .chunk import Edge
from .layout import Layout, LayoutNode
from .models import DocMeta, Reference
from .paths import rel

SCHEMA = """
CREATE TABLE IF NOT EXISTS manifest (
    url TEXT PRIMARY KEY,
    local_path TEXT,
    sha256 TEXT,
    bytes INTEGER,
    http_status INTEGER,
    content_type TEXT,
    status TEXT,              -- ok | missing | error
    fetched_at TEXT
);
CREATE TABLE IF NOT EXISTS spec_registry (
    doc_id TEXT NOT NULL,     -- "TS 23.502" or "RFC 9113"
    version TEXT NOT NULL,    -- "" for RFCs
    source_type TEXT NOT NULL,
    number TEXT,
    version_code TEXT,
    release TEXT,
    series TEXT,
    stage INTEGER,
    wg TEXT,
    title TEXT,
    url TEXT,
    local_path TEXT,
    sha256 TEXT,
    attachments TEXT,         -- JSON list, e.g. OpenAPI files in the spec ZIP
    section_count INTEGER,
    chunk_count INTEGER,
    status TEXT,              -- parsed | indexed | error
    ingested_at TEXT,
    covers TEXT,              -- JSON list: procedures/topics the spec defines (specs.yaml "covers")
    PRIMARY KEY (doc_id, version)
);
CREATE TABLE IF NOT EXISTS doc_references (
    doc_id TEXT NOT NULL,
    version TEXT NOT NULL,
    ref_no INTEGER NOT NULL,
    target_doc TEXT,
    kind TEXT,                -- 3gpp | rfc | draft | other
    text TEXT,
    PRIMARY KEY (doc_id, version, ref_no)
);
CREATE TABLE IF NOT EXISTS xref_edges (
    from_doc TEXT NOT NULL,
    from_version TEXT NOT NULL,
    from_clause TEXT NOT NULL,
    to_doc TEXT NOT NULL,
    to_clause TEXT NOT NULL,  -- "" when the whole document is referenced
    kind TEXT,                -- 3gpp | rfc | self
    ref_no INTEGER,
    count INTEGER,
    PRIMARY KEY (from_doc, from_version, from_clause, to_doc, to_clause)
);
CREATE INDEX IF NOT EXISTS xref_to ON xref_edges (to_doc, to_clause);
CREATE TABLE IF NOT EXISTS tsg_structure (
    tsg TEXT NOT NULL,
    tsg_name TEXT,
    wg TEXT NOT NULL,
    wg_name TEXT,
    focus TEXT,
    PRIMARY KEY (tsg, wg)
);
CREATE TABLE IF NOT EXISTS series_map (
    series TEXT PRIMARY KEY,
    stage INTEGER,
    wg TEXT,
    focus TEXT
);
CREATE TABLE IF NOT EXISTS interface_map (
    interface TEXT NOT NULL,
    service TEXT NOT NULL,
    producer TEXT,
    consumers TEXT,           -- JSON list
    protocol TEXT,
    stage2_spec TEXT,
    stage3_spec TEXT,
    openapi TEXT,
    PRIMARY KEY (interface, service)
);
CREATE TABLE IF NOT EXISTS procedure_layout (
    node_id TEXT PRIMARY KEY, -- e.g. "session-setup"
    name TEXT,
    parent_id TEXT,           -- NULL for the root
    depth INTEGER,
    ord INTEGER,              -- position in the layout file
    path TEXT,                -- "Non access stratum procedure > ... > Session setup"
    hints TEXT,               -- extra retrieval terms
    selective INTEGER         -- 1 = marked [selective]: not part of every procedure
);
CREATE TABLE IF NOT EXISTS procedure_map (
    doc_id TEXT NOT NULL,
    version TEXT NOT NULL,
    node_id TEXT NOT NULL,
    clause_prefix TEXT NOT NULL, -- "" = whole spec, else the clause and its sub-clauses
    PRIMARY KEY (doc_id, version, node_id, clause_prefix)
);
CREATE TABLE IF NOT EXISTS meetings (
    meeting_id TEXT PRIMARY KEY, -- "SA2#177", from the TDoc list file name
    tsg TEXT,
    group_name TEXT,             -- WG2 or TSG
    meeting TEXT,                -- "177" as requested in specs.yaml
    folder_url TEXT,
    tdoc_list_url TEXT,
    report_url TEXT,
    tdoc_count INTEGER,
    selected_count INTEGER,
    fetched_at TEXT
);
CREATE TABLE IF NOT EXISTS tdocs (  -- every row of each crawled meeting's TDoc list
    tdoc TEXT PRIMARY KEY,
    meeting_id TEXT,
    title TEXT,
    source TEXT,
    type TEXT,
    for_ TEXT,
    abstract TEXT,
    agenda_item TEXT,
    agenda_description TEXT,
    status TEXT,
    release TEXT,
    spec TEXT,
    spec_version TEXT,
    related_wis TEXT,
    cr TEXT,
    cr_revision TEXT,
    cr_category TEXT,
    revision_of TEXT,
    revised_to TEXT,
    selected INTEGER,             -- 1 = matched the selection in specs.yaml; 2 = discussion paper cited by a selected CR
    url TEXT
);
CREATE INDEX IF NOT EXISTS tdocs_meeting ON tdocs (meeting_id, agenda_item);
CREATE TABLE IF NOT EXISTS meeting_procedure_map (  -- "layers" of a meeting selection
    meeting_id TEXT NOT NULL,
    doc_id TEXT NOT NULL,         -- TDoc number or "<meeting> report"
    node_id TEXT NOT NULL,
    PRIMARY KEY (meeting_id, doc_id, node_id)
);
CREATE TABLE IF NOT EXISTS tdoc_references (  -- TDoc numbers mentioned in an indexed CR
    tdoc TEXT NOT NULL,
    ref TEXT NOT NULL,
    PRIMARY KEY (tdoc, ref)
);
CREATE TABLE IF NOT EXISTS trace_procedure_map (  -- "procedures" of a trace in traces.yaml
    doc_id TEXT NOT NULL,         -- "Trace <file>" or "Log <file>"
    node_id TEXT NOT NULL,
    PRIMARY KEY (doc_id, node_id)
);
CREATE TABLE IF NOT EXISTS ingest_log (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    ts TEXT,
    level TEXT,
    stage TEXT,
    doc_id TEXT,
    message TEXT
);
"""


def now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


class SqliteStore:
    def __init__(self, path: Path):
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        self.conn = sqlite3.connect(str(path))
        self.conn.row_factory = sqlite3.Row
        self.conn.executescript(SCHEMA)
        columns = {r[1] for r in self.conn.execute("PRAGMA table_info(procedure_layout)")}
        for column, sqltype in (("hints", "TEXT"), ("selective", "INTEGER")):
            if column not in columns:  # databases created by an earlier version
                self.conn.execute(f"ALTER TABLE procedure_layout ADD COLUMN {column} {sqltype}")
        if "covers" not in {r[1] for r in self.conn.execute("PRAGMA table_info(spec_registry)")}:
            self.conn.execute("ALTER TABLE spec_registry ADD COLUMN covers TEXT")

    def close(self) -> None:
        self.conn.close()

    # crawl manifest
    def manifest_get(self, url: str) -> sqlite3.Row | None:
        return self.conn.execute("SELECT * FROM manifest WHERE url = ?", (url,)).fetchone()

    def manifest_put(self, url, local_path, sha256, size, http_status, content_type, status) -> None:
        self.conn.execute(
            "INSERT OR REPLACE INTO manifest VALUES (?,?,?,?,?,?,?,?)",
            (url, rel(local_path) if local_path else None, sha256, size, http_status, content_type, status, now()),
        )
        self.conn.commit()

    # spec structure
    def load_structure(self, structure: dict) -> None:
        c = self.conn
        c.execute("DELETE FROM tsg_structure")
        for tsg in structure["tsg_structure"]:
            for wg in tsg.get("wgs") or []:
                c.execute(
                    "INSERT INTO tsg_structure VALUES (?,?,?,?,?)",
                    (tsg["tsg"], tsg.get("name"), wg["wg"], wg.get("name"), wg.get("focus")),
                )
        c.execute("DELETE FROM series_map")
        for series, info in structure["series_map"].items():
            c.execute(
                "INSERT INTO series_map VALUES (?,?,?,?)",
                (series, info.get("stage"), info.get("wg"), info.get("focus")),
            )
        c.execute("DELETE FROM interface_map")
        for row in structure["interface_map"]:
            c.execute(
                "INSERT INTO interface_map VALUES (?,?,?,?,?,?,?,?)",
                (
                    row["interface"], row["service"], row.get("producer"), json.dumps(row.get("consumers") or []),
                    row.get("protocol"), row.get("stage2_spec"), row.get("stage3_spec"), row.get("openapi"),
                ),
            )
        c.commit()

    # procedure layout and spec -> layer map
    def load_procedures(self, layout: Layout | None, mappings: list[tuple[str, str, str, str]]) -> None:
        """Replace the layout and the map. mappings: (doc_id, version, node_id, clause_prefix)."""
        c = self.conn
        with c:
            c.execute("DELETE FROM procedure_layout")
            c.execute("DELETE FROM procedure_map")
            if layout is None:
                return
            c.executemany(
                "INSERT INTO procedure_layout (node_id, name, parent_id, depth, ord, path, hints, selective) "
                "VALUES (?,?,?,?,?,?,?,?)",
                [(n.id, n.name, n.parent, n.depth, n.order, layout.path(n.id), n.hints, int(n.selective))
                 for n in layout],
            )
            c.executemany("INSERT OR IGNORE INTO procedure_map VALUES (?,?,?,?)", mappings)

    def get_layout(self) -> Layout | None:
        rows = self.conn.execute("SELECT * FROM procedure_layout ORDER BY ord").fetchall()
        if not rows:
            return None
        nodes = {r["node_id"]: LayoutNode(r["node_id"], r["name"], r["parent_id"], r["depth"], r["ord"],
                                          hints=r["hints"] or "", selective=bool(r["selective"]))
                 for r in rows}
        for n in nodes.values():
            if n.parent:
                nodes[n.parent].children.append(n.id)
        return Layout(list(nodes.values()))

    def get_procedure_map(self) -> list[sqlite3.Row]:
        """Spec mappings plus meeting-document and trace mappings (whole documents, no version)."""
        return self.conn.execute(
            "SELECT doc_id, version, node_id, clause_prefix FROM procedure_map "
            "UNION ALL SELECT doc_id, '' AS version, node_id, '' AS clause_prefix FROM meeting_procedure_map "
            "UNION ALL SELECT doc_id, '' AS version, node_id, '' AS clause_prefix FROM trace_procedure_map "
            "ORDER BY node_id, doc_id, clause_prefix"
        ).fetchall()

    # meetings
    TDOC_COLUMNS = ("tdoc", "meeting_id", "title", "source", "type", "for_", "abstract", "agenda_item",
                    "agenda_description", "status", "release", "spec", "spec_version", "related_wis", "cr",
                    "cr_revision", "cr_category", "revision_of", "revised_to", "selected", "url")

    def save_meeting(self, meeting_id: str, tsg: str, group: str, meeting: str, folder_url: str,
                     tdoc_list_url: str, report_url: str | None, rows: list[dict], selected: set[str]) -> None:
        """Replace the meeting and its full TDoc list in one transaction."""
        c = self.conn
        with c:
            c.execute("DELETE FROM tdocs WHERE meeting_id = ?", (meeting_id,))
            c.executemany(
                f"INSERT OR REPLACE INTO tdocs VALUES ({','.join('?' * len(self.TDOC_COLUMNS))})",
                [tuple({**r, "meeting_id": meeting_id, "selected": int(r["tdoc"] in selected)}.get(k)
                       for k in self.TDOC_COLUMNS) for r in rows],
            )
            c.execute("INSERT OR REPLACE INTO meetings VALUES (?,?,?,?,?,?,?,?,?,?)",
                      (meeting_id, tsg, group, meeting, folder_url, tdoc_list_url, report_url,
                       len(rows), len(selected), now()))

    def replace_meeting_procedures(self, meeting_id: str, rows: list[tuple[str, str]]) -> None:
        """rows: (doc_id, node_id) for the documents of one meeting."""
        with self.conn:
            self.conn.execute("DELETE FROM meeting_procedure_map WHERE meeting_id = ?", (meeting_id,))
            self.conn.executemany("INSERT OR IGNORE INTO meeting_procedure_map VALUES (?,?,?)",
                                  [(meeting_id, d, n) for d, n in rows])

    def save_tdoc_references(self, tdoc: str, refs: list[str]) -> None:
        with self.conn:
            self.conn.execute("DELETE FROM tdoc_references WHERE tdoc = ?", (tdoc,))
            self.conn.executemany("INSERT OR IGNORE INTO tdoc_references VALUES (?,?)", [(tdoc, r) for r in refs])

    def has_tdoc_references(self, tdoc: str) -> bool:
        return self.conn.execute("SELECT 1 FROM tdoc_references WHERE tdoc = ? LIMIT 1", (tdoc,)).fetchone() is not None

    def cited_discussion_papers(self) -> list[sqlite3.Row]:
        """Discussion papers (in any crawled meeting's TDoc list) cited by a selected CR, one row per citation."""
        return self.conn.execute(
            "SELECT d.*, m.folder_url, r.tdoc AS cited_by, c.meeting_id AS cited_in "
            "FROM tdoc_references r JOIN tdocs c ON c.tdoc = r.tdoc AND c.selected = 1 "
            "JOIN tdocs d ON d.tdoc = r.ref AND lower(d.type) = 'discussion' "
            "JOIN meetings m ON m.meeting_id = d.meeting_id ORDER BY d.meeting_id, d.tdoc"
        ).fetchall()

    def unresolved_tdoc_references(self) -> int:
        """Citations of TDocs that are in no crawled meeting's TDoc list (type unknown)."""
        return self.conn.execute(
            "SELECT COUNT(DISTINCT r.ref) FROM tdoc_references r LEFT JOIN tdocs d ON d.tdoc = r.ref "
            "WHERE d.tdoc IS NULL").fetchone()[0]

    def mark_discussion_paper(self, tdoc: str) -> None:
        with self.conn:
            self.conn.execute("UPDATE tdocs SET selected = 2 WHERE tdoc = ? AND selected = 0", (tdoc,))

    def add_meeting_procedures(self, meeting_id: str, doc_id: str) -> None:
        """Give a document the layers of the meeting selection it was fetched for."""
        with self.conn:
            self.conn.execute(
                "INSERT OR IGNORE INTO meeting_procedure_map SELECT DISTINCT ?, ?, node_id "
                "FROM meeting_procedure_map WHERE meeting_id = ?", (meeting_id, doc_id, meeting_id))

    # traces
    def replace_trace_procedures(self, doc_id: str, node_ids: list[str]) -> None:
        with self.conn:
            self.conn.execute("DELETE FROM trace_procedure_map WHERE doc_id = ?", (doc_id,))
            self.conn.executemany("INSERT OR IGNORE INTO trace_procedure_map VALUES (?,?)",
                                  [(doc_id, n) for n in node_ids])

    def trace_documents(self) -> list[str]:
        return [r[0] for r in self.conn.execute(
            "SELECT doc_id FROM spec_registry WHERE source_type IN ('trace', 'log') ORDER BY doc_id")]

    def delete_document(self, doc_id: str, version: str) -> None:
        """Remove a document from the registry and every table that refers to it."""
        key = (doc_id, version)
        with self.conn:
            self.conn.execute("DELETE FROM spec_registry WHERE doc_id = ? AND version = ?", key)
            self.conn.execute("DELETE FROM doc_references WHERE doc_id = ? AND version = ?", key)
            self.conn.execute("DELETE FROM xref_edges WHERE from_doc = ? AND from_version = ?", key)
            self.conn.execute("DELETE FROM trace_procedure_map WHERE doc_id = ?", (doc_id,))

    def clause_refs(self, doc_id: str, version: str, clause: str) -> list[tuple[str, str]]:
        """(doc_id, clause) of the clauses one clause cites, most-cited first; whole-document references left out."""
        rows = self.conn.execute(
            "SELECT to_doc, to_clause FROM xref_edges WHERE from_doc = ? AND from_version = ? AND from_clause = ?"
            " AND to_clause != '' ORDER BY count DESC", (doc_id, version, clause)).fetchall()
        return [(r["to_doc"], r["to_clause"]) for r in rows]

    def interface_rows(self) -> list[sqlite3.Row]:
        return self.conn.execute("SELECT * FROM interface_map ORDER BY interface, service").fetchall()

    # registry
    def registry_get(self, doc_id: str, version: str) -> sqlite3.Row | None:
        return self.conn.execute(
            "SELECT * FROM spec_registry WHERE doc_id = ? AND version = ?", (doc_id, version)
        ).fetchone()

    def save_document(
        self, meta: DocMeta, references: list[Reference], edges: list[Edge],
        attachments: list[str], section_count: int, chunk_count: int, status: str,
    ) -> None:
        """Replace everything stored for (doc_id, version) in one transaction."""
        c = self.conn
        key = (meta.doc_id, meta.version)
        with c:
            c.execute("DELETE FROM doc_references WHERE doc_id = ? AND version = ?", key)
            c.execute("DELETE FROM xref_edges WHERE from_doc = ? AND from_version = ?", key)
            c.executemany(
                "INSERT INTO doc_references VALUES (?,?,?,?,?,?)",
                [(*key, r.ref_no, r.target_doc, r.kind, r.text) for r in references],
            )
            c.executemany(
                "INSERT INTO xref_edges VALUES (?,?,?,?,?,?,?,?)",
                [(*key, e.from_clause, e.to_doc, e.to_clause, e.kind, e.ref_no, e.count) for e in edges],
            )
            c.execute(
                "INSERT OR REPLACE INTO spec_registry (doc_id, version, source_type, number, version_code, release, "
                "series, stage, wg, title, url, local_path, sha256, attachments, section_count, chunk_count, status, "
                "ingested_at, covers) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                (
                    meta.doc_id, meta.version, meta.source_type, meta.number, meta.version_code, meta.release,
                    meta.series, meta.stage, meta.wg, meta.title, meta.url, rel(meta.local_path) if meta.local_path else "", meta.sha256,
                    json.dumps(attachments), section_count, chunk_count, status, now(), json.dumps(meta.covers),
                ),
            )

    def set_spec_tags(self, doc_id: str, version: str, wg: str, covers: list[str]) -> None:
        """Refresh the WG and "covers" tags from specs.yaml without re-indexing."""
        self.conn.execute("UPDATE spec_registry SET wg = ?, covers = ? WHERE doc_id = ? AND version = ?",
                          (wg, json.dumps(covers), doc_id, version))
        self.conn.commit()

    def set_status(self, doc_id: str, version: str, status: str) -> None:
        self.conn.execute(
            "UPDATE spec_registry SET status = ?, ingested_at = ? WHERE doc_id = ? AND version = ?",
            (status, now(), doc_id, version),
        )
        self.conn.commit()

    def cited_rfcs(self) -> list[tuple[int, int]]:
        """(RFC number, citing count) for RFCs referenced by any registered 3GPP spec, most cited first."""
        rows = self.conn.execute(
            """
            SELECT target, COUNT(*) AS n FROM (
                SELECT target_doc AS target FROM doc_references WHERE kind = 'rfc'
                UNION ALL
                SELECT e.to_doc FROM xref_edges e
                JOIN spec_registry s ON s.doc_id = e.from_doc AND s.version = e.from_version
                WHERE e.kind = 'rfc' AND s.source_type = '3gpp_spec'
            ) GROUP BY target ORDER BY n DESC, target
            """
        ).fetchall()
        return [(int(r["target"].split()[1]), r["n"]) for r in rows]

    def stats(self) -> dict:
        q = lambda sql: self.conn.execute(sql).fetchall()
        return {
            "documents": [dict(r) for r in q(
                "SELECT source_type, status, COUNT(*) AS docs, SUM(chunk_count) AS chunks "
                "FROM spec_registry GROUP BY source_type, status")],
            "xref_edges": q("SELECT COUNT(*) FROM xref_edges")[0][0],
            "references": q("SELECT COUNT(*) FROM doc_references")[0][0],
            "interfaces": q("SELECT COUNT(*) FROM interface_map")[0][0],
            "meetings": q("SELECT COUNT(*) FROM meetings")[0][0],
            "tdocs_listed": q("SELECT COUNT(*) FROM tdocs")[0][0],
            "tdocs_selected": q("SELECT COUNT(*) FROM tdocs WHERE selected = 1")[0][0],
            "discussion_papers": q("SELECT COUNT(*) FROM tdocs WHERE selected = 2")[0][0],
            "errors": q("SELECT COUNT(*) FROM ingest_log WHERE level IN ('ERROR','CRITICAL')")[0][0],
        }


class SqliteLogHandler(logging.Handler):
    """Writes log records to ingest_log. Pass extra={'doc_id': ...} to tag a record with a document."""

    def __init__(self, store: SqliteStore):
        super().__init__(level=logging.INFO)
        self.store = store

    def emit(self, record: logging.LogRecord) -> None:
        try:
            self.store.conn.execute(
                "INSERT INTO ingest_log (ts, level, stage, doc_id, message) VALUES (?,?,?,?,?)",
                (now(), record.levelname, record.name.rsplit(".", 1)[-1], getattr(record, "doc_id", None),
                 record.getMessage()),
            )
            self.store.conn.commit()
        except Exception:
            self.handleError(record)
