#!/usr/bin/env bash
# Step 10, phase 2: the model on the histories, the same core model as the agent runs (PLAN.md §3): sinew's forcing
# (H11), the loop, shape beside the forces (H9), and the forecasts from each history's split (S2, H12,
# S3). Then the brief for lab note 2.
#   ./step10_model_histories.sh [DATASET ...] [--bootstrap B]
source "$(dirname "$0")/scripts/common.sh"
heavy_guard
tests
args=(); names=()
while [ $# -gt 0 ]; do case "$1" in --bootstrap) args+=(--bootstrap "$2"); shift 2;; *) names+=("$1"); shift;; esac; done
[ ${#names[@]} -gt 0 ] || names=(open-source-explore)
"$PY" -m placement_choice.model.analyse --dataset "${names[@]}" "${args[@]}"
"$PY" -m placement_choice.brief 2 --dataset "${names[@]}"
"$PY" -m placement_choice.nextstep 10
