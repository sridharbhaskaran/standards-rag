# Installing and running standards-rag on a Mac

This guide takes a fresh Mac from a clone of this repository to an explained 3GPP procedure. Every command
is run in Terminal, from the cloned `standards-rag` folder unless it says otherwise. `README.md` has the
full reference: configuration files, options, output format and troubleshooting.

Everything runs locally: the embedding model and the LLM in Ollama, the reranker in PyTorch, and the
data in LanceDB and SQLite files under `data/`. The only network access is to download the specs, RFCs
and meeting documents (3GPP and RFC Editor sites) and, once, the models.

**Quick install.** `INSTALL.sh` runs sections 2 and 3 for you. Clone the repository (section 3), then from
the `standards-rag` folder:

```bash
./INSTALL.sh --dry-run                 # show what it would do; changes nothing
./INSTALL.sh                           # tools, Ollama, models, .venv, tests
```

It skips whatever is already done, so it is safe to run again. If it opens Apple's command line tools
installer, finish that and run it again. It starts Ollama only if nothing answers at `OLLAMA_URL`
(default `http://localhost:11434`): as `ollama serve` in a separate shell detached with `nohup`, so the
server keeps running after the script and its Terminal window close. The log is
`~/Library/Logs/ollama-standards-rag.log`, and the script prints the process ID to stop it with `kill`.
To start Ollama at every login instead, use `brew services start ollama` (section 2.3).

| Option | What it does |
|---|---|
| `--data-from <folder>` | Also copies `data/lancedb` and `data/rag.sqlite` from another checkout, instead of ingesting (section 5.1) |
| `--prefetch-reranker` | Downloads the reranker now instead of on the first `explain` |
| `--optional` | Also installs LibreOffice and Wireshark (section 2.5) |
| `--skip-models`, `--skip-python`, `--skip-tests` | Skips those steps |
| `--dry-run` | Prints the commands without running them |

It reads the same environment variables as `standards-rag`: `OLLAMA_URL`, `EMBED_MODEL`, `LLM_MODEL` and
`RERANKER`. It never runs `ingest`; continue with section 5. The sections below describe the same steps
by hand.

## 1. What you need

| | Minimum | Used for development |
|---|---|---|
| Mac | Apple silicon (M1 or later), macOS 14 or later | M5 Pro, macOS 26 |
| Memory | 16 GB | 24 GB |
| Free disk | 15 GB for tools and models, plus the data (section 5) | 30 GB data for the full `input/specs.yaml` |
| Network | `www.3gpp.org`, `www.rfc-editor.org`, `ollama.com`, `huggingface.co`, PyPI | |

Apple silicon is required: current PyTorch releases (used by the reranker) are not built for Intel Macs.

## 2. Install the tools (once per Mac)

**2.1 Command line tools and Homebrew.** `git` comes with Apple's command line tools:

```bash
xcode-select --install                 # skip if `git --version` already works
/bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"
```

Follow the "Next steps" lines Homebrew prints (they add `brew` to your shell), then open a new Terminal.

**2.2 Python 3.11 or later.**

```bash
brew install python@3.12
python3.12 --version                   # Python 3.12.x
```

**2.3 Ollama**, which serves the embedding model and the LLM:

```bash
brew install ollama
brew services start ollama             # starts now and at every login; or install and open the Ollama app
curl -s localhost:11434/api/version    # prints {"version":"..."} when it is running
```

**2.4 The two models** (about 3 GB together):

```bash
ollama pull embeddinggemma                     # embedding model, about 620 MB
ollama pull qwen3:4b-instruct-2507-q4_K_M      # LLM for `explain`, about 2.5 GB
```

The reranker (`BAAI/bge-reranker-v2-m3`, about 2.3 GB) needs no command: it downloads from Hugging Face
into `~/.cache/huggingface` on the first `explain`.

**2.5 Optional tools.**

| Tool | Install | Needed for |
|---|---|---|
| LibreOffice | `brew install --cask libreoffice` | Better conversion of the specs and reports that ship as old `.doc` files (keeps their tables). Without it, macOS `textutil` is used |
| Wireshark (tshark) | `brew install --cask wireshark` | Only for `ingest-traces` (packet captures, README section 5.5) |

## 3. Get the code and install the Python packages

```bash
git clone <repository URL> standards-rag
cd standards-rag
python3.12 -m venv .venv
.venv/bin/pip install --upgrade pip
.venv/bin/pip install -e '.[dev]'      # project, PyTorch, transformers, LanceDB, LangChain, pytest
```

This creates the `standards-rag` command in `.venv/bin/`. Run it as `.venv/bin/standards-rag …`, or
run `source .venv/bin/activate` once per Terminal window and then just `standards-rag …`.

Check the installation:

```bash
.venv/bin/python -m pytest -q          # all tests pass; they need no network, Ollama or data
.venv/bin/standards-rag --help
```

## 4. Decide what to index

Three files in `input/` drive everything; the repository has a complete working set:

| File | What it holds |
|---|---|
| `input/specs.yaml` | The 120 specs and versions to download, which procedure layers each covers, the RFC settings, and the meeting documents to fetch (working groups, meetings, work items) |
| `input/3gpp-procedure-layout.md` | The procedure layers that every explanation follows |
| `input/spec_structure.yaml` | 3GPP structure: working groups, series, interface map, search hints per layer |
| `input/procedure_hints.yaml` | Curated search terms per procedure family for `explain` (optional) |
| `input/traces.yaml` | Optional packet captures and logs; the files it names are not in the repository |

