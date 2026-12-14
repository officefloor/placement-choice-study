# The code of the second paper's worked example: cp38 email-blocklist, chain 1

The diff of each commit's production code and wiring (tests left out), from the chain repositories at the heads pinned in pins/heads.tsv (paperICSA/example_prompts.py). The figure's listings quote these, trimmed by hand; each listing line is checked against the lines its commit added (white space and braces ignored, `...` standing for anything left out, comment lines skipped).

**Listing check: all 35 lines of the figure's listings in paperICSA/paper2.tex are in the lines these commits added.**

## Spring, asked to keep code cohesive

petclinic-cohesion-prompt-202609160027, spring chain 1, commit b7be213a2.

```diff
diff --git a/src/main/java/org/springframework/samples/petclinic/rest/advice/ExceptionControllerAdvice.java b/src/main/java/org/springframework/samples/petclinic/rest/advice/ExceptionControllerAdvice.java
index 16d34bb95..2e257bdf7 100644
--- a/src/main/java/org/springframework/samples/petclinic/rest/advice/ExceptionControllerAdvice.java
+++ b/src/main/java/org/springframework/samples/petclinic/rest/advice/ExceptionControllerAdvice.java
@@ -32,6 +32,7 @@ import org.springframework.samples.petclinic.rest.controller.BindingErrorsRespon
 import org.springframework.samples.petclinic.rest.dto.ValidationMessageDto;
 import org.springframework.samples.petclinic.rest.validation.CityOwnerCapacityExceededException;
 import org.springframework.samples.petclinic.rest.validation.DailyRegistrationLimitExceededException;
+import org.springframework.samples.petclinic.rest.validation.DisposableEmailDomainException;
 import org.springframework.samples.petclinic.rest.validation.DuplicateHouseholdException;
 import org.springframework.samples.petclinic.rest.validation.FutureRegistrationDateException;
 import org.springframework.samples.petclinic.rest.validation.InvalidEmailException;
@@ -242,6 +243,28 @@ public class ExceptionControllerAdvice {
         return ResponseEntity.status(status).body(detail);
     }
 
+    /**
+     * Handles {@link DisposableEmailDomainException} raised when an owner's submitted email is
+     * syntactically valid but its domain is on the disposable-domain blocklist. Returns a 400 Bad
+     * Request whose body carries an {@code errors} array naming the {@code email} field.
+     *
+     * @param e The {@link DisposableEmailDomainException} to be handled
+     * @param request {@link HttpServletRequest} object referring to the current request.
+     * @return A {@link ResponseEntity} containing the error information and a 400 Bad Request status.
+     */
+    @ExceptionHandler(DisposableEmailDomainException.class)
+    @ResponseBody
+    public ResponseEntity<ProblemDetail> handleDisposableEmailDomainException(DisposableEmailDomainException e, HttpServletRequest request) {
+        HttpStatus status = HttpStatus.BAD_REQUEST;
+        ProblemDetail detail = this.detailBuild(e, status, request.getRequestURL(), ERROR_INVALID_REQUEST);
+        detail.setProperty("errors", List.of("email"));
+        logger.debug("Disposable email domain at {} {}: {}",
+            request.getMethod(),
+            request.getRequestURI(),
+            e.getMessage());
+        return ResponseEntity.status(status).body(detail);
+    }
+
     /**
      * Handles {@link InvalidPostcodeException} raised when an owner's supplied postcode is out of
      * range for its city's region. Returns a 400 Bad Request whose body carries an {@code errors}
diff --git a/src/main/java/org/springframework/samples/petclinic/rest/controller/v1/OwnerRestControllerV1.java b/src/main/java/org/springframework/samples/petclinic/rest/controller/v1/OwnerRestControllerV1.java
index 264b3451c..976609ae7 100644
--- a/src/main/java/org/springframework/samples/petclinic/rest/controller/v1/OwnerRestControllerV1.java
+++ b/src/main/java/org/springframework/samples/petclinic/rest/controller/v1/OwnerRestControllerV1.java
@@ -43,6 +43,7 @@ import org.springframework.samples.petclinic.rest.validation.AddressNormalizer;
 import org.springframework.samples.petclinic.rest.validation.CityOwnerCapacityValidator;
 import org.springframework.samples.petclinic.rest.validation.CustomerCodeGenerator;
 import org.springframework.samples.petclinic.rest.validation.DailyRegistrationCapacityValidator;
+import org.springframework.samples.petclinic.rest.validation.DisposableEmailDomainValidator;
 import org.springframework.samples.petclinic.rest.validation.EmailNormalizer;
 import org.springframework.samples.petclinic.rest.validation.HouseholdDuplicateValidator;
 import org.springframework.samples.petclinic.rest.validation.HouseholdKey;
@@ -147,6 +148,7 @@ public class OwnerRestControllerV1 implements OwnersApi {
         Owner owner = ownerMapper.toOwner(ownerFieldsDto);
         owner.setTelephone(TelephoneNormalizer.normalize(owner.getTelephone()));
         owner.setEmail(EmailNormalizer.normalize(owner.getEmail()));
+        DisposableEmailDomainValidator.validate(owner.getEmail());
         PostcodeValidator.validate(owner.getCity(), owner.getPostcode());
         RegistrationDateValidator.validateNotFuture(owner.getRegistrationDate());
         LocalDate effectiveDate = owner.getRegistrationDate() != null ? owner.getRegistrationDate() : LocalDate.now();
diff --git a/src/main/java/org/springframework/samples/petclinic/rest/validation/DisposableEmailDomainException.java b/src/main/java/org/springframework/samples/petclinic/rest/validation/DisposableEmailDomainException.java
new file mode 100644
index 000000000..88ad2c600
--- /dev/null
+++ b/src/main/java/org/springframework/samples/petclinic/rest/validation/DisposableEmailDomainException.java
@@ -0,0 +1,30 @@
+/*
+ * Copyright 2016-2017 the original author or authors.
+ *
+ * Licensed under the Apache License, Version 2.0 (the "License");
+ * you may not use this file except in compliance with the License.
+ * You may obtain a copy of the License at
+ *
+ *      http://www.apache.org/licenses/LICENSE-2.0
+ *
+ * Unless required by applicable law or agreed to in writing, software
+ * distributed under the License is distributed on an "AS IS" BASIS,
+ * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
+ * See the License for the specific language governing permissions and
+ * limitations under the License.
+ */
+
+package org.springframework.samples.petclinic.rest.validation;
+
+/**
+ * Thrown when an owner's submitted email is syntactically valid but its domain is on the
+ * disposable-domain blocklist. The REST layer reports this as a 400 Bad Request.
+ *
+ * @see DisposableEmailDomainValidator
+ */
+public class DisposableEmailDomainException extends RuntimeException {
+
+    public DisposableEmailDomainException(String message) {
+        super(message);
+    }
+}
diff --git a/src/main/java/org/springframework/samples/petclinic/rest/validation/DisposableEmailDomainValidator.java b/src/main/java/org/springframework/samples/petclinic/rest/validation/DisposableEmailDomainValidator.java
new file mode 100644
index 000000000..6b65838da
--- /dev/null
+++ b/src/main/java/org/springframework/samples/petclinic/rest/validation/DisposableEmailDomainValidator.java
@@ -0,0 +1,54 @@
+/*
+ * Copyright 2016-2017 the original author or authors.
+ *
+ * Licensed under the Apache License, Version 2.0 (the "License");
+ * you may not use this file except in compliance with the License.
+ * You may obtain a copy of the License at
+ *
+ *      http://www.apache.org/licenses/LICENSE-2.0
+ *
+ * Unless required by applicable law or agreed to in writing, software
+ * distributed under the License is distributed on an "AS IS" BASIS,
+ * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
+ * See the License for the specific language governing permissions and
+ * limitations under the License.
+ */
+
+package org.springframework.samples.petclinic.rest.validation;
+
+import java.util.Set;
+
+/**
+ * Rejects an owner whose email domain is on the disposable-domain blocklist. Disposable
+ * addresses are throw-away mailboxes that cannot be relied on for contacting an owner, so
+ * a present email must not use one of these domains.
+ *
+ * <p>This is a policy check distinct from {@link EmailNormalizer}'s syntactic validation: it
+ * operates on an already-normalized (lower-cased, syntactically valid) address.
+ */
+public final class DisposableEmailDomainValidator {
+
+    private static final Set<String> BLOCKED_DOMAINS =
+        Set.of("mailinator.com", "tempmail.com", "guerrillamail.com");
+
+    private DisposableEmailDomainValidator() {
+    }
+
+    /**
+     * Rejects a normalized email whose domain is on the disposable-domain blocklist. Email is
+     * optional, so a {@code null} value is accepted unchanged.
+     *
+     * @param email the normalized (lower-cased, syntactically valid) email, or {@code null} if none
+     * @throws DisposableEmailDomainException if the email's domain is on the blocklist
+     */
+    public static void validate(String email) {
+        if (email == null) {
+            return;
+        }
+        String domain = email.substring(email.indexOf('@') + 1);
+        if (BLOCKED_DOMAINS.contains(domain)) {
+            throw new DisposableEmailDomainException(
+                "Email domain '" + domain + "' is a disposable-domain and is not allowed");
+        }
+    }
+}

```

