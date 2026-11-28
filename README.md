# standards-rag

Knowledge base and procedure explainer for the standards Q&A assistant. It:

1. Downloads the 3GPP specifications you list in `input/specs.yaml` from the 3GPP archive.
2. Parses each Word file into numbered clauses and reads its References list (clause 2).
3. Finds the IETF RFCs the specs cite, downloads them from the RFC Editor and parses them too.
4. Splits everything into clause-aware chunks and embeds them with a local model in Ollama.
5. Stores the chunks in **LanceDB** for vector and full-text search.
6. Stores the spec registry, cross-reference graph, interface map and logs in **SQLite**.
7. Records which **procedure layers** each spec covers (from `input/3gpp-procedure-layout.md`) and
   explains any system procedure **layer by layer, following that layout** (`standards-rag explain`).
8. Fetches **3GPP meeting documents**: for the working groups, meetings, work items and agenda items
   you choose, the agreed/approved TDocs (CRs, pCRs, LSs, …) and the matching meeting-report sections,
   with their status, so that answers can include decisions not yet in a published spec.

9. Optionally indexes **sample call-flow traces** (PCAP/PCAPNG, decoded with tshark) and **NF logs** from
   local files listed in `input/traces.yaml` (`standards-rag ingest-traces`, section 5.5).

Internal design documents and expert Q&A are not ingested yet. A general Q&A
command and the web UI are not built yet.

---

## Contents

