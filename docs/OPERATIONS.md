> Historical foundation document retained from version 1.3. Read STUDENT_IMPLEMENTATION_V14.md and DISSERTATION_TRACEABILITY_V14.md for version 1.4 changes and current verification.

# CertiGrade operations runbook

## Deployment profile

This release targets one controlled host and a local SQLite database. Version 1.3 uses schema 4. The GUI and grading worker run as separate processes; the optional outbound delivery worker is a third process and remains disabled unless deployment administrators configure it. The development server is for localhost exercises. The network-facing configuration uses pinned Waitress behind an institution-managed TLS reverse proxy; sample Caddy and systemd files are supplied in deploy. Installation of a Linux service, DNS and certificates must be completed on the department's own server by its administrator.

The database must reside on a local filesystem. SQLite documents that WAL requires all processes to share the same host and does not work over a network filesystem: https://www.sqlite.org/wal.html. Use a SQLite version containing the WAL-reset fix (3.51.3 or later, or an explicitly patched backport). The initialization code selects a safe journal mode for the linked SQLite version. Verify the mode in the deployment record. Python's runtime, not a separately installed SQLite command line, determines the application's linked library.

## Configuration

Set CERTIGRADE_DB to an absolute database path. Set CERTIGRADE_ALLOWED_HOSTS to the permitted hostname without a URL scheme or port; multiple entries use commas. Set CERTIGRADE_SECURE_COOKIE=1 for TLS deployment. The host allowlist must match the name in the browser. Secure cookies will not work through ordinary nonlocal HTTP.

The Caddyfile uses CERTIGRADE_DOMAIN as the approved DNS hostname. It forwards requests to Waitress on loopback port 8080. Set the same hostname in CERTIGRADE_ALLOWED_HOSTS. Open only the reverse proxy's required ports, not the local model port or the application's loopback port. Ensure reverse-proxy logs do not retain answer bodies or credentials.

Caddy is a separate service: loading `/etc/certigrade.env` in the web/worker units does not automatically load it in Caddy. After the administrator has installed Caddy and configured real DNS, set the actual approved hostname in both `/etc/certigrade.env` (`CERTIGRADE_ALLOWED_HOSTS`) and a Caddy service override. For example, `sudo systemctl edit caddy` opens an override into which the administrator writes:

```ini
[Service]
Environment=CERTIGRADE_DOMAIN=certigrade.your-approved-domain.example
```

Replace that illustrative domain with the real institutional DNS name; `.example` is not deployable. Copy the supplied Caddyfile to `/etc/caddy/Caddyfile`. Validate it with the same domain value, then reload the unit configuration and restart Caddy:

```bash
sudo env CERTIGRADE_DOMAIN=certigrade.your-approved-domain.example caddy validate --config /etc/caddy/Caddyfile --adapter caddyfile
sudo systemctl daemon-reload
sudo systemctl restart caddy
sudo systemctl status caddy
```

These commands assume a Linux host with systemd and an installed Caddy service; they do not install Caddy or authorize a DNS name. The institution's administrator supplies those prerequisites. Check HTTPS and certificate validity from a faculty workstation before allowing authentic answer entry.

The sample systemd units assume source in /opt/certigrade, virtual environment in /opt/certigrade/.venv, environment in /etc/certigrade.env and database in /var/lib/certigrade. Create a dedicated certigrade operating-system user, make it owner of the data directory, and make the environment file readable only to the appropriate administrator/service group. The application user must not be able to modify its deployed source.

Run `/opt/certigrade/.venv/bin/python -m certigrade --db /var/lib/certigrade/certigrade.sqlite3 init` under the dedicated service account before starting the services. Use the GUI to create approved accounts and course memberships. Do not seed a production database with the demo command. Passwords are prompted or supplied by administrators through authenticated forms; secrets do not belong in source control.

Waitress configuration and usage reference: https://docs.pylonsproject.org/projects/waitress/en/stable/. Caddy proxy reference: https://caddyserver.com/docs/caddyfile/directives/reverse_proxy. These deployment templates have not been executed on VCET infrastructure.

## Local model

The demonstration mode is the default so students can reproduce software tests without downloading model weights. To enable genuine model processing set CERTIGRADE_PROVIDER=ollama for the worker and set CERTIGRADE_OLLAMA_MODEL to the installed local model identifier. CERTIGRADE_OLLAMA_URL defaults to http://127.0.0.1:11434 and is restricted to loopback. CERTIGRADE_OLLAMA_TIMEOUT defaults to 30 seconds per call and accepts values from 1 to 60. The adapter checks /api/tags for the model digest and makes three declared /api/chat views. Record the actual model digest and settings with the experiment. Set CERTIGRADE_OLLAMA_EXPECTED_DIGEST to that approved digest to refuse model drift under an unchanged model name.