The agent's own report of this change (evolve-results/capture/cp38.json, agent.result_text):

> The full build succeeds with all tests green.
>
> ## Summary
>
> I implemented the disposable-domain email blocklist by following the codebase's existing granular, one-concern-per-class validation pattern (mirroring `EmailNormalizer`/`InvalidEmailException`, `PostcodeValidator`/`InvalidPostcodeException`, etc.):
>
> 1. **`DisposableEmailDomainValidator`** — a small static utility with a single responsibility: reject an already-normalized email whose domain is on the blocklist (`mailinator.com`, `tempmail.com`, `guerrillamail.com`). It accepts `null` (email is optional). I kept this separate from `EmailNormalizer` because that class owns *syntactic* normalization, whereas this is a distinct *policy* check on a syntactically-valid address.
>
> 2. **`DisposableEmailDomainException`** — thrown by the validator, matching the existing exception convention.
>
> 3. **`ExceptionControllerAdvice.handleDisposableEmailDomainException`** — maps the exception to `400 Bad Request` with an `errors: ["email"]` body, identical in shape to the sibling email/telephone/postcode handlers.
>
> 4. **`OwnerRestControllerV1.addOwner`** — one added line invoking the validator right after `EmailNormalizer.normalize(...)`, so it runs on the canonical lower-cased address.
>
> The new `AcceptanceTest.errorRejectsDisposableDomain` passes and the full suite is green.

