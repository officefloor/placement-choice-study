# placement-choice-study

What decides where an agent puts new code, and what makes it pile up into a black hole. Each
placement of new code is modelled as a choice among the classes of the codebase (McFadden's
conditional logit), with the forces that drive it measured directly: births of new classes, mass,
sinew, forcing and the loop between them. Two forms of the same application (Spring and
OfficeFloor) are compared on the same problems, and the forces are set against shape and other
code-quality metrics as forecasts.

- [`PLAN.md`](PLAN.md): the plan. **Draft, not registered.** The study runs in phases (§8): the
  scripted pipeline is built and tested, run on the exploratory data sets first, and only then is
  the plan tagged and the confirmatory data read. Every result comes from a script.
- [`labnotes/`](labnotes/): a lab note at each phase.
- [`exploration/petclinic/`](exploration/petclinic/): the post hoc exploration the hypotheses came
  from.
- Predecessor: [placement-gravity-study](../placement-gravity-study), whose measurement this study
  imports.

## Running it

Every result comes from a numbered step script; each prints the next command when it finishes, and
the steps that end a phase write the brief for its lab note in `labnotes/briefs/`. On a machine
shared with other work, run a step through `./low.sh` (e.g. `./low.sh ./step04_measure_chains.sh`):
lowest CPU and disk priority, same output.

    ./step01_setup.sh            # environment and pinned tools
    ./step02_selftest.sh         # phase 0: tests, the lock, parameter recovery, R cross-check
    ./step03_pin_chains.sh       # phase 1: petclinic ...
    ...                          # through step13 (phases 4 and 5 are locked until plan-v1)

`reproduce.sh N` reruns a phase from its raw inputs. Every output directory has a `manifest.json`
(commit, inputs' hashes, seeds, settings, command).