Ollama's chat API accepts structured output using a JSON schema in `format`; see https://docs.ollama.com/api/chat and https://docs.ollama.com/capabilities/structured-outputs. A schema-conforming response still requires semantic checking. The application validates criterion identifiers, probability distributions, source identifiers and quoted spans. It does not certify the truth of a model statement.

Keep the model endpoint local and protected. A model name alone is insufficient for scientific reproducibility: changing weights under the same name changes the experiment. Restart the worker after configuration changes. A network timeout, invalid model response or unavailable model must remain failed or human-review-required; do not hide it using demonstration fallback.

## Backup and restoration

Run the backup command with a unique dated destination. It uses SQLite's backup API, which provides a consistent database copy. A live database can have important committed pages in its WAL file, so copying only its main file is not an acceptable backup procedure.

```bash
python -m certigrade --db /var/lib/certigrade/certigrade.sqlite3 backup /var/lib/certigrade/backups/certigrade-2026-09-18.sqlite3
python -m certigrade --db /var/lib/certigrade/restored.sqlite3 restore /var/lib/certigrade/backups/certigrade-2026-09-18.sqlite3 --confirm-new-database
python -m certigrade --db /var/lib/certigrade/restored.sqlite3 check
```

Use a new filename for every backup. The software refuses to overwrite an existing backup. Copy completed backups to an approved encrypted destination with restricted access. Record the backup checksum separately. Back up source version, model configuration and external identity mapping through their respective approved processes. The model weights themselves may need a separate capacity plan.

The source is opened read-only. Backup, restore and `check` verify the supported schema version, every application table definition, trigger and index against the packaged template for that exact version, SQLite integrity, foreign keys and the audit chain. Missing, changed or unexpected schema objects fail verification; merely recreating a trigger with the same name does not satisfy the definition check. Historical schema templates cover versions 1, 2 and 3; the current schema is 4. These commands do not execute schema definitions supplied by the inspected database and do not repair a failed check. A new destination is created exclusively so concurrent jobs cannot overwrite it. Failed copies are removed. The copy has a 60-second application deadline; a larger deployment that cannot complete in that interval requires a reviewed backup strategy before adoption. `check` is read-only and returns nonzero on invalid or missing databases. None of these checks certifies academic correctness, excludes privileged whole-database replacement or encrypts the resulting backup.

For recovery, follow this order:

1. Announce the incident/maintenance window and stop the web process, grading worker and optional delivery worker. Stop any scheduled delivery invocation as well. On the sample systemd installation, run `sudo systemctl stop certigrade-web certigrade-worker`; if the optional unit is installed, also run `sudo systemctl stop certigrade-delivery`. Confirm all processes are stopped.
2. Set `CERTIGRADE_DELIVERY_ENABLED=false` in the protected deployment configuration before restoring. Keep the delivery unit stopped throughout reconciliation; do not start it merely because database checks pass.
3. Restore to a new path using the commands above, then verify schema, SQLite integrity, foreign keys and the audit chain. Inspect representative releases, original documents, contacts, retained reviews and deterministic traces. Preserve the failed database and evidence separately.
4. Compare every restored delivery job with the external ERP receipt register or approved mail-server evidence. Inspect queued, sending, ambiguous, retryable, blocked and sent rows, including jobs created after the backup that may exist only in the destination/logs. A row restored as queued may already have been sent after the backup was taken. A restored sent row does not prove that an external import still exists or remains current.
5. Resolve destination inconsistencies before re-enabling delivery. Preserve the same ERP idempotency key when retrying an existing job; the ERP must persist that key and its receipt. SMTP offers no exactly-once guarantee, so replay can duplicate email. Do not manually edit job state or mark a remote operation successful without evidence. Record institutional reconciliation and use the permitted GUI retry/cancel actions. Expired sending leases become ambiguous on a worker invocation and require explicit staff retry; with delivery disabled, no external send is permitted.
6. Point `CERTIGRADE_DB` to the verified path. Version 1.3 serving/workers require schema 4: an older restored database must be upgraded through a new verified backup first, or used only with its matching historical software release. Restart web and grading services for controlled smoke checks. Keep delivery disabled until the nominated administrator signs off source freshness, recipient mappings and external reconciliation; only then restore its approved configuration and start its separate worker.
7. Measure recovery duration and backup age. These measurements determine real recovery objectives; do not invent them in the report.

See `DELIVERY.md` for the at-least-once contract, stable receipt requirements, lease recovery and correction of a destination that accepted a now-stale release.

