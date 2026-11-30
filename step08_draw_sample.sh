#!/usr/bin/env bash
# Step 08, phase 2: the open-source samples of the exploration: the development sample (copied from
# placement-gravity-study, two repositories, to try the history steps) and open-source-explore (D3: a
# fresh draw, seed 20261129). A sample is drawn once. Needs the network and `gh auth login`.
#   ./step08_draw_sample.sh [SAMPLE ...]
source "$(dirname "$0")/scripts/common.sh"
[ $# -gt 0 ] || set -- open-source-development open-source-explore
for s in "$@"; do note "drawing $s"; "$PY" -m placement_choice.histories draw "$s"; done
"$PY" -m placement_choice.nextstep 08
