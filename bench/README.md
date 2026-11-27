# Model comparison harness

Compares **embedding models** and **LLMs** for standards-rag on this machine, using a fixed question set
about four indexed specs. It answers two questions:

1. Which embedding model retrieves the right clauses, and how long would it take to embed the whole
   knowledge base with it?
2. Which LLM answers correctly from the retrieved sources, refuses when it should, avoids invented
   message and spec names, and how fast is it?

The harness lives entirely in `bench/`. It **reads** the project's data (`data/parsed`, `data/lancedb`,
`data/rag.sqlite`) and uses the installed `standards_rag` package; it never writes to `data/`, `src/`,
`input/` or `tests/`. Each embedding candidate gets its own index under `bench/work/`.

## Requirements

- The main pipeline has indexed the bench corpus: TS 23.501, 23.502, 24.501 and 29.502 (`corpus_docs`
  in `config.yaml`). They are part of the current index.
- Ollama is running. Models that are not pulled are skipped with the `ollama pull` command to run, or
  pulled automatically with `--pull`.
- Run everything from this folder with the project's virtualenv: `cd bench && ../.venv/bin/python -m …`.

## Quick start

```bash
cd standards-rag/bench                 # from the folder you cloned into
./run_all.sh                        # validate questions, run both benchmarks, write a combined report
open results/latest-comparison.md   # or any Markdown viewer
```

## Running the benchmarks yourself, step by step

Everything below works from a plain terminal; nothing depends on a Claude session.

### 1. Check the prerequisites (once per session)

```bash
cd standards-rag                       # from the folder you cloned into
ls .venv/bin/python                                   # the project virtualenv (README.md section 2)
curl -s localhost:11434/api/version                   # Ollama is running; start it with `ollama serve` or the app
ollama list                                           # which models are pulled
sqlite3 data/rag.sqlite "SELECT doc_id, version, status FROM spec_registry
    WHERE doc_id IN ('TS 23.501','TS 23.502','TS 24.501','TS 29.502')"   # all four must be 'indexed'
```

If a corpus spec is not `indexed`, run `.venv/bin/standards-rag ingest` first (README.md section 5).

### 2. Pull the models you want to compare (once)

The candidates are listed in `bench/config.yaml`. Pull them with Ollama, or let the script do it with `--pull`:

```bash
ollama pull qwen3-embedding:0.6b        # current embedding model (already pulled)
ollama pull bge-m3                      # ~1.2 GB
ollama pull nomic-embed-text            # ~0.3 GB
ollama pull embeddinggemma              # ~0.6 GB
ollama pull qwen2.5:7b-instruct         # current LLM (already pulled)
ollama pull qwen3:4b-instruct-2507-q4_K_M   # ~2.5 GB, 4-bit like the current LLM
```

A candidate whose model is not pulled is skipped, and the run prints the `ollama pull` command to use.

### 3. Run

```bash
cd standards-rag/bench                 # from the folder you cloned into
./run_all.sh                                    # everything that is pulled
./run_all.sh --pull                             # pull missing candidates first, then run
./run_all.sh --skip-llm                         # embedding benchmark only
./run_all.sh --skip-embed                       # LLM benchmark only
./run_all.sh --embed-only qwen3-0.6b-1024 bge-m3 --llm-only qwen2.5-7b qwen3-4b-2507
./run_all.sh --explain "UE requested PDU session establishment"   # also run `explain` with each LLM
./run_all.sh --help
```

`run_all.sh` checks the virtualenv and Ollama, validates the question set, runs the benchmarks under
`caffeinate -i` (so the Mac does not sleep), and combines the two runs into one report.

Approximate times on a MacBook Pro M5 Pro (measured with the current models):

| Step | First run | Later runs |
|---|---|---|
| Validate questions | seconds | seconds |
| Embedding benchmark, per candidate | ~5 min (embeds 6,422 chunks) | seconds (the index in `work/` is reused) |
| LLM benchmark, per candidate | ~4–5 min (43 questions) | the same (models are asked again every run) |
| `--explain`, per LLM | ~3 min extra | the same |

### 4. Read the results

- `bench/results/latest-comparison.md`: the combined tables of the latest run.
- `bench/results/comparison-<time>.md`: every earlier combined report, for comparing over time.
- `bench/results/<time>-embed/`, `bench/results/<time>-llm/`: the raw results of each run (see "Results" below).

Before drawing conclusions, open the per-question files (`*.questions.jsonl`, `*.answers.jsonl`) for the
questions where the models differ. With 43 questions, a difference of one question is 2–3 percentage points.

### 5. The same steps without the script

```bash
cd standards-rag/bench                 # from the folder you cloned into
../.venv/bin/python -m harness.validate
caffeinate -i ../.venv/bin/python -m harness.embed_bench [--only NAME ...] [--pull] [--force]
caffeinate -i ../.venv/bin/python -m harness.llm_bench   [--only NAME ...] [--pull] [--explain "PROCEDURE"]
../.venv/bin/python -m harness.report results/<time>-embed results/<time>-llm > results/my-comparison.md
```

