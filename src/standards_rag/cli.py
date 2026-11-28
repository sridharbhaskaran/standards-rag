"""Command line: ingest, ingest-traces, stats, compact, search, explain."""

from __future__ import annotations

import argparse
import json
import logging
import os
import subprocess
import sys
import time
from pathlib import Path

STARTED = time.monotonic()  # run time for search and explain is counted from program start, imports included

from .config import load_spec_list, load_structure
from .embed import DEFAULT_DIMENSIONS, DEFAULT_MODEL, OllamaEmbedder
from .explain import DEFAULT_LLM_MODEL
from .rerank import DEFAULT_CANDIDATES, DEFAULT_RERANKER
from .paths import PROJECT_ROOT
from .pipeline import Options, Pipeline
from .store_lance import ChunkStore
from .store_sqlite import SqliteStore
from .traces import TraceIngest, load_traces
from .usage import Usage


def _common(p: argparse.ArgumentParser) -> None:
    p.add_argument("--data-dir", type=Path, default=PROJECT_ROOT / "data",
                   help="where raw files, SQLite and LanceDB live (default: data/ in the standards-rag directory)")
    p.add_argument("--ollama-url", default=os.environ.get("OLLAMA_URL", "http://localhost:11434"))
    p.add_argument("--embed-model", default=os.environ.get("EMBED_MODEL", DEFAULT_MODEL),
                   help=f"Ollama embedding model (default {DEFAULT_MODEL}); changing it needs a new data dir")
    p.add_argument("--embed-dim", type=int, default=int(os.environ.get("EMBED_DIM", DEFAULT_DIMENSIONS)),
                   help=f"embedding vector size of the index (default {DEFAULT_DIMENSIONS}); changing it needs a new data dir")


def cmd_ingest(args) -> int:
    pipeline = Pipeline(
        load_spec_list(args.specs),
        load_structure(args.structure),
        Options(
            data_dir=args.data_dir, ollama_url=args.ollama_url, embed_model=args.embed_model, embed_dim=args.embed_dim,
            batch_size=args.batch_size, max_tokens=args.max_tokens, min_tokens=args.min_tokens,
            embed=not args.no_embed, rfcs=not args.skip_rfcs, meetings=not args.skip_meetings, force=args.force,
        ),
    )
    try:
        pipeline.run()
        print(json.dumps(pipeline.sqlite.stats(), indent=2))
    finally:
        pipeline.close()
    if pipeline.failures:
        print(f"\n{len(pipeline.failures)} document(s) failed:", file=sys.stderr)
        for f in pipeline.failures:
            print(f"  - {f}", file=sys.stderr)
        return 1
    return 0


def cmd_ingest_traces(args) -> int:
    run = TraceIngest(
        load_traces(args.traces),
        Options(
            data_dir=args.data_dir, ollama_url=args.ollama_url, embed_model=args.embed_model, embed_dim=args.embed_dim,
            batch_size=args.batch_size, max_tokens=args.max_tokens, min_tokens=args.min_tokens,
            embed=not args.no_embed, force=args.force,
        ),
        prune=args.prune,
    )
    try:
        run.run()
        print(f"indexed {len(run.indexed)}, unchanged {len(run.skipped)}")
        for doc_id in run.indexed:
            print(f"  + {doc_id}")
    finally:
        run.close()
    if run.failures:
        print(f"\n{len(run.failures)} trace(s) failed:", file=sys.stderr)
        for f in run.failures:
            print(f"  - {f}", file=sys.stderr)
        return 1
    return 0


def _du(path: Path) -> str:
    return f"{sum(f.stat().st_size for f in path.rglob('*') if f.is_file()) / 1e9:.1f} GB"


def cmd_compact(args) -> int:
    """Merge small LanceDB files and delete old table versions (ingest also does this every 500 documents)."""
    running = subprocess.run(["pgrep", "-f", "standards-rag (ingest|ingest-traces|search|explain)"],
                             capture_output=True, text=True).stdout.split()
    if running:
        print(f"another standards-rag process is using the index (pid {', '.join(running)}): stop it first",
              file=sys.stderr)
        return 1
    path = args.data_dir / "lancedb"
    before = _du(path)
    store = ChunkStore(path, None, optimize_every=0)
    store.optimize()
    print(f"{path}: {before} -> {_du(path)}, {store.count()} chunks")
    return 0


