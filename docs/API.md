> Historical foundation document retained from version 1.3. Read STUDENT_IMPLEMENTATION_V14.md and DISSERTATION_TRACEABILITY_V14.md for version 1.4 changes and current verification.

# API and extension contract

All API requests are same-origin. Login establishes an HttpOnly SameSite cookie; enrolled MFA accounts also require a fresh authenticator OTP. Subsequent POST requests include the X-CSRF-Token returned by login or state. JSON numbers must be finite. The HTTP boundary uses a small normal JSON limit and a separate bounded document-upload limit; consult web.py and docs/INGESTION.md for exact current limits. Backend validation is authoritative; hiding a button is not authorization.

## HTTP endpoints

- POST /api/login with username, password and optional otp returns user and csrf; session token remains in the cookie.
- GET /api/state returns only data permitted by role and course membership, plus csrf and bounded response-page metadata. See docs/SECURITY.md for filters and detail retrieval.
- POST /api/logout revokes the current session.
- POST /api/ACTION invokes an action below with a JSON object and CSRF header.
- GET /api/report?kind=marks&format=csv&course_id=1 returns a scoped download. Formats: csv, xlsx, pdf, json.
- GET /healthz is process liveness only; it is not a database or grading quality check.

## Actions

| Action | Required fields and purpose |
| --- | --- |
| user_create | username, password, role; administrator only |
| user_update | user_id, active and optional password; account disable/reset |
| member_add | course_id, user_id; grant course membership |
| member_remove | course_id, user_id; revoke membership |
| course_create | code, title |
| password_change | old_password, new_password; revokes sessions |
| package_save | course_id, title, version_label, question, max_mark, exam_date, co, bloom, criteria, evidence and optional fuzzy configuration |
| package_approve | package_id and optional reason; independent moderator approval |
| package_reject | package_id, reason; independent moderator rejects a pending draft, archives it and preserves the rejection event |
| package_archive | package_id; prevent new use while retaining history |
| submit | package_id, candidate_code, answer, source_type, idempotency_key; verified transcription also needs transcription_confirmed=true |
| response_replace | response_id of a withdrawn original, displayed revision, complete corrected answer, source_type, transcription_confirmed, a fresh idempotency_key and reason; operator only; retains original candidate and package |
| import_csv | package_id, csv_text; exact schema in examples/answers.csv |
| enqueue | response_id; persist a grading job |
| retry | response_id; explicit new attempt after eligible failure |
| recover | response_id; recover an expired worker lease |
| review | response_id, mark, reason, feedback, criterion_marks as objects with id and mark |
| adjudicate | response_id, mark, reason, feedback; independent moderator |
| release | response_id; separate release authority |
| appeal | response_id, reason; operator records an appeal against a released answer |
| resolve_appeal | response_id, mark, reason, feedback; current appeal cycle adjudication |
| withdraw | response_id, reason; attributable withdrawal where permitted |
| replay | response_id; retrieve immutable attempt history and deterministic checks where available |
| policy | course_id, paused as boolean, reason; owner/moderator stop control |
| audit_verify | no fields; verify linked event integrity for an authorized role |

A rejected package is retained as `status: "archived"` with `approval_outcome: "rejected"` in the action result and an immutable package-review event. Rejection requires a different person from the author, a pending draft and a nonempty reason. It does not edit the package or permit later approval of the same archived row. The owner corrects the content by creating a new version; a moderator reviews that new draft. Package-review events are visible in authorized state/report history.

`password-reset` is an offline CLI recovery command, not an HTTP action or public forgot-password endpoint. Stop services and use the server-administrator procedure in OPERATIONS.md/SECURITY.md, for example `python -m certigrade --db PATH_TO_DATABASE password-reset --username USERNAME --reason "Documented account recovery"`. Password entry is interactive; do not put it in the command line. This recovery revokes sessions and clears the account's login lock, while retaining MFA and its active/disabled status. The authenticated administrator action `user_update` still supports its documented optional password field; these are separate interfaces.

