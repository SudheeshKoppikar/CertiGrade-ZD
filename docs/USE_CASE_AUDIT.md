# CertiGrade-ZD operational use-case audit: version 1.4

This catalogue contains 155 defined operational, residual-scope and acceptance cases. It preserves OP-01–OP-126 and appends OP-127–OP-155 for schema 5. Named test references identify relevant checks; they do not assert that the latest execution passed. Read the exact current suite artifacts and `artifacts/use_case_verification.json`.

The machine-readable source is `docs/use_cases.json`. Historical v1.3 statements are retained in per-case history and `docs/history/v1_3/use_cases.json`. Current case entries supersede former statements that newly implemented features were absent. No finite catalogue proves every conceivable real-world scenario or a defect-free system.

## Current coverage and interpretation

The appended workflows cover the five new modules: curriculum source/package gates; governed formative routing; blind review corrections and scheduled monitoring; isolated consented faculty studies and signed archives; and approved offline research workers. The static verifier reconciles public API actions, root CLI commands, registered reports and existing named tests against actual code. Every one of the 37 schema-5 extension tables is mapped to a case.

All 18 new report kinds use the common CSV/XLSX/PDF/JSON interface, subject to their own role/course/blindness/redaction controls. Export coverage is separate from statistical validity and real browser/institutional acceptance.

| Scope status | Cases |
| --- | ---: |
| implemented with local acceptance | 141 |
| local validation required | 1 |
| not implemented | 5 |
| partial with explicit limits | 8 |

“Implemented with local acceptance” means executable scoped support with named local checks; it does not declare completed VCET acceptance, live-model accuracy or a finished faculty study. Partial cases state their remaining boundary. Missing cases stay explicit backlog. No passing outcome is inferred from a test name.

## Case index

| ID | Scenario | Current scope status |
| --- | --- | --- |
| OP-01 | Create virtual environment, install requirements, run demo, serve and worker | implemented with local acceptance |
| OP-02 | `init` creates one administrator from a prompted password and an audit event. | implemented with local acceptance |
| OP-03 | Check an existing valid application DB without modifying it. | implemented with local acceptance |
| OP-04 | Login creates a random session and CSRF token | implemented with local acceptance |
| OP-05 | Five failures trigger the declared temporary lock and audit. | implemented with local acceptance |
| OP-06 | Logout revokes token | implemented with local acceptance |
| OP-07 | Change password with current password | implemented with local acceptance |
| OP-08 | Create an account with an allowed single role | implemented with local acceptance |
| OP-09 | Create course | implemented with local acceptance |
| OP-10 | Same-origin mutation with valid CSRF succeeds | implemented with local acceptance |
| OP-11 | Secure cookie, host allowlist, TLS reverse proxy and loopback-only app/model endpoints work together. | implemented with local acceptance |
| OP-12 | Recover a lost administrator password through accountable offline OS-administrator action | implemented with local acceptance |
| OP-13 | Save immutable one-question draft with question, maxima, criterion IDs, CO/Bloom and evidence. | implemented with local acceptance |
| OP-14 | Save dated evidence IDs/text | implemented with local acceptance |
| OP-15 | Save explicit membership triangles, full rule table and dimension hierarchy | implemented with local acceptance |
| OP-16 | Approve the exact immutable digest | implemented with local acceptance |
| OP-17 | Archive package | implemented with local acceptance |
| OP-18 | Reject a draft assessment package with reason and preserve its immutable content | implemented with local acceptance |
| OP-19 | Upload, scan, parse/OCR, inspect confidence and retain page provenance and parser version. | implemented with local acceptance |
| OP-20 | Author per-level descriptors, accepted alternatives, misconception IDs, criticality and source anchors. | implemented with local acceptance |
| OP-21 | Submit pseudonymous candidate/typed answer | implemented with local acceptance |
| OP-22 | Submit `verified_transcription` only with explicit true verification. | implemented with local acceptance |
| OP-23 | Repeat same operator key and identical content | implemented with local acceptance |
| OP-24 | Import 1–1000 rows transactionally, preserving multiline quoted answers and matching duplicates. | implemented with local acceptance |
| OP-25 | Withdraw with reason and submit a linked corrected replacement for the same candidate/package. | implemented with local acceptance |
| OP-26 | Identify affected cohort and create approved reassessment without silent mark overwrite. | partial with explicit limits |
| OP-27 | Enqueue exactly one job, then worker claims it and records attempt/lease. | implemented with local acceptance |
| OP-28 | Obtain configured model digest, make bounded structured views and retain provenance. | implemented with local acceptance |
| OP-29 | Retrieve deterministic scoped BM25 passages using criterion query and effective date. | implemented with local acceptance |
| OP-30 | Validate closed schema, criterion IDs, finite simplex, exact text/offsets and evidence IDs. | implemented with local acceptance |
| OP-31 | Obtain separately pinned semantic support/contradiction advice for exact citations | implemented with local acceptance |
| OP-32 | Compute deterministic bounded analytic expectation and sum. | implemented with local acceptance |
| OP-33 | Compute declared max-min DM, hierarchy, linguistic support, ambiguity and fuzzy mark. | implemented with local acceptance |
| OP-34 | Preserve diagnostic trace or failure | implemented with local acceptance |
| OP-35 | Explicitly retry new attempt | implemented with local acceptance |
| OP-36 | Recover expired attempt and retry | implemented with local acceptance |
| OP-37 | Fit frozen calibration and conformal artifacts on approved separated data. | implemented with local acceptance |
| OP-38 | Choose auto-accept, quick-verify or full review with cause-aware retry and monitored limits. | partial with explicit limits |
| OP-39 | Independently enter all criterion marks, reconciled total, reason and feedback. | implemented with local acceptance |
| OP-40 | Machine and other review values are concealed until own independent submission. | implemented with local acceptance |
| OP-41 | Second distinct account submits review | implemented with local acceptance |
| OP-42 | Non-reviewing moderator adjudicates bounded final mark with mandatory reason/feedback. | implemented with local acceptance |
| OP-43 | Separate release officer releases current-cycle decision | implemented with local acceptance |
| OP-44 | Operator opens appeal with reason | implemented with local acceptance |
| OP-45 | Two new cycle reviews, new independent moderator, resolution and separate revised release. | implemented with local acceptance |
| OP-46 | Withdrawal records reason, cancels live work and retains original history. | implemented with local acceptance |
| OP-47 | Pause course | implemented with local acceptance |
| OP-48 | Reassign conflict-free reviewer, expire assignment, record conflict and escalation. | partial with explicit limits |
| OP-49 | Correct erroneous review without deleting original and without losing independence. | implemented with local acceptance |
| OP-50 | Verify chain and recompute stored numerical trace without new model call. | implemented with local acceptance |
| OP-51 | Marks and feedback exports contain only current released authoritative records with package/version/cycle. | implemented with local acceptance |
| OP-52 | Export provisional, moderation, appeals, workload and errors with actual status/denominator. | implemented with local acceptance |
| OP-53 | Export evidence, package, audit and pseudonymous research fields | implemented with local acceptance |
| OP-54 | Download same report as CSV, XLSX, PDF or JSON with consistent record values. | implemented with local acceptance |
| OP-55 | Spreadsheet opens text without executing formula | implemented with local acceptance |
| OP-56 | Produce complete exam/semester totals and approved grade/CO-attainment reports. | implemented with local acceptance |
| OP-57 | Create unique consistent SQLite backup | implemented with local acceptance |
| OP-58 | Committed actions persist | implemented with local acceptance |
| OP-59 | GUI loads/paginates promptly, reports reconcile large cohorts, simultaneous reviewers do not block excessively. | implemented with local acceptance |
| OP-60 | Complete every permitted GUI form, denied action, validation message, empty state, stale-state refresh and report download using keyboard/mobile/zoom. | implemented with local acceptance |
| OP-61 | Upgrade schema using versioned migration with backup and rollback procedure. | implemented with local acceptance |
| OP-62 | Follow approved retention/erasure, access revocation, key/backup handling and notification procedure. | partial with explicit limits |
| OP-63 | Upload original PNG/JPEG/PDF and retrieve identical bytes/hash | implemented with local acceptance |
| OP-64 | Run OCR and preserve engine/language/confidence/draft history | implemented with local acceptance |
| OP-65 | Correct draft and explicitly verify every page | implemented with local acceptance |
| OP-66 | Mark retained diagram/mixed response using two faculty reviews | implemented with local acceptance |
| OP-67 | Replace an incorrectly verified original through linked correction | implemented with local acceptance |
| OP-68 | Approve a grading plan with precise rounding/pass/grade bands | implemented with local acceptance |
| OP-69 | Build all/best-of exam with per-question CO allocation | implemented with local acceptance |
| OP-70 | Record/approve present, absent and exempt roster states | implemented with local acceptance |
| OP-71 | Record/approve not-attempted declaration | implemented with local acceptance |
| OP-72 | Calculate weighted course and semester grade points | implemented with local acceptance |
| OP-73 | Reconcile CO numerator/denominator by hand | implemented with local acceptance |
| OP-74 | Open appeal after aggregate/report/export generation | implemented with local acceptance |
| OP-75 | Issue and revoke expiring candidate token | implemented with local acceptance |
| OP-76 | Candidate requests appeal, staff verifies identity and disposes | implemented with local acceptance |
| OP-77 | Create/retrieve fingerprinted ERP snapshot and acknowledge receipt | implemented with local acceptance |
| OP-78 | Read own in-application notifications | implemented with local acceptance |
| OP-79 | Enroll TOTP, sign in and rehearse governed local administrator recovery | implemented with local acceptance |
| OP-80 | Navigate bounded response pages/detail across roles | implemented with local acceptance |
| OP-81 | Activate immutable hybrid/semantic model config and replay stored evidence | implemented with local acceptance |
| OP-82 | Upgrade known historical schemas through schema five and preserve historical releases | implemented with local acceptance |
| OP-83 | Propose and independently approve mandatory faculty assignment policy | implemented with local acceptance |
| OP-84 | Assign distinct reviewers, moderator and release officer for a response cycle | implemented with local acceptance |
| OP-85 | Reassign incomplete work and inspect overdue tasks | implemented with local acceptance |
| OP-86 | Declare prospective conflict of interest and prevent participation | implemented with local acceptance |
| OP-87 | Open an assessment issue and withhold affected cohort atomically | implemented with local acceptance |
| OP-88 | Dismiss an issue with independent accountable disposition | implemented with local acceptance |
| OP-89 | Link a corrected assessment package while retaining defective evidence | implemented with local acceptance |
| OP-90 | Protect blind review across allocation notes, conflict records and issue reports | implemented with local acceptance |
| OP-91 | Approve outcome mapping and direct/indirect attainment formula | implemented with local acceptance |
| OP-92 | Enter and approve a survey aggregate with explicit denominator | implemented with local acceptance |
| OP-93 | Reconcile PO/PSO direct and indirect attainment with pending-data controls | implemented with local acceptance |
| OP-94 | Approve cumulative curriculum, equivalence and repeat-attempt policy | implemented with local acceptance |
| OP-95 | Calculate cumulative GPA and earned credits across repeat attempts | implemented with local acceptance |
| OP-96 | Register independently adjudicated live-model reference labels | implemented with local acceptance |
| OP-97 | Fit and approve a provenance-bound calibration and conformal asset | implemented with local acceptance |
| OP-98 | Request held-out calibrated research advice without changing official marks | implemented with local acceptance |
| OP-99 | Evaluate a labeled monitoring window and suspend on declared breach | implemented with local acceptance |
| OP-100 | Suspend or reactivate research asset with reason and retained event history | implemented with local acceptance |
| OP-101 | Register a verified candidate email and revise or disable it safely | implemented with local acceptance |
| OP-102 | Explicitly queue a current ERP batch for configured HTTPS delivery | implemented with local acceptance |
| OP-103 | Transmit ERP data and require matching durable destination receipt | implemented with local acceptance |
| OP-104 | Queue and transmit a generic candidate email notification | implemented with local acceptance |
| OP-105 | Recover an ambiguous delivery and retry with stable idempotency | implemented with local acceptance |
| OP-106 | Keep transport credentials and sensitive payloads out of operational evidence | implemented with local acceptance |
| OP-107 | Reject incomplete or counterfeit database integrity guards | implemented with local acceptance |
| OP-108 | Automatic curriculum-source registration and licensed chunk extraction | implemented with local acceptance |
| OP-109 | Institutional SSO/LDAP login and automated affiliation lifecycle | not implemented |
| OP-110 | Autonomous diagram interpretation and vision grading validation | not implemented |
| OP-111 | Activate source three-way selective grading and quick-verify branch | partial with explicit limits |
| OP-112 | Cause-specific automatic retries and adaptive evidence retrieval | implemented with local acceptance |
| OP-113 | Correct a submitted review while retaining independent scoring conditions | implemented with local acceptance |
| OP-114 | Correct candidate identity or migrate assessment versions in bulk | not implemented |
| OP-115 | Apply approved retention erasure and legal-hold lifecycle | not implemented |
| OP-116 | Signed archival exports and complete model/index replay | partial with explicit limits |
| OP-117 | Continuous scheduled drift and subgroup monitoring | partial with explicit limits |
| OP-118 | Institutional browser, accessibility, deployment and live-model acceptance | local validation required |
| OP-119 | Assign and record an owner research quick check without unblinding faculty | implemented with local acceptance |
| OP-120 | Inspect an issue as investigator and permanently separate investigation from marking | implemented with local acceptance |
| OP-121 | Correct a reference label through approved version history and invalidate stale assets | implemented with local acceptance |
| OP-122 | Govern assessment/source-version effective intervals and gold-retrieval activation gates | implemented with local acceptance |
| OP-123 | Configure and validate a governed retrieval reranker | implemented with local acceptance |
| OP-124 | Relink criterion evidence and use a governed review-reason taxonomy | implemented with local acceptance |
| OP-125 | Record complete retrieval, latency and token-cost telemetry | partial with explicit limits |
| OP-126 | Demonstrate multi-host failover and distributed queue consistency | not implemented |
| OP-127 | Register, inspect and download immutable licensed curriculum documents | implemented with local acceptance |
| OP-128 | Independently approve source content and a complete gold retrieval gate | implemented with local acceptance |
| OP-129 | Bind an exact combined curriculum pool and activate one governed assessment package | implemented with local acceptance |
| OP-130 | Version criterion metadata and separate rule assets for every hierarchy node | implemented with local acceptance |
| OP-131 | Execute frozen views and bounded cause-aware retrieval/verifier/view adaptation | implemented with local acceptance |
| OP-132 | Fit scope-bound observable diagnostics without leaking held-out or future labels | implemented with local acceptance |
| OP-133 | Create, independently approve, activate or suspend a formative selective policy | implemented with local acceptance |
| OP-134 | Route formative feedback with current calibration, monitoring, hard gates and deterministic audit sampling | implemented with local acceptance |
| OP-135 | Assign, expose and complete independent quick verification or a sampled audit | implemented with local acceptance |
| OP-136 | Correct only a sealed own review while its independent correction window is open | implemented with local acceptance |
| OP-137 | Relink exact criterion evidence under a controlled reason vocabulary | implemented with local acceptance |
| OP-138 | Approve and disable scheduled labeled monitoring with independent authority | implemented with local acceptance |
| OP-139 | Execute idempotent monitoring windows and suspend on missing, invalid or failed evidence | implemented with local acceptance |
| OP-140 | Freeze and independently approve a consented faculty study protocol and case set | implemented with local acceptance |
| OP-141 | Invite isolated study accounts, record exact consent and honor withdrawal | implemented with local acceptance |
| OP-142 | Allocate balanced study conditions without repeated case exposure | implemented with local acceptance |
| OP-143 | Collect staged study judgments with server-enforced machine/evidence visibility | implemented with local acceptance |
| OP-144 | Collect study questionnaires and report missing-data-aware burden/accuracy outcomes | implemented with local acceptance |
| OP-145 | Govern rights-scoped full-evidence export permission independently | implemented with local acceptance |
| OP-146 | Export, externally verify and replay a signed immutable evidence archive | implemented with local acceptance |
| OP-147 | Save, paginate and independently approve a pseudonymous research dataset | implemented with local acceptance |
| OP-148 | Queue, inspect and cancel a frozen offline experiment without changing academic marks | implemented with local acceptance |
| OP-149 | Run and recover a fenced research worker with retained failed attempts | implemented with local acceptance |
| OP-150 | Export course-scoped research predictions, metrics and operational denominators | implemented with local acceptance |
| OP-151 | Export all eighteen v1.4 report kinds through the common four-format interface | implemented with local acceptance |
| OP-152 | Upgrade schema four to five with backup, history preservation and rollback | implemented with local acceptance |
| OP-153 | Execute disjoint-split research comparisons and registered ablations | implemented with local acceptance |
| OP-154 | Replay historical calibrated routing against its frozen time and eligibility context | implemented with local acceptance |
| OP-155 | Benchmark declared demonstration or pinned live-model execution without substituting results | implemented with local acceptance |

## Detailed cases

### OP-01 — Create virtual environment, install requirements, run demo, serve and worker

**Actors:** server administrator. **Status:** implemented with local acceptance.

**Prerequisites:** new Windows or Linux directory

**Normal flow and expected result:** Create virtual environment, install requirements, run demo, serve and worker; sign in with generated credentials.

**Alternate, failure and boundary checks:** Spaces in path; wrong working directory; Python below 3.11; dependency unavailable; old credentials file.

**State effect:** State-changing requests append actor/time/scope evidence and commit atomically; read actions preserve historical records. Specific outcome: Create virtual environment, install requirements, run demo, serve and worker; sign in with generated credentials.

**Entry points:** GUI: Command line installation and diagnostics; application CLI: `demo`, `serve`, `worker`.

**Database / reports:** `metadata`, `users`, `audit`; No dedicated report.

**Evidence:** No direct named automated regression is asserted. Complete the declared acceptance procedure or backlog disposition; adjacent code is insufficient.

**Limits:** Installation instructions and wheel smoke evidence exist; a clean VCET-host dependency install remains acceptance.

### OP-02 — `init` creates one administrator from a prompted password and an audit event.

**Actors:** server administrator. **Status:** implemented with local acceptance.

**Prerequisites:** empty pilot database

**Normal flow and expected result:** `init` creates one administrator from a prompted password and an audit event.

**Alternate, failure and boundary checks:** Weak/mismatched password; existing administrator; unwritable path.

**State effect:** State-changing requests append actor/time/scope evidence and commit atomically; read actions preserve historical records. Specific outcome: `init` creates one administrator from a prompted password and an audit event.

**Entry points:** GUI: Command line installation and diagnostics; application CLI: `init`.

**Database / reports:** `metadata`, `users`, `audit`; No dedicated report.

**Named automated evidence:** `tests/test_cli.py::RecoveryTests.test_invalid_initial_password_does_not_leave_unusable_database`.

### OP-03 — Check an existing valid application DB without modifying it.

**Actors:** server administrator. **Status:** implemented with local acceptance.

**Prerequisites:** database verification

**Normal flow and expected result:** Check an existing valid application DB without modifying it.

**Alternate, failure and boundary checks:** Missing path must fail without creating a file; empty/foreign database; wrong schema; corrupt audit.

**State effect:** State-changing requests append actor/time/scope evidence and commit atomically; read actions preserve historical records. Specific outcome: Check an existing valid application DB without modifying it.

**Entry points:** GUI: Command line installation and diagnostics; application CLI: `check`, `schema`.

**Database / reports:** `metadata`, `users`, `audit`; No dedicated report.

**Named automated evidence:** `tests/test_cli.py::RecoveryTests.test_unrelated_sqlite_rejected`; `tests/test_audit_regressions.py::SchemaAttestationTests.test_removed_review_immutability_trigger_is_not_a_valid_snapshot`; `tests/test_audit_regressions.py::SchemaAttestationTests.test_same_name_noop_trigger_cannot_impersonate_schema_guard`; `tests/test_audit_regressions.py::SchemaAttestationTests.test_missing_worker_unique_index_is_not_a_valid_snapshot`.

### OP-04 — Login creates a random session and CSRF token

**Actors:** account holder. **Status:** implemented with local acceptance.

**Prerequisites:** correct credentials

**Normal flow and expected result:** Login creates a random session and CSRF token; state is accessible.

**Alternate, failure and boundary checks:** Wrong password, unknown username, inactive account, empty/oversized password.

**State effect:** State-changing requests append actor/time/scope evidence and commit atomically; read actions preserve historical records. Specific outcome: Login creates a random session and CSRF token; state is accessible.

**Entry points:** GUI: Sign in / Change password; API actions: `login`, `logout`, `password_change`, `state`.

**Database / reports:** `users`, `sessions`, `login_limits`, `audit`; No dedicated report.

**Named automated evidence:** `tests/test_service.py::ServiceWorkflowTests.test_persistent_session_csrf_logout`; `tests/test_web.py::WebTests.test_login_state_and_logout`.

### OP-05 — Five failures trigger the declared temporary lock and audit.

**Actors:** account holder. **Status:** implemented with local acceptance.

**Prerequisites:** repeated invalid credentials

**Normal flow and expected result:** Five failures trigger the declared temporary lock and audit.

**Alternate, failure and boundary checks:** Mixed casing; correct password during lock; later retry; username spoofing.

**State effect:** State-changing requests append actor/time/scope evidence and commit atomically; read actions preserve historical records. Specific outcome: Five failures trigger the declared temporary lock and audit.

**Entry points:** GUI: Sign in / Change password; API actions: `login`, `logout`, `password_change`, `state`.

**Database / reports:** `users`, `sessions`, `login_limits`, `audit`; No dedicated report.

**Named automated evidence:** `tests/test_service.py::ServiceWorkflowTests.test_failed_login_throttles_and_audits`.

### OP-06 — Logout revokes token

**Actors:** account holder. **Status:** implemented with local acceptance.

**Prerequisites:** active session

**Normal flow and expected result:** Logout revokes token; expired session requires sign-in.

**Alternate, failure and boundary checks:** Reuse logged-out cookie; forged/short/oversized token; malformed cookie.

**State effect:** State-changing requests append actor/time/scope evidence and commit atomically; read actions preserve historical records. Specific outcome: Logout revokes token; expired session requires sign-in.

**Entry points:** GUI: Sign in / Change password; API actions: `login`, `logout`, `password_change`, `state`.

**Database / reports:** `users`, `sessions`, `login_limits`, `audit`; No dedicated report.

**Named automated evidence:** `tests/test_web.py::WebTests.test_logout_requires_csrf_and_revokes_session`.

### OP-07 — Change password with current password

**Actors:** account holder. **Status:** implemented with local acceptance.

**Prerequisites:** authenticated user

**Normal flow and expected result:** Change password with current password; all earlier sessions become invalid.

**Alternate, failure and boundary checks:** Wrong current password, same new password, weak password, stale CSRF.

**State effect:** State-changing requests append actor/time/scope evidence and commit atomically; read actions preserve historical records. Specific outcome: Change password with current password; all earlier sessions become invalid.

**Entry points:** GUI: Sign in / Change password; API actions: `login`, `logout`, `password_change`, `state`.

**Database / reports:** `users`, `sessions`, `login_limits`, `audit`; No dedicated report.

**Named automated evidence:** `tests/test_service.py::ServiceWorkflowTests.test_password_change_revokes_all_sessions`.

### OP-08 — Create an account with an allowed single role

**Actors:** administrator. **Status:** implemented with local acceptance.

**Prerequisites:** administrator

**Normal flow and expected result:** Create an account with an allowed single role; disable/reset it and revoke sessions.

**Alternate, failure and boundary checks:** Duplicate username; unknown role; attempted administrator content access; disabling last active admin.

**State effect:** State-changing requests append actor/time/scope evidence and commit atomically; read actions preserve historical records. Specific outcome: Create an account with an allowed single role; disable/reset it and revoke sessions.

**Entry points:** GUI: Administration: users/courses/membership; API actions: `user_create`, `user_update`, `course_create`, `member_add`, `member_remove`.

**Database / reports:** `users`, `courses`, `course_members`, `sessions`, `audit`; No dedicated report.

**Named automated evidence:** `tests/test_service.py::ServiceWorkflowTests.test_admin_account_disable_revokes_session`; `tests/test_service.py::ServiceWorkflowTests.test_admin_cannot_see_or_grade_content`.

### OP-09 — Create course

**Actors:** administrator. **Status:** implemented with local acceptance.

**Prerequisites:** administrator and course

**Normal flow and expected result:** Create course; grant active non-admin membership; revoke it immediately.

**Alternate, failure and boundary checks:** Missing course/user; inactive user; administrator membership; guessed foreign-course ID.

**State effect:** State-changing requests append actor/time/scope evidence and commit atomically; read actions preserve historical records. Specific outcome: Create course; grant active non-admin membership; revoke it immediately.

**Entry points:** GUI: Administration: users/courses/membership; API actions: `user_create`, `user_update`, `course_create`, `member_add`, `member_remove`.

**Database / reports:** `users`, `courses`, `course_members`, `sessions`, `audit`; No dedicated report.

**Named automated evidence:** `tests/test_service.py::ServiceWorkflowTests.test_cross_course_response_and_report_denied`; `tests/test_service.py::ServiceWorkflowTests.test_membership_revocation_takes_effect_immediately`.

### OP-10 — Same-origin mutation with valid CSRF succeeds

**Actors:** account holder, server administrator. **Status:** implemented with local acceptance.

**Prerequisites:** authenticated browser

**Normal flow and expected result:** Same-origin mutation with valid CSRF succeeds; only permitted API actions exist.

**Alternate, failure and boundary checks:** Forged role, cross-origin request, absent CSRF, bad host, repeated JSON key, NaN, array body, >2 MB body, GET mutation.

**State effect:** State-changing requests append actor/time/scope evidence and commit atomically; read actions preserve historical records. Specific outcome: Same-origin mutation with valid CSRF succeeds; only permitted API actions exist.

**Entry points:** GUI: Every protected form; API actions: `login`, `state`.

**Database / reports:** `sessions`, `audit`; No dedicated report.

**Named automated evidence:** `tests/test_service.py::ServiceWorkflowTests.test_server_looks_up_role_preventing_forged_role`; `tests/test_web.py::WebTests.test_csrf_blocks_mutation`; `tests/test_web.py::WebTests.test_duplicate_json_fields_rejected`; `tests/test_web.py::WebTests.test_deep_json_rejected_without_server_error`.

### OP-11 — Secure cookie, host allowlist, TLS reverse proxy and loopback-only app/model endpoints work together.

**Actors:** account holder, server administrator. **Status:** implemented with local acceptance.

**Prerequisites:** departmental HTTPS host

**Normal flow and expected result:** Secure cookie, host allowlist, TLS reverse proxy and loopback-only app/model endpoints work together.

**Alternate, failure and boundary checks:** Wrong host/domain, plain HTTP, exposed model/app port, invalid certificate, Caddy environment missing.

**State effect:** State-changing requests append actor/time/scope evidence and commit atomically; read actions preserve historical records. Specific outcome: Secure cookie, host allowlist, TLS reverse proxy and loopback-only app/model endpoints work together.

**Entry points:** GUI: Every protected form; API actions: `login`, `state`; application CLI: `serve`.

**Database / reports:** `sessions`, `audit`; No dedicated report.

**Named automated evidence:** `tests/test_web.py::WebTests.test_cookie_flags`; `tests/test_web.py::WebTests.test_secure_proxy_requires_https_origin`.

### OP-12 — Recover a lost administrator password through accountable offline OS-administrator action

**Actors:** server administrator. **Status:** implemented with local acceptance.

**Prerequisites:** account holder loses only admin password

**Normal flow and expected result:** Stop application processes and verify the database. Use password-reset with the account name and recorded reason; enter and confirm a new password through the prompt. Revoke all account sessions, retain role/active state and append the recovery audit event.

**Alternate, failure and boundary checks:** Unknown username, weak/mismatched password, missing reason or invalid database must fail. Password recovery does not disable MFA or reactivate a disabled account.

**State effect:** State-changing requests append actor/time/scope evidence and commit atomically; read actions preserve historical records. Specific outcome: Authorized institution recovery restores administration without editing grade history.

**Entry points:** GUI: Offline recovery command; no unauthenticated web reset; application CLI: `password-reset`.

