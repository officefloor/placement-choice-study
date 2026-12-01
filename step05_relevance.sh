#!/usr/bin/env bash
# Step 05, phase 1: problem relevance (D5). A model (runs.yaml `relevance:`) reads each problem's spec
# and the class names only, never code, and names the classes the spec names or implies. Cached by
# prompt in results/relevance/<stream>/judgements.jsonl, so a rerun costs nothing. One call per problem:
# 60 for the petclinic stream, 20 for petclinic-20. The judge is Claude Code headless (`claude -p`), blind
# to the code (an empty folder, no tools); it needs CLAUDE_CODE_OAUTH_TOKEN (from `claude setup-token`).
#   ./step05_relevance.sh
source "$(dirname "$0")/scripts/common.sh"
read -r -a sixty <<< "$("$PY" -m placement_choice.nextstep names petclinic-60)"
read -r -a twenty <<< "$("$PY" -m placement_choice.nextstep names petclinic-20)"
note "the relevance judge (one API call a problem not yet cached)"
"$PY" -m placement_choice.relevance --dataset "${sixty[@]}"
[ ${#twenty[@]} -eq 0 ] || "$PY" -m placement_choice.relevance --dataset "${twenty[@]}"
"$PY" -m placement_choice.nextstep 05