1. [Quick start](#1-quick-start)
2. [One-time setup](#2-one-time-setup)
3. [Filling in `input/specs.yaml`](#3-filling-in-inputspecsyaml)
4. [Filling in `input/spec_structure.yaml`](#4-filling-in-inputspec_structureyaml)
5. [Running the ingestion](#5-running-the-ingestion)
6. [Checking the results](#6-checking-the-results)
7. [Explaining a procedure](#7-explaining-a-procedure)
8. [Common tasks](#8-common-tasks)
9. [Troubleshooting](#9-troubleshooting)
10. [Code structure](#10-code-structure)
11. [What is stored](#11-what-is-stored)
12. [Tests](#12-tests)
13. [Model benchmarks](#13-model-benchmarks)
14. [Known limitations](#14-known-limitations)
15. [License](#15-license)

---

## 1. Quick start

New to the project? `INSTALL.md` walks through installing everything on a Mac and the first run.
If the setup in section 2 is done:

```bash
cd standards-rag                       # from the folder you cloned into
ollama list | grep -E 'embeddinggemma|qwen3:4b-instruct-2507'   # both models must be present
.venv/bin/standards-rag ingest 2>&1 | tee ingest.log
.venv/bin/standards-rag stats
.venv/bin/standards-rag search "Which spec defines Nsmf_PDUSession_CreateSMContext?"
.venv/bin/standards-rag explain "UE requested PDU session establishment" --release Rel-18 -o pdu.md
```

An example of the `explain` output is in `docs/examples/pdu-session-establishment.md`.

---

## 2. One-time setup

### 2.1 Prerequisites

| Requirement | Check | Install |
|---|---|---|
| Python 3.11 or later | `python3 --version` | `brew install python` |
| Ollama, running | `curl -s localhost:11434/api/version` | `brew install ollama`, or the Ollama app. Start it with `ollama serve` (or open the app) |
| Embedding model | `ollama list` shows `embeddinggemma` | `ollama pull embeddinggemma` (about 620 MB). Gemma terms of use apply |
| LLM, for `explain` only | `ollama list` shows `qwen3:4b-instruct-2507-q4_K_M` | `ollama pull qwen3:4b-instruct-2507-q4_K_M` (about 2.5 GB) |
| Reranker, for `explain` only | | Nothing to do: `BAAI/bge-reranker-v2-m3` (about 2.3 GB) downloads from Hugging Face on the first `explain` into `~/.cache/huggingface`. It runs with PyTorch, installed with the project (about 1 GB) |
| Disk space | | About 2 GB for the specs and RFCs in `input/specs.yaml`, about 30 GB with its meeting documents |
| Internet access | | To `www.3gpp.org` and `www.rfc-editor.org` |

Optional: LibreOffice (`brew install --cask libreoffice`) to convert `.doc` specs. On macOS, the
built-in `textutil` is tried first. Most specs are `.docx`, but some, even in Rel-18, still ship as `.doc`
(TS 24.229, 29.512, 29.514, 32.299, 33.401 and others).

### 2.2 Get the code and create the Python environment

```bash
git clone <repository URL> standards-rag
cd standards-rag
python3 -m venv .venv
.venv/bin/pip install --upgrade pip
.venv/bin/pip install -e '.[dev]'
```

This installs the `standards-rag` command into `.venv/bin/`. Either call it as
`.venv/bin/standards-rag ...`, or run `source .venv/bin/activate` once per terminal and then just
`standards-rag ...`. The examples below use the full path.

**Paths.** All commands in this README are run from the `standards-rag` directory, and every path is
relative to it; nothing depends on where the clone is. The default `--data-dir` (`data/`), `--specs`
(`input/specs.yaml`), `--structure` and `--traces` point into the clone even when the command is run
from another directory. Paths inside the YAML files are relative to the YAML file itself. Downloaded
and indexed data (`data/`) and the bench indexes (`bench/work/`) are generated and not in git.

Check the installation:

```bash
.venv/bin/python -m pytest -q          # all tests should pass
.venv/bin/standards-rag --help
```

---

## 3. Filling in `input/specs.yaml`

This file lists **which specifications to download, which version of each, and which procedure
layers each one covers**, and **which meeting documents to fetch** (section 3.7). It also holds the
RFC source and the crawler's politeness settings.

### 3.1 Full format

```yaml
base_url: https://www.3gpp.org/ftp/Specs/archive     # required
procedure_layout: 3gpp-procedure-layout.md          # optional; path relative to this file (section 3.5)
procedure_rules:                                     # optional; layers for every spec matching a pattern (section 3.6)
  - specs: ["38.4*", "36.4*"]
    layers: [RAN to core interface procedure]

series:                                  # required; one entry per spec series
  - number: "23"                         # series number, as a quoted string
    specs:
      - spec: "23.501"                   # spec number, must start with the series number
        version: "18.12.0"               # exact version, major.technical.editorial
      - spec: "23.502"
        version: "18.14.0"
        procedures:                      # optional: procedure layers this spec covers (section 3.5)
          - layer: session setup
            clauses: ["4.3.2", "4.3.3"]
          - layer: charging procedures   # without clauses: the whole spec
      - spec: "23.502"                   # the same spec can be listed twice for two releases
        version: "17.15.0"

  - number: "38"
    specs:
      - spec: "38.413"
        version: "18.11.0"
        wg: RAN3                         # optional: the working group (overrides spec_structure.yaml)
        stage: 3                         # optional: override the stage (1, 2 or 3)
        covers:                          # optional: the procedures/topics the spec defines (free text,
          - "NGAP: initial context setup"  #   stored in spec_registry.covers, refreshed on every run)
          - "PDU session resource setup / modify / release"

rfc:                                     # optional block; these are the defaults
  enabled: true                          # false = do not fetch any RFCs
  base_url: https://www.rfc-editor.org/info/rfc   # the RFC number is appended
  exclude: []                            # RFC numbers to skip, e.g. [2119, 8174]
  max_rfcs: null                         # null = all cited RFCs, or e.g. 50 = the 50 most-cited

crawler:                                 # optional block; these are the defaults
  user_agent: "standards-rag/0.1 (internal research crawler)"
  min_interval_s: 1.0                    # minimum seconds between requests to the same host
  timeout_s: 180                         # per request; large spec ZIPs need a long timeout
  retries: 3                             # for HTTP 429/5xx and network errors
```

Rules the loader checks before anything is downloaded:

- `base_url` is present and at least one spec is listed.
- Every `spec` looks like `23.502` (or `38.523-1` for multi-part specs).
- Every `spec` starts with its series `number`. For example, `23.502` cannot be listed under `"29"`.
- Every `version` looks like `18.12.0`, and no field is above 35 (see section 3.3).
- The `procedure_layout` file exists, and every `procedures` entry names a layer that is in it.
- Every procedure clause looks like `4.3.2`, `5.4a` or `A.1`.

Quote the series and spec numbers (`"23"`, `"23.501"`). Unquoted, YAML may read `23.510` as the number
23.51 and drop the trailing zero.

### 3.2 Finding the right version

Each spec has a folder in the archive that lists every version:

```
https://www.3gpp.org/ftp/Specs/archive/<series>_series/<spec>/
e.g. https://www.3gpp.org/ftp/Specs/archive/23_series/23.502/
```

Open it in a browser. Or list the latest versions of each release from the terminal:

```bash
spec=23.502; series=${spec%%.*}; stem=${spec//./}
curl -s -A 'standards-rag/0.1' "https://www.3gpp.org/ftp/Specs/archive/${series}_series/${spec}/" \
  | grep -oE "${stem}-[0-9a-z]{3}\.zip" | sort -u | tail -20
```

Each file name ends in a three-character version code (section 3.3). The highest code starting with
`i` is the latest Rel-18 version; `j` is Rel-19, `h` is Rel-17.

If you give a version that does not exist, the run continues with the other specs. The missing one is
reported like this:

```
29.502 v18.13.0 not in archive (HTTP 403); available: 18.8.0, 18.9.0, 18.10.0, 18.11.0, 18.12.0
```

### 3.3 How version codes work

The archive names files `<spec without dots>-<code>.zip`. The code has one character per version
field: `0`–`9` stand for 0–9, then `a`=10, `b`=11, … `z`=35.

| Version | Code | File for TS 23.502 |
|---|---|---|
| 17.15.0 | `hf0` | `23502-hf0.zip` |
| 18.5.0 | `i50` | `23502-i50.zip` |
| 18.12.0 | `ic0` | `23502-ic0.zip` |
| 18.14.0 | `ie0` | `23502-ie0.zip` |
| 19.3.0 | `j30` | `23502-j30.zip` |

The major field is the release: 17 = Rel-17, 18 = Rel-18, 19 = Rel-19. You write the version in
`specs.yaml`; the code is computed for you.

### 3.4 Choosing what to include

- Start with the specs your team implements, then add the Stage 3 specs for each interface in your
  interface map. For example, an SMF team needs 23.501, 23.502, 24.501, 29.502, 29.512 and 29.244.
- Every spec cites dozens of RFCs. Use `rfc.max_rfcs` to cap them, or `rfc.exclude` to skip ones that
  add little, such as RFC 2119 and RFC 8174 (they only define "MUST" and "SHALL").
- Very large specs (for example 38.331 RRC, 24.501 NAS) take a few minutes each to embed. See section 5.3.

### 3.5 Mapping specs to procedure layers

The procedure layout, `input/3gpp-procedure-layout.md`, is an outline of procedure layers. One line
per layer; nesting is by indentation (2 spaces per level); a leading `- ` is optional; lines starting
with `#` (headings) or `>` (notes) are ignored:

```
system procedure
  - access stratum procedure (radio access procedure)
    - physical layer access setup and MAC setup procedures
    - RAN layer 2 procedures
    - RRC procedures
    - RAN to core interface procedure
    - CU-DU Split NGRAN Procedures
  - non access stratum procedure
    - mobility management procedure
      - access and authentication
      ...
    - 5G core network service interfaces
  - service layer procedure [selective]
    - ims service layer procedures
    - Location procedures
  - operations and management layer procedures [selective]
  - charging procedures [selective]
  - legal intercept procedures [selective]
```

Every explanation produced by `standards-rag explain` has exactly these layers as its sections, in
this order (section 7). You can edit the file: add, rename, move or remove layers. **Indent with spaces,
not tabs**: a tab's width is ambiguous, so a tab-indented line is rejected with its line number. Each
layer gets an id, its name in lower case with other characters replaced by `-` (`GTPU tunnel setup` →
`gtpu-tunnel-setup`).

The same name may be used under different parents, e.g. `event exposure` under both
`mobility management procedure` and `control path`. Such a layer is referred to (in `procedures`,
`procedure_rules` and `layer_hints`) by its path, as far up as needed to be unambiguous:
`"control path > event exposure"` (`-->` also works). Its id then includes the parent
(`control-path-event-exposure`). Using just `event exposure` gives an error listing the matches.
Twice the same name under the same parent is not allowed.

**`[selective]`** at the end of a line marks a layer that is **not part of every system procedure**.
It applies to the layers under it too (here, "ims service layer procedures"). Every explanation
states for each selective layer whether it is **applicable** to the procedure, with a reason, or
**not applicable** (section 7.2). Unmarked layers (access stratum, NAS) are treated as part of every
procedure. The marker is not part of the layer name: refer to the layer as `charging procedures`.

For each spec, `procedures` says which layers it covers. Refer to a layer by its name (any case) or id:

```yaml
      - spec: "24.501"
        version: "18.14.0"
        procedures:
          - layer: registration                 # long form
            clauses: ["5.5"]                    # clause 5.5 and all its sub-clauses (5.5.1, 5.5.1.2, ...)
          - layer: QoS
            clauses: ["6.2.5"]
          - layer: session setup
            clauses: ["6.4", "6.3", "6.2.3"]    # several clauses
          - legal intercept procedures          # short form: the whole spec covers this layer
```

How the mapping is used:

- **Leaf layers** (`registration`, `QoS`, …) become explained sections. A mapping to a **parent layer**
  (`session management procedures`) applies to every layer under it.
- **Clauses limit the search.** When `explain` writes the "QoS" section, it searches only the clauses
  mapped to QoS (and to its parents). Without clauses, the whole spec is searched, which is slower
  to read and less precise. Map the clauses that describe that layer, not the whole spec.
- **The same clause can be mapped to several layers.** For example, TS 23.502 §4.3.2 (PDU session
  establishment) contains both session setup and the N3 tunnel setup steps.
- **A layer with no mapping** is still listed in every explanation, marked "No specification mapped".
  That shows where the knowledge base has gaps, for example RRC until TS 38.331 is indexed.

To find the clause numbers for a spec, list its headings after it is indexed:

```bash
python3 -c "
import json, sys
seen = set()
for line in open(sys.argv[1]):
    r = json.loads(line)
    if r['clause_path'] not in seen and r['clause_path'].count('.') < int(sys.argv[2]):
        seen.add(r['clause_path']); print(r['clause_path'], r['title'])
" data/parsed/TS_24.501_v18.14.0.jsonl 3
```

The last argument is the depth (3 lists clauses like `5.5.1` but not `5.5.1.2`). Only clauses with
their own text are listed; for the full heading tree, use the table of contents of the spec's Word
file in `data/raw/3gpp/…`.

**After changing the mapping or the layout,** run `standards-rag ingest`. Unchanged specs are skipped,
so this takes seconds. Nothing is re-embedded; the layout and map are reloaded into SQLite. At the
end of the run, any mapped clause that matches no indexed text is reported as a warning:

```
WARNING ... procedures: layer qos -> TS 24.501 v18.14.0 clause 6.2.9 matches no indexed chunks
```

Sub-clauses are included automatically, so the warning means the clause number is wrong, or the
spec failed to index.

### 3.6 Rules for whole series (`procedure_rules`)

Some layers are defined by a whole family of specs: every 38.4xx (NG-RAN interfaces: NG, Xn, F1, E1)
and 36.4xx (E-UTRAN interfaces: S1, X2) spec belongs to "RAN to core interface procedure". Instead of
repeating this for each spec, `specs.yaml` has a rule:

```yaml
procedure_rules:
  - specs: ["38.4*", "36.4*"]                 # spec number patterns; * = any characters, ? = one character
    exclude: ["38.47*"]                       # optional: patterns the rule does not apply to (F1 specs)
    layers: [RAN to core interface procedure] # same forms as "procedures": names, or {layer, clauses}
```

- A rule applies to every spec **listed in `series`** whose number matches. It does not download
  anything by itself: add e.g. `38.413` to `series` and the rule maps it.
- Rules **add to** a spec's own `procedures`, so a spec can still map some clauses to other layers.
- Patterns match the whole number: `38.4*` matches `38.413` and `38.473`, not `38.331`. `exclude`
  removes matches again: with `exclude: ["38.47*"]`, the F1 specs (38.472–38.474) are left out, because
  they belong to "CU-DU Split NGRAN Procedures" and are mapped there in their own entries.
- A rule maps the **whole spec**. For large specs (e.g. 38.413, about 500 pages) you get better sections
  by also giving `procedures` with clauses, or `layer_hints` (section 4.6) for the layer.

### 3.7 Meeting documents (`meetings`)

Specifications say what was decided and published. Meeting documents say what was decided recently,
why, and what is still being discussed. The `meetings` block selects them by working group, meeting,
work item and agenda item.

**Where they are.** Every meeting has a folder on the 3GPP server:

```
https://www.3gpp.org/ftp/<tsg_ran | tsg_sa | tsg_ct>/<group folder>/<meeting folder>/
    Docs/TDoc_List_Meeting_<group>#<n>.xlsx   one row per TDoc: title, source, type, agenda item,
                                              related work items (WIs), status, release, spec, CR number
    Docs/<TDoc>.zip                           the documents (S2-2610935.zip, C4-264374.zip, ...)
    Report/<...>Report<...>_v<n>.zip          the meeting report: per agenda item, every TDoc and its outcome
```

Group folders start with `WG<n>_` (`WG2_Arch`, `WG2_RL2`, `WG4_protocollars_ex-CN4`); the plenary
folders are `TSG_RAN`, `TSG_SA` and `TSG_CT`. Meeting folder names vary
(`TSGS2_177_Prague_2026-10`, `TSGR2_135bis`, `CT4_137_Prague-2026-10`, `TSGCT4_98e_meeting`), so you
give only the **meeting number**, the part after the first `_`: `177`, `135bis`, `137`, `98e`.

**The format:**

```yaml
meetings:
  base_url: https://www.3gpp.org/ftp/        # default
  statuses: [approved, agreed, endorsed]     # default TDoc statuses to fetch, for every selection
  max_tdocs: 300                             # default safety cap per meeting
  discussion_papers: true                    # default: also fetch discussion papers cited by a selected CR
  selections:
    - tsg: SA                                # RAN, SA or CT
      group: WG2                             # WG1 ... WG6, or TSG for the plenary
      meetings: ["176", "177"]               # one or more meetings of this group
      work_items: ["5GSAT*", "FS_6G_ARC"]    # "Related WIs" codes; * and ? are wildcards; any case
      agenda_items: ["20.1.2", "9.2"]        # agenda item numbers; "9.2" includes 9.2.1, 9.2.2, ...
      statuses: [approved, agreed, noted]    # optional: overrides the default
      types: [CR, pCR, "LS out"]             # optional: TDoc types; default all
      report: true                           # optional: also index the report sections (default true)
      layers: [session setup]                # optional: procedure layers these documents inform
      max_tdocs: 100                         # optional: overrides the default cap
```

**Work item sets.** When many selections share a long list of WI codes, define it once and refer to it:

```yaml
meetings:
  work_item_sets:
    5G_NR: [NR_newRAT-Core, NR_IAB, ...]
    5G_SECURITY: [5GS_Ph1-SEC, AKMA, ...]
  selections:
    - tsg: RAN
      group: WG2
      meetings: ["88", "89", "89bis"]
      work_item_sets: [5G_NR, 5G_SECURITY]   # added to work_items (if any)
```

**Meeting numbers that are not unique.** Some meetings have two folders with the same number, typically a
cancelled physical meeting and the electronic one actually held (`TSGR1_100b` and `TSGR1_100b_e`).
Give the **folder name** instead of the number for those: `meetings: ["99", "TSGR1_100b_e", "101"]`.
The crawler reports an ambiguous number with the folder names to choose from.

**Which TDocs are fetched.** For each meeting, a TDoc is fetched when:

1. its **status** is in `statuses` (and its type in `types`, if given), **and**
2. one of its **work items** matches `work_items`, **or** its **agenda item** matches `agenda_items`.

With neither `work_items` nor `agenda_items`, every TDoc with a wanted status is fetched (capped at
`max_tdocs`; a meeting has 500–2,500 TDocs).

**Generic TEI codes.** Many maintenance CRs carry only a generic code (`TEI15` … `TEI18`, "technical
enhancements and improvements" of that release) instead of a feature WI. `input/specs.yaml` has a set
`TEI` with these four codes, used by every selection. They are not 5G-specific, so they also bring in
LTE, IMS and other CRs of the same groups; remove `TEI` from a selection's `work_item_sets` to drop them.

**Discussion papers cited by CRs.** With `discussion_papers: true` (the default), every TDoc number
mentioned in a selected CR, pCR or draft CR (cover page, reason for change, …) is recorded in SQLite
(`tdoc_references`). After all meetings are processed, the cited TDocs whose type is `discussion` are
fetched and indexed **whatever their own status** (discussion papers are usually `noted`): they explain
why the CR was made. Their chunks say which CR cited them, e.g.
`TDoc S2-2610552 (discussion; SA2#176; …; status: noted; cited by S2-2610997) "…"`, they get the
procedure layers of the citing CR's selection, and their `selected` value in `tdocs` is 2.
Limits:
- Only TDocs that appear in a **crawled** meeting's TDoc list can be found (that is where their type and
  folder come from). Citations of other groups (`S4-…`, `R2-…` from an SA2 CR) or of meetings outside
  the configured ranges are counted in the log ("N other cited TDocs are in no crawled TDoc list") and
  skipped. Add those meetings to `meetings` to include them.
- One step only: TDocs cited by a discussion paper are not followed.
- Cited CRs (typically earlier revisions) are not fetched: they are superseded by the selected CR.

The statuses in the TDoc lists are: `approved`, `agreed`, `endorsed`, `noted`, `revised`, `postponed`,
`withdrawn`, `not treated`, and a few others. `revised` documents were replaced by a newer TDoc, which
has its own status, so you normally do not want them. `noted` documents are discussion papers and
proposals that were not agreed: useful background, but not decisions.

**How to find work item codes and agenda items.**

- Open the meeting's TDoc list (`Docs/TDoc_List_Meeting_…xlsx`) in a spreadsheet and look at the
  `Agenda item`, `Agenda item description` and `Related WIs` columns.
- Or open `TdocsByAgenda.htm` or the agenda in the meeting folder.
- After one run, every row of every crawled meeting's TDoc list is in SQLite (section 6.2), so you can
  query them:

  ```bash
  sqlite3 data/rag.sqlite "SELECT agenda_item, agenda_description, COUNT(*) FROM tdocs
      WHERE meeting_id = 'SA2#177' GROUP BY 1, 2 ORDER BY 1"
  sqlite3 data/rag.sqlite "SELECT related_wis, status, COUNT(*) FROM tdocs
      WHERE meeting_id = 'SA2#177' AND related_wis LIKE '%5GSAT%' GROUP BY 1, 2"
  ```

  Tip: start with a meeting and `statuses: [approved]` only, look at the counts, then widen.

**What is indexed.**

- **Each selected TDoc** (Word files in its zip). The first chunk is the **cover page**: for a CR,
  the reason for change, summary of change and consequences if not approved. The rest is the
  document's clauses. **Tracked changes are applied:** inserted text is kept and deleted text is
  dropped, so a CR's clauses read as the spec would after the change. Every chunk starts with the
  TDoc's metadata, e.g.
  `TDoc C4-264374 (CR; CT4#137; agenda item 20.48; WI 5GSAT_Ph4-CT; CR 2139 to TS 29.274; Rel-20; status: agreed) "Addition of Extended Bearer Quality of Service"`.
  TDocs that are slides or spreadsheets only (no Word file) are skipped with a warning.
- **The meeting report**, the zip in `Report/` with the highest version number. Only its sections for
  the selected agenda items, the sections that name a selected work item, and the sections that
  mention a selected TDoc are kept. These record each TDoc's discussion and outcome
  ("This was approved", "revised to S2-…").
- **The whole TDoc list** goes into the SQLite `tdocs` table, including documents that were not
  fetched, so status questions ("was S2-2610935 agreed?") can be answered from it.

**Re-runs.** The TDoc list is downloaded again on every run (it changes while a meeting is open).
TDocs never change (a revision gets a new number), so indexed TDocs are not fetched again. A new
report version replaces the old one in the index.

**Use in `explain`.** With `layers`, the fetched TDocs and the report become sources for those
procedure layers in every explanation, next to the mapped spec clauses. The prompt tells the model
that a TDoc is a proposal unless its status is approved, agreed or endorsed, and that a CR is part of
a spec only once it appears in a published version. Without `layers`, the documents are still in the
index (and in `standards-rag search`), but `explain` does not use them.

---

## 4. Filling in `input/spec_structure.yaml`

This file describes how 3GPP is organised and which spec defines each interface. It is loaded into
SQLite on **every** run, replacing the previous contents of those tables. The query pipeline will use
it later to answer questions like "which spec defines the messages on N11?".

### 4.1 Sections

| Key | Required | Used for |
|---|---|---|
| `nomenclature` | No | Reference text for people (and later for prompts). Not loaded into SQLite |
| `tsg_structure` | Yes | `tsg_structure` table |
| `series_map` | Yes | `series_map` table, and the default stage and WG of each spec |
| `spec_overrides` | No | Stage and WG for specific specs where the series default is wrong |
| `interface_map` | Yes | `interface_map` table; also given to the LLM by `explain` |
| `layer_hints` | No | Extra search terms per procedure layer, used by `explain` (section 4.6) |

The run stops with an error if a required key is missing.

### 4.2 `tsg_structure`

```yaml
tsg_structure:
  - tsg: CT                                   # required
    name: Core Network and Terminals          # optional
    wgs:
      - {wg: CT4, name: Core network protocols, focus: "5GC SBI (29.5xx), PFCP (29.244)"}
```

### 4.3 `series_map` and `spec_overrides`

```yaml
series_map:
  "29": {stage: 3, wg: CT4, focus: "Core network protocols"}   # key = series number, quoted
  "38": {stage: null, wg: RAN, focus: "NR and NG-RAN"}           # null = no single stage

spec_overrides:
  "29.512": {wg: CT3, stage: 3}
  "38.413": {wg: RAN3, stage: 3}
```

Each chunk is tagged with a **stage** and **working group** (WG). They are resolved in this order;
the first one found wins:

1. `stage` / `wg` on the spec's entry in `specs.yaml`
2. `spec_overrides` in this file
3. For the stage only: "Stage 1/2/3" in the spec's own title, for example "…; Stage 3"
4. `series_map` for the spec's series

### 4.4 `interface_map`

One entry per reference point and service. `interface` and `service` are required, and together
they must be unique. All other fields are optional.

```yaml
interface_map:
  - interface: N11
    service: Nsmf_PDUSession
    producer: SMF
    consumers: [AMF, V-SMF]             # list
    protocol: HTTP/2 SBI
    stage2_spec: TS 23.502              # write specs as "TS nn.nnn" so they match doc_id elsewhere
    stage3_spec: TS 29.502
    openapi: TS29502_Nsmf_PDUSession.yaml
```

The OpenAPI file name is shipped inside the spec ZIP. After a run, each spec's attachment names are
listed in `spec_registry.attachments`, which is a handy way to check the names (section 6.2).

### 4.5 When you change this file

- `tsg_structure`, `series_map`, `interface_map` and `layer_hints` are refreshed on the next run.
  No `--force` is needed.
- Stage and WG are stored on chunks when a spec is indexed. Specs that are already indexed keep their
  old values until you re-run with `--force` (section 8.3).

### 4.6 `layer_hints`

Layer names are often not the words the specifications use. "GTPU tunnel setup" is written as
"CN Tunnel Info" and "N4 Session Establishment" in TS 23.502. For each layer, `explain` searches the
mapped clauses for `<procedure> <layer name> <hints>`, so hints decide which text a section is based on.

```yaml
layer_hints:                                  # key = layer name from the layout (any case) or its id
  GTPU tunnel setup: "N3 tunnel, CN Tunnel Info, AN Tunnel Info, N4 Session Establishment, GTP-U"
  QoS: "QoS Flow, QoS rule, QFI, QoS Profile, Session-AMBR"
```

Use message names, information element names and terms copied from the specs. An unknown layer
name stops the run with an error. If a section of an explanation is built from the wrong clauses,
improving its hints (or its clause mapping) is the first fix to try.

---

## 5. Running the ingestion

### 5.1 The command

```bash
cd standards-rag                       # from the folder you cloned into
.venv/bin/standards-rag ingest 2>&1 | tee ingest.log
```

By default it reads `input/specs.yaml` and `input/spec_structure.yaml` and writes to `data/`. Run it
from the project folder, or pass the paths explicitly. `tee` keeps a copy of the console output; the
same messages are also stored in SQLite (`ingest_log`).

### 5.2 Options

| Option | Default | Meaning |
|---|---|---|
| `--specs PATH` | `input/specs.yaml` | Spec list |
| `--structure PATH` | `input/spec_structure.yaml` | Spec structure |
| `--data-dir PATH` | `data` | Where downloads, SQLite and LanceDB are stored |
| `--ollama-url URL` | `$OLLAMA_URL` or `http://localhost:11434` | Ollama server |
| `--embed-model NAME` | `$EMBED_MODEL` or `embeddinggemma` | Frozen choice (section 13). Must already be pulled in Ollama. The model is recorded in `data/lancedb/index.json` on first use; another model on the same data folder is refused (section 8.5) |
| `--embed-dim N` | `$EMBED_DIM` or 768 | Embedding vector size of the index: 768, EmbeddingGemma's native size. A model returning fewer dimensions is an error; one returning more is truncated. Changing it means a new data folder and re-embedding everything |
| `--batch-size N` | 32 | Chunks per embedding request |
| `--max-tokens N` | 800 | Maximum chunk size (tokens estimated as characters / 4) |
| `--min-tokens N` | 400 | A short last chunk of a clause is merged into the previous one if both fit |
| `--no-embed` | off | Download, parse and fill SQLite only. Fast; useful to check a new spec list |
| `--skip-rfcs` | off | Do not fetch RFCs on this run |
| `--skip-meetings` | off | Do not crawl the meeting documents (section 3.7) on this run |
| `--force` | off | Re-process documents even if they are unchanged |

Recommended first run with a new, long spec list: check it quickly without embedding, then run for real.

```bash
.venv/bin/standards-rag ingest --no-embed --skip-rfcs     # minutes: finds wrong versions and parse problems
.venv/bin/standards-rag ingest                            # downloads are reused; now embeds everything
```

### 5.3 What happens, in order

```
load spec_structure.yaml  -> SQLite tsg_structure, series_map, interface_map
for each spec in specs.yaml:
    download ZIP (or reuse it)   -> data/raw/3gpp/<series>_series/<spec>/<file>.zip
    skip if already indexed and unchanged
    extract Word file + attachments -> data/raw/3gpp/.../<file>/
    parse clauses + References list
    chunk, find cross-references -> data/parsed/<doc>.jsonl, SQLite (status "parsed")
    embed and write to LanceDB   -> SQLite status "indexed"
for each meeting of each meetings.selections entry:
    find the group folder and the meeting folder on the server
    download the TDoc list (every run)       -> data/raw/meetings/<tsg>/<group>/<meeting>/
    store all its rows in SQLite (tdocs)     ; select TDocs by status, work item, agenda item
    for each selected TDoc not yet indexed:  download <TDoc>.zip, parse (tracked changes applied),
                                             chunk, embed, store
    download the latest report zip; keep the matching agenda sections; chunk, embed, store
    record the selection's procedure layers for these documents
    record the TDoc numbers each selected CR mentions          -> SQLite tdoc_references
if discussion_papers: fetch the cited TDocs of type "discussion" (any status) from their meeting folder,
    parse, chunk, embed, store; give them the citing selection's layers
collect RFCs cited by all registered specs, most-cited first
for each RFC not yet indexed:
    read https://www.rfc-editor.org/info/rfc<n>, follow the .txt link -> data/raw/ietf/rfc<n>.txt
    parse, chunk, embed, store (same as above)
rebuild the full-text and metadata indexes in LanceDB
print a summary; list failures (exit code 1 if any document failed)
```

Expected durations on a MacBook Pro M5 Pro, measured:

| Step | Time |
|---|---|
| Download and parse one large spec (e.g. TS 23.502, 17 MB Word file) | A few seconds |
| Embedding | About 20 chunks per second, so about 1,200 chunks per minute |
| Large spec (23.501: 1,300 chunks, 24.501: 2,900 chunks) | 1–3 minutes each |
| One RFC | 1–2 s for requests (rate-limited) plus embedding; large RFCs have several hundred chunks |
| One meeting | About 10 requests for folders, TDoc list and report, plus one per TDoc. SA2#177 and CT4#137 with 9 TDocs: 1.5 minutes (measured). 300 TDocs: roughly 10–30 minutes (estimate), depending on size: a CR that carries whole spec clauses can be 100+ chunks |

Before running, use `--no-embed` to see the chunk count of each spec, and divide by about 1,200 to
estimate minutes.

### 5.4 Interrupting and re-running

- Ctrl-C is safe. Each document is committed separately. On the next run, finished documents are
  skipped and the interrupted one is redone.
- Re-runs are incremental:
  - A ZIP or RFC text already on disk is reused if its sha256 matches the manifest. Delete a file to force a re-download.
  - A document already `indexed` with the same sha256 is skipped.
  - RFCs already `indexed` are skipped without contacting the RFC Editor.
- Keep the Mac awake during long runs. If it sleeps, the run pauses, and open connections can be reset
  (you will see `transport error … retrying` warnings). Run on AC power and prevent idle sleep:
  `caffeinate -i .venv/bin/standards-rag ingest 2>&1 | tee ingest.log`
- Do not run two `ingest` commands on the same `--data-dir` at the same time.
- Avoid embedding while a large LLM is answering in Ollama; on a 24 GB machine they compete for memory.

### 5.5 Sample traces and logs (optional): `input/traces.yaml`

Packet captures and NF logs of real call flows are listed in their own file, `input/traces.yaml`, not in
`specs.yaml`, and indexed with their own command. You never have to run it; specs and meetings work without it.

```bash
.venv/bin/standards-rag ingest-traces                              # input/traces.yaml
.venv/bin/standards-rag ingest-traces --traces ~/lab/traces.yaml   # another list
.venv/bin/standards-rag ingest-traces --prune                      # also remove traces no longer listed
.venv/bin/standards-rag ingest-traces --no-embed                   # convert only, look at data/parsed/
```

Options as for `ingest`: `--data-dir`, `--embed-model`, `--embed-dim`, `--force` (re-convert unchanged
files), `--max-tokens`, `--min-tokens`, `--batch-size`.

**Prerequisite for captures:** tshark, part of Wireshark (`brew install --cask wireshark`). It is found
on `PATH`, in `/Applications/Wireshark.app/Contents/MacOS/`, or via `tshark:` in the file or the
`TSHARK` environment variable. Logs do not need it.

**The file:**

```yaml
procedure_layout: 3gpp-procedure-layout.md   # needed only for `procedures`
# tshark: /Applications/Wireshark.app/Contents/MacOS/tshark
# display_filter: "ngap || nas-5gs || pfcp"   # default: 3GPP signalling, see below
traces:
  - path: ../data/pcap/free5gc.pcap          # file, folder (recursive) or glob; relative to this file
    title: free5GC UE registration and PDU session establishment
    network: free5GC v3.0 lab                # optional: where it was captured
    release: Rel-15                          # optional
    description: Initial registration ...    # optional
    procedures: [registration, session setup]   # optional: layers of the procedure layout
    nodes: {10.200.200.1: SMF, 10.200.200.101: UPF}   # optional: "ip" or "ip:port" -> name
    decode_as: ["tcp.port==7777,http2"]      # optional: tshark -d, for protocols on unusual ports
    display_filter: "ngap || nas-5gs"        # optional: overrides the default
    max_messages: 2000                       # optional cap per capture
  - path: ~/traces/amf.log
    type: log                                # auto (default) | pcap | log
    include: ["\\[gmm\\]", "Registration"]   # logs: keep only lines matching one of these regexes
    max_lines: 20000                         # optional cap per log
```

- A file ending in `.pcap`, `.pcapng` or `.cap` (optionally `.gz`) is a capture; any other file is a log.
  A folder or glob takes only the captures in it, unless the entry says `type: log`.
- Each file is one document, `Trace <file name>` or `Log <file name>`, so file names must be unique.
- **Re-runs** skip a file when neither it nor its settings changed (title, nodes, filter, …). Changing
  only `procedures` updates the mapping without re-converting.

**What a capture becomes** (one document, chunked and embedded like any other):

1. **Overview**: title, network elements, message counts per protocol, description.
2. **Call flow**: one row per signalling message: frame, time, from, to, protocol, message, e.g.
   `15 | 1.224 | gNB | AMF | NGAP/NAS-5GS | InitialUEMessage, Registration request`.
3. **One section per message**: the decoded content. For NGAP, NAS, PFCP, GTPv2, Diameter, … the tshark
   protocol tree, shortened (bit patterns, lengths, spare bits and wrapper nodes removed; long hex values
   replaced by their size; NAS with null ciphering is decoded). For SBI (HTTP/2): method, path, status,
   main headers and the JSON body; each response is labelled with its request
   (`201 Created (response to POST /nausf-auth/v1/ue-authentications)`).

The default display filter keeps 3GPP signalling: NGAP, S1AP, X2AP, XnAP, F1AP, E1AP, NAS (5GS and EPS),
NR/LTE RRC, PFCP, GTPv2, GTP-C, Diameter, SIP and SBI (HTTP/2 headers and data). User-plane GTP-U
packets, TCP/SCTP control and everything else are left out.

**Network element names.** AMF and gNB (NGAP port 38412), MME and eNB (S1AP 36412), gNB-CU/DU (F1AP
38472) are named from the SCTP port; an SBI server is named from its service path (`/nausf-auth/…` →
AUSF); an SBI client from a 3GPP-style `User-Agent` (`SMF-…`). Name the rest with `nodes`; otherwise
they show as `address:port` (SBI clients on one host use a new port per connection).

**A log** becomes an overview plus its lines (filtered by `include`), split into chunks of consecutive lines.

**Use in `explain` and search.** Chunks start with e.g.
`Trace free5gc.pcap (example packet capture, not normative; free5GC v3.0 lab; Rel-15) "…"`.
With `procedures`, the trace is a source for those layers in every explanation. The prompt tells the
model that traces are examples from one implementation: to illustrate the message sequence and real
values, never to state what the specifications require.

**Privacy.** Captures and logs often contain subscriber identities (IMSI/SUPI, IMEI, MSISDN) and keys.
They are stored as decoded text in `data/parsed/`, SQLite and LanceDB on this machine. Anonymise
captures before listing them if the index will be shared (e.g. with Wireshark's or TraceWrangler's tools).

---

## 6. Checking the results

### 6.1 Summary

```bash
.venv/bin/standards-rag stats
```

Example output (your numbers will differ):

```json
{
  "documents": [
    {"source_type": "3gpp_spec", "status": "indexed", "docs": 4, "chunks": 6422},
    {"source_type": "ietf_rfc",  "status": "indexed", "docs": 59, "chunks": 9000}
  ],
  "xref_edges": 12000, "references": 383, "interfaces": 15, "errors": 0
}
```

A document left with status `parsed` was parsed but not embedded: Ollama was down, the run used
`--no-embed`, or the run was interrupted. Run `ingest` again to finish it.

### 6.2 Looking inside SQLite

```bash
sqlite3 -header -column data/rag.sqlite
```

```sql
-- what is indexed
SELECT doc_id, version, release, stage, wg, chunk_count, status, title FROM spec_registry;

-- which spec defines what (the "covers" tags from specs.yaml), e.g. everything about handover
SELECT doc_id, wg, covers FROM spec_registry WHERE covers LIKE '%handover%';

-- OpenAPI / ABNF files shipped with each spec
SELECT doc_id, attachments FROM spec_registry WHERE source_type = '3gpp_spec';

-- errors and warnings from all runs
SELECT ts, level, doc_id, message FROM ingest_log WHERE level != 'INFO' ORDER BY id DESC LIMIT 20;

-- which other specs/clauses does TS 23.502 §4.3.2.2.1 point to?
SELECT to_doc, to_clause, count FROM xref_edges
WHERE from_doc = 'TS 23.502' AND from_clause = '4.3.2.2.1' AND kind != 'self' ORDER BY count DESC;

-- which clauses of other specs point at TS 29.502?
SELECT from_doc, from_clause, to_clause FROM xref_edges WHERE to_doc = 'TS 29.502' LIMIT 20;

-- the References list of a spec
SELECT ref_no, target_doc, kind, text FROM doc_references WHERE doc_id = 'TS 29.502';

-- most-cited RFCs
SELECT target_doc, COUNT(*) n FROM doc_references WHERE kind = 'rfc' GROUP BY 1 ORDER BY n DESC LIMIT 15;

-- downloads that failed
SELECT url, http_status, status FROM manifest WHERE status != 'ok';

-- crawled meetings, and the TDocs selected for indexing
SELECT meeting_id, tdoc_count, selected_count, report_url FROM meetings;
SELECT tdoc, type, status, agenda_item, related_wis, spec, cr, title FROM tdocs WHERE selected = 1;

-- what happened to a TDoc (works for every TDoc in a crawled meeting, fetched or not)
SELECT tdoc, status, revised_to, revision_of, agenda_item FROM tdocs WHERE tdoc = 'S2-2610935';
```

### 6.3 Looking at the chunks

Each document's chunks are also written as JSON lines (without vectors), for example
`data/parsed/TS_23.502_v18.14.0.jsonl`:

```bash
grep '"clause_path": "4.3.2.2.1"' data/parsed/TS_23.502_v18.14.0.jsonl | head -3 | python3 -m json.tool
```

### 6.4 Trying a search

```bash
.venv/bin/standards-rag search "When does the AMF include GEO Satellite ID in CreateSMContext?"
.venv/bin/standards-rag search "PDU session establishment reject causes" -k 8 \
    --where "doc_id = 'TS 24.501' AND release = 'Rel-18'"
.venv/bin/standards-rag search "HTTP/2 stream states" --where "source_type = 'ietf_rfc'"
```

This is a plain vector search to check the index. Hybrid search with reranking will be part of the
query pipeline. `--where` takes a SQL-style filter on any chunk column (section 11.2). The results are
followed by the run statistics (section 7.2): total run time and the tokens used to embed the query.

---

## 7. Explaining a procedure

### 7.1 The command

```bash
.venv/bin/standards-rag explain "UE requested PDU session establishment" --release Rel-18 -o pdu.md
.venv/bin/standards-rag explain "Initial registration" --layer "mobility management procedure"
```

Ollama must be running with both the embedding model and the LLM (section 2.1). Run `ingest` at
least once after setting up `procedure_layout` and `procedures` (section 3.5).

| Option | Default | Meaning |
|---|---|---|
| `procedure` (argument) | | The procedure to explain, in words the specs use, e.g. "UE requested PDU session establishment", "AN Release", "Xn based inter NG-RAN handover". Keep it to one procedure or topic: the text is part of every layer's search and of the judge's question |
| `--release Rel-18` | all releases | Use only chunks of this release |
| `--layer NAME` | all layers | Explain only this layer and the layers under it (faster) |
| `-o FILE` | stdout | Write the Markdown to a file |
| `--llm-model NAME` | `$LLM_MODEL` or `qwen3:4b-instruct-2507-q4_K_M` | Frozen choice (section 13). Any Ollama chat model; a thinking model would add `<think>` text to the output |
| `-k N` | 6 | Sources retrieved per layer |
| `--max-distance X` | 1.0 | A layer whose nearest mapped chunk is further than this is reported "No relevant text found" without an LLM call. Lower it (e.g. 0.85) to skip more unrelated layers |
| `--no-judge` | off | Skip the relevance check (always-applicable layers) and the applicability call (selective layers). Faster, less reliable |
| `--reranker MODEL` | `$RERANKER` or `BAAI/bge-reranker-v2-m3` | Frozen choice (section 13). Re-orders the `--rerank-candidates` retrieved chunks with this local Hugging Face cross-encoder and keeps the best `-k`. `Qwen/Qwen3-Reranker-0.6B` also works |
| `--no-rerank` | off | Keep the hybrid search order: about 1 minute faster, less precise |
| `--rerank-candidates N` | 30 | Chunks retrieved per layer before reranking |
| `--hints FILE` | `input/procedure_hints.yaml` | Curated search terms and clauses per procedure family and layer (section 7.5) |
| `--no-expand` | off | Search each layer only for the procedure text: no curated or LLM-suggested terms |
| `--no-refs` | off | Do not add the clauses that the best retrieved clauses cite |
| `--num-ctx N` | 8192 | LLM context window (tokens) |
| `--data-dir`, `--ollama-url`, `--embed-model` | | As for `ingest` |

Progress is printed per layer. A full explanation takes about 4 minutes on a MacBook Pro M5 Pro
(two LLM calls per explained layer, three when a section is regenerated, plus about 2 s of reranking per
layer); about 3 minutes with `--no-rerank`.

### 7.2 What the output looks like

The Markdown output always has this structure:

1. **Title, release, model and time.**
2. **Layout coverage table:** one row per leaf layer, with its section number, applicability and status.

   | Applicability | Meaning |
   |---|---|
   | Always | The layer is not marked `[selective]`: it takes part in every system procedure |
   | **Applicable** | Selective layer, decided applicable to this procedure |
   | **Not applicable** | Selective layer, decided not applicable: the indexed specifications do not show it taking part (see section 7.4) |
   | Undetermined | Selective layer that could not be decided: no spec mapped, no indexed text, or the sources were unclear |

   | Status | Meaning |
   |---|---|
   | Explained | A section was written from the retrieved sources |
   | Not applicable | Selective layer decided not applicable; the section gives the reason |
   | Not found in the retrieved text | An always-applicable layer whose description was not found in the retrieved text: improve its clause mapping or hints |
   | No relevant text found | Mapped, but the nearest text is too far away (`--max-distance`), or the mapped clauses have no text in the requested release |
   | No specification mapped | No spec in `specs.yaml` covers this layer |

3. **Selectively applicable layers:** one line per selective layer, e.g.
   `5 Charging procedures: Applicable to this procedure. The SMF … [12]` or
   `6 Legal intercept procedures: Not applicable, according to the indexed specifications. …`
4. **One heading per layer of the layout,** numbered by its position (`2.2.1.1 Session setup`).
   Every explained leaf layer has the same fields:
   **Purpose**, **Network functions and interfaces**, **Message flow** (`sender -> receiver: message
   (parameters)`), **Mechanisms** (features of the layer the procedure relies on), **Key parameters and
   conditions** (mandatory / optional / conditional), **Specifications** (Stage 2 and Stage 3 with clauses),
   and **Release and implementation notes**, followed by the search terms used for the layer. Other layers
   state their status, which clauses were searched and with which terms. A selective layer's section starts with its applicability
   line; it has the explanation fields only when it is applicable.
5. **Sources:** one numbered list for the whole document (`[12] TS 23.502 v18.14.0 (Rel-18) §4.16.4
   SM Policy Association Establishment, step 1`), and `[IM]` for the interface map.
6. **Run statistics:** the total run time, counted from program start, and the tokens used, as a table
   per stage: each LLM role (search-term expansion, relevance judge, applicability, section writer),
   embedding and reranking, with calls, input tokens, output tokens and time spent in that model.
   Ollama reports the LLM and embedding tokens; the reranker counts the tokens of the query-passage pairs
   it scores. Embedding and reranking have no output tokens, and the LLM is a non-thinking model, so
   there are no reasoning tokens. A one-line summary is also printed to stderr. For example, one layer:

   | Stage | Calls | Input tokens | Output tokens | Time (s) |
   |---|---:|---:|---:|---:|
   | Embedding | 8 | 109 | 0 | 0.1 |
   | Reranking | 7 | 69,455 | 0 | 4.5 |
   | LLM: section writer | 2 | 6,866 | 2,376 | 34.4 |
   | **Total** | **17** | **76,430** | **2,376** | **39.0** |

   Reranking accounts for most input tokens (30 or more candidates of up to 1,024 tokens per layer), but
   it runs locally and quickly; the LLM's input and output tokens drive the run time.

See `docs/examples/pdu-session-establishment.md`.

### 7.3 How each section is produced, and the checks applied

For each leaf layer:

1. **Scope.** The clauses mapped to the layer or its parents (`procedure_map` in SQLite).
2. **Expand.** A procedure rarely shares words with the clauses that describe how a layer supports it
   ("voice call" never appears next to PUSCH slot aggregation). So each layer also gets up to 5 search
   terms: from `input/procedure_hints.yaml` when the procedure matches an entry for this layer (section
   7.5), otherwise suggested by the LLM ("which mechanisms of this layer does the procedure rely on?").
   `--no-expand` turns this off.
3. **Retrieve.** Hybrid search (vector + full text, merged by reciprocal rank fusion) within that scope,
   leaving out the clauses of a spec that never explain a procedure but match many queries (clauses 1–3:
   scope, references, definitions; change history):
   `<procedure> <layer> <layer_hints>` for the top `--rerank-candidates` chunks (30), and each search term
   for 10 more. Curated clauses add 3 chunks each, even outside the layer's scope. The result lists are
   merged by reciprocal rank fusion into 30 candidates.
4. **Rerank.** The cross-encoder reranker (`--reranker`, default `BAAI/bge-reranker-v2-m3`) scores each
   candidate against `<procedure> <layer> <layer_hints>`, and also against the search term that found it
   (curated clauses: every term), and keeps its best score: a mechanism clause rarely mentions the
   procedure. The best `-k` (6) are kept. Then the clauses that
   the 3 best hits cite (from `xref_edges`, e.g. "see clause 12"; only hits scoring at least 0.5, only
   clauses inside the layer's scope) are scored too, and the best `-k` of both are kept (`--no-refs` turns
   this off). These become the numbered sources, each labelled with its stage. With `--no-rerank` the top
   `-k` merged results are used as they are.
5. **Gate.** No mapping → "No specification mapped" (selective: applicability undetermined). Nearest
   chunk further than `--max-distance` → "No relevant text found" (selective: not applicable). Then one
   short LLM call:
   - **Selective layers:** the **applicability** call answers `APPLICABLE: <reason>` or
     `NOT_APPLICABLE: <reason>`, judging whether this procedure triggers, uses or relies on the layer,
     including the layer's function for the session or service the procedure sets up.
     Not applicable → the section is the verdict and reason only.
   - **Other layers:** the **relevance judge** answers yes/no: do the sources describe the part this
     layer plays in the procedure, either steps it performs or a mechanism the procedure relies on (the
     search terms are given to it as such mechanisms)? Layers with curated hints (section 7.5) skip this
     call: the entry already says the layer takes part, and the writer can still reply that the sources do
     not cover it. It
     answers no only for text with no bearing on the procedure (reference lists, change history,
     definitions, unrelated procedures). "No" → "Not found in the retrieved text". These layers are never called "not
     applicable": a "no" means retrieval missed the text.
6. **Write.** One LLM call (LangChain: prompt → `ChatOllama` → text) writes the section in the fixed
   format, from the sources and the interface-map rows relevant to them; the search terms are given as
   mechanisms to look for in the sources (names must still come from the sources, step 7).
7. **Check names.** Every spec number, clause number, service operation (`Nsmf_…`), message name
   (`REGISTRATION REQUEST`, CamelCase, Hyphen-Case) and every message in a `sender -> receiver:` line
   must appear in the sources or the interface map. If not, the section is **regenerated once** with
   the offending names. Lines still naming them are **removed**, other mentions are marked
   `[unverified: …]`, and a `_Check: …_` line under the section lists them.
8. **Check citations.** Section-local `[n]` are renumbered into the global source list; citations to
   sources that do not exist are removed and counted at the end.

The prompts are in `src/standards_rag/prompts.py`.

### 7.4 How to read the output, and its limits

The output is a structured starting point, written by a small local model (qwen3 4B). It is **not**
verified by an expert.

- The checks catch **invented names**. They do not catch a **real name used wrongly**: a message sent
  in the wrong direction, a real parameter called mandatory when it is optional, or a step that belongs
  to a different procedure. Always open the cited clauses.
- A section is only as good as its sources. If a section talks about the wrong thing (for example
  L2TP instead of the N3 tunnel), improve the layer's clause mapping (section 3.5) or its hints
  (section 4.6).
- **"Not applicable" is decided only from the indexed specifications.** If a selective layer is defined
  mainly in specs you have not indexed, the verdict can be wrong. With the sample `specs.yaml`,
  charging and lawful intercept come out "not applicable" for PDU session establishment, because
  PDU session charging is in TS 32.255 and lawful interception in TS 33.127/33.128, which are not
  indexed (TS 23.502 §4.3.2.2.1 itself does not mention either). To decide these layers properly,
  index the specs that define them and map them to the layer, e.g.:

  ```yaml
  - number: "32"
    specs:
      - spec: "32.255"                    # 5G data connectivity domain charging
        version: "<pick from the archive>"
        procedures: [charging procedures]
  - number: "33"
    specs:
      - spec: "33.128"                    # lawful interception: protocol and procedures
        version: "<pick from the archive>"
        procedures: [legal intercept procedures]
  ```

  The output carries a note saying this whenever a layer is reported not applicable.
- Applicability and relevance are judged by the same small model. They can be wrong in both directions;
  `--no-judge` skips both calls (selective layers are then decided only by whether the section writer
  finds a description).
- Each section sees at most `-k` chunks (about 4,000 tokens). Long procedures (TS 23.502 §4.3.2.2.1 has
  more than 25 steps) are covered only by the chunks most similar to the layer.
- LLM-suggested search terms vary from run to run and can be off target. The judge and the writer are
  told the terms are mechanisms the procedure relies on, so a wrong suggested term can let a section
  through that describes an unrelated mechanism. Curated terms (section 7.5) avoid this for the procedures
  you care about; `--no-expand` turns expansion off.

### 7.5 Curated procedure hints (`input/procedure_hints.yaml`)

For procedure families you explain often, list per layer the mechanisms an expert would look for, and
the clauses that describe them. An entry applies when one of its `match` words occurs in the procedure
text; its layers then use these terms instead of LLM suggestions, and its clauses are always offered to
the reranker, even when they lie outside the layer's mapped specs.

```yaml
voice call:
  match: [voice, vonr, volte, mmtel, ims call]
  layers:
    physical layer access setup and MAC setup procedures:
      terms: [PUSCH repetition type A, slot aggregation pusch-AggregationFactor, configured grant, TTI bundling]
      clauses: ["TS 38.214 §6.1.2.1", "TS 38.321 §5.8", "TS 36.321 §5.4.2.1", "TS 38.300 §19"]
    ims service layer procedures:
      terms: [P-CSCF, SIP INVITE, originating session, preconditions]
      clauses: ["TS 23.228 §5.6", "TS 24.229 §5.2"]
```

Layers are named as in the layout file; use a path ending (`control path > event exposure`) when a name
is not unique. `explain` stops with an error naming the layer if one does not resolve. Terms work best
in the specs' own words (IE names such as `pusch-AggregationFactor` also hit the full-text index).
The file is read on every run; no `ingest` is needed. `layer_hints` (section 4.6) are different: they
apply to every procedure and are added to the layer's main query.

---

## 8. Common tasks

### 8.1 Add specs

Add them to `specs.yaml` and run `ingest`. Only the new specs, and any RFCs they newly cite, are processed.

### 8.2 Move a spec to a newer version

Change the `version` and run `ingest`. The new version is indexed **next to** the old one, because
chunks are keyed by spec and version. That is intentional, so releases can be compared. To drop the
old version from both stores:

```bash
.venv/bin/python - <<'EOF'
import sqlite3, lancedb
doc, ver = "TS 23.502", "18.12.0"          # <- the version to remove
lancedb.connect("data/lancedb").open_table("chunks").delete(f"doc_id = '{doc}' AND version = '{ver}'")
c = sqlite3.connect("data/rag.sqlite")
for t, cols in [("spec_registry", "doc_id, version"), ("doc_references", "doc_id, version"),
                ("xref_edges", "from_doc, from_version")]:
    a, b = cols.split(", ")
    c.execute(f"DELETE FROM {t} WHERE {a} = ? AND {b} = ?", (doc, ver))
c.commit()
EOF
```

Removing a spec from `specs.yaml` does not delete it from the stores either; use the same snippet.

### 8.3 Re-process everything

Do this after changing `spec_overrides`/`series_map` (stage and WG on chunks), after changing chunk
sizes, or after updating the parser code:

```bash
.venv/bin/standards-rag ingest --force
```

Downloads are still reused. Everything is re-parsed and re-embedded, which takes as long as the first run.

### 8.4 Start from scratch

```bash
rm -rf data/lancedb data/rag.sqlite data/parsed    # keep data/raw to avoid re-downloading
.venv/bin/standards-rag ingest
```

Deleting `data/rag.sqlite` also deletes the download manifest, so files in `data/raw` are downloaded
again (they are not trusted without the manifest's checksum). To keep the downloads, delete only
`data/lancedb` and `data/parsed` and run with `--force`.

### 8.5 Use a different embedding model

Vectors from different models (or different `--embed-dim` sizes) cannot be mixed: the model is recorded
in `data/lancedb/index.json`, and a run with another model on the same folder stops with an error. Use a new
data folder, and pass the same model and size to `search` and `explain`:

```bash
ollama pull bge-m3
.venv/bin/standards-rag ingest --embed-model bge-m3 --data-dir data-bge
.venv/bin/standards-rag search "..." --embed-model bge-m3 --data-dir data-bge
```

### 8.6 Shrink the vector index (`compact`)

LanceDB keeps a new version of the table on every write (two per document) and each version file lists every
data file, so without cleanup `data/lancedb` grows far beyond the data (168 GB for 3.2 GB of chunks after
38,000 TDocs). `ingest` and `ingest-traces` therefore merge small files and delete old versions every 500
documents and before building the indexes at the end. To do it by hand, for example after a run that was
interrupted or made with an older version of this code:

```bash
.venv/bin/standards-rag compact          # refuses to run while ingest, search or explain is running
```

About 15 s for 700,000 chunks. Only the latest version is kept, so no other process may use the index meanwhile.

### 8.7 Run on another machine or server

Copy the project folder without `.venv` and `data`, then follow section 2. To use a remote Ollama,
pass `--ollama-url http://host:11434` or set `OLLAMA_URL`.

---

## 9. Troubleshooting

| Symptom | Cause and fix |
|---|---|
| `Connection refused` / `ConnectError` at start | Ollama is not running. Start it (`ollama serve` or the app), or use `--no-embed` |
| `Ollama has no model 'embeddinggemma'` | `ollama pull embeddinggemma` |
| `data/lancedb was indexed with X, not Y` | The data folder was built with another embedding model. Pass `--embed-model X`, or see section 8.5 |
| `not in archive (HTTP 403); available: …` | That version does not exist. Pick one from the list (section 3.2). The archive answers 403, not 404, for missing files |
| `archive folder … returned HTTP 403/404` | The spec number is wrong, or the spec is not in `<series>_series`. Check the folder in a browser |
| Every 3GPP request returns 403 | The site sometimes refuses requests (a plain `curl` was refused once during development). Wait and retry, keep a descriptive `crawler.user_agent`, and raise `min_interval_s` if you are being throttled |
| `version field above 35 cannot be encoded` | Typing error in the version; no field can exceed 35 |
| `spec X is listed under series Y` | Move the spec to the right series block |
| `contains no Word document` | Unusual ZIP layout. Look in `data/raw/3gpp/.../<file>/` and report it |
| `.doc file; install LibreOffice` | Old spec in binary Word format and no converter found. Install LibreOffice |
| `RFC n: info page returned HTTP 404` | The number in the spec is not a real RFC (often a typo in the spec). Add it to `rfc.exclude` |
| `no sections found in the text` for an RFC | Very old RFC with non-standard layout. Add it to `rfc.exclude` |
| `LanceDB table has N-dim vectors but the embedder returns M` | You switched embedding model on an existing data folder. See section 8.5 |
| `data/lancedb` grows to tens or hundreds of GB | Old table versions. Stop the run (Ctrl-C), run `standards-rag compact`, restart (section 8.6) |
| Run is slow | Embedding is the slow part. Check `ollama ps`; use `--no-embed` to plan, cap `rfc.max_rfcs` |
| Status stuck at `parsed` | Embedding did not finish. Run `ingest` again |
| `unknown procedure layer 'x'; valid layers: …` | A `procedures` entry, `procedure_rules` layer or `layer_hints` key names a layer that is not in the layout file. Copy the name from the list (without `[selective]`) |
| `procedure_rules entry N needs 'specs' (patterns) and 'layers'` | Each rule needs both lists |
| A rule does not map a spec | The spec is not listed under `series`, or the pattern does not match the whole number (`38.4*`, not `38.4`) |
| `spec X lists procedures but 'procedure_layout' is not set` | Add `procedure_layout: 3gpp-procedure-layout.md` to `specs.yaml` |
| `procedures: layer … matches no indexed chunks` (warning) | Wrong clause number in `procedures`, or the spec was not indexed |
| `explain`: `no procedure layout loaded` | Run `ingest` once after adding `procedure_layout` |
| `explain`: every layer "No specification mapped" | `procedures` missing in `specs.yaml`, or `ingest` not re-run after adding them |
| `explain`: model not found / connection error | `ollama pull qwen3:4b-instruct-2507-q4_K_M`, and check Ollama is running |
| `lance error: Not found: …/chunks.lance/data/….lance` during `explain` or `search` | An `ingest` running at the same time compacted the table under the reader. Nothing is damaged: run the command again after `ingest` finishes |
| `explain`: a section is about the wrong topic | Improve the layer's clauses (section 3.5) or `layer_hints` (section 4.6) |
| `meetings.selections[n]: 'tsg' must be one of RAN, SA, CT` / `'group' must be WG1, …` | Use `tsg: SA` and `group: WG2` (not `SA2`); `group: TSG` for the plenary |
| `no unique folder for 'WG7_'` | That working group does not exist under the TSG; the message lists the folders |
| `no meeting folder for meeting '178'; meetings with similar numbers: …` | Use the number exactly as in the folder name (`135bis`, `98e`); see the list |
| `no TDoc list spreadsheet in Docs/` | Very old meetings, or a meeting not yet started, have no TDoc list; the crawler needs it |
| `<TDoc>.zip not found in Docs/ or the inbox folders` | The document was never uploaded (common for withdrawn or late documents) |
| `N TDocs selected, only the first 300 are fetched` | Narrow `work_items`/`agenda_items`/`statuses`, or raise `max_tdocs` |
| `no Word file in <TDoc>.zip` (warning) | The TDoc is slides or a spreadsheet; it is not indexed |
| `no report zip in the Report folder` (warning) | The meeting has no report yet; TDocs are still indexed |

Exit codes: 0 = everything succeeded; 1 = at least one document failed (listed at the end; other
documents were still processed).

---

## 10. Code structure

```
standards-rag/
├── input/
│   ├── specs.yaml               what to crawl, and the procedure layers of each spec (section 3)
│   ├── spec_structure.yaml      TSG/WG structure, series map, interface map, layer hints (section 4)
│   ├── traces.yaml              optional: local packet captures and logs to index (section 5.5)
│   ├── 3gpp-procedure-layout.md the procedure layout: sections of every explanation (section 3.5)
│   └── procedure_hints.yaml     curated search terms and clauses per procedure family (section 7.5)
├── src/standards_rag/
│   ├── cli.py                   commands: ingest, ingest-traces, stats, search, explain
│   ├── pipeline.py              orchestration: crawl → parse → chunk → embed → store, skip logic,
│   │                            loading and checking the procedure map
│   ├── config.py                loads and validates the YAML files and procedure mappings
│   ├── layout.py                parses the procedure layout outline into a tree of layers
│   ├── explain.py               the procedure explainer: scope, expand, retrieve, rerank, gate, write,
│   │                            check, render
│   ├── usage.py                 run statistics for search and explain: run time, tokens per stage
│   ├── prompts.py               LLM prompts for the explainer (section writer, relevance judge,
│   │                            applicability, search-term expansion)
│   ├── versions.py              3GPP version codes, file and folder names, TS vs TR
│   ├── http.py                  polite HTTP client: rate limit per host, retries, atomic downloads
│   ├── crawl.py                 fetch_spec (3GPP archive) and fetch_rfc (RFC Editor)
│   ├── meetings.py              meeting folders, TDoc lists, TDoc selection, report choice
│   ├── parse_spec.py            .docx → clauses, blocks, References list; TDocs and reports with
│   │                            tracked changes applied; safe ZIP extraction
│   ├── parse_rfc.py             RFC .txt → sections and blocks
│   ├── traces.py                traces.yaml; captures (via tshark) and logs → documents; ingest-traces
│   ├── chunk.py                 clause-aware chunking and chunk records
│   ├── xref.py                  cross-reference extraction from chunk text
│   ├── embed.py                 Ollama /api/embed client
│   ├── store_lance.py           LanceDB table, replace-by-document, FTS and scalar indexes
│   ├── store_sqlite.py          SQLite schema and access, log handler
│   └── models.py                dataclasses: Block, Section, Reference, DocMeta, ParsedDoc
├── bench/                       model comparison harness (section 13, bench/README.md)
├── docs/examples/               example explain output
├── tests/                       unit tests (no network needed)
└── data/                        created by the first run (git-ignored)
    ├── raw/3gpp/<series>_series/<spec>/<file>.zip   and extracted folder
    ├── raw/ietf/rfc<n>.txt
    ├── raw/meetings/<tsg>/<group folder>/<meeting folder>/   TDoc list, Docs/, Report/
    ├── parsed/<doc>.jsonl                           chunks without vectors, for inspection
    ├── rag.sqlite
    └── lancedb/
```

### 10.1 How each stage works

**Crawling (`crawl.py`, `http.py`, `versions.py`).** The spec URL is built from `base_url`, the series,
the spec and the version code. Downloads go to a `.part` file, which is renamed only on success.
The file must start with the ZIP signature, because the archive returns an HTML error page with
status 403 for missing files. On failure, the spec folder is listed to suggest valid versions. For
RFCs, the info page `<rfc.base_url><n>` gives the title and the link to the plain-text version. All
requests share a per-host rate limit and are retried on 429, 5xx and network errors with exponential
backoff.

**Spec parsing (`parse_spec.py`).** Only `.docx`/`.doc` files and known attachment types are
extracted, using their base names, so a ZIP cannot write outside its folder. The Word body is read
in order as blocks, based on paragraph styles:

| 3GPP style | Treated as |
|---|---|
| `Heading 1`–`Heading 9` | Clause heading. `4.3.2.2.1<TAB>Title` and `Annex A (normative): Title` are recognised |
| `PL` | Code (ASN.1, OpenAPI, ABNF) |
| `TH` | Table caption, attached to the following table |
| `TF` | Figure caption, kept as text (the figure itself is an image) |
| `toc …`, `TT` | Table of contents, dropped |
| Anything else | Text (`B1`, `B2` bullets, `NO` notes, `EX` references, `Normal`) |

A `.doc` or `.rtf` converted by `textutil` loses its paragraph styles: every paragraph is `Normal`, and
tables and code become plain paragraphs. Headings are then recovered from the table of contents, which
survives as `4.1<TAB>Title<TAB>PAGEREF …` lines: a paragraph is a heading only if it repeats a contents
entry, so numbered list items stay text. Without a contents list, short `4.1<TAB>Title` and `Annex A …`
paragraphs are taken as headings. A spec in which no heading is found fails with "no clause headings
found" instead of being stored empty; specs stored empty by older versions are parsed again on the next
`ingest`.

Text before clause 1 (cover, foreword) is dropped. The parent of clause `4.3.2.2.1` is `4.3.2.2`. The
title comes from the document properties, for example "Procedures for the 5G System (5GS); Stage 2".
Clause 2 is parsed into the References list (`[14] IETF RFC 9113 …` → `RFC 9113`).

**RFC parsing (`parse_rfc.py`).** Page headers and footers are removed. Headings are lines at column
0 such as `5.1.  Stream States`, `Appendix A.  …` or `Abstract`; table-of-contents lines are indented,
so they are ignored. Boilerplate sections (status, copyright, contents, authors) are skipped.
Paragraphs are re-flowed; ASCII diagrams and indented blocks keep their line breaks as code.

**Chunking (`chunk.py`).** A chunk never crosses a clause. Within a clause:

- A numbered step (`3.<TAB>From AMF to SMF: …`) and all paragraphs up to the next step form one unit.
  Units are packed up to `--max-tokens`.
- A step longer than the limit is split at sentence boundaries, and every piece keeps its step number.
- Bullets (`B2`–`B5`) and notes (`NO`) stay with the paragraph before them.
- Tables become separate chunks, split by rows with the caption and header row repeated. Code blocks
  are split by lines.
- Every chunk text starts with a citation prefix, for example
  `TS 23.502 v18.14.0 (Rel-18) §4.3.2.2.1 Non-roaming and Roaming with Local Breakout Step 3`,
  so the identifiers are searchable.
- `chunk_id` is a hash of (document, version, clause, position), so it is stable across runs.

**Cross-references (`xref.py`).** The text of each chunk is scanned for:

| Text | Edge |
|---|---|
| `clause 5.18 of TS 23.501 [2]` | TS 23.501 §5.18 |
| `TS 23.502 [3], clause 4.3.2` | TS 23.502 §4.3.2 |
| `clauses 4.11.1, 4.23.12.3 and 4.23.12.7 of TS 23.502 [3]` | three edges |
| `IETF RFC 9113 [14]`, `[RFC9110]` | RFC 9113, RFC 9110 |
| `clause 8.1 of [14]` | resolved via the References list → RFC 9113 §8.1 |
| `see clause 4.2.2.2.1` | same document (`kind = 'self'`) |

The cited RFCs are collected from the References lists and from the text; most-cited RFCs come first.

**Embedding and storage (`embed.py`, `store_lance.py`, `store_sqlite.py`).** Chunks are embedded in
batches through Ollama, with the phrasing each model was trained with (`embed.py` `PROMPTS`; EmbeddingGemma:
documents as `title: none | text: …`, queries as `task: search result | query: …`). Then, for each document: its old chunks are deleted from LanceDB and the new
ones added, and its SQLite rows are replaced in one transaction. At the end of the run, the
full-text index on `text` and the indexes on `doc_id`, `release` and `source_type` are rebuilt.

---

## 11. What is stored

### 11.1 SQLite (`data/rag.sqlite`)

| Table | Key | Columns |
|---|---|---|
| `spec_registry` | doc_id, version | source_type (`3gpp_spec`/`ietf_rfc`), number, version_code, release, series, stage, wg, title, url, local_path, sha256, attachments (JSON), section_count, chunk_count, status (`parsed`/`indexed`), ingested_at |
| `doc_references` | doc_id, version, ref_no | target_doc (`TS 29.500`, `RFC 9113` or null), kind (`3gpp`/`rfc`/`draft`/`other`), text |
| `xref_edges` | from_doc, from_version, from_clause, to_doc, to_clause | kind (`3gpp`/`rfc`/`self`), ref_no, count. `to_clause` is `''` when the whole document is referenced |
| `tsg_structure` | tsg, wg | tsg_name, wg_name, focus |
| `series_map` | series | stage, wg, focus |
| `interface_map` | interface, service | producer, consumers (JSON), protocol, stage2_spec, stage3_spec, openapi |
| `procedure_layout` | node_id | name, parent_id, depth, ord (position in the file), path, hints, selective (1 = marked `[selective]`) |
| `procedure_map` | doc_id, version, node_id, clause_prefix | `clause_prefix` is `''` when the whole spec covers the layer. Includes mappings from `procedure_rules` |
| `meetings` | meeting_id (`SA2#177`) | tsg, group_name, meeting, folder_url, tdoc_list_url, report_url, tdoc_count, selected_count, fetched_at |
| `tdocs` | tdoc | meeting_id, title, source, type, for_, abstract, agenda_item, agenda_description, status, release, spec, spec_version, related_wis, cr, cr_revision, cr_category, revision_of, revised_to, selected (1 = matched the selection, 2 = discussion paper cited by a selected CR), url. Every row of each crawled meeting's TDoc list |
| `tdoc_references` | tdoc, ref | TDoc numbers mentioned in each indexed CR (used to find cited discussion papers) |
| `meeting_procedure_map` | meeting_id, doc_id, node_id | Procedure layers of meeting documents (`layers` in a selection) |
| `trace_procedure_map` | doc_id, node_id | Procedure layers of traces and logs (`procedures` in `traces.yaml`) |
| `manifest` | url | local_path, sha256, bytes, http_status, content_type, status (`ok`/`missing`), fetched_at |
| `ingest_log` | id | ts, level, stage, doc_id, message |

For RFCs, TDocs and meeting reports, `version` is the empty string. TDocs are registered in
`spec_registry` with `source_type = '3gpp_tdoc'` and doc_id the TDoc number; meeting reports with
`source_type = '3gpp_report'` and doc_id `<meeting> report` (e.g. `SA2#177 report`). Traces and logs from
`traces.yaml` have `source_type = 'trace'` or `'log'`, doc_id `Trace <file name>` / `Log <file name>`,
and in `sha256` a fingerprint of the file and its settings.

### 11.2 LanceDB (`data/lancedb`, table `chunks`)

| Column | Example |
|---|---|
| `chunk_id` | `3f1c…` (20 hex characters) |
| `vector` | 768 floats (embeddinggemma) |
| `text` | prefix line + chunk body |
| `source_type` | `3gpp_spec`, `ietf_rfc`, `3gpp_tdoc`, `3gpp_report` |
| `doc_id`, `version`, `release` | `TS 23.502`, `18.14.0`, `Rel-18` (RFCs: `RFC 9113`, `''`, `''`; TDocs: `C4-264374`, `''`, the TDoc's release; reports: `CT4#137 report`, `''`, `''`) |
| `series`, `stage`, `wg` | `23`, `2`, `SA2` (stage is -1 when unknown; for TDocs and reports, `wg` is the group, e.g. `CT4`) |
| `clause_path`, `parent_clause`, `title` | `4.3.2.2.1`, `4.3.2.2`, `Non-roaming and Roaming with Local Breakout` |
| `chunk_type` | `text`, `procedure_step`, `table`, `code` |
| `steps` | `3` or `5,6,7a` |
| `seq` | position of the chunk within its clause |
| `refs` | `["TS 23.501 §5.18", "TS 29.502"]` |
| `url`, `ingested_at` | source URL, UTC timestamp |

Read it from Python:

```python
import lancedb
t = lancedb.connect("data/lancedb").open_table("chunks")
t.search("Nsmf_PDUSession_CreateSMContext", query_type="fts").limit(5).to_pandas()   # needs pandas
t.search().where("doc_id = 'TS 23.502' AND clause_path = '4.3.2.2.1'").limit(50).to_list()
```

---

## 12. Tests

```bash
.venv/bin/python -m pytest -q
```

The tests cover version codes, YAML validation, heading and References parsing, RFC parsing, chunking
(steps, splitting, tables, stable ids), cross-reference extraction, the procedure layout (`[selective]`,
notes), mapping and series rules, and the explainer (statuses, applicability, name checks, citation
renumbering, rendering) with a fake LLM and store, and the meeting crawler (folder names, TDoc
selection, report choice and filtering, TDoc list reading, tracked changes, config validation).
They do not need the network or Ollama. Run them after changing any parser, regular expression or prompt.

---

## 13. Model benchmarks

The `bench/` folder holds a harness that compares **embedding models** and **LLMs** on this machine,
using 43 questions about four indexed specs (TS 23.501, 23.502, 24.501, 29.502). It reads the project's
data and never changes it; full instructions are in [`bench/README.md`](bench/README.md).

**Run it (from any terminal, any time):**

```bash
cd standards-rag/bench                 # from the folder you cloned into
./run_all.sh                          # checks, validates the questions, runs both benchmarks
open results/latest-comparison.md     # the combined comparison
```

Useful variants:

```bash
./run_all.sh --pull                                   # pull missing candidate models first
./run_all.sh --skip-llm                               # embedding models only
./run_all.sh --skip-embed --llm-only qwen2.5-7b       # one LLM only
./run_all.sh --explain "UE requested PDU session establishment"   # also compare `explain` output
```

**What it measures:**

- **Embedding models:** how often the right clause is in the top 1/5/8/30 results (vector and hybrid
  search), mean reciprocal rank, embedding speed, and the projected time to embed the full corpus.
- **LLMs**, all given the same retrieved sources: key facts found, false refusals, correct refusals of
  unanswerable questions, answers with invented names (the same check as `explain`), citation validity,
  latency and tokens/second.

**Candidates** are listed in `bench/config.yaml`; add a model by copying an entry and pulling it with
Ollama. Models that are not pulled are skipped with the command to pull them.

**Prerequisites:** the project virtualenv (section 2), Ollama running, and the four corpus specs indexed
(`ingest`). Embedding a candidate takes ~5 minutes the first time and seconds afterwards (its index in
`bench/work/` is reused); each LLM takes ~4–5 minutes per run.

**Decisions taken from it (frozen on 2026-11-22 for the ingestion runs):**

- **Embedding model: `embeddinggemma`, 768 dimensions** (defaults of `--embed-model` and `--embed-dim`).
  Best MRR (0.78 vs 0.75 for qwen3-embedding:0.6b at 1024), hybrid recall@8 95% vs 92%, and about 2.3× faster
  to embed. For qwen3-embedding, 512 dimensions had lost to 1024 (recall@8 90% vs 92%, MRR 0.72 vs 0.75).
- **LLM: `qwen3:4b-instruct-2507-q4_K_M`** (default of `--llm-model`). 97–100% of answers fully correct vs
  79–82% for qwen2.5:7b-instruct, no answers with invented names, similar latency. In `explain` it says "not
  found" more often than qwen2.5:7b-instruct; the extra sections qwen2.5 wrote were mostly wrong or about
  another procedure.
- **Reranker: `BAAI/bge-reranker-v2-m3`** (default of `--reranker`, frozen on 2026-11-25). Re-ordering the top 30
  hybrid results raised the gold clause at rank 1 from 68% to 74% (MRR 0.775 → 0.83) and fully correct answers
  from 95% to 97%, for about 1.8 s per query. Qwen3-Reranker-0.6B ranked worse on the bench (55% at rank 1, no
  change in answers). In `explain` on the full index it found one more layer than bge for PDU session
  establishment, but took 19 minutes instead of 4 (`harness/rerank_bench.py`, bench/README.md).

**Tests** for the harness: `.venv/bin/python -m pytest -q bench/tests`.

---

## 14. Known limitations

- Figures (call flows) are images and are not indexed; their captions and the step text are.
- OpenAPI/ABNF files in the spec ZIP are listed in `spec_registry.attachments` but not chunked. The
  OpenAPI annex inside the Word file is chunked as code, but the pieces lose their YAML nesting context.
- Token counts are estimated as characters / 4, so chunks can be somewhat above or below the target.
- IEEE and O-RAN documents are not crawled; internal documents and expert Q&A will come later.
- Traces: SBI clients on one host are often shown as `address:port`; encrypted NAS (other than null
  ciphering) and TLS-protected SBI are not decoded; only the messages, not timers or retransmission
  behaviour, are interpreted.
- Cross-reference extraction uses patterns. Unusual wording ("the procedure in 23.502") is not detected.
- RFCs cited only by other RFCs are not downloaded; only RFCs cited by the 3GPP specs are.
- Each new version is added next to the old ones; old versions are removed by hand (section 8.2).
- `explain` output is written by a small local model (qwen3 4B) and checked only for invented names
  and citations (section 7.4). There is no parent-clause expansion yet.
- Meeting documents: only Word files are indexed (not slides, spreadsheets or PDFs). Deleted text in
  tracked changes is dropped, so a CR's chunks show the text after the change, not the difference.
  Report sections are selected by agenda item number and by mentions of selected TDocs and WIs; a
  report whose headings do not use the agenda numbers is filtered only by those mentions. Meetings
  without a TDoc list spreadsheet (very old ones) are not supported.
- Some headings are stored with their title repeated (e.g. `4.12a.1 General 4.12a.1 General`), from how
  those headings are encoded in the Word file. It affects only the chunk prefix text.

---

## 15. License

Copyright 2026 Sridhar Bhaskaran

The code in this repository is licensed under the [Apache License 2.0](LICENSE).

The licence covers this repository only, not the material the tool downloads or uses:

- **3GPP specifications, TDocs and meeting reports** are © ETSI and the 3GPP Organizational Partners. They
  are downloaded at run time into `data/`, which is not part of the repository. Example outputs (for
  example `docs/examples/`) contain short cited excerpts.
- **IETF RFCs** are subject to the IETF Trust's Legal Provisions.
- **Models** are downloaded at run time and come with their own terms: `embeddinggemma` (Gemma Terms of
  Use), `qwen3:4b-instruct-2507-q4_K_M` (Apache 2.0) and `BAAI/bge-reranker-v2-m3` (Apache 2.0).
- **Python dependencies** keep their own licences (Apache 2.0, MIT or BSD).
