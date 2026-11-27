"""LLM benchmark: answer quality, grounding and speed with identical sources for every model.

1. Retrieve sources once per question from the main index (data/lancedb), limited to the bench corpus,
   with the production embedding model and hybrid search. Every LLM sees exactly the same sources.
2. Ask each candidate LLM (config.yaml llm.candidates) through Ollama, with the Q&A prompt in prompts.py.
3. Score each answer: key facts present, refusal when (and only when) the question is unanswerable,
   invented names (the same check as `standards-rag explain`), citations, latency and tokens/s.
4. Optionally (--explain "<procedure>") run the procedure explainer with each model as well.

    ../.venv/bin/python -m harness.llm_bench
    ../.venv/bin/python -m harness.llm_bench --only qwen2.5-7b --explain "UE requested PDU session establishment"
"""

from __future__ import annotations

import argparse
import json
import re
import statistics
import sys
import time

from pathlib import Path

import lancedb

from standards_rag.explain import format_sources, unsupported_terms

from .common import (
    BENCH_DIR, Ollama, fact_present, load_config, load_questions, new_results_dir, write_json, write_jsonl,
)
from .prompts import SYSTEM, USER
from .report import llm_table

FTS_UNSAFE_RE = re.compile(r"[^\w\s.-]")
REFUSAL_RE = re.compile(r"not found in the indexed documents", re.I)
CITATION_RE = re.compile(r"\[\s*(\d+(?:\s*[,–-]\s*\d+)*)\s*\]")
HIT_COLUMNS = ["doc_id", "version", "release", "stage", "clause_path", "title", "steps", "text"]


def retrieve_sources(cfg: dict, questions, ollama: Ollama) -> dict[str, list[dict]]:
    rcfg = cfg["llm"]["retrieval"]
    table = lancedb.connect(str(cfg["data_dir"] / "lancedb")).open_table("chunks")
    where = "doc_id IN (" + ", ".join("'" + d.replace("'", "''") + "'" for d in cfg["corpus_docs"]) + ")"
    out = {}
    for q in questions:
        vector = ollama.embed(rcfg["embed_model"], [rcfg["query_template"].format(q=q.question)])[0]
        hits = (table.search(query_type="hybrid").vector(vector).text(FTS_UNSAFE_RE.sub(" ", q.question))
                .where(where, prefilter=True).limit(rcfg.get("k", 6)).select(HIT_COLUMNS).to_list())
        out[q.id] = [{k: h.get(k) for k in HIT_COLUMNS} for h in hits]
    return out


def cited_numbers(answer: str) -> list[int]:
    numbers = []
    for group in CITATION_RE.findall(answer):
        for a, b in re.findall(r"(\d+)(?:\s*[–-]\s*(\d+))?", group):
            numbers.extend(range(int(a), int(b or a) + 1))
    return numbers


def is_refusal(answer: str) -> tuple[bool, bool]:
    """(refused, appended): a refusal is an answer that is (almost) only the refusal sentence; an answer
    with content plus the sentence (often for an unanswered part of the question) is "appended"."""
    if not REFUSAL_RE.search(answer):
        return False, False
    rest = REFUSAL_RE.sub("", answer)
    refused = len(re.findall(r"[A-Za-z0-9]+", rest)) < 10
    return refused, not refused


def score_answer(q, answer: str, sources: list[dict]) -> dict:
    refused, appended = is_refusal(answer)
    cites = cited_numbers(answer)
    valid = [n for n in cites if 1 <= n <= len(sources)]
    invented = [] if refused else unsupported_terms(answer, format_sources(sources))
    row = {"refused": refused, "appended_not_found": appended, "citations": len(cites),
           "valid_citations": len(valid), "invented_names": invented}
    if q.answerable:
        present = [fact_present(f, answer) for f in q.facts]
        row["facts_present"] = sum(present)
        row["facts_total"] = len(present)
        row["missing_facts"] = [f[0] for f, ok in zip(q.facts, present) if not ok]
    return row


