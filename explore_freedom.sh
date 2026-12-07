#!/usr/bin/env bash
# Exploration, beside the steps: freedom of placement and old code disturbed, per petclinic analysis
# and form, with the wiring files counted (results/freedom/REPORT.md). Reads the chains measured by
# step 04 and their commits; exploration data only. Light: a git diff per problem, a few minutes.
#   ./explore_freedom.sh [--dataset NAME ...]
source "$(dirname "$0")/scripts/common.sh"
"$PY" -m pytest -q -p no:cacheprovider tests/test_freedom.py tests/test_lock.py >&2 \
  || { echo "ERROR: tests fail: $PY -m pytest tests/test_freedom.py tests/test_lock.py" >&2; exit 1; }
"$PY" -m placement_choice.freedom "$@"
note "the report: results/freedom/REPORT.md"
