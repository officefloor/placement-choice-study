# Table 9. The classes the framework runs in each style's application before the first change (exploration)

One row per class under src/main of the application as it stood before the first change (the merge-base of each pinned chain and its repository's base_ref in runs.yaml; pinned chains from it: how many start there) that the framework runs: a request interceptor (the kinds of table5_new_classes, by what the class declares), a bean validator (implements ConstraintValidator), or controller advice that is not body advice (@ControllerAdvice or @RestControllerAdvice). Exception handlers: the @ExceptionHandler methods the class declares. A style with no such class has one row saying none. What a class is for beyond its kind is read from its name and source, not computed. Source: the chain repositories at the heads pinned in pins/heads.tsv (paperICSA/interceptors.py).

| Style | Base commit | Pinned chains from it | Class | Kind | Exception handlers |
|---|---|---|---|---|---|
| Spring | 25112acf7 | 59 | ExceptionControllerAdvice | controller advice | 4 |
| Spring | 25112acf7 | 59 | PetAgeValidator | bean validator | 0 |
| Spring | 25112acf7 | 59 | CallMonitoringAspect | aspect | 0 |
| Spring | 47c0b533e | 12 | ExceptionControllerAdvice | controller advice | 4 |
| Spring | 47c0b533e | 12 | PetAgeValidator | bean validator | 0 |
| Spring | 47c0b533e | 12 | CallMonitoringAspect | aspect | 0 |
| OfficeFloor | 0c5469c4d | 12 | PetAgeValidator | bean validator | 0 |
| OfficeFloor | ee199b9b0 | 59 | PetAgeValidator | bean validator | 0 |
