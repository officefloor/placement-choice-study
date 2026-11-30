# Paper B: forces, not shape

Scripts that gather paper B's tables and figures from the generated results. They compute nothing:
every value is copied from `results/model/...`, and each table names its source.

    paperB/build.sh                      # results/paperB/ (step 13 runs it, after the family's Holm)
    paperB/build.sh --draft NAME ...     # results/paperB-draft/, from exploration data sets, marked draft

| Output | What | Source |
|---|---|---|
| `table1_data` | repositories or chains, class choices, births, forced | each data set's `manifest.json` |
| `table2_tests` | S2 (open-source confirming sample and ui-primary), H12, with Holm across them | `results/model/family-B/family.json` |
| `table3_where_<ds>` | held-out log probability per choice of every model, blind guessing the floor | `forecast.json` |
| `table4_crossing_<ds>` | AUC of every score for crossing the horizon | `forecast.json` |
| `table5_readings_<ds>` | H9, H11/H13, S3 (with size), H12 against size alone, H7, H10 | `hypotheses.json` |
| `table6_sinew_kinds_<ds>` | the kinds of evolving class and black hole | `point.json` |
| `table7_core_model_<ds>` | the core model's choice and forcing | `fits.json` |
| `figure1_where_<ds>_<arm>` | the forces against each metric, where code goes | `forecast.json` |
| `figure2_crossing_<ds>_<arm>` | the forces against each metric, crossing the horizon | `forecast.json` |
| `figure3_forces_first_<ds>_<arm>` | S3's cross-lags, shape and size | `forecast.json` |

Which data sets the paper reads, and which hypotheses each tests, is `runs.yaml` `papers: B`
(`also` names those read for readings only: `open-source-agent` for H13).
