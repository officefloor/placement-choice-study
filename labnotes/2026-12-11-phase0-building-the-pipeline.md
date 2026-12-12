# Lab note 0: building the pipeline

11 December 2026. Phase 0 (PLAN.md §8.1): the pipeline built and checked on fixtures and synthetic
data, before any real data went through it. Written from the brief `labnotes/briefs/phase0.md`
(generated 4 December 2026 at commit 7dcb6a182) and the outputs it names.

## 1. What was run

`./step02_selftest.sh`, at commit 7dcb6a182, on a clean tree. Each output's manifest:

| Output | What | Date (UTC) | Commit | Clean | Seed |
|---|---|---|---|---|---|
| `results/selftest` | the test suite (the lock among it) | 2026-12-04 07:11 | 7dcb6a182 | yes | – |
| `results/selftest/recovery` | parameter recovery | 2026-12-04 04:35 | 7dcb6a182 | yes | 20261129 |
| `results/selftest/size` | the tests where there is nothing to find | 2026-12-04 07:11 | 7dcb6a182 | yes | 20261130 |
| `results/selftest/crosscheck` | the R cross-check | 2026-12-04 07:11 | 7dcb6a182 | yes | 7 |

The settings of the open decisions at the time are in the brief, section 3 (the working values of
`runs.yaml` `model:`).

## 2. What was found

1. **The tests pass.** 48 passed, 2 warnings, in 579.94 seconds (`results/selftest/TESTS.md`).
   The two warnings are an overflow in `exp` inside the logistic fit, raised by one test of the whole
   analysis (`test_analysis_runs_and_reads_every_hypothesis`); the test passes. The lock's tests are
   among the 48 (`tests/test_lock.py`): exploration data always open; a confirmation set refused
   without the tag, opened once `plan-v1` is an ancestor, kept shut by a tag on another history or by
   uncommitted frozen files; every confirmation set in `runs.yaml` locked, and they are the plan's.
2. **The model gets back the forces it was given** (`results/selftest/recovery/RECOVERY.md`). 100
   synthetic data sets of 10 chains, read back through the measured-table code and fitted. Every one
   of the 13 parameters passes: the 95% interval holds the true value in 89% to 98% of the data sets
   (the check fails below 85%), and the bias is at most 0.046 (`birth.stage`, true −1.0,
   mean estimate −1.046). The weight on mass, the force the papers lean on most, was given as 1.5
   and came back as 1.491 on average, its interval holding the truth in 89% of the data sets. The
   loop, which has no true value because sinew is measured rather than set, comes back above 0 (mean
   0.601), as it should.
3. **The tests do not find what is not there** (`results/selftest/size/SIZE.md`). In a world with no
   force (sinew does not raise forcing; each class has its own lasting lean to be forced), paper A's
   tests, read by the bootstrap as the paper reads them, passed in: H1 7.0%, H3's slope 7.0% in the
   first arm and 0.0% in both arms together, H4 0.0%. Each should pass in about 2.5% and fails the
   check above 10%: all are within it. At the band's edge (the first arm's slope 0.8 of the second's)
   H3's "one law" passed in 0.0%, against about 5% expected.
4. **The slope pooled over classes would have found sinew where there is none.** In the world with no
   force, the slope with the classes pooled passed in 23.0% of the data sets (same file, shown beside,
   not judged). Each class's own lean to be forced shows up as sinew when classes are pooled. This is
   the reason H3 is read within a class (§11 row 10), and it is now shown on data where the answer is
   known.
5. **Python and R agree** (`results/selftest/crosscheck/CROSSCHECK.md`). The conditional logit fitted
   in Python and by R's `survival::clogit` and `mclogit` gives the same weights (mass 1.397081, size
   0.415097, home 1.330063, sinew −0.369249) and the same standard errors; the largest difference is
   4.02e-09 on the estimates and 1.95e-10 on the errors (tolerances 0.0001 and 0.001).

## 3. What changed as a result

1. Nothing in the measures or the plan. The phase-0 rebuild itself is recorded in §11 rows 5 to 24.
2. Two changes to how the steps run, neither touching a result: R packages that fail to install are
   retried once with their output shown (commit 7dcb6a1), and a Java tool whose JVM crashes is retried
   once (commit c62fc02, made during phase 1).
3. Since this run the code has gained `placement_choice/freedom.py` and its tests (§11 row 25). The
   self-test outputs above predate it; the suite has run before every step since, as each step
   runs `pytest` first.

## 4. What it means for the plan

1. **The pipeline can be trusted on data where the answer is known:** it recovers the forces it is
   given, its tests do not pass on worlds with nothing to find, and its choice model matches R's to
   nine decimal places. That is what makes a result from phases 1 to 5 evidence about the code
   rather than about the program.
2. **The lock is in the code and tested:** the confirmatory data (the ui runs, Runs A and B among
   them, and the two confirming open-source samples) cannot be read until `plan-v1` is set.
3. **Open decisions:** none was settled by phase 0. D7 (H3's band) is open again (§11 row 17); its
   working value 0.8 to 1.25 was the band's edge tried above. The others are as the brief's section
   4 records.
4. **Before the tag** the R cross-check runs again (`./step11_freeze.sh`), on the code as it is then.
5. **Next:** phase 1, petclinic through the pipeline (lab note 1).
