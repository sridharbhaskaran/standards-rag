#!/usr/bin/env bash
# Run the full model comparison: check prerequisites, validate the questions, run the embedding and LLM
# benchmarks, and write one combined report (results/comparison-<time>.md and results/latest-comparison.md).
#
#   ./run_all.sh                          # all candidates in config.yaml that are pulled in Ollama
#   ./run_all.sh --pull                   # pull missing candidate models first
#   ./run_all.sh --skip-embed             # LLM benchmark only (or --skip-llm)
#   ./run_all.sh --explain "UE requested PDU session establishment"   # also run `explain` per LLM
#   ./run_all.sh --embed-only qwen3-0.6b-1024 bge-m3 --llm-only qwen2.5-7b
set -euo pipefail
cd "$(dirname "$0")"

PY=../.venv/bin/python
OLLAMA_URL=$(grep -E '^ollama_url:' config.yaml | awk '{print $2}')
PULL=() SKIP_EMBED=0 SKIP_LLM=0 EXPLAIN=() EMBED_ONLY=() LLM_ONLY=()

while [[ $# -gt 0 ]]; do
  case "$1" in
    --pull) PULL=(--pull); shift ;;
    --skip-embed) SKIP_EMBED=1; shift ;;
    --skip-llm) SKIP_LLM=1; shift ;;
    --explain) EXPLAIN=(--explain "$2"); shift 2 ;;
    --embed-only) shift; EMBED_ONLY=(--only); while [[ $# -gt 0 && "$1" != --* ]]; do EMBED_ONLY+=("$1"); shift; done ;;
    --llm-only) shift; LLM_ONLY=(--only); while [[ $# -gt 0 && "$1" != --* ]]; do LLM_ONLY+=("$1"); shift; done ;;
    -h|--help) sed -n '2,8p' "$0"; exit 0 ;;
    *) echo "unknown option: $1 (see --help)"; exit 2 ;;
  esac
done

# Prerequisites
[[ -x "$PY" ]] || { echo "virtualenv not found at $PY: run the setup in ../README.md section 2"; exit 1; }
curl -sf "${OLLAMA_URL}/api/version" > /dev/null || { echo "Ollama is not reachable at ${OLLAMA_URL}: start it (ollama serve, or the app)"; exit 1; }

# bash 3.2 (macOS) treats an empty array as unset under "set -u": hence ${X[@]+"${X[@]}"} below.
# Keep the Mac awake for the whole run when caffeinate exists (macOS)
WAKE=(); command -v caffeinate > /dev/null && WAKE=(caffeinate -i)

echo "== validating the question set"
"$PY" -m harness.validate

RUNS=()
if [[ $SKIP_EMBED -eq 0 ]]; then
  echo "== embedding benchmark"
  ${WAKE[@]+"${WAKE[@]}"} "$PY" -m harness.embed_bench ${PULL[@]+"${PULL[@]}"} ${EMBED_ONLY[@]+"${EMBED_ONLY[@]}"}
  RUNS+=("$(ls -td results/*-embed | head -1)")
fi
if [[ $SKIP_LLM -eq 0 ]]; then
  echo "== LLM benchmark"
  ${WAKE[@]+"${WAKE[@]}"} "$PY" -m harness.llm_bench ${PULL[@]+"${PULL[@]}"} ${LLM_ONLY[@]+"${LLM_ONLY[@]}"} ${EXPLAIN[@]+"${EXPLAIN[@]}"}
  RUNS+=("$(ls -td results/*-llm | head -1)")
fi

if [[ ${#RUNS[@]} -gt 0 ]]; then
  OUT="results/comparison-$(date +%Y%m%d-%H%M%S).md"
  "$PY" -m harness.report "${RUNS[@]}" > "$OUT"
  cp "$OUT" results/latest-comparison.md
  echo
  echo "Combined report: bench/$OUT (also bench/results/latest-comparison.md)"
  echo "Runs: ${RUNS[*]}"
fi