README sections 3 and 4 explain how to change them. Start with the files as they are.

## 5. Build the knowledge base

Ingestion downloads, parses, chunks and embeds. It is **resumable**: stop it with Ctrl-C at any time and
run the same command again; finished documents are skipped. Run on mains power, and use `caffeinate -i`
so the Mac does not sleep. Ollama must be running.

**5.1 Reuse an existing knowledge base instead.** If another checkout on this or another Mac has already
ingested, copy its index rather than ingesting again. `explain` and `search` need only `data/lancedb` and
`data/rag.sqlite` (the procedure layout is stored in `rag.sqlite`):

```bash
./INSTALL.sh --skip-models --skip-python --data-from ~/path/to/other/standards-rag
# or by hand:
mkdir -p data && rsync -a ~/path/to/other/standards-rag/data/lancedb ~/path/to/other/standards-rag/data/rag.sqlite data/
```

Copy only while no `ingest` is running there. The index must have been built with the same embedding
model (`EMBED_MODEL`, default `embeddinggemma`). Copy `data/parsed` as well if you will run the benchmarks
in `bench/`, which embed from it. The large `data/raw` folder holds only the downloads, which `ingest`
uses.

**Stage 1: specs and RFCs** (about 3–5 hours, about 2 GB):

```bash
caffeinate -i .venv/bin/standards-rag ingest --skip-meetings 2>&1 | tee ingest-specs.log
.venv/bin/standards-rag stats          # documents, chunks and errors so far
```

This is enough for `search` and `explain` on the specifications.

**Stage 2: meeting documents** (CRs and other TDocs plus meeting-report sections for the meetings in
`specs.yaml`: 673 meetings, about 64,000 TDocs; 2–4 days and about 28 GB more):

```bash
caffeinate -i .venv/bin/standards-rag ingest 2>&1 | tee ingest-meetings.log
```

To try things out faster, shorten `meetings:` in `input/specs.yaml` first (README section 3.7), or skip
stage 2.

At the end, `ingest` lists the documents that failed. A few are expected (files missing on the 3GPP
server). Running the same command again retries the failures.

Do not run two `ingest` commands at the same time, and do not pass `--specs` with a smaller file
against an existing `data/` folder: every run rebuilds the procedure map from the file it reads.

## 6. Use it

**Search** returns the closest clauses:

```bash
.venv/bin/standards-rag search "How does the UE use QoS rules for uplink traffic?" -k 5 \
  --where "source_type = '3gpp_spec'"
```

**Explain** writes a structured explanation of a procedure, one section per layer of the layout, with
numbered sources. A full run takes 4–6 minutes:

```bash
.venv/bin/standards-rag explain "UE requested PDU session establishment" -o pdu.md
.venv/bin/standards-rag explain "IMS voice call setup over NR (VoNR)" -o vonr.md
.venv/bin/standards-rag explain "Xn based inter NG-RAN handover" --layer "access stratum procedure" -o ho.md
open pdu.md                            # or any Markdown viewer
```

Tips:
- Give one procedure or topic per run, in the words the specs use. Ask a multi-part question as several
  runs, e.g. `--layer "access stratum procedure"` for the radio side.
- `--release Rel-18` limits the sources to one release; `--layer` explains part of the layout.
- `explain --help` lists all options. README section 7 explains the output and its limits: it is written
  by a small local model and must be checked against the cited clauses.

## 7. Optional extras

- **Packet captures and logs:** put your files where `input/traces.yaml` points (or edit it), install
  Wireshark, then `.venv/bin/standards-rag ingest-traces`. README section 5.5.
- **Model benchmarks:** `cd bench && ./run_all.sh`. See `bench/README.md`.

## 8. If something goes wrong

| Symptom | Fix |
|---|---|
| `Connection refused` on port 11434 | Ollama is not running: `brew services start ollama`, open the Ollama app, or run `./INSTALL.sh --skip-models --skip-python` to start it in the background |
| `INSTALL.sh`: `Ollama did not answer … within 30 s` | See `~/Library/Logs/ollama-standards-rag.log`; often another process already holds the port |
| `model "…" not found` | `ollama pull <model>` (section 2.4) |
| `pip install` fails building a package | Check `python3.12 --version` and that the venv was created with it; then `.venv/bin/pip install --upgrade pip` and retry |
| First `explain` pauses for minutes | The reranker is downloading (2.3 GB, once). `--no-rerank` skips it |
| `MPS backend out of memory` during `explain` | Close other large apps; the reranker retries with smaller batches. `--no-rerank` avoids it |
| Ingest stops when the Mac sleeps | Use `caffeinate -i` (section 5) and run again; it resumes |
| `.doc file; install LibreOffice` | Install LibreOffice (section 2.5) |
| Anything else | README section 9 (Troubleshooting); errors are also in the `ingest_log` table of `data/rag.sqlite` |

## 9. Updating

```bash
git pull
.venv/bin/pip install -e '.[dev]'      # picks up new dependencies
.venv/bin/python -m pytest -q
.venv/bin/standards-rag ingest --skip-meetings   # indexes new or changed entries in input/specs.yaml
```
