#!/usr/bin/env bash
# Step 06, phase 1: the model on each petclinic data set: birth, choice, forcing, the loop, the
# hypotheses with cluster-bootstrap intervals, the simulation (H8), shape beside the forces (H9) and
# the forecasts (S2, H12, S3) -> results/model/<dataset>/REPORT.md and its JSON.
#   ./step06_model.sh [DATASET ...] [--bootstrap B]
source "$(dirname "$0")/scripts/common.sh"
heavy_guard
tests
args=(); names=()
while [ $# -gt 0 ]; do case "$1" in --bootstrap) args+=(--bootstrap "$2"); shift 2;; *) names+=("$1"); shift;; esac; done
[ ${#names[@]} -gt 0 ] || read -r -a names <<< "$("$PY" -m placement_choice.nextstep names petclinic)"
"$PY" -m placement_choice.model.analyse --dataset "${names[@]}" "${args[@]}"
"$PY" -m placement_choice.nextstep 06
