#!/usr/bin/env bash
# Automates INSTALL.md sections 2 and 3 on an Apple silicon Mac: tools, Ollama (started in a separate,
# detached shell), the models, and the Python environment. Safe to run again: finished steps are skipped.
#
#   ./INSTALL.sh                                  # tools, Ollama, models, .venv, tests
#   ./INSTALL.sh --data-from ~/old/standards-rag  # also copy an existing knowledge base (data/lancedb, rag.sqlite)
#   ./INSTALL.sh --prefetch-reranker              # also download the reranker now instead of on the first explain
#   ./INSTALL.sh --optional                       # also install LibreOffice and Wireshark (INSTALL.md 2.5)
#   ./INSTALL.sh --skip-tests --skip-models       # skip steps
#   ./INSTALL.sh --dry-run                        # print what would run, change nothing
#
# Environment (same names the standards-rag CLI reads): OLLAMA_URL (default http://localhost:11434),
# EMBED_MODEL (embeddinggemma), LLM_MODEL (qwen3:4b-instruct-2507-q4_K_M), RERANKER (BAAI/bge-reranker-v2-m3).
# It does not run `ingest`; see INSTALL.md section 5, or use --data-from.
set -euo pipefail
cd "$(dirname "$0")"

OLLAMA_URL=${OLLAMA_URL:-http://localhost:11434}
EMBED_MODEL=${EMBED_MODEL:-embeddinggemma}
LLM_MODEL=${LLM_MODEL:-qwen3:4b-instruct-2507-q4_K_M}
RERANKER=${RERANKER:-BAAI/bge-reranker-v2-m3}
OLLAMA_LOG=${OLLAMA_LOG:-$HOME/Library/Logs/ollama-standards-rag.log}

DRY=0 SKIP_TESTS=0 SKIP_MODELS=0 SKIP_PYTHON=0 OPTIONAL=0 PREFETCH=0 DATA_FROM=""
while [[ $# -gt 0 ]]; do
  case "$1" in
    --dry-run) DRY=1; shift ;;
    --skip-tests) SKIP_TESTS=1; shift ;;
    --skip-models) SKIP_MODELS=1; shift ;;
    --skip-python) SKIP_PYTHON=1; shift ;;
    --optional) OPTIONAL=1; shift ;;
    --prefetch-reranker) PREFETCH=1; shift ;;
    --data-from) [[ $# -ge 2 ]] || { echo "--data-from needs a directory"; exit 2; }; DATA_FROM=$2; shift 2 ;;
    -h|--help) sed -n '2,14p' "$0"; exit 0 ;;
    *) echo "unknown option: $1 (see --help)"; exit 2 ;;
  esac
done

step() { printf '\n== %s\n' "$*"; }
run() {  # print the command; run it unless --dry-run
  printf '   $ %s\n' "$*"
  [[ $DRY -eq 1 ]] || "$@"
}
die() { echo "ERROR: $*" >&2; exit 1; }
ollama_up() { curl -sf --max-time 3 "$OLLAMA_URL/api/version" > /dev/null 2>&1; }

# 1. Platform (INSTALL.md section 1)
step "checking the Mac"
[[ $(uname -s) == Darwin ]] || die "this script is for macOS; follow INSTALL.md by hand elsewhere"
[[ $(uname -m) == arm64 ]] || die "Apple silicon is required (PyTorch is not built for Intel Macs)"
echo "   macOS $(sw_vers -productVersion), $(uname -m)"

# 2.1 Command line tools and Homebrew
step "command line tools"
if xcode-select -p > /dev/null 2>&1; then
  echo "   installed"
else
  run xcode-select --install
  die "finish the command line tools installer that just opened, then run ./INSTALL.sh again"
fi

step "Homebrew"
if ! command -v brew > /dev/null 2>&1; then
  for b in /opt/homebrew/bin/brew /usr/local/bin/brew; do [[ -x $b ]] && eval "$("$b" shellenv)" && break; done
fi
if command -v brew > /dev/null 2>&1; then
  echo "   $(brew --version | head -1)"
else
  echo "   installing (it asks for your password)"
  if [[ $DRY -eq 0 ]]; then
    /bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"
    eval "$(/opt/homebrew/bin/brew shellenv)"
  fi
  echo "   add Homebrew to your shell as its 'Next steps' lines say, so new Terminals find brew"
fi

brew_install() {  # brew_install <formula> [--cask]
  if brew list ${2:-} "$1" > /dev/null 2>&1; then echo "   $1: installed"; else run brew install ${2:-} "$1"; fi
}

# 2.2 Python, 2.3 Ollama, 2.5 optional tools
find_python() {  # the first python3.x on PATH that is 3.11 or later
  local c
  for c in python3.15 python3.14 python3.13 python3.12 python3.11 python3; do
    command -v "$c" > /dev/null 2>&1 && "$c" -c 'import sys; sys.exit(sys.version_info < (3, 11))' 2> /dev/null \
      && { echo "$c"; return; }
  done
}
step "Python 3.11 or later, and Ollama"
PYTHON=$(find_python || true)
if [[ -n $PYTHON ]]; then
  echo "   $PYTHON: $($PYTHON --version)"
