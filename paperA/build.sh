#!/usr/bin/env bash
# Paper A's tables and figures, gathered from the generated results (results/model/...) into
# results/paperA/ (with --draft NAME ...: from exploration data sets, into results/paperA-draft/,
# marked as a draft). Computes nothing new: every value is copied from a results file named in the
# table's notes, and the manifest hashes them. Run by step 12 after the family's Holm.
#   paperA/build.sh [--draft DATASET ...]
source "$(dirname "$0")/../scripts/common.sh"
"$PY" -m paperA.tables "$@"
note "the index: results/paperA$([ "${1:-}" = --draft ] && echo -draft)/INDEX.md"