def summarise(rows: list[dict]) -> dict:
    ans = [r for r in rows if r["type"] == "answerable"]
    una = [r for r in rows if r["type"] == "unanswerable"]
    answered = [r for r in rows if not r["refused"]]
    total_cites = sum(r["citations"] for r in rows)
    mean = lambda xs: round(statistics.mean(xs), 3) if xs else None
    median = lambda xs: round(statistics.median(xs), 1) if xs else None
    return {
        "fact_recall": mean([r["facts_present"] / r["facts_total"] for r in ans if r["facts_total"]]),
        "fully_correct": mean([float(r["facts_present"] == r["facts_total"]) for r in ans]),
        "false_refusal": mean([float(r["refused"]) for r in ans]),
        "correct_refusal": mean([float(r["refused"]) for r in una]),
        "invented_names_rate": mean([float(bool(r["invented_names"])) for r in answered]),
        "appended_not_found": mean([float(r.get("appended_not_found", False)) for r in answered]),
        "cited_rate": mean([float(r["citations"] > 0) for r in answered]),
        "citation_validity": round(sum(r["valid_citations"] for r in rows) / total_cites, 3) if total_cites else None,
        "latency_s": median([r["seconds"] for r in rows]),
        "gen_tok_s": median([r["gen_tok_s"] for r in rows if r["gen_tok_s"]]),
        "prompt_tok_s": median([r["prompt_tok_s"] for r in rows if r["prompt_tok_s"]]),
    }


def run_candidate(cand: dict, cfg: dict, questions, sources: dict, ollama: Ollama) -> list[dict]:
    options = {**cfg["llm"].get("options", {}), **cand.get("options", {})}
    think = cand.get("think")
    ollama.chat(cand["model"], [{"role": "user", "content": "Reply with OK."}], options, think)  # load the model
    rows = []
    for i, q in enumerate(questions, 1):
        hits = sources[q.id]
        messages = [{"role": "system", "content": SYSTEM},
                    {"role": "user", "content": USER.format(question=q.question, sources=format_sources(hits))}]
        started = time.monotonic()
        resp = ollama.chat(cand["model"], messages, options, think)
        seconds = time.monotonic() - started
        answer = resp.get("message", {}).get("content", "").strip()
        rate = lambda n, ns: round(n / (ns / 1e9), 1) if n and ns else None
        row = {"id": q.id, "type": q.type, "seconds": round(seconds, 2),
               "gen_tok_s": rate(resp.get("eval_count"), resp.get("eval_duration")),
               "prompt_tok_s": rate(resp.get("prompt_eval_count"), resp.get("prompt_eval_duration")),
               "prompt_tokens": resp.get("prompt_eval_count"), "answer_tokens": resp.get("eval_count"),
               **score_answer(q, answer, hits), "answer": answer}
        rows.append(row)
        print(f"  [{i}/{len(questions)}] {q.id} {seconds:.1f}s"
              + (f" facts {row['facts_present']}/{row['facts_total']}" if q.answerable else "")
              + (" refused" if row["refused"] else "")
              + (f" invented {row['invented_names']}" if row["invented_names"] else ""), flush=True)
    return rows


def run_explain(cand: dict, cfg: dict, procedure: str, layer: str | None, out_dir) -> dict:
    """The procedure explainer with this model (reads data/rag.sqlite and data/lancedb)."""
    from standards_rag.embed import OllamaEmbedder
    from standards_rag.explain import (
        EXPLAINED, ProcedureExplainer, make_applicability_chain, make_judge_chain, make_section_chain,
    )
    from standards_rag.store_lance import ChunkStore
    from standards_rag.store_sqlite import SqliteStore

    url, model, ctx = cfg["ollama_url"], cand["model"], cfg["llm"].get("options", {}).get("num_ctx", 8192)
    sqlite = SqliteStore(cfg["data_dir"] / "rag.sqlite")
    embedder = OllamaEmbedder(url, cfg["llm"]["retrieval"]["embed_model"])
    try:
        store = ChunkStore(cfg["data_dir"] / "lancedb", embedder.dimension())
        explainer = ProcedureExplainer(sqlite, store, embedder, make_section_chain(url, model, ctx),
                                       judge=make_judge_chain(url, model, ctx),
                                       applicability=make_applicability_chain(url, model, ctx), model=model)
        started = time.monotonic()
        result = explainer.explain(procedure, layer=layer)
        seconds = round(time.monotonic() - started)
        (out_dir / f"{cand['name']}.explain.md").write_text(result.to_markdown())
    finally:
        embedder.close()
        sqlite.close()
    sections = list(result.sections.values())
    return {"procedure": procedure, "seconds": seconds,
            "explained": sum(s.status == EXPLAINED for s in sections),
            "not_found_or_not_applicable": sum(s.status != EXPLAINED for s in sections),
            "removed_lines": sum(s.removed_lines for s in sections)}


