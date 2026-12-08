> Historical foundation document retained from version 1.3. Read STUDENT_IMPLEMENTATION_V14.md and DISSERTATION_TRACEABILITY_V14.md for version 1.4 changes and current verification.

# Optional outbound ERP and email delivery

## Purpose and deployment boundary

The GUI can explicitly queue a released-results export for a configured HTTPS ERP adapter or a minimal email about an existing candidate notification. A separate worker performs network operations, records each attempt and checks the source again before acknowledging success. Outbound delivery is **disabled by default**. Local automated tests inject transports or mock SMTP/HTTPS; they do not contact an ERP, mail server or candidate.

This implementation provides a documented transport contract. It does not establish that VCET's ERP accepts that contract, that the institution's SMTP account permits delivery, or that an external import has correct institutional field mapping. Complete the acceptance procedure below with VCET's nominated ERP/mail administrators before enabling it.

The transport is at least once. A lost response can occur after the destination accepted a request. Retrying the same job preserves its idempotency key, but duplicate prevention requires the ERP to durably enforce that key. SMTP does not guarantee deduplication even with an identical Message-ID. A status of `sent` for email means SMTP accepted the message; it does not prove mailbox delivery, reading or candidate identity.

## Files, database and authorization

- `certigrade/delivery.py`: contact governance, queue, reports, worker, HTTPS and TLS SMTP adapters.
- `certigrade/delivery_schema.sql`: contact mappings, durable jobs, attempts and immutable events.
- `tests/test_delivery.py`: local workflow, race, transport and export checks.
- `docs/DELIVERY.md`: this implementation and operator guide.

| Record | Purpose | Mutation rule |
| --- | --- | --- |
| `delivery_contacts` | Verified course/candidate/email mapping | Versioned update or disable; no deletion; scope immutable |
| `delivery_jobs` | Fixed source, creator, payload hash, stable send key and current state | Source and identity immutable; destination hash bound on first attempt |
| `delivery_attempts` | Start, completion, outcome and receipt of each claim | Completed attempts immutable and retained |
| `delivery_events` | Queue, retry, cancellation, claim, failure and outcome evidence | Append only |

Only a release officer can queue, retry or cancel ERP deliveries. An operator or release officer may verify candidate addresses and queue/retry/cancel candidate email. Every action requires current course membership. An auditor can inspect scoped delivery evidence; contact addresses are represented by a hash in auditor state. Reviewers, moderators, analysts and administrators do not receive delivery data through these extension APIs. Operators do not receive ERP job details.

The worker revalidates the job creator's active account, current role and course membership. It also observes a course pause. Email requires the contact verifier to retain an active authorized account and course membership. A revoked account or changed mapping blocks pending delivery. Reassignment requires a fresh authorized queue after resolving the blocked job.

## GUI workflow: candidate email

1. Ensure that the candidate already has a response in the selected course.
2. An operator checks the address against the institution's authoritative register. The software cannot perform that identity check itself.
3. In the delivery controls, select the course and enter the exact candidate code, plain ASCII email address, verification reason and the current contact revision. Use revision `0` for a new contact. Explicitly confirm verification.
4. Select an existing candidate notification from the delivery notification list. This list exposes only its ID, course, candidate code, kind and creation time.
5. Queue an email with a new idempotency key. Reusing the same key with identical parameters returns the original job; changing parameters under that key is rejected.
6. The deployment operator runs the configured worker. Refresh the GUI and inspect job state, attempt history, outcome and receipt.
7. Export `delivery_outbox` or `delivery_attempts` for operational evidence.

The email subject is `CertiGrade update available`. Its body says that an update is available and directs the candidate to the institution's approved access procedure. It contains **no marks, answer text, appeal reason, candidate access token, password or result attachment**. Notification content is never copied into the email. Candidate tokens continue to require the institution's separately approved access procedure.

Saving an updated address increments its revision. Already queued jobs retain the old revision and are blocked. After correcting and re-verifying the address, queue a new job for the notification with a new key after the old job is blocked or cancelled. Before replacing a job that might already have transmitted, reconcile the old destination: a second email may otherwise be sent.

## GUI workflow: ERP

1. A release officer completes release through the existing independent-review and moderation controls.
2. Create a CSV or JSON export batch for the course and optional package, with a meaningful destination label. That label describes the intended destination; it is not a user-supplied network address.
3. Inspect the immutable batch and its current-source indicator.
4. Queue ERP delivery for that batch with a new idempotency key.
5. The worker posts the batch to the single deployment-configured HTTPS endpoint. No browser form accepts a URL, credential or redirect target.
6. A matching positive receipt changes the batch to `acknowledged` only if its releases are still current. The job and export event retain the receipt reference.
7. Inspect destination records using VCET's approved reconciliation process and retain acceptance evidence.

