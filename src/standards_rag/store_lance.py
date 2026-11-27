"""LanceDB store for chunk vectors, text and metadata (hybrid search ready)."""

from __future__ import annotations

import json
import logging
import warnings
from datetime import timedelta
from pathlib import Path

import lancedb
import pyarrow as pa

log = logging.getLogger("standards_rag.lance")

TABLE = "chunks"
INDEX_INFO = "index.json"  # in the LanceDB folder: the embedding model the vectors were made with
# Every write (a delete or an add) creates a table version, and LanceDB keeps them all: each version lists every
# data file, so without cleanup the version files grow quadratically (164 GB after 38,000 TDocs). Compact and drop
# old versions after this many documents written.
OPTIMIZE_EVERY = 500
TARGET_ROWS_PER_FRAGMENT = 100_000  # ~0.5 GB files: later compactions merge new rows without rewriting them all
SCALAR_INDEX_COLUMNS = ("doc_id", "release", "source_type")


def chunk_schema(dim: int) -> pa.Schema:
    return pa.schema([
        pa.field("chunk_id", pa.string()),
        pa.field("vector", pa.list_(pa.float32(), dim)),
        pa.field("text", pa.string()),
        pa.field("source_type", pa.string()),
        pa.field("doc_id", pa.string()),
        pa.field("version", pa.string()),
        pa.field("release", pa.string()),
        pa.field("series", pa.string()),
        pa.field("stage", pa.int32()),
        pa.field("wg", pa.string()),
        pa.field("clause_path", pa.string()),
        pa.field("parent_clause", pa.string()),
        pa.field("title", pa.string()),
        pa.field("chunk_type", pa.string()),
        pa.field("steps", pa.string()),
        pa.field("seq", pa.int32()),
        pa.field("refs", pa.list_(pa.string())),
        pa.field("url", pa.string()),
        pa.field("ingested_at", pa.string()),
    ])


def _quote(value: str) -> str:
    return "'" + value.replace("'", "''") + "'"


def clause_filter(doc_id: str, clause: str = "", version: str | None = None, release: str | None = None) -> str:
    """LanceDB filter for one clause and its sub-clauses ("" = the whole document; no version = any)."""
    cond = f"doc_id = {_quote(doc_id)}"
    if version:
        cond += f" AND version = {_quote(version)}"
    if clause:
        cond += f" AND (clause_path = {_quote(clause)} OR clause_path LIKE {_quote(clause + '.%')})"
    if release:
        cond += f" AND release = {_quote(release)}"
    return cond


def scope_filter(scopes: list[tuple[str, str, str]], release: str | None = None) -> str:
    """LanceDB filter for (doc_id, version, clause_prefix) scopes; "" prefix = the whole document."""
    parts = []
    whole: dict[str, list[str]] = {}  # version -> doc_ids mapped as whole documents (e.g. many TDocs)
    for doc_id, version, prefix in scopes:
        if not prefix:
            whole.setdefault(version, [])
            if doc_id not in whole[version]:
                whole[version].append(doc_id)
            continue
        parts.append(f"({clause_filter(doc_id, prefix, version)})")
    for version, doc_ids in whole.items():
        docs = (f"doc_id = {_quote(doc_ids[0])}" if len(doc_ids) == 1
                else f"doc_id IN ({', '.join(_quote(d) for d in doc_ids)})")
        parts.append(f"({docs} AND version = {_quote(version)})")
    where = " OR ".join(parts) or "false"
    return f"({where}) AND release = {_quote(release)}" if release else where


