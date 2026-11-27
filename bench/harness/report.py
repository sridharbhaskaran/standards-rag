"""Markdown comparison tables, and a combined report of several result folders.

    ../.venv/bin/python -m harness.report results/<embed run> results/<llm run> > comparison.md
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

FULL_CORPUS_CHUNKS = 2_500_000  # rough size of the full knowledge base, for the time projection


def _fmt(value, pct: bool = False) -> str:
    if value is None:
        return "–"
    if pct:
        return f"{100 * value:.0f}%"
    return f"{value}"


def embed_table(results: list[dict], ks: list[int], chunks: int, skipped: list[str]) -> str:
    lines = [f"## Embedding models ({chunks} chunks)", "",
             "| Model | Dims | " + " | ".join(f"Hybrid R@{k}" for k in ks) + " | Hybrid MRR | Vector R@8 | "
             "Vector MRR | Chunks/s | Query ms | Full corpus (est.) |",
             "|---|---|" + "---|" * len(ks) + "---|---|---|---|---|---|"]
    for r in results:
        hours = FULL_CORPUS_CHUNKS / r["chunks_per_s"] / 3600 if r.get("chunks_per_s") else None
        lines.append(
            f"| {r['name']} | {r.get('dims')} | "
            + " | ".join(_fmt(r.get(f"hybrid_recall@{k}"), True) for k in ks)
            + f" | {r.get('hybrid_mrr')} | {_fmt(r.get('vector_recall@8'), True)} | {r.get('vector_mrr')} | "
              f"{r.get('chunks_per_s')} | {r.get('query_ms')} | {f'{hours:.0f} h' if hours else '–'} |")
    lines += ["", "R@k: share of answerable questions with a chunk from a gold clause in the top k. "
                  "MRR: mean reciprocal rank of the first such chunk (top 30). Hybrid = vector + full text, "
                  f"as in the main pipeline. Full corpus: embedding time for ~{FULL_CORPUS_CHUNKS:,} chunks "
                  "at the measured speed."]
    if skipped:
        lines += ["", f"Skipped (model not available in Ollama): {', '.join(skipped)}"]
    return "\n".join(lines) + "\n"


def llm_table(results: list[dict], skipped: list[str]) -> str:
    lines = ["## LLMs", "",
             "| Model | Key facts | Fully correct | False refusals | Correct refusals | Answers with invented names | "
             "Answer + \"not found\" | Cited | Valid citations | Latency s (median) | Gen tok/s |",
             "|---|---|---|---|---|---|---|---|---|---|---|"]
    for r in results:
        lines.append(
            f"| {r['name']} | {_fmt(r['fact_recall'], True)} | {_fmt(r['fully_correct'], True)} | "
            f"{_fmt(r['false_refusal'], True)} | {_fmt(r['correct_refusal'], True)} | "
            f"{_fmt(r['invented_names_rate'], True)} | {_fmt(r.get('appended_not_found'), True)} | "
            f"{_fmt(r['cited_rate'], True)} | "
            f"{_fmt(r['citation_validity'], True)} | {r['latency_s']} | {r['gen_tok_s']} |")
    lines += ["", "Key facts: share of expected facts present (answerable questions). Fully correct: all facts "
                  "present. False refusals: answerable questions answered \"not found\". Correct refusals: "
                  "unanswerable questions answered \"not found\" (an answer that is only the refusal sentence). "
                  "Answer + \"not found\": answers with content that also say \"not found\" (usually for part "
                  "of the question). Invented names: answers naming a message, "
                  "service operation, spec or clause that is not in the sources (same check as `explain`). "
                  "Cited: answers with at least one [n]. Valid citations: [n] that point to an existing source."]
    explains = [r for r in results if r.get("explain")]
    if explains:
        lines += ["", "### explain run", "",
                  "| Model | Seconds | Explained | Not found / not applicable | Lines removed by the name check |",
                  "|---|---|---|---|---|"]
        for r in explains:
            e = r["explain"]
            lines.append(f"| {r['name']} | {e['seconds']} | {e['explained']} | {e['not_found_or_not_applicable']} | "
                         f"{e['removed_lines']} |")
    if skipped:
        lines += ["", f"Skipped (model not available in Ollama): {', '.join(skipped)}"]
    return "\n".join(lines) + "\n"


def rerank_table(results: list[dict], ks: list[int], depth: int, llm: str | None) -> str:
    lines = [f"## Rerankers (top {depth} hybrid results re-ordered)", "",
             "| Reranker | " + " | ".join(f"R@{k}" for k in ks) + f" | MRR | ms per question |",
             "|---|" + "---|" * len(ks) + "---|---|"]
    for r in results:
        lines.append(f"| {r['name']} | " + " | ".join(_fmt(r.get(f"recall@{k}"), True) for k in ks)
                     + f" | {r['mrr']} | {_fmt(r.get('ms_per_question'))} |")
    lines += ["", f"R@k: share of answerable questions with a chunk from a gold clause in the top k after "
                  f"reranking; R@{depth} is the same for every reranker (it only re-orders). MRR: mean reciprocal "
                  "rank of the first gold chunk. \"none\" is the hybrid search order (reciprocal rank fusion)."]
    answered = [r for r in results if r.get("answers")]
    if answered:
        lines += ["", f"### Answers with the top sources of each reranker ({llm})", "",
                  "| Reranker | Key facts | Fully correct | False refusals | Correct refusals | Invented names | "
                  "Valid citations | Latency s (median) |",
                  "|---|---|---|---|---|---|---|---|"]
        for r in answered:
            a = r["answers"]
            lines.append(f"| {r['name']} | {_fmt(a['fact_recall'], True)} | {_fmt(a['fully_correct'], True)} | "
                         f"{_fmt(a['false_refusal'], True)} | {_fmt(a['correct_refusal'], True)} | "
                         f"{_fmt(a['invented_names_rate'], True)} | {_fmt(a['citation_validity'], True)} | "
                         f"{a['latency_s']} |")
    return "\n".join(lines) + "\n"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="harness.report", description="Combine result folders into one report")
    parser.add_argument("dirs", nargs="+", type=Path, help="result folders (results/<timestamp>-embed|llm|rerank)")
    args = parser.parse_args(argv)
    parts = ["# Model comparison", ""]
    for d in args.dirs:
        if (d / "embed.json").exists():
            data = json.loads((d / "embed.json").read_text())
            parts.append(embed_table(data["results"], data["ks"], data["chunks"], data.get("skipped", [])))
        if (d / "llm.json").exists():
            data = json.loads((d / "llm.json").read_text())
            parts.append(llm_table(data["results"], data.get("skipped", [])))
        if (d / "rerank.json").exists():
            data = json.loads((d / "rerank.json").read_text())
            parts.append(rerank_table(data["results"], data["ks"], data["depth"], data.get("llm")))
    print("\n".join(parts))
    return 0


if __name__ == "__main__":
    sys.exit(main())
