# Lab notes

One note per phase of the study (PLAN.md §8.1), and more where a phase has findings worth a note of
their own. Name each `YYYY-MM-DD-phaseN-short-title.md`.

Each note says:

1. **What was run:** the scripts, and the manifests of their outputs (commit, inputs, seeds).
2. **What was found:** quoting only numbers that appear in a generated output, with the file named.
3. **What changed as a result:** in the code, the measures or the plan (with its §11 row).
4. **What it means for the plan:** for the open decisions (§10), and for the next phase.

Notes are written after the phase's outputs exist and are not edited afterwards. A correction is a
new note that points to the old one.

The steps that end a phase write a **brief** in `briefs/` (`python -m placement_choice.brief N`):
what ran with each manifest, the generated tables to quote with their files, the open decisions,
the four headings with prompts, a plain outline for the blog post, and the next command. The brief is
regenerated; the note written from it is not.