class ChunkStore:
    def __init__(self, path: Path, dim: int | None, model: str | None = None, optimize_every: int = OPTIMIZE_EVERY):
        """dim: vector size (None opens an existing table as it is). model: the embedding model; recorded on the
        first use and checked afterwards, so one index never mixes vectors from two models (None skips the check).
        optimize_every: documents written between compactions (0 = never; the caller runs optimize())."""
        self.path = Path(path)
        self.optimize_every = optimize_every
        self._written = 0
        self.db = lancedb.connect(str(path))
        try:
            self.table = self.db.open_table(TABLE)
        except Exception:
            if dim is None:
                raise FileNotFoundError(f"no LanceDB table in {path}")
            self.table = self.db.create_table(TABLE, schema=chunk_schema(dim))
        width = self.table.schema.field("vector").type.list_size
        if dim is not None and width != dim:
            raise RuntimeError(
                f"LanceDB table has {width}-dim vectors but the embedder returns {dim}; "
                f"use a new --data-dir or delete {path} to re-index with another model"
            )
        if model:
            self._check_model(Path(path), model)

    def _check_model(self, path: Path, model: str) -> None:
        info_path = path / INDEX_INFO
        info = json.loads(info_path.read_text()) if info_path.exists() else {}
        recorded = info.get("embed_model")
        if recorded is None and self.table.count_rows() > 0:
            raise RuntimeError(f"{path} has vectors from an unrecorded embedding model; delete it to re-index with {model}")
        if recorded is not None and recorded.split(":")[0] != model.split(":")[0]:
            raise RuntimeError(f"{path} was indexed with {recorded}, not {model}; use --embed-model {recorded}, "
                               f"or delete {path} to re-index with {model}")
        if recorded is None:
            info_path.write_text(json.dumps({"embed_model": model}) + "\n")

    def replace_document(self, doc_id: str, version: str, records: list[dict]) -> None:
        """Re-ingesting a document replaces its chunks instead of duplicating them."""
        self.table.delete(f"doc_id = {_quote(doc_id)} AND version = {_quote(version)}")
        if records:
            self.table.add(records)
        self._written += 1
        if self.optimize_every and self._written % self.optimize_every == 0:
            self.optimize()

    def optimize(self) -> None:
        """Merge small data files, delete every version but the latest, and add new rows to existing indexes.
        Only safe while no other process writes to or reads from this table."""
        with warnings.catch_warnings():  # the "cleanup_older_than=0" warning: one writer per table here
            warnings.simplefilter("ignore", UserWarning)
            self.table.optimize(cleanup_older_than=timedelta(0),
                                compaction_options={"target_rows_per_fragment": TARGET_ROWS_PER_FRAGMENT})
        log.info("compacted the LanceDB table: %d rows in %d data files", self.table.count_rows(), self.fragments())

    def fragments(self) -> int:
        return self.table.stats()["fragment_stats"]["num_fragments"]

    def count(self, doc_id: str | None = None) -> int:
        return self.table.count_rows(f"doc_id = {_quote(doc_id)}" if doc_id else None)

    def count_where(self, where: str) -> int:
        return self.table.count_rows(where)

    def build_indexes(self) -> None:
        """Full-text index on text (for exact IE/message names) and scalar indexes for metadata filters."""
        if self.table.count_rows() == 0:
            return
        self.optimize()
        self.table.create_fts_index("text", replace=True)
        for column in SCALAR_INDEX_COLUMNS:
            try:
                self.table.create_scalar_index(column, replace=True)
            except Exception as exc:  # filters still work without the index, just slower
                log.warning("scalar index on %s not created: %s", column, exc)

    def search(self, vector: list[float], limit: int = 5, where: str | None = None) -> list[dict]:
        query = self.table.search(vector).limit(limit)
        if where:
            query = query.where(where, prefilter=True)
        return query.to_list()

    def hybrid_search(self, vector: list[float], text: str, limit: int = 6, where: str | None = None) -> list[dict]:
        """Vector + full-text search merged by reciprocal rank fusion (LanceDB's default reranker)."""
        query = self.table.search(query_type="hybrid").vector(vector).text(text).limit(limit)
        if where:
            query = query.where(where, prefilter=True)
        return query.to_list()