**Database / reports:** `users`, `sessions`, `audit`; No dedicated report.

**Named automated evidence:** `tests/test_recovery_workflows.py::RecoveryWorkflowTests.test_offline_password_recovery_revokes_sessions_unlocks_and_audits`; `tests/test_recovery_workflows.py::RecoveryWorkflowTests.test_bad_recovery_confirmation_is_atomic`; `tests/test_recovery_workflows.py::RecoveryWorkflowTests.test_password_recovery_preserves_mfa_and_disabled_state`.

**Limits:** Only an authorized local server administrator can execute recovery; this is not email self-service.

### OP-13 — Save immutable one-question draft with question, maxima, criterion IDs, CO/Bloom and evidence.

**Actors:** owner, moderator. **Status:** implemented with local acceptance.

**Prerequisites:** owner and course membership

**Normal flow and expected result:** Save immutable one-question draft with question, maxima, criterion IDs, CO/Bloom and evidence.

**Alternate, failure and boundary checks:** Missing/duplicate criterion IDs; invalid Bloom/date; maxima mismatch; nonfinite/negative values.

**State effect:** State-changing requests append actor/time/scope evidence and commit atomically; read actions preserve historical records. Specific outcome: Save immutable one-question draft with question, maxima, criterion IDs, CO/Bloom and evidence.

**Entry points:** GUI: Packages: author, approve, archive; API actions: `package_save`, `package_approve`, `package_archive`.

**Database / reports:** `packages`, `audit`; `package`, `evidence`.

**Named automated evidence:** `tests/test_service.py::ServiceWorkflowTests.test_package_invalid_inputs_are_rejected_before_save`.

### OP-14 — Save dated evidence IDs/text

**Actors:** owner, moderator. **Status:** implemented with local acceptance.

**Prerequisites:** authorized verified text

**Normal flow and expected result:** Save dated evidence IDs/text; only exam-eligible evidence enters retrieval.

**Alternate, failure and boundary checks:** Future source date, duplicate evidence ID, empty source, incorrect passage.

**State effect:** State-changing requests append actor/time/scope evidence and commit atomically; read actions preserve historical records. Specific outcome: Save dated evidence IDs/text; only exam-eligible evidence enters retrieval.

**Entry points:** GUI: Packages: author, approve, archive; API actions: `package_save`, `package_approve`, `package_archive`.

**Database / reports:** `packages`, `audit`; `package`, `evidence`.

**Named automated evidence:** `tests/test_engine.py::EngineAdversarialTests.test_future_source_excluded`; `tests/test_engine.py::EngineAdversarialTests.test_all_future_sources_stop_scoring`.

### OP-15 — Save explicit membership triangles, full rule table and dimension hierarchy

**Actors:** owner, moderator. **Status:** implemented with local acceptance.

**Prerequisites:** package fuzzy assets

**Normal flow and expected result:** Save explicit membership triangles, full rule table and dimension hierarchy; record the exact config.

**Alternate, failure and boundary checks:** Missing cell, malformed triangle, unknown dimension, non-monotone table, invalid bootstrap count.

**State effect:** State-changing requests append actor/time/scope evidence and commit atomically; read actions preserve historical records. Specific outcome: Save explicit membership triangles, full rule table and dimension hierarchy; record the exact config.

**Entry points:** GUI: Packages: author, approve, archive; API actions: `package_save`, `package_approve`, `package_archive`.

**Database / reports:** `packages`, `audit`; `package`, `evidence`.

**Named automated evidence:** `tests/test_service.py::ServiceWorkflowTests.test_fuzzy_assets_materialized_and_author_cannot_approve`; `tests/test_service.py::ServiceWorkflowTests.test_invalid_custom_fuzzy_config_rejected`.

### OP-16 — Approve the exact immutable digest

**Actors:** owner, moderator. **Status:** implemented with local acceptance.

**Prerequisites:** draft and independent moderator

**Normal flow and expected result:** Approve the exact immutable digest; package becomes eligible for input.

**Alternate, failure and boundary checks:** Author approval, client `teacher_approved` spoof, wrong role/course, approval while paused or already approved.

**State effect:** State-changing requests append actor/time/scope evidence and commit atomically; read actions preserve historical records. Specific outcome: Approve the exact immutable digest; package becomes eligible for input.

**Entry points:** GUI: Packages: author, approve, archive; API actions: `package_save`, `package_approve`, `package_archive`.

**Database / reports:** `packages`, `audit`; `package`, `evidence`.

**Named automated evidence:** `tests/test_service.py::ServiceWorkflowTests.test_fuzzy_assets_materialized_and_author_cannot_approve`.

### OP-17 — Archive package

**Actors:** owner, moderator. **Status:** implemented with local acceptance.

**Prerequisites:** author-owned package

**Normal flow and expected result:** Archive package; preserve historical answers and prevent new input.

**Alternate, failure and boundary checks:** Editing saved content; deleting package; archive someone else's package; new submission to archive.

**State effect:** State-changing requests append actor/time/scope evidence and commit atomically; read actions preserve historical records. Specific outcome: Archive package; preserve historical answers and prevent new input.

**Entry points:** GUI: Packages: author, approve, archive; API actions: `package_save`, `package_approve`, `package_archive`.

**Database / reports:** `packages`, `audit`; `package`, `evidence`.

**Named automated evidence:** `tests/test_service.py::ServiceWorkflowTests.test_database_immutability_and_archival`.

### OP-18 — Reject a draft assessment package with reason and preserve its immutable content

**Actors:** owner, moderator. **Status:** implemented with local acceptance.

**Prerequisites:** draft discovered defective

**Normal flow and expected result:** Independent moderator rejects an unapproved draft with mandatory reason. Retain package rejection history and archive the rejected immutable package. Owner submits a new version for independent approval.

**Alternate, failure and boundary checks:** Self rejection or approval conflict, already approved/archived package and wrong course must fail. Client cannot reopen rejected content or overwrite rejection reason.

**State effect:** State-changing requests append actor/time/scope evidence and commit atomically; read actions preserve historical records. Specific outcome: Submit revised draft for approval; retain old draft and explicit rejection rationale.

**Entry points:** GUI: Packages: reject draft and inspect history; API actions: `package_reject`, `package_save`, `package_approve`.

**Database / reports:** `packages`, `package_review_events`, `audit`; `package`, `evidence`.

**Named automated evidence:** `tests/test_recovery_workflows.py::RecoveryWorkflowTests.test_rejection_retains_immutable_version_reason_and_all_report_formats`; `tests/test_recovery_workflows.py::RecoveryWorkflowTests.test_rejection_authorization_empty_reason_and_stale_outcome`.

### OP-19 — Upload, scan, parse/OCR, inspect confidence and retain page provenance and parser version.

**Actors:** owner, operator. **Status:** implemented with local acceptance.

**Prerequisites:** scanned source or answer

**Normal flow and expected result:** Upload, scan, parse/OCR, inspect confidence and retain page provenance and parser version.

**Alternate, failure and boundary checks:** Malware, encrypted/oversized PDF, low OCR, multilingual handwriting, diagram.

**State effect:** State-changing requests append actor/time/scope evidence and commit atomically; read actions preserve historical records. Specific outcome: Upload, scan, parse/OCR, inspect confidence and retain page provenance and parser version.

**Entry points:** GUI: Original answers: upload, OCR, draft, verify, inspect; API actions: `ingestion_upload`, `ingestion_ocr`, `ingestion_draft`, `ingestion_verify`, `document_download`.

**Database / reports:** `ingestion_documents`, `ingestion_pages`, `ingestion_drafts`, `ingestion_ocr_runs`, `ingestion_verifications`, `responses`; `ingestion_register`, `transcription_audit`.

**Named automated evidence:** `tests/test_ingestion.py::IngestionTests.test_actual_png_ocr_preserves_hash_and_word_confidence`; `tests/test_ingestion.py::IngestionTests.test_actual_scanned_pdf_render_and_ocr`.

**Limits:** This supports answer originals; automatic curriculum-source licensing/chunking is not supplied. No universal malware detection or handwriting recognition is claimed.

### OP-20 — Author per-level descriptors, accepted alternatives, misconception IDs, criticality and source anchors.

**Actors:** owner, independent moderator, analyst. **Status:** implemented with local acceptance.

**Prerequisites:** Faculty approve criterion maxima, descriptors, alternatives, misconception IDs, criticality, exact anchors, dimensions and rule meanings.

**Normal flow and expected result:** Save validated rubric metadata and schema-2 per-node 5-by-5 rule assets through advanced package configuration. Execute separate original first-stage and final-stage matrices; retain every rule activation, version and digest. Use local-precision-50 Decimal ordinal/analytic arithmetic and preserve exact decimal mark strings.

**Alternate, failure and boundary checks:** Unknown criterion/evidence ID; invalid offset; missing/extra node; duplicate leaf; nonmonotone/incomplete table; invalid schema version; inconsistent maxima.

**State effect:** New immutable package version and approved configuration drive new result traces; historical packages and human decisions remain unchanged.

**Entry points:** GUI: Packages: advanced rubric/fuzzy JSON; response numerical trace; API actions: `package_save`, `package_approve`.

**Database / reports:** `packages`, `results`, `audit`; `package`, `criterion`, `research`.

**Named automated evidence:** `tests/test_v14_method.py::OriginalDissertationGoldenTests.test_every_crisp_cell_of_both_original_matrices`; `tests/test_v14_method.py::OriginalDissertationGoldenTests.test_node_asset_completeness_versions_and_monotonicity`; `tests/test_v14_method.py::OriginalDissertationGoldenTests.test_original_two_tables_and_printed_degree_vectors`; `tests/test_v14_method.py::AdaptiveControlTests.test_source_anchors_misconception_ids_and_effective_end`; `tests/test_v14_diagnostics.py::RobustPossibilityTests.test_decimal_analytic_arithmetic_is_independent_of_global_context`.

**Limits:** Misconception IDs are authored metadata, not an automatically validated taxonomy. Numerical golden values are illustrative dissertation arithmetic, not real model performance.

Historical identifier retained. Current operational detail: OP-130.

### OP-21 — Submit pseudonymous candidate/typed answer

**Actors:** operator. **Status:** implemented with local acceptance.

**Prerequisites:** approved package and operator

**Normal flow and expected result:** Submit pseudonymous candidate/typed answer; preserve exact text and whitespace; assign stable ID.

**Alternate, failure and boundary checks:** Invalid code, NUL, over-20,000 characters, wrong package/course, paused course.

**State effect:** State-changing requests append actor/time/scope evidence and commit atomically; read actions preserve historical records. Specific outcome: Submit pseudonymous candidate/typed answer; preserve exact text and whitespace; assign stable ID.

**Entry points:** GUI: Intake: typed/CSV, withdrawal, corrected replacement; API actions: `submit`, `import_csv`, `withdraw`, `response_replace`.

**Database / reports:** `responses`, `response_replacements`, `audit`; `provisional`, `release_history`.

**Named automated evidence:** `tests/test_service.py::ServiceWorkflowTests.test_answer_exact_whitespace_preserved_and_blank_allowed`.

### OP-22 — Submit `verified_transcription` only with explicit true verification.

**Actors:** operator. **Status:** implemented with local acceptance.

**Prerequisites:** paper answer verified by operator

**Normal flow and expected result:** Submit `verified_transcription` only with explicit true verification.

**Alternate, failure and boundary checks:** False/string confirmation; unknown source type; unverifiable diagram transcription.

**State effect:** State-changing requests append actor/time/scope evidence and commit atomically; read actions preserve historical records. Specific outcome: Submit `verified_transcription` only with explicit true verification.

**Entry points:** GUI: Intake: typed/CSV, withdrawal, corrected replacement; API actions: `submit`, `import_csv`, `withdraw`, `response_replace`.

**Database / reports:** `responses`, `response_replacements`, `audit`; `provisional`, `release_history`.

**Named automated evidence:** `tests/test_service.py::ServiceWorkflowTests.test_transcription_must_be_confirmed`.

### OP-23 — Repeat same operator key and identical content

**Actors:** operator. **Status:** implemented with local acceptance.

**Prerequisites:** uncertain network submission outcome

**Normal flow and expected result:** Repeat same operator key and identical content; receive original ID without duplicate.

**Alternate, failure and boundary checks:** Same key changed answer/package; duplicate candidate with a different key; different operators.

**State effect:** State-changing requests append actor/time/scope evidence and commit atomically; read actions preserve historical records. Specific outcome: Repeat same operator key and identical content; receive original ID without duplicate.

**Entry points:** GUI: Intake: typed/CSV, withdrawal, corrected replacement; API actions: `submit`, `import_csv`, `withdraw`, `response_replace`.

**Database / reports:** `responses`, `response_replacements`, `audit`; `provisional`, `release_history`.

**Named automated evidence:** `tests/test_service.py::ServiceWorkflowTests.test_submit_idempotency_and_conflict`; `tests/test_service.py::ServiceWorkflowTests.test_duplicate_candidate_has_no_second_response`.

### OP-24 — Import 1–1000 rows transactionally, preserving multiline quoted answers and matching duplicates.

**Actors:** operator. **Status:** implemented with local acceptance.

**Prerequisites:** exact five-column UTF-8 CSV

**Normal flow and expected result:** Import 1–1000 rows transactionally, preserving multiline quoted answers and matching duplicates.

**Alternate, failure and boundary checks:** Extra/missing/duplicate columns, malformed quotes, repeated keys/candidates, invalid later row, BOM, invalid flag.

**State effect:** State-changing requests append actor/time/scope evidence and commit atomically; read actions preserve historical records. Specific outcome: Import 1–1000 rows transactionally, preserving multiline quoted answers and matching duplicates.

**Entry points:** GUI: Intake: typed/CSV, withdrawal, corrected replacement; API actions: `submit`, `import_csv`, `withdraw`, `response_replace`.

**Database / reports:** `responses`, `response_replacements`, `audit`; `provisional`, `release_history`.

**Named automated evidence:** `tests/test_service.py::ServiceWorkflowTests.test_csv_import_atomic_rollback`; `tests/test_service.py::ServiceWorkflowTests.test_csv_import_multiline_and_idempotent`; `tests/test_service.py::ServiceWorkflowTests.test_csv_rejects_extra_columns_and_repeated_keys`.

### OP-25 — Withdraw with reason and submit a linked corrected replacement for the same candidate/package.

**Actors:** operator. **Status:** implemented with local acceptance.

**Prerequisites:** wrong accepted answer before release

**Normal flow and expected result:** Withdraw with reason and submit a linked corrected replacement for the same candidate/package.

**Alternate, failure and boundary checks:** Replacing released record, losing original trace, duplicate current replacement, stale revision.

**State effect:** State-changing requests append actor/time/scope evidence and commit atomically; read actions preserve historical records. Specific outcome: Withdraw with reason and submit a linked corrected replacement for the same candidate/package.

**Entry points:** GUI: Intake: typed/CSV, withdrawal, corrected replacement; API actions: `submit`, `import_csv`, `withdraw`, `response_replace`.

**Database / reports:** `responses`, `response_replacements`, `audit`; `provisional`, `release_history`.

**Named automated evidence:** `tests/test_service.py::ServiceWorkflowTests.test_withdrawn_response_replacement_retains_history_and_is_idempotent`; `tests/test_service.py::ServiceWorkflowTests.test_concurrent_replacement_has_one_active_response`.

### OP-26 — Identify affected cohort and create approved reassessment without silent mark overwrite.

**Actors:** operator. **Status:** partial with explicit limits.

**Prerequisites:** source/rubric defect after multiple submissions

**Normal flow and expected result:** Identify affected cohort and create approved reassessment without silent mark overwrite.

**Alternate, failure and boundary checks:** Mixing corrected rubric with old machine traces; silently changing already released cohort.

**State effect:** State-changing requests append actor/time/scope evidence and commit atomically; read actions preserve historical records. Specific outcome: Identify affected cohort and create approved reassessment without silent mark overwrite.

**Entry points:** GUI: Intake: typed/CSV, withdrawal, corrected replacement; API actions: `submit`, `import_csv`, `withdraw`, `response_replace`.

**Database / reports:** `responses`, `response_replacements`, `audit`; `provisional`, `release_history`.

**Named automated evidence:** `tests/test_workflow.py::WorkflowTests.test_issue_package_scope_withholds_all_releases_and_stales_export`; `tests/test_workflow.py::WorkflowTests.test_response_issue_scope_does_not_hold_other_candidates`; `tests/test_workflow.py::WorkflowTests.test_issue_cancels_inflight_worker_and_fences_result`.

**Limits:** Workflow issues now freeze scope and withhold released cohort; approved replacement linkage exists. Automatic bulk identity/package migration and transfer of prior marks remain unimplemented.

### OP-27 — Enqueue exactly one job, then worker claims it and records attempt/lease.

**Actors:** operator, worker, analyst. **Status:** implemented with local acceptance.

**Prerequisites:** submitted response

**Normal flow and expected result:** Enqueue exactly one job, then worker claims it and records attempt/lease.

**Alternate, failure and boundary checks:** Duplicate enqueue, wrong state, concurrent workers, paused course.

**State effect:** State-changing requests append actor/time/scope evidence and commit atomically; read actions preserve historical records. Specific outcome: Enqueue exactly one job, then worker claims it and records attempt/lease.

**Entry points:** GUI: Queue / response details / research CLI; API actions: `enqueue`, `retry`, `recover`, `replay`; application CLI: `worker`.

**Database / reports:** `jobs`, `results`, `responses`, `audit`; `provisional`, `errors`, `research`.

**Named automated evidence:** `tests/test_service.py::ServiceWorkflowTests.test_two_workers_do_not_claim_same_job`.

### OP-28 — Obtain configured model digest, make bounded structured views and retain provenance.

**Actors:** operator, worker, analyst. **Status:** implemented with local acceptance.

**Prerequisites:** selected approved Ollama model

**Normal flow and expected result:** Obtain configured model digest, make bounded structured views and retain provenance.

**Alternate, failure and boundary checks:** Model absent, wrong expected digest, timeout, connection refused, external URL, malformed JSON.

**State effect:** State-changing requests append actor/time/scope evidence and commit atomically; read actions preserve historical records. Specific outcome: Obtain configured model digest, make bounded structured views and retain provenance.

**Entry points:** GUI: Queue / response details / research CLI; API actions: `enqueue`, `retry`, `recover`, `replay`.

**Database / reports:** `jobs`, `results`, `responses`, `audit`; `provisional`, `errors`, `research`.

**Named automated evidence:** `tests/test_engine.py::OllamaTransportTests.test_real_http_contract_with_local_fixture_server`; `tests/test_engine.py::OllamaTransportTests.test_mismatched_model_and_tool_messages_rejected`.

### OP-29 — Retrieve deterministic scoped BM25 passages using criterion query and effective date.

**Actors:** operator, worker, analyst. **Status:** implemented with local acceptance.

**Prerequisites:** package evidence

**Normal flow and expected result:** Retrieve deterministic scoped BM25 passages using criterion query and effective date.

**Alternate, failure and boundary checks:** Cross-course or future evidence, no relevant passage, tied ranks.

**State effect:** State-changing requests append actor/time/scope evidence and commit atomically; read actions preserve historical records. Specific outcome: Retrieve deterministic scoped BM25 passages using criterion query and effective date.

**Entry points:** GUI: Queue / response details / research CLI; API actions: `enqueue`, `retry`, `recover`, `replay`.

**Database / reports:** `jobs`, `results`, `responses`, `audit`; `provisional`, `errors`, `research`.

**Named automated evidence:** `tests/test_retrieval.py::RetrievalTests.test_default_bm25_unchanged`; `tests/test_retrieval.py::RetrievalTests.test_rrf_matches_hand_calculation`; `tests/test_retrieval.py::RetrievalTests.test_hybrid_excludes_future_from_network_and_ranking`.

### OP-30 — Validate closed schema, criterion IDs, finite simplex, exact text/offsets and evidence IDs.

**Actors:** operator, worker, analyst. **Status:** implemented with local acceptance.

**Prerequisites:** model response

**Normal flow and expected result:** Validate closed schema, criterion IDs, finite simplex, exact text/offsets and evidence IDs.

**Alternate, failure and boundary checks:** Fabricated span/ID, invalid sums, unknown field, wrong ordinal count, contradictory structure.

**State effect:** State-changing requests append actor/time/scope evidence and commit atomically; read actions preserve historical records. Specific outcome: Validate closed schema, criterion IDs, finite simplex, exact text/offsets and evidence IDs.

**Entry points:** GUI: Queue / response details / research CLI; API actions: `enqueue`, `retry`, `recover`, `replay`.

**Database / reports:** `jobs`, `results`, `responses`, `audit`; `provisional`, `errors`, `research`.

**Named automated evidence:** `tests/test_engine.py::EngineAdversarialTests.test_bad_probability_vectors_rejected_no_silent_normalization`; `tests/test_engine.py::EngineAdversarialTests.test_fabricated_evidence_id_rejected`; `tests/test_engine.py::EngineAdversarialTests.test_invalid_span_offsets_rejected`.

### OP-31 — Obtain separately pinned semantic support/contradiction advice for exact citations

**Actors:** operator, worker, analyst. **Status:** implemented with local acceptance.

**Prerequisites:** structurally valid citation

**Normal flow and expected result:** Validate exact citation spans and request a separately pinned semantic support/contradiction assessment. Retain the advisory verdict and withhold machine marks when support is unknown, contradictory or unavailable.

**Alternate, failure and boundary checks:** Irrelevant but exact quotation, subtle contradiction, unsupported conclusion.

**State effect:** Retain the semantic observation in the machine trace; unsupported or failed advice cannot become an official mark.

**Entry points:** GUI: Queue / response details / research CLI; API actions: `enqueue`, `retry`, `recover`, `replay`.

**Database / reports:** `jobs`, `results`, `responses`, `audit`; `provisional`, `errors`, `research`.

**Named automated evidence:** `tests/test_retrieval.py::RetrievalTests.test_semantic_unknown_withholds_all_machine_marks`; `tests/test_retrieval.py::RetrievalTests.test_semantic_contradiction_withholds_all_machine_marks`.

**Limits:** A model advisory verdict is not proven entailment; labeled semantic accuracy and false-support rates remain pending.

### OP-32 — Compute deterministic bounded analytic expectation and sum.

**Actors:** operator, worker, analyst. **Status:** implemented with local acceptance.

**Prerequisites:** valid criterion distributions

**Normal flow and expected result:** Compute deterministic bounded analytic expectation and sum.

**Alternate, failure and boundary checks:** NaN/Infinity, negative/out-of-range values, model prose prescribing total.

**State effect:** State-changing requests append actor/time/scope evidence and commit atomically; read actions preserve historical records. Specific outcome: Compute deterministic bounded analytic expectation and sum.

**Entry points:** GUI: Queue / response details / research CLI; API actions: `enqueue`, `retry`, `recover`, `replay`.

**Database / reports:** `jobs`, `results`, `responses`, `audit`; `provisional`, `errors`, `research`.

**Named automated evidence:** `tests/test_engine.py::EngineAdversarialTests.test_analytic_and_fuzzy_scores_are_separate`; `tests/test_engine.py::EngineAdversarialTests.test_macro_maxima_are_weighted`.

### OP-33 — Compute declared max-min DM, hierarchy, linguistic support, ambiguity and fuzzy mark.

**Actors:** operator, worker, analyst. **Status:** implemented with local acceptance.

**Prerequisites:** approved fuzzy config

**Normal flow and expected result:** Compute declared max-min DM, hierarchy, linguistic support, ambiguity and fuzzy mark.

**Alternate, failure and boundary checks:** Zero support, endpoints/singletons, invalid config, reordered view list, seed changes.

**State effect:** State-changing requests append actor/time/scope evidence and commit atomically; read actions preserve historical records. Specific outcome: Compute declared max-min DM, hierarchy, linguistic support, ambiguity and fuzzy mark.

**Entry points:** GUI: Queue / response details / research CLI; API actions: `enqueue`, `retry`, `recover`, `replay`.

**Database / reports:** `jobs`, `results`, `responses`, `audit`; `provisional`, `errors`, `research`.

**Named automated evidence:** `tests/test_engine.py::FuzzyNumericalTests.test_geometry_against_independent_midpoint_reference`; `tests/test_engine.py::FuzzyNumericalTests.test_complete_rule_table_and_all_crisp_pairs`; `tests/test_engine.py::FuzzyNumericalTests.test_bootstrap_view_permutation_invariance`.

### OP-34 — Preserve diagnostic trace or failure

**Actors:** operator, worker, analyst. **Status:** implemented with local acceptance.

**Prerequisites:** uncertain/invalid engine output

**Normal flow and expected result:** Preserve diagnostic trace or failure; require human review; never publish zero by default.

**Alternate, failure and boundary checks:** Malformed result, absent marks, injected answer, unavailable model, non-null unvalidated calibrated probability.

**State effect:** State-changing requests append actor/time/scope evidence and commit atomically; read actions preserve historical records. Specific outcome: Preserve diagnostic trace or failure; require human review; never publish zero by default.

**Entry points:** GUI: Queue / response details / research CLI; API actions: `enqueue`, `retry`, `recover`, `replay`.

**Database / reports:** `jobs`, `results`, `responses`, `audit`; `provisional`, `errors`, `research`.

**Named automated evidence:** `tests/test_service.py::ServiceWorkflowTests.test_diagnostic_abstention_retains_trace`; `tests/test_service.py::ServiceWorkflowTests.test_invalid_engine_result_never_publishes`.

### OP-35 — Explicitly retry new attempt

**Actors:** operator, worker, analyst. **Status:** implemented with local acceptance.

**Prerequisites:** failed response without reviews

**Normal flow and expected result:** Explicitly retry new attempt; preserve earlier failure; manual review remains possible.

**Alternate, failure and boundary checks:** Retrying queued/running/adjudicated response; retry after human marking begins.

**State effect:** State-changing requests append actor/time/scope evidence and commit atomically; read actions preserve historical records. Specific outcome: Explicitly retry new attempt; preserve earlier failure; manual review remains possible.

**Entry points:** GUI: Queue / response details / research CLI; API actions: `enqueue`, `retry`, `recover`, `replay`.

**Database / reports:** `jobs`, `results`, `responses`, `audit`; `provisional`, `errors`, `research`.

**Named automated evidence:** `tests/test_service.py::ServiceWorkflowTests.test_failed_provider_preserves_error_retry_and_manual_fallback`; `tests/test_service.py::ServiceWorkflowTests.test_machine_cannot_rerun_after_human_marking_starts`.

### OP-36 — Recover expired attempt and retry

**Actors:** operator, worker, analyst. **Status:** implemented with local acceptance.

**Prerequisites:** expired running lease

**Normal flow and expected result:** Recover expired attempt and retry; stale original worker cannot commit over newer work.

**Alternate, failure and boundary checks:** Recovery before expiry, double recovery, late completion, withdrawal while running.

**State effect:** State-changing requests append actor/time/scope evidence and commit atomically; read actions preserve historical records. Specific outcome: Recover expired attempt and retry; stale original worker cannot commit over newer work.

**Entry points:** GUI: Queue / response details / research CLI; API actions: `enqueue`, `retry`, `recover`, `replay`.

**Database / reports:** `jobs`, `results`, `responses`, `audit`; `provisional`, `errors`, `research`.

**Named automated evidence:** `tests/test_service.py::ServiceWorkflowTests.test_expired_lease_recovery_fences_stale_result`.

### OP-37 — Fit frozen calibration and conformal artifacts on approved separated data.

**Actors:** operator, worker, analyst. **Status:** implemented with local acceptance.

**Prerequisites:** real governed labels

**Normal flow and expected result:** Fit frozen calibration and conformal artifacts on approved separated data.

**Alternate, failure and boundary checks:** Student/exam leakage, calibration/test contamination, insufficient finite-sample rank, wrong target/model.

**State effect:** State-changing requests append actor/time/scope evidence and commit atomically; read actions preserve historical records. Specific outcome: Fit frozen calibration and conformal artifacts on approved separated data.

**Entry points:** GUI: Queue / response details / research CLI; API actions: `enqueue`, `retry`, `recover`, `replay`.

**Database / reports:** `jobs`, `results`, `responses`, `audit`; `provisional`, `errors`, `research`.

