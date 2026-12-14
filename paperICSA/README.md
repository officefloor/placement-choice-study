# The ICSA 2027 paper: New and Emerging Ideas

A vision with early evidence and a plan, for the New and Emerging Ideas track of ICSA 2027
(Sydney, 8 to 12 March 2027). Abstract due 16 December 2026, paper 20 December (anywhere on Earth);
5 pages including references; IEEE conference format; double-anonymous review.

The evidence is the petclinic exploration, run through the pipeline (phase 1). It is exploratory
and post hoc (PLAN.md §2), and the paper says so. The scripts refuse any data set whose role in
`runs.yaml` is not `exploration`, so nothing locked can reach this paper.

    paperICSA/build.sh                       # every petclinic data set with a model
    paperICSA/build.sh DATASET ...           # only these

Writes `results/paperICSA/`: the tables (Markdown, CSV, and a LaTeX fragment each), the figures
(PDF and PNG), `INDEX.md`, `manifest.json`, and `paper.pdf` when `IEEEtran.cls` is installed
(`sudo apt install texlive-publishers`). The scripts compute nothing: every value is copied from
`results/model/<name>/` or `results/freedom/` (`./explore_freedom.sh`: lines by file with the wiring
counted, old code disturbed), and each table names its source.

| File | What |
|---|---|
| `tables.py` | the tables; refuses non-exploration data |
| `example.py` | the worked example (cp19 daily-limit, chain 1 of just-solve 202608100006): what each form changed, read from the pinned chains |
| `figures.py` | the figures |
| `paper.tex` | the paper; reads the generated tables and figures |
| `paper2.tex` | "Architectural Drift by Instruction": the same evidence reframed, written beside it: what a prompt about structure did to each style (a pipeline built from Spring's request interceptors under the cost formula; called classes under the cohesion prompt; OfficeFloor's shape unmoved), read also through the choice model cut down to births and mass (the prompts moved births, the pull of mass stayed above one), with sinew and forcing as the next study. One of the two is submitted |
| `interceptors.py`, `prompts.py` | tables 5, 6 and 7, for `paper2.tex` |
| `gate.py` | table 8, for `paper2.tex`: how often the cost gate acted |
| `example_prompts.py` | `paper2.tex`'s worked example (cp38 email-blocklist, chain 1, under three conditions): the files changed, the code its figure quotes with a check that every listing line is in the commits, and what the owner controller came to call under the cohesion prompt |
| `refs.bib` | references (each to be checked against its source) |
| `build.sh` | all of it, then the PDF |

Tables 1 to 3 are for the anonymised online copy of the results; the paper itself shows table 4
and figure 1.

| Output | What | Source |
|---|---|---|
| `table1_data` | per analysis and form: chains, class choices, births, forced | `manifest.json` |
| `table2_holds` | births, top-3 share, code per problem (S1), H1's odds ratio, H4's black-hole volume difference, the weight on mass per style and their difference | `point.json`, `hypotheses.json`, `fits.json` |
| `table3_open` | sinew slope per form (H3), the horizon, classes showing sinew, the loop (H7) | `point.json`, `hypotheses.json` |
| `table4_summary` | **the paper's table** (the LaTeX fragment leaves out five rows the text gives in words or that lean on the unsteady horizon: `NOT_IN_PAPER` in `tables.py`; the Markdown and CSV keep all): tables 2 and 3 as ranges over the analyses, and counts of analyses whose interval lies on the side named; and the top-3 share in the fitted model replayed, as fitted and with the other style's birth rate (H8) | `point.json`, `hypotheses.json`, `simulation.json`, `results/freedom/summary.csv` |
| `table5_new_classes` | per analysis and style: the kinds of the new classes (request interceptors: body advice, filters, aspects; exceptions; bean validators), and how many no other Java names when they are born (named in the wiring, or by nothing), so no code calls them (`interceptors.py`) | `results/measure/<name>/<style>-chain<n>/placements.csv`, the chains at `pins/heads.tsv` |
| `table5_by_chain` | table 5's counts for each chain on its own: which chains opened a request interceptor, and what the others opened in their place (`interceptors.py`) | as table 5 |
| `table5_formula_chains` (LaTeX only) | **`paper2.tex`'s table II**: Spring's ten chains under the cost formula, cut from `table5_by_chain` and `table5_first_interceptor`: a column per chain; new classes, body advice, aspects, filters, named by no other Java, the change of the first request interceptor (`interceptors.py`) | as table 5 |
| `table5_first_interceptor` | per chain that opened a request interceptor: the change at which its first was born, and how many of its later changes and later new classes were request interceptors (`interceptors.py`) | as table 5 |
| `table6_prompts` | **`paper2.tex`'s table**: per condition (plain request, cost formula, cohesion prompt, cost measured after, AI reviewer) and style, in the order of the story: the two measures of the choice (births; the pull of mass, and in how many plain-request analyses it lies below theirs), then what the code became (code into new classes, top-3 files' share, new classes no code calls, request interceptors), then the further effects (old methods opened, lines added) (`prompts.py`; the LaTeX fragment leaves out code into new classes and that count, which the paper does not use) | `point.json`, `fits.json`, `results/freedom/summary.csv`, table 5 |
| `table7_mass_by_condition` | per condition and style: the fitted weight on mass, and that weight less each plain-request analysis's (those with 3 or more chains a style) with the difference's interval; the conditions were separate runs, so this is weaker than a difference between the styles within one (`prompts.py`) | `fits.json` |
| `table8_gate`, `table8_gate_by_chain` | per analysis that scored each change by the structural cost, and style: whether the prompt stated the formula, the line, the mode (a change over the line discarded and tried again, or one refactoring and kept), the changes over the line at the first try, the refactorings run, the changes kept while over the line (`gate.py`) | each pinned chain's `evolve-results/capture/cp<n>.json` (`impact_gate`, `request.prompt`) |
| `table9_base_application` | per style and base commit: the classes the framework runs in the application before the first change (controller advice, request interceptors, bean validators), and the exception handlers each declares; what `paper2.tex` reads Spring's convention against (`interceptors.py`) | the chains at `pins/heads.tsv`, each repository's `base_ref` |
| `example_daily_limit` | the worked example: files each form changed, new or existing, lines added, size before | the chains at `pins/heads.tsv` |
| `example_email_blocklist`, `example_email_blocklist_code` | `paper2.tex`'s worked example: files each condition changed; the commits' code, whether every line of the figure's listings is in it, and the agent's own report of each change | the chains at `pins/heads.tsv`, `paperICSA/paper2.tex` |
| `example_controller_calls` | Spring under the cohesion prompt, per chain at its head: new classes, how many the owner controller names, and (chain 1) how many its `createOwner` calls | `placements.csv`, the chains at `pins/heads.tsv` |
| `figure1_births_concentration` | births against top-3 share: (a) of class choices, (b) of lines added to files already there; hollow markers are the two analyses whose prompt spoke of structure | `point.json`, `results/freedom/summary.csv` |

Before submission: every number in the text taken from these outputs, the `[ASK]` marks settled,
and the acknowledgment of AI help that IEEE's guidelines ask for.
