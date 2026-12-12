# Lab note 1: petclinic through the pipeline

11 December 2026. Phase 1 (PLAN.md §8.1): the eight petclinic analyses, the exploration data the
hypotheses came from, run through the scripted pipeline. Its job: reproduce the exploration's numbers
or explain each difference, and read the gate (§8.5) written before it was run. Written from the
brief `labnotes/briefs/phase1.md` (generated 5 December 2026 at commit c62fc0237) and the outputs
it names. Every number here is exploratory: petclinic is never confirmation in this study.

The analyses, as the outputs name them (each a set of chains, Spring and OfficeFloor, under one
condition):

| Short name | Data set | Chains a form |
|---|---|---|
| just-solve 08-01 | `petclinic-just-solve-202608011310` | 10 |
| just-solve 08-08 | `petclinic-just-solve-202608081920` | 2 (the shakedown run) |
| just-solve 08-10 | `petclinic-just-solve-202608100006` | 9 |
| just-solve-full | `petclinic-just-solve-full-202608102319` | 10 |
| impact_gated 09-01 | `petclinic-impact_gated-202609010045` | 10 |
| impact_gated 09-03 | `petclinic-impact_gated-202609031757` | 10 |
| cohesion-prompt | `petclinic-cohesion-prompt-202609160027` | 10 |
| reviewed | `petclinic-reviewed-202609290948` | 10 |

Unless another file is named, a figure for an analysis is from `results/model/<data set>/REPORT.md`,
and an interval is the 95% cluster-bootstrap interval printed there.

## 1. What was run

| Step | Outputs | When (UTC) | Commit | Clean |
|---|---|---|---|---|
| `./step03_pin_chains.sh` | `pins/heads.tsv` | 4 December, 07:57 | 7dcb6a182 | yes |
| `./step04_measure_chains.sh` | `results/measure/petclinic-*/` | 4 December, 10:48 to about 19:46 | c62fc0237 | **no** (126 of 142 manifests) |
| `./step05_relevance.sh` | `results/relevance/petclinic`, `results/relevance/petclinic-20` | 5 December, 01:44 and 01:46 | c62fc0237 | yes |
| `./step06_model.sh` | `results/model/petclinic-*/` | 5 December, from 03:03 | c62fc0237 | yes |
| `./step07_phase1_report.sh` | `results/phase1/COMPARISON.md`, the brief | 5 December, 06:53 | c62fc0237 | yes |

**The measurement ran on a tree marked dirty.** 126 of the 142 manifests under
`results/measure/petclinic-*/` record commit c62fc0237 with `dirty: true`; 8 record c62fc0237
clean, and 8 record 7dcb6a182 clean. The manifest does not say what was uncommitted. The model,
relevance and comparison steps that read these tables ran clean on the same commit, and nothing in
the measurement code (`measure`, `lines`, `tools`, `cores`, `instrument/`) has changed since
c62fc0237. So the likely cause is a file outside the code, but that is not shown. Until step 04
is rerun clean, the numbers below are provisional (labnotes/README.md: a dirty run is rerun
before it is quoted). Each manifest carries the hash of every table it wrote, so a clean rerun
settles it: matching hashes mean the flag changed nothing.

## 2. What was found

### 2.1 The exploration reproduced, and where it was not (`results/phase1/COMPARISON.md`)

1. **Births reproduce.** Where the exploration has the figure (four analyses), the share of class
   choices that open a new class differs by at most 0.06 in either form (for example OfficeFloor
   birth additive, just-solve 08-10, 0.64 against 0.70).
2. **Concentration reproduces.** The top-3 share differs by at most 0.01, except Spring in reviewed
   (0.58 in the exploration, 0.69 here). Effective classes differ by at most 1.36 (Spring, reviewed:
   7.10 against 5.74).
