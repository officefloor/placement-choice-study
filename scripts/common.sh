# Sourced by every step script.
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")/.."
PY=.venv/bin/python
[ -x "$PY" ] || { echo "ERROR: no .venv: run ./step01_setup.sh first" >&2; exit 1; }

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
tests() { "$PY" -m pytest -q tests >/dev/null || { echo "ERROR: tests fail: $PY -m pytest tests" >&2; exit 1; }; }
