#!/usr/bin/env bash
# Step 02, phase 0: the proof the pipeline is right, before any data is read through it.
#   - the tests (pytest), including the lock on the confirmatory data (tests/test_lock.py)
#   - parameter recovery: data simulated from known forces, fitted back (100 data sets of 10 chains)
#   - the R cross-check of the conditional logit (survival::clogit, mclogit)
# Then the brief for lab note 0.
#   ./step02_selftest.sh [--replications R]
source "$(dirname "$0")/scripts/common.sh"
heavy_guard
mkdir -p results/selftest
{ echo "# Tests"; echo; echo '```'; "$PY" -m pytest -q tests 2>&1 | tail -30; echo '```'; } > results/selftest/TESTS.md
grep -q " failed" results/selftest/TESTS.md && { cat results/selftest/TESTS.md; echo "ERROR: tests fail" >&2; exit 1; }
cat results/selftest/TESTS.md
[ $# -gt 0 ] || set -- --replications 100
"$PY" -m placement_choice.model.recovery "$@"
"$PY" -m placement_choice.model.crosscheck
"$PY" -m placement_choice.manifest results/selftest "selftest"
"$PY" -m placement_choice.brief 0
"$PY" -m placement_choice.nextstep 02