An appeal or replacement before transmission blocks the delivery without invoking the transport. If a release changes while the request is in flight, the remote service may already have accepted it: the local job is blocked with `source_changed_after_send_reconcile_destination`, and the export is not acknowledged locally. The release officer must reconcile or reverse the external import before creating the replacement batch. There is no distributed transaction across SQLite and the ERP.

## Server configuration

Set the following only in the deployment's protected environment or secret manager. Do not commit actual values to source control, enter them in GUI fields, include them in screenshots or copy them into the SQLite database.

| Variable | Meaning |
| --- | --- |
| `CERTIGRADE_DELIVERY_ENABLED` | Must equal `true` exactly; absent or another value disables network delivery |
| `CERTIGRADE_ERP_URL` | One HTTPS endpoint, for example `https://erp.example.test/adapter/certigrade`; no userinfo, query or fragment |
| `CERTIGRADE_ERP_BEARER_TOKEN` | Nonempty printable ASCII bearer credential supplied by the ERP administrator |
| `CERTIGRADE_SMTP_HOST` | Institution-approved SMTP DNS name |
| `CERTIGRADE_SMTP_MODE` | `ssl` for implicit TLS or `starttls` for mandatory STARTTLS; default `ssl` |
| `CERTIGRADE_SMTP_PORT` | Valid TCP port; defaults to 465 for SSL or 587 for STARTTLS |
| `CERTIGRADE_SMTP_FROM` | Institution-approved plain ASCII sender address |
| `CERTIGRADE_SMTP_USER` | SMTP authentication username |
| `CERTIGRADE_SMTP_PASSWORD` | SMTP authentication password or service credential |

The adapters use the operating system's trusted CA roots and require certificate verification, hostname checking and TLS 1.2 or later. Do not disable verification to accommodate a test server; install the institution's trusted CA through deployment administration. HTTPS redirects are not followed. SMTP STARTTLS failure stops before authentication. A relay without authentication is not supported by this configuration.

The ERP JSON request has a fixed 8 MiB maximum. The receipt has a 64 KiB maximum and a 15-second receipt-read deadline; socket operations have 15-second timeouts. SMTP uses 15-second socket timeouts. The worker lease is 180 seconds. DNS resolution and operating-system network stalls also require a service supervisor deadline; lease expiry records ambiguity and does not assume a failed remote operation. A deployment should terminate stuck worker processes, investigate the destination and use explicit retry after reconciliation.

On first attempt the job records a hash of the configured destination identity. Changing the endpoint or SMTP host, port, mode or sender before retry blocks that job. Credential rotation for the same destination is allowed. The endpoint and credentials themselves are not stored in delivery tables. External exception messages are not recorded because they may contain private payloads or secrets. Receipt strings matching configured bearer/password secrets are rejected.

Run one job with the same database path and protected environment as the application:

```bash
python -m certigrade --db data/certigrade.sqlite3 delivery-worker --once
```

For ongoing processing, supervise this process:

```bash
python -m certigrade --db data/certigrade.sqlite3 delivery-worker --interval 5
```

 There are no automatic retries: a failed or ambiguous job requires a scoped staff decision. Configure every channel that has queued jobs; an unconfigured job remains queued and reports a configuration error.

## Exact HTTPS contract

The request is `POST` with `Content-Type: application/json`, `Accept: application/json`, `Authorization: Bearer <deployment secret>` and `Idempotency-Key: <stable generated job key>`. The JSON object contains these fields:

```json
{
  "channel": "erp",
  "idempotency_key": "certigrade-<48 hexadecimal characters>",
  "batch_id": 12,
  "content_sha256": "<SHA-256 of UTF-8 content>",
  "format": "json",
  "content": "<complete immutable export text>",
  "manifest": {
    "version": 1,
    "content_sha256": "<same hash>",
    "source_releases": [
      {"response_id": 42, "cycle": 1, "released_at": "<timestamp>", "release_fingerprint": "<hash>"}
    ]
  }
}
```

The actual manifest also contains course, package, destination, row-count and creation metadata. The destination must authenticate the request, check the content hash and source mapping, reject conflicting reuse of the same idempotency key, durably commit a single logical import and persist the resulting receipt. On a repeated identical request it must return the same receipt without importing again.

Only HTTP 200 or 201 with JSON content type is accepted. HTTP 202 alone is insufficient because asynchronous import completion would need a separately implemented receipt polling protocol. A positive response is:

```json
{
  "accepted": true,
  "idempotency_key": "<exact request key>",
  "content_sha256": "<exact request content hash>",
  "receipt": "VCET-IMPORT-2026-000012"
}
```

`accepted` must be JSON boolean `true`, not `1` or a string. Both identifiers must match exactly. The receipt must be a nonempty reference of at most 200 characters with no control characters. Duplicate JSON object keys, nonfinite values, malformed JSON, wrong identifiers, unsupported status codes, excessive bodies and redirects fail the attempt. A transport failure does not prove the ERP rejected the import; it may have committed before the connection was lost.

