# placement-choice-study: working notes for Claude

## What this is

A study of what decides where an agent puts new code, and what makes it pile up. Each placement of
new lines is modelled as a choice among the classes of the codebase (McFadden's conditional logit),
with the forces measured directly: births of new classes, mass, size, sinew, forcing, and the loop
between sinew and forcing (event horizon, black hole). Spring and OfficeFloor are compared on the
same problems; the forces are set against shape and code-quality metrics as forecasts.

- `PLAN.md`: the plan. **Draft, not registered.** Read §2 (where it came from), §3 (definitions),
  §4 (the model), §5 (data roles), §8 (phases), §10 (open decisions D1 to D11) before building.
- `exploration/petclinic/`: the post hoc exploration the hypotheses came from (scratch scripts,
  pure Python). Its numbers are a lead, not a result: phase 1 put them through the real
  pipeline (lab note 1: births and concentration reproduce closely; three of the exploration's rows are
  not yet set beside the pipeline's).
- `labnotes/`: one note per phase (convention in its README). Blog posts are drafted in `blog/`
  (gitignored) and published on the author's blog, in the author's voice.
- `CLAUDE.local.md` (gitignored): who the author is, where things are published, and why the tracked
  files do not say. Read it with this file.

**Where the study stands (14 December 2026):** the plan is still a draft (no `plan-v1` tag). Phases 0
and 1 are built and run; phase 2's measurement is running and in trouble.

- **Phase 0, done** (lab note `labnotes/2026-12-11-phase0-building-the-pipeline.md`): the step scripts
  `step01_…` to `step13_…`, the package `placement_choice/`, tests, parameter recovery, the R
  cross-check; rebuilt to the decisions D1 to D11 and to the review of 30 November (PLAN.md §11 rows 7
  to 24: handlers removed, one core model for all code, sinew from re-use against chance, H3 read within
  a class, H4 a difference by volume, forced read ignoring injection, the gate after phase 1 written
  before it was run, §8.5). Since then: measurement streamed one unit at a time (MEASURE_VERSION 5), a
  guard that asks before a step runs on uncommitted code, a Java tool retried once when its JVM crashes.
- **Phase 1, done** (lab note `labnotes/2026-12-11-phase1-petclinic-through-the-pipeline.md`,
  `results/phase1/COMPARISON.md`): the eight petclinic analyses through the pipeline. Births are the
  solid finding (H1 holds in every analysis; mass pulls new code in both forms). The gate (§8.5): gates
  1 and 5 come out on their first line, each with one exception; gate 2 (the slope within a class) is
  mixed, and the slope on a class's own problem leans negative; gate 3 (the horizon) cannot close until
  the sinew that classes reach is reported; gate 6 (all of it roughly holds): no. Old code disturbed was
  added as a reading (H16, row 25): OfficeFloor disturbed more, against the form expected to spare it.
  The note asks for step 04 to be rerun clean before anything from it is quoted.
- **Phase 2, running:** the sample is drawn (step 08, `samples/open-source-explore`).
  `./step09_measure_histories.sh open-source-explore` was started on 12 December and is reading the 14
  largest repositories one at a time. **No repository has been measured yet: the first three each ran
  for 5 to 22 hours and failed** (`results/measure/open-source-explore/logs/solo.jsonl`, `solo.out`):
  openjdk/jdk (`git diff` died with a segmentation fault), apache/hive (a ClassCastException in
  `instrument/Pull.java`, `Pull.tokens`), OpenNMS/opennms (the JVM aborted, exit −6, after 20h48m in
  the trees before the units). The fourth (rstudio/rstudio) was running on 14 December. These look
  like faults in the tools on very large histories, not in the repositories: worth finding before more
  days are spent, and before step 10.
- **The prompt arm** (rows 26 and 27, 14 December) is planned, not built: see the next paragraph.

Left for the author before the tag: H3's band (D7); whether H3 is tested on every placement or on
changes to the class's own problem; whether one analysis in either form is enough for gate 2; the
horizon on the total or the rate, and a reported figure for the sinew classes reach (gate 3); gate 2's
figure for a flat slope; for the prompt arm, the count that marks a chain leaving its convention and
the wording of the two targets. Proposed in lab note 1 and not made: fits that say "not estimable" when
they separate, and the exploration's three missing rows beside the pipeline's.
Each step ends by printing the next command; steps 02, 07, 10, 11, 12 and 13 write the brief for a lab
note in `labnotes/briefs/`. **Next: settle step 09's failures, let it finish (run it again to resume),
then `./step10_model_histories.sh` (lab note 2), where gates 2 and 3 are read again.**

**The ICSA 2027 paper (submitted 14 December 2026):** `paperICSA/paper2.tex`, "Architectural Drift by
Instruction", was submitted to the New and Emerging Ideas track, built at commit `b984206` (the rebuild
is `76b3c05`), and replaced on 17 December 2026 by the version built at `9e2896a` (its text is
`c0b6f78`: the choice model claimed as new and as a measure of the architecture, not of code quality;
Ma, Mockus et al. cited; seven trims to keep 5 pages); `paperICSA/paper.tex`, written beside it, was not submitted. It is exploratory, on the
petclinic data only: a prompt that states a structural target can move an agent's code out of its
style's conventions (under the cost formula, Spring's advice and aspects in three of ten chains), with
OfficeFloor as the reference and a prompt arm planned to test it (PLAN.md §5 and §11 rows 26 and 27;
still open there: what count marks a chain leaving its convention, and the wording of the two targets).
The PDF can be replaced until 20 December 2026; notification is 19 January 2027, camera-ready
29 January. The anonymised copy of the repository that the paper links stands as of 7 December and is
not being updated (the paper says what it holds and what is later). Until the review is over, treat
`paper2.tex` as submitted: change it only when the author asks, and rebuild with `paperICSA/build.sh`
from a clean tree (`paperICSA/README.md` has the tables and their sources).

