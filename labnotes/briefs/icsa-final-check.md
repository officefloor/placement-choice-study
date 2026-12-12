# Brief: final independent check of the ICSA 2027 paper

For a fresh session that has not worked on the paper. Its job is to find what is wrong, not to
confirm that it is right. Give it this file and nothing else from the drafting sessions.

## What the paper is

`paperICSA/paper.tex`, built by `paperICSA/build.sh` into `results/paperICSA/paper.pdf`. A 5-page
submission to the ICSA 2027 New and Emerging Ideas track (IEEE format, double-anonymous, 5 pages
including references; abstract due 16 December 2026, paper 20 December 2026, anywhere on Earth).
Its acknowledgment says that separate sessions of the assistant "checked the text against the
generated results". This check is what makes that sentence true of the submitted version.

## Rules for the checking session

1. **Read `CLAUDE.md` first and keep to it.** In particular: the confirmatory data are locked. Do not
   read, list or open the ui runs (`~/placement-gravity-data/officehq-*`), `open-source-human-confirm`,
   `open-source-agent` or `open-source-human`. Nothing in this check needs them.
2. **Change nothing.** No edits to the paper, the scripts or the results; no commits; no step runs.
   Report only. (`paperICSA/build.sh` may be run to rebuild the PDF: it takes seconds and computes
   nothing new. It refuses if tracked files are uncommitted.)
3. **Quote the file for every finding**: the paper's line number, the generated file and the value
   found there.

## Check 1: every number against its generated file

Go through `paperICSA/paper.tex` from the abstract to the conclusion. For every number, range, count
("7 of 7"), ratio and date in the text, the tables and the captions:

1. Find the generated file it comes from. Most sentences carry a `% source:` comment naming it. The
   files are:
   - `results/paperICSA/table1_data.md`, `table2_holds.md`, `table3_open.md`, `table4_summary.md`
     (and the `.tex` twins the paper inputs), `example_daily_limit.md`;
   - `results/freedom/REPORT.md` and `results/freedom/summary.csv` (everything counted in lines);
   - `results/model/<analysis>/fits.json`, `point.json`, `hypotheses.json`, `manifest.json`.
2. Check the value matches to the precision printed, and that the sentence describes it correctly:
   the right form (Spring or OfficeFloor), the right direction (higher, lower), the right unit (class
   choices, lines, files, per problem), the right analysis.
3. List every number that has **no** generated source. The project's rule is that the paper quotes
   only generated outputs.

Known points to look at closely:

- Counts are over the **seven** analyses with 9 or 10 chains a form; the 2-chain analysis
  (`petclinic-just-solve-202608081920`) is left out of counts but kept in ranges. Check each count
  and each range against that rule, in the text as well as in the table. Counts in the text that are
  not in table 4 (for example "no difference in 5 of 7, OfficeFloor more in 2", "OfficeFloor's would
  be in 4 and Spring's in 1", "a difference of 0.04 and of 0.06") must be recounted from
  `results/freedom/summary.csv`.
- The caption of the evidence table still says "eight petclinic analyses" while counting over seven:
  say whether that reads correctly.
- The figure (`results/paperICSA/figures/figure1_births_concentration.png`): panel (a) is births
  against the top-3 share of class choices (`point.json`); panel (b) is births against the top-3
  files' share of lines added to files already there (`summary.csv`, measure `top3_later`). Check the
  caption and the two sentences that cite the figure say what the panels show.
- The worked example (Fig. 1 in the paper, the daily-limit problem): the code shown, the file names
  and "421 lines" against `results/paperICSA/example_daily_limit.md`.
- The description of each run's condition (Section IV, first paragraph) against the predecessor's
  record, `~/placement-gravity-study/PLAN.md` around lines 1080 to 1112, and the cost gate's baseline
  against `~/spring-petclinic-rest-long-degradation-test/harness/build_impact_baseline.py` and
  `baselines/officefloor.json`. These are reference only.
- The model and tool versions named in the paper against `results/versions.txt` and the manifests.

## Check 2: does each claim say no more than its evidence

Read the abstract, the introduction's summary of findings, the section headings in bold and the
conclusion. For each claim:

1. Is it worded as shown, or as exploratory? The evidence is exploratory and post hoc throughout;
   nothing may read as confirmed.
2. Is there causal wording ("decides", "causes", "forces" as a verb of fact) where only an
   association was measured? The paper's own position is "accumulation measured, not yet gravity
   shown as a cause".
3. Are the results against OfficeFloor stated as plainly as those for it? (Old lines removed or
   rewritten; the prompted runs closing the gap; black holes in OfficeFloor; sinew barely readable
   there.)
4. Does the abstract agree with the body, and the conclusion with both?

## Check 3: the plan paragraph against the plan

Section V describes the confirmatory plan. Check each statement against `PLAN.md` (§4 the model, §6
the hypotheses, §8.5 the gate, §11 rows 19 and 25): the hypotheses named (H1, H3, H4, S2, H12, and
the reading on what concentration costs, H16), the correction (Holm), the counts (250 change
requests, ten chains, four stacks), and that no direction is predicted for H16. The plan is a
**draft, not registered**: flag any sentence that says or implies it is registered, tagged or
time-stamped already.

## Check 4: references

For each entry of `paperICSA/refs.bib` that the paper cites: is it cited for something it says? Are
the authors, title, venue and year consistent with the comments in the file (several were checked
against arXiv or Crossref on 7 December 2026 and say so)? Entries still marked `CHECK` are open:
list them. `conserved2026` is deliberately anonymised for review; `longmethod2026` is deliberately
cited in the third person.

## Check 5: anonymity and format

1. In the built PDF: no author name except in reference [1] (third person, deliberate), no
   affiliation, no acknowledgment of people or funding, nothing in the PDF's metadata
   (`pdfinfo results/paperICSA/paper.pdf`).
2. In the text: OfficeFloor always in the third person; no "our framework", "our earlier study", "we
   previously".
3. The only link to material is `https://anonymous.4open.science/r/placement-choice-study-ACF0/`.
4. Pages: 5 or fewer, references included (`build.sh` prints the count). No `[ASK` or `CHECK` marks
   in the PDF text (`pdftotext`).
5. The acknowledgment discloses AI use as IEEE's guideline asks: the system named, the sections,
   the level of use.
6. LaTeX warnings in `results/paperICSA/paper.log`: overfull boxes, undefined references or
   citations.

## Check 6: read it as a reviewer would

Without the repository, from the PDF alone: list every term used before it is defined (mass, sinew,
forcing, home, relevance, event horizon, black hole, chain, analysis, class choice), every
sentence a reader outside the project could not follow, and the three strongest objections a
reviewer of this track would raise that the paper does not already answer.

## What to report

A numbered list, most serious first, each item with: where in the paper, what is wrong, the file
and value that show it, and a suggested correction. Then a short list of what was checked and found
right, so the coverage is visible. Say plainly what was **not** checked and why. Do not soften a
finding because it is against OfficeFloor or against the paper's main claim.