else
  brew_install python@3.12
  PYTHON=python3.12
fi
brew_install ollama
if [[ $OPTIONAL -eq 1 ]]; then
  step "optional tools"
  brew_install libreoffice --cask
  brew_install wireshark --cask
fi

# 2.3 Start Ollama in a separate shell, detached from this one
step "Ollama server"
if ollama_up; then
  echo "   already running at $OLLAMA_URL"
elif [[ $DRY -eq 1 ]]; then
  echo "   would start: nohup /bin/bash -c 'exec ollama serve' >> $OLLAMA_LOG 2>&1 &"
else
  mkdir -p "$(dirname "$OLLAMA_LOG")"
  host=${OLLAMA_URL#*://}; host=${host%%/*}
  # A separate bash process, detached with nohup so it keeps running after this script and its Terminal exit.
  OLLAMA_HOST=$host nohup /bin/bash -c 'exec ollama serve' >> "$OLLAMA_LOG" 2>&1 < /dev/null &
  pid=$!
  disown "$pid" 2> /dev/null || true
  printf '   started (pid %s, log %s); waiting' "$pid" "$OLLAMA_LOG"
  for _ in $(seq 1 30); do ollama_up && break; printf '.'; sleep 1; done
  echo
  ollama_up || die "Ollama did not answer at $OLLAMA_URL within 30 s; see $OLLAMA_LOG"
  echo "   running at $OLLAMA_URL; stop it with: kill $pid"
  echo "   (to start it at every login instead: brew services start ollama)"
fi

# 2.4 Models
if [[ $SKIP_MODELS -eq 0 ]]; then
  step "Ollama models"
  for m in "$EMBED_MODEL" "$LLM_MODEL"; do
    # `ollama list` shows "name:tag"; a model given without a tag is stored as ":latest".
    [[ $m == *:* ]] && want=$m || want=$m:latest
    if OLLAMA_HOST=${OLLAMA_URL#*://} ollama list 2> /dev/null | awk 'NR > 1 {print $1}' | grep -qxF "$want"; then
      echo "   $m: present"
    else
      run env OLLAMA_HOST="${OLLAMA_URL#*://}" ollama pull "$m"
    fi
  done
fi

# 3. Python environment
if [[ $SKIP_PYTHON -eq 0 ]]; then
  step "Python environment (.venv)"
  command -v "$PYTHON" > /dev/null 2>&1 || [[ $DRY -eq 1 ]] || die "$PYTHON not found after brew install python@3.12"
  if [[ -x .venv/bin/python ]]; then
    echo "   .venv exists ($(.venv/bin/python --version))"
  else
    run "$PYTHON" -m venv .venv
  fi
  run .venv/bin/pip install --quiet --upgrade pip
  run .venv/bin/pip install --quiet -e '.[dev]'
  if [[ $SKIP_TESTS -eq 0 ]]; then
    step "tests"
    run .venv/bin/python -m pytest -q
  fi
fi

# Optional: download the reranker now (otherwise the first `explain` does it)
if [[ $PREFETCH -eq 1 ]]; then
  step "reranker $RERANKER (about 2.3 GB, into ~/.cache/huggingface)"
  run .venv/bin/python -c "import sys; from huggingface_hub import snapshot_download; snapshot_download(sys.argv[1])" "$RERANKER"
fi

# Optional: reuse an existing knowledge base instead of ingesting (explain needs only these two)
if [[ -n $DATA_FROM ]]; then
  step "copying the knowledge base from $DATA_FROM"
  src=${DATA_FROM%/}
  [[ -d $src/data ]] && src=$src/data
  [[ -d $src/lancedb && -f $src/rag.sqlite ]] || die "$src has no lancedb/ and rag.sqlite"
  if [[ -d data && "$(cd "$src" && pwd -P)" == "$(cd data && pwd -P)" ]]; then
    die "--data-from is this project's own data/"
  fi
  pgrep -f "standards-rag ingest" > /dev/null && die "an ingest is running; copy when it has finished"
  echo "   $(du -sh "$src/lancedb" | cut -f1) lancedb, $(du -sh "$src/rag.sqlite" | cut -f1) rag.sqlite"
  echo "   the index was built with $EMBED_MODEL only if the source used the same EMBED_MODEL"
  run mkdir -p data
  run rsync -a "$src/lancedb" "$src/rag.sqlite" data/
fi

step "done"
if [[ -f data/rag.sqlite ]]; then
  cat <<EOF
   Try:  .venv/bin/standards-rag explain "UE requested PDU session establishment" -o pdu.md
EOF
else
  cat <<EOF
   Next: build the knowledge base (INSTALL.md section 5), e.g.
         caffeinate -i .venv/bin/standards-rag ingest --skip-meetings 2>&1 | tee ingest-specs.log
EOF
fi