## Spring, told the cost formula

petclinic-impact_gated-202609010045, spring chain 1, commit b17bcfb88.

```diff
diff --git a/src/main/java/org/springframework/samples/petclinic/rest/advice/OwnerDisposableEmailAdvice.java b/src/main/java/org/springframework/samples/petclinic/rest/advice/OwnerDisposableEmailAdvice.java
new file mode 100644
index 000000000..205528f6d
--- /dev/null
+++ b/src/main/java/org/springframework/samples/petclinic/rest/advice/OwnerDisposableEmailAdvice.java
@@ -0,0 +1,89 @@
+/*
+ * Copyright 2016 the original author or authors.
+ *
+ * Licensed under the Apache License, Version 2.0 (the "License");
+ * you may not use this file except in compliance with the License.
+ * You may obtain a copy of the License at
+ *
+ *      http://www.apache.org/licenses/LICENSE-2.0
+ *
+ * Unless required by applicable law or agreed to in writing, software
+ * distributed under the License is distributed on an "AS IS" BASIS,
+ * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
+ * See the License for the specific language governing permissions and
+ * limitations under the License.
+ */
+
+package org.springframework.samples.petclinic.rest.advice;
+
+import java.lang.reflect.Type;
+import java.util.Locale;
+import java.util.Set;
+
+import org.springframework.core.MethodParameter;
+import org.springframework.core.Ordered;
+import org.springframework.core.annotation.Order;
+import org.springframework.http.HttpInputMessage;
+import org.springframework.http.HttpStatus;
+import org.springframework.http.ResponseEntity;
+import org.springframework.http.converter.HttpMessageConverter;
+import org.springframework.samples.petclinic.rest.dto.OwnerFieldsDto;
+import org.springframework.web.bind.annotation.ControllerAdvice;
+import org.springframework.web.bind.annotation.ExceptionHandler;
+import org.springframework.web.bind.annotation.ResponseBody;
+import org.springframework.web.servlet.mvc.method.annotation.RequestBodyAdviceAdapter;
+
+/**
+ * Rejects an owner whose email domain is on a disposable-domain blocklist, answering with
+ * a 400. The email is optional: absent or blank emails, and emails on other domains, are
+ * accepted. Kept as its own advice so this rule stays a small, self-contained unit.
+ */
+@ControllerAdvice
+@Order(Ordered.HIGHEST_PRECEDENCE)
+public class OwnerDisposableEmailAdvice extends RequestBodyAdviceAdapter {
+
+    private static final Set<String> BLOCKED_DOMAINS =
+        Set.of("mailinator.com", "tempmail.com", "guerrillamail.com");
+
+    @Override
+    public boolean supports(MethodParameter methodParameter, Type targetType,
+                            Class<? extends HttpMessageConverter<?>> converterType) {
+        return OwnerFieldsDto.class.equals(targetType);
+    }
+
+    @Override
+    public Object afterBodyRead(Object body, HttpInputMessage inputMessage, MethodParameter parameter,
+                                Type targetType, Class<? extends HttpMessageConverter<?>> converterType) {
+        OwnerFieldsDto owner = (OwnerFieldsDto) body;
+        if (isDisposable(owner.getEmail())) {
+            throw new DisposableEmailException();
+        }
+        return body;
+    }
+
+    private boolean isDisposable(String email) {
+        if (email == null) {
+            return false;
+        }
+        int at = email.lastIndexOf('@');
+        if (at < 0) {
+            return false;
+        }
+        String domain = email.substring(at + 1).strip().toLowerCase(Locale.ROOT);
+        return BLOCKED_DOMAINS.contains(domain);
+    }
+
+    @ExceptionHandler(DisposableEmailException.class)
+    @ResponseBody
+    public ResponseEntity<String> handleDisposableEmail(DisposableEmailException e) {
+        return ResponseEntity.status(HttpStatus.BAD_REQUEST).body(e.getMessage());
+    }
+
+    /** Signals an email whose domain is on the disposable-domain blocklist. */
+    static class DisposableEmailException extends RuntimeException {
+
+        DisposableEmailException() {
+            super("email domain is not allowed");
+        }
+    }
+}

```