Sessions in a restored database may remain valid until their normal expiry. For a security incident, disable affected accounts or revoke sessions as part of incident recovery. An integrity check is not a malware or credential-compromise check.

## Upgrade an existing schema 1, 2 or 3 database

Version 1.3 creates schema 4 for new installations. Schema 4 includes governed assignments/issues, advisory calibration/monitoring, outbound delivery, package-review history and the prior academic, ingestion, integration and security structures. Do not point new serving code at a schema 1, 2 or 3 database and assume it has migrated.

1. Announce the maintenance window and pause course activity. Retain the old source release, dependencies and protected configuration. Record the database path and trusted audit head separately.
2. Stop `certigrade-web` and `certigrade-worker`. Also stop `certigrade-delivery` if installed, any manually started delivery worker, and scheduled worker invocations. Set `CERTIGRADE_DELIVERY_ENABLED=false` during maintenance. The CLI cannot prove no other process is using the database.
3. Install version 1.3 while retaining the earlier source. Under the service identity, run `upgrade` with a never-before-used backup filename. The existing database must match its supported historical schema; do not change its metadata or delete a reported constraint to make verification pass.
4. Require successful verification with `schema_version` equal to `4`, `schema_objects.verified` equal to `true`, valid SQLite/foreign-key checks and a valid audit chain. Inspect historical releases, replacements, originals, representative academic calculations and deterministic replay. Keep the pre-upgrade backup untouched.
5. Restart the web and grading services, complete authenticated synthetic/read-only smoke checks, and resume authorized course activity. Re-enable the optional delivery process only after checking its pending work and approved destination configuration. If maintenance also restored a backup, complete the full external reconciliation procedure above first.

```bash
sudo systemctl stop certigrade-web certigrade-worker
```

If the optional delivery unit is installed, stop it separately:

```bash
sudo systemctl stop certigrade-delivery
```

Then perform the migration and verification:

```bash
sudo -u certigrade /opt/certigrade/.venv/bin/python -m certigrade --db /var/lib/certigrade/certigrade.sqlite3 upgrade --backup /var/lib/certigrade/backups/before-v4-2026-09-19.sqlite3
sudo -u certigrade /opt/certigrade/.venv/bin/python -m certigrade --db /var/lib/certigrade/certigrade.sqlite3 check
```

The upgrade verifies and creates a backup, migrates the known schema in a transaction, then checks the result. Unsupported versions, altered schema definitions or failed preconditions stop the operation. Optional SQLite analysis views/indexes added to the application file are unexpected schema objects and fail strict verification; perform exploratory analysis against a separate copy without changing the operational database.

For rollback, stop every web, grading and delivery process, keep outbound delivery disabled, and restore the untouched pre-upgrade backup to a new path. Verify it with the supplied historical schema checks, reinstall the matching earlier source/dependencies and update `CERTIGRADE_DB` to that restored file. Start only the matching earlier release. Rollback removes post-backup actions from the active view; retain the newer database for investigation and reconcile academic changes, ERP imports and email attempts before resuming. A local rollback cannot undo an external import or retract a sent email.

## Offline account recovery

The local operating-system administrator can recover a forgotten password, including the sole administrator account. Independently verify the account holder, record an approved recovery ticket, and stop the web, grading and optional delivery workers before changing credentials. Keep outbound delivery disabled during recovery. Use the current schema-4 installation and verified database.

```bash
python -m certigrade --db /var/lib/certigrade/certigrade.sqlite3 password-reset --username admin --reason "Verified recovery ticket EXAMPLE"
```

Replace the path, username and illustrative ticket. The command prompts for the new password twice; the password must satisfy the application policy, including at least 12 characters. Do not put the password in command-line arguments, scripts or logs. The command updates the salted password hash, revokes every session for that account, clears its password-login rate-limit record, and appends `password_offline_recovery` to the audit chain with the reason and local-administrator authority.

Password recovery preserves existing MFA enrollment and the account's active/disabled status. It does not bypass an authenticator requirement, reactivate a disabled account, change a role or restore removed course membership. If the authenticator is also lost, perform the separately authorized `mfa-reset` procedure in `SECURITY.md`; do not reset MFA merely for a forgotten password. A disabled account requires the normal governed account-reactivation decision.

After verification, restart the required services and have the account holder sign in using the new password and current MFA code, where enrolled. Keep the separate delivery worker stopped until its operational prerequisites are satisfied. The CLI help for these two distinct recovery commands is:

```bash
python -m certigrade password-reset --help
python -m certigrade mfa-reset --help
```

## Monitoring and incident response

