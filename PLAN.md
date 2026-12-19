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

**Others' use of the words.** Two papers at ICSA 2026 (New and Emerging Ideas) use them in other
senses. Zabardast, Paudel and Gonzalez-Huerta, *The Dependency Black Hole* (arXiv 2606.25949), name a
shape found in the dependencies of 267 microservices in one industrial product: a dense core of
dependency magnets, a transitional region drawn toward it, and an outer region of lightly connected
services. Theirs is a static shape of dependencies between services; the black hole here is a class
past the horizon of the loop between sinew and forcing, read from where new code is placed. Their
shape supports that concentration forms a core; it is not this mechanism. Meawad, *Design-First
Governance for Reliable AI-Assisted Software Development* (Distinguished Paper), calls the structural
constraints that steer an agent *architectural gravity*: a force put in by design, and a good one.
Gravity here is the measured pull of mass (§3), and it is what concentrates code. Each paper of this
study that uses the words cites both and says how its sense differs.

**The encapsulation, not the code block (§11 row 23).** A method is a block of code: a coherent
section of the solution, the essential complexity of the problem. Whether an agent piles its code
into one method or wraps each block in a method of its own is its own arbitrary choice: breaking a
method into smaller blocks is always open to it, in either form, and either way the code adds to
the mass of the class that holds it. So how code is spread over methods is shape within the
encapsulation: it tells concentration from dispersion inside the class and nothing about what put
the code there. The claim is about the encapsulation: which class new code is placed in, and what
sharing a class's data does to the changes that follow (sinew, forcing). The study does not claim
that one form cuts its solution into finer blocks than the other, and the method level is reported
as shape, with no prediction. An OfficeFloor function may well be the denser method, there being
only the method; that is reported as it falls.