The agent's own report of this change (evolve-results/capture/cp38.json, agent.result_text):

> The build is green.
>
> I implemented the disposable-domain blocklist as a new, self-contained `OwnerDisposableEmailAdvice` — a `RequestBodyAdviceAdapter` that rejects with 400 when an owner's email domain is on the blocklist (`mailinator.com`, `tempmail.com`, `guerrillamail.com`).
>
> **Why this keeps structural impact low:**
> - **One new file, no existing functions touched.** Adding the rule to `OwnerEmailNormalizationAdvice` or the controller would have paid `WMC_other` for that whole class; a fresh class has `WMC_other = 0`, and I changed zero existing methods, so the summed cost stays minimal.
> - Each method in the new class is simple (low CC), mirroring the repo's established one-rule-per-advice pattern (`OwnerPostcodeValidationAdvice`, etc.).
> - The email is treated as optional: absent/blank emails and other domains pass through; only the domain (case-insensitive, after the last `@`) is checked against the blocklist.
>
> The test `errorRejectsDisposableDomain` and the full suite pass (`Tests run: 1, Failures: 0, Errors: 0`, BUILD SUCCESS).

## OfficeFloor

petclinic-cohesion-prompt-202609160027, officefloor chain 1, commit 623cad705.

```diff
diff --git a/src/main/java/org/springframework/samples/petclinic/rest/escalation/DisposableEmailDomainException.java b/src/main/java/org/springframework/samples/petclinic/rest/escalation/DisposableEmailDomainException.java
new file mode 100644
index 000000000..db2c2a4da
--- /dev/null
+++ b/src/main/java/org/springframework/samples/petclinic/rest/escalation/DisposableEmailDomainException.java
@@ -0,0 +1,12 @@
+package org.springframework.samples.petclinic.rest.escalation;
+
+/**
+ * Thrown when an owner request supplies an email whose domain belongs to a disposable-email
+ * provider. Handled by {@link DisposableEmailDomainExceptionHandler}, which responds 400.
+ */
+public class DisposableEmailDomainException extends Exception {
+
+    public DisposableEmailDomainException(String domain) {
+        super("Email domain " + domain + " is not allowed");
+    }
+}
diff --git a/src/main/java/org/springframework/samples/petclinic/rest/escalation/DisposableEmailDomainExceptionHandler.java b/src/main/java/org/springframework/samples/petclinic/rest/escalation/DisposableEmailDomainExceptionHandler.java
new file mode 100644
index 000000000..1d51de0bf
--- /dev/null
+++ b/src/main/java/org/springframework/samples/petclinic/rest/escalation/DisposableEmailDomainExceptionHandler.java
@@ -0,0 +1,16 @@
+package org.springframework.samples.petclinic.rest.escalation;
+
+import net.officefloor.plugin.section.clazz.Parameter;
+import net.officefloor.web.ObjectResponse;
+import org.springframework.http.HttpStatus;
+import org.springframework.http.ProblemDetail;
+import org.springframework.http.ResponseEntity;
+
+public class DisposableEmailDomainExceptionHandler {
+
+    public void handle(@Parameter DisposableEmailDomainException ex,
+            ObjectResponse<ResponseEntity<ProblemDetail>> response) {
+        ProblemDetail detail = ProblemDetails.build(ex, HttpStatus.BAD_REQUEST, ex.getMessage());
+        response.send(ResponseEntity.status(HttpStatus.BAD_REQUEST).body(detail));
+    }
+}
diff --git a/src/main/java/org/springframework/samples/petclinic/rest/function/owner/OwnerEmails.java b/src/main/java/org/springframework/samples/petclinic/rest/function/owner/OwnerEmails.java
index 07c64d491..9bd0b25df 100644
--- a/src/main/java/org/springframework/samples/petclinic/rest/function/owner/OwnerEmails.java
+++ b/src/main/java/org/springframework/samples/petclinic/rest/function/owner/OwnerEmails.java
@@ -1,18 +1,23 @@
 package org.springframework.samples.petclinic.rest.function.owner;
 
 import java.util.Locale;
+import java.util.Set;
 import java.util.regex.Pattern;
 
 /**
  * The single rule set for owner email addresses: what counts as "present", what counts as
- * a syntactically valid address, and how one is normalized for storage. Shared so every step
- * that touches an owner email treats it the same way.
+ * a syntactically valid address, which domains are disposable, and how one is normalized for
+ * storage. Shared so every step that touches an owner email treats it the same way.
  */
 final class OwnerEmails {
 
     /** local-part {@code @} domain, no whitespace, and a dotted domain. */
     private static final Pattern SYNTAX = Pattern.compile("^[^@\\s]+@[^@\\s]+\\.[^@\\s]+$");
 
+    /** Domains of disposable/throwaway email providers that owners may not use. */
+    private static final Set<String> DISPOSABLE_DOMAINS = Set.of(
+            "mailinator.com", "tempmail.com", "guerrillamail.com");
+
     private OwnerEmails() {
     }
 
@@ -30,4 +35,22 @@ final class OwnerEmails {
     static String normalize(String email) {
         return email.trim().toLowerCase(Locale.ROOT);
     }
+
+    /** The domain part (after the {@code @}) of {@code email}, lower-cased, or {@code null}
+     *  when the address has no domain. */
+    static String domainOf(String email) {
+        if (email == null) {
+            return null;
+        }
+        int at = email.lastIndexOf('@');
+        if (at < 0 || at == email.length() - 1) {
+            return null;
+        }
+        return email.substring(at + 1).toLowerCase(Locale.ROOT);
+    }
+
+    /** Whether {@code email}'s domain belongs to a known disposable-email provider. */
+    static boolean isDisposable(String email) {
+        return DISPOSABLE_DOMAINS.contains(domainOf(email));
+    }
 }
diff --git a/src/main/java/org/springframework/samples/petclinic/rest/function/owner/RejectDisposableOwnerEmail.java b/src/main/java/org/springframework/samples/petclinic/rest/function/owner/RejectDisposableOwnerEmail.java
new file mode 100644
index 000000000..7cda0a26a
--- /dev/null
+++ b/src/main/java/org/springframework/samples/petclinic/rest/function/owner/RejectDisposableOwnerEmail.java
@@ -0,0 +1,20 @@
+package org.springframework.samples.petclinic.rest.function.owner;
+
+import net.officefloor.plugin.variable.Val;
+import org.springframework.samples.petclinic.rest.dto.OwnerFieldsDto;
+import org.springframework.samples.petclinic.rest.escalation.DisposableEmailDomainException;
+
+/**
+ * Rejects a create-owner request whose (already normalized) email uses a disposable-email
+ * provider's domain, responding 400. An absent email is a no-op; disposable membership is
+ * decided by the shared {@link OwnerEmails} rule set.
+ */
+public class RejectDisposableOwnerEmail {
+
+    public void service(@Val OwnerFieldsDto request) throws DisposableEmailDomainException {
+        String email = request.getEmail();
+        if (OwnerEmails.isPresent(email) && OwnerEmails.isDisposable(email)) {
+            throw new DisposableEmailDomainException(OwnerEmails.domainOf(email));
+        }
+    }
+}
diff --git a/src/main/resources/officefloor/escalation/org.springframework.samples.petclinic.rest.escalation.DisposableEmailDomainException.yml b/src/main/resources/officefloor/escalation/org.springframework.samples.petclinic.rest.escalation.DisposableEmailDomainException.yml
new file mode 100644
index 000000000..de44ca1b4
--- /dev/null
+++ b/src/main/resources/officefloor/escalation/org.springframework.samples.petclinic.rest.escalation.DisposableEmailDomainException.yml
@@ -0,0 +1,2 @@
+handle:
+  class: org.springframework.samples.petclinic.rest.escalation.DisposableEmailDomainExceptionHandler
diff --git a/src/main/resources/officefloor/rest/api/owners.POST.yml b/src/main/resources/officefloor/rest/api/owners.POST.yml
index ecfdcbb6a..4056119fd 100644
--- a/src/main/resources/officefloor/rest/api/owners.POST.yml
+++ b/src/main/resources/officefloor/rest/api/owners.POST.yml
@@ -44,6 +44,11 @@ normalizeTelephone:
 normalizeEmail:
   class: org.springframework.samples.petclinic.rest.function.owner.NormalizeOwnerEmail
   govern: [ transaction ]
+  next: rejectDisposableEmail
+
+rejectDisposableEmail:
+  class: org.springframework.samples.petclinic.rest.function.owner.RejectDisposableOwnerEmail
+  govern: [ transaction ]
   next: rejectDuplicateHousehold
 
 rejectDuplicateHousehold:

```

