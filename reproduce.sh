#!/usr/bin/env bash
# Rerun every step of a phase from its raw inputs (PLAN.md §8.2). Measurements are redone (--force).
#   ./reproduce.sh 0|1|2|3
set -euo pipefail
cd "$(dirname "$0")"
case "${1:?phase 0, 1, 2 or 3}" in
  0) ./step02_selftest.sh ;;
  1) ./step03_pin_chains.sh && ./step04_measure_chains.sh --force && { ./step05_relevance.sh || echo "relevance skipped"; } \
       && ./step06_model.sh && ./step07_phase1_report.sh ;;
  2) ./step09_measure_histories.sh --force && ./step10_model_histories.sh ;;
  3) ./step11_freeze.sh ;;
  *) echo "phases 4 and 5 are run once, as registered" >&2; exit 1 ;;
esac
