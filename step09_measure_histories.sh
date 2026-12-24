#!/usr/bin/env bash
# Step 09, phase 2: measure each repository's history (commits that change at most 200 lines of
# production Java) -> results/measure/<dataset>/<owner>__<repo>/. The sampler clones each repository,
# it is measured, the clone is deleted. The largest (SOLO_NLOC in placement_choice/histories.py) are
# read one at a time first; the rest --workers at a time. Run it again to resume. Heavy and long: run
# nothing beside it. A history keeps no agent sessions: the session reader says so, and the model reports
# reading c of PLAN.md §11 row 31 as not available.
#   ./step09_measure_histories.sh [DATASET] [--workers N] [--force]
source "$(dirname "$0")/scripts/common.sh"
heavy_guard
tests
name=open-source-explore; args=()
while [ $# -gt 0 ]; do case "$1" in --workers) args+=(--workers "$2"); shift 2;; --force) args+=(--force); shift;; *) name="$1"; shift;; esac; done
"$PY" -m placement_choice.measure history --dataset "$name" "${args[@]}"
"$PY" -m placement_choice.sessions --dataset "$name"
"$PY" -m placement_choice.nextstep 09