**Named automated evidence:** `tests/test_experiments.py::ExperimentTests.test_student_leakage`; `tests/test_experiments.py::ExperimentTests.test_answer_leakage`; `tests/test_experiments.py::ExperimentTests.test_exam_leakage`; `tests/test_engine.py::FuzzyNumericalTests.test_conformal_insufficient_rank_gives_full_range`.

### OP-38 — Choose auto-accept, quick-verify or full review with cause-aware retry and monitored limits.

**Actors:** operator, owner, result worker. **Status:** partial with explicit limits.

**Prerequisites:** A current approved policy and successful compatible result exist; calibrated evidence, health and course/source eligibility are current.

**Normal flow and expected result:** Route automatically after stored result or request an idempotent policy/response route explicitly. Choose AUTO_ACCEPT, AUDIT_REVIEW, QUICK_VERIFY or FULL_REVIEW and freeze probability, interval, policy/context hashes and reasons. Expose separately labeled formative feedback only while its current eligibility remains valid.

**Alternate, failure and boundary checks:** Summative context, boundary crossing, missing/stale calibration or monitor, source issue, unsafe flag, appeal/withdrawal, expired policy, reused idempotency key with different parameters.

**State effect:** Append immutable selective_routes and separately projected formative outcomes; official response status, mark and release timestamp remain unchanged.

**Entry points:** GUI: Formative feedback: route action and route history; API actions: `selective_route`.

**Database / reports:** `selective_routes`, `selective_policies`, `selective_policy_events`, `governance_assets`, `governance_windows`, `assurance_monitor_runs`, `responses`, `results`, `audit`; `selective_routes`.

**Named automated evidence:** `tests/test_selective.py::SelectiveTests.test_operational_autoaccept_and_deterministic_audit`; `tests/test_selective.py::SelectiveTests.test_quick_route_keeps_official_response_untouched`; `tests/test_selective.py::SelectiveTests.test_summative_never_autoaccepts`; `tests/test_selective.py::SelectiveTests.test_consequential_interval_boundary_forces_full`; `tests/test_selective.py::SelectiveTests.test_missing_or_stale_monitor_blocks_route`; `tests/test_selective.py::SelectiveTests.test_stale_routing_version_and_idempotency`.

**Limits:** All three selective branches and bounded adaptation are executable for governed formative use; summative official review/moderation/release remains independent. No autonomous summative publication or empirically guaranteed threshold is claimed. See OP-131 and OP-133–OP-135.

Historical identifier retained. Current operational detail: OP-134.

### OP-39 — Independently enter all criterion marks, reconciled total, reason and feedback.

**Actors:** reviewer, moderator, release. **Status:** implemented with local acceptance.

**Prerequisites:** reviewer and eligible response

**Normal flow and expected result:** Independently enter all criterion marks, reconciled total, reason and feedback.

**Alternate, failure and boundary checks:** Missing/duplicate criterion, nonfinite/out-of-range total, sum mismatch, queued/running response, wrong course.

**State effect:** State-changing requests append actor/time/scope evidence and commit atomically; read actions preserve historical records. Specific outcome: Independently enter all criterion marks, reconciled total, reason and feedback.

**Entry points:** GUI: Review / adjudicate / release; API actions: `review`, `adjudicate`, `release`.

**Database / reports:** `reviews`, `decisions`, `responses`, `audit`; `moderation`, `criterion`, `marks`, `feedback`.

**Named automated evidence:** `tests/test_service.py::ServiceWorkflowTests.test_review_marks_validate_finite_bounds_sum_and_ids`.

### OP-40 — Machine and other review values are concealed until own independent submission.

**Actors:** reviewer, moderator, release. **Status:** implemented with local acceptance.

**Prerequisites:** unsubmitted independent reviewer

**Normal flow and expected result:** Machine and other review values are concealed until own independent submission.

**Alternate, failure and boundary checks:** Direct state/report/replay route, appeal history leak, moderator serving as reviewer.

**State effect:** State-changing requests append actor/time/scope evidence and commit atomically; read actions preserve historical records. Specific outcome: Machine and other review values are concealed until own independent submission.

**Entry points:** GUI: Review / adjudicate / release; API actions: `review`, `adjudicate`, `release`.

**Database / reports:** `reviews`, `decisions`, `responses`, `audit`; `moderation`, `criterion`, `marks`, `feedback`.

**Named automated evidence:** `tests/test_service.py::ServiceWorkflowTests.test_blind_independent_review_state_and_exports`; `tests/test_integrations.py::IntegrationTests.test_formal_appeal_reason_does_not_disclose_prior_mark_to_blind_reviewers`.

### OP-41 — Second distinct account submits review

**Actors:** reviewer, moderator, release. **Status:** implemented with local acceptance.

**Prerequisites:** one completed review

**Normal flow and expected result:** Second distinct account submits review; same reviewer cannot count twice; exactly two before adjudication.

**Alternate, failure and boundary checks:** Duplicate account, third review, stale browser revision, concurrent submissions.

**State effect:** State-changing requests append actor/time/scope evidence and commit atomically; read actions preserve historical records. Specific outcome: Second distinct account submits review; same reviewer cannot count twice; exactly two before adjudication.

**Entry points:** GUI: Review / adjudicate / release; API actions: `review`, `adjudicate`, `release`.

**Database / reports:** `reviews`, `decisions`, `responses`, `audit`; `moderation`, `criterion`, `marks`, `feedback`.

**Named automated evidence:** `tests/test_service.py::ServiceWorkflowTests.test_review_revision_conflict_prevents_stale_write`.

### OP-42 — Non-reviewing moderator adjudicates bounded final mark with mandatory reason/feedback.

**Actors:** reviewer, moderator, release. **Status:** implemented with local acceptance.

**Prerequisites:** two reviews

**Normal flow and expected result:** Non-reviewing moderator adjudicates bounded final mark with mandatory reason/feedback.

**Alternate, failure and boundary checks:** Prior review by moderator; one review only; wrong cycle; invalid mark; appeal through wrong action.

**State effect:** State-changing requests append actor/time/scope evidence and commit atomically; read actions preserve historical records. Specific outcome: Non-reviewing moderator adjudicates bounded final mark with mandatory reason/feedback.

**Entry points:** GUI: Review / adjudicate / release; API actions: `review`, `adjudicate`, `release`.

**Database / reports:** `reviews`, `decisions`, `responses`, `audit`; `moderation`, `criterion`, `marks`, `feedback`.

**Named automated evidence:** `tests/test_service.py::ServiceWorkflowTests.test_moderator_cannot_adjudicate_own_review`.

### OP-43 — Separate release officer releases current-cycle decision

**Actors:** reviewer, moderator, release. **Status:** implemented with local acceptance.

**Prerequisites:** adjudicated response

**Normal flow and expected result:** Separate release officer releases current-cycle decision; official report gains the mark.

**Alternate, failure and boundary checks:** Reviewer/operator release, release before adjudication, paused course, stale revision, self-marking/release.

**State effect:** State-changing requests append actor/time/scope evidence and commit atomically; read actions preserve historical records. Specific outcome: Separate release officer releases current-cycle decision; official report gains the mark.

**Entry points:** GUI: Review / adjudicate / release; API actions: `review`, `adjudicate`, `release`.

**Database / reports:** `reviews`, `decisions`, `responses`, `audit`; `moderation`, `criterion`, `marks`, `feedback`.

**Named automated evidence:** `tests/test_service.py::ServiceWorkflowTests.test_machine_result_requires_two_humans_and_release`.

### OP-44 — Operator opens appeal with reason

**Actors:** operator, reviewer, moderator, release. **Status:** implemented with local acceptance.

**Prerequisites:** released response

**Normal flow and expected result:** Operator opens appeal with reason; current official value is withheld until new release while historical decision remains.

**Alternate, failure and boundary checks:** Appeal before release, duplicate open appeal, silent final-mark overwrite.

**State effect:** State-changing requests append actor/time/scope evidence and commit atomically; read actions preserve historical records. Specific outcome: Operator opens appeal with reason; current official value is withheld until new release while historical decision remains.

**Entry points:** GUI: Appeals and fresh review; API actions: `appeal`, `review`, `resolve_appeal`, `release`.

**Database / reports:** `appeals`, `reviews`, `decisions`, `responses`, `audit`; `appeals`, `release_history`.

**Named automated evidence:** `tests/test_service.py::ServiceWorkflowTests.test_appeal_requires_new_cycle_reviews_and_new_moderator`.

### OP-45 — Two new cycle reviews, new independent moderator, resolution and separate revised release.

**Actors:** operator, reviewer, moderator, release. **Status:** implemented with local acceptance.

**Prerequisites:** open appeal

**Normal flow and expected result:** Two new cycle reviews, new independent moderator, resolution and separate revised release.

**Alternate, failure and boundary checks:** Previous adjudicator acts as appeal reviewer/moderator; zero/one fresh review; wrong cycle.

**State effect:** State-changing requests append actor/time/scope evidence and commit atomically; read actions preserve historical records. Specific outcome: Two new cycle reviews, new independent moderator, resolution and separate revised release.

**Entry points:** GUI: Appeals and fresh review; API actions: `appeal`, `review`, `resolve_appeal`, `release`.

**Database / reports:** `appeals`, `reviews`, `decisions`, `responses`, `audit`; `appeals`, `release_history`.

**Named automated evidence:** `tests/test_service.py::ServiceWorkflowTests.test_appeal_requires_new_cycle_reviews_and_new_moderator`.

### OP-46 — Withdrawal records reason, cancels live work and retains original history.

**Actors:** operator. **Status:** implemented with local acceptance.

**Prerequisites:** erroneous unadjudicated response

**Normal flow and expected result:** Withdrawal records reason, cancels live work and retains original history.

**Alternate, failure and boundary checks:** Withdrawing adjudicated/released/appeal/previously withdrawn response; late worker commit.

**State effect:** State-changing requests append actor/time/scope evidence and commit atomically; read actions preserve historical records. Specific outcome: Withdrawal records reason, cancels live work and retains original history.

**Entry points:** GUI: Withdraw response; API actions: `withdraw`.

**Database / reports:** `responses`, `jobs`, `audit`; `provisional`.

**Named automated evidence:** `tests/test_service.py::ServiceWorkflowTests.test_withdraw_cancels_queue_and_retains_response`; `tests/test_service.py::ServiceWorkflowTests.test_released_result_cannot_be_withdrawn`.

### OP-47 — Pause course

**Actors:** owner, moderator. **Status:** implemented with local acceptance.

**Prerequisites:** owner/moderator with reason

**Normal flow and expected result:** Pause course; prevent new claims and consequential grading/release; retain readable history.

**Alternate, failure and boundary checks:** Unauthorized pause, empty reason, queued work, running completion, attempting release while paused.

**State effect:** State-changing requests append actor/time/scope evidence and commit atomically; read actions preserve historical records. Specific outcome: Pause course; prevent new claims and consequential grading/release; retain readable history.

**Entry points:** GUI: Course pause policy; API actions: `policy`.

**Database / reports:** `policies`, `audit`; `audit`.

**Named automated evidence:** `tests/test_service.py::ServiceWorkflowTests.test_policy_pause_blocks_claims_and_marking`.

### OP-48 — Reassign conflict-free reviewer, expire assignment, record conflict and escalation.

**Actors:** reviewer, moderator. **Status:** partial with explicit limits.

**Prerequisites:** reviewer conflict or unavailable staff

**Normal flow and expected result:** Reassign conflict-free reviewer, expire assignment, record conflict and escalation.

**Alternate, failure and boundary checks:** All eligible moderators previously involved; absent staff; shared account.

**State effect:** State-changing requests append actor/time/scope evidence and commit atomically; read actions preserve historical records. Specific outcome: Reassign conflict-free reviewer, expire assignment, record conflict and escalation.

**Entry points:** GUI: Review workflow; API actions: `review`.

**Database / reports:** `reviews`, `responses`, `audit`; `moderation`.

**Named automated evidence:** `tests/test_workflow.py::WorkflowTests.test_explicit_optional_assignment_enforces_stage_and_separation`; `tests/test_workflow.py::WorkflowTests.test_assignment_not_reused_across_appeal_cycles`; `tests/test_v14_assurance.py::AssuranceTests.test_assignment_due_time_expires_authority`.

**Limits:** Distinct assignments, overdue reporting, prospective recusals, issue holds and automatic expiry of marking authority are implemented. No automatic assignment-optimization or institutional escalation scheduler is claimed.

### OP-49 — Correct erroneous review without deleting original and without losing independence.

**Actors:** reviewer, moderator acting as reviewer. **Status:** implemented with local acceptance.

**Prerequisites:** Only one review exists in the current eligible cycle, its original submission was sealed, and no adjudication or incompatible exposure has occurred.

**Normal flow and expected result:** Enter bounded criterion marks, reconciled total, controlled reason and feedback against current response/review versions. Append a correction and project the latest effective review while retaining the original, seal and every correction.

**Alternate, failure and boundary checks:** Second review or decision closes window; legacy unsealed review; stale revision; different author/course; expired assignment; invalid total; appeal-cycle blindness.

**State effect:** Append assurance_review_corrections, increment response revision and preserve original reviews/seals; no deletion or silent supersession.

**Entry points:** GUI: Response review: controlled correction form; API actions: `assurance_review_correct`.

**Database / reports:** `reviews`, `assurance_review_seals`, `assurance_review_corrections`, `responses`, `audit`; `assurance_corrections`, `moderation`.

**Named automated evidence:** `tests/test_v14_assurance.py::AssuranceTests.test_original_retained_effective_projection_and_blind_window`; `tests/test_v14_assurance.py::AssuranceTests.test_second_review_closes_correction_window`; `tests/test_v14_assurance.py::AssuranceTests.test_legacy_unsealed_review_never_claimed_blind`; `tests/test_v14_assurance.py::AssuranceTests.test_author_scope_stale_and_inconsistent_marks_rejected`; `tests/test_v14_assurance.py::AssuranceTests.test_correction_and_seal_history_immutable`.

**Limits:** Closed or unprovable blind windows require formal independent adjudication/appeal; unrestricted historical mark editing is not offered.

Historical identifier retained. Current operational detail: OP-136.

### OP-50 — Verify chain and recompute stored numerical trace without new model call.

**Actors:** moderator, release, analyst, auditor. **Status:** implemented with local acceptance.

**Prerequisites:** authorized audit/replay

**Normal flow and expected result:** Verify chain and recompute stored numerical trace without new model call.

**Alternate, failure and boundary checks:** Altered event, forged content digest, absent provider snapshot, mismatched deterministic output.

**State effect:** State-changing requests append actor/time/scope evidence and commit atomically; read actions preserve historical records. Specific outcome: Verify chain and recompute stored numerical trace without new model call.

**Entry points:** GUI: Audit/replay; API actions: `audit_verify`, `replay`.

**Database / reports:** `audit`, `results`, `packages`, `responses`; `audit`, `research`.

**Named automated evidence:** `tests/test_service.py::ServiceWorkflowTests.test_real_engine_replay_matches_approved_content`; `tests/test_service.py::ServiceWorkflowTests.test_auditor_replay_does_not_leak_model_answer_excerpts`; `tests/test_service.py::ServiceWorkflowTests.test_audit_tampering_detected_after_admin_bypasses_trigger`.

### OP-51 — Marks and feedback exports contain only current released authoritative records with package/version/cycle.

**Actors:** authorized report role. **Status:** implemented with local acceptance.

**Prerequisites:** released results

**Normal flow and expected result:** Marks and feedback exports contain only current released authoritative records with package/version/cycle.

**Alternate, failure and boundary checks:** Provisional, failed, withdrawn, merely adjudicated and open appeal leakage; foreign course.

**State effect:** State-changing requests append actor/time/scope evidence and commit atomically; read actions preserve historical records. Specific outcome: Marks and feedback exports contain only current released authoritative records with package/version/cycle.

**Entry points:** GUI: Reports: kind, scope and format; API actions: `report`.

**Database / reports:** `responses`, `packages`, `reviews`, `decisions`, `appeals`, `audit`; `marks`, `feedback`, `provisional`, `moderation`, `appeals`, `evidence`, `workload`, `audit`, `package`, `research`, `errors`, `summary`, `criterion`, `release_history`.

**Named automated evidence:** `tests/test_service.py::ServiceWorkflowTests.test_summary_statistics_include_only_current_released_marks`; `tests/test_service.py::ServiceWorkflowTests.test_release_history_preserves_old_marks_and_blinds_appeal_moderator`.

### OP-52 — Export provisional, moderation, appeals, workload and errors with actual status/denominator.

**Actors:** authorized report role. **Status:** implemented with local acceptance.

**Prerequisites:** authorized operational user

**Normal flow and expected result:** Export provisional, moderation, appeals, workload and errors with actual status/denominator.

**Alternate, failure and boundary checks:** Role restriction, incomplete review blindness, no data, recovered/cancelled failures, unresolved appeals.

**State effect:** State-changing requests append actor/time/scope evidence and commit atomically; read actions preserve historical records. Specific outcome: Export provisional, moderation, appeals, workload and errors with actual status/denominator.

**Entry points:** GUI: Reports: kind, scope and format; API actions: `report`.

**Database / reports:** `responses`, `packages`, `reviews`, `decisions`, `appeals`, `audit`; `marks`, `feedback`, `provisional`, `moderation`, `appeals`, `evidence`, `workload`, `audit`, `package`, `research`, `errors`, `summary`, `criterion`, `release_history`.

**Named automated evidence:** `tests/test_service.py::ServiceWorkflowTests.test_all_fourteen_reports_return_scalar_rows_and_metadata`; `tests/test_service.py::ServiceWorkflowTests.test_criterion_report_respects_blind_review_and_scope`.

### OP-53 — Export evidence, package, audit and pseudonymous research fields

**Actors:** authorized report role. **Status:** implemented with local acceptance.

**Prerequisites:** authorized provenance/research user

**Normal flow and expected result:** Export evidence, package, audit and pseudonymous research fields; preserve hashes and distinguish mark sources.

**Alternate, failure and boundary checks:** Content beyond role scope, unvalidated confidence advertised as probability, candidate re-identification, filtered hash chain represented as complete.

**State effect:** State-changing requests append actor/time/scope evidence and commit atomically; read actions preserve historical records. Specific outcome: Export evidence, package, audit and pseudonymous research fields; preserve hashes and distinguish mark sources.

**Entry points:** GUI: Reports: kind, scope and format; API actions: `report`.

**Database / reports:** `responses`, `packages`, `reviews`, `decisions`, `appeals`, `audit`; `marks`, `feedback`, `provisional`, `moderation`, `appeals`, `evidence`, `workload`, `audit`, `package`, `research`, `errors`, `summary`, `criterion`, `release_history`.

**Named automated evidence:** `tests/test_service.py::ServiceWorkflowTests.test_multicourse_report_audit_does_not_disclose_other_course_scope`; `tests/test_service.py::ServiceWorkflowTests.test_unfiltered_report_export_is_visible_in_course_audit`.

### OP-54 — Download same report as CSV, XLSX, PDF or JSON with consistent record values.

**Actors:** authorized report role. **Status:** implemented with local acceptance.

**Prerequisites:** allowed report and course scope

**Normal flow and expected result:** Download same report as CSV, XLSX, PDF or JSON with consistent record values.

**Alternate, failure and boundary checks:** Unsupported format, repeated query filter, empty report, Unicode, very long records, malformed control chars.

**State effect:** State-changing requests append actor/time/scope evidence and commit atomically; read actions preserve historical records. Specific outcome: Download same report as CSV, XLSX, PDF or JSON with consistent record values.

**Entry points:** GUI: Reports: kind, scope and format; API actions: `report`.

**Database / reports:** `responses`, `packages`, `reviews`, `decisions`, `appeals`, `audit`; `marks`, `feedback`, `provisional`, `moderation`, `appeals`, `evidence`, `workload`, `audit`, `package`, `research`, `errors`, `summary`, `criterion`, `release_history`.

**Named automated evidence:** `tests/test_web.py::WebTests.test_report_exports_match_filename_and_mime`; `tests/test_reports.py::ExportTests.test_empty_reports_all_formats`; `tests/test_reports.py::ExportTests.test_all_formats_reject_ragged_and_unknown_fields`.

### OP-55 — Spreadsheet opens text without executing formula

**Actors:** authorized report role. **Status:** implemented with local acceptance.

**Prerequisites:** exported text begins with formula syntax

**Normal flow and expected result:** Spreadsheet opens text without executing formula; JSON retains original semantic data.

**Alternate, failure and boundary checks:** `=`, `+`, `-`, `@`, leading control characters; text beyond XLSX 32,767 limit.

**State effect:** State-changing requests append actor/time/scope evidence and commit atomically; read actions preserve historical records. Specific outcome: Spreadsheet opens text without executing formula; JSON retains original semantic data.

**Entry points:** GUI: Reports: kind, scope and format; API actions: `report`.

**Database / reports:** `responses`, `packages`, `reviews`, `decisions`, `appeals`, `audit`; `marks`, `feedback`, `provisional`, `moderation`, `appeals`, `evidence`, `workload`, `audit`, `package`, `research`, `errors`, `summary`, `criterion`, `release_history`.

**Named automated evidence:** `tests/test_reports.py::ExportTests.test_csv_formula_guard_and_utf8`; `tests/test_reports.py::ExportTests.test_xlsx_no_formula_xml_valid`; `tests/test_reports.py::ExportTests.test_xlsx_oversize_never_silently_truncated`; `tests/test_reports.py::ExportTests.test_json_lossless`.

### OP-56 — Produce complete exam/semester totals and approved grade/CO-attainment reports.

**Actors:** owner, operator, moderator, release, analyst, auditor. **Status:** implemented with local acceptance.

**Prerequisites:** multiple questions and candidates

**Normal flow and expected result:** Produce complete exam/semester totals and approved grade/CO-attainment reports.

**Alternate, failure and boundary checks:** Missing question, absent candidate, best-of choice, different maxima, moderation/appeal correction, version mixtures.

**State effect:** State-changing requests append actor/time/scope evidence and commit atomically; read actions preserve historical records. Specific outcome: Produce complete exam/semester totals and approved grade/CO-attainment reports.

**Entry points:** GUI: Academic plans and reports; API actions: `academic_plan_save`, `academic_plan_approve`, `report`.

**Database / reports:** `academic_plans`, `academic_plan_approvals`, `academic_roster`, `responses`; `academic_exam`, `academic_course`, `academic_semester`, `academic_co`, `academic_co_detail`.

**Named automated evidence:** `tests/test_academic.py::AcademicTests.test_released_exam_math`; `tests/test_academic.py::AcademicTests.test_course_and_semester_credit_math`; `tests/test_academic.py::AcademicTests.test_unrostered_warning_survives_csv_export`.

### OP-57 — Create unique consistent SQLite backup

**Actors:** server administrator. **Status:** implemented with local acceptance.

**Prerequisites:** live valid database

**Normal flow and expected result:** Create unique consistent SQLite backup; restore to new path and verify schema, integrity, audit and released rows.

**Alternate, failure and boundary checks:** Destination exists; arbitrary/empty DB; disk full; unreadable/corrupt source; concurrent backup destination creation.

**State effect:** State-changing requests append actor/time/scope evidence and commit atomically; read actions preserve historical records. Specific outcome: Create unique consistent SQLite backup; restore to new path and verify schema, integrity, audit and released rows.

**Entry points:** GUI: Command line check/backup/restore/upgrade; application CLI: `backup`, `restore`, `check`.

**Database / reports:** `metadata`, `audit`, `responses`, `reviews`, `decisions`; No dedicated report.

**Named automated evidence:** `tests/test_cli.py::RecoveryTests.test_backup_snapshot_valid_and_matches_audit_head`; `tests/test_cli.py::RecoveryTests.test_existing_destination_untouched`; `tests/test_audit_regressions.py::SchemaAttestationTests.test_incomplete_guards_cannot_be_backed_up_as_verified_database`.

### OP-58 — Committed actions persist

**Actors:** server administrator. **Status:** implemented with local acceptance.

**Prerequisites:** system is interrupted

**Normal flow and expected result:** Committed actions persist; in-flight transaction rolls back; worker lease recovery preserves attempts.

**Alternate, failure and boundary checks:** Process kill during write, disk full, SQLite busy, abrupt power loss, proxy timeout after commit.

**State effect:** State-changing requests append actor/time/scope evidence and commit atomically; read actions preserve historical records. Specific outcome: Committed actions persist; in-flight transaction rolls back; worker lease recovery preserves attempts.

**Entry points:** GUI: Command line check/backup/restore/upgrade; application CLI: `check`, `backup`, `restore`, `upgrade`.

**Database / reports:** `metadata`, `audit`, `responses`, `reviews`, `decisions`; No dedicated report.

**Named automated evidence:** `tests/test_service.py::ServiceWorkflowTests.test_expired_lease_recovery_fences_stale_result`; `tests/test_service.py::ServiceWorkflowTests.test_two_workers_do_not_claim_same_job`.

### OP-59 — GUI loads/paginates promptly, reports reconcile large cohorts, simultaneous reviewers do not block excessively.

**Actors:** all authenticated roles. **Status:** implemented with local acceptance.

**Prerequisites:** semester-sized workload

**Normal flow and expected result:** GUI loads/paginates promptly, reports reconcile large cohorts, simultaneous reviewers do not block excessively.

**Alternate, failure and boundary checks:** Hundreds/thousands of long answers, many membership courses, full manifests, slow download/low memory.

**State effect:** State-changing requests append actor/time/scope evidence and commit atomically; read actions preserve historical records. Specific outcome: GUI loads/paginates promptly, reports reconcile large cohorts, simultaneous reviewers do not block excessively.

**Entry points:** GUI: Every screen and report download; API actions: `state`, `report`.

**Database / reports:** `responses`, `packages`, `course_members`; No dedicated report.

**Named automated evidence:** `tests/test_security_pagination.py::SecurityPaginationTests.test_pagination_and_reports_have_independent_scopes`.

### OP-60 — Complete every permitted GUI form, denied action, validation message, empty state, stale-state refresh and report download using keyboard/mobile/zoom.

**Actors:** all authenticated roles. **Status:** implemented with local acceptance.

**Prerequisites:** all supported roles in actual browsers

**Normal flow and expected result:** Complete every permitted GUI form, denied action, validation message, empty state, stale-state refresh and report download using keyboard/mobile/zoom.

**Alternate, failure and boundary checks:** Offline request, expired session while dialog open, double click, long text, screen reader, narrow screen, non-ASCII text.

**State effect:** State-changing requests append actor/time/scope evidence and commit atomically; read actions preserve historical records. Specific outcome: Complete every permitted GUI form, denied action, validation message, empty state, stale-state refresh and report download using keyboard/mobile/zoom.

**Entry points:** GUI: Every screen and report download; API actions: `state`, `report`.

**Database / reports:** `responses`, `packages`, `course_members`; No dedicated report.

**Named automated evidence:** `tests/test_web.py::WebTests.test_api_full_role_lifecycle_replacement_appeal_and_report_matrix`; `tests/test_extensions_http.py::ExtensionHTTPTests.test_extension_asset_and_blob_image_policy`.

**Limits:** Linked HTTP tests do not establish real browser interaction or accessibility acceptance. Read the current browser evidence and run faculty keyboard/mobile exercises.

### OP-61 — Upgrade schema using versioned migration with backup and rollback procedure.

**Actors:** server administrator. **Status:** implemented with local acceptance.

**Prerequisites:** longitudinal database upgrade

**Normal flow and expected result:** Upgrade schema using versioned migration with backup and rollback procedure.

**Alternate, failure and boundary checks:** Unsupported/newer version, partial migration, old app reading new DB, multi-process startup race.

**State effect:** State-changing requests append actor/time/scope evidence and commit atomically; read actions preserve historical records. Specific outcome: Upgrade schema using versioned migration with backup and rollback procedure.

**Entry points:** GUI: Command line check/backup/restore/upgrade; application CLI: `upgrade`.

**Database / reports:** `metadata`, `audit`, `responses`, `reviews`, `decisions`; No dedicated report.

**Named automated evidence:** `tests/test_extension_regressions.py::FrozenSchemaMigrationTests.test_real_v1_v2_and_v3_upgrade_preserve_released_rows_and_audit`; `tests/test_extension_regressions.py::FrozenSchemaMigrationTests.test_v2_upgrade_failure_rolls_back_new_tables_and_keeps_history`.

