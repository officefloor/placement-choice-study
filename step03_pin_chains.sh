#!/usr/bin/env bash
# Step 03, phase 1: pin the petclinic chains at the heads placement-gravity-study recorded
# (pins/heads.tsv). A head once pinned is never replaced.
#   ./step03_pin_chains.sh [DATASET ...]       (default: every petclinic data set)
source "$(dirname "$0")/scripts/common.sh"
names=("$@"); [ $# -gt 0 ] || read -r -a names <<< "$("$PY" -m placement_choice.nextstep names petclinic)"
"$PY" -m placement_choice.pin --dataset "${names[@]}"
"$PY" -m placement_choice.nextstep 03
