# Table 8. How often the cost gate acted (exploration)

The analyses that scored each change by the structural cost. Formula in the prompt of: the changes whose recorded prompt states the cost formula (it names WMC_other). Line: the percentile of the reference distribution of costs at or above which a change is over the line (the reference is the cost of OfficeFloor's changes under a plain request, the same line for both styles: each chain's evolve-results/config/config.yaml, impact_gate). Mode: block, a change over the line is discarded, a refactoring is run on the code before it, and the change is tried again, up to the refactorings allowed, after which the chain stops; advisory, a change over the line has one refactoring and one more try, and that try is kept whatever it scores. Over the line at the first try: changes whose first try graded at or above the line. Chains with any: chains with at least one such change. Kept while over the line: changes whose last try still graded at or above the line. Source: each pinned chain's evolve-results/capture/cp<n>.json at its head (pins/heads.tsv), impact_gate and request.prompt (paperICSA/gate.py).

| Analysis | Style | Chains | Formula in the prompt of | Line (percentile) | Mode | Refactorings allowed | Changes scored | Over the line at the first try | Share | Chains with any | Refactorings run | Kept while over the line | Chains stopped |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| impact_gated 09-01 00:45 | Spring | 10 | every change | 95.0 | block | 3 | 600 | 2 | 0.00 | 2 of 10 | 2 | 0 | 0 |
| impact_gated 09-01 00:45 | OfficeFloor | 10 | every change | 95.0 | block | 3 | 600 | 1 | 0.00 | 1 of 10 | 1 | 0 | 0 |
| impact_gated 09-03 17:57 | Spring | 10 | no change | 95.0 | advisory | 1 | 600 | 171 | 0.28 | 10 of 10 | 171 | 106 | 0 |
| impact_gated 09-03 17:57 | OfficeFloor | 10 | no change | 95.0 | advisory | 1 | 600 | 24 | 0.04 | 10 of 10 | 24 | 8 | 0 |
