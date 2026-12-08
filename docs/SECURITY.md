> Historical foundation document retained from version 1.3. Read STUDENT_IMPLEMENTATION_V14.md and DISSERTATION_TRACEABILITY_V14.md for version 1.4 changes and current verification.

# Staff authentication and recovery

Version 1.3 retains optional staff TOTP authentication and adds verified contact controls, opt-in outbound adapters, stronger database-schema verification and offline password recovery. Passwords remain salted scrypt hashes. MFA seeds are encrypted in SQLite using Fernet; the server keeps its master key outside the database in CERTIGRADE_MFA_KEY. Staff sessions and candidate access tokens are stored as hashes. These controls do not encrypt assessment records or uploaded documents; use the institution's encrypted disk and backup arrangements for those records.

## Server setup

Install requirements.txt. Generate a unique master key using the virtual-environment Python:

```bash
python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"
```

Put the generated value in CERTIGRADE_MFA_KEY in the restricted server environment file. Do not put a real key in source code, shared student material or environment.example. Keep a separate restricted recovery copy. Restart the web service after configuration. Preserve the same key after upgrades and database restoration. Merely generating a new key will not re-encrypt existing credentials; a missing or incorrect key fails closed.

## Staff enrollment

1. Sign in and select the MFA account control.
2. Enter your current password to begin enrollment. The setup secret is shown only in that authenticated response; it is never included in state responses or audit records.
3. Enter the setup secret in an institution-approved authenticator. Settings are SHA-1, six digits, and a 30-second interval.
4. Enter the authenticator's code to confirm within ten minutes.
5. Enrollment revokes existing sessions. Wait for a new authenticator code before signing in again because a successful code cannot be reused.

Verification permits the current time step and one neighboring step for clock drift while rejecting any previously consumed step. Synchronize server and authenticator clocks. Five failed login attempts or MFA-management attempts cause a 15-minute lockout. Disabling MFA requires both the current password and a fresh code and revokes all sessions. Enrollment is an account option; this release does not automatically impose a college-wide mandatory-MFA policy.

## Lost authenticator

After independently verifying the account holder, an administrator with operating-system access to the application database must stop the web service, grading worker, optional delivery worker and scheduled delivery invocations before running:

```bash
python -m certigrade --db data/certigrade.sqlite3 mfa-reset --username operator --reason "Verified recovery ticket EXAMPLE"
```

Replace the database path, username and example reason with the actual recovery record. The command removes that account's enrollment, revokes sessions and appends an audit event. Restart services and require the account holder to log in with their password and enroll a new authenticator. This is an offline MFA-recovery command; password recovery uses the separate command below. It preserves the password and account active/disabled status. Keep delivery disabled while performing recovery and verify operational readiness before restarting that optional worker. If the master key is lost, use the same governed recovery process for affected accounts.

## Forgotten staff or administrator password

After independently verifying the requester and approving a recovery ticket, the operating-system administrator stops all web, grading and optional delivery processes. Use the verified schema-4 database and current application source:

```bash
python -m certigrade --db data/certigrade.sqlite3 password-reset --username admin --reason "Verified recovery ticket EXAMPLE"
```

Replace the sample path, username and reason with the authorized recovery record. The CLI prompts for the new password twice; it is not accepted as an argument. Passwords must meet the application policy, including at least 12 characters. A successful operation replaces the salted password hash, revokes all staff sessions for the account, clears its password-login rate-limit record and records an audit event named `password_offline_recovery`.

Existing MFA enrollment, active/disabled status, role and course membership are preserved. An enrolled user still needs a fresh authenticator code. A disabled account stays disabled. A forgotten password therefore does not authorize reactivation, MFA removal or broader access. If the authenticator is also lost, approve and record the separate MFA recovery action. No public self-service password-reset or institutional SSO endpoint is supplied.

Use these help commands to inspect the exact arguments:

```bash
python -m certigrade password-reset --help
python -m certigrade mfa-reset --help
```

Only an administrator with operating-system/database access can invoke these offline commands. Such access must be institutionally controlled; the application cannot defend itself against unrestricted replacement of its source or database. Neither command is a substitute for incident investigation or verification of the account holder.

