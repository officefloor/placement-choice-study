#!/usr/bin/env bash
# Run a step at the lowest priority, so it yields the CPU and the disk to other work on the machine
# (on the runner laptop: the ui runs' agents and test gates, whose Playwright tests have time limits).
#   ./low.sh ./step04_measure_chains.sh [its arguments]
# Everything the step starts (Java, R, the sampler) inherits the priority. The step runs as itself
# (exec, no extra process), so its banners, progress lines and one-heavy-job guard are unchanged.
# Low priority does not limit memory: a step still uses what it needs.
set -euo pipefail
[ $# -ge 1 ] || { echo "usage: ./low.sh ./stepNN_….sh [arguments]" >&2; exit 2; }
echo "[$(date +%H:%M:%S)] low.sh: running at low priority (nice 19, idle disk class): $*" >&2
exec nice -n 19 ionice -c 3 "$@"