def rescore(cfg: dict, run_dir: Path) -> int:
    """Apply the current scoring rules to the answers saved in run_dir; rewrites llm.json and report.md."""
    questions = {q.id: q for q in load_questions(cfg["questions"])}
    sources = json.loads((run_dir / "sources.json").read_text())
    old = json.loads((run_dir / "llm.json").read_text())
    results = []
    for res in old["results"]:
        path = run_dir / f"{res['name']}.answers.jsonl"
        rows = [json.loads(line) for line in path.read_text().splitlines()]
        for row in rows:
            row.update(score_answer(questions[row["id"]], row["answer"], sources[row["id"]]))
        write_jsonl(path, rows)
        results.append({**{k: res[k] for k in ("name", "model")}, **summarise(rows),
                        **({"explain": res["explain"]} if res.get("explain") else {})})
    write_json(run_dir / "llm.json", {**old, "results": results})
    report = llm_table(results, old.get("skipped", []))
    (run_dir / "report.md").write_text(report)
    print(report + f"\nRe-scored: {run_dir}")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="harness.llm_bench", description=__doc__.splitlines()[0])
    parser.add_argument("--config", help="config file (default: bench/config.yaml)")
    parser.add_argument("--only", nargs="+", metavar="NAME", help="run only these candidates")
    parser.add_argument("--pull", action="store_true", help="pull missing models with Ollama")
    parser.add_argument("--questions", nargs="+", metavar="ID", help="run only these question ids")
    parser.add_argument("--explain", metavar="PROCEDURE", help="also run `explain` for this procedure per model")
    parser.add_argument("--layer", help="with --explain: only this layer (faster)")
    parser.add_argument("--rescore", type=Path, metavar="RESULTS_DIR",
                        help="re-score the saved answers of an earlier run (no model calls)")
    args = parser.parse_args(argv)

    cfg = load_config(args.config)
    if args.rescore:
        return rescore(cfg, args.rescore)
    questions = [q for q in load_questions(cfg["questions"]) if not args.questions or q.id in args.questions]
    candidates = [c for c in cfg["llm"]["candidates"] if not args.only or c["name"] in args.only]
    out_dir = new_results_dir("llm")
    ollama = Ollama(cfg["ollama_url"])

    if not ollama.ensure(cfg["llm"]["retrieval"]["embed_model"], args.pull):
        return 1
    print(f"retrieving sources for {len(questions)} questions (same sources for every model)")
    sources = retrieve_sources(cfg, questions, ollama)
    write_json(out_dir / "sources.json", sources)

    results, skipped = [], []
    for cand in candidates:
        print(f"== {cand['name']} ({cand['model']})")
        if not ollama.ensure(cand["model"], args.pull):
            skipped.append(cand["name"])
            continue
        rows = run_candidate(cand, cfg, questions, sources, ollama)
        write_jsonl(out_dir / f"{cand['name']}.answers.jsonl", rows)
        summary = {"name": cand["name"], "model": cand["model"], **summarise(rows)}
        if args.explain:
            print(f"  explain: {args.explain}")
            summary["explain"] = run_explain(cand, cfg, args.explain, args.layer, out_dir)
        results.append(summary)
    ollama.close()

    write_json(out_dir / "llm.json", {"questions": len(questions), "results": results, "skipped": skipped})
    report = llm_table(results, skipped)
    (out_dir / "report.md").write_text(report)
    print("\n" + report + f"\nResults: bench/{out_dir.relative_to(BENCH_DIR)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