## Candidate access and browser controls

Candidate access uses a separate course/candidate-scoped expiring bearer token issued by authorized staff. It displays only current released results. A token does not prove real-world identity; staff must verify the recipient through VCET's approved procedure. Enter the token in the portal form, never in a URL. INTEGRATIONS.md explains revocation and appeal intake.

Staff APIs check active accounts and course memberships on every action. HTTP requests use session cookies, CSRF protection, exact-origin checks, host allowlists and strict bounded JSON. Pagination limits response records in the main state view; reports calculate their full authorized scope separately. The list accepts page, page_size (1–200), course_id, status, candidate substring and an exact response_id. Original-document processing rechecks authorization before committing work performed outside the database transaction.

## Verified contacts and optional outbound delivery

Candidate portal tokens and email contacts are separate records. A token authorizes only its existing course/candidate scope; it does not establish an email address or authorize access through an email link. Before saving a delivery contact, an operator or release officer must explicitly verify the address against the institution's authoritative register and supply a reason. The mapping is limited to one course/candidate and carries a revision. It is personal data stored in the protected database; it is not encrypted separately by the application.

Operators/release officers receive scoped contact details for their duties. Auditor state replaces the address with its hash, and delivery reports omit addresses and message content. Reviewers, moderators and analysts do not receive delivery contacts through these extension interfaces. Restrict database/backups because file-level access bypasses application field projections.

Queued email binds the exact verified contact revision. Changing/disabling the address, revoking the verifier's authority or revoking the queue creator's authority blocks pending transmission. A new verified mapping requires a fresh authorized queue after resolving the old job. Email uses a fixed minimal subject/body and never includes marks, answers, appeal explanations or candidate tokens. SMTP acceptance is not delivery/read evidence, and retries or restoring an older backup can duplicate messages.

Outbound processing is disabled unless `CERTIGRADE_DELIVERY_ENABLED=true` and the relevant adapter configuration is valid. Endpoints, sender details and credentials belong only in the protected server environment; the GUI accepts no network destination or secret. HTTPS verifies certificates/hostname and refuses redirects; SMTP uses verified implicit TLS or mandatory STARTTLS before authentication. External exception text is not persisted, and receipt validation rejects echoes of configured bearer/password secrets. See `DELIVERY.md` for limits, receipt semantics and recovery; real external acceptance must be tested on approved institutional endpoints.

## Schema and restoration integrity

`check`, backup and restore compare every application schema object with the trusted packaged definition for the recorded schema version: table definitions, triggers and indexes must match, and missing, changed or unexpected objects are rejected. SQLite integrity, foreign keys and the linked audit chain are also checked. Version 1.3 creates schema 4 and includes historical templates for versions 1, 2 and 3. An upgrade must use the provided `upgrade --backup` procedure; changing only a metadata value or rebuilding a weaker trigger under its old name is rejected.

Verification is read-only for the inspected source and does not repair schema failures. Keep exploratory SQL views or indexes outside the operational database. Schema matching detects absent/weakened guards, but does not prove academic correctness, exclude whole-database replacement, encrypt storage or establish the authenticity of a privileged administrator's changes. Protect deployed source/templates, retain encrypted backups and keep a trusted audit checkpoint separately from the application's writable directory.

Before restoring, stop web, grading and optional delivery workers, set outbound delivery to disabled, and restore to a new path. Reconcile restored queued/sending/ambiguous/sent delivery records with external receipts before any outbound restart. A local restore cannot reverse an ERP write or retract email; stable ERP idempotency and an explicit duplicate-email decision are required. Preserve the external MFA encryption key separately, inspect retained sessions after an incident, and follow the detailed recovery order in `OPERATIONS.md`.

## Reference and verification

The TOTP implementation follows [RFC 6238](https://www.rfc-editor.org/rfc/rfc6238); tests compare all published time vectors for SHA-1, SHA-256 and SHA-512, including times beyond 2038. Application enrollment uses SHA-1; the other hashes are algorithm verification vectors, not extra GUI options. Seed encryption uses the documented [Fernet API](https://cryptography.io/en/latest/fernet/). These tests do not replace deployment security testing or integration with VCET's identity provider.
