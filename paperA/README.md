# Paper A: the physics of placement

Scripts that gather paper A's tables and figures from the generated results. They compute nothing:
every value is copied from `results/model/...`, and each table names its source.

    paperA/build.sh                      # results/paperA/ (step 12 runs it, after the family's Holm)
    paperA/build.sh --draft NAME ...     # results/paperA-draft/, from exploration data sets, marked draft

| Output | What | Source |
|---|---|---|
| `table1_data` | chains, class choices, births, forced per form | each data set's `manifest.json` |
| `table2_tests` | H1, H3 (both slopes, the ratio in the band), H4 by volume, with Holm | `results/model/family-A/family.json` |
| `table3_forms_<ds>` | the forms side by side: births, concentration, black holes, sinew slope, loop, home, accretion | `point.json` |
| `table4_compared_<ds>` | readings setting one form against the other (H2, S1, H4's count, accretion, logic births) | `hypotheses.json` |
| `table5_sinew_kinds_<ds>` | evolving classes and black holes: single core, several cores, gas, too early | `point.json` |
| `table6_births_methods_<ds>` | births by kind, big-planet births, the method level (D4) | `point.json` |
| `table7_parts_<ds>` | birth, choice (core and extended), forcing, loop, horizon per form | `fits.json` |
| `table8_births_explain_<ds>` | H8: observed, modelled, births swapped; Run D's comparison where read | `simulation.json`, `hypotheses.json` |
| `table9_cost_<ds>` | H10: black holes' encapsulation and link weight | `hypotheses.json` |
| `table10_extra_forms` | C1, C2, D1, Holm across Runs C and D | `results/model/family-extra/family.json` |
| `figure1_forcing_<ds>` | share forced against sinew per form, the one horizon | `fits.json`, `point.json` |
| `figure2_black_holes_<ds>` | each chain's black-hole volume share per form | `fits.json` |
| `figure3_sinew_kinds_<ds>` | the kinds of evolving class per form | `point.json` |
| `figure4_births_explain_<ds>` | effective classes observed, modelled, with the other form's births | `simulation.json` |

Which data sets the paper reads, and which hypotheses each tests, is `runs.yaml` `papers: A` (and
`extra` for Runs C and D).
