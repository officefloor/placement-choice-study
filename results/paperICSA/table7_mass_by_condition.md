# Table 7. The pull of mass under each condition against the plain request's (exploration)

Pull of mass: the weight on log mass in the choice among existing classes, with size, home, sinew, labelled home and problem relevance in the model, and its 95% cluster-robust interval (results/model/<name>/fits.json: choice, extended). Each further column: that weight minus the same style's weight in one plain-request analysis, with a 95% interval from the two standard errors and the wider of the two fits' critical values (the analyses are separate runs; a reading of two fits already made, not a new fit). The plain-request analyses are those with at least 3 chains a style (just-solve 08-01 13:10 is the stream of 20 requests: table1_data). Below in, above in: the plain-request analyses whose whole interval lies below, or above, zero. The conditions were run at different times on Claude Code versions that differ (table1_data), so a difference between conditions is weaker evidence than one between the styles within a condition (table2_holds).

| Told | Style | Pull of mass | less just-solve 08-10 00:06 | less just-solve 08-01 13:10 | less just-solve-full 08-10 23:19 | Below in | Above in |
|---|---|---|---|---|---|---|---|
| Cost formula in the prompt | Spring | 1.62 [1.39, 1.85] | -0.39 [-0.69, -0.08] | -0.76 [-1.37, -0.14] | -0.17 [-0.49, 0.14] | 2 of 3 | 0 of 3 |
| Cost formula in the prompt | OfficeFloor | 1.71 [1.44, 1.98] | 0.32 [-0.09, 0.73] | -0.50 [-0.86, -0.15] | 0.05 [-0.31, 0.40] | 1 of 3 | 0 of 3 |
| Asked to keep code cohesive | Spring | 1.30 [1.05, 1.55] | -0.70 [-1.02, -0.38] | -1.07 [-1.69, -0.45] | -0.49 [-0.82, -0.16] | 3 of 3 | 0 of 3 |
| Asked to keep code cohesive | OfficeFloor | 1.34 [1.03, 1.65] | -0.05 [-0.49, 0.39] | -0.88 [-1.26, -0.49] | -0.32 [-0.71, 0.06] | 1 of 3 | 0 of 3 |
| Cost measured after, refactor asked | Spring | 1.47 [1.19, 1.75] | -0.53 [-0.88, -0.19] | -0.90 [-1.54, -0.27] | -0.32 [-0.67, 0.04] | 2 of 3 | 0 of 3 |
| Cost measured after, refactor asked | OfficeFloor | 1.48 [1.32, 1.65] | 0.09 [-0.26, 0.44] | -0.73 [-1.02, -0.45] | -0.18 [-0.47, 0.11] | 1 of 3 | 0 of 3 |
| AI reviewer of structure | Spring | 1.80 [1.68, 1.92] | -0.20 [-0.43, 0.03] | -0.57 [-1.16, 0.01] | 0.01 [-0.24, 0.26] | 0 of 3 | 0 of 3 |
| AI reviewer of structure | OfficeFloor | 1.42 [1.13, 1.71] | 0.03 [-0.40, 0.45] | -0.80 [-1.17, -0.43] | -0.24 [-0.62, 0.13] | 1 of 3 | 0 of 3 |