**Limits:** Supported source schemas are 1, 2 and 3; current schema is 4. Unknown future schemas are rejected rather than automatically migrated.

### OP-62 — Follow approved retention/erasure, access revocation, key/backup handling and notification procedure.

**Actors:** administrator, course owner, server administrator. **Status:** partial with explicit limits.

**Prerequisites:** retention or security incident

**Normal flow and expected result:** Follow approved retention/erasure, access revocation, key/backup handling and notification procedure.

**Alternate, failure and boundary checks:** Withdrawal confused with erasure; restored session reused; administrator rewrites whole audit chain.

**State effect:** State-changing requests append actor/time/scope evidence and commit atomically; read actions preserve historical records. Specific outcome: Follow approved retention/erasure, access revocation, key/backup handling and notification procedure.

**Entry points:** GUI: Account disable/course pause plus retention governance; API actions: `user_update`, `member_remove`, `policy`.

**Database / reports:** `users`, `sessions`, `course_members`, `policies`, `audit`; No dedicated report.

**Named automated evidence:** `tests/test_service.py::ServiceWorkflowTests.test_membership_revocation_takes_effect_immediately`.

**Limits:** Disable/revoke, issue holds, backups and encrypted MFA recovery exist. No implemented retention erasure/legal-hold engine, SSO or whole-database encryption.

### OP-63 — Upload original PNG/JPEG/PDF and retrieve identical bytes/hash

**Actors:** owner, operator, reviewer, moderator, release. **Status:** implemented with local acceptance.

**Prerequisites:** Actor has the required active account/course permissions and prerequisite records.

**Normal flow and expected result:** Upload original PNG/JPEG/PDF and retrieve identical bytes/hash

**Alternate, failure and boundary checks:** MIME/extension mismatch, size/page/pixel limits, corrupt/encrypted PDF fail before acceptance

**State effect:** State-changing requests append actor/time/scope evidence and commit atomically; read actions preserve historical records. Specific outcome: Upload original PNG/JPEG/PDF and retrieve identical bytes/hash

**Entry points:** GUI: Original answers: upload, OCR, draft, verify, inspect; API actions: `ingestion_upload`, `ingestion_ocr`, `ingestion_draft`, `ingestion_verify`, `document_download`.

**Database / reports:** `ingestion_documents`, `ingestion_pages`, `ingestion_drafts`, `ingestion_ocr_runs`, `ingestion_verifications`, `responses`; `ingestion_register`, `transcription_audit`.

**Named automated evidence:** `tests/test_ingestion.py::IngestionTests.test_upload_idempotency_and_conflicting_reuse`; `tests/test_ingestion.py::IngestionTests.test_original_and_page_corruption_are_detected_before_use`; `tests/test_ingestion.py::IngestionTests.test_pdf_page_count_image_pixels_and_extension_limits`.

### OP-64 — Run OCR and preserve engine/language/confidence/draft history

**Actors:** owner, operator, reviewer, moderator, release. **Status:** implemented with local acceptance.

**Prerequisites:** Actor has the required active account/course permissions and prerequisite records.

**Normal flow and expected result:** Run OCR and preserve engine/language/confidence/draft history

**Alternate, failure and boundary checks:** Missing Tesseract/Poppler, timeout, bad language, stale revision fail without verified submission

**State effect:** State-changing requests append actor/time/scope evidence and commit atomically; read actions preserve historical records. Specific outcome: Run OCR and preserve engine/language/confidence/draft history

**Entry points:** GUI: Original answers: upload, OCR, draft, verify, inspect; API actions: `ingestion_upload`, `ingestion_ocr`, `ingestion_draft`, `ingestion_verify`, `document_download`.

**Database / reports:** `ingestion_documents`, `ingestion_pages`, `ingestion_drafts`, `ingestion_ocr_runs`, `ingestion_verifications`, `responses`; `ingestion_register`, `transcription_audit`.

**Named automated evidence:** `tests/test_ingestion.py::IngestionTests.test_actual_png_ocr_preserves_hash_and_word_confidence`; `tests/test_ingestion.py::IngestionTests.test_actual_scanned_pdf_render_and_ocr`; `tests/test_ingestion.py::IngestionTests.test_ocr_failure_recorded_without_replacing_draft`.

### OP-65 — Correct draft and explicitly verify every page

**Actors:** owner, operator, reviewer, moderator, release. **Status:** implemented with local acceptance.

**Prerequisites:** Actor has the required active account/course permissions and prerequisite records.

**Normal flow and expected result:** Correct draft and explicitly verify every page

**Alternate, failure and boundary checks:** Verification without confirmation, stale save and changed idempotency payload reject

**State effect:** State-changing requests append actor/time/scope evidence and commit atomically; read actions preserve historical records. Specific outcome: Correct draft and explicitly verify every page

**Entry points:** GUI: Original answers: upload, OCR, draft, verify, inspect; API actions: `ingestion_upload`, `ingestion_ocr`, `ingestion_draft`, `ingestion_verify`, `document_download`.

**Database / reports:** `ingestion_documents`, `ingestion_pages`, `ingestion_drafts`, `ingestion_ocr_runs`, `ingestion_verifications`, `responses`; `ingestion_register`, `transcription_audit`.

**Named automated evidence:** `tests/test_ingestion.py::IngestionTests.test_concurrent_draft_while_ocr_runs_prevents_stale_commit`; `tests/test_ingestion.py::IngestionTests.test_verification_retry_is_idempotent_only_for_same_request`.

### OP-66 — Mark retained diagram/mixed response using two faculty reviews

**Actors:** owner, operator, reviewer, moderator, release. **Status:** implemented with local acceptance.

**Prerequisites:** Actor has the required active account/course permissions and prerequisite records.

**Normal flow and expected result:** Mark retained diagram/mixed response using two faculty reviews

**Alternate, failure and boundary checks:** Text worker enqueue/retry blocked; original inspection restricted by course and role

**State effect:** State-changing requests append actor/time/scope evidence and commit atomically; read actions preserve historical records. Specific outcome: Mark retained diagram/mixed response using two faculty reviews

**Entry points:** GUI: Original answers: upload, OCR, draft, verify, inspect; API actions: `ingestion_upload`, `ingestion_ocr`, `ingestion_draft`, `ingestion_verify`, `document_download`.

**Database / reports:** `ingestion_documents`, `ingestion_pages`, `ingestion_drafts`, `ingestion_ocr_runs`, `ingestion_verifications`, `responses`; `ingestion_register`, `transcription_audit`.

**Named automated evidence:** `tests/test_ingestion.py::IngestionTests.test_diagram_independent_human_marking_and_release`.

### OP-67 — Replace an incorrectly verified original through linked correction

**Actors:** owner, operator, reviewer, moderator, release. **Status:** implemented with local acceptance.

**Prerequisites:** Actor has the required active account/course permissions and prerequisite records.

**Normal flow and expected result:** Replace an incorrectly verified original through linked correction

**Alternate, failure and boundary checks:** Direct text replacement cannot discard original-document provenance; original remains retained

**State effect:** State-changing requests append actor/time/scope evidence and commit atomically; read actions preserve historical records. Specific outcome: Replace an incorrectly verified original through linked correction

**Entry points:** GUI: Original answers: upload, OCR, draft, verify, inspect; API actions: `ingestion_upload`, `ingestion_ocr`, `ingestion_draft`, `ingestion_verify`, `document_download`.

**Database / reports:** `ingestion_documents`, `ingestion_pages`, `ingestion_drafts`, `ingestion_ocr_runs`, `ingestion_verifications`, `responses`; `ingestion_register`, `transcription_audit`.

**Named automated evidence:** `tests/test_ingestion.py::IngestionTests.test_correction_retains_original_and_replacement_link`.

### OP-68 — Approve a grading plan with precise rounding/pass/grade bands

**Actors:** owner, operator, moderator, release, analyst, auditor. **Status:** implemented with local acceptance.

**Prerequisites:** Actor has the required active account/course permissions and prerequisite records.

**Normal flow and expected result:** Approve a grading plan with precise rounding/pass/grade bands

**Alternate, failure and boundary checks:** NaN, wrong scale, duplicate/nonmonotone bands, incomplete floor and self-approval reject

**State effect:** State-changing requests append actor/time/scope evidence and commit atomically; read actions preserve historical records. Specific outcome: Approve a grading plan with precise rounding/pass/grade bands

**Entry points:** GUI: Academic plans / roster / declarations / reports; API actions: `academic_plan_save`, `academic_plan_approve`, `academic_roster_set`, `academic_roster_approve`, `academic_question_set`, `academic_question_approve`, `report`.

**Database / reports:** `academic_plans`, `academic_plan_approvals`, `academic_roster`, `academic_questions`, `responses`; `academic_exam`, `academic_course`, `academic_semester`, `academic_co`, `academic_co_detail`.

**Named automated evidence:** `tests/test_academic.py::AcademicTests.test_grade_policy_invalid_inputs`; `tests/test_academic.py::AcademicTests.test_decimal_rounding_modes`; `tests/test_academic.py::AcademicTests.test_raw_vs_rounded_pass`.

### OP-69 — Build all/best-of exam with per-question CO allocation

**Actors:** owner, operator, moderator, release, analyst, auditor. **Status:** implemented with local acceptance.

**Prerequisites:** Actor has the required active account/course permissions and prerequisite records.

**Normal flow and expected result:** Build all/best-of exam with per-question CO allocation

**Alternate, failure and boundary checks:** Duplicate question/package, unknown package, wrong course, weights not summing to required total reject

**State effect:** State-changing requests append actor/time/scope evidence and commit atomically; read actions preserve historical records. Specific outcome: Build all/best-of exam with per-question CO allocation

**Entry points:** GUI: Academic plans / roster / declarations / reports; API actions: `academic_plan_save`, `academic_plan_approve`, `academic_roster_set`, `academic_roster_approve`, `academic_question_set`, `academic_question_approve`, `report`.

**Database / reports:** `academic_plans`, `academic_plan_approvals`, `academic_roster`, `academic_questions`, `responses`; `academic_exam`, `academic_course`, `academic_semester`, `academic_co`, `academic_co_detail`.

**Named automated evidence:** `tests/test_academic.py::AcademicTests.test_unequal_maxima_best_of_uses_ratio_not_raw_mark`; `tests/test_academic.py::AcademicTests.test_multiple_group_weights`; `tests/test_academic.py::AcademicTests.test_exam_weights_and_duplicates_rejected`.

### OP-70 — Record/approve present, absent and exempt roster states

**Actors:** owner, operator, moderator, release, analyst, auditor. **Status:** implemented with local acceptance.

**Prerequisites:** Actor has the required active account/course permissions and prerequisite records.

**Normal flow and expected result:** Record/approve present, absent and exempt roster states

**Alternate, failure and boundary checks:** Unapproved revision withholds results; active answer conflicting with absence is not zeroed silently

**State effect:** State-changing requests append actor/time/scope evidence and commit atomically; read actions preserve historical records. Specific outcome: Record/approve present, absent and exempt roster states

**Entry points:** GUI: Academic plans / roster / declarations / reports; API actions: `academic_plan_save`, `academic_plan_approve`, `academic_roster_set`, `academic_roster_approve`, `academic_question_set`, `academic_question_approve`, `report`, `academic_roster_import`, `academic_roster_approve_batch`.

**Database / reports:** `academic_plans`, `academic_plan_approvals`, `academic_roster`, `academic_questions`, `responses`; `academic_exam`, `academic_course`, `academic_semester`, `academic_co`, `academic_co_detail`.

**Named automated evidence:** `tests/test_academic.py::AcademicTests.test_csv_import_and_batch_approval`; `tests/test_academic.py::AcademicTests.test_roster_correction_pending_withholds_previous`; `tests/test_academic.py::AcademicTests.test_absent_with_response_conflict`.

### OP-71 — Record/approve not-attempted declaration

**Actors:** owner, operator, moderator, release, analyst, auditor. **Status:** implemented with local acceptance.

**Prerequisites:** Actor has the required active account/course permissions and prerequisite records.

**Normal flow and expected result:** Record/approve not-attempted declaration

**Alternate, failure and boundary checks:** Missing response without declaration stays pending; active answer conflicts with declaration

**State effect:** State-changing requests append actor/time/scope evidence and commit atomically; read actions preserve historical records. Specific outcome: Record/approve not-attempted declaration

**Entry points:** GUI: Academic plans / roster / declarations / reports; API actions: `academic_plan_save`, `academic_plan_approve`, `academic_roster_set`, `academic_roster_approve`, `academic_question_set`, `academic_question_approve`, `report`.

**Database / reports:** `academic_plans`, `academic_plan_approvals`, `academic_roster`, `academic_questions`, `responses`; `academic_exam`, `academic_course`, `academic_semester`, `academic_co`, `academic_co_detail`.

**Named automated evidence:** `tests/test_academic.py::AcademicTests.test_approved_not_attempted_counts_zero`; `tests/test_academic.py::AcademicTests.test_pending_not_attempted_does_not_infer_zero`; `tests/test_academic.py::AcademicTests.test_declaration_conflicting_response_withheld`.

### OP-72 — Calculate weighted course and semester grade points

**Actors:** owner, operator, moderator, release, analyst, auditor. **Status:** implemented with local acceptance.

**Prerequisites:** Actor has the required active account/course permissions and prerequisite records.

**Normal flow and expected result:** Calculate weighted course and semester grade points

**Alternate, failure and boundary checks:** Missing component/course withholds; required-component failure cannot be hidden by a high overall percentage

**State effect:** State-changing requests append actor/time/scope evidence and commit atomically; read actions preserve historical records. Specific outcome: Calculate weighted course and semester grade points

**Entry points:** GUI: Academic plans / roster / declarations / reports; API actions: `academic_plan_save`, `academic_plan_approve`, `academic_roster_set`, `academic_roster_approve`, `academic_question_set`, `academic_question_approve`, `report`.

**Database / reports:** `academic_plans`, `academic_plan_approvals`, `academic_roster`, `academic_questions`, `responses`; `academic_exam`, `academic_course`, `academic_semester`, `academic_co`, `academic_co_detail`.

**Named automated evidence:** `tests/test_academic.py::AcademicTests.test_weighted_semester_with_failed_course_and_membership_revocation`; `tests/test_academic.py::AcademicTests.test_course_required_component_failure`; `tests/test_academic.py::AcademicTests.test_exempt_component_renormalization`.

### OP-73 — Reconcile CO numerator/denominator by hand

**Actors:** owner, operator, moderator, release, analyst, auditor. **Status:** implemented with local acceptance.

**Prerequisites:** Actor has the required active account/course permissions and prerequisite records.

**Normal flow and expected result:** Reconcile CO numerator/denominator by hand

**Alternate, failure and boundary checks:** Absent/exempt/pending cases follow explicit policy; selected-question CO exposure retained; no fabricated final criterion marks

**State effect:** State-changing requests append actor/time/scope evidence and commit atomically; read actions preserve historical records. Specific outcome: Reconcile CO numerator/denominator by hand

**Entry points:** GUI: Academic plans / roster / declarations / reports; API actions: `academic_plan_save`, `academic_plan_approve`, `academic_roster_set`, `academic_roster_approve`, `academic_question_set`, `academic_question_approve`, `report`.

**Database / reports:** `academic_plans`, `academic_plan_approvals`, `academic_roster`, `academic_questions`, `responses`; `academic_exam`, `academic_course`, `academic_semester`, `academic_co`, `academic_co_detail`.

**Named automated evidence:** `tests/test_academic.py::AcademicTests.test_co_weights_and_denominator`; `tests/test_academic.py::AcademicTests.test_present_denominator_excludes_absent`; `tests/test_academic.py::AcademicTests.test_pending_co_withholds_rate`; `tests/test_academic.py::AcademicTests.test_absent_never_attains_even_with_zero_co_threshold`.

### OP-74 — Open appeal after aggregate/report/export generation

**Actors:** operator, release, analyst. **Status:** implemented with local acceptance.

**Prerequisites:** Actor has the required active account/course permissions and prerequisite records.

**Normal flow and expected result:** Open appeal after aggregate/report/export generation

**Alternate, failure and boundary checks:** Current aggregate becomes withheld; old release cannot remain official or accepted as current outbox content

**State effect:** State-changing requests append actor/time/scope evidence and commit atomically; read actions preserve historical records. Specific outcome: Open appeal after aggregate/report/export generation

**Entry points:** GUI: Appeal and refreshed academic/export reports; API actions: `appeal`, `report`, `release_export_fetch`.

**Database / reports:** `responses`, `appeals`, `release_export_batches`; `academic_exam`, `academic_course`, `academic_semester`, `integration_outbox`.

**Named automated evidence:** `tests/test_academic.py::AcademicTests.test_appeal_withholds_final_aggregate`; `tests/test_integrations.py::IntegrationTests.test_export_fetch_and_ack_reject_appealed_snapshot`.

### OP-75 — Issue and revoke expiring candidate token

**Actors:** operator, candidate. **Status:** implemented with local acceptance.

**Prerequisites:** Actor has the required active account/course permissions and prerequisite records.

**Normal flow and expected result:** Issue and revoke expiring candidate token

**Alternate, failure and boundary checks:** Wrong/expired/revoked token; issuing actor disabled or loses scope; different candidate ID must fail

**State effect:** State-changing requests append actor/time/scope evidence and commit atomically; read actions preserve historical records. Specific outcome: Issue and revoke expiring candidate token

**Entry points:** GUI: Candidate access token / candidate portal; API actions: `candidate_token_issue`, `candidate_token_revoke`, `candidate_access`.

**Database / reports:** `candidate_tokens`, `responses`; `marks`, `feedback`.

**Named automated evidence:** `tests/test_integrations.py::IntegrationTests.test_token_revocation_is_effective_and_idempotent`; `tests/test_integrations.py::IntegrationTests.test_inactive_issuer_invalidates_token`; `tests/test_integrations.py::IntegrationTests.test_revoked_issuer_membership_invalidates_token`.

### OP-76 — Candidate requests appeal, staff verifies identity and disposes

**Actors:** candidate, operator. **Status:** implemented with local acceptance.

**Prerequisites:** Actor has the required active account/course permissions and prerequisite records.

**Normal flow and expected result:** Candidate requests appeal, staff verifies identity and disposes

**Alternate, failure and boundary checks:** Request alone does not alter mark; pending duplicate, wrong cycle or missing identity confirmation reject

**State effect:** State-changing requests append actor/time/scope evidence and commit atomically; read actions preserve historical records. Specific outcome: Candidate requests appeal, staff verifies identity and disposes

**Entry points:** GUI: Candidate appeal and staff decision; API actions: `candidate_appeal_request`, `candidate_appeal_decide`.

**Database / reports:** `candidate_requests`, `appeals`, `responses`, `integration_notifications`; `candidate_requests`, `appeals`.

**Named automated evidence:** `tests/test_integrations.py::IntegrationTests.test_accept_requires_explicit_identity_verification`; `tests/test_integrations.py::IntegrationTests.test_accept_opens_core_appeal_and_hides_old_release`; `tests/test_integrations.py::IntegrationTests.test_request_idempotency_and_one_request_per_cycle`.

### OP-77 — Create/retrieve fingerprinted ERP snapshot and acknowledge receipt

**Actors:** release, auditor. **Status:** implemented with local acceptance.

**Prerequisites:** Actor has the required active account/course permissions and prerequisite records.

**Normal flow and expected result:** Create/retrieve fingerprinted ERP snapshot and acknowledge receipt

**Alternate, failure and boundary checks:** Changed/appealed/released source rejects stale fetch, retry and acknowledgement; duplicate changed request rejects

**State effect:** State-changing requests append actor/time/scope evidence and commit atomically; read actions preserve historical records. Specific outcome: Create/retrieve fingerprinted ERP snapshot and acknowledge receipt

**Entry points:** GUI: ERP outbox; API actions: `release_export_create`, `release_export_fetch`, `release_export_status`.

**Database / reports:** `release_export_batches`, `release_export_events`; `integration_outbox`.

**Named automated evidence:** `tests/test_integrations.py::IntegrationTests.test_export_csv_and_json_snapshot_manifest`; `tests/test_integrations.py::IntegrationTests.test_idempotent_ack_cannot_revalidate_stale_release`; `tests/test_integrations.py::IntegrationTests.test_released_again_same_mark_still_invalidates_old_export`.

### OP-78 — Read own in-application notifications

**Actors:** operator, release, auditor, candidate. **Status:** implemented with local acceptance.

**Prerequisites:** Actor has the required active account/course permissions and prerequisite records.

**Normal flow and expected result:** Read own in-application notifications

**Alternate, failure and boundary checks:** Another user's/candidate's notification receipt cannot be marked read

**State effect:** State-changing requests append actor/time/scope evidence and commit atomically; read actions preserve historical records. Specific outcome: Read own in-application notifications

**Entry points:** GUI: Notifications; API actions: `notification_read`, `candidate_notification_read`.

**Database / reports:** `integration_notifications`, `integration_notification_reads`; No dedicated report.

**Named automated evidence:** `tests/test_integrations.py::IntegrationTests.test_candidate_notification_receipt_and_scope`; `tests/test_integrations.py::IntegrationTests.test_staff_notification_receipts_are_per_user`; `tests/test_recovery_workflows.py::RecoveryWorkflowTests.test_release_appeal_and_rerelease_create_candidate_notifications_without_marks`.

### OP-79 — Enroll TOTP, sign in and rehearse governed local administrator recovery

**Actors:** account holder, server administrator. **Status:** implemented with local acceptance.

**Prerequisites:** Actor has the required active account/course permissions and prerequisite records.

**Normal flow and expected result:** Enroll TOTP, sign in and rehearse governed local administrator recovery

**Alternate, failure and boundary checks:** Bad/reused OTP and missing key do not bypass authentication; sessions revoke as specified

**State effect:** State-changing requests append actor/time/scope evidence and commit atomically; read actions preserve historical records. Specific outcome: Enroll TOTP, sign in and rehearse governed local administrator recovery

**Entry points:** GUI: MFA enrollment / login; API actions: `mfa_enroll`, `mfa_enable`, `mfa_disable`, `login`; application CLI: `mfa-reset`.

**Database / reports:** `mfa_credentials`, `sessions`, `login_limits`, `audit`; No dedicated report.

**Named automated evidence:** `tests/test_security_pagination.py::SecurityPaginationTests.test_seed_encrypted_and_replay_rejected`; `tests/test_security_pagination.py::SecurityPaginationTests.test_failed_enable_attempts_persist_and_lock`; `tests/test_cli.py::RecoveryTests.test_offline_mfa_recovery_revokes_sessions_and_audits`.

### OP-80 — Navigate bounded response pages/detail across roles

**Actors:** all authenticated roles. **Status:** implemented with local acceptance.

**Prerequisites:** Actor has the required active account/course permissions and prerequisite records.

**Normal flow and expected result:** Navigate bounded response pages/detail across roles

**Alternate, failure and boundary checks:** Cross-course guessed IDs, malformed filters, oversized page, blinding bypass and report truncation reject

**State effect:** State-changing requests append actor/time/scope evidence and commit atomically; read actions preserve historical records. Specific outcome: Navigate bounded response pages/detail across roles

**Entry points:** GUI: Response pages and exact response lookup; API actions: `state`.

**Database / reports:** `responses`, `course_members`, `reviews`; `marks`, `provisional`.

**Named automated evidence:** `tests/test_security_pagination.py::SecurityPaginationTests.test_pagination_and_reports_have_independent_scopes`; `tests/test_security_pagination.py::SecurityPaginationTests.test_invalid_page_filters_and_cross_course`; `tests/test_extensions_http.py::ExtensionHTTPTests.test_state_pagination_exact_lookup_and_ambiguous_filters`.

### OP-81 — Activate immutable hybrid/semantic model config and replay stored evidence

**Actors:** owner, moderator, analyst. **Status:** implemented with local acceptance.

**Prerequisites:** Actor has the required active account/course permissions and prerequisite records.

**Normal flow and expected result:** Activate immutable hybrid/semantic model config and replay stored evidence

**Alternate, failure and boundary checks:** Missing model, wrong before/after digest, malformed vector/verdict, unsupported citation and changed trace fail safely

**State effect:** State-changing requests append actor/time/scope evidence and commit atomically; read actions preserve historical records. Specific outcome: Activate immutable hybrid/semantic model config and replay stored evidence

**Entry points:** GUI: Package configuration / replay; API actions: `package_save`, `package_approve`, `replay`.

**Database / reports:** `packages`, `results`; `research`.

**Named automated evidence:** `tests/test_retrieval.py::RetrievalTests.test_hybrid_replay_is_offline`; `tests/test_retrieval.py::RetrievalTests.test_semantic_and_hybrid_replay_offline`; `tests/test_retrieval.py::LocalHTTPTests.test_digest_drift_after_embedding_is_rejected`.

### OP-82 — Upgrade known historical schemas through schema five and preserve historical releases

**Actors:** server administrator. **Status:** implemented with local acceptance.

**Prerequisites:** Actor has the required active account/course permissions and prerequisite records.

**Normal flow and expected result:** Verify and back up the actual historical schema before upgrade. Migrate known schema 1, 2, 3 or 4 transactionally to current schema 5 while retaining response IDs, marks, reviews, decisions and audit hashes. On failure keep original version/history intact; restore a verified backup to a fresh path with its matching archived application.

**Alternate, failure and boundary checks:** Foreign-key failure rolls back new objects and version metadata. Unknown or altered schema is not silently repaired or relabeled. Backup/restore destination is never overwritten.

**State effect:** Only a complete verified transaction changes schema metadata to 5; original history is preserved.

**Entry points:** GUI: Command line check/backup/restore/upgrade; application CLI: `upgrade`, `backup`, `restore`, `check`.

**Database / reports:** `metadata`, `audit`, `responses`, `reviews`, `decisions`; No dedicated report.

**Named automated evidence:** `tests/test_extension_regressions.py::FrozenSchemaMigrationTests.test_real_v1_v2_and_v3_upgrade_preserve_released_rows_and_audit`; `tests/test_extension_regressions.py::FrozenSchemaMigrationTests.test_v2_upgrade_failure_rolls_back_new_tables_and_keeps_history`; `tests/test_extension_regressions.py::FrozenSchemaMigrationTests.test_unknown_version_is_never_relabelled`; `tests/test_v14_integration.py::V14MigrationTests.test_cli_upgrade_four_to_five_preserves_release_audit_and_backup`.

### OP-83 — Propose and independently approve mandatory faculty assignment policy

**Actors:** owner, moderator. **Status:** implemented with local acceptance.

**Prerequisites:** Active shared course membership Latest known policy version

**Normal flow and expected result:** Owner proposes required or optional assignment policy with reason Separate moderator approves latest proposal New marking checks use approved policy

**Alternate, failure and boundary checks:** Wrong role Self approval Stale policy version Old approved policy remains effective while replacement is pending

**State effect:** New marking checks use approved policy

**Entry points:** GUI: Workflow: policy; API actions: `workflow_policy_set`, `workflow_policy_approve`.

**Database / reports:** `workflow_policy_events`, `workflow_policy_approvals`, `audit`; `workflow_assignments`.

**Named automated evidence:** `tests/test_workflow.py::WorkflowTests.test_policy_proposal_not_effective_until_independent_approval`; `tests/test_workflow.py::WorkflowTests.test_policy_stale_proposal_cannot_approve_and_disable_needs_approval`.

### OP-84 — Assign distinct reviewers, moderator and release officer for a response cycle

**Actors:** owner, operator. **Status:** implemented with local acceptance.

**Prerequisites:** Open response Active eligible course staff

**Normal flow and expected result:** Select current response cycle and slot Assign distinct eligible faculty with reason and optional deadline Required stage only permits assigned actor

**Alternate, failure and boundary checks:** Foreign course Disabled or recused staff Same person in two slots Previous reviewer as moderator Prior adjudicator assigned to appeal Stale version

**State effect:** Required stage only permits assigned actor

**Entry points:** GUI: Workflow: assignments; API actions: `workflow_assignment_set`.

**Database / reports:** `workflow_assignment_events`, `responses`, `users`, `course_members`; `workflow_assignments`.

**Named automated evidence:** `tests/test_workflow.py::WorkflowTests.test_explicit_optional_assignment_enforces_stage_and_separation`; `tests/test_workflow.py::WorkflowTests.test_assignment_not_reused_across_appeal_cycles`.

