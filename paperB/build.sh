#!/usr/bin/env bash
# Paper B's tables and figures, gathered from the generated results (results/model/...) into
# results/paperB/ (with --draft NAME ...: from exploration data sets, into results/paperB-draft/,
# marked as a draft). Computes nothing new: every value is copied from a results file named in the
# table's notes, and the manifest hashes them. Run by step 13 after the family's Holm.
#   paperB/build.sh [--draft DATASET ...]
source "$(dirname "$0")/../scripts/common.sh"
"$PY" -m paperB.tables "$@"
note "the index: results/paperB$([ "${1:-}" = --draft ] && echo -draft)/INDEX.md"
