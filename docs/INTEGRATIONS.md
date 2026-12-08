> Historical foundation document retained from version 1.3. Read STUDENT_IMPLEMENTATION_V14.md and DISSERTATION_TRACEABILITY_V14.md for version 1.4 changes and current verification.

# Candidate portal and controlled integrations

This module implements the local candidate portal, in-application notifications and controlled release-export outbox. Its own actions perform no external transmission. Institutions may import the generated CSV/JSON manually and record the destination receipt. Version 1.3 also includes a separate optional delivery module for staff-queued TLS SMTP notifications and HTTPS ERP requests; see `DELIVERY.md` for verified contacts, deployment configuration, worker operation and the required receipt contract. Candidate events alone do not send external messages. Actual VCET ERP mapping and institutional acceptance require destination testing.

## 1. Software and database

The functions use the existing Python application and SQLite database. No additional runtime package is required. The schema migration adds `candidate_tokens`, `candidate_requests`, `release_export_batches`, `release_export_events`, `integration_notifications`, and `integration_notification_reads`. Backups include these records automatically because the database is backed up as a consistent SQLite snapshot.

Run the normal upgrade command against an existing database, retaining the required pre-upgrade backup. Do not copy the new SQL into a live database manually. For a fresh student exercise, initialize a new demonstration database through the normal CLI.

## 2. Candidate access

1. An operator submits a candidate's response using the pseudonymous candidate code in the class register. The same exact code identifies that candidate within the course.
2. The operator or release officer verifies the candidate's identity through the institution's existing process before issuing access. Issue a token for the selected course and candidate. The lifetime is 1–720 hours; the default is 24 hours.
3. Copy the token when it is first displayed. The database stores its SHA-256 hash, not its plaintext value. The application cannot redisplay a lost token. Revoke the lost token and issue another.
4. Hand the token to the verified candidate through an approved private channel. Anyone holding it can exercise that candidate's limited portal access until it expires or is revoked. It is not a password, account identity proof, MFA factor, or SSO session.
5. The candidate opens the Candidate Portal, pastes the token, and loads results. The GUI keeps the token in memory, not in a URL or local storage. Closing or reloading the page requires entering it again.
6. The portal shows only the candidate's currently released marks and final feedback for the token's course. It excludes answers, provisional/model scores, evidence, reviewer identities, moderation reasons, other candidates, and unapproved releases.
7. Opening a formal appeal immediately removes the earlier release from the portal until the new cycle has been reviewed, adjudicated, and separately released. A candidate appeal request alone does not open that formal appeal.
8. Revoke access when appropriate. Expiry, explicit revocation, disabling the issuing staff account, or removing that issuer from the course all invalidate the token immediately on its next request.

Use HTTPS for a real deployment. Do not place candidate tokens in screenshots, issue trackers, report files, URL query strings, shell history, or public demonstrations. The application's audit log records token identifiers and expiry, never the plaintext token.

## 3. Candidate appeal intake

A candidate selects a current released response, writes the reason, and submits an appeal request. The request contains the release cycle and timestamp, preserving the release to which it applies. Each response cycle accepts one request. An exact retry with the same idempotency key returns the existing request; a different payload under that key is rejected. Rejected requests remain recorded and cannot be silently replaced.

The operator's inbox lists pending requests. After independently verifying identity, the operator chooses **Accept** or **Reject** and records a decision reason. Acceptance requires the explicit identity-confirmation checkbox. It opens the existing core appeal workflow in the same database transaction as the intake decision. A failure rolls back both actions. The accepted appeal then requires two current-cycle independent human reviews, an eligible new moderator, and a separate release officer, exactly like an appeal entered by staff.

If an offline appeal has already opened, or the source result was superseded, acceptance is rejected. The operator can reject the stale intake request with an explanation. A later released cycle can receive a new candidate request. Decisions are final and immutable. An exact duplicate decision from the same operator returns its existing result; a conflicting second decision is rejected.

Candidate requests and notification text are hidden from reviewers and moderators because a candidate might mention the earlier mark in the appeal reason. Their normal blind review workflow therefore remains intact. Operators, release officers, and auditors can inspect intake records within their course permissions.

The candidate inbox displays request receipts and decisions. Read receipts are durable. Staff read receipts are separate for each staff account; one operator reading a notification does not mark it read for another staff member. Creating or reading an in-application notification does not send an external message. An authorized operator or release officer must separately queue an eligible candidate notification through the optional delivery controls; only an enabled, configured delivery worker can then send its fixed minimal email. That email contains no marks or candidate access token. SMS and general-purpose webhooks are not implemented.

## 4. Release export outbox

