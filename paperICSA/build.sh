#!/usr/bin/env bash
# The ICSA 2027 New and Emerging Ideas paper: gathers its tables and figures from the petclinic
# exploration's results (results/model/petclinic-*) into results/paperICSA/, then typesets
# paperICSA/paper.tex there as results/paperICSA/paper.pdf. Computes nothing new: every number in
# the paper comes from a results file named in its table's notes, and the manifest hashes them.
# The rows counted in lines come from results/freedom/ (./explore_freedom.sh first).
#   paperICSA/build.sh [DATASET ...]        # default: every petclinic data set with a model
source "$(dirname "$0")/../scripts/common.sh"
"$PY" -m paperICSA.tables "$@"

OUT=results/paperICSA
if ! kpsewhich IEEEtran.cls >/dev/null 2>&1; then
  note "IEEEtran.cls not installed, so no PDF: sudo apt install texlive-publishers (the tables and figures are in $OUT)"
  exit 0
fi
note "typesetting paper.tex (pdflatex, bibtex, pdflatex twice; well under a minute)"
(
  cd "$OUT"
  export TEXINPUTS=../../paperICSA: BIBINPUTS=../../paperICSA:
  latex() { pdflatex -interaction=nonstopmode -halt-on-error paper.tex >paper.build.log 2>&1 \
              || { tail -30 paper.build.log >&2; echo "ERROR: pdflatex failed: $OUT/paper.build.log" >&2; exit 1; }; }
  rm -f paper.aux paper.bbl paper.blg paper.out  # a stale one from a failed run stops the next
  cp ../../paperICSA/paper.tex .
  latex
  bibtex paper >>paper.build.log 2>&1 || note "bibtex had warnings: $OUT/paper.build.log"
  latex
  latex
  rm paper.tex
)
pages=$(pdfinfo "$OUT/paper.pdf" 2>/dev/null | awk '/^Pages:/ {print $2}')
note "paper: $OUT/paper.pdf (${pages:-?} pages; the track's limit is 5, references included)"
[ -z "$pages" ] || [ "$pages" -le 5 ] || note "WARNING: over the 5-page limit"
note "the index: $OUT/INDEX.md"
