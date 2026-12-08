# Sourced by every step script.
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")/.."
PY=.venv/bin/python
[ -x "$PY" ] || [ "$(basename "$0")" = step01_setup.sh ] || { echo "ERROR: no .venv: run ./step01_setup.sh first" >&2; exit 1; }

# Every step says when it starts and how long it took, so a long run never looks hung; the commands
# it runs print their own progress lines ([time] what: n/total, elapsed, time left).
STEP_START=$(date +%s)
echo "== $(basename "$0") $* : started $(date '+%Y-%m-%d %H:%M:%S')" >&2
_step_end() {
  local rc=$? s=$(( $(date +%s) - STEP_START ))
  echo "== $(basename "$0"): $([ $rc -eq 0 ] && echo finished || echo "FAILED (exit $rc)") after $((s / 3600))h$(( s % 3600 / 60 ))m$(( s % 60 ))s" >&2
}
trap _step_end EXIT
note() { echo "[$(date +%H:%M:%S)] $(basename "$0"): $*" >&2; }

# One heavy job at a time (14 GB): refuse while another step, an R fit or a measurement runs.
heavy_guard() {
  local others
  others=$(pgrep -af 'step[0-9][0-9]_|placement_choice\.(measure|model)|Rscript' | grep -v -E "^($$|$PPID) " | grep -v pgrep || true)
  others=$(echo "$others" | grep -v -F "$(basename "$0")" || true)
  if [ -n "$others" ]; then
    echo "ERROR: other heavy work is running; one heavy job at a time (14 GB):" >&2
    echo "$others" >&2
    exit 1
  fi
}

# Tests run before every step that makes a result (PLAN.md §8.2).
tests() {
  "$PY" -m placement_choice.progress run --kind tests --label "tests (a dot per test passed)" -- \
    "$PY" -m pytest -q -p no:cacheprovider tests >&2 || { echo "ERROR: tests fail: $PY -m pytest tests" >&2; exit 1; }
}

# Code, plan and tests must be committed before a step runs. Generated outputs (results, samples,
# pins, labnotes; manifest.GENERATED) are ignored: the steps write them, and the manifest records
# code only. The prompt never commits; the author commits (rule 4), then presses Enter to re-check.
clean_guard() {
  local dirty answer
  while :; do
    dirty=$(git status --porcelain -- . ':(exclude)results' ':(exclude)samples' ':(exclude)pins' ':(exclude)labnotes' || true)
    if [ -z "$dirty" ]; then return 0; fi
    {
      echo "WARNING: code, plan or tests are not committed:"
      echo "$dirty"
      echo
      echo "Generated outputs (results/, samples/, pins/, labnotes/) are not counted."
      echo "Commit or stash these changes, then press Enter to check again."
      echo "Type 'skip' to run anyway (the manifests will record dirty), or Ctrl-C to stop."
    } >&2
    if [ ! -t 0 ]; then
      echo "ERROR: no terminal to ask; clean the tree or run the step interactively." >&2
      exit 1
    fi
    answer=""
    read -r -p "> " answer || exit 1
    case "${answer,,}" in
      skip|y|yes) echo "WARNING: continuing with a dirty code tree; the manifests will say dirty." >&2; return 0 ;;
      "") continue ;;
      *) echo "Press Enter after committing, or type 'skip'." >&2 ;;
    esac
  done
}
clean_guard