### OP-85 — Reassign incomplete work and inspect overdue tasks

**Actors:** owner, operator. **Status:** implemented with local acceptance.

**Prerequisites:** Current assignment Work not already completed

**Normal flow and expected result:** Inspect completed/current-cycle/overdue indicators Append reassignment or remove uncompleted assignment with reason Prior allocation history remains retained

**Alternate, failure and boundary checks:** Completed assignment cannot be rewritten Expired course membership Stale cycle or version No eligible staff requires institutional escalation

**State effect:** Prior allocation history remains retained

**Entry points:** GUI: Workflow: assignments; API actions: `workflow_assignment_set`, `state`.

**Database / reports:** `workflow_assignment_events`, `reviews`, `decisions`; `workflow_assignments`.

**Named automated evidence:** `tests/test_workflow.py::WorkflowTests.test_completed_assignment_cannot_be_reassigned`; `tests/test_workflow.py::WorkflowTests.test_cannot_backdate_allocation_or_assign_completed_stages`; `tests/test_workflow.py::WorkflowTests.test_assignment_due_dates_reassignment_and_overdue`; `tests/test_workflow.py::WorkflowTests.test_reassignment_concurrent_version_writes_one_winner`; `tests/test_v14_assurance.py::AssuranceTests.test_assignment_due_time_expires_authority`.

**Limits:** Due times now expire assignment authority; explicit reassignment and overdue reporting remain supported. No automatic workload optimization or institutional escalation scheduler is supplied.

### OP-86 — Declare prospective conflict of interest and prevent participation

**Actors:** reviewer, moderator, release. **Status:** implemented with local acceptance.

**Prerequisites:** Eligible course member No prior participation in response

**Normal flow and expected result:** Record own recusal reason Retain immutable recusal Reject later assignment and grading/release for that person

**Alternate, failure and boundary checks:** Cannot declare on behalf of another person Changed duplicate reason Late conflict requires issue hold Conflict notes restricted to own record and governing staff

**State effect:** Reject later assignment and grading/release for that person

**Entry points:** GUI: Workflow: recusal; API actions: `workflow_conflict_declare`.

**Database / reports:** `workflow_conflicts`, `workflow_assignment_events`; `workflow_conflicts`.

**Named automated evidence:** `tests/test_workflow.py::WorkflowTests.test_self_recusal_blocks_review_and_reassignment`; `tests/test_workflow.py::WorkflowTests.test_recusal_blocks_moderation_and_release`; `tests/test_workflow.py::WorkflowTests.test_late_recusal_requires_issue_hold`.

### OP-87 — Open an assessment issue and withhold affected cohort atomically

**Actors:** owner, operator, reviewer, moderator, release. **Status:** implemented with local acceptance.

**Prerequisites:** Authorized package Optional active response belongs to that package

**Normal flow and expected result:** Record scoped defect title and reason Snapshot affected active responses Cancel live jobs and open appeals on affected releases Block new grading and release while issue is open

**Alternate, failure and boundary checks:** Duplicate open scope Foreign response Withdrawn response Late worker completion Package-wide issue must withhold every affected official mark

**State effect:** Block new grading and release while issue is open

**Entry points:** GUI: Workflow: issue holds; API actions: `workflow_issue_open`.

**Database / reports:** `workflow_issues`, `workflow_issue_impacts`, `responses`, `jobs`, `appeals`; `workflow_issues`, `appeals`, `release_history`.

**Named automated evidence:** `tests/test_workflow.py::WorkflowTests.test_issue_package_scope_withholds_all_releases_and_stales_export`; `tests/test_workflow.py::WorkflowTests.test_response_issue_scope_does_not_hold_other_candidates`; `tests/test_workflow.py::WorkflowTests.test_issue_cancels_inflight_worker_and_fences_result`.

### OP-88 — Dismiss an issue with independent accountable disposition

**Actors:** moderator. **Status:** implemented with local acceptance.

**Prerequisites:** Open issue Resolver is not opener or affected marker Resolver explicitly inspects the issue first and becomes ineligible to grade or release its affected responses.

**Normal flow and expected result:** Inspect issue and impacts Record independently justified dismissal with exact version Remove issue hold while fresh appeal cycles still require marking and release

**Alternate, failure and boundary checks:** Self resolution Affected reviewer/adjudicator resolves own concern Stale version No silent restoration of historical released mark

**State effect:** Remove issue hold while fresh appeal cycles still require marking and release

**Entry points:** GUI: Workflow: issue resolution; API actions: `workflow_issue_resolve`, `workflow_issue_inspect`.

**Database / reports:** `workflow_issues`, `workflow_issue_impacts`, `appeals`; `workflow_issues`.

**Named automated evidence:** `tests/test_workflow.py::WorkflowTests.test_issue_resolution_requires_unaffected_independent_moderator`; `tests/test_workflow.py::WorkflowTests.test_explicit_investigation_unblinds_notes_and_excludes_future_marking`.

### OP-89 — Link a corrected assessment package while retaining defective evidence

**Actors:** moderator. **Status:** implemented with local acceptance.

**Prerequisites:** Open issue Different approved replacement package in same course Resolver explicitly inspects the issue first and becomes ineligible to grade or release its affected responses.

**Normal flow and expected result:** Resolve as corrected and link approved replacement Archive old package for package-wide issue Keep old affected scope held and retain every original response

**Alternate, failure and boundary checks:** Same old package Unapproved or foreign replacement Replacement has its own issue Automatic candidate migration or marking is not inferred

**State effect:** Keep old affected scope held and retain every original response

**Entry points:** GUI: Workflow: issue resolution; API actions: `workflow_issue_resolve`, `workflow_issue_inspect`.

**Database / reports:** `workflow_issues`, `workflow_issue_impacts`, `packages`; `workflow_issues`, `package`.

**Named automated evidence:** `tests/test_workflow.py::WorkflowTests.test_corrected_issue_retires_package_permanently`.

**Limits:** Reassessment intake and new academic-plan approval remain explicit Original marks cannot be silently copied to a different rubric

### OP-90 — Protect blind review across allocation notes, conflict records and issue reports

**Actors:** reviewer, moderator, auditor. **Status:** implemented with local acceptance.

**Prerequisites:** Response awaiting independent current-cycle reviews

**Normal flow and expected result:** Fetch workflow state and permitted reports Hide free-text issue/assignment material while blind Keep governing record available to authorized owner/operator/auditor

**Alternate, failure and boundary checks:** Prior marks embedded in issue reason Appeal-cycle historical comments Reviewer queries report directly Other faculty recusal notes

**State effect:** Keep governing record available to authorized owner/operator/auditor

**Entry points:** GUI: Workflow and Reports; API actions: `state`, `report`.

**Database / reports:** `workflow_assignment_events`, `workflow_conflicts`, `workflow_issues`, `reviews`; `workflow_assignments`, `workflow_conflicts`, `workflow_issues`.

**Named automated evidence:** `tests/test_workflow.py::WorkflowTests.test_assignment_and_issue_free_text_remain_blind_in_state_and_reports`; `tests/test_workflow.py::WorkflowTests.test_conflict_reasons_only_visible_to_self_or_authorized_governors`.

### OP-91 — Approve outcome mapping and direct/indirect attainment formula

**Actors:** owner, moderator. **Status:** implemented with local acceptance.

**Prerequisites:** Approved exam/CO sources Institution has specified PO/PSO identifiers and formula

**Normal flow and expected result:** Author immutable outcome mapping and weights Approve through independent moderator Report only with approved mapping and complete source eligibility

**Alternate, failure and boundary checks:** Unknown CO Duplicated sources Invalid weights Missing source course membership Self approval Synthetic examples are not VCET rules

**State effect:** Report only with approved mapping and complete source eligibility

**Entry points:** GUI: Academic: outcomes plan; API actions: `academic_plan_save`, `academic_plan_approve`.

**Database / reports:** `academic_governed_plans`, `academic_governed_approvals`, `academic_plans`; `academic_outcomes`.

**Named automated evidence:** `tests/test_academic.py::AcademicTests.test_outcome_bad_mapping_and_weights_rejected`; `tests/test_academic.py::AcademicTests.test_outcome_cannot_duplicate_an_assessment_using_two_exam_wrappers`; `tests/test_academic.py::AcademicTests.test_sql_governed_and_survey_immutability_and_independence`.

### OP-92 — Enter and approve a survey aggregate with explicit denominator

**Actors:** operator, moderator. **Status:** implemented with local acceptance.

**Prerequisites:** Approved outcomes plan External survey evidence reference available

**Normal flow and expected result:** Record population, respondents, positive count and evidence reference Independently approve latest revision Use configured respondents or population denominator

**Alternate, failure and boundary checks:** Positive count exceeds respondents Respondents exceed population Insufficient minimum sample Stale revision Unapproved correction withholds result

**State effect:** Use configured respondents or population denominator

**Entry points:** GUI: Academic: survey evidence; API actions: `academic_survey_set`, `academic_survey_approve`.

**Database / reports:** `academic_surveys`, `academic_survey_approvals`; `academic_survey`, `academic_outcomes`.

**Named automated evidence:** `tests/test_academic.py::AcademicTests.test_survey_invalid_counts_and_stale_revision`; `tests/test_academic.py::AcademicTests.test_survey_correction_pending_supersedes_previously_approved_revision`; `tests/test_academic.py::AcademicTests.test_survey_role_and_course_scoping`.

**Limits:** Individual survey collection and respondent validation are external Entered aggregate must be reconciled with original evidence

### OP-93 — Reconcile PO/PSO direct and indirect attainment with pending-data controls

**Actors:** owner, operator, moderator, release, analyst, auditor. **Status:** implemented with local acceptance.

**Prerequisites:** Approved outcomes policy Approved source records and survey

**Normal flow and expected result:** Compute weighted exam CO attainment percentages Combine with explicit indirect weight and denominator Show source detail and withhold incomplete outcomes

**Alternate, failure and boundary checks:** Missing marks Open appeal Pending roster No eligible direct cohort Missing/unapproved survey Zero denominator cannot become zero attainment

**State effect:** Show source detail and withhold incomplete outcomes

**Entry points:** GUI: Reports: academic_outcomes / academic_survey; API actions: `report`.

**Database / reports:** `academic_governed_plans`, `academic_surveys`, `responses`; `academic_outcomes`, `academic_survey`.

**Named automated evidence:** `tests/test_academic.py::AcademicTests.test_outcome_weighted_direct_indirect_exact_math`; `tests/test_academic.py::AcademicTests.test_outcome_population_denominator_counts_nonresponse_explicitly`; `tests/test_academic.py::AcademicTests.test_outcome_appeal_and_pending_roster_withhold`; `tests/test_academic.py::AcademicTests.test_outcome_empty_and_exempt_denominators_are_not_zero`; `tests/test_academic.py::AcademicTests.test_outcome_absent_policy_and_pso_mapping`.

### OP-94 — Approve cumulative curriculum, equivalence and repeat-attempt policy

**Actors:** owner, moderator. **Status:** implemented with local acceptance.

**Prerequisites:** Approved semester plans Declared curriculum course equivalences

**Normal flow and expected result:** Create cumulative plan with course keys and repeat policy Independently approve immutable plan Reject inconsistent credits, scales or reused assessments

**Alternate, failure and boundary checks:** Duplicate semester/course Duplicate package reused across attempts Different grade scales or credits Unknown course key Absent institutional repeat rule

**State effect:** Reject inconsistent credits, scales or reused assessments

**Entry points:** GUI: Academic: cumulative plan; API actions: `academic_plan_save`, `academic_plan_approve`.

**Database / reports:** `academic_governed_plans`, `academic_governed_approvals`, `academic_plans`; `academic_cumulative`.

**Named automated evidence:** `tests/test_academic.py::AcademicTests.test_cumulative_rejects_reused_assessment_packages`; `tests/test_academic.py::AcademicTests.test_cumulative_rejects_credit_mismatch_and_disguised_course_repeats`; `tests/test_academic.py::AcademicTests.test_cumulative_incomplete_mapping_and_duplicate_semester_rejected`.

### OP-95 — Calculate cumulative GPA and earned credits across repeat attempts

**Actors:** owner, operator, moderator, release, analyst, auditor. **Status:** implemented with local acceptance.

**Prerequisites:** Approved cumulative plan Candidate has eligible semester records

**Normal flow and expected result:** Select latest, highest or all attempts exactly as approved Compute credit-weighted points and count earned curriculum credits once Withhold if enrolled required attempt is pending

**Alternate, failure and boundary checks:** Pending appeal or mark Missing all attempts for a curriculum key Failed attempts Repeat passed course Unrelated course membership revoked

**State effect:** Withhold if enrolled required attempt is pending

**Entry points:** GUI: Reports: academic_cumulative; API actions: `report`.

**Database / reports:** `academic_governed_plans`, `academic_plans`, `responses`; `academic_cumulative`.

**Named automated evidence:** `tests/test_academic.py::AcademicTests.test_cumulative_repeat_policies_and_no_duplicate_earned_credits`; `tests/test_academic.py::AcademicTests.test_cumulative_pending_repeat_cannot_silently_select_prior_grade`; `tests/test_academic.py::AcademicTests.test_cumulative_optional_repeat_roster_does_not_invent_enrollment`; `tests/test_academic.py::AcademicTests.test_cumulative_credit_weighting_missing_curriculum_and_revoked_scope`.

**Limits:** Output is an institutional-policy calculation It is not a certified university transcript

### OP-96 — Register independently adjudicated live-model reference labels

**Actors:** operator, moderator. **Status:** implemented with local acceptance.

**Prerequisites:** Completed independent faculty adjudication Stored live provider digest and result

**Normal flow and expected result:** Import reference snapshot and declared partition Label critical errors separately for analytic and fuzzy targets, or use the documented explicit shared-scope declaration; ambiguous scalar input is rejected. Bind label to exact result, package, faculty cycle and answer hash Separately approve label

**Alternate, failure and boundary checks:** Demo provider Missing engine or digest provenance Changed package/result Same candidate or answer across partitions Unapproved or stale reference

**State effect:** Separately approve label

**Entry points:** GUI: Research governance: reference labels; API actions: `governance_reference_import`, `governance_reference_approve`.

**Database / reports:** `governance_labels`, `governance_label_approvals`, `results`, `reviews`, `decisions`; `governance_labels`.

**Named automated evidence:** `tests/test_governance.py::GovernanceTests.test_demo_results_cannot_be_registered`; `tests/test_governance.py::GovernanceTests.test_label_import_batch_atomicity`; `tests/test_governance.py::GovernanceTests.test_student_partition_lock_and_duplicate_label`; `tests/test_governance.py::GovernanceTests.test_unapproved_label_prevents_fit`.

### OP-97 — Fit and approve a provenance-bound calibration and conformal asset

**Actors:** owner, moderator. **Status:** implemented with local acceptance.

**Prerequisites:** Enough approved distinct calibration students Homogeneous exact package and model binding

**Normal flow and expected result:** Fit declared correctness-event isotonic mapping Compute student-cluster conformal residual quantile Persist frozen configuration and approve independently

**Alternate, failure and boundary checks:** Insufficient distinct students Duplicate answers Mixed model/engine/package Invalid thresholds Self approval Monitoring/test labels used for fitting

**State effect:** Persist frozen configuration and approve independently

**Entry points:** GUI: Research governance: calibration assets; API actions: `governance_asset_register`, `governance_asset_approve`.

**Database / reports:** `governance_assets`, `governance_asset_approvals`, `governance_labels`; `governance_assets`.

**Named automated evidence:** `tests/test_governance.py::GovernanceTests.test_isotonic_and_conformal_exact_numerics`; `tests/test_governance.py::GovernanceTests.test_sample_floor_and_config_input_validation`; `tests/test_governance.py::GovernanceTests.test_independent_approval_even_after_role_change`; `tests/test_governance.py::GovernanceTests.test_asset_immutable_sql_guards`.

**Limits:** Stored approval is not a statistical validity guarantee Real representative labels and exchangeability remain required

### OP-98 — Request held-out calibrated research advice without changing official marks

**Actors:** owner, operator, release, analyst, auditor. **Status:** implemented with local acceptance.

**Prerequisites:** Active approved asset Matching eligible stored live result Candidate excluded from calibration population

**Normal flow and expected result:** Validate asset references and provenance afresh Return calibrated event probability, interval and ACCEPT/QUICK_VERIFY/FULL_REVIEW advice Keep official route FULL_REVIEW and require two reviews, moderation and release

**Alternate, failure and boundary checks:** In-sample student Changed model or configuration Missing model result Suspended asset Course pause Withdrawn or appealed response Blind moderator cannot use advice endpoint

**State effect:** Keep official route FULL_REVIEW and require two reviews, moderation and release

**Entry points:** GUI: Research governance: assess; API actions: `governance_assess`.

**Database / reports:** `governance_assets`, `governance_labels`, `results`, `responses`; `governance_assets`.

**Named automated evidence:** `tests/test_governance.py::GovernanceTests.test_accept_is_only_advisory`; `tests/test_governance.py::GovernanceTests.test_wide_interval_retains_full_review`; `tests/test_governance.py::GovernanceTests.test_calibration_student_reuse_fails_closed`; `tests/test_governance.py::GovernanceTests.test_changed_binding_fails_closed`; `tests/test_governance.py::GovernanceTests.test_critical_safety_flags_fail_closed`; `tests/test_governance.py::GovernanceTests.test_diagram_fails_closed`; `tests/test_governance.py::GovernanceTests.test_stale_calibration_after_appeal_fails_closed`; `tests/test_governance.py::GovernanceTests.test_matching_calibration_answer_hash_fails_closed_without_label_import`.

**Limits:** Advice is not the source autonomous selective release controller No quick-verify faculty branch is activated

### OP-99 — Evaluate a labeled monitoring window and suspend on declared breach

**Actors:** owner, moderator. **Status:** implemented with local acceptance.

**Prerequisites:** Approved asset Distinct approved monitoring labels Configured minimum sample

**Normal flow and expected result:** Calculate declared labeled error, coverage and related diagnostic statistics Record exact window label IDs and validity Suspend asset and optionally pause course on configured breach

**Alternate, failure and boundary checks:** Insufficient sample Calibration leakage Stale labels after appeal Foreign course Invalid control limits No metric fabricated when labels are unavailable

**State effect:** Suspend asset and optionally pause course on configured breach

**Entry points:** GUI: Research governance: monitoring; API actions: `governance_monitor`.

**Database / reports:** `governance_windows`, `governance_window_labels`, `governance_asset_events`, `policies`; `governance_monitoring`.

**Named automated evidence:** `tests/test_governance.py::GovernanceTests.test_monitoring_denominators_and_valid_window`; `tests/test_governance.py::GovernanceTests.test_small_window_invalid_no_pause_then_grows`; `tests/test_governance.py::GovernanceTests.test_pending_monitoring_labels_are_counted_and_block_rate`; `tests/test_governance.py::GovernanceTests.test_monitoring_cherry_pick_rejected`; `tests/test_governance.py::GovernanceTests.test_breach_without_pause_suspends_only_asset`; `tests/test_governance.py::GovernanceTests.test_appealed_monitoring_label_cannot_disappear_from_denominator`.

**Limits:** Monitoring runs on explicit request No unattended scheduler or subgroup fairness certification Historical window metrics remain immutable; references_current identifies when later label correction invalidates their current use.

### OP-100 — Suspend or reactivate research asset with reason and retained event history

**Actors:** owner, moderator. **Status:** implemented with local acceptance.

**Prerequisites:** Independently approved asset

**Normal flow and expected result:** Append active or suspended event with reason Reactivation revalidates original reference snapshots Never automatically unpause a paused course

**Alternate, failure and boundary checks:** Changed faculty reference Unapproved asset Unknown status History overwrite Resuming advice cannot bypass faculty release

**State effect:** Never automatically unpause a paused course

**Entry points:** GUI: Research governance: asset status; API actions: `governance_asset_status`.

**Database / reports:** `governance_asset_events`, `governance_assets`; `governance_assets`.

**Named automated evidence:** `tests/test_governance.py::GovernanceTests.test_draft_suspended_missing_assets_fail_closed`; `tests/test_governance.py::GovernanceTests.test_stale_calibration_after_appeal_fails_closed`.

### OP-101 — Register a verified candidate email and revise or disable it safely

**Actors:** operator, release. **Status:** implemented with local acceptance.

**Prerequisites:** Candidate exists in authorized course Authoritative identity/email register checked

**Normal flow and expected result:** Save explicit verified email with reason and expected revision Append accountable update Old queued delivery bound to prior revision becomes unusable

**Alternate, failure and boundary checks:** Header injection Invalid address Wrong candidate/course Stale revision Unverified boolean Disabled verifier or revoked scope

**State effect:** Old queued delivery bound to prior revision becomes unusable

**Entry points:** GUI: Delivery: verified recipient; API actions: `delivery_contact_save`, `delivery_contact_disable`.

**Database / reports:** `delivery_contacts`, `audit`; `delivery_outbox`.

**Named automated evidence:** `tests/test_delivery.py::DeliveryTests.test_contact_requires_verified_revision_and_plain_address`; `tests/test_delivery.py::DeliveryTests.test_contact_disabled_blocks_and_corrected_mapping_can_requeue`; `tests/test_delivery.py::DeliveryTests.test_contact_verifier_revocation_blocks_delivery`.

### OP-102 — Explicitly queue a current ERP batch for configured HTTPS delivery

**Actors:** release. **Status:** implemented with local acceptance.

**Prerequisites:** Current pending immutable release batch Deployment adapter configured separately

**Normal flow and expected result:** Select current batch and idempotency key Create durable unique delivery job with payload hash Queue only after source and actor checks

**Alternate, failure and boundary checks:** Stale batch after appeal Duplicate source Changed repeated request Operator queues ERP User-supplied destination Course paused

**State effect:** Queue only after source and actor checks

**Entry points:** GUI: Delivery: ERP queue; API actions: `delivery_queue`.

**Database / reports:** `delivery_jobs`, `release_export_batches`, `delivery_events`; `delivery_outbox`.

**Named automated evidence:** `tests/test_delivery.py::DeliveryTests.test_queue_idempotency_and_different_parameters_conflict`; `tests/test_delivery.py::DeliveryTests.test_queue_role_and_contact_scope`; `tests/test_delivery.py::DeliveryTests.test_appeal_before_send_blocks_without_transport_call`.

### OP-103 — Transmit ERP data and require matching durable destination receipt

**Actors:** delivery worker. **Status:** implemented with local acceptance.

**Prerequisites:** Explicit queued ERP job Server-owned HTTPS endpoint and credentials enabled

**Normal flow and expected result:** Claim bounded lease Send outside database transaction using stable idempotency key Recheck source and authorization before acknowledging locally

**Alternate, failure and boundary checks:** TLS failure Redirect Wrong receipt/hash/key Oversized/malformed receipt Destination timeout Source changes after send Revoked sender during send

**State effect:** Recheck source and authorization before acknowledging locally

**Entry points:** GUI: Delivery job status and CLI worker; application CLI: `delivery-worker`.

**Database / reports:** `delivery_jobs`, `delivery_attempts`, `delivery_events`, `release_export_batches`, `release_export_events`; `delivery_outbox`, `delivery_attempts`.

**Named automated evidence:** `tests/test_delivery.py::DeliveryTests.test_erp_success_acks_existing_export_and_persists_attempt`; `tests/test_delivery.py::TransportTests.test_https_redirect_is_not_followed`; `tests/test_delivery.py::TransportTests.test_receipt_duplicate_keys_and_nonfinite_numbers_rejected`; `tests/test_delivery.py::DeliveryTests.test_appeal_during_send_withholds_local_ack_requires_reconcile`; `tests/test_recovery_workflows.py::RecoveryWorkflowTests.test_empty_delivery_worker_does_not_send_or_require_credentials`.

**Limits:** Remote duplicate prevention requires destination idempotency After-send source change requires destination reconciliation No actual VCET ERP integration is claimed by a mock fixture

### OP-104 — Queue and transmit a generic candidate email notification

**Actors:** operator, release, delivery worker. **Status:** implemented with local acceptance.

**Prerequisites:** Candidate notification Active verified course recipient SMTP enabled in server configuration

**Normal flow and expected result:** Queue specific notification Send generic update message with no mark or bearer token Record SMTP acceptance separately from recipient delivery

**Alternate, failure and boundary checks:** Changed recipient revision Disabled recipient Missing TLS/auth configuration SMTP rejection Connection loss No automatic discovery of student addresses

**State effect:** Record SMTP acceptance separately from recipient delivery

**Entry points:** GUI: Delivery: email queue; API actions: `delivery_queue`; application CLI: `delivery-worker`.

**Database / reports:** `delivery_jobs`, `delivery_contacts`, `integration_notifications`, `delivery_attempts`; `delivery_outbox`, `delivery_attempts`.

**Named automated evidence:** `tests/test_delivery.py::DeliveryTests.test_email_fixed_minimal_body_and_smtp_outcome`; `tests/test_delivery.py::TransportTests.test_smtp_ssl_auth_and_fixed_content`; `tests/test_delivery.py::TransportTests.test_starttls_failure_never_authenticates`.

**Limits:** SMTP acceptance does not prove inbox receipt No SMS/WhatsApp provider is bundled

### OP-105 — Recover an ambiguous delivery and retry with stable idempotency

**Actors:** release, operator, delivery worker. **Status:** implemented with local acceptance.

**Prerequisites:** Timed-out or interrupted durable attempt Remote result reconciled by staff

**Normal flow and expected result:** Expire stale sending lease as ambiguous Record explicit retry reason and preserve send key Fence any late completion from old worker

**Alternate, failure and boundary checks:** Uncertain remote acceptance Stale source Changed recipient Retry an acknowledged or blocked job Attempting to cancel an in-flight message

**State effect:** Fence any late completion from old worker

**Entry points:** GUI: Delivery: retry/cancel; API actions: `delivery_retry`, `delivery_cancel`; application CLI: `delivery-worker`.

**Database / reports:** `delivery_jobs`, `delivery_attempts`, `delivery_events`; `delivery_outbox`, `delivery_attempts`.

**Named automated evidence:** `tests/test_delivery.py::DeliveryTests.test_failure_retry_preserves_remote_idempotency_key`; `tests/test_delivery.py::DeliveryTests.test_lease_expiry_marks_ambiguous_and_requires_explicit_retry`; `tests/test_delivery.py::DeliveryTests.test_ack_after_expired_lease_is_ambiguous`; `tests/test_delivery.py::DeliveryTests.test_two_workers_cannot_send_same_live_claim`.

**Limits:** A remote send cannot be rolled back by SQLite SMTP retries may duplicate notifications

### OP-106 — Keep transport credentials and sensitive payloads out of operational evidence

**Actors:** operator, release, auditor. **Status:** implemented with local acceptance.

**Prerequisites:** Delivery records exist Permitted scoped report role

**Normal flow and expected result:** Inspect outbox and attempt reports Expose status, hashes and receipt references Do not expose bearer credentials, SMTP passwords or complete ERP payload in delivery reports

**Alternate, failure and boundary checks:** Exception embeds token/address Auditor recipient email exposure Cross-course job ID Operator reads ERP-only job Raw endpoint supplied through API

**State effect:** Do not expose bearer credentials, SMTP passwords or complete ERP payload in delivery reports

**Entry points:** GUI: Delivery state and Reports; API actions: `state`, `report`.

**Database / reports:** `delivery_jobs`, `delivery_attempts`, `delivery_contacts`; `delivery_outbox`, `delivery_attempts`.

**Named automated evidence:** `tests/test_delivery.py::DeliveryTests.test_reports_all_formats_and_scope`; `tests/test_delivery.py::DeliveryTests.test_state_has_notification_choices_and_masks_auditor_addresses`.

### OP-107 — Reject incomplete or counterfeit database integrity guards

**Actors:** server administrator. **Status:** implemented with local acceptance.

**Prerequisites:** Existing supported-version database

**Normal flow and expected result:** Validate version-specific schema objects as well as rows Reject missing trigger, replacement no-op trigger or removed unique index Do not certify or back up an invalid schema

**Alternate, failure and boundary checks:** Empty/foreign database Same-name tampered SQL Dropped review/audit guard Removed live-job uniqueness Verification must not repair source