## State transitions and recovery

| State | Meaning | Permitted staff recovery |
| --- | --- | --- |
| `queued` | Durable request awaiting worker claim | Cancel; unchanged duplicate queue returns existing job |
| `sending` | An attempt owns a current lease; network may be active | Do not retry or cancel; wait for completion or lease recovery |
| `retryable` | Transport or receipt failed; remote outcome may be unknown | Reconcile destination, then explicit retry using the same send key or cancel |
| `ambiguous` | Lease expired or worker crashed; remote outcome unknown | Reconcile destination, then explicit retry or cancel |
| `blocked` | Source, recipient, authorization or destination changed | Resolve the cause and queue a fresh authorized source/job; do not force acknowledgment |
| `sent` | Matching current-source ERP acknowledgment, or SMTP acceptance | Inspect/reconcile destination; cannot cancel or resend the same job |
| `cancelled` | Staff cancelled an eligible job | A new explicit queue can be created if the source remains valid |

A fresh worker invocation converts expired sending leases to `ambiguous` and closes their attempt records. It does not automatically retransmit them. A late worker cannot overwrite a different current lease. Two worker processes cannot claim the same live queued job because claims occur in a SQLite write transaction; the network operation runs after that transaction commits.

For ERP retries, first establish whether the destination already imported the original idempotency key. If it did, retrying against the same destination must return its existing receipt. If no reliable lookup or idempotency behavior exists, do not use automatic ERP delivery until the destination contract is corrected. For SMTP, choose whether another minimal email is acceptable; Message-ID alone is not a delivery guarantee.

## API examples and report catalogue

`POST /api/delivery_contact_save`

```json
{"course_id":1,"candidate_code":"C001","email":"candidate@example.test","revision":0,"verified":true,"reason":"Checked authoritative college register"}
```

`POST /api/delivery_queue`

```json
{"channel":"erp","batch_id":12,"idempotency_key":"course1-export12-delivery"}
```

`POST /api/delivery_queue`

```json
{"channel":"email","notification_id":9,"idempotency_key":"course1-notice9-email"}
```

`POST /api/delivery_retry`

```json
{"job_id":3,"reason":"Destination lookup confirms safe retry with the same idempotency key"}
```

`POST /api/delivery_cancel`

```json
{"job_id":3,"reason":"Cancelled after destination reconciliation"}
```

Disabling a mapping uses `delivery_contact_disable` with `contact_id`, its current `revision` and `reason`. Send each JSON body to the shown endpoint with the existing authenticated session cookie, `Content-Type: application/json` and `X-CSRF-Token` header described in `API.md`.

`delivery_outbox` includes job ID, course, channel, source ID, status, attempts, receipt, last outcome, payload hash and timestamps. `delivery_attempts` includes job ID, course, channel, attempt number, start/end time, outcome and receipt. Both support CSV, XLSX, PDF and JSON with optional course scope; omission includes only the actor's authorized courses. Report generation is audited. Neither report includes email addresses, message text or deployment credentials.

## Acceptance procedure and evidence

1. Run the local delivery test module in the installed development environment. All its network operations are mocked or injected.
2. Ask the ERP administrator to implement or map the documented request/receipt contract on a test endpoint. Verify that course, package, candidate, marks, maximum marks, cycle and feedback fields map correctly; no field mapping is inferred from an ERP product name.
3. With institution-approved synthetic records, execute a successful import and verify every destination row and receipt. Repeat the same request key and show one logical import, then reject the same key with a changed hash.
4. Simulate timeouts before and after a durable destination commit. Demonstrate recovery by the original key and stable receipt. Test wrong hash/key, duplicate JSON keys, redirection, expired certificates and oversized receipts.
5. Open an appeal before a queued send and while a request is in flight. Show local blocking and document the destination's reversal or correction procedure.
6. Use approved test mailboxes, verify staff-controlled recipient mapping, test revocation/correction, and inspect received minimal email. Confirm that marks, answers and credentials are absent. Demonstrate a rejected mailbox and clarify how bounce monitoring is handled by the institution's mail administrator; this application does not ingest bounces.
7. Verify service supervision, audit retention, backup restoration of pending jobs, credential rotation and the process for reconciling all ambiguous jobs before a restored worker starts. Restoring an old backup may replay a previously sent job: remote durable idempotency is essential, and email duplicates remain possible.
8. Retain dated administrator acceptance and test evidence. A passing local suite is not a substitute for these institution-specific checks.

This module does not send SMS/WhatsApp, ingest email replies or bounces, discover addresses, implement ERP-specific reverse imports, or automatically synchronize student identity records. Those require explicit institution-specific contracts and authorized recipients.
