# Table 5. What the agent opened: the kinds of its new classes, and whether other code names them (exploration)

New classes: classes born with new lines (placements.csv: class_new and placed; each class once), over the chains. Request interceptors: classes the framework runs on a request before or after the controller's method without the controller calling it, sorted by what the class declares in the commit that added its file: body advice (RequestBodyAdvice, ResponseBodyAdvice), filter (a servlet Filter), aspect (@Aspect), handler interceptor, argument resolver. Share: of the new classes. Chains with any: chains with at least one. Exceptions: extends an exception. Bean validators: implements ConstraintValidator. Not read: no declaration found. Named by no other Java: in the commit that added the class's file, no other Java file under src/main has the class's name as a word (a nested class is named by its own file), so no code calls it; it is then named in a file that is not Java (the wiring) or by nothing (the framework finds it by its declaration). The match is on the name as a word, so a common name can count as named when it is not: the count errs low. Named by other Java: the new classes another Java file names in that commit, so some code calls them. Classes not read are left out of both. Source: results/measure/<name>/<style>-chain<n>/placements.csv and the chain repositories at the heads pinned in pins/heads.tsv (paperICSA/interceptors.py).

| Analysis | Style | Chains | New classes | Request interceptors | Share | Chains with any | ... body advice | ... filter | ... aspect | ... handler interceptor | ... argument resolver | Exceptions | Bean validators | Other | Not read | Named by no other Java | Share of new classes | ... named in wiring | ... named by nothing | Named by other Java |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| just-solve 08-10 00:06 | Spring | 9 | 96 | 0 | 0.00 | 0 of 9 | 0 | 0 | 0 | 0 | 0 | 69 | 0 | 24 | 3 | 3 | 0.03 | 0 | 3 | 93 |
| just-solve 08-10 00:06 | OfficeFloor | 9 | 560 | 0 | 0.00 | 0 of 9 | 0 | 0 | 0 | 0 | 0 | 106 | 0 | 454 | 0 | 138 | 0.25 | 138 | 0 | 422 |
| impact_gated 09-01 00:45 | Spring | 10 | 344 | 72 | 0.21 | 7 of 10 | 35 | 11 | 26 | 0 | 0 | 22 | 8 | 240 | 2 | 79 | 0.23 | 0 | 79 | 265 |
| impact_gated 09-01 00:45 | OfficeFloor | 10 | 560 | 0 | 0.00 | 0 of 10 | 0 | 0 | 0 | 0 | 0 | 92 | 0 | 465 | 3 | 144 | 0.26 | 141 | 3 | 416 |
| impact_gated 09-03 17:57 | Spring | 10 | 105 | 0 | 0.00 | 0 of 10 | 0 | 0 | 0 | 0 | 0 | 54 | 0 | 50 | 1 | 1 | 0.01 | 0 | 1 | 104 |
| impact_gated 09-03 17:57 | OfficeFloor | 10 | 573 | 0 | 0.00 | 0 of 10 | 0 | 0 | 0 | 0 | 0 | 103 | 0 | 468 | 2 | 165 | 0.29 | 163 | 2 | 408 |
| cohesion-prompt 09-16 00:27 | Spring | 10 | 429 | 0 | 0.00 | 0 of 10 | 0 | 0 | 0 | 0 | 0 | 78 | 7 | 344 | 0 | 1 | 0.00 | 0 | 1 | 428 |
| cohesion-prompt 09-16 00:27 | OfficeFloor | 10 | 776 | 0 | 0.00 | 0 of 10 | 0 | 0 | 0 | 0 | 0 | 122 | 0 | 654 | 0 | 206 | 0.27 | 206 | 0 | 570 |
| reviewed 09-29 09:48 | Spring | 10 | 136 | 0 | 0.00 | 0 of 10 | 0 | 0 | 0 | 0 | 0 | 57 | 18 | 59 | 2 | 2 | 0.01 | 0 | 2 | 134 |
| reviewed 09-29 09:48 | OfficeFloor | 10 | 607 | 0 | 0.00 | 0 of 10 | 0 | 0 | 0 | 0 | 0 | 112 | 0 | 495 | 0 | 135 | 0.22 | 135 | 0 | 472 |
| just-solve 08-01 13:10 | Spring | 10 | 12 | 0 | 0.00 | 0 of 10 | 0 | 0 | 0 | 0 | 0 | 12 | 0 | 0 | 0 | 0 | 0.00 | 0 | 0 | 12 |
| just-solve 08-01 13:10 | OfficeFloor | 10 | 187 | 0 | 0.00 | 0 of 10 | 0 | 0 | 0 | 0 | 0 | 29 | 0 | 158 | 0 | 112 | 0.60 | 112 | 0 | 75 |
| just-solve-full 08-10 23:19 | Spring | 10 | 85 | 0 | 0.00 | 0 of 10 | 0 | 0 | 0 | 0 | 0 | 69 | 0 | 14 | 2 | 2 | 0.02 | 0 | 2 | 83 |
| just-solve-full 08-10 23:19 | OfficeFloor | 10 | 566 | 0 | 0.00 | 0 of 10 | 0 | 0 | 0 | 0 | 0 | 103 | 0 | 463 | 0 | 187 | 0.33 | 187 | 0 | 379 |
| just-solve 08-08 19:20 | Spring | 2 | 12 | 0 | 0.00 | 0 of 2 | 0 | 0 | 0 | 0 | 0 | 3 | 0 | 9 | 0 | 0 | 0.00 | 0 | 0 | 12 |
| just-solve 08-08 19:20 | OfficeFloor | 2 | 95 | 0 | 0.00 | 0 of 2 | 0 | 0 | 0 | 0 | 0 | 16 | 0 | 79 | 0 | 42 | 0.44 | 42 | 0 | 53 |