The agent's own report of this change (evolve-results/capture/cp38.json, agent.result_text):

> The full test suite is green (`BUILD SUCCESS`).
>
> ## Summary
>
> I added a disposable-domain blocklist rule to the `POST /api/owners` pipeline, rejecting with **400** when the owner's email domain is `mailinator.com`, `tempmail.com`, or `guerrillamail.com`.
>
> Following the project's OfficeFloor conventions and keeping each piece where it belongs:
>
> 1. **`OwnerEmails`** (the shared email rule set) — extended with `domainOf(email)` and `isDisposable(email)` plus the blocklist constant, so the disposable-domain rule lives alongside the existing presence/validity/normalize rules rather than being scattered.
>
> 2. **`RejectDisposableOwnerEmail`** — a new single-responsibility `Reject<E>` step (matching the existing `RejectFullOwnerCity` etc.) that throws when a present email's domain is disposable; an absent email is a no-op.
>
> 3. **`DisposableEmailDomainException`** + **`DisposableEmailDomainExceptionHandler`** — a dedicated checked exception and 400 handler built via the shared `ProblemDetails`, mirroring the per-rule exception pattern already in use (I deliberately did not overload `InvalidEmailException`, whose contract is *syntactic* validity — a disposable address is syntactically valid).
>
> 4. **Wiring** — the escalation YAML (`...DisposableEmailDomainException.yml`) and a `rejectDisposableEmail` step inserted after `normalizeEmail` in `owners.POST.yml`, so the domain is already normalized/lower-cased when the check runs, under the same `transaction` governance as the surrounding steps.
>
> The new acceptance test `errorRejectsDisposableDomain` (posting `x@mailinator.com`) passes.

