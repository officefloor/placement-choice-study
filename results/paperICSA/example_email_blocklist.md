# The second paper's worked example: cp38 email-blocklist, chain 1

Production code and wiring only (tests left out). Lines before: the existing file's length at the commit's parent. The code is in example_email_blocklist_code.md. Source: the chain repositories at the heads pinned in pins/heads.tsv (paperICSA/example_prompts.py).

| Condition | Commit | File | File was | Lines added | Lines removed | Lines before |
|---|---|---|---|---|---|---|
| Spring, asked to keep code cohesive | b7be213a2 | ExceptionControllerAdvice.java | existing | 23 | 0 | 355 |
| Spring, asked to keep code cohesive | b7be213a2 | OwnerRestControllerV1.java | existing | 2 | 0 | 268 |
| Spring, asked to keep code cohesive | b7be213a2 | DisposableEmailDomainException.java | new | 30 | 0 | – |
| Spring, asked to keep code cohesive | b7be213a2 | DisposableEmailDomainValidator.java | new | 54 | 0 | – |
| Spring, told the cost formula | b17bcfb88 | OwnerDisposableEmailAdvice.java | new | 89 | 0 | – |
| OfficeFloor | 623cad705 | DisposableEmailDomainException.java | new | 12 | 0 | – |
| OfficeFloor | 623cad705 | DisposableEmailDomainExceptionHandler.java | new | 16 | 0 | – |
| OfficeFloor | 623cad705 | OwnerEmails.java | existing | 25 | 2 | 33 |
| OfficeFloor | 623cad705 | RejectDisposableOwnerEmail.java | new | 20 | 0 | – |
| OfficeFloor | 623cad705 | org.springframework.samples.petclinic.rest.escalation.DisposableEmailDomainException.yml | new | 2 | 0 | – |
| OfficeFloor | 623cad705 | owners.POST.yml | existing | 5 | 0 | 106 |