1. Sign in as the release officer and select the course, optional question package, format (`csv` or `json`), and destination label, such as `VCET ERP test import`.
2. Create an export batch with a unique idempotency key. Only current released responses are included. Empty scopes are rejected. The batch contains one row per released question response; it is not an implicit examination total or semester marksheet.
3. The batch stores immutable file text, its SHA-256 digest, row count, creator, destination label, creation time, and a manifest. Each manifest source records the response identifier, marking cycle, release timestamp, and a fingerprint covering release fields. CSV text cells receive the same formula-injection protection as normal reports.
4. Download the file. The server rechecks every source release and the file digest before returning the original stored content. If any source was appealed, superseded, removed, or changed, downloading is refused. Recreate the batch with a new key after the current releases are ready.
5. Test-import the file in the institution's ERP. Column names are `course_id`, `package_id`, `response_id`, `candidate_code`, `mark`, `max_mark`, `cycle`, `released_at`, and `feedback`. The ERP administrator must map candidate codes and question identifiers to its own keys. The JSON file contains `title`, `columns`, `rows`, and `metadata`.
6. If import fails, select **Failed** and enter the reason. Correct the destination-side problem, then select **Retry**. Retry changes the local status back to pending and revalidates the source snapshot. It does not perform a network transmission.
7. After the destination confirms a successful import, select **Acknowledged** and enter the destination's receipt or transaction identifier plus a reason. The server again validates the snapshot before accepting the acknowledgment. A stale batch cannot be acknowledged, including when retrying an older acknowledgment request.
8. Retain the export and receipt according to institutional policy. The immutable event history records `created → failed → retry → acknowledged`, or `created → acknowledged`. An acknowledged batch is final. Duplicate event retries with the same key and payload do not create duplicate events; conflicting payloads are rejected.

If a candidate appeals after a valid ERP import, the original acknowledgment remains an historical fact while the batch's `current` field becomes false. The ERP must then be reconciled using the institution's amendment procedure. The application cannot recall a file already downloaded or undo an external import. Revalidate immediately before importing, and check again when acknowledging. There is necessarily a time gap between a local download and any external action.

## 5. Reports and permissions

| Facility | Operator | Release officer | Auditor | Other roles |
| --- | --- | --- | --- | --- |
| Issue/revoke candidate tokens | Yes | Yes | No | No |
| Inspect candidate requests and inbox | Yes | Yes | Yes | No |
| Accept/reject candidate appeal requests | Yes | No | No | No |
| Create/download/update release export | No | Yes | No | No |
| Inspect outbox history | No | Yes | Yes | No |
| Candidate Requests report | Yes | Yes | Yes | No |
| Integration Outbox report | No | Yes | Yes | No |

Both reports support a selected course or all courses authorized for the staff account and use the common CSV, JSON, XLSX, and PDF exporters. Empty authorized scopes produce a valid empty report. The Candidate Requests report contains request and decision statuses and reasons; the Integration Outbox report contains batch status, source currency, checksum, scope, destination, and row count. Neither is an official marksheet. Tokens and token hashes never appear in either report.

## 6. Exact API examples

All staff calls use the existing authenticated POST API with its CSRF header. Candidate calls are JSON POST requests with `token` in the request body; they do not use staff cookies. Error responses retain the application's normal JSON error shape and HTTP status.

```json
{"course_id":1,"candidate_code":"C001","expires_hours":24}
```

Send to `/api/candidate_token_issue`. The one-time response contains `id`, `token`, and `expires_at`. Revoke via `/api/candidate_token_revoke` with `{"token_id":1,"reason":"Lost token"}`.

```json
{"token":"PASTE_THE_PRIVATE_TOKEN"}
```

Send to `/api/candidate_access`. The response contains `course_id`, `candidate_code`, `expires_at`, `results`, `requests`, and `notifications`.

```json
{"token":"PASTE_THE_PRIVATE_TOKEN","response_id":1,"reason":"Please review my answer against criterion c2.","idempotency_key":"appeal-001"}
```

Send to `/api/candidate_appeal_request`. The operator then sends the following to `/api/candidate_appeal_decide`:

```json
{"request_id":1,"decision":"accepted","reason":"Identity and request verified.","identity_confirmed":true}
```

Use `decision:"rejected"` to record a rejection. The original request reason is passed to the formal appeal. The intake decision reason remains in the intake record and candidate notification.

```json
{"course_id":1,"format":"csv","destination":"VCET ERP test import","idempotency_key":"export-001"}
```

Send to `/api/release_export_create`. Optional `package_id` restricts the export. Fetch via `/api/release_export_fetch` with `{"batch_id":1}`. Its JSON response includes downloadable text in `content`, `filename`, `content_type`, and `manifest`.

```json
{"batch_id":1,"status":"acknowledged","reason":"Destination rows verified.","receipt":"ERP-IMPORT-001","idempotency_key":"ack-001"}
```

Send to `/api/release_export_status`. Other status actions are `failed` and `retry`. A nonempty receipt is required for acknowledgment. Staff read a notification with `/api/notification_read` and `{"notification_id":1}`; candidates use `/api/candidate_notification_read` with the notification identifier and their token.

## 7. Reproducible validation

From the extracted project directory run:

```bash
python -m unittest discover -s tests -p test_integrations.py -v
```

The dedicated suite covers token hashing and scope; role restrictions; expiry; revocation; issuer deactivation and membership removal; candidate privacy; unsupported public actions; appeal retries, duplicates, stale cycles, identity confirmation, rejection, and atomic acceptance; blind-review protection; notification receipts; CSV/JSON contents and fingerprints; empty and invalid exports; export retries and acknowledgment; stale and re-released results; immutable database records; report generation in four formats; concurrent appeal retries; and the global audit chain.

These synthetic checks and cross-module harnesses establish tested software behavior. VCET must separately validate OCR, model quality, grading rules and ERP compatibility using designated staff, a test roster, approved policies and its ERP test environment.
