#!/usr/bin/env bash
# Step 04, phase 1: measure every pinned chain: placements, candidate classes (size, S1 to S5, CK,
# PMD), sinew and its cores, problem labels -> results/measure/<dataset>/<arm>-chain<n>/. A chain already
# measured at the same head by this MEASURE_VERSION is skipped (--force redoes it). About 3 minutes a
# chain; the petclinic data sets are about 140 chains. Heavy: run nothing else beside it.
#   ./step04_measure_chains.sh [DATASET ...] [--force]
source "$(dirname "$0")/scripts/common.sh"
heavy_guard
tests
args=(); names=()
for a in "$@"; do if [ "$a" = "--force" ]; then args+=(--force); else names+=("$a"); fi; done
[ ${#names[@]} -gt 0 ] || read -r -a names <<< "$("$PY" -m placement_choice.nextstep names petclinic)"
"$PY" -m placement_choice.measure chains --dataset "${names[@]}" "${args[@]}"
"$PY" -m placement_choice.nextstep 04
