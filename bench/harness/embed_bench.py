"""Embedding model benchmark: retrieval quality and embedding speed on the same chunks.

For each candidate in config.yaml (embedding.candidates):
1. Embed the bench corpus chunks (the main pipeline's parsed chunks of corpus_docs) with the candidate
   model, into its own LanceDB index under work/<name>/ (reused on later runs unless --force).
2. For each answerable question, retrieve with vector search and with hybrid search (vector + full text,
   as in the main pipeline) and find the rank of the first chunk inside a gold clause.
3. Report recall@k, MRR, embedding throughput and query latency.

    ../.venv/bin/python -m harness.embed_bench                     # all candidates
    ../.venv/bin/python -m harness.embed_bench --only qwen3-0.6b-1024 bge-m3
    ../.venv/bin/python -m harness.embed_bench --pull              # pull missing models first
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import shutil
import statistics
import sys
import time
from pathlib import Path

import lancedb
import pyarrow as pa

from .common import (
    BENCH_DIR, Ollama, first_gold_rank, load_chunks, load_config, load_questions, new_results_dir, normalise,
    write_json, write_jsonl,
)
from .report import embed_table

FTS_UNSAFE_RE = re.compile(r"[^\w\s.-]")


def corpus_hash(chunks: list[dict]) -> str:
    sha = hashlib.sha1()
    for c in chunks:
        sha.update(c["chunk_id"].encode())
    return sha.hexdigest()[:16]


def build_index(cand: dict, chunks: list[dict], ollama: Ollama, batch: int, force: bool) -> tuple:
    """Embed the chunks into work/<name>. Returns (table, embed_stats); reuses a matching earlier index."""
    work = BENCH_DIR / "work" / cand["name"]
    meta_path = work / "meta.json"
    key = {"model": cand["model"], "dims": cand.get("dims"), "doc_template": cand.get("doc_template", "{text}"),
           "corpus": corpus_hash(chunks), "chunks": len(chunks)}
    if not force and meta_path.exists():
        meta = json.loads(meta_path.read_text())
        if meta.get("key") == key:
            print(f"  reusing index in bench/{work.relative_to(BENCH_DIR)} (embedded earlier)")
            return lancedb.connect(str(work / "lancedb")).open_table("chunks"), meta["embed_stats"]
    shutil.rmtree(work, ignore_errors=True)
    work.mkdir(parents=True)

    template = cand.get("doc_template", "{text}")
    texts = [template.format(text=c["text"]) for c in chunks]
    vectors: list[list[float]] = []
    started = time.monotonic()
    for i in range(0, len(texts), batch):
        vectors.extend(normalise(v, cand.get("dims")) for v in ollama.embed(cand["model"], texts[i:i + batch]))
        if (i // batch) % 40 == 0:
            done = len(vectors)
            rate = done / max(time.monotonic() - started, 1e-6)
            print(f"  embedded {done}/{len(texts)} ({rate:.1f} chunks/s)", flush=True)
    seconds = time.monotonic() - started
    stats = {"seconds": round(seconds, 1), "chunks_per_s": round(len(texts) / seconds, 2),
             "est_tokens_per_s": round(sum(len(t) for t in texts) / 4 / seconds), "dims": len(vectors[0])}

    schema = pa.schema([
        pa.field("chunk_id", pa.string()), pa.field("vector", pa.list_(pa.float32(), len(vectors[0]))),
        pa.field("text", pa.string()), pa.field("doc_id", pa.string()), pa.field("clause_path", pa.string()),
    ])
    table = lancedb.connect(str(work / "lancedb")).create_table("chunks", schema=schema)
    table.add([{"chunk_id": c["chunk_id"], "vector": v, "text": c["text"], "doc_id": c["doc_id"],
                "clause_path": c["clause_path"]} for c, v in zip(chunks, vectors)])
    table.create_fts_index("text", replace=True)
    meta_path.write_text(json.dumps({"key": key, "embed_stats": stats}, indent=1))
    return table, stats


def evaluate(cand: dict, table, questions, ollama: Ollama, ks: list[int]) -> tuple[dict, list[dict]]:
    depth = max(ks)
    rows, latencies = [], []
    template = cand.get("query_template", "{q}")
    for q in questions:
        if not q.answerable:
            continue
        started = time.monotonic()
        vector = normalise(ollama.embed(cand["model"], [template.format(q=q.question)])[0], cand.get("dims"))
        vec_hits = table.search(vector).limit(depth).select(["doc_id", "clause_path"]).to_list()
        latencies.append(time.monotonic() - started)
        hyb_hits = (table.search(query_type="hybrid").vector(vector).text(FTS_UNSAFE_RE.sub(" ", q.question))
                    .limit(depth).select(["doc_id", "clause_path"]).to_list())
        rows.append({"id": q.id, "vector_rank": first_gold_rank(vec_hits, q.gold),
                     "hybrid_rank": first_gold_rank(hyb_hits, q.gold),
                     "vector_top3": [f"{h['doc_id']} §{h['clause_path']}" for h in vec_hits[:3]],
                     "hybrid_top3": [f"{h['doc_id']} §{h['clause_path']}" for h in hyb_hits[:3]]})
    metrics = {}
    for mode in ("vector", "hybrid"):
        ranks = [r[f"{mode}_rank"] for r in rows]
        for k in ks:
            metrics[f"{mode}_recall@{k}"] = round(sum(1 for x in ranks if x and x <= k) / len(ranks), 3)
        metrics[f"{mode}_mrr"] = round(statistics.mean(1 / x if x else 0 for x in ranks), 3)
    metrics["query_ms"] = round(1000 * statistics.median(latencies), 1)
    return metrics, rows


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="harness.embed_bench", description=__doc__.splitlines()[0])
    parser.add_argument("--config", help="config file (default: bench/config.yaml)")
    parser.add_argument("--only", nargs="+", metavar="NAME", help="run only these candidates")
    parser.add_argument("--pull", action="store_true", help="pull missing models with Ollama")
    parser.add_argument("--force", action="store_true", help="re-embed even if work/<name> matches")
    args = parser.parse_args(argv)

    cfg = load_config(args.config)
    questions = load_questions(cfg["questions"])
    chunks = load_chunks(cfg)
    ecfg = cfg["embedding"]
    ks = sorted(ecfg.get("ks", [1, 5, 8, 30]))
    candidates = [c for c in ecfg["candidates"] if not args.only or c["name"] in args.only]
    if not candidates:
        print("no candidates selected")
        return 1

    out_dir = new_results_dir("embed")
    ollama = Ollama(cfg["ollama_url"])
    results, skipped = [], []
    print(f"{len(chunks)} chunks from {', '.join(cfg['corpus_docs'])}; "
          f"{sum(q.answerable for q in questions)} answerable questions")
    for cand in candidates:
        print(f"== {cand['name']} ({cand['model']}{', ' + str(cand['dims']) + ' dims' if cand.get('dims') else ''})")
        if not ollama.ensure(cand["model"], args.pull):
            skipped.append(cand["name"])
            continue
        table, stats = build_index(cand, chunks, ollama, ecfg.get("batch_size", 32), args.force)
        metrics, rows = evaluate(cand, table, questions, ollama, ks)
        results.append({"name": cand["name"], "model": cand["model"], **stats, **metrics})
        write_jsonl(out_dir / f"{cand['name']}.questions.jsonl", rows)
        print(f"  hybrid recall@8 {metrics['hybrid_recall@8']}, vector recall@8 {metrics['vector_recall@8']}, "
              f"{stats['chunks_per_s']} chunks/s")
    ollama.close()

    write_json(out_dir / "embed.json", {"corpus_docs": cfg["corpus_docs"], "chunks": len(chunks), "ks": ks,
                                        "results": results, "skipped": skipped})
    report = embed_table(results, ks, len(chunks), skipped)
    (out_dir / "report.md").write_text(report)
    print("\n" + report + f"\nResults: bench/{out_dir.relative_to(BENCH_DIR)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
