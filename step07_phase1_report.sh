#!/usr/bin/env bash
# Step 07, phase 1: the exploration's numbers beside the pipeline's (results/phase1/COMPARISON.md),
# and the brief for lab note 1 (labnotes/briefs/phase1.md).
#   ./step07_phase1_report.sh
source "$(dirname "$0")/scripts/common.sh"
read -r -a names <<< "$("$PY" -m placement_choice.nextstep names petclinic)"
note "the exploration beside the pipeline, then brief 1"
"$PY" -m placement_choice.compare --dataset "${names[@]}"
"$PY" -m placement_choice.brief 1 --dataset "${names[@]}"
"$PY" -m placement_choice.nextstep 07
