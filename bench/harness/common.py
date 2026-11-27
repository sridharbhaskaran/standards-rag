"""Shared helpers: configuration, questions, gold matching, chunks of the bench corpus, Ollama, result files."""

from __future__ import annotations

import json
import math
import re
import sqlite3
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path

import httpx
import yaml

BENCH_DIR = Path(__file__).resolve().parent.parent
GOLD_RE = re.compile(r"^((?:TS|TR) \d{2}\.\d{3}(?:-\d+)?)\s*§\s*([\w.]+)$")
TYPES = ("answerable", "unanswerable")


@dataclass
class Question:
    id: str
    question: str
    type: str
    gold: list[tuple[str, str]] = field(default_factory=list)  # (doc_id, clause)
    facts: list[list[str]] = field(default_factory=list)  # each fact: alternative regexes
    note: str = ""

    @property
    def answerable(self) -> bool:
        return self.type == "answerable"


def load_config(path: Path | None = None) -> dict:
    path = Path(path or BENCH_DIR / "config.yaml")
    cfg = yaml.safe_load(path.read_text())
    cfg["data_dir"] = (path.parent / cfg.get("data_dir", "../data")).resolve()
    cfg["questions"] = (path.parent / cfg.get("questions", "questions/questions.yaml")).resolve()
    return cfg


def load_questions(path: Path) -> list[Question]:
    out, seen = [], set()
    for i, raw in enumerate(yaml.safe_load(Path(path).read_text()) or [], 1):
        qid = str(raw.get("id") or "")
        where = f"{path.name} entry {i} ({qid or 'no id'})"
        if not qid or qid in seen:
            raise ValueError(f"{where}: missing or duplicate id")
        seen.add(qid)
        qtype = raw.get("type")
        if qtype not in TYPES:
            raise ValueError(f"{where}: type must be one of {TYPES}")
        gold = []
        for g in raw.get("gold") or []:
            m = GOLD_RE.match(str(g).strip())
            if not m:
                raise ValueError(f"{where}: gold {g!r} must look like 'TS 23.502 §4.3.2.2.1'")
            gold.append((m.group(1), m.group(2)))
        facts = [[str(a) for a in (f if isinstance(f, list) else [f])] for f in raw.get("facts") or []]
        for fact in facts:
            for alt in fact:
                re.compile(alt)
        if qtype == "answerable" and not gold:
            raise ValueError(f"{where}: an answerable question needs gold clauses")
        out.append(Question(qid, str(raw["question"]).strip(), qtype, gold, facts, str(raw.get("note") or "")))
    return out


def clause_matches(clause_path: str, clause: str) -> bool:
    return clause_path == clause or clause_path.startswith(clause + ".")


def hit_matches(hit: dict, gold: list[tuple[str, str]]) -> bool:
    return any(hit["doc_id"] == doc and clause_matches(hit["clause_path"], clause) for doc, clause in gold)


def first_gold_rank(hits: list[dict], gold: list[tuple[str, str]]) -> int | None:
    """1-based rank of the first retrieved chunk that lies in a gold clause, or None."""
    for rank, hit in enumerate(hits, 1):
        if hit_matches(hit, gold):
            return rank
    return None


def fact_present(fact: list[str], text: str) -> bool:
    return any(re.search(alt, text, re.I | re.S) for alt in fact)


def corpus_files(cfg: dict) -> list[tuple[str, str, Path]]:
    """(doc_id, version, parsed JSONL path) for the corpus docs, as indexed by the main pipeline."""
    db = sqlite3.connect(f"file:{cfg['data_dir'] / 'rag.sqlite'}?mode=ro", uri=True)
    out = []
    for doc_id in cfg["corpus_docs"]:
        row = db.execute("SELECT version FROM spec_registry WHERE doc_id = ? AND status = 'indexed' "
                         "ORDER BY ingested_at DESC LIMIT 1", (doc_id,)).fetchone()
        if not row:
            raise SystemExit(f"{doc_id} is not indexed in {cfg['data_dir']}; run the main ingest first")
        name = re.sub(r"[^\w.#-]", "_", doc_id) + (f"_v{row[0]}" if row[0] else "")
        out.append((doc_id, row[0], cfg["data_dir"] / "parsed" / f"{name}.jsonl"))
    db.close()
    return out


def load_chunks(cfg: dict) -> list[dict]:
    chunks = []
    for _, _, path in corpus_files(cfg):
        with path.open() as fh:
            chunks.extend(json.loads(line) for line in fh)
    return chunks


def normalise(vector: list[float], dims: int | None = None) -> list[float]:
    """Truncate to dims (Matryoshka models) and scale to unit length."""
    v = vector[:dims] if dims else vector
    norm = math.sqrt(sum(x * x for x in v)) or 1.0
    return [x / norm for x in v]


class Ollama:
    def __init__(self, url: str, timeout: float = 900.0):
        self.client = httpx.Client(base_url=url.rstrip("/"), timeout=timeout)

    def close(self) -> None:
        self.client.close()

    def models(self) -> set[str]:
        names = set()
        for m in self.client.get("/api/tags").json().get("models", []):
            names.add(m["name"])
            if m["name"].endswith(":latest"):
                names.add(m["name"].rsplit(":", 1)[0])
        return names

    def ensure(self, model: str, pull: bool) -> bool:
        """True if the model is available (pulling it first when pull is set)."""
        if model in self.models():
            return True
        if not pull:
            print(f"  model {model!r} is not in Ollama; run: ollama pull {model}  (or pass --pull)")
            return False
        print(f"  pulling {model} ...", flush=True)
        resp = self.client.post("/api/pull", json={"model": model, "stream": False}, timeout=None)
        if resp.status_code != 200:
            print(f"  pull failed: HTTP {resp.status_code} {resp.text[:200]}")
            return False
        return model in self.models()

    def embed(self, model: str, texts: list[str]) -> list[list[float]]:
        resp = self.client.post("/api/embed", json={"model": model, "input": texts, "truncate": True})
        resp.raise_for_status()
        return resp.json()["embeddings"]

    def chat(self, model: str, messages: list[dict], options: dict, think: bool | None = None) -> dict:
        body = {"model": model, "messages": messages, "options": options, "stream": False}
        if think is not None:
            body["think"] = think
        resp = self.client.post("/api/chat", json=body)
        resp.raise_for_status()
        return resp.json()


def new_results_dir(benchmark: str) -> Path:
    path = BENCH_DIR / "results" / f"{datetime.now().strftime('%Y%m%d-%H%M%S')}-{benchmark}"
    path.mkdir(parents=True, exist_ok=True)
    return path


def write_json(path: Path, obj) -> None:
    path.write_text(json.dumps(obj, indent=1, default=str))


def write_jsonl(path: Path, rows: list[dict]) -> None:
    with path.open("w") as fh:
        for row in rows:
            fh.write(json.dumps(row, default=str) + "\n")