Response-changing actions accept the currently displayed revision where applicable. A mismatch is a conflict and the user must refresh. Backend state transitions protect records even when a client omits the optional revision; consumers should send it whenever they have read the record first.

Successful create actions return id. Validation failures use an error field and an appropriate HTTP status. 401 means sign in again; 403 means insufficient role, course scope or CSRF; 409 means a duplicate or state/revision conflict. A 503 is not an acknowledgement that a mutation succeeded. Always reload after an uncertain network failure before retrying.

`response_replace` returns the new `id`, `replaces_response_id`, status and revision. The original must already be withdrawn, its package approved and its course unpaused. Supplying a different candidate or package is refused. The replacement uses the ordinary answer/transcription checks and starts at `submitted`; old reviews and machine results are not copied. At most one nonwithdrawn response exists per candidate/package. Repeat an uncertain request with the same key and content; never create a new key merely because the first HTTP response was lost. A later correction withdraws and replaces the most recent eligible replacement, preserving the chain.

## Report contract

The 14 original report keys are `marks`, `provisional`, `feedback`, `moderation`, `appeals`, `evidence`, `workload`, `audit`, `package`, `research`, `errors`, `summary`, `criterion` and `release_history`. The report endpoint accepts `kind`, `format`, optional `course_id` and `plan_id` for academic reports. The version 1.2 additions are `academic_exam`, `academic_course`, `academic_semester`, `academic_co`, `academic_co_detail`, `ingestion_register`, `transcription_audit`, `integration_outbox` and `candidate_requests`.

Version 1.3 adds these twelve kinds, each supporting the same four formats:

| Family | Report kinds | Required additional scope |
| --- | --- | --- |
| Academic | `academic_outcomes`, `academic_survey`, `academic_cumulative` | Approved `plan_id` of the corresponding kind; each referenced course is rechecked |
| Governance | `governance_assets`, `governance_labels`, `governance_monitoring`, `governance_quickchecks` | Current authorized course scope; blind-role redaction applies |
| Workflow | `workflow_assignments`, `workflow_conflicts`, `workflow_issues` | Current authorized course scope and the report's role restrictions |
| Delivery | `delivery_outbox`, `delivery_attempts` | Authorized operator/release/auditor scope; operators do not see ERP jobs |

See the linked module guides for exact roles, plans and inclusion contracts; do not invent filters and assume they restrict an export. A governed research recommendation, monitored rate, survey aggregate or outbound delivery receipt does not replace the official marks ledger.

`summary` has one row per eligible package, with response/released/pending/withdrawn counts and minimum, maximum, mean and population standard deviation of **currently released** marks. Empty released sets have null statistics; one released mark has zero population standard deviation. Counts include retained withdrawn intake records, so response_count is not a unique-student denominator.

`criterion` has one row per stored human review criterion, including response, cycle, reviewer, criterion maximum/mark and review total. Role and blind-review visibility apply. It does not fabricate criterion-level final marks from a moderator's total-only adjudication.

`release_history` reconstructs actual release events with actor, timestamp, decision, cycle and mark. `release_state` is `current`, `under_appeal` or `superseded`; do not sum its rows as a current marks ledger. `marks` remains the current official released subset. Reviewer accounts do not receive release-history access while they may be providing independent appeal reviews.

JSON preserves the report record and metadata. CSV is a flat formula-safe projection; null becomes blank and dangerous text receives a protective prefix. XLSX preserves records and metadata but rejects unsupported XML controls, worksheet limits and cell text exceeding 32,767 UTF-16 code units. PDF requires supported font glyphs and readable script layout; unsupported characters/scripts return a clear error. The exporter never silently truncates a long record to manufacture a successful download. Use JSON as the archival counterpart.

The `report_requested` audit event records the scoped request and selected row count. Rendering may subsequently fail, and the server cannot prove that a browser saved the file. It is therefore not a download-completion receipt. GUI state uses bounded response pages and permission-checked detail retrieval. Reports calculate their complete authorized scope independently of the visible response page; export streaming is not implied.

