"""Reranker benchmark: does re-ordering the retrieved chunks put the gold clause higher, and do answers improve?

1. Retrieve the top `depth` chunks per question once (main index, bench corpus, hybrid search with the
   production embedding model, as in llm_bench). Every reranker re-orders the same candidates.
2. For each candidate in config.yaml (rerank.candidates; "none" keeps the hybrid order): rank of the first
   chunk inside a gold clause, recall@k, MRR, and scoring time.
3. With --answers: the LLM named in rerank.llm answers every question from each reranker's top k chunks,
   scored as in llm_bench (key facts, refusals, invented names, citations).

    ../.venv/bin/python -m harness.rerank_bench
    ../.venv/bin/python -m harness.rerank_bench --answers
    ../.venv/bin/python -m harness.rerank_bench --only none qwen3-reranker-0.6b --answers
"""

from __future__ import annotations

import argparse
import gc
import statistics
import sys

from .common import (
    BENCH_DIR, Ollama, first_gold_rank, load_config, load_questions, new_results_dir, write_json, write_jsonl,
)
from .llm_bench import retrieve_sources, run_candidate, summarise
from .report import rerank_table


def evaluate(order: dict[str, list[dict]], questions, ks: list[int]) -> tuple[dict, list[dict]]:
    rows = []
    for q in questions:
        if not q.answerable:
            continue
        hits = order[q.id]
        rows.append({"id": q.id, "rank": first_gold_rank(hits, q.gold),
                     "top3": [f"{h['doc_id']} §{h['clause_path']}" for h in hits[:3]]})
    ranks = [r["rank"] for r in rows]
    metrics = {f"recall@{k}": round(sum(1 for x in ranks if x and x <= k) / len(ranks), 3) for k in ks}
    metrics["mrr"] = round(statistics.mean(1 / x if x else 0 for x in ranks), 3)
    return metrics, rows


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="harness.rerank_bench", description=__doc__.splitlines()[0])
    parser.add_argument("--config", help="config file (default: bench/config.yaml)")
    parser.add_argument("--only", nargs="+", metavar="NAME", help="run only these candidates")
    parser.add_argument("--answers", action="store_true", help="also answer the questions with rerank.llm")
    args = parser.parse_args(argv)

    cfg = load_config(args.config)
    rcfg = cfg["rerank"]
    depth, k = rcfg.get("depth", 30), rcfg.get("k", cfg["llm"]["retrieval"].get("k", 6))
    ks = sorted({1, 3, k, 10, depth})
    questions = load_questions(cfg["questions"])
    candidates = [c for c in rcfg["candidates"] if not args.only or c["name"] in args.only]
    llm = next((c for c in cfg["llm"]["candidates"] if c["name"] == rcfg.get("llm")), None)
    if args.answers and llm is None:
        print(f"rerank.llm {rcfg.get('llm')!r} is not a name in llm.candidates")
        return 1

    out_dir = new_results_dir("rerank")
    ollama = Ollama(cfg["ollama_url"])
    print(f"retrieving the top {depth} chunks for {len(questions)} questions (same candidates for every reranker)")
    deep = {**cfg, "llm": {**cfg["llm"], "retrieval": {**cfg["llm"]["retrieval"], "k": depth}}}
    candidates_hits = retrieve_sources(deep, questions, ollama)
    write_json(out_dir / "candidates.json", candidates_hits)

    results = []
    for cand in candidates:
        print(f"== {cand['name']}{' (' + cand['model'] + ')' if cand.get('model') else ''}")
        if cand.get("model"):
            from standards_rag.rerank import Reranker
            reranker = Reranker(cand["model"], **cand.get("options", {}))
            reranker.score("warm up", ["warm up"])
            reranker.seconds = 0.0
            order = {qid: reranker.rerank(q_text, [dict(h) for h in hits], len(hits))
                     for qid, q_text, hits in ((q.id, q.question, candidates_hits[q.id]) for q in questions)}
            ms = round(1000 * reranker.seconds / len(questions))
            del reranker
            gc.collect()
        else:
            order, ms = candidates_hits, None
        metrics, rows = evaluate(order, questions, ks)
        summary = {"name": cand["name"], "model": cand.get("model"), **metrics, "ms_per_question": ms}
        print(f"  R@1 {metrics['recall@1']}, R@{k} {metrics[f'recall@{k}']}, MRR {metrics['mrr']}"
              + (f", {ms} ms per question" if ms else ""), flush=True)
        write_jsonl(out_dir / f"{cand['name']}.questions.jsonl", rows)
        if args.answers:
            sources = {qid: [{c: h.get(c) for c in h if not c.startswith("_")} for h in hits[:k]]
                       for qid, hits in order.items()}
            write_json(out_dir / f"{cand['name']}.sources.json", sources)
            answers = run_candidate(llm, cfg, questions, sources, ollama)
            write_jsonl(out_dir / f"{cand['name']}.answers.jsonl", answers)
            summary["answers"] = summarise(answers)
        results.append(summary)
    ollama.close()

    write_json(out_dir / "rerank.json", {"depth": depth, "k": k, "ks": ks, "llm": llm["name"] if args.answers else None,
                                         "questions": len(questions), "results": results})
    report = rerank_table(results, ks, depth, llm["name"] if args.answers else None)
    (out_dir / "report.md").write_text(report)
    print("\n" + report + f"\nResults: bench/{out_dir.relative_to(BENCH_DIR)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
