"""Check the question set against the corpus: gold clauses exist, and each key fact appears in the gold text.

A fact that does not appear in any gold clause cannot be expected from an answer grounded in those
clauses, so it is reported (fix the fact or add the clause that states it).

    ../.venv/bin/python -m harness.validate
"""

from __future__ import annotations

import argparse
import sys

from .common import clause_matches, fact_present, load_chunks, load_config, load_questions


def validate(cfg: dict) -> list[str]:
    questions = load_questions(cfg["questions"])
    chunks = load_chunks(cfg)
    problems = []
    for q in questions:
        gold_text = []
        for doc, clause in q.gold:
            texts = [c["text"] for c in chunks if c["doc_id"] == doc and clause_matches(c["clause_path"], clause)]
            if not texts:
                problems.append(f"{q.id}: gold clause {doc} §{clause} has no chunks in the corpus")
            gold_text.extend(texts)
        joined = "\n".join(gold_text)
        for fact in q.facts:
            if gold_text and not fact_present(fact, joined):
                problems.append(f"{q.id}: fact {fact} does not appear in the gold clauses")
    answerable = sum(q.answerable for q in questions)
    print(f"{len(questions)} questions ({answerable} answerable, {len(questions) - answerable} unanswerable), "
          f"{len(chunks)} corpus chunks")
    return problems


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="harness.validate", description=__doc__.splitlines()[0])
    parser.add_argument("--config", help="config file (default: bench/config.yaml)")
    args = parser.parse_args(argv)
    problems = validate(load_config(args.config))
    for p in problems:
        print("  -", p)
    print("OK" if not problems else f"{len(problems)} problem(s)")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