Auditor replay returns verification summaries without answer/model/package traces. Moderators and analysts with permitted scope can obtain the applicable detailed replay, subject to independent-review blinding. Do not treat the audit role as unrestricted access to student answer content.

## Assessment data contract

A criterion contains id, label, max_mark, concepts (array of strings) and dimension; optional rich fields add level_descriptors (five strings), acceptable_alternatives and critical_errors. Evidence contains id, title, text and effective_date in YYYY-MM-DD format; optional citation_metadata supports author, title, uri, locator, version and license. The criteria total must equal max_mark. Source text must be verified by a teacher before approval. Optional fuzzy fields must pass the actual engine validator; do not invent schema keys and assume they are active.

The provider observation contract is OUTPUT_SCHEMA in certigrade/engine.py. Each criterion returns exactly its id, five probabilities, answer spans, evidence spans, short rationale, critical_error and contradiction booleans. Span offsets count Python Unicode characters, not UTF-8 bytes or UTF-16 JavaScript units. Each exact text must match its source slice. This matters for non-ASCII strings.

The final application mark is not an LLM output field. Only the human review, independent adjudication and release workflow can publish it.

## Extension procedure

1. Add the requirement to REQUIREMENTS_TRACEABILITY.md with a testable acceptance statement.
2. Define data constraints and a versioned migration; never edit historical package content.
3. Add a course-scoped service action and negative permission tests.
4. Add the GUI form and handle error, empty and stale-state paths.
5. Add report fields without mixing released and provisional data.
6. Run the complete tests and a browser walkthrough, then obtain faculty acceptance for the changed academic behaviour.

Do not add raw SQL administration endpoints or allow a model to call application actions. Do not activate a research calibrator merely because a file exists. A model/prompt/rubric change invalidates the assumptions of a previously fitted calibrator.

## Version 1.2 extension contracts

The following guides contain the exact JSON shapes and valid transitions; use their examples rather than inferring payload keys from button labels.

| Guide | Actions and scope |
| --- | --- |
| INGESTION.md | ingestion_upload, ingestion_ocr, ingestion_draft, ingestion_verify, document_download; original bytes/page retrieval and human verification |
| ACADEMIC.md | academic_plan_save/approve, academic_roster_set/import/approve/approve_batch, academic_question_set/approve; approved plan and attendance calculations |
| INTEGRATIONS.md | candidate_token_issue/revoke, candidate_appeal_decide, release_export_create/fetch/status, notification_read; candidate public actions carry a bearer token |
| SECURITY.md | mfa_enroll, mfa_enable, mfa_disable; OTP login, local administrative recovery and paginated state/detail parameters |
| MODEL_VALIDATION.md | immutable retrieval/semantic config, rich rubric/evidence fields, exact local-model probe and replay behavior |

Raw document bytes travel as bounded base64 JSON in the upload contract and are stored in the database with rendered page hashes; do not add an arbitrary filesystem path field. Candidate bearer tokens are supplied in the request body, are shown once at issuance and must not be written into the URL. Neither candidate requests nor ERP outbox status grants academic release authority.

Normal staff API authentication and CSRF rules apply to all authenticated extension actions. Public candidate actions use the token-bound course/candidate scope, same-origin restrictions and strict JSON limits. All service handlers independently enforce roles, current account/course access and immutable/revision checks; a hidden GUI button is not the security control.

## Version 1.3 extension contracts

These actions extend the authenticated POST contract above. JSON bodies contain the data directly, without an additional action envelope. Returned IDs are positive integers. Use the latest displayed version/revision for changes; a conflict requires refreshing the record.

| Guide | Implemented workflow and action names |
| --- | --- |
| [GOVERNANCE.md](GOVERNANCE.md) | `governance_reference_import`, `governance_reference_approve`, `governance_asset_register`, `governance_asset_approve`, `governance_asset_status`, `governance_assess`, `governance_monitor`, `governance_quick_assign`, `governance_quick_check` |
| [WORKFLOW.md](WORKFLOW.md) | `workflow_policy_set`, `workflow_policy_approve`, `workflow_assignment_set`, `workflow_conflict_declare`, `workflow_issue_open`, `workflow_issue_inspect`, `workflow_issue_resolve` |
| [DELIVERY.md](DELIVERY.md) | `delivery_contact_save`, `delivery_contact_disable`, `delivery_queue`, `delivery_retry`, `delivery_cancel`; deployment-configured worker performs actual outbound transport |
| [ACADEMIC.md](ACADEMIC.md) | Existing plan save/approve now also accept `outcomes` and `cumulative` kinds; `academic_survey_set` and `academic_survey_approve` manage independently approved survey aggregates |