3. **The choice weights moved, for reasons set by design.** The comparison lists nine. The weight on
   mass is higher here in every analysis with both figures: Spring by 0.09 to 0.34, OfficeFloor by
   0.19 to 2.41. The weight on home is higher throughout, and OfficeFloor's weight on volume (size)
   changed sign, from −2.41 to −3.70 in the exploration to 0.36 to 0.60 here. The main causes are
   reason 1 (each unit's choices fitted as one set, where the exploration counted classes chosen in
   the same checkpoint as rejected, which recovery showed pulls every weight towards zero) and reason
   9 (the exploration's choice model also carried shape stand-ins). Sinew and the horizon are on a
   new scale (reason 5: sinew redefined as re-use beyond chance), so their columns are not
   comparable.
4. **Some OfficeFloor fits ran away, and the nine reasons do not cover it.** Weights of 14 to 25
   appear where OfficeFloor has almost no sinew: home 18.57 and members (sinew) 24.82 in impact_gated
   09-03, home 14.64 and members 20.52 in reviewed, and a forcing slope on sinew of −14.30 in
   just-solve 08-10 (`COMPARISON.md`). With sinew in 1% to 4% of OfficeFloor's evolving classes
   (§2.3 below), the fit has next to nothing to separate on and the weight drifts off (separation).
   These are printed as estimates; they should read "not estimable". The same runaway shows in
   H3's OfficeFloor slope in just-solve 08-10: −15.00, interval −15.94 to −14.90, read as "reversed".
5. **Three of the exploration's rows have no pipeline column** in the comparison: choices into
   existing classes, forced share, and mutative code into home. The reports carry the by-line
   readings (H5) and the forced counts, but the comparison does not set them beside the exploration.

### 2.2 What the tested hypotheses look like on petclinic

6. **H1, births: holds in all eight.** Spring's odds of opening a new class, against OfficeFloor's,
   are 0.03 (just-solve 08-01) to 0.52 (impact_gated 09-01), every interval below 1. Spring
   births 12 to 439 classes in 123 to 1,328 class choices; OfficeFloor 98 to 776 in 206 to 1,311.
7. **H4, black-hole volume, Spring minus OfficeFloor: would pass in five of eight** (just-solve 08-10
   0.66, impact_gated 09-01 0.34, impact_gated 09-03 0.60, cohesion-prompt 0.52, reviewed 0.37), not
   in just-solve 08-01 (0.00, interval 0.00 to 0.57), just-solve-full (0.48, 0.00 to 0.70) or the
   2-chain run (0.30, 0.00 to 0.73). OfficeFloor's own black-hole volume is 0.00 in six analyses,
   0.14 in cohesion-prompt and 0.15 in reviewed. H4 rests on the horizon, which gate 3 below
   leaves open.
8. **H3, sinew forces, read within a class:** above 0 with its whole interval in two analyses,
   one in each form: Spring in cohesion-prompt (0.29, 0.07 to 0.52) and OfficeFloor in
   impact_gated 09-03 (1.13, 0.71 to 1.69). Elsewhere the intervals span 0, OfficeFloor's is not
   estimable in three analyses, and OfficeFloor's in just-solve 08-10 is the runaway of point 4.

### 2.3 The gate (§8.5), each line as written

9. **Gate 1, sinew barely appears: not met, except in one analysis.** Of the evolving classes
   with a fair chance, the share showing sinew is 0.14 to 0.55 for Spring (at least 0.25 in seven of
   eight) and 0.00 to 0.04 for OfficeFloor. The gate asks for under 20% in both forms; that holds
   only in impact_gated 09-01 (Spring 0.14, OfficeFloor 0.00), the analysis where Spring births most
   (0.49). Few classes are too early to tell: 0.00 to 0.17 (Spring), 0.00 to 0.20 (OfficeFloor). So
   petclinic can speak about sinew. Sinew is a Spring phenomenon here: OfficeFloor shows almost
   none, as the gate allows ("OfficeFloor is not asked to show any").
10. **Gate 2, the slope within a class: mixed, and the gate does not say how analyses combine.**
    - On H3's slope over every placement, line (i) holds in two analyses (point 8), one in each form.
    - On the slope among changes to the class's own problem (§11 row 20), no interval is wholly
      above 0 in any analysis. Three are wholly below: cohesion-prompt in both forms (Spring −0.85,
      −1.58 to −0.54; OfficeFloor −0.37, −1.25 to −0.12) and OfficeFloor in just-solve-full (−111.91,
      −6286.59 to −25.40, another runaway). Spring's point estimate on this slope is negative in five
      of the seven analyses where it is estimable.
    - Line (iii), every upper end below 0.3 in both forms on both slopes, holds in no analysis.
      The nearest is reviewed (Spring's H3 slope 0.13, −0.05 to 0.26; but OfficeFloor's own-problem
      slope reaches 0.89).

    So by the letter, line (i) holds in two of eight analyses; the rest are (ii) or not estimable. Whether one analysis
    in either form is enough is for the author (§4 below). The own-problem slope, the reading row 20
    hoped would sharpen H3, points the other way where it points at all.
11. **Gate 3, the horizon: finite and above 0 in all eight; "within reach" not yet readable.** The
    one horizon fitted on both forms (D2) is 2.68 (cohesion-prompt) to 17.00 (the 2-chain run) in
    seven analyses, and 380.94 in just-solve 08-01 (interval 5.87 to 10,415,276.05). The intervals'
    upper ends run from 5.04 to beyond 10 million. Spring's own horizon is estimable in all eight
    (1.26 to 5.85). **OfficeFloor has none of its own in four of eight** (not estimable), and where
    it has one it is 2.11 (impact_gated 09-03), 11.69 (just-solve-full), 194.66 (reviewed) and
    22,564.78 (cohesion-prompt). The gate's third condition, a horizon within the sinew that classes
    in the data reach, cannot be read: no generated output reports the sinew classes reach.
12. **Gate 4, the method level:** no gate (row 23). Reported as shape in each REPORT.md (D4 rows).
13. **Gate 5, sinew against mass: "apart" for Spring in seven analyses, "in between" in one, the
    shuffle clean.** The share of Spring's sinew that mass explains (R² of log sinew on log mass) is
    0.25 to 0.46 in seven analyses and 0.53 in cohesion-prompt. With each change's members shuffled
    (same mass, no coming back) Spring's classes show sinew in 0.00 to 0.02, against 0.12 to 0.52
    real, and real minus shuffled is above 0 in all eight (p 0.005 each). OfficeFloor: R² 0.07 to
    0.36 where estimable (five analyses); real minus shuffled above 0 in two (cohesion-prompt 0.80,
    p 0.030; reviewed 0.25, p 0.015). In impact_gated 09-03 OfficeFloor's real and shuffled shares
    are both 0.01, which by the letter is a failed shuffle, but on about 1% of classes.
14. **Gate 6, all of it roughly holds:** no. Gates 1 and 5 come out on their first line, each with
    one exception. Gate 2 does not, and gate 3 is incomplete.
15. **Sinew shows early in Spring, late in OfficeFloor.** The median number of changes to a class
    when its sinew first shows (single-core classes) is 3 to 7 for Spring in seven analyses and 11 in
    impact_gated 09-01: under the bar of 10 in seven of eight. For OfficeFloor it is 4 to 18 where
    estimable (five analyses), above 10 in four. The bar fails only if the median is above 10 on
    both petclinic and `open-source-explore`; on petclinic, Spring clears it.

## 3. What changed as a result

1. No change to the code, the measures or the plan was made from the phase 1 figures before this
   note.
2. During the measurement, a Java tool whose JVM crashes is retried once (commit c62fc02). It
   changes how a step survives a crash, not what it measures.
3. After phase 1, the review of the ICSA paper added old code disturbed as a reading (H16; §11 row
   25, `placement_choice/freedom.py`, `results/freedom/REPORT.md`). It was run on the eight analyses
   before any of its numbers were seen. OfficeFloor disturbed more old code, in 7 of 8, against
   the form expected to spare it (row 25).
4. Proposed, not made:
   - The fits should say "not estimable" when they separate (point 4).
   - The comparison should set the exploration's three missing rows beside the pipeline (point 5).
   - Gate 3 needs a reported figure for the sinew classes reach (point 11).

## 4. What it means for the plan

1. **Before anything here is quoted, rerun step 04 clean** and compare the tables' hashes with the
   dirty run's (§1).
2. **Births are the solid finding.** H1 holds in every analysis, and births and concentration
   reproduce the exploration closely. Mass pulls new code in both forms (§2.1 point 3).
3. **H3 hangs on gate 2, and gate 2 needs one more rule from the author:** does line (i) in a single
   analysis, in either form, keep H3 as written, or must it hold more widely, say in most analyses
   of one form? As it stands, two of eight analyses meet (i), no two in the same form, and the
   own-problem slope leans negative. If that is read as (ii), H3 is registered as an open question;
   `open-source-explore` (phase 2) is the next place to look either way.
4. **Gate 3 can't close until the sinew classes reach is reported.** If OfficeFloor's horizons of
   194.66 and 22,564.78 lie beyond it, OfficeFloor has no sensible horizon of its own in six of
   eight analyses, and the plan says so for that form. The one horizon (D2) is the ruler the gate
   reads; whether it should move to the rate (gate 3's fallback, gate 5's last line) depends on the
   same figure.
5. **Open decisions.**
   - D7 (H3's band) is still open. The working band 0.8 to 1.25 says little while OfficeFloor's
     slope is mostly not estimable.
   - D1 to D6 and D8 to D11 stand as decided (brief, section 4).
   - Left for the author before the tag: H3's band; whether H3 is tested on every placement or on
     the class's own problem (the own-problem slope points against itself here); the horizon on the
     total or the rate; gate 2's figure for flat.
6. **Next:** phase 2, `open-source-explore` (`./step09_measure_histories.sh`, then
   `./step10_model_histories.sh`), where gates 2 and 3 and the bar of 10 are read again.
