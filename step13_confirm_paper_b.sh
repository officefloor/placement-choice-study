#!/usr/bin/env bash
# Step 13, phase 5: paper B on the confirming samples (open-source-human-confirm, open-source-agent),
# as registered; S2 on ui-primary is in step 12's forecast. LOCKED until plan-v1, like step 12.
#   ./step13_confirm_paper_b.sh [--workers N]
source "$(dirname "$0")/scripts/common.sh"
heavy_guard
tests
read -r -a names <<< "$("$PY" -m placement_choice.nextstep names paper-b)"
note "data sets: ${names[*]}"
for n in open-source-human-confirm open-source-agent; do "$PY" -m placement_choice.histories draw "$n"; done
for n in "${names[@]}"; do "$PY" -m placement_choice.measure history --dataset "$n" "$@"; done
"$PY" -m placement_choice.model.analyse --dataset "${names[@]}"
note "paper B's family: Holm across its data sets (runs.yaml papers: B; S2 on ui-primary comes from step 12)"
"$PY" -m placement_choice.model.family --paper B
paperB/build.sh
"$PY" -m placement_choice.brief 5 --dataset "${names[@]}"
"$PY" -m placement_choice.nextstep 13