def cmd_stats(args) -> int:
    store = SqliteStore(args.data_dir / "rag.sqlite")
    print(json.dumps(store.stats(), indent=2))
    store.close()
    return 0


def cmd_search(args) -> int:
    """Vector search sanity check (the full hybrid + rerank retriever comes with the query pipeline)."""
    usage = Usage(STARTED)
    embedder = OllamaEmbedder(args.ollama_url, args.embed_model, dimensions=args.embed_dim, usage=usage)
    vector = embedder.embed_query(args.query)
    store = ChunkStore(args.data_dir / "lancedb", len(vector), args.embed_model)
    for hit in store.search(vector, args.k, args.where):
        print(f"[{hit['_distance']:.3f}] {hit['doc_id']} {hit['version']} §{hit['clause_path']} "
              f"({hit['chunk_type']}{' step ' + hit['steps'] if hit['steps'] else ''})")
        print("    " + hit["text"][:300].replace("\n", " ") + "\n")
    embedder.close()
    print(usage.to_markdown())
    return 0


def cmd_explain(args) -> int:
    """Structured explanation of a system procedure, one section per layer of the procedure layout."""
    from .explain import (
        ProcedureExplainer, ProcedureHints, make_applicability_chain, make_expand_chain, make_judge_chain,
        make_section_chain,
    )
    from .rerank import Reranker

    usage = Usage(STARTED)
    sqlite = SqliteStore(args.data_dir / "rag.sqlite")
    embedder = OllamaEmbedder(args.ollama_url, args.embed_model, dimensions=args.embed_dim, usage=usage)
    try:
        store = ChunkStore(args.data_dir / "lancedb", embedder.dimension(), args.embed_model)
        explainer = ProcedureExplainer(
            sqlite, store, embedder, make_section_chain(args.ollama_url, args.llm_model, args.num_ctx, usage),
            judge=None if args.no_judge else make_judge_chain(args.ollama_url, args.llm_model, args.num_ctx, usage),
            applicability=None if args.no_judge else make_applicability_chain(
                args.ollama_url, args.llm_model, args.num_ctx, usage),
            model=args.llm_model, k=args.k, max_distance=args.max_distance,
            reranker=None if args.no_rerank else Reranker(args.reranker, usage=usage),
            rerank_candidates=args.rerank_candidates,
            expand=None if args.no_expand else make_expand_chain(args.ollama_url, args.llm_model, args.num_ctx,
                                                                   usage),
            hints=ProcedureHints.load(args.hints) if not args.no_expand and args.hints.is_file() else None,
            follow_refs=not args.no_refs,
        )
        result = explainer.explain(args.procedure, args.release, args.layer,
                                   progress=lambda msg: print(msg, file=sys.stderr, flush=True))
        markdown = result.to_markdown() + "\n" + usage.to_markdown()
        if args.output:
            args.output.write_text(markdown)
            print(f"written to {args.output}", file=sys.stderr)
        else:
            print(markdown)
    finally:
        embedder.close()
        sqlite.close()
    print(usage.summary(), file=sys.stderr)
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="standards-rag")
    sub = parser.add_subparsers(dest="command", required=True)

    p = sub.add_parser("ingest", help="crawl, parse, chunk, embed and store the specs and cited RFCs")
    _common(p)
    p.add_argument("--specs", type=Path, default=PROJECT_ROOT / "input" / "specs.yaml")
    p.add_argument("--structure", type=Path, default=PROJECT_ROOT / "input" / "spec_structure.yaml")
    p.add_argument("--batch-size", type=int, default=32)
    p.add_argument("--max-tokens", type=int, default=800)
    p.add_argument("--min-tokens", type=int, default=400)
    p.add_argument("--no-embed", action="store_true", help="parse and fill SQLite only, skip LanceDB")
    p.add_argument("--skip-rfcs", action="store_true")
    p.add_argument("--skip-meetings", action="store_true", help="do not crawl the meeting documents in specs.yaml")
    p.add_argument("--force", action="store_true", help="re-process documents even if unchanged")
    p.set_defaults(func=cmd_ingest)

    p = sub.add_parser("ingest-traces", help="index the sample packet captures and logs listed in traces.yaml (optional)")
    _common(p)
    p.add_argument("--traces", type=Path, default=PROJECT_ROOT / "input" / "traces.yaml")
    p.add_argument("--batch-size", type=int, default=32)
    p.add_argument("--max-tokens", type=int, default=800)
    p.add_argument("--min-tokens", type=int, default=400)
    p.add_argument("--no-embed", action="store_true", help="convert and fill SQLite only, skip LanceDB")
    p.add_argument("--force", action="store_true", help="re-process traces even if unchanged")
    p.add_argument("--prune", action="store_true", help="remove indexed traces and logs no longer in the file")
    p.set_defaults(func=cmd_ingest_traces)

    p = sub.add_parser("stats", help="show what is stored")
    _common(p)
    p.set_defaults(func=cmd_stats)

    p = sub.add_parser("compact", help="shrink the LanceDB index: merge small files, delete old versions "
                                       "(run while no ingest is running)")
    p.add_argument("--data-dir", type=Path, default=PROJECT_ROOT / "data")
    p.set_defaults(func=cmd_compact)

    p = sub.add_parser("search", help="vector search over the indexed chunks")
    _common(p)
    p.add_argument("query")
    p.add_argument("-k", type=int, default=5)
    p.add_argument("--where", help="LanceDB filter, e.g. \"doc_id = 'TS 23.502'\"")
    p.set_defaults(func=cmd_search)

    p = sub.add_parser("explain", help="structured explanation of a system procedure, following the procedure layout")
    _common(p)
    p.add_argument("procedure", help='e.g. "UE requested PDU session establishment"')
    p.add_argument("--release", help="only use chunks of this release, e.g. Rel-18")
    p.add_argument("--layer", help="explain only this layer and its sub-layers, e.g. \"session management procedures\"")
    p.add_argument("--llm-model", default=os.environ.get("LLM_MODEL", DEFAULT_LLM_MODEL))
    p.add_argument("--num-ctx", type=int, default=8192, help="LLM context window in tokens")
    p.add_argument("-k", type=int, default=6, help="sources retrieved per layer")
    p.add_argument("--max-distance", type=float, default=1.0,
                   help="skip a layer when its nearest chunk is further than this (vector distance)")
    p.add_argument("--no-judge", action="store_true",
                   help="skip the relevance and applicability checks per layer (faster; selective layers "
                        "are then judged only by whether the section writer finds them)")
    p.add_argument("--reranker", default=os.environ.get("RERANKER", DEFAULT_RERANKER),
                   help=f"Hugging Face reranker that re-orders the retrieved chunks (default {DEFAULT_RERANKER}; "
                        "downloaded on first use)")
    p.add_argument("--no-rerank", action="store_true", help="keep the hybrid search order (faster, less precise)")
    p.add_argument("--rerank-candidates", type=int, default=DEFAULT_CANDIDATES,
                   help="chunks retrieved per layer before the reranker keeps the best -k")
    p.add_argument("--hints", type=Path, default=PROJECT_ROOT / "input" / "procedure_hints.yaml",
                   help="curated search terms and clauses per procedure family and layer "
                        "(default input/procedure_hints.yaml, if present)")
    p.add_argument("--no-expand", action="store_true",
                   help="search only for the procedure text: no curated or LLM-suggested search terms per layer")
    p.add_argument("--no-refs", action="store_true",
                   help="do not add the clauses that the best retrieved clauses cite")
    p.add_argument("-o", "--output", type=Path, help="write the Markdown to this file instead of stdout")
    p.set_defaults(func=cmd_explain)

    args = parser.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s",
                        datefmt="%H:%M:%S")
    logging.getLogger("httpx").setLevel(logging.WARNING)
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