### Governance payload essentials

- `governance_reference_import`: `entries` array. Each entry provides `response_id`, `partition` (`calibration`, `monitoring`, `test`), `critical_errors: {"analytic_mark": 0, "fuzzy_mark": 0}` and `reason`; optional `result_id` selects a stored result, otherwise the latest result is used. Optional `replaces_label_id` creates a consecutive correction of the latest label, retaining its response/result/partition and immutable history. Actual two faculty marks and adjudication are copied from the database.
- `governance_reference_approve`: `label_ids`; a separate moderator approves current references or corrections.
- `governance_asset_register`: `package_id`, `title`, `version_label`, `target`, all eligible `label_ids`, complete `config` and `reason`. The exact config and minimum sample requirements are in GOVERNANCE.md. The server fits the artifact from approved references; it does not import arbitrary fitted files.
- `governance_asset_approve`: `asset_id`; separate moderator approval. `governance_asset_status`: `asset_id`, `status` (`active` or `suspended`) and `reason`.
- `governance_assess`: `asset_id`, `response_id`. This read action returns a research `advisory_route`, probability and interval only when applicable. It always returns `official_route: "FULL_REVIEW"` and `auto_release: false`. It does not mutate the original stored machine result. Moderator/reviewer accounts cannot request this per-response advice.
- `governance_monitor`: `asset_id`, complete unused registered monitoring `label_ids`. Stale or pending labels cannot be omitted to improve a rate. Invalid small/incomplete windows have unavailable rates and cannot automatically pause a course.
- `governance_quick_assign`: `asset_id`, `response_id`, `assigned_to` (active course owner), `reason`; moderator action. `governance_quick_check`: `assignment_id`, `outcome` (`confirm` or `escalate`), `reason`, `evidence`; assigned owner only. Neither action replaces a faculty marking stage.

Reference critical-error labels are target-specific. A scalar is accepted only with an explicit `critical_error_scope: "both_targets"` declaration. Raw fuzzy certainty and the original engine's uncalibrated result are not silently relabelled as an accepted probability. Use the returned `available`/reason and the approved artifact identity when presenting advice.

### Operational additions and external boundaries

Workflow policy proposals use `course_id`, `required`, `expected_version`, `reason` and independent approval by `policy_id`. Assignments specify `response_id`, `cycle`, `slot`, `user_id` or null, `expected_version`, `reason` and optional timezone-aware `due_at`. Slot names are `review1`, `review2`, `moderator`, `release`. Conflicts and issue investigation can exclude an individual from grading even if a later role or allocation appears to permit it. The full issue hold/correction contracts in WORKFLOW.md are authoritative.

Delivery contacts require an operator/release officer to confirm an actual course/candidate/email mapping. `delivery_queue` takes `channel`, a unique `idempotency_key` and either ERP `batch_id` or email `notification_id`. Retry/cancel take `job_id` and `reason`. The destination and credentials come from deployment settings, not browser-controlled URLs. Queuing requires explicit staff action; automatic triggers are not implied. Local transport tests do not establish VCET ERP/mail acceptance.

Academic survey corrections use the current `revision`; new entries use 0. Required fields are `plan_id`, `outcome_id`, `population_count`, `respondent_count`, `attained_count`, `reason`, `evidence_reference`, `revision`. Approval uses `survey_id` and its revision. Missing, stale, insufficient or unapproved data withholds the applicable combined attainment result. Cumulative grades use the independently approved curriculum-equivalence and repeated-attempt policy; no VCET policy is inferred from an example.