**State effect:** Do not certify or back up an invalid schema

**Entry points:** GUI: CLI check / backup / restore; application CLI: `check`, `backup`.

**Database / reports:** `metadata`, `audit`, `sqlite_schema`; `audit`.

**Named automated evidence:** `tests/test_audit_regressions.py::SchemaAttestationTests.test_removed_review_immutability_trigger_is_not_a_valid_snapshot`; `tests/test_audit_regressions.py::SchemaAttestationTests.test_same_name_noop_trigger_cannot_impersonate_schema_guard`; `tests/test_audit_regressions.py::SchemaAttestationTests.test_missing_worker_unique_index_is_not_a_valid_snapshot`; `tests/test_audit_regressions.py::SchemaAttestationTests.test_incomplete_guards_cannot_be_backed_up_as_verified_database`.

### OP-108 — Automatic curriculum-source registration and licensed chunk extraction

**Actors:** owner, authorized course content reader. **Status:** implemented with local acceptance.

**Prerequisites:** Approved source rights, access classification, course key/version and inclusive effective interval are supplied.

**Normal flow and expected result:** Upload bounded TXT, DOCX or PDF and retain exact original bytes, parser identity, hashes and anchored chunks. Inspect source text and original; download identical bytes through the course-authorized action.

**Alternate, failure and boundary checks:** Wrong role/course; invalid base64/path; unsupported or corrupt document; duplicate source version; absent rights declaration; restricted-source access; extraction/OCR failure.

**State effect:** Append immutable curriculum_sources and curriculum_chunks; upload is audited, while authorized download is read-only.

**Entry points:** GUI: Curriculum sources: Upload, inspect chunks, download original; API actions: `curriculum_upload`, `curriculum_download`.

**Database / reports:** `curriculum_sources`, `curriculum_chunks`, `audit`; `curriculum_register`.

**Named automated evidence:** `tests/test_curriculum_v14.py::CurriculumTests.test_upload_anchors_and_hashes`; `tests/test_curriculum_v14.py::CurriculumTests.test_upload_rights_must_be_explicit`; `tests/test_curriculum_v14.py::CurriculumTests.test_source_original_and_chunks_immutable`; `tests/test_curriculum_v14.py::CurriculumTests.test_download_returns_exact_original`; `tests/test_curriculum_v14.py::CurriculumTests.test_real_pdf_text_extraction`; `tests/test_curriculum_v14.py::CurriculumTests.test_docx_extraction_real_paragraph_anchors`.

**Limits:** PDF/OCR/model/document quality and source rights require faculty inspection. Upload/page/chunk limits are documented in V14_CURRICULUM.md; no automated legal or diagram-understanding claim.

Historical identifier retained. Current operational detail: OP-127.

### OP-109 — Institutional SSO/LDAP login and automated affiliation lifecycle

**Actors:** institution identity administrator. **Status:** not implemented.

**Prerequisites:** Actual identity-provider protocol and metadata supplied

**Normal flow and expected result:** Bind verified institutional identity Map approved affiliation to role and course Revoke on institutional account termination

**Alternate, failure and boundary checks:** Wrong issuer/audience Unverified domain Removed affiliation Break-glass access

**State effect:** Revoke on institutional account termination

**Entry points:** GUI: Local login exists; SSO adapter not implemented.

**Database / reports:** `users`, `sessions`, `course_members`; No dedicated report.

**Evidence:** No direct named automated regression is asserted. Complete the declared acceptance procedure or backlog disposition; adjacent code is insufficient.

**Limits:** Requires actual VCET identity-provider contract and configuration

### OP-110 — Autonomous diagram interpretation and vision grading validation

**Actors:** faculty, model administrator. **Status:** not implemented.

**Prerequisites:** Approved multimodal model and labeled diagram corpus

**Normal flow and expected result:** Infer diagram content against original image Evaluate false interpretations and scoring error Apply approved release policy

**Alternate, failure and boundary checks:** Misleading caption Missing labels Handwriting/equations Image prompt injection

**State effect:** Apply approved release policy

**Entry points:** GUI: Original-image human review implemented.

**Database / reports:** `ingestion_documents`, `ingestion_pages`; `ingestion_register`.

**Evidence:** No direct named automated regression is asserted. Complete the declared acceptance procedure or backlog disposition; adjacent code is insufficient.

**Limits:** Faculty diagram marking is implemented Automatic image interpretation is not

### OP-111 — Activate source three-way selective grading and quick-verify branch

**Actors:** operator, owner, result worker. **Status:** partial with explicit limits.

**Prerequisites:** A current approved policy and successful compatible result exist; calibrated evidence, health and course/source eligibility are current.

**Normal flow and expected result:** Route automatically after stored result or request an idempotent policy/response route explicitly. Choose AUTO_ACCEPT, AUDIT_REVIEW, QUICK_VERIFY or FULL_REVIEW and freeze probability, interval, policy/context hashes and reasons. Expose separately labeled formative feedback only while its current eligibility remains valid.

**Alternate, failure and boundary checks:** Summative context, boundary crossing, missing/stale calibration or monitor, source issue, unsafe flag, appeal/withdrawal, expired policy, reused idempotency key with different parameters.

**State effect:** Append immutable selective_routes and separately projected formative outcomes; official response status, mark and release timestamp remain unchanged.

**Entry points:** GUI: Formative feedback: route action and route history; API actions: `selective_route`.

**Database / reports:** `selective_routes`, `selective_policies`, `selective_policy_events`, `governance_assets`, `governance_windows`, `assurance_monitor_runs`, `responses`, `results`, `audit`; `selective_routes`.

**Named automated evidence:** `tests/test_selective.py::SelectiveTests.test_operational_autoaccept_and_deterministic_audit`; `tests/test_selective.py::SelectiveTests.test_quick_route_keeps_official_response_untouched`; `tests/test_selective.py::SelectiveTests.test_summative_never_autoaccepts`; `tests/test_selective.py::SelectiveTests.test_consequential_interval_boundary_forces_full`; `tests/test_selective.py::SelectiveTests.test_missing_or_stale_monitor_blocks_route`; `tests/test_selective.py::SelectiveTests.test_stale_routing_version_and_idempotency`.

**Limits:** All three selective branches and bounded adaptation are executable for governed formative use; summative official review/moderation/release remains independent. No autonomous summative publication or empirically guaranteed threshold is claimed. See OP-131 and OP-133–OP-135.

Historical identifier retained. Current operational detail: OP-134.

### OP-112 — Cause-specific automatic retries and adaptive evidence retrieval

**Actors:** operator, worker, model administrator. **Status:** implemented with local acceptance.

**Prerequisites:** Approved package specifies registered views, fixed thresholds, authorized adapters and call/token limits.

**Normal flow and expected result:** Execute one to seven registered views; expand authorized retrieval once if insufficient. Add at most two unused frozen views for unresolved dispersion with adequate evidence; optionally remove one syntactic JSON fence. Retry unknown semantic support only with a separately pinned fallback; preserve attempts, costs and stop reason.

**Alternate, failure and boundary checks:** Hard contradiction, invalid citation, injection, unknown model or schema failure stops scoring. Exhausted budget stops before the next provider request; unresolved coverage/dispersion forces human review.

**State effect:** Persist immutable result/attempt provenance and operational flags; no retry rewrites official marks or erases an unfavorable observation.

**Entry points:** GUI: Advanced package evaluation JSON, queue and response trace; API actions: `enqueue`, `retry`, `replay`.

**Database / reports:** `packages`, `responses`, `jobs`, `results`, `audit`; `research`, `evidence`, `errors`.

**Named automated evidence:** `tests/test_v14_method.py::AdaptiveControlTests.test_dispersion_adds_only_two_registered_views`; `tests/test_v14_method.py::AdaptiveControlTests.test_reserved_token_budget_stops_before_unaffordable_call`; `tests/test_v14_method.py::AdaptiveControlTests.test_hard_contradiction_never_seeks_favorable_views`; `tests/test_v14_method.py::AdaptiveControlTests.test_single_fence_repair_is_syntax_only_and_audited`; `tests/test_v14_method.py::AdaptiveControlTests.test_authorized_retrieval_expansion_uses_same_immutable_sources`; `tests/test_v14_method.py::AdaptiveControlTests.test_unknown_semantic_support_can_use_one_pinned_fallback`; `tests/test_v14_method.py::AdaptiveControlTests.test_semantic_contradiction_is_not_overruled_by_fallback`.

**Limits:** Controlled views may be dependent. Budget reservations are not measured billing; missing actual token counts stay null. Registered thresholds require empirical validation.

Historical identifier retained. Current operational detail: OP-131.

### OP-113 — Correct a submitted review while retaining independent scoring conditions

**Actors:** reviewer, moderator acting as reviewer. **Status:** implemented with local acceptance.

**Prerequisites:** Only one review exists in the current eligible cycle, its original submission was sealed, and no adjudication or incompatible exposure has occurred.

**Normal flow and expected result:** Enter bounded criterion marks, reconciled total, controlled reason and feedback against current response/review versions. Append a correction and project the latest effective review while retaining the original, seal and every correction.

**Alternate, failure and boundary checks:** Second review or decision closes window; legacy unsealed review; stale revision; different author/course; expired assignment; invalid total; appeal-cycle blindness.

**State effect:** Append assurance_review_corrections, increment response revision and preserve original reviews/seals; no deletion or silent supersession.

**Entry points:** GUI: Response review: controlled correction form; API actions: `assurance_review_correct`.

**Database / reports:** `reviews`, `assurance_review_seals`, `assurance_review_corrections`, `responses`, `audit`; `assurance_corrections`, `moderation`.

**Named automated evidence:** `tests/test_v14_assurance.py::AssuranceTests.test_original_retained_effective_projection_and_blind_window`; `tests/test_v14_assurance.py::AssuranceTests.test_second_review_closes_correction_window`; `tests/test_v14_assurance.py::AssuranceTests.test_legacy_unsealed_review_never_claimed_blind`; `tests/test_v14_assurance.py::AssuranceTests.test_author_scope_stale_and_inconsistent_marks_rejected`; `tests/test_v14_assurance.py::AssuranceTests.test_correction_and_seal_history_immutable`.

**Limits:** Closed or unprovable blind windows require formal independent adjudication/appeal; unrestricted historical mark editing is not offered.

Historical identifier retained. Current operational detail: OP-136.

### OP-114 — Correct candidate identity or migrate assessment versions in bulk

**Actors:** operator, moderator. **Status:** not implemented.

**Prerequisites:** Verified institutional identity correction and approved affected-set plan

**Normal flow and expected result:** Validate exact identity/package mapping Rebind portal, roster and report effects with two-person approval Retain immutable old/new relationship

**Alternate, failure and boundary checks:** Ambiguous student Released record Active appeal Duplicate candidate Changed rubric maxima

**State effect:** Retain immutable old/new relationship

**Entry points:** GUI: Same-identity answer correction and issue holds exist.

**Database / reports:** `responses`, `academic_roster`, `candidate_tokens`; `workflow_issues`.

**Evidence:** No direct named automated regression is asserted. Complete the declared acceptance procedure or backlog disposition; adjacent code is insufficient.

**Limits:** No automatic identity reassignment or bulk mark migration

### OP-115 — Apply approved retention erasure and legal-hold lifecycle

**Actors:** institution records officer. **Status:** not implemented.

**Prerequisites:** Actual retention schedule, authorization and backup policy supplied

**Normal flow and expected result:** Track hold and disposal eligibility Erase approved copies with accountable evidence Reconcile restores and backup retention

**Alternate, failure and boundary checks:** Unresolved appeal Active legal hold Deletion destroys grade evidence Backup resurrects erased data

**State effect:** Reconcile restores and backup retention

**Entry points:** GUI: Archival/withdrawal/revocation exist.

**Database / reports:** `responses`, `audit`; No dedicated report.

**Evidence:** No direct named automated regression is asserted. Complete the declared acceptance procedure or backlog disposition; adjacent code is insufficient.

**Limits:** Withdrawal is not erasure No invented retention period

### OP-116 — Signed archival exports and complete model/index replay

**Actors:** authorized recipient, auditor using redacted mode, trusted local archive custodian. **Status:** partial with explicit limits.

**Prerequisites:** Signing key is outside project/archive; verifier obtains the public trust key independently; full export has current rights grant.

**Normal flow and expected result:** Export bounded scoped evidence with manifest, Ed25519 signature, code/config/assets and permitted original histories. Verify exact members/hashes against independently trusted key; replay stored observations and numerical decisions without a new model request. State explicitly when redaction, missing context or archived engine mismatch prevents reproduction.

**Alternate, failure and boundary checks:** Tampered/missing/extra member; duplicate/path-traversal/symlink entry; untrusted archive-carried key; wrong engine; leaked key; missing grant; blinded moderator or foreign course; payload bound exceeded.

**State effect:** Read and audit an authorized archive export; no source record, official result or private key is rewritten or embedded.

**Entry points:** GUI: Signed evidence archive; python -m certigrade.replay keygen/export/verify/replay; API actions: `replay_export`.

**Database / reports:** `replay_export_permissions`, `responses`, `results`, `packages`, `reviews`, `assurance_review_seals`, `assurance_review_corrections`, `assurance_evidence_links`, `curriculum_sources`, `curriculum_chunks`, `audit`; `audit`, `research`.

**Named automated evidence:** `tests/test_v14_replay.py::ReplayV14Tests.test_valid_signature_uses_external_trust_key`; `tests/test_v14_replay.py::ReplayV14Tests.test_stored_observation_replay_calls_no_model`; `tests/test_v14_replay.py::ReplayV14Tests.test_path_traversal_rejected_without_extracting`; `tests/test_v14_replay.py::ReplayV14Tests.test_extra_unsigned_member_rejected`; `tests/test_v14_replay.py::ReplayV14Tests.test_archive_contains_no_private_key_or_staff_password_hash`; `tests/test_v14_replay.py::ReplayV14Tests.test_full_archive_preserves_assurance_and_source_provenance_members`.

**Limits:** External model weights are identified but not bundled. Redacted commitments are not full-content replay; PDF/A and an external timestamp/checkpoint service are not supplied.

Historical identifier retained. Current operational detail: OP-146.

### OP-117 — Continuous scheduled drift and subgroup monitoring

**Actors:** monitor worker, server administrator, owner, moderator. **Status:** partial with explicit limits.

**Prerequisites:** An independently approved due schedule exists; worker has authorized local application access.

**Normal flow and expected result:** Run python -m certigrade --db <database> monitor-worker --once, or the bounded interval loop. Recheck stored owner authority and exact asset; consume complete eligible unused monitoring census once per due slot. Preserve completed/invalid/no-label/blocked/failed outcome; suspend asset on noncompleted safety window and withhold stale formative feedback.

**Alternate, failure and boundary checks:** Duplicate slot; missing labels; invalid corrected references; failed governance transaction; disabled account; stale worker/monitor health; no fabricated coverage/error denominator.

**State effect:** Append assurance_monitor_runs and valid governance windows/label links; record suspension events atomically after failed-window rollback.

**Entry points:** GUI: Assurance monitoring results plus monitor-worker CLI; application CLI: `monitor-worker`.

**Database / reports:** `assurance_monitor_runs`, `assurance_monitor_schedules`, `assurance_schedule_approvals`, `assurance_schedule_disables`, `governance_windows`, `governance_window_labels`, `governance_asset_events`, `governance_labels`, `audit`; `assurance_monitoring`, `governance_monitoring`, `operations_metrics`.

**Named automated evidence:** `tests/test_v14_assurance.py::MonitoringScheduleTests.test_valid_real_governance_window_idempotency_and_freshness`; `tests/test_v14_assurance.py::MonitoringScheduleTests.test_real_monitor_to_selective_feedback_and_stale_revocation`; `tests/test_v14_assurance.py::MonitoringScheduleTests.test_missing_labels_suspends_without_fabricating_statistics`; `tests/test_v14_assurance.py::MonitoringScheduleTests.test_failed_monitor_rolls_back_partial_window_and_records_failure`.

**Limits:** Independently approved scheduled labeled windows and automatic suspension are implemented. Subgroup analyses are executable offline but continuous subgroup-fairness certification, adequate actual labels and institutional validation are not supplied.

Historical identifier retained. Current operational detail: OP-139.

### OP-118 — Institutional browser, accessibility, deployment and live-model acceptance

**Actors:** VCET acceptance team, faculty, students, server administrator. **Status:** local validation required.

**Prerequisites:** Final source digest and intended deployment environment

**Normal flow and expected result:** Execute supported browser keyboard/mobile flows Validate selected real OCR/model/data/configuration Reconcile actual institutional rules and ERP receipt Sign scoped acceptance record

**Alternate, failure and boundary checks:** Unavailable browser/model Unsupported language/font Unmeasured load Model accuracy inadequate Policy unresolved

**State effect:** Sign scoped acceptance record

**Entry points:** GUI: All implemented GUI workflows; API actions: `state`, `report`.

**Database / reports:** `metadata`, `audit`; No dedicated report.

**Evidence:** No direct named automated regression is asserted. Complete the declared acceptance procedure or backlog disposition; adjacent code is insufficient.

**Limits:** Automated and mock tests do not substitute for actual institutional acceptance

### OP-119 — Assign and record an owner research quick check without unblinding faculty

**Actors:** moderator, owner. **Status:** implemented with local acceptance.

**Prerequisites:** Current approved asset returns QUICK_VERIFY advice. Assigned owner has active course membership.

**Normal flow and expected result:** Assign a named owner to the exact result and cycle. Assigned owner records confirm or escalate, evidence and reason. Preserve immutable advice and check evidence; official response still requires two independent reviews, moderation and release.

**Alternate, failure and boundary checks:** Unassigned actor, duplicate decision, stale result/cycle, changed asset or lost course access must fail. Research check must not expose machine advice to a blind reviewer/moderator or alter official marks.

**State effect:** Append an advisory quick-check record with no official mark or route mutation.

**Entry points:** GUI: Research governance: quick assignment and check; API actions: `governance_quick_assign`, `governance_quick_check`.

**Database / reports:** `governance_quick_assignments`, `governance_quick_decisions`; `governance_quickchecks`.

**Named automated evidence:** `tests/test_governance.py::GovernanceTests.test_quick_check_assignment_confirmation_and_no_release`; `tests/test_governance.py::GovernanceTests.test_quick_check_suspension_blocks_old_assignment`; `tests/test_governance.py::GovernanceTests.test_state_omits_governance_from_blind_reviewer`; `tests/test_governance.py::GovernanceTests.test_quickcheck_and_label_prior_reason_blinded_on_appeal`.

**Limits:** This older owner-only research quick check remains advisory. The separate uncertain-criteria-first faculty formative workflow is implemented in OP-133–OP-135; its exposure safeguards prevent contamination of official blind review.

### OP-120 — Inspect an issue as investigator and permanently separate investigation from marking

**Actors:** moderator. **Status:** implemented with local acceptance.

**Prerequisites:** Scoped issue exists. Actor has not participated in affected marking.

**Normal flow and expected result:** Explicitly record an issue inspection. Read full investigation notes in that purpose-specific action. Permanently exclude reporter and investigator from grading or release of affected responses, including later appeal cycles. Require recorded inspection before independent issue resolution.

**Alternate, failure and boundary checks:** Wrong role/course; prior affected marker; direct marking after inspection; issue notes hidden in ordinary blind state and reports.

**State effect:** Append immutable inspection record and enforce enduring separation of duties.

**Entry points:** GUI: Workflow: inspect issue before resolving; API actions: `workflow_issue_inspect`.

**Database / reports:** `workflow_issue_inspections`, `workflow_issue_impacts`, `workflow_issues`; `workflow_issues`.

**Named automated evidence:** `tests/test_workflow.py::WorkflowTests.test_explicit_investigation_unblinds_notes_and_excludes_future_marking`; `tests/test_workflow.py::WorkflowTests.test_issue_reporter_cannot_mark_after_dismissal`.

**Limits:** Additional eligible faculty are required when prior markers and investigators exhaust the local staff pool.

### OP-121 — Correct a reference label through approved version history and invalidate stale assets

**Actors:** operator, moderator, owner. **Status:** implemented with local acceptance.

**Prerequisites:** Existing reference label and its latest ID are known. Corrected adjudicated source remains eligible in the same declared partition.

**Normal flow and expected result:** Record separate target-specific critical-error labels for analytic and fuzzy predictions. Import a correction referencing the exact latest label while preserving the partition. Approve the corrected version independently. Retain old labels and render assets that depend on superseded references unavailable; explicitly refit and reapprove a new asset.

**Alternate, failure and boundary checks:** Ambiguous shared critical flag; wrong prior label ID; changed partition; stale or unapproved replacement; old asset used as if current.

**State effect:** Append a new reference revision without changing historical labels, models or official marks.

**Entry points:** GUI: Research governance: reference import/correction and approval; API actions: `governance_reference_import`, `governance_reference_approve`, `governance_asset_register`, `governance_asset_approve`.

**Database / reports:** `governance_labels`, `governance_label_approvals`, `governance_assets`; `governance_labels`, `governance_assets`.

**Named automated evidence:** `tests/test_governance.py::GovernanceTests.test_target_specific_critical_errors_are_not_silently_shared`; `tests/test_governance.py::GovernanceTests.test_ambiguous_scalar_critical_label_rejected`; `tests/test_governance.py::GovernanceTests.test_reference_correction_is_versioned_and_suspends_old_asset_availability`; `tests/test_governance.py::GovernanceTests.test_reference_correction_requires_latest_id_and_same_partition`.

**Limits:** Reference correction does not retroactively recalibrate old official results or establish new statistical validity.

### OP-122 — Govern assessment/source-version effective intervals and gold-retrieval activation gates

**Actors:** owner, independent moderator. **Status:** implemented with local acceptance.

**Prerequisites:** Selected source versions are active, approved, date eligible and have current passed source gates.

**Normal flow and expected result:** Preview canonical selected chunks and binding; save and independently approve an immutable package. Author complete gold labels over all combined package evidence IDs; independently approve and execute its exact retrieval configuration. Activate the passed package for its logical assessment key, preserving activation history.

**Alternate, failure and boundary checks:** Tampered/duplicate chunk; restricted source; source suspension or date mismatch; incomplete combined-pool relevance; failed gold/model dependency; stale activation; conflicting active package; new gold invalidates activation.

**State effect:** Preserve package data plus package gold sets/approvals/runs and activation records; live governed use checks current binding/gates.

**Entry points:** GUI: Curriculum package binding and combined-package gold/activation controls; API actions: `curriculum_bind_preview`, `curriculum_package_gold_save`, `curriculum_package_gold_approve`, `curriculum_package_gold_run`, `curriculum_package_activate`.

**Database / reports:** `packages`, `curriculum_sources`, `curriculum_chunks`, `curriculum_source_events`, `curriculum_package_gold_sets`, `curriculum_package_gold_approvals`, `curriculum_package_gold_runs`, `curriculum_package_activations`, `audit`; `curriculum_retrieval_tests`, `curriculum_register`, `package`, `evidence`.

**Named automated evidence:** `tests/test_curriculum_v14.py::CurriculumTests.test_binding_tamper_and_duplicate_chunks_rejected`; `tests/test_curriculum_v14.py::CurriculumTests.test_package_activation_needs_combined_gold`; `tests/test_curriculum_v14.py::CurriculumTests.test_package_combined_gold_and_active_submit`; `tests/test_curriculum_v14.py::CurriculumTests.test_only_one_active_package_per_assessment_key`; `tests/test_curriculum_v14.py::CurriculumTests.test_package_gold_new_version_blocks_existing_activation`; `tests/test_curriculum_v14.py::CurriculumTests.test_service_package_save_preserves_anchored_whitespace`.

**Limits:** Legacy unbound packages keep migration compatibility and are not relabeled as gate-tested. Deployments requiring mandatory governance must use activated bound versions.

Historical identifier retained. Current operational detail: OP-129.

### OP-123 — Configure and validate a governed retrieval reranker

**Actors:** owner, independent moderator. **Status:** implemented with local acceptance.

**Prerequisites:** Selected source versions are active, approved, date eligible and have current passed source gates.

**Normal flow and expected result:** Freeze bm25, dense or hybrid retrieval plus lexical or pinned local-model reranking and optional token-Jaccard MMR in approved package settings. Rerank only eligible candidates; retain candidate/score/selection traces; execute complete gold queries and replay without model calls.

**Alternate, failure and boundary checks:** Unknown modes; invalid lambda/candidate bound; changed model pin; malformed/duplicate/missing scores or IDs; future/expired/foreign evidence; tampered replay trace.

**State effect:** Immutable package configuration and source/package gold runs bind reranker identity/settings; result traces retain exact selections.

**Entry points:** GUI: Packages: advanced retrieval configuration; curriculum gold gates and result trace; API actions: `package_save`, `package_approve`, `curriculum_gold_run`, `curriculum_package_gold_run`, `replay`.

**Database / reports:** `packages`, `results`, `curriculum_gold_runs`, `curriculum_package_gold_runs`; `evidence`, `research`, `curriculum_retrieval_tests`.

**Named automated evidence:** `tests/test_curriculum_v14.py::RerankingTests.test_dense_mode_genuine_and_pinned`; `tests/test_curriculum_v14.py::RerankingTests.test_mmr_diversity_and_deterministic_tie`; `tests/test_curriculum_v14.py::RerankingTests.test_postprocessing_replay_without_network`; `tests/test_curriculum_v14.py::RerankerHTTPTests.test_real_reranker_http_batches_pins_and_schema`; `tests/test_curriculum_v14.py::RerankerHTTPTests.test_actual_adapter_rejects_pin_drift`.

**Limits:** Lexical reranking and token-Jaccard MMR are explicitly lexical baselines. Pinned model reranking is executable; its real quality and selected model must be independently validated. No pretrained cross-encoder result is claimed.

Historical identifier retained with current configured reranking details; combined-package gate workflow is OP-129.

### OP-124 — Relink criterion evidence and use a governed review-reason taxonomy

**Actors:** eligible reviewer, independent moderator. **Status:** implemented with local acceptance.

**Prerequisites:** Current cycle/stage authorization, valid assignment and an exact approved package source are available.

**Normal flow and expected result:** Select criterion, exact answer/source offsets and text, supports/contradicts/insufficient relation, reason category and explanation. Append a versioned link with hashes and blindness state; inspect permitted history.

**Alternate, failure and boundary checks:** Foreign/future/expired source; Unicode span mismatch; unknown criterion/reason; stale link version; adjudicated state; wrong role; historical links leaking into a new blind appeal cycle.

**State effect:** Append assurance_evidence_links with predecessor/version; the original machine trace and official mark are not overwritten.

**Entry points:** GUI: Response assurance: evidence relink and history; API actions: `assurance_evidence_link`.

**Database / reports:** `assurance_evidence_links`, `responses`, `packages`, `audit`; `assurance_evidence`, `evidence`.

**Named automated evidence:** `tests/test_v14_assurance.py::AssuranceTests.test_exact_span_relinks_are_versioned_and_blinded`; `tests/test_v14_assurance.py::AssuranceTests.test_evidence_scope_offsets_stale_and_roles`; `tests/test_v14_assurance.py::AssuranceTests.test_historical_own_corrections_and_links_hidden_during_appeal`; `tests/test_v14_assurance.py::AssuranceTests.test_correction_and_evidence_report_formats`.

**Limits:** Reason codes use the documented application vocabulary, not an independently editable institutional ontology. Exact quotation links still need human semantic judgment.

Historical identifier retained. Current operational detail: OP-137.

### OP-125 — Record complete retrieval, latency and token-cost telemetry

**Actors:** owner, moderator, analyst, auditor for permitted aggregate reports. **Status:** partial with explicit limits.

**Prerequisites:** Authorized course scope and persisted successful/failed jobs, research attempts and selective audit outcomes are available.

**Normal flow and expected result:** Export research run ledger, allowlisted pseudonymous prediction fields and flattened measured metrics. Export operations counts, completed/failed denominators, measured durations, available diagnostics, route shares and random-audit error outcomes. Keep unavailable measurements/null denominators explicit and distinguish reserved calls from actual provider usage.

**Alternate, failure and boundary checks:** Cross-course export; auditor requests prediction rows; missing successful result; corrupted body digest; no labels/timing/audits; raw answer/credential leakage.

