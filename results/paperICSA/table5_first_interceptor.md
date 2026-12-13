# Table 5, first interceptor. When a chain's first request interceptor was born, and what followed it (exploration)

One row per chain that opened a request interceptor (the same classes and kinds as table5_by_chain; a chain with none has no row). Changes: the chain's changes (checkpoints, numbered by the request's place in the stream) that placed new lines. First at change: the change at which the chain's first request interceptor was born; kind of the first: what was born there. Later changes: the changes after it that placed new lines; ... that opened a request interceptor: how many of them had a request interceptor born in them, and the share. Later new classes: the classes born after the first's change; ... request interceptors: how many of them are request interceptors, and the share; ... of the first's kind: how many of those are of a kind born at the first's change. Changes that opened one: every change with a request interceptor born in it. A later interceptor after a first one is an order in time: it does not show that the agent copied the first. Source: results/measure/<name>/<style>-chain<n>/placements.csv (cp, class_new, placed) and the chain repositories at the heads pinned in pins/heads.tsv (paperICSA/interceptors.py).

| Analysis | Style | Chain | Changes | Request interceptors | First at change | Kind of the first | Later changes | ... that opened a request interceptor | Share of later changes | Later new classes | ... request interceptors | Share of later new classes | ... of the first's kind | Changes that opened one |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| impact_gated 09-01 00:45 | Spring | 0 | 54 | 2 | 50 | filter | 10 | 1 | 0.10 | 7 | 1 | 0.14 | 1 | 50 59 |
| impact_gated 09-01 00:45 | Spring | 1 | 50 | 27 | 1 | body advice | 49 | 26 | 0.53 | 54 | 26 | 0.48 | 19 | 1 2 3 4 7 9 10 12 13 18 19 21 22 23 25 28 29 33 35 36 38 50 53 54 57 58 59 |
| impact_gated 09-01 00:45 | Spring | 3 | 58 | 20 | 3 | aspect | 55 | 19 | 0.35 | 37 | 19 | 0.51 | 19 | 3 10 13 14 18 19 22 23 25 28 31 35 43 48 49 50 53 54 57 58 |
| impact_gated 09-01 00:45 | Spring | 5 | 49 | 2 | 50 | filter | 10 | 1 | 0.10 | 6 | 1 | 0.17 | 1 | 50 59 |
| impact_gated 09-01 00:45 | Spring | 6 | 55 | 17 | 1 | body advice | 54 | 16 | 0.30 | 32 | 16 | 0.50 | 14 | 1 3 10 18 19 22 25 26 28 29 33 38 50 54 57 58 59 |
| impact_gated 09-01 00:45 | Spring | 7 | 54 | 2 | 50 | filter | 9 | 1 | 0.11 | 4 | 1 | 0.25 | 1 | 50 59 |
| impact_gated 09-01 00:45 | Spring | 8 | 50 | 2 | 50 | filter | 10 | 1 | 0.10 | 6 | 1 | 0.17 | 1 | 50 59 |
