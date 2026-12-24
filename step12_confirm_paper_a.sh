#!/usr/bin/env bash
# Step 12, phase 4: paper A on ui-primary (Runs A and B), as registered. LOCKED: every command below
# refuses until the tag plan-v1 exists and is an ancestor of HEAD, and while frozen files have
# uncommitted changes. Pins every chain (all complete at checkpoint 250, or nothing), measures them,
# reads their agent sessions (PLAN.md §11 row 31, reading c), judges relevance on the ui stream, and
# runs the model with the confirmatory bootstrap.
#   ./step12_confirm_paper_a.sh
source "$(dirname "$0")/scripts/common.sh"
heavy_guard
tests
read -r -a names <<< "$("$PY" -m placement_choice.nextstep names paper-a)"
note "data sets: ${names[*]} (paper A, and Runs C and D when listed)"
"$PY" -m placement_choice.pin --dataset "${names[@]}"
"$PY" -m placement_choice.measure chains --dataset "${names[@]}"
"$PY" -m placement_choice.sessions --dataset "${names[@]}"
"$PY" -m placement_choice.relevance --dataset "${names[@]}"
"$PY" -m placement_choice.model.analyse --dataset "${names[@]}"
note "paper A's family: Holm across its data sets (runs.yaml papers: A), and the extra forms' where listed"
"$PY" -m placement_choice.model.family --paper A
"$PY" -m placement_choice.model.family --paper extra
paperA/build.sh
"$PY" -m placement_choice.brief 4 --dataset "${names[@]}"
"$PY" -m placement_choice.nextstep 12