**State effect:** Derive read-only scoped reports and append export audit events; do not create missing telemetry or evaluation labels.

**Entry points:** GUI: Reports: Research runs/predictions/metrics and Operations metrics.

**Database / reports:** `research_runs`, `research_run_attempts`, `jobs`, `results`, `responses`, `selective_routes`, `selective_checks`, `audit`; `research_runs`, `research_predictions`, `research_metrics`, `operations_metrics`.

**Named automated evidence:** `tests/test_research_ops.py::ResearchOperationsTests.test_reports_and_details_cannot_cross_course`; `tests/test_research_ops.py::ResearchOperationsTests.test_empty_operations_denominators_are_not_fabricated`; `tests/test_research_ops.py::ResearchOperationsTests.test_auditor_detail_and_prediction_exports_redact_raw_answers`; `tests/test_v14_integration.py::V14HTTPTests.test_research_queue_worker_detail_and_populated_exports`.

**Limits:** Retrieval attempts, configured call/token reservations, available measured stage/provider usage, operational latency/failure and route/audit denominators are reported. Hardware/GPU/billing telemetry is not fabricated; actual provider usage may be unavailable. See OP-131 and OP-155.

Historical identifier retained. Current operational detail: OP-150.

### OP-126 — Demonstrate multi-host failover and distributed queue consistency

**Actors:** server administrator, release authority. **Status:** not implemented.

**Prerequisites:** Approved capacity, recovery objectives, shared database/queue design and deployment infrastructure are supplied.

**Normal flow and expected result:** Coordinate authenticated multi-host web/worker services over an explicitly migrated database and durable queue. Fail over a host without duplicate jobs, lost committed records or duplicate release. Reconcile backups, leases and externally sent delivery attempts. Demonstrate measured recovery and split-brain protection.

**Alternate, failure and boundary checks:** Network partition; two active leaders; stale worker result; partial migration; inconsistent replicas; lost encryption key; external delivery accepted before failover.

**State effect:** No complete implemented workflow is claimed for this residual requirement. Adjacent supported behavior and its limits are listed below.

**Entry points:** GUI: Single-host operation and recovery commands exist; distributed failover is absent.

**Database / reports:** No persisted application table; No dedicated report.

**Evidence:** No direct named automated regression is asserted. Complete the declared acceptance procedure or backlog disposition; adjacent code is insufficient.

**Limits:** The supplied application targets one host using SQLite, verified backups and fenced local worker attempts. No PostgreSQL migration, distributed queue or multi-host high-availability implementation is supplied.

### OP-127 — Register, inspect and download immutable licensed curriculum documents

**Actors:** owner, authorized course content reader. **Status:** implemented with local acceptance.

**Prerequisites:** Approved source rights, access classification, course key/version and inclusive effective interval are supplied.

**Normal flow and expected result:** Upload bounded TXT, DOCX or PDF and retain exact original bytes, parser identity, hashes and anchored chunks. Inspect source text and original; download identical bytes through the course-authorized action.

**Alternate, failure and boundary checks:** Wrong role/course; invalid base64/path; unsupported or corrupt document; duplicate source version; absent rights declaration; restricted-source access; extraction/OCR failure.

**State effect:** Append immutable curriculum_sources and curriculum_chunks; upload is audited, while authorized download is read-only.

**Entry points:** GUI: Curriculum sources: Upload, inspect chunks, download original; API actions: `curriculum_upload`, `curriculum_download`.

**Database / reports:** `curriculum_sources`, `curriculum_chunks`, `audit`; `curriculum_register`.

**Named automated evidence:** `tests/test_curriculum_v14.py::CurriculumTests.test_upload_anchors_and_hashes`; `tests/test_curriculum_v14.py::CurriculumTests.test_upload_rights_must_be_explicit`; `tests/test_curriculum_v14.py::CurriculumTests.test_source_original_and_chunks_immutable`; `tests/test_curriculum_v14.py::CurriculumTests.test_download_returns_exact_original`; `tests/test_curriculum_v14.py::CurriculumTests.test_real_pdf_text_extraction`; `tests/test_curriculum_v14.py::CurriculumTests.test_docx_extraction_real_paragraph_anchors`.

**Limits:** PDF/OCR/model/document quality and source rights require faculty inspection. Upload/page/chunk limits are documented in V14_CURRICULUM.md; no automated legal or diagram-understanding claim.

### OP-128 — Independently approve source content and a complete gold retrieval gate

**Actors:** owner, independent moderator. **Status:** implemented with local acceptance.

**Prerequisites:** An immutable source version and complete independently authored relevance labels for every chunk exist.

**Normal flow and expected result:** Independently confirm rights and original/chunk accuracy. Save and independently approve a versioned gold query set, retrieval settings and thresholds; run the actual retrieval gate. Activate only a currently passing approved source; suspend or retire with reason and expected event ID.

**Alternate, failure and boundary checks:** Incomplete/nonpositive relevance labels; boolean grades; self-approval; failed model dependency or threshold; overlapping active intervals; stale lifecycle event; newer gold invalidates prior gate.

**State effect:** Append source approvals, gold sets/approvals/runs and lifecycle events; failed runs preserve failure provenance without invented metrics.

**Entry points:** GUI: Curriculum sources: source approval, gold queries, gate results, lifecycle; API actions: `curriculum_source_approve`, `curriculum_gold_save`, `curriculum_gold_approve`, `curriculum_gold_run`, `curriculum_source_status`.

**Database / reports:** `curriculum_sources`, `curriculum_chunks`, `curriculum_source_approvals`, `curriculum_gold_sets`, `curriculum_gold_approvals`, `curriculum_gold_runs`, `curriculum_source_events`, `audit`; `curriculum_register`, `curriculum_retrieval_tests`.

**Named automated evidence:** `tests/test_curriculum_v14.py::CurriculumTests.test_approval_requires_two_confirmations`; `tests/test_curriculum_v14.py::CurriculumTests.test_cannot_activate_without_gate`; `tests/test_curriculum_v14.py::CurriculumTests.test_approved_gate_and_activation`; `tests/test_curriculum_v14.py::CurriculumTests.test_gold_needs_every_chunk_label`; `tests/test_curriculum_v14.py::CurriculumTests.test_new_gold_invalidates_active_gate`; `tests/test_curriculum_v14.py::CurriculumTests.test_failed_model_dependency_retained_without_metrics`; `tests/test_curriculum_v14.py::CurriculumTests.test_overlapping_active_versions_rejected`.

**Limits:** Gold metrics apply to the fully judged frozen query pool; they do not certify grading quality or unseen-answer retrieval performance.

### OP-129 — Bind an exact combined curriculum pool and activate one governed assessment package

**Actors:** owner, independent moderator. **Status:** implemented with local acceptance.

**Prerequisites:** Selected source versions are active, approved, date eligible and have current passed source gates.

**Normal flow and expected result:** Preview canonical selected chunks and binding; save and independently approve an immutable package. Author complete gold labels over all combined package evidence IDs; independently approve and execute its exact retrieval configuration. Activate the passed package for its logical assessment key, preserving activation history.

**Alternate, failure and boundary checks:** Tampered/duplicate chunk; restricted source; source suspension or date mismatch; incomplete combined-pool relevance; failed gold/model dependency; stale activation; conflicting active package; new gold invalidates activation.

**State effect:** Preserve package data plus package gold sets/approvals/runs and activation records; live governed use checks current binding/gates.

**Entry points:** GUI: Curriculum package binding and combined-package gold/activation controls; API actions: `curriculum_bind_preview`, `curriculum_package_gold_save`, `curriculum_package_gold_approve`, `curriculum_package_gold_run`, `curriculum_package_activate`.

**Database / reports:** `packages`, `curriculum_sources`, `curriculum_chunks`, `curriculum_source_events`, `curriculum_package_gold_sets`, `curriculum_package_gold_approvals`, `curriculum_package_gold_runs`, `curriculum_package_activations`, `audit`; `curriculum_retrieval_tests`, `curriculum_register`, `package`, `evidence`.

**Named automated evidence:** `tests/test_curriculum_v14.py::CurriculumTests.test_binding_tamper_and_duplicate_chunks_rejected`; `tests/test_curriculum_v14.py::CurriculumTests.test_package_activation_needs_combined_gold`; `tests/test_curriculum_v14.py::CurriculumTests.test_package_combined_gold_and_active_submit`; `tests/test_curriculum_v14.py::CurriculumTests.test_only_one_active_package_per_assessment_key`; `tests/test_curriculum_v14.py::CurriculumTests.test_package_gold_new_version_blocks_existing_activation`; `tests/test_curriculum_v14.py::CurriculumTests.test_service_package_save_preserves_anchored_whitespace`.

**Limits:** Legacy unbound packages keep migration compatibility and are not relabeled as gate-tested. Deployments requiring mandatory governance must use activated bound versions.

### OP-130 — Version criterion metadata and separate rule assets for every hierarchy node

**Actors:** owner, independent moderator, analyst. **Status:** implemented with local acceptance.

**Prerequisites:** Faculty approve criterion maxima, descriptors, alternatives, misconception IDs, criticality, exact anchors, dimensions and rule meanings.

**Normal flow and expected result:** Save validated rubric metadata and schema-2 per-node 5-by-5 rule assets through advanced package configuration. Execute separate original first-stage and final-stage matrices; retain every rule activation, version and digest. Use local-precision-50 Decimal ordinal/analytic arithmetic and preserve exact decimal mark strings.

**Alternate, failure and boundary checks:** Unknown criterion/evidence ID; invalid offset; missing/extra node; duplicate leaf; nonmonotone/incomplete table; invalid schema version; inconsistent maxima.

**State effect:** New immutable package version and approved configuration drive new result traces; historical packages and human decisions remain unchanged.

**Entry points:** GUI: Packages: advanced rubric/fuzzy JSON; response numerical trace; API actions: `package_save`, `package_approve`.

**Database / reports:** `packages`, `results`, `audit`; `package`, `criterion`, `research`.

**Named automated evidence:** `tests/test_v14_method.py::OriginalDissertationGoldenTests.test_every_crisp_cell_of_both_original_matrices`; `tests/test_v14_method.py::OriginalDissertationGoldenTests.test_node_asset_completeness_versions_and_monotonicity`; `tests/test_v14_method.py::OriginalDissertationGoldenTests.test_original_two_tables_and_printed_degree_vectors`; `tests/test_v14_method.py::AdaptiveControlTests.test_source_anchors_misconception_ids_and_effective_end`; `tests/test_v14_diagnostics.py::RobustPossibilityTests.test_decimal_analytic_arithmetic_is_independent_of_global_context`.

**Limits:** Misconception IDs are authored metadata, not an automatically validated taxonomy. Numerical golden values are illustrative dissertation arithmetic, not real model performance.

### OP-131 — Execute frozen views and bounded cause-aware retrieval/verifier/view adaptation

**Actors:** operator, worker, model administrator. **Status:** implemented with local acceptance.

**Prerequisites:** Approved package specifies registered views, fixed thresholds, authorized adapters and call/token limits.

**Normal flow and expected result:** Execute one to seven registered views; expand authorized retrieval once if insufficient. Add at most two unused frozen views for unresolved dispersion with adequate evidence; optionally remove one syntactic JSON fence. Retry unknown semantic support only with a separately pinned fallback; preserve attempts, costs and stop reason.

**Alternate, failure and boundary checks:** Hard contradiction, invalid citation, injection, unknown model or schema failure stops scoring. Exhausted budget stops before the next provider request; unresolved coverage/dispersion forces human review.

**State effect:** Persist immutable result/attempt provenance and operational flags; no retry rewrites official marks or erases an unfavorable observation.

**Entry points:** GUI: Advanced package evaluation JSON, queue and response trace; API actions: `enqueue`, `retry`, `replay`.

**Database / reports:** `packages`, `responses`, `jobs`, `results`, `audit`; `research`, `evidence`, `errors`.

**Named automated evidence:** `tests/test_v14_method.py::AdaptiveControlTests.test_dispersion_adds_only_two_registered_views`; `tests/test_v14_method.py::AdaptiveControlTests.test_reserved_token_budget_stops_before_unaffordable_call`; `tests/test_v14_method.py::AdaptiveControlTests.test_hard_contradiction_never_seeks_favorable_views`; `tests/test_v14_method.py::AdaptiveControlTests.test_single_fence_repair_is_syntax_only_and_audited`; `tests/test_v14_method.py::AdaptiveControlTests.test_authorized_retrieval_expansion_uses_same_immutable_sources`; `tests/test_v14_method.py::AdaptiveControlTests.test_unknown_semantic_support_can_use_one_pinned_fallback`; `tests/test_v14_method.py::AdaptiveControlTests.test_semantic_contradiction_is_not_overruled_by_fallback`.

**Limits:** Controlled views may be dependent. Budget reservations are not measured billing; missing actual token counts stay null. Registered thresholds require empirical validation.

### OP-132 — Fit scope-bound observable diagnostics without leaking held-out or future labels

**Actors:** analyst, owner, independent moderator. **Status:** implemented with local acceptance.

**Prerequisites:** Frozen package plus independent TRAIN text, TRAIN/VALIDATION support labels and authored gold retrieval references are available.

**Normal flow and expected result:** Fit and digest the train-only TF-IDF lexical-reference centroid; fit verifier-bin support frequencies and recompute held-out Brier evidence. Validate exact gold relevance, concept anchors and source quality; attach the versioned diagnostic_reference profile. Measure R/G/O and c0 only when all required current measurements are available; replay saved builtin/injected local measurements without model calls.

**Alternate, failure and boundary checks:** Train/test misuse; duplicate records; cross-split group/pair leakage; current fitted record; model/scope/digest mismatch; missing bin; empty claim; invalid anchor; unknown provider fields; unavailable measurements.

**State effect:** Profile is preserved in immutable package configuration and result measurement traces; calibration and publication require separate approved assets/policies.

**Entry points:** GUI: Packages: advanced diagnostic_reference JSON; documented Python fitting helpers; result diagnostics; API actions: `package_save`, `package_approve`, `replay`.

**Database / reports:** `packages`, `results`, `governance_assets`; `package`, `research`, `governance_assets`, `operations_metrics`.

**Named automated evidence:** `tests/test_v14_diagnostics.py::FrozenMeasurementTests.test_complete_measured_composite_and_network_free_replay`; `tests/test_v14_diagnostics.py::FrozenMeasurementTests.test_absent_profile_never_fabricates_grounding_ood_or_composite`; `tests/test_v14_diagnostics.py::FrozenMeasurementTests.test_train_only_fit_duplicate_and_test_rejection`; `tests/test_v14_diagnostics.py::FrozenMeasurementTests.test_grounding_fit_split_leakage_and_independent_labels`; `tests/test_v14_diagnostics.py::FrozenMeasurementTests.test_scope_digest_and_measurement_replay_tamper_are_rejected`; `tests/test_v14_diagnostics.py::FrozenMeasurementTests.test_local_diagnostic_provider_contract_and_offline_replay`.

**Limits:** Builtin O is a lexical-distance reference percentile, not an OOD probability. G needs independent labels; technical minimum counts do not certify precision. Missing parts remain null and forbid unsupported acceptance.

### OP-133 — Create, independently approve, activate or suspend a formative selective policy

**Actors:** owner, independent moderator, release authority. **Status:** implemented with local acceptance.

**Prerequisites:** Approved package, independent provenance-bound calibration, genuine institutional use reference and monitoring prerequisites exist.

**Normal flow and expected result:** Propose immutable thresholds, interval limits, consequential boundaries, use context, validity dates and nonzero audit fraction. A different moderator approves; authorized owner/moderator activates, while release authority can suspend.

**Alternate, failure and boundary checks:** Self-approval; weakening calibration limits; malformed dates/boundaries; expired policy; no approval; inappropriate activation role; source or monitoring hold.

**State effect:** Append selective policies, approvals and lifecycle events; summative official workflow is not changed.

**Entry points:** GUI: Formative feedback: policy create, approve, activate/suspend; API actions: `selective_policy_create`, `selective_policy_approve`, `selective_policy_status`.

**Database / reports:** `selective_policies`, `selective_policy_approvals`, `selective_policy_events`, `governance_assets`, `audit`; `selective_policies`.

**Named automated evidence:** `tests/test_selective.py::SelectiveTests.test_policy_validation_and_threshold_weakening`; `tests/test_selective.py::SelectiveTests.test_draft_policy_cannot_accept`; `tests/test_selective.py::SelectiveTests.test_release_authority_can_stop_but_not_activate`; `tests/test_selective.py::SelectiveTests.test_course_and_role_authorization`.

**Limits:** Actual institutional authorization is external evidence. Summative policies always retain FULL_REVIEW; no autonomous summative release is implemented.

### OP-134 — Route formative feedback with current calibration, monitoring, hard gates and deterministic audit sampling

**Actors:** operator, owner, result worker. **Status:** implemented with local acceptance.

**Prerequisites:** A current approved policy and successful compatible result exist; calibrated evidence, health and course/source eligibility are current.

**Normal flow and expected result:** Route automatically after stored result or request an idempotent policy/response route explicitly. Choose AUTO_ACCEPT, AUDIT_REVIEW, QUICK_VERIFY or FULL_REVIEW and freeze probability, interval, policy/context hashes and reasons. Expose separately labeled formative feedback only while its current eligibility remains valid.

**Alternate, failure and boundary checks:** Summative context, boundary crossing, missing/stale calibration or monitor, source issue, unsafe flag, appeal/withdrawal, expired policy, reused idempotency key with different parameters.

**State effect:** Append immutable selective_routes and separately projected formative outcomes; official response status, mark and release timestamp remain unchanged.

**Entry points:** GUI: Formative feedback: route action and route history; API actions: `selective_route`.

**Database / reports:** `selective_routes`, `selective_policies`, `selective_policy_events`, `governance_assets`, `governance_windows`, `assurance_monitor_runs`, `responses`, `results`, `audit`; `selective_routes`.

**Named automated evidence:** `tests/test_selective.py::SelectiveTests.test_operational_autoaccept_and_deterministic_audit`; `tests/test_selective.py::SelectiveTests.test_quick_route_keeps_official_response_untouched`; `tests/test_selective.py::SelectiveTests.test_summative_never_autoaccepts`; `tests/test_selective.py::SelectiveTests.test_consequential_interval_boundary_forces_full`; `tests/test_selective.py::SelectiveTests.test_missing_or_stale_monitor_blocks_route`; `tests/test_selective.py::SelectiveTests.test_stale_routing_version_and_idempotency`.

**Limits:** Thresholds and audit rates require validated approved use. Synthetic model fixtures establish workflow behavior only.

### OP-135 — Assign, expose and complete independent quick verification or a sampled audit

**Actors:** owner, operator, assigned reviewer or moderator. **Status:** implemented with local acceptance.

**Prerequisites:** Current route is eligible; faculty member is independent, not recused and not already an official participant.

**Normal flow and expected result:** Assign eligible faculty and explicitly record exposure before inspecting evidence. Inspect uncertain criteria, exact answer/source spans and immutable trace. Confirm, override every criterion with a reconciled total, or escalate; preserve evidence, reason and audit error.

**Alternate, failure and boundary checks:** Unassigned/recused/prior participant; stale route/result; critical miss incorrectly confirmed; inconsistent sum; source hold; changed policy; evidence exposure would compromise later official blindness.

**State effect:** Append selective assignments, exposures and checks; exposure excludes later official review/moderation/release and sampled feedback stays withheld until check.

**Entry points:** GUI: Formative feedback: assign, inspect, confirm/override/escalate; API actions: `selective_assign`, `selective_inspect`, `selective_check`.

**Database / reports:** `selective_assignments`, `selective_exposures`, `selective_checks`, `selective_routes`, `reviews`, `audit`; `selective_checks`, `selective_routes`.

**Named automated evidence:** `tests/test_selective.py::SelectiveTests.test_all_audit_sample_holds_until_check`; `tests/test_selective.py::SelectiveTests.test_criterion_override_exact_total_and_audit_error`; `tests/test_selective.py::SelectiveTests.test_critical_miss_cannot_be_confirmed`; `tests/test_selective.py::SelectiveTests.test_recused_assignee_and_unassigned_inspection_rejected`; `tests/test_selective.py::SelectiveTests.test_issue_hold_forces_full_and_blocks_check`; `tests/test_v14_integration.py::SelectiveHTTPExportTests.test_populated_policy_route_and_check_exports_over_wsgi`.

**Limits:** A formative check is not an independent blinded academic reference label. Summative release still uses existing separate faculty authority.

### OP-136 — Correct only a sealed own review while its independent correction window is open

**Actors:** reviewer, moderator acting as reviewer. **Status:** implemented with local acceptance.

**Prerequisites:** Only one review exists in the current eligible cycle, its original submission was sealed, and no adjudication or incompatible exposure has occurred.

**Normal flow and expected result:** Enter bounded criterion marks, reconciled total, controlled reason and feedback against current response/review versions. Append a correction and project the latest effective review while retaining the original, seal and every correction.

**Alternate, failure and boundary checks:** Second review or decision closes window; legacy unsealed review; stale revision; different author/course; expired assignment; invalid total; appeal-cycle blindness.

**State effect:** Append assurance_review_corrections, increment response revision and preserve original reviews/seals; no deletion or silent supersession.

**Entry points:** GUI: Response review: controlled correction form; API actions: `assurance_review_correct`.

**Database / reports:** `reviews`, `assurance_review_seals`, `assurance_review_corrections`, `responses`, `audit`; `assurance_corrections`, `moderation`.

**Named automated evidence:** `tests/test_v14_assurance.py::AssuranceTests.test_original_retained_effective_projection_and_blind_window`; `tests/test_v14_assurance.py::AssuranceTests.test_second_review_closes_correction_window`; `tests/test_v14_assurance.py::AssuranceTests.test_legacy_unsealed_review_never_claimed_blind`; `tests/test_v14_assurance.py::AssuranceTests.test_author_scope_stale_and_inconsistent_marks_rejected`; `tests/test_v14_assurance.py::AssuranceTests.test_correction_and_seal_history_immutable`.

**Limits:** Closed or unprovable blind windows require formal independent adjudication/appeal; unrestricted historical mark editing is not offered.

### OP-137 — Relink exact criterion evidence under a controlled reason vocabulary

**Actors:** eligible reviewer, independent moderator. **Status:** implemented with local acceptance.

**Prerequisites:** Current cycle/stage authorization, valid assignment and an exact approved package source are available.

**Normal flow and expected result:** Select criterion, exact answer/source offsets and text, supports/contradicts/insufficient relation, reason category and explanation. Append a versioned link with hashes and blindness state; inspect permitted history.

**Alternate, failure and boundary checks:** Foreign/future/expired source; Unicode span mismatch; unknown criterion/reason; stale link version; adjudicated state; wrong role; historical links leaking into a new blind appeal cycle.

**State effect:** Append assurance_evidence_links with predecessor/version; the original machine trace and official mark are not overwritten.

**Entry points:** GUI: Response assurance: evidence relink and history; API actions: `assurance_evidence_link`.

**Database / reports:** `assurance_evidence_links`, `responses`, `packages`, `audit`; `assurance_evidence`, `evidence`.

**Named automated evidence:** `tests/test_v14_assurance.py::AssuranceTests.test_exact_span_relinks_are_versioned_and_blinded`; `tests/test_v14_assurance.py::AssuranceTests.test_evidence_scope_offsets_stale_and_roles`; `tests/test_v14_assurance.py::AssuranceTests.test_historical_own_corrections_and_links_hidden_during_appeal`; `tests/test_v14_assurance.py::AssuranceTests.test_correction_and_evidence_report_formats`.

**Limits:** Reason codes use the documented application vocabulary, not an independently editable institutional ontology. Exact quotation links still need human semantic judgment.

### OP-138 — Approve and disable scheduled labeled monitoring with independent authority

**Actors:** owner, independent moderator. **Status:** implemented with local acceptance.

**Prerequisites:** Approved active calibration asset, course membership, monitoring cadence and independent labels are governed.

**Normal flow and expected result:** Create schedule against exact asset and permitted interval; independently approve it. Disable a schedule explicitly with reason while retaining its prior runs/history.

**Alternate, failure and boundary checks:** Wrong role/course; self-approval; duplicate/current schedule; invalid interval; unapproved/inactive asset; stale or lost owner authority.

**State effect:** Append assurance_monitor_schedules, assurance_schedule_approvals and assurance_schedule_disables.

**Entry points:** GUI: Assurance monitoring: schedule create, approve, disable; API actions: `assurance_schedule_create`, `assurance_schedule_approve`, `assurance_schedule_disable`.

**Database / reports:** `assurance_monitor_schedules`, `assurance_schedule_approvals`, `assurance_schedule_disables`, `governance_assets`, `audit`; `assurance_monitoring`.

**Named automated evidence:** `tests/test_v14_assurance.py::MonitoringScheduleTests.test_pending_and_disabled_schedule_never_runs`; `tests/test_v14_assurance.py::MonitoringScheduleTests.test_schedule_role_interval_duplicate_and_history`; `tests/test_v14_assurance.py::MonitoringScheduleTests.test_lost_authority_blocks_and_suspends`.

**Limits:** A configured schedule is not a healthy monitoring window. Faculty must supply valid unused labels and institutional response procedures.

### OP-139 — Execute idempotent monitoring windows and suspend on missing, invalid or failed evidence

**Actors:** monitor worker, server administrator, owner, moderator. **Status:** implemented with local acceptance.

**Prerequisites:** An independently approved due schedule exists; worker has authorized local application access.

**Normal flow and expected result:** Run python -m certigrade --db <database> monitor-worker --once, or the bounded interval loop. Recheck stored owner authority and exact asset; consume complete eligible unused monitoring census once per due slot. Preserve completed/invalid/no-label/blocked/failed outcome; suspend asset on noncompleted safety window and withhold stale formative feedback.

**Alternate, failure and boundary checks:** Duplicate slot; missing labels; invalid corrected references; failed governance transaction; disabled account; stale worker/monitor health; no fabricated coverage/error denominator.

**State effect:** Append assurance_monitor_runs and valid governance windows/label links; record suspension events atomically after failed-window rollback.

**Entry points:** GUI: Assurance monitoring results plus monitor-worker CLI; application CLI: `monitor-worker`.

**Database / reports:** `assurance_monitor_runs`, `assurance_monitor_schedules`, `assurance_schedule_approvals`, `assurance_schedule_disables`, `governance_windows`, `governance_window_labels`, `governance_asset_events`, `governance_labels`, `audit`; `assurance_monitoring`, `governance_monitoring`, `operations_metrics`.

**Named automated evidence:** `tests/test_v14_assurance.py::MonitoringScheduleTests.test_valid_real_governance_window_idempotency_and_freshness`; `tests/test_v14_assurance.py::MonitoringScheduleTests.test_real_monitor_to_selective_feedback_and_stale_revocation`; `tests/test_v14_assurance.py::MonitoringScheduleTests.test_missing_labels_suspends_without_fabricating_statistics`; `tests/test_v14_assurance.py::MonitoringScheduleTests.test_failed_monitor_rolls_back_partial_window_and_records_failure`.

**Limits:** Runtime monitoring is conditional on genuine labeled data and cadence. Subgroup validity and statistical precision require adequate approved samples, not continuous certification.

### OP-140 — Freeze and independently approve a consented faculty study protocol and case set

**Actors:** owner, independent moderator. **Status:** implemented with local acceptance.

**Prerequisites:** Institutional study reference, consent notice, retention purpose, scoring policy and independently adjudicated cases exist.

**Normal flow and expected result:** Create immutable protocol and 3–300 unique cases in a multiple of three; freeze case snapshots/hashes, target, display mode and tolerances. Independently approve protocol; close explicitly with reason when the study finishes.

**Alternate, failure and boundary checks:** Malformed protocol; invalid case count/duplicates; unapproved or incompatible result; excessive snapshot bytes; self-approval; editing frozen cases; changes after close.

**State effect:** Store study_protocols and study_cases, approved/closed state and events; never change official responses or marks.

**Entry points:** GUI: Faculty study: protocol create, approve, close; API actions: `study_protocol_create`, `study_protocol_approve`, `study_close`.

**Database / reports:** `study_protocols`, `study_cases`, `study_events`, `responses`, `results`, `audit`; `study_protocols`, `study_metrics`.