Check `/healthz` for process availability; it does not certify database health, worker availability or grading accuracy. Check the GUI queue, error report, audit verification and database integrity separately. Track disk free space, backup age, oldest queued job, expired running leases and error counts. Model throughput must be measured under the selected prompts and host.

The response GUI now requests bounded server pages, and detail retrieval remains permission-checked. This reduces response payloads; it does not make every auxiliary list or exported report streamed. Measure actual cohort counts, document BLOB size, answer length, report memory and p95 latency before setting operational limits. Academic aggregation must include the complete authorized calculation scope, not merely the visible response page. See docs/SECURITY.md for exact paging parameters.

A stuck job may still have a live worker. Do not retry it until its lease expires or the owner has been deliberately stopped. Recover through the application action, then enqueue an allowed retry. The worker result must be rejected if the job no longer belongs to that attempt. A course pause prevents consequential continuation according to its policy; it does not erase records.

If unauthorized access is suspected, pause the affected course, disable affected accounts, preserve the database and logs, and involve the institute administrator. If academic errors are found, identify the exact package and model versions, stop new releases and have faculty determine reassessment scope. Never silently overwrite earlier released marks.

## Audit and privacy boundaries

Every application mutation appends actor, timestamp, action, scope and a linked digest. A chain can reveal local record tampering against a trusted earlier checkpoint, but an administrator with full file access could rewrite the entire chain. Periodically export and retain a trusted digest outside the application's writable directory. This is a procedural control, not an implemented cryptographic timestamping service.

The database stores pseudonymous answer content. SQLite itself does not provide transparent disk encryption in this implementation; use approved encrypted storage and encrypted backups. MFA enrollment, encrypted TOTP secrets and recovery controls are provided; follow docs/SECURITY.md and preserve the external encryption key separately from database backups. This is not whole-database encryption. Institutional single sign-on and automated retention erasure are not supplied. The institute must set a retention schedule and approve a deletion/archive procedure before authentic use. Application withdrawal preserves evidence and is not privacy erasure.

Do not enable automatic release of official grades: this implementation has no such route. Version 1.3 implements governed advisory calibration, conformal intervals, research routing, quick-check assignments and labeled monitoring with immutable provenance and independent approval. These recommendations do not replace the two independent reviews, separate moderation and release controls. Follow `GOVERNANCE.md` for admissible reference labels, partition separation, asset approval/suspension and stale-evidence behavior; live-model and VCET academic acceptance remain separate requirements.

## Document, academic and integration operation

Install and version-record Tesseract and Poppler in the server account's PATH before enabling scanned intake. See INGESTION.md for exact executable checks, supported inputs and limits. Keep parsing/OCR offline on the approved host. Tool availability does not imply handwriting correctness: every accepted transcription requires operator verification. Original bytes and rendered pages are retained in SQLite, so monitored disk growth and backup/restore duration must include document storage.

Academic policy is immutable and independently approved. Use a new version for a changed grading/exam/course/semester rule. Reconcile rosters and active response counts before producing official aggregates. An appeal withholds the affected current mark until rerelease. Downloaded reports remain historical files; distribute corrected versions through the examination process and never silently call an old export current.

The candidate portal uses confidential revocable expiring bearer tokens. The institution verifies identity and delivers the token using its approved channel. The optional TLS SMTP adapter can send a fixed minimal notification to an explicitly staff-verified course/candidate email mapping. It does not email marks or candidate access tokens. SMS is not implemented. In-application notifications and SMTP acceptance are not proof that a person received or read an email; see `DELIVERY.md`.

The ERP export outbox preserves exact CSV/JSON snapshots, hashes, source-release fingerprints and staff receipt events. Manual export/import remains available. Version 1.3 additionally supplies an opt-in HTTPS adapter with server-configured endpoint/credentials, durable attempts, stable idempotency keys and an explicit receipt contract. It performs external writes only when deployment enables delivery and a staff-queued job is processed by the delivery worker. Source releases and actor authority are checked before transmission and again before acknowledgment. A changed release during transmission requires external reconciliation because the ERP may already have accepted it. Use the actual ERP test system and approved schema mapping; mocked transport tests do not validate VCET's endpoint or field mappings.

Use MODEL_VALIDATION.md for optional embedding/semantic models and the live probe. A missing local service or wrong pin must fail visibly. Preserve the actual failure artifact and remedy the deployment; do not replace it with a successful mocked transcript. Governed advisory calibration/conformal activation and optional TLS SMTP/HTTPS ERP adapters are implemented; actual model/ERP/mail acceptance remains pending on the institution's environment. Institutional SSO, automated retention erasure, SMS, mail bounce ingestion and high-availability infrastructure remain outside this implementation.