## Rules

1. **The confirmatory data are locked.** Never read, fit, simulate, project or even list the
   contents of: the ui runs (`~/placement-gravity-data/officehq-*`, Runs A and B; later Runs C and
   D), `open-source-human-confirm`, `open-source-agent`, and `open-source-human` (it stays locked: D3
   chose a fresh draw, `open-source-explore`). Not even "a quick look". The lock is to be built into the code (PLAN.md
   §8.3) and tested in phase 0. Exploration data: the eight petclinic analyses, `open-source-explore` and
   the predecessor's two-repository `open-source-development` sample (for dry runs only).
2. **Every result comes from a committed script.** No numbers from hand-typed commands in a lab
   note, plan or paper; quote only generated outputs and name the file. Each output carries a
   manifest (commit, inputs' hashes, seeds, command). Scratch exploration is fine for thinking, but
   anything reported is regenerated by the pipeline.
3. **Build fresh.** The predecessor's code (`~/placement-gravity-study`) went through heavy churn.
   Read it for reference (what was measured and how, its pitfalls, its pinned tools), then write
   clean code here. Do not copy its modules wholesale. Pinned external tools (OfficeFloorSlim,
   CK, PMD, RefactoringMiner, CodeTracker, the sampler) can be reused at the same pins.
4. **Git:** commit straight to `main`, only when the author asks ("commit" means commit, not push or
   tag). Push only when asked. **Never set a registration tag (`plan-v1`) unless the author explicitly
   asks**: the tag is the registration and its timing is his. End commit messages with the
   Co-Authored-By line the session gives. (Why: in the predecessor a tag was once set after "add …
   and commit", and he had not been ready for it; a branch was once made, and he asked for it merged
   straight back: the history on `main` is the plan's record.) After finishing work, say it is ready
   to commit, push or tag, and wait.
5. **Check for running work before editing code or starting anything heavy:**
   `pgrep -af 'step[0-9]|placement_|analyse.R|Rscript|python -m'`. The author runs the steps himself:
   do not start step runs; say which command to run next. The machine has 14 GB: never run two heavy
   jobs (measurement, bootstrap, R self-test) at once. (Why: in the predecessor a running step picked
   up uncommitted edits, and an R self-test beside a measurement ran the machine out of memory and
   the measurement had to be redone.) If something is running, say so, and touch only files it does
   not read (PLAN.md, README, lab notes).
6. **Explain plainly.** The author is not an academic: concrete picture first, jargon second. Keep
   lists of points numbered so he can answer by number. Frame rigour as what makes the evidence
   stronger, not as academic requirements. His goal is structural evidence (dispersion rather than
   concentration), not agent cost, tokens or time. He thinks in physics terms (gravity, mass, sinew,
   event horizon, black hole) and wants the study defined that way. The git tag is registration
   enough: formal rigour beyond it (external deposit of the plan) is left to independent
   replication; do not raise it again. Walk through decisions one at a time, with enough context
   to answer.
7. **Even-handed between the forms** (why: `CLAUDE.local.md`). Report results against OfficeFloor as prominently as results for
   it. The plan's H3 predicts *no* difference between the forms; keep it that way unless he changes it.
8. **Every script shows progress.** Steps print a start banner and their total time; counted work
   prints n of total, elapsed and time left; a stretch with no count of its own (a Java, R or
   sampler batch) says when it started and when it should finish, and a line a minute until it
   ends (`placement_choice/progress.py`). New code keeps to this, so a run never looks hung and its
   timings show whether a full run is feasible.

## The steps

| Step | Phase | Does |
|---|---|---|
| `step01_setup.sh` | 0 | environment, pinned tools, R |
| `step02_selftest.sh` | 0 | tests (the lock among them), parameter recovery, R cross-check; brief 0 |
| `step03_pin_chains.sh` | 1 | petclinic heads from the predecessor's `results/heads.tsv` into `pins/heads.tsv` |
| `step04_measure_chains.sh` | 1 | `results/measure/<dataset>/<arm>-chain<n>/` (heavy, ~3 min a chain) |
| `step05_relevance.sh` | 1 | D5's judge (Anthropic API, cached) |
| `step06_model.sh` | 1 | `results/model/<dataset>/REPORT.md` |
| `step07_phase1_report.sh` | 1 | exploration beside pipeline; brief 1 |
| `step08`–`step10` | 2 | draw, measure, model the histories; brief 2 |
| `step11_freeze.sh` | 3 | power, cross-check again; brief 3 (the tag is the author's) |
| `step12`, `step13` | 4, 5 | locked until `plan-v1` |

Module map: `registry` (runs.yaml and the lock), `manifest`, `chains`/`histories`/`pin` (inputs),
`measure` + `lines` + `tools` + `cores` (tables; `cores` is sinew from change), `model/` (`data`,
`fitting`, `parts`, `forecast`, `analyse`, `family`, `synth`, `recovery`, `size`, `crosscheck`, `power`),
`relevance`, `compare`, `brief`, `nextstep`, `paper` + `progress`. The papers' tables and figures:
`paperA/` and `paperB/` (`build.sh`; gathered from results only; `runs.yaml` `papers` says what each tests).

## Phase 0: what was to be built (PLAN.md §7, §8)

In roughly this order, each with tests:

1. **Environment:** `setup.sh` (venv, pinned tools, JDK 17, R with the packages the model's cross-
   check needs). Unlike the scratch scripts, use proper libraries (numpy/scipy or statsmodels for the
   fits; R `survival::clogit` or `mclogit` as the cross-check).
2. **`runs.yaml` and the lock:** each data set with its role (`exploration` or `confirmation`); the
   loader refuses a confirmation set unless the tag `plan-v1` exists and is an ancestor of HEAD. A
   test proves it.
3. **Manifests:** one helper every step uses to write its manifest.
4. **Measurement,** per checkpoint (chains) or commit (histories):
   - placements: host, class, new lines against edits (the §4.4 rule: a line inserted between an
     earlier problem's lines is an edit), re-placements set apart, forced (no other class could
     take the code), bindings to class members;
   - the candidate classes in the tree before each checkpoint, with size;
   - S1 to S5 (long, not slimmable, junction, complexity outlier, Gini) **for every class**, plus
     coupling/cohesion, PMD GodClass, change-frequency hotspots (for S2's contest);
   - sinew per class and checkpoint (written out, and read lagged, D6);
   - the problem labels (`type`, `mutates`). (Handlers were built, then removed: §11 row 7.)
5. **The model:** birth logit; conditional logit for the choice; forcing logit; the loop; the
   simulation; the forecasts (S2, H12). Errors grouped by chain; cluster bootstrap.
6. **Parameter recovery:** simulate data from known forces, fit, and check the fit gets them back.
   This is the main proof the model code is right.
7. **Reports and the lab-note helper,** generated from outputs; `reproduce.sh` per phase.

## The predecessor, closed

placement-gravity-study (`~/placement-gravity-study`; its remote is in `CLAUDE.local.md`) was
closed on 29 November 2026 (its PLAN.md §9 row 141) after its petclinic replications were read under
its plan-v1. Its primary test (the ui runs) and its unread open-source samples were handed on unread
to this study (its runs.yaml puts them on stage `closed`, so no step there reads them); its amendment
rows 132 to 140 (plan-v1.1) were recorded as never registered. This study's hypotheses came from post
hoc exploration of its petclinic data, so petclinic is exploration here, never confirmation. Its
closing lab note was drafted in its `blog/` folder.

## Where to look in the predecessor (`~/placement-gravity-study`, reference only)

| Need | Predecessor file |
|---|---|
| Walking a chain's checkpoints, the Java pass, endpoints/handlers | `placement_gravity/chain.py`, `instrument/Pull.java` |
| Hosts, forced (`choice_class`), bindings, classes, containers (size per class) | `placement_gravity/tables.py` (`container_rows`, `class_rows`, `addition_rows`) |
| Following a problem's lines (edit against addition) | `placement_gravity/lines.py` |
| Shape measures S1 to S5; the literature's measures (CK, PMD) | `placement_gravity/shape.py`, `placement_gravity/literature.py` |
| Control flow of a host (where else code could go) | `placement_gravity/flow.py` |
| Open-source histories; samples and the sampler | `placement_gravity/history.py`, `runs.yaml` (`samples:`), `lib/sampler` |
| Fetching and pinning runs; the registration guard | `placement_gravity/runs.py`, `results/heads.tsv` |
| Refactorings set apart | `placement_gravity/refactor.py`, `refactor/` |
| Pinned tools and how they're installed | `setup.sh`, `step01_setup.sh`, `requirements.txt` |
| What went wrong before | its `PLAN.md` §9 (141 rows of revisions), and the memory notes it left |

The petclinic inputs: streams `~/spring-petclinic-rest-long-degradation-test` (pinned refs in the
predecessor's `runs.yaml`, `streams:`), chains in `~/compare/spring` and `~/compare/officefloor`
(branches `evolve/{run}/{strategy}/{arm}/chain{n}`), heads pinned in the predecessor's
`results/heads.tsv`. The predecessor's measured tables are in its `results/measure/` (not in git,
and partly rewritten by a stopped rerun: regenerate here rather than reuse).