**Named automated evidence:** `tests/test_v14_study.py::StudyV14Tests.test_protocol_and_case_mutation_is_rejected`; `tests/test_v14_study.py::StudyV14Tests.test_research_does_not_change_official_marks`; `tests/test_v14_study.py::StudyV14Tests.test_score_only_server_projection_excludes_evidence_and_uncertainty`.

**Limits:** The application records institutional approval references; it does not grant ethics approval or generate human usability outcomes.

### OP-141 — Invite isolated study accounts, record exact consent and honor withdrawal

**Actors:** owner, invited faculty participant. **Status:** implemented with local acceptance.

**Prerequisites:** Dedicated reviewer accounts have no source-course membership and protocol is independently approved/open.

**Normal flow and expected result:** Invite bounded unique participant IDs; show the frozen notice/protocol digest. Participant consents explicitly to the exact hash or withdraws; withdrawn participants lose further task access.

**Alternate, failure and boundary checks:** Existing course member; duplicate invitation; changed consent hash; false consent; membership or role changes unblind an active study; withdrawn or unrelated account.

**State effect:** Persist study_participants consent/withdrawal and events; protect isolation from normal state, reports and replay routes.

**Entry points:** GUI: Faculty study invitations and participant consent/withdrawal; API actions: `study_invite`, `study_consent`, `study_withdraw`.

**Database / reports:** `study_participants`, `study_protocols`, `study_events`, `course_members`, `users`, `audit`; `study_assignments`, `study_events`.

**Named automated evidence:** `tests/test_v14_study.py::StudyV14Tests.test_consent_requires_exact_hash_and_true`; `tests/test_v14_study.py::StudyV14Tests.test_inviting_course_member_fails`; `tests/test_v14_study.py::StudyV14Tests.test_active_study_blocks_membership`; `tests/test_v14_study.py::StudyV14Tests.test_withdrawal_stops_tasks`; `tests/test_v14_study.py::StudyV14Tests.test_participant_cannot_use_core_state_reports_or_replay_to_unblind`.

**Limits:** Withdrawal stops participation; it is not an automated retention-erasure implementation. Consent and affiliation require institution-approved governance.

### OP-142 — Allocate balanced study conditions without repeated case exposure

**Actors:** owner, consenting faculty participants. **Status:** implemented with local acceptance.

**Prerequisites:** Cases and participants each satisfy the required multiple-of-three design and all active participants consent.

**Normal flow and expected result:** Freeze seeded Latin-square rotations across unaided, machine-first and human-first conditions. Assign each case once per participant with frozen order/condition; preserve the allocation event.

**Alternate, failure and boundary checks:** Missing consent; fewer than three or unbalanced participant count; duplicate allocation; roster mutation after allocation; participant attempts to skip order or access another case.

**State effect:** Create study_assignments and allocation provenance without duplicating exposure.

**Entry points:** GUI: Faculty study: allocate and participant assignment list; API actions: `study_allocate`.

**Database / reports:** `study_assignments`, `study_participants`, `study_cases`, `study_events`; `study_assignments`, `study_protocols`.

**Named automated evidence:** `tests/test_v14_study.py::StudyV14Tests.test_counterbalance_every_case_condition_position_and_unique_exposure`; `tests/test_v14_study.py::StudyV14Tests.test_allocate_requires_all_consent`; `tests/test_v14_study.py::StudyV14Tests.test_second_allocation_is_rejected`; `tests/test_v14_study.py::StudyV14Tests.test_case_order_cannot_be_skipped`.

**Limits:** Balanced assignment code is not evidence of participant independence, adequate study power or completed human trials.

### OP-143 — Collect staged study judgments with server-enforced machine/evidence visibility

**Actors:** assigned faculty participant. **Status:** implemented with local acceptance.

**Prerequisites:** Active consent, isolated account, current ordered assignment and open protocol are verified.

**Normal flow and expected result:** Start and read server-projected case; record initial independent criterion judgment. Reveal machine advice only in the permitted condition and stage; record allowed focus/blur/evidence events. Record final criterion judgment, critical-error decision, confidence, intervention and reason.

**Alternate, failure and boundary checks:** Machine-first/unaided/human-first visibility mismatch; reveal before initial judgment; repeated initial/final submission; unknown criterion; nonfinite/out-of-range mark; evidence event in hidden or score-only condition.

**State effect:** Append study_judgments and study_events; assignment timestamps indicate start/reveal/finish; no official marks change.

**Entry points:** GUI: Faculty study: participant case, reveal, judgments and interaction events; API actions: `study_start`, `study_view`, `study_judge`, `study_reveal`, `study_event`.

**Database / reports:** `study_assignments`, `study_judgments`, `study_events`, `study_cases`, `study_protocols`; `study_judgments`, `study_events`, `study_metrics`.

**Named automated evidence:** `tests/test_v14_study.py::StudyV14Tests.test_all_condition_machine_visibility_enforced_on_server`; `tests/test_v14_study.py::StudyV14Tests.test_repeat_initial_judgment_is_rejected`; `tests/test_v14_study.py::StudyV14Tests.test_nonfinite_and_out_of_bounds_judgment_rejected`; `tests/test_v14_study.py::StudyV14Tests.test_blind_condition_cannot_log_nonexistent_evidence_exposure`; `tests/test_v14_study.py::StudyV14Tests.test_other_participant_assignment_is_denied`.

**Limits:** Timing and event records measure application interactions; they do not establish attention, causality or real usability without the approved analysis.

### OP-144 — Collect study questionnaires and report missing-data-aware burden/accuracy outcomes

**Actors:** faculty participant, authorized study manager, auditor. **Status:** implemented with local acceptance.

**Prerequisites:** Participant is eligible for feedback and study metrics are interpreted against frozen protocol denominators.

**Normal flow and expected result:** Submit individual questionnaire responses and comprehension answers. Export protocol, allocation, judgments, events, feedback and metrics; retain incomplete cases and zero denominators explicitly.

**Alternate, failure and boundary checks:** Invalid/repeated questionnaire; inaccessible protocol; unconsented/withdrawn task; absent outcomes; auditor requests raw answer content; insufficient sample for interpretation.

**State effect:** Store study_feedback and derive scoped reports; no synthetic participant answers or statistical successes are inserted.

**Entry points:** GUI: Faculty study feedback and Reports; API actions: `study_feedback`.

**Database / reports:** `study_feedback`, `study_judgments`, `study_assignments`, `study_events`, `study_protocols`; `study_assignments`, `study_judgments`, `study_events`, `study_feedback`, `study_metrics`, `study_protocols`.

**Named automated evidence:** `tests/test_v14_study.py::StudyV14Tests.test_questionnaire_individual_items_and_comprehension_recorded`; `tests/test_v14_study.py::StudyV14Tests.test_metrics_account_for_missing_and_zero_denominators`; `tests/test_v14_study.py::StudyV14Tests.test_auditor_never_receives_frozen_answer_content`; `tests/test_v14_study.py::StudyV14Tests.test_all_six_populated_reports_export_in_all_four_formats`.

**Limits:** Real faculty participation and acceptance remain pending unless separately evidenced. Statistical nonsignificance does not prove fairness or usability equivalence.

### OP-145 — Govern rights-scoped full-evidence export permission independently

**Actors:** owner or analyst requester, independent moderator, approved moderator or analyst recipient. **Status:** implemented with local acceptance.

**Prerequisites:** Approved package/source rights permit full content and a legitimate purpose, recipient and future expiry are supplied.

**Normal flow and expected result:** Request export permission bound to package hash, recipient, purpose, rights reference and expiry. A moderator distinct from requester and recipient approves; authorized moderator can revoke.

**Alternate, failure and boundary checks:** Absent legacy source rights; self/recipient approval; wrong course; changed package/purpose; revoked/expired grant; unauthorized recipient; restricted content.

**State effect:** Persist replay_export_permissions and auditable approval/revocation state; a request alone does not permit content disclosure.

**Entry points:** GUI: Signed evidence archive: permission request, approval and revoke; API actions: `replay_permission_request`, `replay_permission_approve`, `replay_permission_revoke`.

**Database / reports:** `replay_export_permissions`, `packages`, `curriculum_sources`, `audit`; `package`, `audit`.

**Named automated evidence:** `tests/test_v14_replay.py::ReplayV14Tests.test_gui_export_requires_independent_permission`; `tests/test_v14_replay.py::ReplayV14Tests.test_requester_or_recipient_cannot_self_approve`; `tests/test_v14_replay.py::ReplayV14Tests.test_revoked_permission_blocks_full_export`; `tests/test_v14_replay.py::ReplayV14Tests.test_approved_permission_does_not_authorize_a_different_purpose`; `tests/test_v14_replay.py::ReplayV14Tests.test_legacy_sources_without_rights_fail_closed`.

**Limits:** A stored rights reference is not a legal license determination. Export authority is narrower than ordinary course access.

### OP-146 — Export, externally verify and replay a signed immutable evidence archive

**Actors:** authorized recipient, auditor using redacted mode, trusted local archive custodian. **Status:** implemented with local acceptance.

**Prerequisites:** Signing key is outside project/archive; verifier obtains the public trust key independently; full export has current rights grant.

**Normal flow and expected result:** Export bounded scoped evidence with manifest, Ed25519 signature, code/config/assets and permitted original histories. Verify exact members/hashes against independently trusted key; replay stored observations and numerical decisions without a new model request. State explicitly when redaction, missing context or archived engine mismatch prevents reproduction.

**Alternate, failure and boundary checks:** Tampered/missing/extra member; duplicate/path-traversal/symlink entry; untrusted archive-carried key; wrong engine; leaked key; missing grant; blinded moderator or foreign course; payload bound exceeded.

**State effect:** Read and audit an authorized archive export; no source record, official result or private key is rewritten or embedded.

**Entry points:** GUI: Signed evidence archive; python -m certigrade.replay keygen/export/verify/replay; API actions: `replay_export`.

**Database / reports:** `replay_export_permissions`, `responses`, `results`, `packages`, `reviews`, `assurance_review_seals`, `assurance_review_corrections`, `assurance_evidence_links`, `curriculum_sources`, `curriculum_chunks`, `audit`; `audit`, `research`.

**Named automated evidence:** `tests/test_v14_replay.py::ReplayV14Tests.test_valid_signature_uses_external_trust_key`; `tests/test_v14_replay.py::ReplayV14Tests.test_stored_observation_replay_calls_no_model`; `tests/test_v14_replay.py::ReplayV14Tests.test_path_traversal_rejected_without_extracting`; `tests/test_v14_replay.py::ReplayV14Tests.test_extra_unsigned_member_rejected`; `tests/test_v14_replay.py::ReplayV14Tests.test_archive_contains_no_private_key_or_staff_password_hash`; `tests/test_v14_replay.py::ReplayV14Tests.test_full_archive_preserves_assurance_and_source_provenance_members`.

**Limits:** External model weights are identified but not bundled. Redacted commitments are not full-content replay; PDF/A and an external timestamp/checkpoint service are not supplied.

### OP-147 — Save, paginate and independently approve a pseudonymous research dataset

**Actors:** owner, analyst, independent moderator. **Status:** implemented with local acceptance.

**Prerequisites:** Documented source/ethics reference and 8–2000 pseudonymous independently annotated rows meet the bounded dataset schema.

**Normal flow and expected result:** Validate row hashes, annotation fields and detected identity patterns before saving immutable dataset. Inspect authorized paginated dataset details; a distinct moderator approves.

**Alternate, failure and boundary checks:** Wrong role/course; invalid hash/annotation; detected personal identifiers; oversized JSON; self-approval; already approved dataset; raw answers requested by auditor.

**State effect:** Append research_datasets and research_dataset_approvals with digest and audit; no official marks or reference labels are silently altered.

**Entry points:** GUI: Experiments: datasets, details and independent approval; API actions: `research_dataset_save`, `research_dataset_detail`, `research_dataset_approve`.

**Database / reports:** `research_datasets`, `research_dataset_approvals`, `audit`; `research_runs`.

**Named automated evidence:** `tests/test_research_ops.py::ResearchOperationsTests.test_dataset_scope_and_authorization`; `tests/test_research_ops.py::ResearchOperationsTests.test_dataset_approval_and_pi_detection`; `tests/test_research_ops.py::ResearchOperationsTests.test_dataset_hash_and_annotation_validation`; `tests/test_research_ops.py::ResearchOperationsTests.test_dataset_detail_is_authorized_course_scoped_and_paginated`.

**Limits:** Identifier detection is heuristic, not proof of anonymization. Larger independently authorized studies use the documented offline workflow.

### OP-148 — Queue, inspect and cancel a frozen offline experiment without changing academic marks

**Actors:** owner, analyst, authorized manager or auditor. **Status:** implemented with local acceptance.

**Prerequisites:** Dataset is independently approved; methods, disjoint split policy, packages, model identities and ablations are frozen and authorized.

**Normal flow and expected result:** Queue a bounded research configuration under an idempotency key; inspect status/details. Cancel only while queued; show scoped results/aggregate-only auditor views when completed.

**Alternate, failure and boundary checks:** Unapproved/cross-course package; malformed method/options; incompatible mode; key reused with different parameters; cancel running/completed work; raw answers in report or auditor view.

**State effect:** Append research_runs and audit; immutable configuration/dataset provenance governs worker execution.

**Entry points:** GUI: Experiments: queue run, run details and queued cancellation; API actions: `research_run_queue`, `research_run_detail`, `research_run_cancel`.

**Database / reports:** `research_runs`, `research_datasets`, `research_dataset_approvals`, `packages`, `audit`; `research_runs`, `research_predictions`, `research_metrics`.

**Named automated evidence:** `tests/test_research_ops.py::ResearchOperationsTests.test_queue_idempotency_and_parameter_mismatch`; `tests/test_research_ops.py::ResearchOperationsTests.test_configuration_rejects_malformed_method_types`; `tests/test_research_ops.py::ResearchOperationsTests.test_configured_packages_must_be_authorized_and_approved`; `tests/test_research_ops.py::ResearchOperationsTests.test_only_queued_run_can_cancel_and_mutation_roles`; `tests/test_research_ops.py::ResearchOperationsTests.test_auditor_detail_and_prediction_exports_redact_raw_answers`.

**Limits:** A queued/local/synthetic method name is not a successful live-model experiment; failures and provenance remain explicit.

### OP-149 — Run and recover a fenced research worker with retained failed attempts

**Actors:** research worker, server administrator, authorized research manager. **Status:** implemented with local acceptance.

**Prerequisites:** An approved queued research run and its stored actor authority are current.

**Normal flow and expected result:** Run python -m certigrade --db <database> research-worker --once or bounded interval mode. Claim a lease, heartbeat and execute the frozen dataset/configuration; recheck authority before storing predictions/metrics/manifest. Recover only an expired running lease; retain immutable attempts and reject late completion.

**Alternate, failure and boundary checks:** Revoked membership/account; runner failure or secret-bearing exception; live lease recovery; stale worker completion; expired unrecovered lease; no eligible job.

**State effect:** Record research_run_attempts and fenced run transitions; failures are retained without official response/mark changes.

**Entry points:** GUI: Experiments: recover expired run; research-worker CLI; API actions: `research_run_recover`; application CLI: `research-worker`.

**Database / reports:** `research_runs`, `research_run_attempts`, `research_datasets`, `research_dataset_approvals`, `audit`; `research_runs`, `research_predictions`, `research_metrics`.

**Named automated evidence:** `tests/test_research_ops.py::ResearchOperationsTests.test_worker_stores_bound_manifest_and_no_official_changes`; `tests/test_research_ops.py::ResearchOperationsTests.test_runner_failure_redacts_exception_secrets`; `tests/test_research_ops.py::ResearchOperationsTests.test_revoked_authority_during_execution_discards_results`; `tests/test_research_ops.py::ResearchOperationsTests.test_expired_lease_recovery_fences_old_completion`; `tests/test_research_ops.py::ResearchOperationsTests.test_expired_unrecovered_lease_cannot_publish_result`; `tests/test_research_ops.py::ResearchOperationsTests.test_database_preserves_dataset_and_attempt_history`.

**Limits:** Actual model availability, quality, compute capacity and approved dataset outcomes are separate acceptance evidence.

### OP-150 — Export course-scoped research predictions, metrics and operational denominators

**Actors:** owner, moderator, analyst, auditor for permitted aggregate reports. **Status:** implemented with local acceptance.

**Prerequisites:** Authorized course scope and persisted successful/failed jobs, research attempts and selective audit outcomes are available.

**Normal flow and expected result:** Export research run ledger, allowlisted pseudonymous prediction fields and flattened measured metrics. Export operations counts, completed/failed denominators, measured durations, available diagnostics, route shares and random-audit error outcomes. Keep unavailable measurements/null denominators explicit and distinguish reserved calls from actual provider usage.

**Alternate, failure and boundary checks:** Cross-course export; auditor requests prediction rows; missing successful result; corrupted body digest; no labels/timing/audits; raw answer/credential leakage.

**State effect:** Derive read-only scoped reports and append export audit events; do not create missing telemetry or evaluation labels.

**Entry points:** GUI: Reports: Research runs/predictions/metrics and Operations metrics.

**Database / reports:** `research_runs`, `research_run_attempts`, `jobs`, `results`, `responses`, `selective_routes`, `selective_checks`, `audit`; `research_runs`, `research_predictions`, `research_metrics`, `operations_metrics`.

**Named automated evidence:** `tests/test_research_ops.py::ResearchOperationsTests.test_reports_and_details_cannot_cross_course`; `tests/test_research_ops.py::ResearchOperationsTests.test_empty_operations_denominators_are_not_fabricated`; `tests/test_research_ops.py::ResearchOperationsTests.test_auditor_detail_and_prediction_exports_redact_raw_answers`; `tests/test_v14_integration.py::V14HTTPTests.test_research_queue_worker_detail_and_populated_exports`.

**Limits:** Missing token/GPU/billing measurements remain missing. Research performance and demo throughput cannot establish production capacity or fairness.

### OP-151 — Export all eighteen v1.4 report kinds through the common four-format interface

**Actors:** authorized report reader for the selected course and report. **Status:** implemented with local acceptance.

**Prerequisites:** Data exists or an explicit empty report is expected; role/course/blindness constraints permit the report.

**Normal flow and expected result:** Select an actual report key and filters; download CSV, XLSX, PDF or JSON. Verify populated values, empty-state behavior, content type, spreadsheet escaping and report audit while preserving each report-specific redaction.

**Alternate, failure and boundary checks:** Unknown key/format; forbidden role/course; blind reviewer exposure; empty denominators; unsafe spreadsheet text; inconsistent output counts.

**State effect:** Report generation reads domain records and appends appropriate report audit; no academic state is changed.

**Entry points:** GUI: Reports: common format/filter selector.

**Database / reports:** `audit`; `curriculum_register`, `curriculum_retrieval_tests`, `selective_policies`, `selective_routes`, `selective_checks`, `study_assignments`, `study_judgments`, `study_events`, `study_feedback`, `study_metrics`, `study_protocols`, `assurance_corrections`, `assurance_evidence`, `assurance_monitoring`, `research_runs`, `research_predictions`, `research_metrics`, `operations_metrics`.

**Named automated evidence:** `tests/test_v14_integration.py::V14HTTPTests.test_all_new_report_routes_support_four_export_formats`; `tests/test_v14_integration.py::V14HTTPTests.test_curriculum_upload_approval_gold_gate_and_populated_exports`; `tests/test_v14_integration.py::V14HTTPTests.test_research_queue_worker_detail_and_populated_exports`; `tests/test_v14_integration.py::SelectiveHTTPExportTests.test_populated_policy_route_and_check_exports_over_wsgi`; `tests/test_v14_study.py::StudyV14Tests.test_all_six_populated_reports_export_in_all_four_formats`; `tests/test_v14_assurance.py::AssuranceTests.test_correction_and_evidence_report_formats`.

**Limits:** Static report-key coverage is not a browser download acceptance test. Interpret each metric with its recorded population, missing values and evidence limitations.

### OP-152 — Upgrade schema four to five with backup, history preservation and rollback

**Actors:** server administrator. **Status:** implemented with local acceptance.

**Prerequisites:** All services/workers are stopped, a valid schema-four database is available and a new backup destination is authorized.

**Normal flow and expected result:** Run upgrade with required backup; create and validate the five new module schemas. Check retained releases/audit history and current indexes/triggers; restart on the verified schema-five database.

**Alternate, failure and boundary checks:** Required object missing/tampered; existing backup destination; interrupted or failed migration; invalid old schema; newer unsupported database.

**State effect:** Preserve old records and backup; migrate atomically or roll back schema/metadata changes on failure.

**Entry points:** GUI: Deployment CLI: upgrade, check, schema; application CLI: `upgrade`, `check`, `schema`.

**Database / reports:** `metadata`, `audit`, `curriculum_sources`, `curriculum_chunks`, `curriculum_source_approvals`, `curriculum_gold_sets`, `curriculum_gold_approvals`, `curriculum_gold_runs`, `curriculum_source_events`, `curriculum_package_gold_sets`, `curriculum_package_gold_approvals`, `curriculum_package_gold_runs`, `curriculum_package_activations`, `selective_policies`, `selective_policy_approvals`, `selective_policy_events`, `selective_routes`, `selective_assignments`, `selective_exposures`, `selective_checks`, `assurance_review_seals`, `assurance_review_corrections`, `assurance_evidence_links`, `assurance_monitor_schedules`, `assurance_schedule_approvals`, `assurance_schedule_disables`, `assurance_monitor_runs`, `study_protocols`, `study_cases`, `study_participants`, `study_assignments`, `study_judgments`, `study_events`, `study_feedback`, `replay_export_permissions`, `research_datasets`, `research_dataset_approvals`, `research_runs`, `research_run_attempts`; `audit`.

**Named automated evidence:** `tests/test_v14_integration.py::V14MigrationTests.test_cli_upgrade_four_to_five_preserves_release_audit_and_backup`; `tests/test_v14_integration.py::V14MigrationTests.test_failed_four_to_five_upgrade_rolls_back_extensions_and_metadata`.

**Limits:** SQLite remains a single-host deployment; migration tests do not demonstrate multi-host failover or production recovery objectives.

### OP-153 — Execute disjoint-split research comparisons and registered ablations

**Actors:** analyst, authorized model administrator. **Status:** implemented with local acceptance.

**Prerequisites:** Frozen pseudonymous annotations, split/holdout policy, method settings, compatible packages and required local dependencies are supplied.

**Normal flow and expected result:** Verify answer hashes and reject student/exam/near-duplicate leakage before frozen partitioning. Train supervised/lexical baselines only on TRAIN, execute local or explicitly synthetic comparison adapters and record failures in denominators. Fit allowed calibration features on independent data and execute declared CNFN/DM/aggregation/retrieval/view/calibration/routing ablations with immutable manifests.

**Alternate, failure and boundary checks:** Unsupported method/options; leaked/test-fitted labels; unknown measured features; provider failure; undefined area match; wrong reference pairing; output directory overwrite.

**State effect:** Offline artifacts or research attempts preserve dataset/split/configuration identities; official database marks remain untouched.

**Entry points:** GUI: Experiments GUI or documented experiments.workflow Python/CLI workflow; API actions: `research_run_queue`.

**Database / reports:** `research_runs`, `research_run_attempts`; `research_predictions`, `research_metrics`.

**Named automated evidence:** `tests/test_v14_experiments.py::V14ExperimentTests.test_student_and_exam_leakage_detected`; `tests/test_v14_experiments.py::V14ExperimentTests.test_near_duplicates_cannot_cross_splits`; `tests/test_v14_experiments.py::V14ExperimentTests.test_ordinal_encoder_actually_learns_train_only`; `tests/test_v14_experiments.py::V14ExperimentTests.test_frozen_fit_does_not_use_test_labels`; `tests/test_v14_experiments.py::V14ExperimentTests.test_provider_failure_retained_in_denominator`; `tests/test_v14_experiments.py::V14ExperimentTests.test_ablation_actually_changes_execution_manifest`; `tests/test_v14_experiments.py::V14ExperimentTests.test_aggregation_methods_are_executed_and_distinct`.

**Limits:** A trained encoder architecture must be named accurately. Synthetic B2–B7 runs are fixtures, not LLM results. Model quality, ethical real-data access and real study validity remain external acceptance.

### OP-154 — Replay historical calibrated routing against its frozen time and eligibility context

**Actors:** authorized auditor or evidence recipient. **Status:** implemented with local acceptance.

**Prerequisites:** Signed permitted archive includes exact result, calibration asset, selective policy and historical replay_context.

**Normal flow and expected result:** Recompute probability and conformal interval from the recorded approved asset. Apply historical evaluation time, route gates, boundary and deterministic audit sample; compare recorded decision without substituting today's state.

**Alternate, failure and boundary checks:** Missing historical context; tampered asset/advice/sample even after superficial hashes are recomputed; expired historical policy; wrong target; current engine mismatch.

**State effect:** Read-only reproduction reports matches or exact non-reproducibility; it never reactivates an expired policy or releases an old mark.

**Entry points:** GUI: Signed evidence archive verification/replay; API actions: `replay_export`.

**Database / reports:** `selective_routes`, `selective_policies`, `governance_assets`, `research_run_attempts`; `selective_routes`, `audit`.

**Named automated evidence:** `tests/test_v14_replay.py::FrozenRouteReplayV14Tests.test_historical_policy_replay_recalculates_probability_and_interval_without_current_clock`; `tests/test_v14_replay.py::FrozenRouteReplayV14Tests.test_wrong_stored_numeric_advice_is_detected_even_after_hashes_are_recomputed`; `tests/test_v14_replay.py::FrozenRouteReplayV14Tests.test_missing_historical_context_does_not_claim_route_reproduction`; `tests/test_v14_replay.py::FrozenRouteReplayV14Tests.test_wrong_audit_sample_is_detected`; `tests/test_v14_replay.py::FrozenRouteReplayV14Tests.test_historical_expired_policy_cannot_claim_auto_accept`.

**Limits:** Historical eligibility evidence is not proof of present eligibility; candidate access always rechecks current state.

### OP-155 — Benchmark declared demonstration or pinned live-model execution without substituting results

**Actors:** model administrator, analyst. **Status:** implemented with local acceptance.

**Prerequisites:** Explicit benchmark package/cases, mode, repetitions/concurrency and nonoverwriting output location are supplied. Live mode requires installed pinned model.

**Normal flow and expected result:** Run tools/v14_benchmark.py with explicit demo or live mode and frozen inputs. Record observed durations, failure counts and identity/configuration manifest; distinguish demo from real inference.

**Alternate, failure and boundary checks:** Missing live model; model digest mismatch; malformed configuration; failed calls; insufficient timings; raw-answer exposure.

**State effect:** Create offline benchmark evidence only; no official student score or invented successful model call is stored.

**Entry points:** GUI: Documented tools/v14_benchmark.py CLI and artifact inspection.

**Database / reports:** No persisted application table; No dedicated report.

**Named automated evidence:** `tests/test_v14_benchmark.py::BenchmarkTests.test_demo_is_labeled_and_manifest_excludes_raw_answer`; `tests/test_v14_benchmark.py::BenchmarkTests.test_missing_live_model_recorded_as_failure_and_no_demo_fallback`; `tests/test_v14_benchmark.py::BenchmarkTests.test_live_digest_mismatch_cannot_run_judge`; `tests/test_v14_benchmark.py::BenchmarkTests.test_invalid_configuration_and_percentile_definition`.

**Limits:** Actual VCET hardware/load and live-model acceptance must be measured there. Fixture/mock HTTP timing does not establish production latency or GPU cost.

## Student verification procedure

1. Read STUDENT_IMPLEMENTATION_V14.md and the applicable V14 module guide. Record source digest, environment, actor and institution-approved input scope.
2. Exercise the success, denied, invalid, stale and failure branches using synthetic records. Preserve expected versus actual output, evidence, reviewer and disposition.
3. Run the full automated suite, then `python tools/verify_use_cases.py`. The latter is a static ledger reconciliation and reads the supplied test log; it does not execute the tests or certify runtime behavior.
4. Complete real-model, actual host/browser/accessibility, consented faculty study and VCET acceptance separately. Mark unexecuted checks pending and assign owners to each remaining limitation.