**What the agent runs can and cannot say (§11 row 10).** Paper A reads one agent solving one stream
of problems on one application, in two forms. Its chains repeat the agent's own randomness: the same
problems, in the same order, solved again. So its verdicts are about that agent on that stream, and
the papers say so wherever a verdict is stated. Nothing in the chains shows the result would hold
for another agent, another application or another stream; whether the forces are there in other
code is what paper B's histories are for.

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
| **Class choice** | One class receiving new lines in one checkpoint (D4; the method level is reported beside it). The candidates are the classes in the tree before the checkpoint. An anonymous class is not a class of its own here: its code is in the class around it (§11 row 28). |
| **Birth** | A class choice into a class not in the tree before. |
| **Mass** | Earlier class choices into the class, in this chain or history. |
| **Size** | The class's volume (positions of its methods' bodies). **A symptom** (D1): necessary for a black hole and growing with whatever causes it; neither a force in paper B's contest nor a shape metric. |
| **Sinew** | What the changes into a class keep coming back to (§11 row 7). From the changes into the class (a change of one is not change), read **k units before** the placement (D6): which members (fields and methods) each change bound to. A **core member** is re-used by more changes than chance allows (each change drawing its members at random from the class; binomial, Holm at 5% over the members). Core members are grouped into **cores**, split only where groups **avoid** each other (used together less than chance, hypergeometric; average linkage). **Sinew** is the re-use summed over the core members; **veins** are the other members bound. Each evolving class is read as a **gas cloud** (no core), **single core**, **several cores** (two masses in one space: the worst), or **too early to tell** (fewer changes than its size needs for a core to show). Read from changes only, never the code: the internals of a class are seen only through how it moves under change. |
| **Forced** | The placement's code binds a member of its class: a field or a method of the class. **Injection is ignored** (§11 row 11): a field is a field however it was filled, and a parameter is a parameter, never a member of the class, so code handed everything it needs by parameter is free. Read the same way in every form. Beside it, as readings: **forced by necessity** (no other class could have held the code: placement-gravity-study's `choice_class` = 0, the reading before row 11), the forced placements **held only by injected fields** another class could have held (there for convenience), and the placements not forced that were **handed a dependency by parameter** (the choice taken). |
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
   This curve drives the simulation and sets the horizon. **H3 is not read from it** (§11 row 10):
   forced and sinew are both read from a class's bindings, so a class whose code keeps touching its
   own state shows both, with no force between them. For H3 sinew is split in two: the class's own
   average over its placements (which classes are bound: a lasting trait) and how far the class
   stood from that average at this placement (its sinew growing). H3's slope is the second: forcing
   rising within a class as its own sinew grows.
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
| `open-source-explore` (fresh draw, 300 repositories, seed 20261129, the confirming set's criteria) | **exploration** (D3) | drawn (step 08, `samples/open-source-explore`); being measured (step 09); short histories: §11 row 30 |
| `open-source-human` (corpus B first set, 300 repositories, seed 20261101) | unused (D3) | unread; locked |
| ui-primary: Runs A and B (Angular × TanStack, Spring × OfficeFloor; 10 chains a stack; checkpoint 250) | **confirmatory, paper A and S2** | unread; locked |
| Runs C (no injection) and D (no encapsulation) | confirmatory, paper A, each against the stacks of its front end | not yet run |
| The prompt arm (three conditions side by side: the plain request, a target that rewards OfficeFloor's shape, a target that rewards Spring's; Spring and OfficeFloor with TanStack; 10 chains a stack; checkpoint 250; §11 row 26) | confirmatory, the ICSA paper's conjecture | not yet run; the rule in chains is row 27; still open there: what counts as OfficeFloor leaving its convention, 10 or 20 chains, and the targets' wording |
| `open-source-human-confirm` (300, seed 20261118, without the first set) | **confirmatory, paper B** | unread; locked |
| `open-source-agent` (corpus C, 100, seed 20261119) | confirmatory, paper B, agent code | unread; locked |

Locked means nothing is read, fitted, simulated or projected on it before the tag; the scripts enforce it (§8.3). The ui runs are
read only when every chain is at checkpoint 250, or not at all (as the predecessor's §3.1a). The
ui-primary's design, including that the arm and the run are confounded within each front-end pair,
is the predecessor's §3.1a, unchanged. **The front end is a factor of the design, not code this
study reads** (§11 row 18): paper A's forces are read on the back end (Java) only, each form built
against both front ends. The bootstrap draws chains within each stack (form and front end), and
each front-end pair is reported on its own beside the two together.

## 6. Hypotheses

Each paper has its own confirmatory family, Holm-corrected at α = 0.05 within it. Each paper
reports every hypothesis assigned to it, whatever the verdict. The verdicts are the predecessor's
(supported; not supported; reversed; not testable; not estimable).

### Paper A: the physics of placement (ui-primary; Runs C and D)

**Confirmatory (Holm over three):**

| | Hypothesis | Read on | Passes when | Exploration |
|---|---|---|---|---|
| **H1. Birth** | Spring opens a new class for new code less often than OfficeFloor | every class choice: is it a birth? | the arm's odds ratio below 1, whole 95% interval | 12–15% against 54–64% |
| **H3. Sinew forces, in both forms** | The more sinew, the more new code arriving is forced, by the same law in both forms | the sinew slope within a class (§4 part 3), per arm | above 0 in each arm, **and** the first arm's slope inside the band around the second's (D7), read without dividing: slope A − floor × slope B above 0 and ceiling × slope B − slope A above 0 (each one-sided at 5%), so a bootstrap draw with a flat slope counts against it instead of being dropped | about 1 in both; two runs flat |
| **H4. Past the horizon** | More of Spring's evolving code is trapped past the event horizon | per chain at its end: the volume of black holes over the volume of evolving classes (code in at least two changes). Beside it, as readings: the share of evolving classes past the horizon, the same out of every receiving class, the largest black hole's share, and the share of new lines placed into classes already past the horizon | the arms' difference (Spring's share minus OfficeFloor's) above 0, whole interval: a difference, not a ratio, so an arm with no black hole at all is read, not dropped (§11 row 10) | by count 11–22% against 0–7%; by volume not looked at |

**Secondary:**

| | Hypothesis | Exploration |
|---|---|---|
| **H2. Pull of size (a reading, D1)** | Among existing classes, size pulls new code harder in Spring: size weight in part 2, Spring minus OfficeFloor, reported with its interval, not tested | higher in Spring in 6 of 7 |
| **H5. Mutative code goes home** | New lines of a change that edits existing code go to the classes it edits (home by line), in both forms; on the agent runs, the labelled reading beside it | 78–95% (by label) |
| **H7. The loop** | A forced placement adds more sinew than a chosen one, in both forms | about 1 against 0.1 |
| **H8. How much births explain** | How much of the concentration gap between the forms the birth rate explains: (1) the fitted model's concentration against the observed (effective classes, simulated over observed, per form); (2) the share of the gap closed when the forms' birth rates are swapped (0% none, 100% all); (3) whether Run D, with the highest birth rate, is also the least concentrated; (4) beside it, accretion after birth per form, the counterweight | swap: effective classes 4 → 31 (Spring), 52 → 12 (OfficeFloor); OfficeFloor over-spread |
| **H10. The cost** | Black holes fill their encapsulation and add link weight faster than other receiving classes | not looked at |
| **S1. The problem sets the amount, the form the place** | Per problem, the forms add about the same amount of code (ratio inside 0.8 to 1.25) while concentration differs (ratio outside it) | 0.80–0.97; concentration 3–4× (not under the cohesion prompt) |
| **H16. What concentration costs (a reading, §11 row 25)** | Old code disturbed, per form: per problem, the lines of files already there that the change removes or rewrites (git, each unit's parent to its commit; production Java and the wiring files counted together; a rewritten line is one line removed), reported whole and split into whole files deleted and lines removed or rewritten in files that stayed, per problem and per line added, and apart for additive and mutative problems. Beside it, concentration in lines by file with the wiring counted (the three files that received most, over all added lines and over lines added to files already there, which births cannot enter). Each as the forms' difference with its interval (chains resampled), on Runs A to D; no direction is predicted and nothing is tested: dispersion is set against a consequence instead of being assumed good | removed or rewritten per problem: OfficeFloor more in 7 of 8 (the excess whole files deleted; in files that stayed no difference in 5 of 8, OfficeFloor more in 3); top-3 files' share higher in Spring in 8 of 8, births left out too (`results/freedom/REPORT.md`) |

**Extra forms (each against the stacks of its front end):**

| Run | Prediction | Read as |
|---|---|---|
| **C, no injection** | the steepest sinew forcing and the most black holes | **confirmatory, in the extra forms' own family (Holm over three, with D1):** C1, C's sinew slope above both the Spring and the OfficeFloor arm of its front end (each difference's whole interval above 0); C2, C's black-hole volume share (H4's measure) above both (each difference's whole interval above 0) |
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
| **H15. A black hole by outside measures (readings, §11 row 12)** | Measures that do not read sinew. The classes evolving at the 60% cut are parted into black holes (sinew at the cut past the horizon) and the others, then followed through the rest of the history: (0) **becomes a God class**: not flagged by PMD's GodClass at the cut, flagged at the end: the literature's own verdict, and the one leaned on most (§11 row 14); (1) **broken up**: a later commit takes code out of the class (RefactoringMiner: Extract Class, Subclass or Superclass; Move Method or Attribute), read with no direction stated, as a black hole may be too hard to split; (2) **fixes**: the share of later commits touching it whose message says it fixes something; (3) **drag**: the other classes a later change touching it also touches. Each is reported for black holes, the other evolving classes, and size-matched others (per black hole, the other evolving class of its repository nearest in size at the cut), with the difference against the size-matched and its interval. 1 and 2 need people's histories; 3 is read on the agent runs too |
| **God class (a reading, §11 row 12)** | Whether the literature's own rule calls the concentrated classes bad: PMD's GodClass at the end, over the black holes, the other evolving classes and each chain's three most-chosen classes; and the God classes that are black holes. Read on the agent runs and the histories alike |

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
| **0. Build** | fixtures and synthetic data | Code the measurement additions (§7) and the model; tests; **parameter recovery**: data simulated from known forces (birth rate, weights, sinew slope, loop) must be fitted back to them within their intervals; **the tests themselves tried where there is nothing to find** (§11 row 10): paper A's tests, by the bootstrap as the paper reads them, must not pass on synthetic data with no force in it | lab note 0: the pipeline, its tests, recovery results |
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

### 8.5 The gate after phase 1 (§11 row 19)

Since the exploration, sinew was redefined, H3 is read within a class and forced ignores injection,
so H3, H4 and H7 have no figures yet under the definitions that will be tested. Phase 1 gives the
first (the author expects a horizon for Spring and is not sure of one for OfficeFloor: the one
horizon is fitted on both together, and each form's own is reported beside it, so a form with none
of its own is seen and said). What each outcome leads to is written here **before phase 1 is run**, so that what is done
after it was decided before its figures were seen. The gate is read on petclinic and, where it can
be, on `open-source-explore`; never on locked data.

| Gate | If phase 1 shows | Then |
|---|---|---|
| **1. Sinew barely appears** | Of the evolving classes with a fair chance to show a core (not "too early to tell"), fewer than **20% show sinew, in both forms** (the chance test passes about 5% by luck; OfficeFloor is not asked to show any) | The definition of sinew is revisited on the exploration data only, and the change recorded in §11, before phase 2. If nearly every evolving class is "too early to tell", petclinic cannot speak about sinew: the lab note says phase 1 was uninformative on H3 and H4, not that it supported them |
| **2. The slope within a class** (read on H3's slope over every placement, and on the slope among changes to the class's own problem, row 20) | **(i)** Above 0, the whole 95% interval, in at least one form, on either slope | H3 stands as written |
| | **(ii)** Neither (i) nor (iii): the intervals span 0 and are wide | H3 is registered as an open question: the plan and the paper say "does sinew force?", and that the exploration gave no direction |
| | **(iii)** Flat or negative in both forms on both slopes: every interval's upper end below **0.3** (a slope of 0.3 means doubling a class's sinew raises the odds of forcing by about a quarter; the exploration's across-class slope was about 1, a doubling of the odds) | The middle path (the author): H3 stays confirmatory only if `open-source-explore`, with its much longer histories, shows (i) on either slope. If it does not either, H3 becomes a reading, paper A's family is H1 and H4, and the study is framed around what held |
| **3. The horizon** (D2: one horizon, fitted on both forms together) | **Sensible:** finite, above 0 (forcing is not already at half with no sinew), and within the sinew that classes in the data reach | The horizon stays as defined (D2) |
| | **Not sensible:** no horizon (the curve is flat, falls, or would cross half at a sinew no class reaches), or forcing is already at half with no sinew, so every class is past it from birth | The horizon is redefined before the tag on something that always exists (the author's fallback): a class is a black hole when the share of its changes returning to its core members passes a cut-off, the cut-off fixed on the exploration data. H4 keeps its meaning (the share of evolving code trapped in black holes); only the ruler changes |
| **4. The method level** | Whatever it shows | No gate (the author, row 23): how code is spread over methods is the agent's arbitrary choice within the encapsulation, so it is reported as shape and changes nothing in the plan. The claim is already worded on the encapsulation (§1) |
| **5. Sinew against mass** (row 16; working figures, the author to look again once the exploration is in) | **Apart:** mass explains under half of sinew (R² below 0.5), and shuffled classes show almost no sinew | Proceed unchanged |
| | **In between:** R² from 0.5 to 0.8, the shuffle still clean | Proceed; the paper reports the total and the rate side by side |
| | **Mostly mass, but real:** R² above 0.8, and shuffled classes still show almost no sinew: the coming back is real, its total driven by the number of changes | The horizon and the forcing model move to the rate (the share of a class's changes returning to its core members), the same ruler as gate 3's fallback |
| | **The shuffle fails:** shuffled classes show sinew in at least half the share the real ones do | The definition of sinew is at fault: it is revisited on the exploration data, as in gate 1 |
| **6. All of it roughly holds** | Gates 1 to 5 each come out on their first line | Proceed to phase 2 unchanged |

**Sinew must earn its place by showing early** (the author). If 250 changes cannot show sinew
forming, it will not be seen in use: most systems take people a year or two to gather that much
change, and by then concentration shows in size, the symptom, with no need of a cause. So sinew is
worth measuring only where it shows early. Early is counted **in changes, not in size**: a class may
be born a black hole in its first commit, its sinew found by the changes that follow (and needed to
pull it apart), or it may start small and gather mass; both happen, so size at the time says little.
Either way sinew should be noticed after a small number of changes, unless the class is so
incoherent that it holds several cores, which take longer to tell from chance (bad code, and the
less likely case). Phase 1 reports how many changes a class had had when its sinew first showed
(the median), for single-core and several-core classes apart. **The bar is 10 changes** for
single-core classes (several-core classes are reported, not held to it): if the median is above 10
on both petclinic and `open-source-explore`, sinew is too slow to be an early sign, and the study
looks for other earlier signs, and says so.

Early detection is one use of sinew, not the only one (the author). The other is feedback: the
erosion tool (§9) names a class's data sinews so they can be checked against the problem space, to
ask whether they belong in one encapsulation. That use does not depend on how early sinew shows. So
missing the bar of 10 limits what is claimed for sinew as a warning; it does not remove sinew from
the study.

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
| **D7** | H3's equivalence margin | **Open again (§11 row 17).** A band on the ratio of the two forms' sinew slopes (read without dividing, row 10). The band is no longer chosen by power. It is to be set from what would matter: how far the event horizon may differ between the forms before they are called different (the author leans to this), worked back to a band on the slope. The author sets the tolerance after phase 1 shows where the horizon sits; 0.8 to 1.25 is the working value until then. Power at the band is reported by step 11 as a fact about the design; if it is under 80%, the paper says H3's "one law" part is underpowered. Never from locked data |
| **D8** | S2's score and margin | **Decided (§11 row 7):** fitted on the first 60% of each chain or history, scored on the rest with everything frozen at the cut. Where code goes: mean held-out log probability per choice; crossing the horizon: AUC over evolving classes. "Adds little": the metrics add less than 10% of the forces' own gain over blind guessing (uniform), so it means the same in small and large codebases |
| **D9** | Whether mass enters H2 | **Decided (§11 row 7):** no. H2 is read on size alone; mass stays in the model and is reported as a secondary reading |
| **D10** | Whether S2 or H12 also enters paper A's family | **Decided (§11 row 7):** no. Paper A is about the physics; paper B sets the forces against the literature's shape and quality measures, the ui forecast among its data sets. No result counts in both |
| **D11** | Exploratory agent data with many endpoints | **Moot (§11 row 7):** handlers are removed from the study, and with them H6 and H14 |
| **D12** | A capturing class: envy as a marker of a black hole (§11 row 29) | **Open: to look into after step 10.** Envy is read from one change, where sinew needs many (most classes of a short history are too early to tell), so it may mark a black hole more easily. Envy alone marks misplaced code, not capture: a black hole keeps taking code over time, and a class that coordinates others (a service, a controller) is envious by its role. The candidate: a **capturing class** has at least N placements and its share of envious code, among placements that use members at all, stays above a level while it keeps gaining mass; read within a form and with injected fields set apart. To judge it beside the sinew black hole, not in its place: whether the two find the same classes, and which better forecasts the outside measures of a black hole (breakups and fix commits, row 12). After step 10, the author sets N and the level from what phase 2 shows, and decides before the tag whether it sits beside the sinew black hole as a hypothesis (tested on the confirmation data) or stays a reading. Shaped by petclinic and the first repositories of `open-source-explore`. |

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
| 10 | 30 November 2026 | From a review of the plan before the experiment (the author asked for it, and for these fixes). **H3 is read within a class.** Forced (code bound to the class's own state or methods) and sinew (the members a class's changes keep binding) are two readings of the same bindings, so a class whose code keeps touching its own state shows both without any force between them, and the lag of one unit does not part them. On synthetic data with no force and a lasting leaning per class, the slope with the classes pooled passed in about a quarter of data sets; with sinew split into the class's own average and the placement's distance from it, the within-class slope passed in about one in fifty, and still found a true slope every time (scratch runs: `step02` regenerates the figures in `results/selftest/size/SIZE.md`). The pooled slope stays as a reading, and still sets the horizon (D2) and drives the simulation. **H4 and C2 are differences of shares, not ratios,** and **H3's band is read without dividing** (slope A − floor × slope B and ceiling × slope B − slope A, each above 0): a ratio is undefined where the second arm has no black hole or a slope is flat, the bootstrap dropped those draws silently, and they are the draws that matter most. The band's two parts now carry p-values, so they enter Holm with the rest of H3. **The tests are tried where there is nothing to find** (`placement_choice.model.size`, in step 02): two synthetic worlds (no force; the slopes at the band's edge), each test read from the bootstrap as paper A reads it, failing the check if it passes in more than 10% of data sets. **The horizon** of a slope barely above 0 overflowed and would have stopped a bootstrap: it is now read as out of reach. **The scope of the agent runs** stated (§1): one agent, one stream, one application. Still open from the review, to be walked through with the author: reading sinew with and without injection (field and parameter injection apart); an outside measure of a black hole; the method level against the class; mass against the hotspot; sinew against mass; how H3's band is set; the front ends; what phase 1 must show. |
| 11 | 30 November 2026 | **Forced is read ignoring injection** (the author, from the review's second point). Before, code bound only to injected dependencies counted as free wherever another class held the same dependencies, so how a form passes its data decided part of what was forced. Now a field is a field: code that binds any field or method of its class is forced, and H3 and H4 are tested on that, the same in every form. A parameter is no member of a class, so code handed its dependencies by parameter (an OfficeFloor function, or any method written that way) stays free: by what the code is, not by a rule for one form. Injection is then read as choice, beside the tests: the forced placements held only by injected fields another class could have held (field injection is structural, and draws code in for convenience); the placements not forced that were handed a dependency by parameter (the choice the form allows, taken); the share forced by necessity; and H3's slope on necessity alone. Sinew already counted injected fields as members, so it is unchanged. Spring's forced share will rise against the exploration's. MEASURE_VERSION 4: step 04 measures again. |
| 12 | 30 November 2026 | **Outside measures of a black hole, and the literature's flag** (the author, from the review's third point: all three as readings, and the God class). A black hole was defined by sinew and forecast by sinew, so nothing outside the model said it was bad. Three readings that do not read sinew are added (H15, §6): later broken up, later fixes, and drag, each for black holes against the other evolving classes and against size-matched others, the classes parted at the 60% cut and followed after it so the fate cannot decide the label. The measurement writes `breakups.csv` (RefactoringMiner's refactorings that take code out of a class, by the file the code left) and marks each history commit whose message says it fixes something (noisy, as in the literature). **God class:** PMD's GodClass over the black holes, the other evolving classes and the three most-chosen classes of each chain, and the God classes that are black holes. All readings, none tested. Part of MEASURE_VERSION 4. |
| 13 | 30 November 2026 | **The method level is to carry a prediction, as a reading** (the author, from the review's fourth point). The class is the encapsulation and stays the unit of every test (D4). But a new OfficeFloor class holding one function is, by the form's convention, what a new method is in Spring, so a reader may put the births and the concentration gap down to where the form draws its file boundary. The answer is the method level, where both forms are the same thing: a prediction for it is to be stated before the tag, as a reading, not a test. **Not yet stated:** the author sets it after phase 1's method-level figures (step 06's report: the top-3 share over methods and the new lines into new methods, per form). A scratch look at the predecessor's petclinic tables suggested the gap at the method level is in the same direction as at the class level and much smaller; that is a lead, not a result, and phase 1 regenerates it. |
| 14 | 30 November 2026 | **Broken up is no verdict on a black hole; the God class is leaned on instead** (the author). The nature of a black hole may be what stops it being split: simpler classes are broken up while people work round the black hole as best they can. So few break-ups can mean a healthy class or a stuck one, and H15's break-up reading is reported with no direction stated. The literature's own measure of bad concentration carries the weight: beside the God-class shares at the end (row 12), H15 gains **becomes a God class**: of the classes evolving at the 60% cut and not yet flagged by PMD's GodClass there, the share flagged at the end, black holes against the others and against size-matched others. Fixes and drag stay as they were. |
| 15 | 30 November 2026 | **What sinew adds to counting changes** (the author, from the review's seventh point). Mass (earlier changes that put new code in a class) and the literature's hotspot (earlier changes to a class) are nearly one number, and in the forecast home is frozen at the cut, so "the forces beat the hotspot" rests on sinew. S2 is unchanged; beside it, as readings, on the held-out part: the forecast from change count and sinew together minus the forecast from change count alone (log probability per choice, with its interval, and as a share of change count's own gain over guessing), and mass alone minus change count (near 0 if they are the same forecast). |
| 16 | 30 November 2026 | **Whether sinew says anything beyond mass** (the author, from the review's eighth point). Sinew is found by a chance test that more changes make easier to pass, and it is a total that grows with every change, so it may be mass counted another way. Three readings over the evolving classes, per form: how much of sinew mass explains (R² of log sinew on log mass); sinew with each change's members shuffled (as many members as it bound, drawn at random from the class's: the same mass, no coming back) beside the real; and a rate beside the total, the share of a class's changes that return to its core members, for classes with sinew and for black holes. **The event horizon stays on the total (D2) for now:** phases 1 and 2 are to show whether the total and the rate tell the same story about which classes are black holes, and the author settles it before the tag. |
| 17 | 30 November 2026 | **H3's band is not to be chosen by power** (the author, from the review's ninth point). Taking the tighter band if the design can pass it and the looser one if not sets the pass mark by what can be passed. The fallback is dropped: step 11 reports the power at each candidate band and chooses nothing. The band is to come from what would matter, in the study's own terms: how far the event horizon may differ between the forms (D7, open again). So that the author can set that tolerance from exploratory figures, the analysis now reports the horizon, the horizon fitted on each arm alone, and where the one horizon would sit were the sinew slope at each edge of the candidate bands (0.67, 0.8, 1.25, 1.5 times the fitted). |
| 18 | 30 November 2026 | **The front end as a factor; paper A stays on the back end** (the author, from the review's tenth point). The ui runs cross the two forms with two front ends (four stacks, ten chains each), and the analysis had pooled each form's two stacks as twenty like chains. Now the bootstrap draws chains again within each stack, so the front end's own effect is not counted as chance between chains, and H1, H3's slopes and H4 are also reported for each front-end pair on its own, as readings (within a pair the arm and the run are one and the same, §5). **The front-end code itself is not read**, and the papers say so: the forces are defined on classes, members and bindings in Java, and there is no exploratory front-end data to define them on (petclinic has no front end; the only front-end code is in the locked ui runs). What exists for a later study was looked at: placement-gravity-study carries the front end only as a label on each chain; the ui harness (`~/ui-long-degradation-test`, `harness/tsparse.py` and `ts_functions.js`, the TypeScript compiler pinned in `tools/package.json`) extracts every TypeScript function with its size and complexity, and its `placement.py` reads concentration per layer, front end and back end alike. It has nothing on members, bindings or forcing, so births, sinew and forcing for TypeScript would be new work, and would need an exploratory front-end run first. |
| 19 | 30 November 2026 | **A gate after phase 1, written before it is run** (the author, from the review's twelfth point; §8.5). The hypotheses on sinew have no figures under their present definitions, so what each outcome of phase 1 leads to is fixed in advance, gate by gate as the author settles them. **Gate 1:** fewer than 20% of the evolving classes with a fair chance showing sinew, in both forms, sends the definition of sinew back to the exploration data. **Sinew must show before the symptom** (the author): a cause that can only be seen after 250 changes, once size already shows the concentration, is of no use; the analysis reports the share of evolving classes too early to tell, the share with a fair chance that show sinew, and how many changes a class had had when its sinew first showed, counted in changes and not in size (the author: a class may be born a black hole and its sinew found by the changes that follow, or start small and grow), with single-core and several-core classes apart. The bar: a median above 10 changes for single-core classes, on both exploration data sets, and sinew is too slow to be an early sign. That limits the claim for sinew as a warning only: its other use, naming a class's data sinews for the erosion tool to check against the problem space, does not depend on how early it shows (the author). |
| 20 | 30 November 2026 | **Sinew pulls only where the problem needs its data** (the author, on gate 2). A class's sinew draws new code in when a change alters or extends the problem that data belongs to; a change about something else has no need of it, and a problem that is stable is not changed at all, which for erosion is as it should be. So forcing by sinew may be specific to the problem, and a slope read over every placement mixes the changes sinew can pull with those it cannot. Beside H3's slope the analysis now reads it twice more, within a class: among the class choices whose change also edits the class's existing lines (home by line: its own problem changed or extended), and among the others; with the share of class choices of the first kind. Readings for now: phase 1 shows where the slope lives, and whether H3 is tested on every placement or on those of the class's own problem is settled before the tag. |
| 21 | 30 November 2026 | **Gate 2: the slope within a class** (the author; §8.5). Read on both H3's slope and the slope among changes to the class's own problem (row 20). Above 0 in at least one form on either: H3 as written. Wide intervals spanning 0: H3 registered as an open question. Flat or negative in both forms on both (every interval's upper end below 0.3, a working figure for "flat"): H3 stays confirmatory only if `open-source-explore` shows a slope above 0; otherwise H3 becomes a reading and paper A's family is H1 and H4. |
| 22 | 30 November 2026 | **Gate 3: the horizon** (the author; §8.5). If phase 1 gives a sensible horizon (finite, above 0, within the sinew classes reach) it stays as D2 defines it. If not, it is redefined before the tag on the rate at which a class's changes return to its core members (row 16), the cut-off fixed on the exploration data; H4 keeps its meaning. The author expects a horizon for Spring and is unsure of one for OfficeFloor: each form's own horizon is reported beside the one fitted on both. Gate 2's figure for "flat" (0.3) put to the author. |
| 23 | 30 November 2026 | **The method level is shape within the encapsulation: no prediction, no gate** (the author; this withdraws row 13's intent to state a prediction). Methods are the blocks of code, the coherent sections of the solution; whether code is piled into one method or split over several is the agent's arbitrary choice, always open to it, and in either case it adds to the class's mass. Whether code is forced is about what it binds, not about how it is cut. So the spread over methods tells only concentration from dispersion inside a class. §1 now says the claim is about the encapsulation (which class, and what sharing its data does to later changes) and that the study does not claim one form cuts its solution finer; the method level stays in the report as shape (D4), OfficeFloor's denser single method included if that is how it falls. A reader who puts the class-level gap down to where a form draws its file boundary is answered by sinew and forcing, read alike in both forms (row 11), not by the method level. |
| 24 | 30 November 2026 | **Gates 5 and 6** (the author: go with these and see how the exploration comes out; §8.5). **Sinew against mass:** mass explaining under half of sinew, proceed; over 0.8 with a clean shuffle, the horizon and forcing move to the rate; the shuffle failing sends the definition of sinew back to the exploration data. The figures are working ones, set before any data under the present definitions, and the author looks at them again with the exploration in hand; a change to them then is a row here. **All holding:** phase 2 unchanged. With this the review's twelve points are each answered (rows 10 to 24). Left for the author before the tag, each on exploratory figures: H3's band from a tolerance on the horizon (D7, row 17); whether H3 is tested on every placement or on changes to the class's own problem (row 20); the total against the rate for the horizon (row 16); gate 2's figure for a flat slope (0.3, row 21). |
| 25 | 7 December 2026 | **What concentration costs: old code disturbed, a reading (H16)** (the author, from the review of the ICSA paper: concentration was never tied to a consequence, the class is one form's unit more than the other's, and the births relation is partly arithmetic). `placement_choice/freedom.py` (`./explore_freedom.sh`) reads, per chain, lines by file from git with the wiring files counted beside the Java: the old lines each problem removes or rewrites (whole, in files deleted, in files that stayed, per line added), and the top files' share of added lines, also over lines added to files already there so births cannot enter. Run on the eight petclinic analyses after the angle was proposed and before any number was seen; the split into deleted files and files that stayed was added after the first report, to understand it. The exploration went against the form expected to spare old code (OfficeFloor disturbed more, in 7 of 8), so H16 is added as a reading with no direction predicted, on Runs A to D. Forced read with a filled parameter counted as a binding is reported there as a ceiling only; the plan's forced (row 11) is unchanged. The module reads the back end only (production Java and the wiring); whether a front end's code is counted on Runs A to D is to be settled before the tag. |
| 26 | 14 December 2026 | **A prompt arm, to test the conjecture of the second ICSA paper** (the author; `paperICSA/paper2.tex`). The conjecture: a prompt that states a structural target can move an agent's code out of the conventions of its style, toward code that is run and not called. Its petclinic evidence is post hoc and narrow: under the cost formula 72 of Spring's 344 new classes were request interceptors: 61 body advice and aspects, all in 3 of 10 chains, and 11 filters at two requests that cut across the endpoint, which is Spring's convention (`results/paperICSA/table5_by_chain.md`); no other analysis has one. **The arm (the author, 14 December 2026; an earlier draft of this row had four instructions run in pairs):** three conditions run side by side, a clean experiment apart from Runs A and B: (1) the plain request; (2) a stated target that charges a change for the existing code and files it touches, which rewards OfficeFloor's shape; (3) a stated target that charges a change for the new classes and files it opens, which rewards Spring's shape. Each condition is run on Spring and on OfficeFloor, so each style is pushed once with its grain and once against it: every petclinic prompt pushed toward OfficeFloor's shape, and this removes that. **Stacks:** Spring and OfficeFloor against the TanStack front end only, 10 chains a stack, checkpoint 250: 20 chains a condition, 60 in the arm; the front end is fixed, and the styles of Runs C and D are not in the arm. **One model:** all three conditions on the same model (the latest Opus when the arm is run) and the same Claude Code version, recorded. Runs A and B stand beside the arm's plain request as an older reading, not as its base. **The guides levelled up:** each style's guide states its own convention to the same depth (what the unit is, and where a new rule goes); OfficeFloor's stays as published, and Spring's gains the lines it lacks, taken from Spring's own documentation so the wording is not this study's. Both guides are frozen, with their hashes, before the arm is run. **Read** per condition and style: the new classes no other code names when added, the new classes that are request interceptors (by what each declares, never by name), old methods opened per change, and through the choice model births, the weight on mass and forced. **Refuted if** each style stays in its convention under the target against it (Spring under 2, OfficeFloor under 3), or if target 2 moves Spring's new code no nearer to run and not called. Nothing is predicted about which outcome is better. Its own family, so it takes no power from H1, H3 and H4 or from Runs C and D. Confirmatory: entered in `runs.yaml` with the role `confirmation`, so locked, before any chain is run. **To settle before the tag:** the wording of the two targets (each put to each style in its own terms, the two matched in form and length, frozen with their hashes before the arm is run), and the figures that make "in its convention" and "nearer" countable (the figures: row 27). |
| 27 | 14 December 2026 | **The prompt arm's rule, in chains** (the author; row 26 left "in its convention" and "nearer" to be made countable). The chain is the unit: on petclinic the move was all or nothing in a chain (under the cost formula Spring's chains 1, 3 and 6 opened 26, 20 and 15 body advice and aspects, and the other seven opened none: `results/paperICSA/table5_by_chain.md`). **A Spring chain has left its convention** when at least 5 of its new classes are body advice or aspects, by what each declares; filters are not counted, as a filter at a request that cuts across the endpoint is Spring's convention. Five lies in the gap petclinic showed, between 0 and 15. **Part one** (a target against the grain moves a style out of its convention), over the 10 chains of a style under the target against it (Spring under 2, OfficeFloor under 3): **refuted** if no chain leaves, in both styles; **supported** if 3 or more leave in either style and none of that style's 10 plain-request chains does; **undecided** at 1 or 2, and reported as that. Three is what petclinic showed, so the arm is asked to show it again. **Part two** (a charge for touching old code moves the code toward run and not called): Spring's share of new classes that no other Java names when added, under target 2 less under the plain request, with its 95% interval by chain. **Supported** if the whole interval lies above zero; **refuted** if the whole interval lies below a rise of 0.05; otherwise undecided. On petclinic the share rose from at most 0.03 to 0.23 (`results/paperICSA/table6_prompts.md`), so 0.05 is a quarter of that rise. Nothing is predicted about which outcome is better. **Still to settle before the tag:** (a) what makes an OfficeFloor chain one that has left its convention: nothing on petclinic pushed against OfficeFloor's grain, so there is no gap to set a line in; a candidate is births below the lowest of the 10 plain-request OfficeFloor chains run beside it; (b) 10 or 20 chains a style under the two targets: the chance of each of the rule's three outcomes at 10 and at 20 is to come from the power step (step 11), not from a hand calculation, and with 20 the counts scale (refuted at 0, supported at 5 or more); (c) the wording of the two targets, as in row 26. |

| 28 | 17 December 2026 | **Anonymous classes, and methods that share a name** (the author, from the first repository of `open-source-explore`, apache/hive; found after seeing petclinic and hive). Hive's re-placements (code moved, not written, §3) held more of the lines added to its methods than its placements did, against a small share in petclinic, and most of them were in anonymous classes (a scratch look, not a result). Two faults in the instrument (`instrument/Pull.java`), not in the hosts: (1) a method of an anonymous class (`Outer.new X`) was looked up under its owner's bare name, so it never found its earlier version and read as a new method, its unchanged lines as moved, in every change to its file; (2) where several methods share a type and signature (anonymous classes of one kind in a file, an enum's constant bodies) only one earlier version was kept. Both fixed (Pull VERSION 21): the anonymous part of the name is kept in the lookup, and methods sharing a key are paired by the text they share, nearest in the file first. **An anonymous class is folded into the class around it** (`measure.class_key`): it lives in that class's file and uses its fields, and nobody can choose it by name as the place for code, so code placed in it is placed in its enclosing class; it is no longer a candidate of its own. Petclinic's agents wrote almost no anonymous classes, so it is barely touched. MEASURE_VERSION 6: hive is measured again, and petclinic when step 04 is rerun clean. |
| 29 | 17 December 2026 | **Locality: the members of other classes a placement uses, a reading** (the author: cohesion is about placing things together, so beside what new code uses of its own class, read what it uses of other classes). Sinew and forced read the code's own class's members (fields and methods, any access, injected fields among them; not inherited ones). Each placement now also records the members of **other classes of the application** its new lines use (`foreign` in placements.csv; Pull VERSION 22, `binding_foreign`): a call or field read on a parameter, local or field whose declared type is known, or on a type by name (a static member); library types are left out (a type counts when the tree holds a class of that name), and so is the class's own. **Locality** is own members over own and foreign; a placement whose foreign members outnumber its own is **envious** (Lanza and Marinescu's locality of attribute accesses and feature envy, by members rather than attributes). Named before any of it is read, as readings (no prediction, no gate, each form reported alike): (a) the share of placed code that is envious, per form and per history; (b) within a class, whether locality falls as the class gains mass (code landing where the mass is rather than where its data lives: gravity over cohesion); (c) locality of the code placed in black holes against the rest. **How (c) is reported:** the black hole stays as registered (the sinew horizon, D2; H4 unchanged), and (c) splits it in two by the code it takes. Forced means the code binds at least one own member, so the loop between sinew and forcing can close on code that touches one own field (an injected repository, say) while doing most of its work on other classes. A **dense core** takes mostly local code: the class grows because its own problem grows, concentration that is cohesive. A **capturing hub** takes mostly envious code: its mass pulls in logic whose data lives in other classes (the god class, the mediator), gravity stripping matter from other bodies' orbits. Each black hole is reported as one or the other by the locality of the code it took after it crossed the horizon, per form. **Locality leans with each form's convention:** in Spring a dependency is an injected field, so using it counts as the class's own; in OfficeFloor a function's objects arrive as parameters, so the same work counts as foreign. So locality is compared within a form, and read again with injected fields set apart (`binding_field_injected`); a difference between the forms that does not survive that is the convention, not the code. A second definition of the black hole by locality would be a new hypothesis made after seeing petclinic: it waits until phase 2 shows whether the split is real. Its limits, said with it: a call on the result of another call is not followed; members of a type are matched by its simple name (two classes of one name are one type here); inherited members are not resolved. MEASURE_VERSION 7. |
| 30 | 19 December 2026 | **Short histories: no minimum at the draw, a minimum on the readings made per history** (the author, while step 09 was still reading `open-source-explore`, before any model was fitted on it). A scratch look at the repositories measured so far (not a result) found many with few units (a unit is a commit as merged that changes at most 200 lines of production Java, `units.csv`), some with none, and most of them in the low star tier. **The draw is left as it is**, for `open-source-explore` and for the confirming sets alike: a minimum there would thin the low tier most, leaning the sample toward popular, well-kept projects, and narrow the claim from Java repositories to Java repositories with long histories of small changes. **Fits pooled over placements use every history**: births (H1), the choice model (H3's slope, H11, H13, H9) and forcing are fitted over all placements with errors grouped by repository, so a short history adds only the little evidence it holds. **Readings made per history need at least 20 units**: the black holes past the horizon (the horizon's own fit, a forcing fit pooled over placements, uses every history; H4's shares, sinew's kinds of class, locality's dense core and capturing hub), concentration, and everything that cuts a history into a first part and a later part (S2, H12, S3, H15, the God-class reading): a history of a handful of commits cannot build sinew, and its held-out part would be a few placements. The histories below the minimum are not dropped from the data, only from those readings, and every report gives their count by tier beside the readings, generated by step 10 (and later on the confirming sets the same way). 20 is a working figure, fixed before step 10 is run on `open-source-explore` so it is not chosen by its results; step 11's power step checks it before the tag and may move it then, not after. To build in step 10 (the model and its report); the measurement is unchanged (no new MEASURE_VERSION). |
