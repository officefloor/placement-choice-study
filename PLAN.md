# Plan: the forces that place new code

> **Status: DRAFT, not registered (29 November 2026).** Nothing confirmatory has been read. The
> study runs in phases (§8): the scripted pipeline is built and tested, run on the exploratory data
> sets with a lab note at each, and only then is the plan frozen and tagged `plan-v1` and the
> confirmatory data (§5) read. The hypotheses come from exploration on data already read (§2); they
> are not supported by it.
>
> Successor to [placement-gravity-study](../placement-gravity-study) (registered `plan-v1`,
> 28 November 2026; amended `plan-v1.1`, untagged), which finishes as registered (§8). Its
> hypothesis numbers (H1 to H10) are not this plan's: the numbers here are new.

## 1. The question and the claim

**Question.** When an agent adds new solution complexity to a codebase, what decides where it goes,
and what makes it pile up?

**Claim.** The form of the code decides how new solution complexity is placed. A handler-and-methods
form (Spring) rarely opens a new class for new code, so new code piles onto a few classes by their
mass. Once a class holds enough sinew, the new code arriving there is forced, in any form. Forced
code adds sinew, so the loop builds a class past an event horizon, where most of the new code
reaching it has nowhere else to go: a black hole. Function injection (OfficeFloor) keeps opening
new classes, so few classes gather the mass to enter the loop.

**And against the literature.** Shape and the other code-quality metrics are the shape of the
solution matching the problem. They describe concentration after it has happened; the forces above
cause it. So the forces, not shape, are what to measure, and they forecast where code goes and which
classes become black holes, where shape does not.

The vocabulary is physical on purpose (§3): births, mass, sinew, forcing, the loop, the event
horizon. Each word is a measured quantity.

## 2. Where this came from

placement-gravity-study registered ten hypotheses about forced placement and read them on eight
petclinic replications (Spring against OfficeFloor, one stream of 60 problems, four agent
conditions). Most of its confirmatory hypotheses were not supported there; it is reported as
registered (§8).

After its results were read, a discrete-choice view was explored on the same data
(`exploration/petclinic/`, with its own README). That exploration is the source of every hypothesis
below. **It is post hoc**: the model was built by looking at these data, so petclinic is
exploration only and is not read again for any verdict here.

What it suggested, in short (numbers per analysis are in the exploration outputs):

| Finding | Petclinic, exploratory |
|---|---|
| Same amount of code per problem in both forms | ratio 0.80 to 0.97 |
| Very different concentration of it | top 3 classes: Spring 71 to 87%, OfficeFloor 23 to 31% |
| Births: new code into a new class | Spring 12 to 15%, OfficeFloor 54 to 64% |
| Where new lines go is led by mass | weight 1.2 to 2.3, both forms |
| Size pulls harder in Spring | 6 of 7 analyses |
| Forcing rises with sinew, by about the same slope in both forms | slope about 1; two runs flat |
| The loop: sinew added per forced placement against per chosen one | about 1 against about 0.1 |
| Swapping births swaps the forms' concentration (simulation) | effective classes 4 → 31 (Spring), 52 → 12 (OfficeFloor) |
| Mutative new lines go to the mutated problem's classes | 78 to 95% |
| Handler first: OfficeFloor's early additive code in handlers, then not; Spring's level | 50 to 67% then 0 to 9%; Spring flat |

Things it also showed, which shape this plan:

- Shape stand-ins **did** carry weight in the choice model (OfficeFloor's big single method). So
  this plan does not claim shape has no pull; it claims forces forecast and shape does not (S2).
- Sinew and forcing are related by construction (both read bindings to class members), so sinew is
  read lagged (§3).
- The simulation under-predicted concentration, more in OfficeFloor: something is missing, most
  likely the problem pointing at the same classes. Hence the problem-relevance term (§3).
- **Petclinic has one endpoint.** Its stream sends every rule through `POST /api/owners`, so one
  handler and one controller receive nearly everything. Whatever exploration says about handlers
  (handler first, the handler's pull, planets per endpoint) rests on a single handler and is the
  weakest part of it. The ui stream has many endpoints, so handlers are first read properly there.
  Open-source repositories cannot be expected to have handlers, so the histories are read without
  the handler term (§3). Handlers were later removed from the study altogether (§11 row 7).
- The sinew loop barely mattered over 60 checkpoints; if there is a black-hole regime it is later,
  which is why the 250-checkpoint ui runs and long histories are the confirmatory data.

## 3. Definitions

| Term | Definition (to be frozen) |
|---|---|
| **Placement** | One host (method) receiving code at one checkpoint or commit, as measured by placement-gravity-study's step 4 (`hosts.csv`). Re-placements (code moved, not written) are set apart. |
| **New lines / edit** | By line, not by problem label. A placement is **new lines** if it adds lines and changes or removes none of the existing lines; an **edit** otherwise. The finer rule of placement-gravity-study §4.4 (a line inserted between an earlier problem's lines is an edit) is the one to freeze. New lines are open to placement; edits are already placed. |
| **Additive / mutative problem** | The stream's own label (`type`, `mutates`), kept for H5's labelled reading. In the model a unit is **mutative by line**: it edits existing lines of a class (§11 rows 7 and 8), read the same on any code. In histories there are no labels. |
| **Class choice** | One class receiving new lines in one checkpoint (D4; the method level is reported beside it). The candidates are the classes in the tree before the checkpoint. |
| **Birth** | A class choice into a class not in the tree before. |
| **Mass** | Earlier class choices into the class, in this chain or history. |
| **Size** | The class's volume (positions of its methods' bodies). **A symptom** (D1): necessary for a black hole and growing with whatever causes it; neither a force in paper B's contest nor a shape metric. |
| **Sinew** | What the changes into a class keep coming back to (§11 row 7). From the changes into the class (a change of one is not change), read **k units before** the placement (D6): which members (fields and methods) each change bound to. A **core member** is re-used by more changes than chance allows (each change drawing its members at random from the class; binomial, Holm at 5% over the members). Core members are grouped into **cores**, split only where groups **avoid** each other (used together less than chance, hypergeometric; average linkage). **Sinew** is the re-use summed over the core members; **veins** are the other members bound. Each evolving class is read as a **gas cloud** (no core), **single core**, **several cores** (two masses in one space: the worst), or **too early to tell** (fewer changes than its size needs for a core to show). Read from changes only, never the code: the internals of a class are seen only through how it moves under change. |
| **Forced** | The placement had no other class it could go to (placement-gravity-study's `choice_class` = 0). |
| **Handler** | **Removed from the study (§11 row 7).** Whether a class holds an endpoint handler is not read: the same assessment then applies to any code, agent runs and open-source histories alike. A new handler is new code like any other. |
| **Home** | The classes whose existing lines the same change edits (edits or removals, re-placements set apart): a change that edits a class and adds new code is mutating it. **By line, not by label** (§11 row 7), so it is read the same on any code. On the agent runs the stream's labels (`mutates`: the class holds code of the problem mutated) give a second reading beside it. |
| **Problem relevance** | The class is named or implied by the problem's specification, judged blind to the code (D5). |
| **Shape and quality metrics** | Not forces: S1 long method, S2 not slimmable, S3 junction, S4 complexity outlier, S5 Gini of the class's methods; coupling (calls in and out) and cohesion (LCOM); PMD GodClass; change-frequency hotspots. |
| **Event horizon** | The sinew at which half of a class's new code is forced (D2). Exploration put it at about 3 to 9 members. |
| **Black hole** | A class past the event horizon. |
| **Birth size** | A birth is static: its internals are not yet moving, so only its size is known. A birth large against the codebase's earlier births is a **big-planet birth**: a flag of concentration (warn, not prevent), reported as a reading. Its forces are read once changes arrive. |

## 4. The model

Four parts, fitted per form, plus a check by simulation.

1. **Birth.** Whether a class choice opens a new class: a binary logit on the unit's kind (mutative by line), the
   stage of the stream and the form.
2. **Choice.** Which existing class: McFadden's conditional logit,
   P(i) = exp(β·x_i) / Σ_j exp(β·x_j), over every class in the tree, with x the core forces (mass,
   size, home by line, sinew), each on log(1 + value); beside it, where the agent runs give them, the
   labelled home and problem relevance (an indicator). With mass
   alone it is preferential attachment, k^γ (Overgoor, Benson and Ugander 2019).
3. **Forcing.** Whether a placement into an existing class is forced: a binary logit on lagged
   sinew, mass, size, the unit's kind (mutative by line) and stage (paper B's forecasts leave size out).
4. **The loop.** Sinew gained per forced placement and per chosen one; the event horizon from part
   3's fitted curve.
5. **Simulation check.** Each chain replayed: births, choices and forcing drawn from the fitted
   model, its concentration compared with what was seen.

Estimation: maximum likelihood; errors grouped by chain (or repository), with a cluster bootstrap
for the confirmatory p-values (1,000 refits, seed fixed at registration). A method-level choice
(which method new lines go into) is reported beside the class level (D4).

## 5. Data and roles

| Data | Role | State |
|---|---|---|
| petclinic replications (8 analyses) | **exploration** | read; source of the hypotheses |
| `open-source-explore` (fresh draw, 300 repositories, seed 20261129, the confirming set's criteria) | **exploration** (D3) | to be drawn (step 08) |
| `open-source-human` (corpus B first set, 300 repositories, seed 20261101) | unused (D3) | unread; locked |
| ui-primary: Runs A and B (Angular × TanStack, Spring × OfficeFloor; 10 chains a stack; checkpoint 250) | **confirmatory, paper A and S2** | unread; locked |
| Runs C (no injection) and D (no encapsulation) | confirmatory, paper A, each against the stacks of its front end | not yet run |
| `open-source-human-confirm` (300, seed 20261118, without the first set) | **confirmatory, paper B** | unread; locked |
| `open-source-agent` (corpus C, 100, seed 20261119) | confirmatory, paper B, agent code | unread; locked |

Locked means nothing is read, fitted, simulated or projected on it before the tag; the scripts enforce it (§8.3). The ui runs are
read only when every chain is at checkpoint 250, or not at all (as the predecessor's §3.1a). The
ui-primary's design, including that the arm and the run are confounded within each front-end pair,
is the predecessor's §3.1a, unchanged.

## 6. Hypotheses

Each paper has its own confirmatory family, Holm-corrected at α = 0.05 within it. Each paper
reports every hypothesis assigned to it, whatever the verdict. The verdicts are the predecessor's
(supported; not supported; reversed; not testable; not estimable).

### Paper A: the physics of placement (ui-primary; Runs C and D)

**Confirmatory (Holm over three):**

| | Hypothesis | Read on | Passes when | Exploration |
|---|---|---|---|---|
| **H1. Birth** | Spring opens a new class for new code less often than OfficeFloor | every class choice: is it a birth? | the arm's odds ratio below 1, whole 95% interval | 12–15% against 54–64% |
| **H3. Sinew forces, in both forms** | The more sinew, the more new code arriving is forced, by the same law in both forms | part 3's sinew slope, per arm | above 0 in each arm, **and** the difference inside the equivalence margin (D7) | about 1 in both; two runs flat |
| **H4. Past the horizon** | More of Spring's evolving code is trapped past the event horizon | per chain at its end: the volume of black holes over the volume of evolving classes (code in at least two changes). Beside it, as readings: the share of evolving classes past the horizon, the same out of every receiving class, the largest black hole's share, and the share of new lines placed into classes already past the horizon | the arm ratio above 1, whole interval | by count 11–22% against 0–7%; by volume not looked at |

**Secondary:**

| | Hypothesis | Exploration |
|---|---|---|
| **H2. Pull of size (a reading, D1)** | Among existing classes, size pulls new code harder in Spring: size weight in part 2, Spring minus OfficeFloor, reported with its interval, not tested | higher in Spring in 6 of 7 |
| **H5. Mutative code goes home** | New lines of a change that edits existing code go to the classes it edits (home by line), in both forms; on the agent runs, the labelled reading beside it | 78–95% (by label) |
| **H7. The loop** | A forced placement adds more sinew than a chosen one, in both forms | about 1 against 0.1 |
| **H8. How much births explain** | How much of the concentration gap between the forms the birth rate explains: (1) the fitted model's concentration against the observed (effective classes, simulated over observed, per form); (2) the share of the gap closed when the forms' birth rates are swapped (0% none, 100% all); (3) whether Run D, with the highest birth rate, is also the least concentrated; (4) beside it, accretion after birth per form, the counterweight | swap: effective classes 4 → 31 (Spring), 52 → 12 (OfficeFloor); OfficeFloor over-spread |
| **H10. The cost** | Black holes fill their encapsulation and add link weight faster than other receiving classes | not looked at |
| **S1. The problem sets the amount, the form the place** | Per problem, the forms add about the same amount of code (ratio inside 0.8 to 1.25) while concentration differs (ratio outside it) | 0.80–0.97; concentration 3–4× (not under the cohesion prompt) |

**Extra forms (each against the stacks of its front end):**

| Run | Prediction | Read as |
|---|---|---|
| **C, no injection** | the steepest sinew forcing and the most black holes | **confirmatory, in the extra forms' own family (Holm over three, with D1):** C1, C's sinew slope above both the Spring and the OfficeFloor arm of its front end (each difference's whole interval above 0); C2, C's black-hole volume share (H4's measure) above both (each ratio's whole interval above 1) |
| **D, no encapsulation** | the highest birth rate; sinew forcing weakest, as nothing holds the data in one class | **D1, confirmatory (same family):** D's birth rate above both the Spring and the OfficeFloor arm of its front end (each odds ratio's whole interval above 1). **Sinew slope, a reading only:** with its data public, code binds to other classes' open fields, which sinew (a class's own members) does not count, so D has little sinew by definition; testing it would need sinew redefined to take in public data |

### Paper B: forces, not shape (open-source confirmatory sample; S2 also on ui-primary)

**Confirmatory (Holm over two):**

| | Hypothesis | Read on | Passes when |
|---|---|---|---|
| **S2. Forces forecast; shape does not** | The forces model predicts where the next placements go, and which classes cross the horizon, better than shape and quality metrics; adding the metrics to the forces adds little | held-out later part of each chain and history | forces beat every metric model on the frozen score (D8), and the metrics' added gain is below the frozen margin |
| **H12. Forecasting the black hole** | Fitted on the first part of each history, the model predicts which classes cross the horizon later | `open-source-human-confirm` | AUC above change-frequency hotspots, whole interval; size alone reported beside it as a reading (D1) |

**Secondary:**

| | Hypothesis |
|---|---|
| **S3. Forces come first, shape follows** | Across classes alive at the 60% cut and the end: forces at the cut predicting shape at the end, minus shape at the cut predicting forces at the end (standardised, with its interval); above 0 supports forces first. The same read for size against the forces: does size track them, or lag behind (D1)? |
| **H9. What draws code in** | Shape (S1–S5) added to the core model: the gain in held-out log probability per choice, with its interval; read as supporting the forces when under 10% of the forces' own gain over blind guessing (D8's yardstick) |
| **H11. Sinew forces in ordinary code** | H3's slope is above 0 in people's histories, read with the same model as the agent runs |
| **H13. And in agent code** | H3's slope is above 0 in `open-source-agent` |

## 7. Measurement

Carried over from placement-gravity-study (§11 row 5: its instrument copied into `instrument/` and tidied,
the rest rewritten here, not imported at a pinned commit): step 4 (chains) and step 7
(histories); `hosts.csv` (placements, forcing, bindings, new lines and edits); `containers.csv`
(candidates and size); `lines.follow`; the shape pass (S1–S5); endpoints and handlers; the encapsulation, link-weight and
co-change measures; the samplers and samples; the cluster bootstrap.

To be built before the tag:

1. `containers.csv` from step 7 (it is written by step 4 only).
2. S1–S5 written per class and checkpoint, for every class, not only where code landed.
3. Sinew per class and checkpoint, written by steps 4 and 7.
4. Problem relevance per class and problem (D5).
5. The model (`placement_choice/`): the four parts, the simulation, the forecasts, with tests and
   an R cross-check of the conditional logit (`survival::clogit` or `mclogit`).
6. A rerun of placement-gravity-study's step 4 on the petclinic analyses (it was stopped on
   29 November 2026 part-way), so the exploration data carry the endpoint counts throughout.

## 8. How the study is run: phases, scripts and lab notes

The exploratory data sets are run first, through the same scripts the confirmatory data will go
through. That tests the code and its results where finding a mistake costs nothing, and lets each
phase's findings be written up before the next. Every result is generated by a script and can be
traced back to it, so the study can be reviewed and replicated independently.

### 8.1 Phases

| Phase | Data | What it does | Ends with |
|---|---|---|---|
| **0. Build** | fixtures and synthetic data | Code the measurement additions (§7) and the model; tests; **parameter recovery**: data simulated from known forces (birth rate, weights, sinew slope, loop) must be fitted back to them within their intervals | lab note 0: the pipeline, its tests, recovery results |
| **1. Petclinic** | the 8 petclinic analyses (exploration) | Rerun everything in `exploration/petclinic/` through the scripted pipeline. The ad hoc results must be reproduced, or each difference explained | lab note 1: what holds, what changed, what the code fixed |
| **2. Open-source exploration** | the exploratory open-source set (D3) | The model on people's histories, the same as on the agent runs: commits as units, new lines against edits, no forms; the forecast (S2, H12) tried on a split of each history | lab note 2 |
| **3. Freeze** | none new | Settle D1 to D10 from phases 1 and 2; power at the ui design and the confirmatory samples' sizes, by simulation from the phase 1 and 2 fits; final review of plan and code | the tag `plan-v1`: registration |
| **4. Paper A confirmation** | ui-primary (Runs A and B), then Runs C and D when made | The registered analysis, unchanged | lab note 4; paper A's verdicts |
| **5. Paper B confirmation** | `open-source-human-confirm`, `open-source-agent`; S2 on ui-primary | The registered analysis, unchanged | lab note 5; paper B's verdicts |

Phases 0 to 3 may change the code, the measures and this plan; each change is a row in §11. After
the tag, a change is a dated amendment, and anything it touches is reported both ways.

### 8.2 Scripts

- **One script per step,** numbered in the order they run (`step01_…sh` and on), each calling the
  package (`placement_choice/`) with its inputs named in `runs.yaml`. No result is produced by hand
  or by a command typed outside a script.
- **Each output directory carries a manifest:** the step, the command, the commit of this study and
  of the imported placement-gravity-study code, the seeds, and a hash of every input file read.
- **Reports, tables and figures are generated** from the outputs by scripts. A lab note or paper
  quotes only numbers that appear in a generated output, and names the file.
- **`reproduce.sh`** reruns every step of a phase from the raw inputs.
- **Tests** run before every step (`pytest`), and the R cross-check of the conditional logit runs in
  phase 0 and again before the tag.

### 8.3 The lock on the confirmatory data

`runs.yaml` gives each data set a role: `exploration` or `confirmation`. The scripts refuse to read
a data set whose role is `confirmation` unless the registration tag `plan-v1` exists and is an
ancestor of the commit being run. The lock is in the code, not only in this plan, and its test is
part of phase 0.

### 8.4 Lab notes

`labnotes/`, one per phase (and more where a phase has findings worth a note of their own), dated,
written after the phase's outputs exist. Each says what was run (the scripts and their manifests),
what was found (quoting generated outputs only), what was changed as a result, and what it means
for the plan. The notes from phases 0 to 3 are the exploratory record the papers cite.

## 9. Papers and reports

1. **Report: placement-gravity-study.** Its registered hypotheses and verdicts as they stand, its
   readings, and the exploration that led here.
2. **Paper A: the physics of placement.** §6, paper A.
3. **Paper B: forces, not shape.** §6, paper B.
4. Later, if paper B holds: an erosion tool that ranks class members by the number of distinct
   problems binding to them (the fuel), and forecasts black holes. It identifies each class's sinew
   and asks an AI, given the problem space, whether that sinew belongs in one encapsulation or
   should be split: whether data belong together is a question only the problem can answer.
   It reads changes, never the code (AI-written code may outgrow human review): a big-planet birth is
   warned about; an evolving class's cores and veins are found from its changes and fed back to the
   problem space; a class nearing the horizon is flagged while the refactor is still easy.

Both papers cite the report, so the hypotheses' exploratory origin is on the record.

## 10. Open decisions (before the tag)

| | Decision | Notes |
|---|---|---|
| **D1** | Size: force, shape or symptom | **Decided (§11 row 7):** size is a **symptom**, the necessary condition for a black hole that grows with whatever lies under it. Size is **a reading, never a confirmatory test** in paper B: it is not among the forces, not among the shape metrics, and no hypothesis passes or fails by it. Size alone is reported beside every forecast, so a reader can side with size; where size does not follow the cause, that supports the forces. Whether size tracks the forces, or lags behind them, is reported (S3) |
| **D2** | The event horizon | **Decided (§11 row 7):** the sinew at which half of the new code arriving is forced, from the forcing model fitted on both forms together: one horizon, one ruler for both |
| **D3** | The exploratory open-source set | **Decided (§11 row 5):** a fresh draw, `open-source-explore`, seed 20261129, the confirming set's criteria. `open-source-human` stays locked and unused. Any overlap is dropped from the confirming sets when they are read |
| **D4** | The unit of choice | **Decided (§11 row 7):** the class per checkpoint is the unit every hypothesis is tested on; the method level (which method receives new lines) is reported beside it, not tested. The method-level reading is still to build |
| **D5** | Problem relevance | **Decided (§11 row 5):** an LLM judge (`claude-opus-5-5`, runs.yaml `relevance:`) reads only the problem's spec and the class names, never the code; each judgement cached by its prompt. Histories have no spec and are read without it |
| **D6** | The lag of sinew | **Decided (§11 row 7):** one unit (a checkpoint, or a commit as merged). With sinew redefined as re-use beyond chance, a single change cannot make sinew, so a longer lag is not needed |
| **D7** | H3's equivalence margin | **Decided (§11 row 7):** a ratio of the two forms' sinew slopes, so it survives sinew's redefinition: 0.8 to 1.25 if the ui design (10 chains a form) has at least 80% power to pass it when the law is the same, else 0.67 to 1.5; if neither, the paper says H3's equivalence part is underpowered. Power by simulation from the exploration fits at the freeze (step 11), never from locked data |
| **D8** | S2's score and margin | **Decided (§11 row 7):** fitted on the first 60% of each chain or history, scored on the rest with everything frozen at the cut. Where code goes: mean held-out log probability per choice; crossing the horizon: AUC over evolving classes. "Adds little": the metrics add less than 10% of the forces' own gain over blind guessing (uniform), so it means the same in small and large codebases |
| **D9** | Whether mass enters H2 | **Decided (§11 row 7):** no. H2 is read on size alone; mass stays in the model and is reported as a secondary reading |
| **D10** | Whether S2 or H12 also enters paper A's family | **Decided (§11 row 7):** no. Paper A is about the physics; paper B sets the forces against the literature's shape and quality measures, the ui forecast among its data sets. No result counts in both |
| **D11** | Exploratory agent data with many endpoints | **Moot (§11 row 7):** handlers are removed from the study, and with them H6 and H14 |

## 11. Amendments

| Row | Date | Change |
|---|---|---|
| 1 | 29 November 2026 | Draft written. |
| 2 | 29 November 2026 | Phases, scripts, the code lock on the confirmatory data and lab notes (§8): the exploratory data sets are run first through the same scripts, the plan frozen only after them. Papers, decisions and amendments renumbered to §9 to §11. |
| 3 | 29 November 2026 | Petclinic's single endpoint recorded as a limit of the exploration (§2); entry points defined for repositories without handlers (§3); H6 read per handler, H14 planets per handler added, H11 read with and without handlers (§6); phase 2 to include repositories of each kind (§8.1); D11 and D12 added. |
| 4 | 29 November 2026 | The open-source histories are read without the handler term (the author: they cannot be expected to have handlers); the entry-point definition, H11's split by handlers and D11 (as it was) withdrawn; the old D12 is now D11. |
| 5 | 30 November 2026 | Phase 0 built (the author's answers of 29 November). The instrument (`Pull.java`) and the RefactoringMiner module are copied from placement-gravity-study (commit 229eebd) and tidied (CodeTracker removed); everything else is written fresh in `placement_choice/`. D3 and D5 decided (§10). **Parameter recovery changed the choice model:** a checkpoint that puts new lines into several existing classes chooses a set without repeats, so its likelihood sums over the orders the set could have been drawn in (exact up to six classes); counting the other classes chosen at the same checkpoint as rejected, as the exploration did, biased every choice weight towards zero, and a random order did not remove the bias. Handlers are read in the tree before the checkpoint. CK and PMD are read on a grid of trees (every fifth checkpoint, twenty points along a history, plus the forecast split and the end) and carried forward; S1 to S5 at every unit. Histories sample each choice's candidates to the chosen classes and 50 others (uniform sampling of alternatives, McFadden 1978). H10's encapsulation and link-weight measures are not built yet. Recovery also showed the cluster-robust intervals too narrow with ten chains (84% coverage at 1.96); model-based intervals use Student's t on chains − 1 (Cameron and Miller 2015); the hypotheses use the cluster bootstrap. |
| 6 | 30 November 2026 | The pieces missing from phase 0 built (the author asked). **H10:** the measurement adds, per class and unit, its fields, state fields, private members, state links (a method using its class's own state) and link weight (calls in + calls out + state links), and per placement its bystanders (fields visible to the added code and not used); H10 is read as the fields and the link weight a receiving class gains per class choice, black holes over the other receiving classes (above 1). **H14:** classes past the horizon per handler at a chain's end, the first arm over the second (below 1), read where each arm averages at least 10 handlers. **H6** read per handler: each handler's additive problems as the relevance judge (D5) ties them to it, the first against the later ones; the per-stage reading beside it. **S2 and H12** now have intervals: the forecast models are fitted once on the training parts and chains or repositories are resampled over their held-out scores; in Holm a hypothesis read on several rows counts once, by its largest p. **Power for paper B:** phase 2's repositories resampled to the confirming samples' sizes (step 11). MEASURE_VERSION 2. |
| 7 | 30 November 2026 | Decisions from walking through the plan with the author. **D4:** the class per checkpoint is the unit of choice for every hypothesis; the method level is reported beside it (to build). **Births by kind:** H1 stays as it is (every new class a birth); beside it, births are split into logic classes (at least one method with behaviour) and data-only classes (fields, accessors, records, exceptions), reported for both forms whichever way it falls (to build; the line between the two frozen before the tag). **D9:** H2 on size alone. **D1:** size is a symptom, not a force or shape: in paper B it is a reading only (out of the forces model, out of H12's pass condition, reported beside every forecast), and S3 reports whether it tracks or lags the forces (to build). **H2** becomes a reading (D1): paper A's family is H1, H3 and H4. **Sinew redefined** (§3): core members against chance, cores split by avoidance, sinew the re-use over core members, veins beside it; the kinds of class (gas cloud, single core, several cores, too early to tell) and big-planet births are readings in the study and flags in the erosion tool (to build; parameter recovery to cover it). D6 stays at one unit: a single change cannot make sinew. In histories a unit is a commit as merged, so a squashed merge request is one change. **Accretion after birth:** mass gained by a class in its changes after birth, per form, a reading: the exploration suggests an OfficeFloor function, being cohesive to its problem, can gather mass after birth as fast as or faster than a Spring class. **D2:** half forced, one horizon fitted on both forms. **H4** is read out of evolving classes (code in at least two changes): counting every receiving class favoured OfficeFloor, whose many one-off births can never be black holes. **H4 is read by volume:** a count favours one large black hole over several small ones; the exploration did not look at volume, so phase 1 computes it on petclinic before the freeze, and H4 can still fall back to the count share before the tag. **D7:** H3's margin is a ratio of slopes, its band (0.8–1.25 or 0.67–1.5) set by power at the freeze. **D8:** "adds little" is relative: under 10% of the forces' gain over blind guessing; the crossing forecast reads evolving classes. **Handlers and forcing:** a new handler is new code like any other: a birth if it opens a class, else a class choice that adds mass, forced only when sinew pulls it in (bound to the class's own state or methods) and chosen otherwise. No separate forcing by contract (a generated API interface): it is not sinew. **Handlers removed** (the author: the same assessment on any code, open-source repositories in particular): no handler term in the choice model, H6 and H14 dropped, D11 moot. The petclinic exploration's handler findings rested on a single endpoint, so little is lost. **One core model for all code:** mass, sinew and home by line (the classes the same change edits), with size in it for H2's reading; the hypotheses are read on it everywhere. Problem relevance (D5) is added only where a spec exists (the agent runs), the model with it reported beside the core: how much the problem itself points code at classes. **Runs C and D** (not yet run): C's two predictions and D's birth rate become tests in their own family (Holm over three), so they take no power from H1, H3 and H4; D's sinew slope is a reading only, as its data are public by design and sinew counts only a class's own members. **D10:** S2 and H12 stay in paper B only. **H8** reframed: how much of the gap births explain (the model against the observed, the swap's share of the gap closed, Run D, accretion after birth beside it). **H9 and S3** given their readings (H9 by D8's yardstick; S3 standardised cross-lag, size included). **D6:** one unit. |
| 8 | 30 November 2026 | The code rebuilt to row 7 (the author asked). **Sinew** in `cores.py`, used alike by the measurement and the synthetic chains: core members against chance (binomial, Holm), cores split by avoidance (hypergeometric, average linkage), kinds, veins; MEASURE_VERSION 3, so step 04 measures again. Handlers are no longer read (measurement and model). **Home and mutative by line** in every part (birth, choice, forcing, simulation); the labelled home and relevance in an extended choice fit beside the core. **H4** by volume over evolving classes, its readings beside it; **H3** by the slope ratio inside `equivalence_band`, the band chosen by power in step 11; **S2** "adds little" and **H9** relative to the forces' gain over guessing (`adds_little_share`); paper B's forecasts leave size out of the forces and of the crossing model's forcing; the crossing forecast reads classes evolving at the split (nothing after the split decides which classes are forecast). Readings built: births by kind and big-planet births (provisional lines: logic = branching or calls out of the class in the first tree after birth; big = beyond the Tukey fence of the chain's earlier births; both to freeze before the tag), accretion after birth, the method level (D4), sinew kinds of evolving classes and black holes, S3 with size, H8's share of the gap closed. **Extra forms:** a data set with `extra_form: C` or `D` reads C1, C2 or D1; `placement_choice.model.family` applies Holm across Runs C and D. Recovery checks the loop by its direction, as sinew gained is read by the measurement, not set. |
| 9 | 30 November 2026 | **Papers' tables and figures** (the author asked): `paperA/` and `paperB/` gather them from the generated results only (`build.sh`, `--draft` from exploration data); `runs.yaml` `papers` names which data set tests which hypothesis, and `placement_choice.model.family --paper KEY` applies each family's Holm across its data sets (paper B: S2 on the open-source confirming sample and ui-primary, H12 on the former); a family's row on a data set that does not test it is read as secondary. Steps 12 and 13 run the families and the paper builds. H8's Run D comparison (top-3 share and effective classes against both arms) added. Every step and long command prints progress lines (what, n of total, elapsed, time left) and the step's total time; a stretch with no count of its own (a Java, R or sampler batch, setup's installs, the tests) says when it started and when it is expected to finish (from this machine's earlier timings, `.tmp/timings.json`, or a rough first guess, said so), and a line a minute until it ends. |