### When to run it again

- **After pulling a new model:** add it to `config.yaml` (copy an existing candidate entry), then
  `./run_all.sh --embed-only <name>` or `--llm-only <name>`.
- **After changing a prompt** (`harness/prompts.py`, or the explainer's prompts in `src/standards_rag/prompts.py`
  when using `--explain`): `./run_all.sh --skip-embed`.
- **After re-ingesting the corpus specs** (for example with `--force`, or a new version): the embedding
  indexes in `work/` are rebuilt automatically when the chunks changed. Run `harness.validate` first: a new
  spec version can move clauses, which the validator reports.
- **After editing `questions.yaml` or the scoring:** validate, then `./run_all.sh`. To re-score an earlier
  LLM run without asking the models again: `../.venv/bin/python -m harness.llm_bench --rescore results/<time>-llm`.
- **To compare on new specs:** add them to `corpus_docs` in `config.yaml` (they must be indexed), add
  questions about them, validate, and run with `--force` once for the embedding benchmark.

### Troubleshooting

| Message | Fix |
|---|---|
| `virtualenv not found at ../.venv/bin/python` | Set up the project (README.md section 2) and run the script from `bench/` |
| `Ollama is not reachable` | Start Ollama (`ollama serve` or the app) |
| `model 'X' is not in Ollama; run: ollama pull X` | Pull it, or use `--pull`. If the pull fails, the tag is wrong: look it up on ollama.com/library and fix `model:` in `config.yaml` |
| `TS 23.501 is not indexed in …/data` | Run the main `ingest`; the corpus specs must have status `indexed` |
| `harness.validate` reports a missing gold clause or fact | The corpus changed (new spec version) or `questions.yaml` was edited: fix the question |
| A run stops without output for a long time | The Mac slept: use `run_all.sh` or `caffeinate -i`; re-run, finished embedding indexes are reused |
| Numbers jump after re-ingesting | Expected if chunking or spec versions changed; compare runs made on the same corpus |

## Reranker benchmark

Re-orders the same top 30 hybrid results per question with each reranker in `config.yaml` (`rerank:`;
`none` is the plain hybrid order) and reports recall@k, MRR and scoring time. With `--answers`, the LLM
named in `rerank.llm` answers every question from each reranker's top 6, scored as in the LLM benchmark.
Rerankers run locally with PyTorch (a project dependency), not Ollama. The production default, frozen
on 2026-11-25, is `bge-reranker-v2-m3`.

```bash
../.venv/bin/python -m harness.rerank_bench                  # retrieval only, ~5 min with model downloads
caffeinate -i ../.venv/bin/python -m harness.rerank_bench --answers   # + answers, ~15 min
```

## Files

```
bench/
├── run_all.sh               one command: checks, validation, both benchmarks, combined report
├── config.yaml              candidates, corpus, retrieval settings, Ollama options
├── questions/questions.yaml the question set (38 answerable, 5 unanswerable)
├── harness/
│   ├── common.py            config, questions, gold matching, corpus chunks, Ollama client, result files
│   ├── validate.py          checks gold clauses exist and key facts appear in them
│   ├── embed_bench.py       embedding benchmark
│   ├── llm_bench.py         LLM benchmark (+ optional `explain` run per model)
│   ├── rerank_bench.py      reranker benchmark (+ optional answers with the production LLM)
│   ├── prompts.py           Q&A prompt used by the LLM benchmark
│   └── report.py            Markdown tables; combines result folders
├── tests/                   unit tests for scoring and loading (no Ollama needed)
├── work/<candidate>/        per-candidate LanceDB index and meta.json (generated, reused)
└── results/<time>-<bench>/  one folder per run (generated)
```

## The question set

`questions/questions.yaml`, one entry per question:

```yaml
- id: Q28
  type: answerable                      # or unanswerable
  question: "What is the value of timer T3510 and when is it started?"
  gold: ["TS 24.501 §10.2", "TS 24.501 §5.5.1.2"]   # clauses that answer it; sub-clauses count
  facts: [["15 ?s"], ["REGISTRATION REQUEST", "registration"]]
  # each fact: alternative regular expressions (any case); the fact is present if one matches
```

- 38 answerable questions across the four specs: procedures (23.502), concepts (23.501), NAS messages
  and timers (24.501), Nsmf service API (29.502), including the GEO Satellite ID / Step 3 case.
- 5 unanswerable questions: specs not in the corpus (38.331, 38.413), a future release, vendor-specific
  and out-of-scope questions. The correct answer is "Not found in the indexed documents."
- Gold clauses and facts were checked against the indexed text. After editing, run
  `python -m harness.validate`: it reports gold clauses with no chunks and facts that do not appear in
  their gold clauses.

Add questions about your own procedures over time; 40 questions give a coarse comparison (one
question is 2.6 percentage points), so treat differences of a few points as noise.

## Embedding benchmark (`harness.embed_bench`)

For each candidate in `config.yaml` → `embedding.candidates`:

