#!/usr/bin/env bash
# Step 11, phase 3: power at the confirmatory design (10 chains an arm, 250 checkpoints), simulated from
# each petclinic data set's fit, which reports H3's power at each candidate band (D7: the band itself is set from the horizon, not from power); for paper B, at the confirming samples' sizes, by resampling phase 2's
# repositories; the R cross-check again; the brief for lab note 3 (the freeze). The tag
# plan-v1 is the author's to set, by hand, after the decisions are settled and committed.
#   ./step11_freeze.sh [DATASET ...] [--replications R]
source "$(dirname "$0")/scripts/common.sh"
heavy_guard
tests
args=(); names=()
while [ $# -gt 0 ]; do case "$1" in --replications) args+=(--replications "$2"); shift 2;; *) names+=("$1"); shift;; esac; done
[ ${#names[@]} -gt 0 ] || read -r -a names <<< "$("$PY" -m placement_choice.nextstep names petclinic-60)"
for n in "${names[@]}"; do "$PY" -m placement_choice.model.power --from "$n" "${args[@]}"; done
# paper B: the confirming samples' sizes (300 people's repositories, 100 agent ones), from phase 2's data
if [ -f results/model/open-source-explore/forecast.json ]; then
  "$PY" -m placement_choice.model.power --from open-source-explore --histories --sizes 100 300 "${args[@]}"
  names+=(open-source-explore)
else
  echo "   ! phase 2 not modelled (results/model/open-source-explore): no power for paper B yet"
fi
note "the R cross-check, then brief 3"
"$PY" -m placement_choice.model.crosscheck
"$PY" -m placement_choice.brief 3 --dataset "${names[@]}"
"$PY" -m placement_choice.nextstep 11
