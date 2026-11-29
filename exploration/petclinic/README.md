# Exploration on the petclinic replications, 29 November 2026

These scripts and their outputs are the exploration that led to this study. They were written in a
scratch directory during the last session of
[placement-gravity-study](../../../placement-gravity-study), after its petclinic results had been
read against its own registered hypotheses, and copied here unchanged so the record is kept.

**Everything here is exploratory and post hoc.** The petclinic data had already been read, and the
model was built by looking at them. Nothing here is evidence for this study's hypotheses; it is
where they came from.

## Data read

- `placement-gravity-study/results/measure/petclinic-*/<arm>-*/`: `hosts.csv`, `containers.csv`,
  `additions.csv`, as written by that study's step 4 (code at `plan-v1`, with the endpoint
  counting of its §9 row 140 in the analyses step 4 had rerun by 29 November 2026).
- The scripts expect a copy of `hosts.csv` and `containers.csv` beside them, in
  `<analysis>/<chain>/` (the snapshot, 220 MB, was not copied here); `nl.py` reads `additions.csv`
  from the original results directory (`R` at its top).
- The pure-Python fits use no libraries beyond the standard library.

## In the order they were written

| Script | Output | What it did |
|---|---|---|
| `fit.py` | `all.txt`, `sinew.txt` | Conditional logit of which existing class a forced placement goes to; size, shape stand-ins, forced count, sinew (field use, then bindings: ties, members, fields); chain-clustered errors |
| `sim.py`, `sim2.py`, `sim3.py` | `sim*.txt` | Replay each chain with the fitted choice model; then a same-problem term; then a controller marker |
| `shape_vs.py` | `shape_vs.txt`, `shape_vs_add.txt` | Size, shape, feedback and sinew in one model, each group dropped in turn; all forced placements, then forced additions only |
| `pooled.py` | `pooled_all.txt`, `pooled_add.txt` | Both arms in one model, each measure's weight per arm; the arm differences with intervals |
| `nl.py`, `nl2.py` | `nl.txt`, `nl2.txt` | New lines only (no line changed or removed), all placements, additive against mutative problems; handler, mass, home; forced share by sinew and by mass; handler share by stage |
| `loop.py` | `loop.txt` | Two parts: where new lines go; whether they are forced (logit on sinew); sinew gained per forced and per chosen placement; sinew at half forced |
| `simfull.py` | `simfull.txt` | The whole system simulated (births, choice, forcing, loop), with the loop off and with the other arm's birth rate |

## What was seen (summary; details in `../../PLAN.md` §2)

1. The two forms add about the same amount of code per problem (ratio 0.80 to 0.97), but Spring
   puts 71 to 87% of it in its top three classes against OfficeFloor's 23 to 31%.
2. Spring opens a new class for 12 to 15% of new-line class choices, OfficeFloor for 54 to 64%.
3. Where new lines go is led by mass (earlier placements into the class); size pulls harder in
   Spring; OfficeFloor's choices lean on a big single method.
4. Whether a placement is forced rises with the class's sinew, with about the same slope in both
   forms (two runs flat). A forced placement adds about one member of sinew, a chosen one about 0.1.
5. Simulating the system: swapping the birth rate swaps the arms' concentration; turning the
   sinew loop off changes little over petclinic's 60 checkpoints.
6. New lines of mutative problems go to the mutated problem's classes (78 to 95%).
7. Corrections made along the way are recorded in the outputs' order: the forced-count γ read
   alone was superseded once size entered; "sinew pulls" became "sinew forces" once all new lines
   were modelled; the sinew arm difference was not shown when tested directly.