1. Embeds the corpus chunks (the main pipeline's chunks of `corpus_docs`, 6,422 today) into
   `work/<name>/` with that model. The index is reused on later runs when the model, dimensions, document
   template and chunks are unchanged (`--force` re-embeds).
2. For each answerable question, runs **vector** search and **hybrid** search (vector + full text, as the
   main pipeline does) and records the rank of the first chunk inside a gold clause.

| Column | Meaning |
|---|---|
| Hybrid R@k | Share of questions with a gold chunk in the top k (hybrid search). R@8 matters most: the pipeline passes ~6–8 chunks to the LLM |
| Hybrid MRR | Mean of 1/rank of the first gold chunk (top 30); higher means it is found earlier |
| Vector R@8, MRR | The same with vector search only: shows the embedding model on its own |
| Chunks/s | Measured embedding speed on this Mac |
| Query ms | Median time to embed a question and search |
| Full corpus (est.) | Time to embed ~2.5 million chunks at the measured speed |

Candidates (edit the list freely):

| Name | Model | Notes |
|---|---|---|
| qwen3-0.6b-1024 | qwen3-embedding:0.6b | Current production model |
| qwen3-0.6b-512 | qwen3-embedding:0.6b, first 512 dims | Half the vector storage (Matryoshka truncation) |
| bge-m3 | bge-m3 | Similar size, no query instruction |
| nomic-embed-text | nomic-embed-text | Much smaller and faster; `search_query:` / `search_document:` prefixes |
| embeddinggemma | embeddinggemma | Small; uses its own task prefixes |

`query_template` and `doc_template` give each model its expected phrasing. `dims` with `mrl: true`
keeps the first `dims` values of each vector (only meaningful for Matryoshka-trained models).

## LLM benchmark (`harness.llm_bench`)

1. Retrieves sources **once** per question from the main index, limited to the corpus, with the
   production embedding model and hybrid search (`llm.retrieval`, top 6). They are saved as
   `sources.json`; every LLM sees exactly the same sources, so differences come from the model.
2. Asks each candidate with the prompt in `harness/prompts.py` (answer only from sources, cite [n],
   never invent names, refuse with "Not found in the indexed documents." when the sources do not answer).
3. Scores every answer:

| Column | Meaning |
|---|---|
| Key facts | Share of expected facts present in the answers to answerable questions |
| Fully correct | Answers that contain all their facts |
| False refusals | Answerable questions answered only "not found" (too cautious, or retrieval missed) |
| Correct refusals | Unanswerable questions answered only "not found" (should be 100%) |
| Answer + "not found" | Answers with content that also say "not found", usually for an unanswered part of the question. Not wrong, but a sign of how the model handles partial evidence |
| Answers with invented names | Answers naming a message, service operation, spec or clause that is not in the sources (the same check as `explain`) |
| Cited / Valid citations | Answers with any [n]; share of [n] that point to an existing source |
| Latency, Gen tok/s | Median seconds per answer; generation speed reported by Ollama |

Key facts depend on retrieval too: if the sources miss the gold clause, no model can answer. Compare
models with each other, not against 100%.

`--explain "<procedure>"` also runs `standards-rag explain` with each model (relevance and applicability
checks included) and records the time, sections explained and lines removed by the name check; the
Markdown output is saved per model. `--layer` limits it to one layer for a quicker run.

Candidates: `qwen2.5:7b-instruct` (current) and `qwen3:4b-instruct-2507-q4_K_M` (the same 4-bit
quantization); `gemma3:4b` and `phi4-mini` are commented out in `config.yaml`. The
design's limit is under 8B parameters. `think: false` turns off reasoning output for models that have it.

## Options

| Command | Options |
|---|---|
| `harness.validate` | `--config` |
| `harness.embed_bench` | `--only NAME…`, `--pull`, `--force`, `--config` |
| `harness.llm_bench` | `--only NAME…`, `--pull`, `--questions ID…`, `--explain PROCEDURE`, `--layer LAYER`, `--rescore RESULTS_DIR`, `--config` |
| `harness.report` | result folders to combine |

## Results

Each run writes `results/<timestamp>-embed/` or `results/<timestamp>-llm/` with:

- `report.md`: the comparison table
- `embed.json` / `llm.json`: the summary numbers
- `<candidate>.questions.jsonl` (embedding): per question, the rank of the first gold chunk and the top 3 hits
- `<candidate>.answers.jsonl` (LLM): per question, the answer, missing facts, invented names, timings
- `sources.json` (LLM): the sources each question was answered from
- `<candidate>.explain.md` (LLM with `--explain`)

After changing the scoring rules or the facts in `questions.yaml`, re-score an earlier run without calling
the models again: `../.venv/bin/python -m harness.llm_bench --rescore results/<time>-llm`.

Look at the per-question files before trusting a summary number: a "wrong" answer is sometimes a
too-strict fact pattern, and a retrieval miss can come from a gold clause list that is too narrow.

## Tests

```bash
cd standards-rag                       # from the folder you cloned into
.venv/bin/python -m pytest -q bench/tests
```
