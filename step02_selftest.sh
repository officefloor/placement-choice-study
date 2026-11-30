#!/usr/bin/env bash
# Step 02, phase 0: the proof the pipeline is right, before any data is read through it.
#   - the tests (pytest), including the lock on the confirmatory data (tests/test_lock.py)
#   - parameter recovery: data simulated from known forces, fitted back (100 data sets of 10 chains)
#   - the tests themselves on synthetic worlds with nothing to find (the bootstrap as paper A reads it;
#     about 14 seconds a data set, 200 of them)
#   - the R cross-check of the conditional logit (survival::clogit, mclogit)
# Then the brief for lab note 0.
#   ./step02_selftest.sh [--replications R]
source "$(dirname "$0")/scripts/common.sh"
heavy_guard
mkdir -p results/selftest
log=$(mktemp)
"$PY" -m placement_choice.progress run --kind tests --label "tests (a dot per test passed)" -- \
  "$PY" -m pytest -q -p no:cacheprovider tests 2>&1 | tee "$log" >&2 || true
{ echo "# Tests"; echo; echo '```'; grep -v '^\[[0-9][0-9]:' "$log" | tail -30; echo '```'; } > results/selftest/TESTS.md
rm -f "$log"
grep -q " failed" results/selftest/TESTS.md && { echo "ERROR: tests fail" >&2; exit 1; }
[ $# -gt 0 ] || set -- --replications 100
note "parameter recovery (about 7 seconds a synthetic data set)"
"$PY" -m placement_choice.model.recovery "$@"
note "the tests where there is nothing to find (about 14 seconds a synthetic data set, two worlds)"
"$PY" -m placement_choice.model.size "$@"
note "the R cross-check"
"$PY" -m placement_choice.model.crosscheck
"$PY" -m placement_choice.manifest results/selftest "selftest"
"$PY" -m placement_choice.brief 0
"$PY" -m placement_choice.nextstep 02
