# Scope and use of this guide

This guide specifies the implemented CertiGrade ZD GUI and SQLite database for students, faculty and administrators. It accompanies application 1.4.2 and schema 5. It replaces the earlier GUI and database design guide. Students use the supplied application; they do not need to draw a replacement GUI, create tables manually or install a separate MySQL server.

The guide covers all 17 navigation sections across eight staff roles, the separate account and candidate flows, all 55 report families, and every column of all 96 application tables. The three figures show selected implemented relationships and review controls. They are design diagrams; Figure 1 is explicitly a schematic, not a captured application screenshot.

The complete SQL accompanies this guide as `CertiGrade_ZD_schema_v5.sql`. The SQL contains actual table, index and trigger definitions. The dictionary records 759 columns, including type, nullability, primary-key position, default and foreign-key targets. SQLite-generated internal objects are excluded from application counts. The supplied application initializes and upgrades the real database safely.

## Where the GUI and database are located

The browser GUI is served from `certigrade/static/index.html`, `app.js`, `style.css` and seven extension JavaScript files. The server and API are `web.py` and `service.py`. The database becomes a real file such as `data/training.sqlite3` when the application is initialized; the source archive itself is not a populated database.

After completing the environment installation in the current student implementation procedure, open a terminal in the project directory containing `pyproject.toml`. For disposable synthetic training, run the following commands in sequence; the server command remains running.

```console
python -m certigrade --db data/training.sqlite3 demo --credentials data/training_credentials.json
python -m certigrade --db data/training.sqlite3 check
python -m certigrade --db data/training.sqlite3 serve --host 127.0.0.1 --port 8080
```

Open `http://127.0.0.1:8080` in the browser. Read the generated training credential file privately and sign in with the required staff role. Run the assessment worker in a second terminal using the same environment and database. In a disposable demonstration only, set `CERTIGRADE_PROVIDER=demo` before starting `python -m certigrade --db data/training.sqlite3 worker --interval 1`. The demo provider is a lexical fixture, not an academically validated language model.

Use separate role accounts to complete an official example: owner creates the package; independent moderator approves; operator submits; two distinct reviewers record criterion marks; an independent moderator adjudicates; a release officer publishes. Configure approved academic plans and attendance to obtain aggregate and attainment reports. Formative feedback and research experiments have separate controls and never replace this official sequence.

## Reading field specifications

R means required. An action token such as `package_save` denotes authenticated `POST /api/package_save` with JSON unless stated otherwise. The staff API requires an active session and CSRF token. Role, current course membership, independence, record revision and lifecycle checks are performed server-side. Button visibility is not authorization. GUI helper defaults are examples; only approved institutional configuration determines operational policy.

Identifiers and column names are reproduced literally. Line wrapping inside an identifier is a layout aid; copy executable commands and JSON from the accompanying Markdown or source files. In the dictionary, a nullable SQL declaration does not imply that every application action accepts null. JSON references and application validation can add constraints beyond SQL foreign keys.

## Evidence and acceptance boundary

Automated backend and transport verification exercises persisted workflows, authorization, numerical calculations, migrations and report export. These checks do not prove universal correctness or academic accuracy. The retained browser acceptance scripts have not completed on the current test host: the available browser path was blocked, and no live GUI screenshot was captured. Representative VCET data, real model evaluation, configured ERP/email acceptance, browser/accessibility walkthroughs and operational sign-off remain institution-specific gates. No approval or performance value in an example is a claim that VCET has approved deployment.


# Core GUI design

## Reading this design

This chapter describes the delivered CertiGrade ZD 1.4.2 browser code. Labels and action identifiers are taken from `certigrade/static/app.js`; authorisation and validation are checked against `service.py` and `web.py`. The accompanying figures are implementation design diagrams, not screenshots of an executed browser session. Authentication, course membership, independence, workflow holds and record state are checked again on the server even when a button is visible.

Action tokens below identify `POST /api/<token>` unless a GET request is stated. Assessment, configuration and administrative changes record audit history. Notification-read receipts and idempotent repeat handling do not necessarily create another audit event. Response actions carry `response_id` and the displayed `revision`; a stale revision produces a conflict rather than overwriting another person's work. R means required input. Text limits below are server limits unless identified as browser-only.

## Shared workspace and role visibility

The shell contains the signed-in username and role, **Password**, **Authenticator**, **Sign out**, **Course scope**, a navigation row, a page title, notifications and modal dialogs. Course scope offers **All authorised courses** plus accessible courses. It filters displayed work; it cannot grant access. Selecting a course clears candidate search and returns to page 1. Signed-out users see the staff login and **Candidate results portal** entry.

Role abbreviations: A = system administrator; O = course author (`owner`); S = submission operator; R = independent reviewer; M = moderator; L = release officer; N = research analyst; U = auditor. “All” means these eight roles. The following is the actual navigation visibility, not a statement that every action is available to each role.

There are 17 navigation sections across eight roles. The table gives navigation scope; individual controls and rows have additional permissions. No role sees every section.

| Visible section | Main implemented views and forms | Navigation scope |
|---|---|---|
| Overview | Counts, pending work, recent answers, course readiness and scoped refresh. | All roles. |
| Question packages | Immutable draft/revision, rubric detail JSON, dated evidence, optional expiry, fuzzy/retrieval/semantic/controller settings, curriculum binding, inspection, independent approval/rejection and archive. | Tab for all roles; mutation buttons require owner or moderator. |
| Submissions & review | Typed/transcribed intake, CSV import, queue/retry, withdrawal/replacement, case history, independent criterion reviews, corrections, adjudication, release, appeals and authorized replay inspection. | Tab for all roles; actions are role/state constrained. |
| Reports | Authorized report cards, course/plan scope and CSV/XLSX/PDF/JSON exports. | All roles; backend filters the available families. |
| Academic plans | Guided and JSON plans, independent approval, roster, question status, survey input and attainment/report configuration. | Owner, operator, moderator, release, analyst, auditor. |
| Originals & OCR | Original file upload/preview, page OCR, draft transcription, verification and explicit faculty diagram route. | Every nonadministrator except auditor. |
| Candidate portal & ERP | Candidate tokens/revocation, appeal intake, export batches, acknowledgements and notification records. | Operator, release, auditor. |
| Assignments & issues | Responsibility assignments, conflict declarations, issue records and controlled resolution. | Owner, operator, reviewer, moderator, release, auditor. |
| Calibration & monitoring | Versioned governance assets, expert labels, calibration/monitoring operations and quick-check records. | Owner, operator, moderator, release, analyst, auditor. |
| Outbound delivery | Configured ERP/email delivery attempts, retries and acknowledgement/status records. | Operator, release, auditor. |
| Administration | Users, course setup and explicit course membership. | Administrator. |
| Governance | Course controls and audit inspection/verification appropriate to role. | Owner, moderator, administrator, auditor. |
| Curriculum sources | Source registration, rights/access/dates, originals and anchored chunks, source/gold approvals, gold runs, lifecycle decisions, binding builder, combined-package gold and activation. | All nonadministrators; content and mutation controls further constrained. |
| Formative feedback | Approved selective policies, controlled formative routes, quick verification and sampling/audit records. | All nonadministrators; permitted actions depend on role. |
| Reviewer study | Approved protocol, consent handling, study assignments/conditions, participant judgments/feedback and study metrics. | All nonadministrators; protocol and participant actions differ by role. |
| Corrections & assurance | Sealed-review correction history, exact-span faculty evidence links and monitoring schedules. | All nonadministrators; blinded and role-dependent content is enforced server-side. |
| Experiments | Approved annotated datasets, registered experiment runs, frozen predictions and numerical/operational result inspection. | Owner, moderator, analyst, auditor. |

The administrator's first four tabs are retained by the shared shell, but administration state contains no assessment packages, answers, reviews or machine results. An administrator cannot become a course member. Several extension tabs are visible for inspection by roles that cannot create records; their detailed controls are specified in the extension chapter.

All dialogs have a close control; standard submission forms also provide **Cancel**. Required inputs, labels and help text are associated programmatically. Failed forms display an inline alert and a persistent notification; successful saves close the dialog, refresh state and show a temporary notification. The browser suppresses duplicate submits while a request is running. Passive refresh runs every 15 seconds on the operational overview, submissions, workflow, formative and research tabs, or while queued/running cases are present. It avoids hidden pages, an open dialog, ongoing loads and actively edited fields. Keyboard Escape dismisses the notification; native dialog keyboard behaviour also applies. These are code-level provisions, not completed accessibility or browser acceptance certification.

## Sign in and account controls

| Screen or action | Inputs and validation | Outcome and tables |
|---|---|---|
| Welcome back → Sign in | Username `username` R; Password `password` R; Authenticator code `otp` optional unless enabled, six digits | `login`; reads `users`, `mfa_credentials`; updates `login_limits`, creates `sessions`, appends `audit` |
| Password → Change your password | Current password `old_password` R; New password `new_password` R; Confirm new password `confirm` R | `password_change`; confirmation must match, new value must differ from current; server requires 12–256 characters; changes `users`, revokes all user's `sessions`, audits; sign in again |
| Sign out | No additional input | `logout`; removes the current session, clears browser account state and returns to login |
| Authenticator | Opens the account security dialog | MFA enrollment, verification and disabling are detailed in the extension chapter |
| Candidate results portal | Opens a separate token-based entry | Does not log a candidate into a staff account; see candidate portal design |

Login uses a session cookie with HttpOnly and SameSite=Strict, an eight-hour lifetime and Secure when configured. Signed-in POST requests need the current CSRF token. Five failed logins trigger a 15-minute username-based lockout. Invalid credentials produce a generic error; inactive accounts cannot sign in. Password fields must never be included in student screenshots, report samples or design evidence.

## Overview

The heading is **Assessment overview**. Four cards show **Answers received**, **Waiting for review**, **Ready for release** and **Released results**. A persistent message explains that every answer needs human review, demonstration output is labelled and raw decision confidence is not a calibrated probability. A four-stage strip summarises Prepare, Assess, Review and Release.

**Recent answers** lists Candidate, Package, Status and **Open** for up to six cases from the loaded response page. **Course readiness** shows Packages, Approved, Processing, Failed, Appeals open and Courses, with **Refresh**. Opening a case uses the same detailed case dialog as Submissions & review. Data comes from GET `/api/state`; no assessment record is modified. The counters use server pagination summaries, which follow the active response filters. Recent rows and the decorative release progress line use the loaded page; they should not be interpreted as whole-institution analytics. Course-wide summaries belong in the Summary report.

## Question package design

The **Available packages** table shows Package/version, Course, Question/alignment, Marks, Status and **Inspect**. Only O sees **+ Create question package**. Package records are immutable content versions: saving a revision creates another row, not an edit to previously assessed work.

### Create question package or revised package

**Create new version** copies an inspected package into the same form, appending `-revised` to its suggested version label. Any authorised course author can copy an accessible package; only its own author can archive the original. `package_save` writes a new `packages` row with `status=draft` and audit content hash.

| Visible input | Form name and type | Required values and limits |
|---|---|---|
| Course | `course_id`, select | R; existing authorised course |
| Package title | `title`, text | R; ≤200 characters |
| Version label | `version_label`, text | R; ≤100 characters; default v1 |
| Maximum marks | `max_mark`, number | R; 0.001–1000; fractional values allowed |
| Exam / assessment date | `exam_date`, date | R; ISO date |
| Course outcome | `co`, text | R; ≤100 characters; example CO1 |
| Bloom level | `bloom`, select | R in GUI; L1–L6 |
| Question | `question`, textarea | R; ≤10,000 characters |

**+ Add criterion** and **Remove** manage 1–32 rubric rows. Each row has Criterion ID `criterion_id` (R, unique, ≤64 letters/digits/dots/underscores/hyphens), Criterion label `criterion_label` (R, ≤500), Maximum marks `criterion_max` (R, 0.001–1000), Dimension `dimension` (R, ≤100), Required concepts `concepts` (R, comma-separated; becomes 1–40 nonempty strings of ≤200 characters), and optional Criterion detail `criterion_details` JSON. Supported details are five `level_descriptors` ordered Incorrect through Excellent, `acceptable_alternatives`, `critical_errors` and `misconception_ids` string arrays, `criticality` (normal or critical), and `source_anchors` objects with evidence_id/start/end offsets. Criterion maxima must sum to package maximum within the server's numerical tolerance of 1e-8.

**+ Add evidence** and **Remove** manage 1–100 source passages. Inputs are Evidence ID `evidence_id` (R, unique restricted identifier ≤64), Source title / citation `evidence_title` (R, ≤500), Effective date `effective_date` (R, no later than exam date), Reference excerpt `evidence_text` (R, ≤20,000), optional **Effective until (inclusive, optional)** `effective_until` date, and optional Citation metadata `citation_metadata` JSON. A saved expiry is preserved when creating a revised package. The latter uses a `citation_metadata` object with string fields such as author, title, uri, locator, version and license. It records citation metadata; it does not fetch or grant permission to use external text.

The **Fuzzy inference configuration** expander contains R **Fuzzy configuration (JSON)** `fuzzy_config`: five membership sets, a 5 × 5 rule table, a binary dimension hierarchy and `n_boot` 1000–100000. Optional `rule_schema_version:2` and `node_rules` give independently versioned tables at root/root.L and other internal paths. Registered `dm_variant` and `cnfn_method` options support sensitivity analysis; exact shapes are in V14_METHOD.md. A null hierarchy is materialised at save. User-supplied `teacher_approved` is removed in the GUI; the server stores false and relies on the independent package approval. The **Retrieval and semantic verification** expander contains optional `model_config` JSON. Recognised fields include `retrieval`, `semantic_verification`, `evaluation`, `curriculum` and `diagnostic_reference`; default `{}` retains BM25. `evaluation` selects registered judge views and bounded adaptive retries. A structurally valid curriculum binding disables the manual-evidence inputs, preserves their unsaved values and sends an empty manual evidence array. The server populates exact approved immutable chunks and validates source access, dates, hashes and retrieval gates. Invalid binding JSON must be corrected; it cannot authorize a source. Hybrid retrieval uses model names and exact installed digests; semantic verification also needs an approved model configuration. These are advanced JSON controls, not graphical rule editors.

**Save immutable draft** validates all fields and the numerical configuration. Invalid JSON, unknown fuzzy fields, repeated IDs, unsupported numerical values, mark mismatches, future evidence dates and oversized package/request data are rejected. The general JSON request limit is 2,000,000 bytes. A draft requires separate approval before intake.

### Inspect and approve

**Inspect** shows maximum marks, version, exam date, CO, Bloom, author, question, the analytic rubric, each dated evidence excerpt, complete package JSON and stored fuzzy configuration. Where recorded, approval outcome, reason, reviewer and time are visible.

| Action | Who and condition | State and persistence |
|---|---|---|
| Approve package | M; independent of author; draft; course active | Confirmation → `package_approve`; status approved; approver/time and `package_review_events` recorded |
| Reject package | M; independent of author; draft; course active | Reason dialog → `package_reject`; status archived, approval outcome rejected; reason retained in review event |
| Archive package | O who authored it; not already archived | Confirmation → `package_archive`; status archived; existing cases retained |
| Create new version | O with course access | Opens copied form; writes only when saved as a new draft |

The approve button's visual condition checks role and draft status; the server also checks author independence. A rejected package is stored as archived with a rejected approval event; “rejected” is a display outcome, not another value of `packages.status`.

## Submissions and case review

![Figure 1 Faculty review console schematic not a browser screenshot](/workspace/scratch/bf2b8176d146/sync_revision/editorial/figures/fig17_review_console.png)

The **Assessment records** table contains candidate/response ID/revision, question package/course, status, released mark and **Open case**. The toolbar includes search, **Search all records**, status filter, **Refresh**, and operator-only **+ Submit answer** and **Import CSV**. All ten response states are filterable: submitted, queued, running, awaiting_review, failed, reviewed, adjudicated, released, appeal_open and withdrawn. Previous/Next page use 100 responses per page. **Processing attempts** lists up to 30 loaded jobs with response, status and attempt/error.

Typing search filters the loaded page by candidate code or response ID. Pressing Enter or Search all records sends a candidate-code substring filter to the server; it is not a global response-ID search despite the shared placeholder wording. An unavailable response or unauthorised course is rejected. This discrepancy is documented so students do not incorrectly treat search as complete ID retrieval.

### Intake and correction forms

**Submit a candidate answer** uses `submit` and reads an approved `packages` row; it creates `responses` with state submitted. Inputs: Approved question package `package_id` (R select); Pseudonymous candidate code `candidate_code` (R, 1–100 letters/digits/dots/underscores/hyphens); Answer source `source_type` (typed or verified_transcription); Complete answer `answer` (textarea, ≤20,000, intentional blank allowed); transcription verification checkbox `confirmed`. The checkbox becomes boolean `transcription_confirmed` and must be true for a verified transcription. A generated idempotency key prevents repeated submission of the same request. Different content with a reused key, a duplicate candidate/package, paused course or assessment issue hold is refused. Saving does not automatically enqueue the answer.

**Import typed answers from CSV** uses `import_csv`. Select an approved package, choose a CSV file or paste R `csv_text`, optionally **Download CSV example**, then **Import answers**. Headers must be exactly `candidate_code,answer,source_type,transcription_confirmed,idempotency_key`; source values match individual intake and flags are true/false. Imports contain 1–1000 rows, unique candidates and keys. The file chooser accepts up to 1.8 MB to leave room for JSON encoding; the request limit remains 2 MB. The import is atomic: one malformed row cancels the batch. Success states how many rows were newly created versus already present.

**Create corrected replacement** opens after withdrawal for S, if no replacement exists, the package is approved and the course is active. Fields: Corrected complete answer `answer` (≤20,000, blank allowed), Answer source `source_type`, verification checkbox and R Correction reason `reason`. It sends `response_replace` with a fresh key; package/candidate remain unchanged. `response_replacements` links preserved original to new submitted response. If the answer has a retained original document, the server rejects this text-only route: upload and verify a new original through Originals & OCR instead.

### Case inspection and available actions

The **Candidate [code]** dialog displays state, response/package IDs, course, maximum, mark when visible, revision, source, question, answer, attachments, workflow assignments/holds, correction links, approved rubric, allowed machine output, visible reviews, decisions and appeal history. **Refresh case**, **Inspect original** and **Inspect replacement** navigate retained records. Auditors receive no answer text or machine trace. Machine cards explicitly distinguish analytic mark, fuzzy mark, raw DC and calibrated probability; a missing calibrated value reads Not calibrated. Full trace/manifests expand as JSON.

Before an independent review, machine output and other reviews are blinded for R. A reviewer sees machine output only after their own review and two current-cycle reviews; a moderator requires two current-cycle reviews. Owner/operator machine output is withheld until release. Owners/operators do not receive reviews; release/analyst roles have broader provisional visibility. Auditors see review/decision records but no answer or model trace. During appeals, current-cycle blindness can also hide historical marks and free-text appeal reasons. Server state redaction is authoritative.

| Case action and token | Visible stage and role | Result and additional server conditions |
|---|---|---|
| Enqueue assessment → `enqueue` | S/M; submitted; non-diagram/mixed | Adds queued `jobs`, changes response to queued; no prior human marking; package approval, curriculum activation, issue hold and pause checks at admission, worker start and successful result publication |
| Retry failed assessment → `retry` | S/M; failed; non-diagram/mixed | New queued attempt; previous history retained; no human marking begun |
| Recover expired job → `recover` | S/M; running | Only expired worker lease accepted; job recovered, error `results` row, response failed |
| Record independent review → `review` | R/M; submitted, awaiting_review, failed, reviewed or appeal_open; fewer than two reviews and no own review | Immutable `reviews` row; first ordinary review → awaiting_review; second → reviewed; appeal stays appeal_open |
| Adjudicate reviews → `adjudicate` | M; reviewed; not a visible reviewer | Two distinct current-cycle reviews required; server rejects anyone who reviewed any cycle; writes `decisions`, response adjudicated |
| Release final result → `release` | L; adjudicated | Independent of all prior reviews/decisions; response released; audit and candidate notification recorded |
| Open appeal → `appeal` | S; released | R reason; creates `appeals`, increments cycle, clears current public mark/feedback/release timestamp; response appeal_open; history retained |
| Resolve appeal → `resolve_appeal` | M; appeal_open with two reviews; no earlier decision or review by that person | New independent moderator required; resolves appeal, writes appeal decision, response adjudicated pending separate release |
| Withdraw submission → `withdraw` | S/M; before adjudicated, released, appeal_open or withdrawn | R reason; response withdrawn; queued/running jobs cancelled; data retained |
| Inspect stored replay → `replay` | M/L/N/U when permitted trace/job exists | Reads `results`/`jobs`/package; audits access; numerical replay from stored output; **Download replay JSON**; auditor result redacted |

Workflow allocation requirements, recusal, issue holds and research quick-check participation can block marking, moderation or release even when these simple stage conditions are met. Enqueue/retry deliberately reject diagram and mixed documents: faculty grade their originals. A stopped worker leaves queued work pending; no GUI button substitutes for starting the worker process.

### Review and moderation inputs

**Independent review** shows the question, answer, any permitted original attachments, and one numeric `mark_<criterion ID>` per approved criterion, R, minimum 0 and maximum its criterion maximum. `criterion_marks` carries one unique entry per criterion; **Total mark (sum of criteria)** `mark` is read-only and recalculated in the browser. Required **Assessment reason category** `reason_code` selects manual_assessment, arithmetic, rubric_application, misread_response, alternative_valid, missing_evidence, mislinked_evidence, span_boundary or contradiction. R Assessment rationale `reason` and Feedback for the candidate `feedback` both require at least five characters in the GUI. The server requires nonempty rationale ≤10,000, allows review feedback ≤20,000 and verifies the criterion sum within 1e-8. Initial reviews are sealed and retained. Before adjudication, the original reviewer can append an eligible version-checked correction through Corrections & assurance; corrections preserve the initial record and are restricted by exposure and workflow state. A third review in one cycle or a repeat review by the same person is refused.

**Moderate reviews** and **Resolve appeal** show the two reviewers' marks/rationales. Inputs are R Final moderated mark `mark` (0–package maximum, not prefilled), R Adjudication reason or Appeal resolution reason `reason` (≤10,000), and R Final feedback `feedback` (≤20,000). GUI rationale/feedback minimum is five characters. Final mark must be entered explicitly; it need not equal the mean of reviewers. **Save adjudication** or **Resolve appeal** creates an immutable decision. Confirming **Release final result** publishes it; there is no auto-release action.

Reason dialogs used by rejection, appeal, withdrawal and pause take one R textarea `reason`, browser minimum five characters, server maximum 10,000. Confirmation dialogs for approval, archiving, enqueue, retry, recovery and release display the consequence and require explicit submission; they do not add an unrecorded edit screen.

## Report design

**Reports & exports** displays only report kinds supplied by server permissions. Every card has CSV, XLSX, PDF and JSON buttons. Academic cards also select an approved plan and are disabled if none is available. GET `/api/report?kind=...&format=...` includes selected `course_id` and, where needed, `plan_id`. The download filename identifies the report type; scope is recorded in report content or metadata. Downloads are generated from current authorised records. Core report requests create an audit event, which records the request rather than successful browser saving; the two ingestion-report exceptions are identified in the final report chapter. Search/status filters from the submissions list are not report filters.

| Core report key | Intended content | Permitted roles |
|---|---|---|
| marks | Current released marks, version, CO/Bloom and cycle | O, S, R, M, L, N, U |
| feedback | Released candidate feedback | O, S, R, M, L, N, U |
| provisional | Workflow state and provisional machine/moderated values | M, L, N |
| moderation | Independent reviews and decisions | M, L, U |
| appeals | Appeal reason, status and resolution | S, M, L, U |
| evidence | Versioned dated reference evidence | O, R, M, L, N, U |
| workload | Queue and assessment workload | O, S, R, M, L, N, U |
| audit | Role-scoped activity history | A, U |
| package | Immutable questions, criteria and package versions | O, R, M, L, N, U |
| research | Pseudonymous offline experiment records | N |
| errors | Failed processing attempts and error records | S, M, N, U |
| summary | Released-result statistics and pending/withdrawn counts | O, S, R, M, L, N, U |
| criterion | Visible human criterion marks and review cycles | R, M, L, N, U |
| release_history | Published decisions and retained release revisions | O, S, M, L, N, U |

Report content is additionally restricted by course access and review blindness; a permitted report type does not bypass those controls. Marks, Feedback and released statistics exclude unreleased current cases. Opening an appeal removes that case from current final-mark output until release again; Release history preserves previous publication events. Core exports read packages/responses and the relevant reviews, decisions, appeals, jobs/results or audit history. The report catalogue later in this guide covers all 55 current report families. There is no stored generic reports table or GUI report-template designer.

## Administration

**Workspace administration** is A-only. **Staff accounts** shows username, role, active/inactive status, **Reset password**, **Activate/Deactivate** and **+ Create account**. **Courses** lists code/title and **Manage access**, with **+ Create course**. **Course access** lists course, staff account, role and **Revoke access**, plus **Grant course access**.

| Dialog or action | Inputs | API and data behaviour |
|---|---|---|
| Create staff account | R Username `username`; R Initial password `password`; Role `role` select, default reviewer | `user_create`; username 3–64 restricted characters, begins with letter, stored lowercase; password 12–256; fixed eight roles; inserts `users` |
| Reset account password | R New password `password`, 12–256 | `user_update` retains current active state; updates hash; revokes all target sessions |
| Activate or Deactivate account | Confirmation; hidden user ID and boolean active | `user_update`; revokes target sessions; cannot deactivate last active administrator |
| Create course | R Course code `code` ≤64; R Course title `title` ≤200 | `course_create`; code permits letters/digits, underscore, dot, space, slash and hyphen; inserts `courses` |
| Grant course access | Course `course_id` select; R Staff account `user_id` select | `member_add`; active non-admin accounts only; inserts membership if absent |
| Revoke course access | Confirmation for course/account | `member_remove`; deletes membership; preserves assessment records and audit |

The GUI provides no account role-edit, course rename/delete, user delete or bulk student-master form. Creating an account does not automatically grant any course access. All administration actions append audit records; no administrator shortcut permits assessment or publication.

## Governance and operational feedback

For O/M, **Course processing policy** lists Course, Processing and Reason. **Pause processing** or **Resume processing** asks for a reason and sends `policy` with course ID and a boolean `paused`; it updates `policies` and appends audit. Pause blocks operations that request a live course, including new intake, queueing, review, adjudication and release. It is not deletion and does not close existing histories; certain recovery, withdrawal, appeal and inspection actions remain possible under their individual guards.

For A/U, **Audit integrity → Verify audit chain** sends `audit_verify`. A dialog shows valid, verified_events, head_hash and first_invalid_seq. Successful verification itself appends audit; invalid chains are preserved. Local verification cannot detect an entire database replacement or truncation without an independent retained checkpoint. **Recent visible activity** lists up to 100 returned events. A sees administration/security audit only; U sees course-scoped audit. Although O/M see this section, core state does not supply audit events to those roles, so it can be empty. They cannot export Audit.

Operational errors distinguish validation (400), expired/sign-in-required session (401), permission or CSRF failure (403), unavailable record (404), changed/invalid state (409), oversized body (413), unsupported media (415), login throttling (429), temporary database failure (503) and unexpected server failure (500). For stale records refresh and reopen before retrying; for a database error refresh to determine whether an action was recorded. Unexpected failures provide a request ID without echoing private request contents. User-facing notices do not establish that an exported file was saved or an external delivery completed.


# Academic plans and attainment GUI

This chapter specifies the actual v1.4.2 controls in `extension_ui.js` and their server contracts. Every action token below denotes `POST /api/<token>` with JSON. Staff actions require a valid session, CSRF token and the relevant course membership. Course filtering restricts the lists shown; it never replaces server permission checks. A “revision” is a version number sent with an edit or approval to reject stale browser state. All illustrations use synthetic records and are design wireframes, not captured browser execution.

## Academic screen and shared plan controls

Navigation is **Academic plans**; the page heading is **Academic plans & attainment**. Owner, operator, moderator, release, analyst and auditor roles can view course-scoped academic records. Reviewer and administrator accounts do not receive academic records. The owner creates plans; a separate moderator approves them. The **Academic plans** table contains Plan, Kind, Version, Status and **Inspect plan**. Owner toolbar buttons are **+ Grading plan**, **+ Exam plan**, **+ Course plan**, **+ Semester plan**, **+ Outcomes plan**, **+ Cumulative plan** and **Advanced plan JSON**.

All creation dialogs require **Course**, **Plan title** and **Version label**. Server limits are 200 characters for title and 50 for version label. Every non-grading plan also requires an independently approved grading policy. Saving calls `academic_plan_save` with `course_id`, `kind`, `title`, `version_label` and `config`. The server validates each referenced package or plan, then creates an immutable draft. It does not overwrite an earlier plan. Active-course write restrictions apply. Plans use globally allocated IDs across `academic_plans` and `academic_governed_plans`.

**Inspect plan** displays the status badge, kind, version and formatted configuration JSON. The owner can select **Create revised plan**, which opens an editable copy with a proposed revised version label. The moderator sees **Approve plan** only for another author's unapproved draft; `academic_plan_approve` receives `plan_id` and `revision`. The server revalidates the saved configuration and rejects self-approval, duplicate approval or stale revision. Approved status comes from the matching approval record, not an editable status field. Grading, exam, course and semester definitions reside in `academic_plans`/`academic_plan_approvals`; outcomes and cumulative definitions use `academic_governed_plans`/`academic_governed_approvals`.

## Grading policy and advanced JSON form

**+ Grading plan** opens **Save plan version**, the same editor used by **Advanced plan JSON**. Its fields are Course, Plan kind, Plan title, Version label and **Plan configuration (JSON)**, with **Save plan version** and the common dialog controls. Plan kind supports exactly `grading`, `exam`, `course`, `semester`, `outcomes` and `cumulative`. Selecting another kind does not automatically convert the example JSON: replace the configuration with that kind's valid structure. Invalid JSON is rejected in the browser; unknown configuration fields are rejected by the server.

The grading JSON requires the following fields. Displayed defaults are examples, not VCET-approved rules.

| JSON field | Design meaning and validation |
|---|---|
| `pass_percent` | Passing threshold, 0–100. |
| `max_grade_points` | Grade-point scale ceiling, 0.001–100. |
| `fail_grade`, `fail_points` | Nonempty failure label up to 30 characters; points between zero and the scale ceiling, and no greater than the lowest passing-band points. |
| `rounding.digits`, `rounding.mode` | Integer digits 0–4; `half_up`, `half_even` or `down`. |
| `pass_on` | Compare `raw` or `rounded` percentage against the passing threshold. |
| `bands` | 1–30 entries, each containing `min_percent`, `grade`, `points`; thresholds must descend strictly and the lowest must equal `pass_percent`. Labels are unique and distinct from the failure label; higher thresholds cannot receive lower points. |
| `co.student_threshold_percent` | Individual CO attainment threshold, 0–100. |
| `co.cohort_target_percent` | Cohort attainment target, 0–100. |
| `co.denominator` | `present` or `enrolled`; controls approved absence treatment. |
| `co.levels` | 1–20 `{min_percent, level}` entries with strictly descending percentage thresholds ending at zero; integer level 0–100. |

The advanced editor also supports multiple exam groups, multiple CO sources for a single outcome, and cross-course semester references that cannot conveniently be selected under an individual course filter. All numeric references are real saved IDs checked against authorized records, not manually fabricated identifiers. Relations inside plan JSON are application-validated references; they are not separate SQL foreign-key columns.

## Exam plan form

**Save exam plan** requires the shared fields and **Approved grading policy**. Each repeatable entry has **Question package**, **Question ID** and **CO weights (JSON)**, plus **Remove**. **+ Add entry** adds a row. **Selection rule** is **All questions** or **Best N questions**; **Questions to count** is an integer at least one. For All questions, the application calculates the count from the rows. The guided form constructs one group, `G1`, with weight 100.

Saving uses `academic_plan_save`, kind `exam`, with `config.grading_policy_id` and `config.groups`. Each group contains `id`, `label`, `rule`, `take`, `weight` and `questions`; each question contains `id`, `package_id`, `co_weights`. Advanced JSON allows 1–30 groups and 1–200 questions per group. Group weights must total exactly 100. Group IDs are unique; question IDs are unique across the entire exam. Each question references one approved package in the same course, and a package cannot stand for two questions. A question maps to 1–20 COs with positive weights totaling exactly 1. For `best`, take cannot exceed the question count; `all` must take every question. Do not create an artificial zero for a missing answer.

## Course and semester forms

**Save course plan** has shared fields, Approved grading policy, **Course credits**, **Exempt component handling** and repeatable entries. Entries contain **Exam plan**, **Component ID**, **Component weight (%)** and optional **Required component pass (%)**. Buttons are **Remove**, **+ Add entry** and **Save course plan**. Exemption handling chooses **Keep course result incomplete** (`incomplete`) or **Exclude and renormalize approved weights** (`exclude_and_renormalize`). The server accepts credits 0.001–100, 1–30 components, strictly positive component weights totaling exactly 100, and optional pass thresholds 0–100. Referenced approved exam plans belong to the same course, and different components cannot reuse an assessed question package.

**Save semester plan** has the shared fields, Approved grading policy and repeatable **Course plan** selections, with Remove, + Add entry and Save semester plan. Configuration is `grading_policy_id` plus `courses:[{course_plan_id:...}]`. The server permits 1–50 approved course plans, each underlying course once, with a consistent maximum grade-point scale. SGPA is calculated from course grade points and credits; it is not stored as a manually entered result. When a selected course filter hides another authorized course's plan, use **All authorised courses** or the validated advanced editor.

## Outcomes and cumulative forms

**Save outcomes plan** requires shared fields and Approved grading policy. Every repeatable row contains **Outcome ID**, **Outcome type** (`PO`/`PSO`), **Outcome label**, **Attainment target (%)**, **Direct source exam plan**, **Source CO** and **Source mapping weight**. Buttons are **Remove entry**, **+ Add entry** and **Save outcomes plan**. Additional fields are **Direct attainment weight (%)**, **Indirect attainment weight (%)**, **Survey denominator** (Actual respondents/Full eligible population) and **Minimum survey responses**.

The guided editor maps one CO source to each distinct outcome. Advanced JSON supports several `sources` per outcome; do not duplicate an outcome ID to simulate that. There may be 1–100 outcomes and 1–200 sources per outcome. Targets are 0–100; source weights are positive and at most 1000. Direct weight must be positive, indirect weight nonnegative, and both must total exactly 100; although the HTML allows zero direct weight, the server rejects it. Minimum responses is an integer 1–1,000,000. Every source CO must exist in its approved exam's mappings. Duplicate exam/CO sources and overlapping assessment packages across distinct source exams are rejected. Direct attainment is the weighted mean of mapped exam CO cohort percentages; it is combined with the approved survey percentage using the configured weights.

**Save cumulative plan** requires shared fields, Approved grading policy, repeated **Semester plan** and **Chronological semester order**, **Repeated course policy**, **Stable course keys (JSON)**, plus **Fill course keys**, **Remove entry**, **+ Add entry** and **Save cumulative plan**. Policies are Latest approved attempt (`latest`), Highest grade point attempt (`highest`) and Count every attempt (`all_attempts`). Fill course keys proposes one `COURSE-<id>` key per selected course plan. The owner must give repeated attempts of the same underlying course a common stable key before saving.

There may be 1–100 semesters; semester references and integer orders 1–100,000 must be unique. Every referenced course plan is mapped exactly once in `course_keys`, up to 1000 entries. Repeated course attempts must have consistent keys and equal credits, use distinct assessment packages, and share a compatible grade-point scale. CGPA uses unrounded course grade points weighted by credits, never the average of rounded SGPAs. Incomplete or appealed required results withhold the aggregate. The outcomes and cumulative forms write JSON definitions to the governed-plan tables; there are no separate SQL PO, PSO, semester-result or CGPA-result tables.

## Roster and question declaration dialogs

An approved exam's Inspect plan dialog exposes the following operator controls and moderator approvals. The current records are displayed with their latest revision; historic revisions remain stored.

| Control and fields | API contract and result |
|---|---|
| **Record roster status**: Candidate code; Candidate status (`present`, `absent`, `exempt`); Reason; Record roster status | `academic_roster_set`: `plan_id`, `candidate_code`, `status`, `reason`, expected `revision`. Adds a revision to `academic_roster`; it awaits independent approval. |
| **Import roster CSV**: Choose roster CSV file; editable Roster CSV text; Import roster | `academic_roster_import`: `plan_id`, `csv`. Required header, in order: `candidate_code,status,reason`. Creates only new candidates. |
| Roster row **Approve** | `academic_roster_approve`: `roster_id`, `revision`; creates `academic_roster_approvals`. |
| **Approve N pending roster entries** | `academic_roster_approve_batch`: `roster_ids`; validates and approves the selected latest entries atomically. |
| **Record question status**: Candidate code; Question; Question status (Confirmed not attempted (zero)/Clear a previous not-attempted entry); Reason | `academic_question_set`: `plan_id`, `candidate_code`, `question_id`, `status` (`not_attempted`/`clear`), `reason`, `revision`; appends `academic_questions`. |
| Question row **Approve** | `academic_question_approve`: `entry_id`, `revision`; creates `academic_question_approvals`. |

Candidate codes are at most 100 characters; roster HTML accepts letters, digits, underscore, dot and hyphen. Reasons are required, up to 2000 characters; these GUI dialogs ask for at least five. CSV permits at most 1000 complete, unique new candidates and 500,000 text characters on the server. The file chooser also limits input to 1.8 MB; that looser chooser limit does not override the server's text limit. Existing candidates need individual correction. Question declarations require an existing roster entry and a valid plan question. Self-approval, stale revisions and duplicate approvals fail. A newer unapproved correction prevents reports from silently relying on its older approved value. Approved absence, exemption and explicit non-attempt are distinct states.

## Indirect survey evidence dialog

Inside an outcomes plan, **Indirect survey evidence** lists Outcome, Population, Respondents, Attained, Evidence, Approval and actions. Operators can **Record survey evidence** on an approved plan or **Revise survey**. Fields are **Outcome**, **Eligible population**, **Actual respondents**, **Respondents meeting threshold**, **Evidence reference** and **Survey reason**. Submission calls `academic_survey_set` with `plan_id`, `outcome_id`, counts, `evidence_reference`, `reason`, expected `revision`; it appends `academic_surveys`.

The server requires integer counts satisfying 0 ≤ attained ≤ respondents ≤ population ≤ 1,000,000; an outcome listed in that plan; evidence reference up to 1000 characters; reason up to 2000. **Approve survey** calls `academic_survey_approve` with `survey_id` and `revision`; a separate moderator approves only the latest revision into `academic_survey_approvals`. Minimum-response and zero-denominator checks govern report availability. This GUI records checked aggregates and evidence references. It does not collect individual questionnaire responses or independently establish survey validity.

# Original answers and OCR GUI

## Document list and upload

Navigation **Originals & OCR** opens **Original answers & OCR**. The document table displays Document, Candidate, Content, Pages, Status and **Inspect original**. Owner and operator can **+ Upload original**. Reviewer, moderator and release can inspect verified originals in their courses. Analyst receives metadata, without original download; auditor can obtain authorized metadata reports but has no Originals tab. Administrator receives no original-document records.

**Upload original** contains **Approved question package**, **Candidate code**, **Answer content**, **Original answer file** and **Upload original**. Content options are Text answer (`text`), Diagram answer · faculty assessment (`diagram`) and Mixed text and diagrams · faculty assessment (`mixed`). The file chooser accepts PNG, JPEG and PDF. It posts `ingestion_upload` with `package_id`, `candidate_code`, `kind`, `filename`, base64 bytes and a per-dialog `idempotency_key`.

The browser cap is 8,000,000 bytes; backend cap is 8 MiB. Files must be nonempty, actual content must match the extension, filenames cannot contain paths/control characters, and packages must be approved and accessible. PDF limits are 1–10 pages, no encryption, bounded rasterization, 16 million pixels per page and 40 million pixels overall. Single-frame PNG/JPEG only. Missing local render dependencies produce explicit failure, not a placeholder image. Upload commits `ingestion_documents` and normalized `ingestion_pages` with checksums. Identical idempotent retries return the existing document; reusing the key with different content fails.

## Inspect original and transcription verification

**Original document #ID** displays candidate, filename, kind, revision and original SHA-256. Authorized content readers have **Original page**, **Show page** and **Download original**, using `document_download` with `document_id` and optional page number. Returned bytes are checksum-verified. Invalid pages return 404; checksum mismatch returns 409. A reviewer can also expand **Original answer pages · inspect without leaving this form** within the assessment case, then use **Show original page** or **Download attached original** while preserving unsaved criterion entries.

Owner/operator editing a draft sees **OCR language**, **Run OCR**, **Verified answer transcription** and **Save transcription draft**. The language defaults to `eng`; server syntax is one to four three-letter lowercase codes joined by plus signs, such as `eng+mar`, with matching Tesseract data installed. The HTML pattern is broader; server validation is authoritative. `ingestion_ocr` receives document ID, expected revision and language. Success appends an OCR run and a new text draft; failure appends a failed run and error, without inventing text. Both outcomes advance the document revision. **OCR provenance** expands the recorded engine, language, confidence, word count, hashes, actor, status and errors. Confidence describes recognition, not grading accuracy.

**Save transcription draft** calls `ingestion_draft` with document ID, revision and `text`; text permits at most 20,000 characters, no NUL. Manual saves append `ingestion_drafts` rather than modifying earlier text. Only operator additionally sees **I checked every original page**, optional **Withdrawn response to replace**, **Correction reason · required for replacement**, and **Verify and submit**. The checkbox is mandatory. If the textbox differs from the stored draft, save, reopen and verify the new revision. `ingestion_verify` sends document ID, revision, `confirmed:true`, idempotency key and optional `replaces_response_id`/`reason`.

Verification checks original/page integrity, binds the saved draft to a response through `ingestion_verifications`, and marks the document `verified`. **Open assessment case** is then available. Verified originals are immutable. Correction requires a new upload replacing one withdrawn response for the same candidate and package, with no previous replacement; it creates `response_replacements` and retains both histories. Diagram and mixed answers require faculty marking using original images and the approved rubric. Text-only machine processing is blocked for these answer kinds; there is no automatic diagram-understanding score.

# Candidate portal and ERP GUI

## Staff tokens and candidate access

The **Candidate portal & ERP** page is available to operator, release and auditor within authorized courses. It contains Candidate access tokens, Candidate appeal requests, ERP release export batches and Staff inbox. Operator and release can **Issue candidate access token**: Course, Candidate code and **Validity in hours** (GUI integer 1–720, default 24). `candidate_token_issue` requires an existing response for that candidate/course, writes only a digest to `candidate_tokens` and shows the raw token once in **Candidate token · shown once**. Confirm the student's identity externally and share through an approved channel. Token rows show Token ID, Candidate, Expiry, Status and **Revoke**. Revoke opens **Revocation reason** and calls `candidate_token_revoke` with token ID/reason; it records revocation actor/time/reason. The row label “Issued” is not proof that the displayed expiry is still in the future.

On the sign-in page, **Candidate results portal** opens **Candidate results access**: password-style **Candidate access token** field and **View my released results**. `candidate_access` is a public POST capability endpoint: the token is the credential, not a staff login. Tokens are prohibited in URL/query parameters and kept in the dialog's memory rather than browser storage. Closing the dialog clears the token. Expiry, revocation, inactive issuer, changed issuer role or removed issuer course membership invalidates access.

**Candidate results** shows candidate/course, a table of Response, Question, Mark and Feedback with **Request appeal**; Appeal requests with Response, Reason, Status, Decision; and Notifications with Time, Message, **Mark read**. Actions **Refresh results** and **Leave candidate portal** reload or close the dialog. Only current released official results appear in the released-results table; an open formal appeal removes the mark until a new release. A separately labeled formative-feedback section can show policy-authorized current formative outcomes, subject to fresh eligibility checks; these are not official results. Candidate views do not expose another candidate, private staff reviews, machine drafts or original answer files.

## Appeal intake and notifications

**Request an appeal** asks for **Appeal reason**, at least five characters in the GUI and at most 8000 on the server. `candidate_appeal_request` receives token, response ID, reason and idempotency key. It creates a pending `candidate_requests` row and staff/candidate notifications. Only a current released response belonging to that token is accepted; one request per response cycle prevents duplicates. Same-key/same-request retries return the existing request; changed parameters conflict.

The operator chooses **Decide intake** for a pending request. **Decide appeal intake** displays the response and submitted reason, then **Intake decision** (Accept and open formal appeal/Reject intake with reason), **Decision reason** and **Candidate identity and appeal authority confirmed** checkbox. `candidate_appeal_decide` receives request ID, `accepted`/`rejected`, reason and `identity_confirmed`. Acceptance requires confirmation and the original release still being current, then invokes the formal appeal workflow. Rejection records its reason without changing marks. The server writes decision details into `candidate_requests`, optionally creates `appeals`, updates the response through that workflow, and adds candidate notification/audit events.

Staff **Mark read** uses `notification_read`; candidate **Mark read** uses `candidate_notification_read` with token. Both store reader-specific receipts in `integration_notification_reads`. Messages reside in `integration_notifications`; the inbox is not itself email or SMS delivery. Lists retrieve up to 500 current-scope notifications. A notification outside the actor's course/audience/candidate scope is rejected.

## Immutable ERP export batch

Release role chooses **Create release export batch**. Fields are **Course**, **Destination reference**, **Export format** (`csv`/`json`) and optional positive **Package ID**. The destination is a descriptive label up to 200 characters. `release_export_create` adds an immutable released-result snapshot to `release_export_batches`, including content, SHA-256, source-release manifest and row count; it appends a created event to `release_export_events`. Empty scopes and package/course mismatches fail. Creation performs no external transfer.

The batch table contains Batch, Destination, Rows, Status and actions. Release can **Download batch** (`release_export_fetch`) and **Record delivery**. Auditor can inspect batch status/report metadata but cannot download payload through this action. Download verifies stored content and every source release; appealed or superseded marks require a new batch. The system cannot retract a file already imported into a separate ERP, so receiving-system reconciliation remains necessary.

**Record delivery status** fields are **Delivery outcome**, **Reason**, **Receipt reference** and **Record delivery status**. Outcomes are Acknowledged by receiving ERP, Import failed, and Ready to retry. `release_export_status` receives batch ID, status, reason, receipt and idempotency key. Allowed transitions are pending → acknowledged, pending → failed, and failed → retry → pending. Acknowledgement requires a receipt; acknowledgement and retry revalidate snapshot currency. It writes a batch event, updates batch status and creates a staff notification. This screen records a human-confirmed import. Separately configured network sending belongs to **Outbound delivery**, specified in its own chapter.

# Authenticator GUI

Every signed-in staff account has the **Authenticator** account button. Without server `CERTIGRADE_MFA_KEY`, enrollment displays a configuration error. **Set up authenticator** asks for **Current password** and calls `mfa_enroll`. The returned **Enable authenticator** dialog shows a setup key, expandable **Authenticator URI**, **Current authenticator code** and **Enable authenticator**. The key is entered into a time-based six-digit authenticator; the current GUI does not render a QR image. Enrollment expires after 600 seconds. `mfa_enable` verifies the six-digit code, activates `mfa_credentials` and revokes all sessions. Sign in again using username, password and **Authenticator code · if enabled**.

When already enabled, the account button instead opens **Disable authenticator** with Current password and Current authenticator code; `mfa_disable` deletes that credential and revokes sessions. Secrets are encrypted in `mfa_credentials`, excluded from regular state/audit outputs, and require the same server encryption key after restore. Codes use 30-second steps; the verifier accepts the adjacent time window but rejects replay of an already consumed step. Five failed enrollment/enable/disable verifications trigger a 15-minute block. Do not place setup secrets or passwords in report screenshots. Lost-device recovery is an authorized offline administrator procedure, not a bypass button in these dialogs.

# Academic and document report design

The two ingestion reports, `ingestion_register` and `transcription_audit`, currently do not append a report-request audit event. Their permission and content checks still apply. Other report modules record report-request audit events.

The following 12 export cards are part of the application's 55 report families. Each offers CSV, XLSX, PDF and JSON. Academic cards add required **Approved report plan**; export buttons are disabled when there is no eligible approved plan. Reports use the selected plan and course scope. Request audit events follow the module distinction above. Academic marks come from released decisions and latest approved roster/declaration/survey evidence. Outside-roster submissions generate diagnostics; an entirely missing intended roster can block export. Empty or incomplete information must not be described as a complete result.

| Report key | Required plan and principal content | Allowed roles |
|---|---|---|
| `academic_exam` | Exam; candidate status, raw/rounded percentage, pass, grade, points and reason | owner, operator, moderator, release, analyst, auditor |
| `academic_course` | Course; weighted component result with the same result columns | Same six academic roles |
| `academic_semester` | Semester; SGPA, registered/earned credits, failed courses, completion status | Same six academic roles |
| `academic_co` | Exam; CO eligible/attained/pending/exempt/absent counts, target, level and denominator | Same six academic roles |
| `academic_co_detail` | Exam; candidate-by-CO earned/possible marks, percentage, eligibility and attainment | Same six academic roles |
| `academic_outcomes` | Outcomes; PO/PSO direct, indirect and combined percentages, targets, source details, survey revision | Same six academic roles |
| `academic_survey` | Outcomes; approved aggregate counts, denominator, indirect percentage and evidence reference | Same six academic roles |
| `academic_cumulative` | Cumulative; CGPA, credits, repeat policy, included/excluded attempts, failed course keys | Same six academic roles |
| `ingestion_register` | No plan; document metadata, original hash, pages, status, linked response and uploader | owner, operator, reviewer, moderator, release, analyst, auditor |
| `transcription_audit` | No plan; draft, OCR and human-verification event provenance, actor, hashes and confidence; no original bytes | Same seven ingestion-report roles |
| `integration_outbox` | No plan; export batch destination, format, rows, status, currency and content hash | release, auditor |
| `candidate_requests` | No plan; appeal-intake cycle, reasons, status and decision dates | operator, release, auditor |

The academic reports read plan/approval tables, roster/question/survey histories, packages and current released responses. They do not read a separate precomputed marksheet table. This design keeps calculation policy and provenance explicit and permits reproducible export after relevant approval steps.


# Assignment controls calibration and delivery interfaces

These three implemented screens use `static/v13_ui.js`, the shared authenticated GUI in `static/app.js`, and the `workflow.py`, `governance.py` and `delivery.py` services. Screen designs below describe the supplied v1.4.2 code. Synthetic wireframes illustrate layouts; they are not screenshots or proof of browser execution. All records remain restricted by the current user's explicit course membership. Changing the course selector filters displayed records, but server authorization remains decisive.

## Shared dialog and error behavior

Each action name below maps to `POST /api/{action}` with a JSON body, the authenticated session and CSRF header. Inspection buttons show the already authorized state record as formatted JSON, not an editable database form. Standard action forms have a heading, labeled controls, submit button and Cancel; the heading's close control dismisses the dialog. Read-only inspection dialogs provide Close. Submitting disables the submit button temporarily. Success closes the dialog, refreshes state and shows confirmation; failures retain the form and show an inline alert plus the notification banner. A missing/stale session returns the user to sign-in. A 409 conflict requires refreshing the record and checking the newer version before submitting again.

The common **Reason** textarea is required with a GUI minimum of five characters; backend maximum lengths vary by action below. Server validation rejects blank text, null characters, wrong types, invalid IDs and unauthorized courses even if the browser controls are bypassed. Required fields are identified in each dialog; positive database IDs are selected from existing records or entered explicitly. Empty tables show **No records to show.** and explain that records appear after the workflow begins.

## Assignments and issues

Navigation label: **Assignments & issues**. Page heading: **Responsibilities & assessment issues**. Roles seeing the tab: owner, operator, reviewer, moderator, release and auditor. The analyst receives no tab. The page explains independent allocation, recusal and assessment holds, then displays the following panels.

| Panel | Columns and controls |
|---|---|
| Course assignment policy | Course; Effective policy; Proposed / approval; Set assignment policy or Approve assignment policy. Visible to owner and moderator. |
| Assigned responsibilities | Response / cycle; Responsibility; Staff; Due; Status; Open assessment case. Status is Completed, Overdue, Pending or Previous cycle. |
| Conflict declarations | Response; Staff; Reason; Declared. Owner/operator/auditor can see course declarations; other roles see their own declarations. |
| Assessment issues | Issue; Package / response; Status; Details; Actions. Actions include Inspect issue, Investigate issue (excludes you from marking), Resolve issue and + Package-wide issue when authorized. |

The individual assessment case also contains **Responsibilities and assessment holds**: responsibility rows, recorded recusal staff IDs, issue title/status/scope, and applicable buttons **Assign responsibility**, **Declare conflict / recuse**, **Report assessment issue**. Open a case through Submissions & review or Open assessment case; assignments cannot be created from a fabricated response number in this screen.

### Policy and responsibility dialogs

**Set assignment policy** opens **Save assignment policy**. The fixed course is shown as text. **Assignments required** is a select with “Require a named assignment before acting” and “Allow eligible course staff to act”; **Reason** allows at most 4,000 characters server-side. Owner submits `workflow_policy_set` with `course_id`, boolean `required`, `expected_version` and reason. A new version becomes pending. The previously approved version remains effective until a different moderator uses **Approve assignment policy**, sending `workflow_policy_approve` with `policy_id`. Only the latest proposal can be approved, once. Assign staff first, then enable compulsory allocation, to avoid leaving a case without an authorized assessor.

**Assign responsibility** opens **Save responsibility**, showing response, candidate and review cycle. Its inputs are:

| Exact label | Control and accepted value |
|---|---|
| Assessment responsibility | Select: First independent review (`review1`), Second independent review (`review2`), Independent moderation (`moderator`), Independent release (`release`). |
| Assigned staff member | Select: Unassigned or active authorized course staff. Review slots allow reviewer/moderator; moderation requires moderator; release requires release. |
| Due date and time | Optional `datetime-local`; browser-local time is converted to an absolute UTC timestamp. |
| Reason | Required textarea, backend maximum 4,000 characters. |

Owner/operator submit `workflow_assignment_set`: `response_id`, current `cycle`, slot, nullable `user_id`, nullable `due_at`, latest slot `expected_version` and reason. Each slot requires a distinct person; recused staff and issue reporters/investigators are ineligible. Prior reviewers cannot moderate, prior markers cannot release, and previous adjudicators cannot assess an appeal. An independent release officer can release a later cycle if they were never a marker. Completed allocations are immutable. Released/withdrawn cases cannot receive allocations, reviews cannot be backdated, and stale cycles/versions are rejected. Due dates create an advisory Overdue status; they do not themselves authorize or block marking. A named allocation restricts its stage even if the course-wide policy is optional.

### Recusal and issue dialogs

**Declare conflict / recuse** opens **Declare conflict** for reviewer/moderator/release. Enter Reason, maximum 4,000 characters, then send `workflow_conflict_declare` with `response_id` and reason. A prospective recusal permanently blocks that account for the response. After reviewing, deciding or releasing, the user must instead report an assessment issue. Repeating the identical recusal is idempotent; changing its reason is rejected because the declaration is immutable.

**Report assessment issue** or **+ Package-wide issue** opens **Open assessment issue** for owner/operator/reviewer/moderator/release. The response form fixes its response/package; the package-wide form has **Affected question package**, an approved-package selector. Both include **Issue title** (required, GUI minimum three, backend maximum 200 characters) and **Reason** (maximum 10,000). `workflow_issue_open` receives `package_id`, optional `response_id`, title and reason. A warning explains that reporting excludes the reporter from subsequent affected marking and holds assessment. Only one open issue per identical scope is allowed. Queued/running work is cancelled and its response becomes failed. A released response enters a fresh appeal cycle, with current released mark/feedback cleared and a candidate withholding notification recorded. Impact history retains its earlier cycle/status. A package-wide hold also prevents new submissions/evaluations against that package.

**Inspect issue** opens a read-only **Assessment issue** JSON dialog. It includes authorized issue details and impact rows. Blind reviewers/moderators initially see restricted text, preventing free-text disclosure from exposing marks or identities. **Investigate issue (excludes you from marking)** opens **Begin independent investigation**, with an explicit permanent-exclusion warning. A moderator other than the reporter who has not participated in an impacted assessment sends `workflow_issue_inspect` with `issue_id`. There is no reason field in this confirmation. Reopening Inspect issue reveals the full investigation details. This investigator must remain separate from later assessment staff.

**Resolve issue** opens **Resolve assessment issue** only for an eligible moderator who has recorded investigation. **Resolution** offers “Dismiss issue after independent investigation” (`dismissed`) and “Confirmed error; use a corrected approved package” (`corrected`). **Corrected package** is optional for dismissal and mandatory for correction; choose a different approved, unheld package in the same course. **Reason** allows 10,000 characters. `workflow_issue_resolve` receives issue ID, expected version, disposition, reason and optional replacement package ID. Dismissal removes the issue hold but does not resurrect a withdrawn release automatically; the fresh appeal cycle must complete. Correction permanently blocks affected old responses; a package-wide correction archives the old package. Submit and assess answers against the corrected package. There is no silent mark transfer.

### Workflow storage and validation

`workflow_policy_events` and `workflow_policy_approvals` preserve policy versions/approvals. `workflow_assignment_events` records each slot version by response/cycle; `workflow_conflicts` stores immutable recusals. `workflow_issues`, `workflow_issue_impacts` and `workflow_issue_inspections` preserve scope, affected assessments and investigator exclusion. Actions also use `responses`, `jobs`, `appeals`, `packages`, notifications and `audit` when state changes require them. Validate wrong-role denial, cross-course denial, stale allocation rejection, distinct-slot enforcement, completed-allocation protection, late-conflict rejection, issue hold blocking, independent investigation, and correction without copied marks.

## Calibration and monitoring

This tab is **Calibration & monitoring**, not the separate **Governance** tab used for processing pauses and audit. Visible roles: owner, operator, moderator, release, analyst and auditor; reviewer/admin do not receive this tab. The introductory notice states that calibrated routes are advisory and all official marks still require two independent faculty reviews, moderation and separate release.

| Panel | Visible columns and actions |
|---|---|
| Reference labels | Label / response; Result; Partition; Approval; Inspect reference, Correct reference or Approve reference. |
| Calibration assets | Asset; Package; Target; Status; Inspect asset, Approve asset, Activate asset/Suspend asset, Calculate advisory, Run monitoring, Assign quick verification. |
| Monitoring windows | Window; Asset; Recorded; Inspect monitoring. |
| Quick verification assignments | Assignment; Response; Assigned owner; Outcome; Inspect quick verification and Record quick verification. |
| Governance event history | Expandable history: Event; Asset; Action; Time, shown when events exist. |

**Import faculty reference labels** opens the identically named dialog for operator. **Reference entries (JSON)** is a required 14-row textarea containing an array of 1–500 objects. Each entry names `response_id`, optional `result_id`, partition `calibration`, `monitoring` or `test`, `critical_errors` containing explicit integer 0/1 values for both `analytic_mark` and `fuzzy_mark`, and reason up to 5,000 characters. `governance_reference_import` copies stored faculty decisions; manually supplied reference marks are not accepted. Each response must be adjudicated/released with two reviewers, a separate moderator and a successful live-model result with exact model digest and full provenance. Demo results are ineligible. Student identities and identical answer hashes cannot cross partitions. **Correct reference** prepopulates the same dialog with `replaces_label_id`; correction retains partition and machine result, creates a revision and makes dependent old assets unavailable until rebuilt/approved. **Approve reference** sends `governance_reference_approve` with label IDs; a separate moderator approves a current, unapproved label. **Inspect reference** shows its authorized metadata, integrity and reference snapshot summary.

**Register calibration asset** opens a dialog for owner with: **Approved question package** select; **Asset title** text (150-character maximum); **Version label** text (default `v1`, maximum 50); **Machine mark being calibrated** select (`analytic_mark` or `fuzzy_mark`); **Approved calibration label IDs** comma-separated positive IDs; **Calibration and monitor policy (JSON)** required 18-row textarea; and Reason (5,000 maximum). `governance_asset_register` requires all eligible current calibration labels for the exact package/provenance, no favorable subset, no duplicate IDs or duplicate answer hashes, and at least the configured number of distinct students. ID arrays permit 1–5,000 entries. The additional **Probability calibrator (JSON)** textarea sends `calibration` with method, features and regularization. Methods are isotonic, logistic, composite and beta; the default is isotonic with raw_dc and regularization 0.01. Composite requires at least two measured inference-time features. Missing diagnostic values are rejected, never filled with invented constants; non-isotonic methods require optional scientific dependencies. The asset stores an immutable draft with fitted probability-calibration and conformal data; it never loads a pickle or arbitrary executable fitted object.

| Required policy field | Normal server default | Backend constraint |
|---|---|---|
| `alpha` | 0.1 | Finite number 0.000001–0.999999 |
| `tolerance_per_10_marks` | 1.0 | Finite number 0–10 |
| `accept_probability` | 0.95 | Finite number 0–1 |
| `quick_probability` | 0.8 | Finite number 0–1, strictly below accept probability |
| `max_interval_width_fraction` | 0.2 | Finite number 0–1 |
| `min_calibration_students` | 20 | Integer 20–5,000 |
| `min_monitoring_students` | 20 | Integer 20–5,000 |
| `max_error_rate` | 0.1 | Finite number 0–1 |
| `min_coverage` | 0.9 | Finite number 0–1 |
| `pause_on_breach` | false | Boolean |

All ten policy keys are required, without unknown keys. The optional probability-calibrator object is a separate top-level request field, not an extra policy key. Normal GUI values come from the server; the JavaScript fallback contains different width/pause values, so the approved saved asset policy is authoritative. **Approve asset** sends `governance_asset_approve` with `asset_id` from a different moderator and makes a valid draft active. **Suspend asset**/**Activate asset** opens **Suspend calibration asset**/**Activate calibration asset**, taking Reason and sending `governance_asset_status`. Owner/moderator may switch an approved asset between active/suspended. Activation revalidates source labels and never unpauses a course automatically. **Inspect asset** shows policy, fit, digest, integrity and availability explanation.

**Calculate advisory** is hidden from moderators to protect blind assessment. Owner/operator/release/analyst/auditor open **Calculate advisory assessment**, enter required **Response ID** (number, minimum 1, step 1) and call `governance_assess`. **Calibrated assessment advisory** displays formatted results: availability, reason, calibrated probability, interval, target and route. Possible advisory routes are ACCEPT, QUICK_VERIFY and FULL_REVIEW; the operational Formative feedback screen separately applies an approved selective policy and current monitoring. This scientific advisory does not itself create formative acceptance or release.  `official_route` remains FULL_REVIEW and `auto_release` false. Suspended/stale assets, paused courses, mismatched provenance, appeals, calibration students/duplicate content, unsafe outputs and diagram/mixed originals return unavailable full-review advice. A button can remain visible for a suspended asset; its result still denies applicability.

**Run monitoring** opens **Run approved monitoring window** for owner/moderator. Enter **Monitoring label IDs**, comma-separated positive IDs, then send `governance_monitor` with asset ID. The window must include every current unused matching monitoring label, including pending approvals. Missing, stale or insufficient labels produce an invalid stored window without valid rates. A valid window records row error rate and student-cluster simultaneous coverage with numerators/denominators. A threshold breach suspends the asset; it pauses course processing only when `pause_on_breach` is true. **Inspect monitoring** reveals measurements, reference currency, breach and pause status. A valid used window cannot be counted again for the same asset.

**Assign quick verification** opens its dialog for moderator with required **Response ID**, **Assigned course owner** select and Reason. `governance_quick_assign` requires a currently available QUICK_VERIFY recommendation and an active authorized owner; it does not disclose the advisory to the blinded moderator. **Record quick verification** is available only to that assigned owner and opens **Check outcome** (“Confirm advisory after evidence check”/`confirm`, or “Escalate concerns for full investigation”/`escalate`), Reason and required **Evidence checked** textarea (GUI minimum five, backend maximum 10,000 characters). `governance_quick_check` rejects stale recommendations and repeated decisions. The research decision is immutable and cannot replace official faculty assessment. **Inspect quick verification** shows its record; relevant decision text remains blinded to moderators until adjudication/release/withdrawal.

Storage comprises `governance_labels`, `governance_label_approvals`, `governance_assets`, `governance_asset_approvals`, `governance_asset_events`, `governance_windows`, `governance_window_labels`, `governance_quick_assignments` and `governance_quick_decisions`, linked to assessment/result records and audit. Approval records establish institutional authorization, not statistical validity or VCET acceptance. Negative checks should cover demo rejection, leakage, missing census labels, duplicate content, stale corrections, insufficient students, mismatched digests and advisory inability to release marks.

## Outbound delivery

The **Outbound delivery** tab is visible to operator, release and auditor. It contains **Verified candidate contacts** (Candidate, Email, Status, Revision, actions) and **Outbound delivery jobs** (Job, Channel, Source, Status, Latest error, actions). Operators see email jobs only. Release sees ERP/email jobs; auditors inspect both but receive an email hash instead of the address and cannot mutate records. The GUI never asks for endpoint passwords or destination URLs; these belong to server configuration.

**+ Verified email contact** and **Revise contact** open **Save verified contact** for operator/release. Inputs: required **Course** select, **Candidate code** text (100 maximum), **Verified email address** email input (plain ASCII, maximum 254 characters; local part maximum 64), checkbox **Identity, email ownership and notification authority checked**, and Reason (2,000 maximum). The checkbox is initially checked, so staff must actually verify identity/authority before saving. `delivery_contact_save` receives course/candidate/email, boolean verified, current revision (0 for new) and reason. The candidate must already have a response in that course. Saving advances revision and activates the mapping; it is an institutional verification record, not an automatic email-ownership challenge. **Disable contact** takes Reason and sends `delivery_contact_disable` with contact ID/revision; it disables the mapping and advances revision. Stale revision updates fail.

**Queue notification email** opens a dialog with required **Candidate notification** select and sends `delivery_queue` with channel `email`, notification ID and generated idempotency key. It needs an active verified mapping. **Queue ERP transfer**, release role only, uses **Release export batch** select with channel `erp` and batch ID. Create the pending released-result batch in Candidate portal & ERP first. No available source produces a clear error. Reusing a queue idempotency key with identical parameters returns the earlier job; different parameters fail. An existing active delivery job for the source prevents duplicate queue creation. Notification emails contain a generic update notice, no marks or access tokens.

**Inspect delivery** shows **Delivery job and attempts**, including payload digest, source, destination hash, attempt history, outcomes/receipts and recorded events. **Retry delivery** requires Reason and sends `delivery_retry`; visible for retryable/ambiguous jobs. **Cancel delivery** requires Reason and sends `delivery_cancel`; visible for queued/retryable/ambiguous/blocked jobs. ERP mutations require release; email mutations permit operator/release. In-flight or sent work cannot be cancelled. There is no dedicated GUI receipt-override or “resolve ambiguity” dialog: inspect destination evidence, reconcile externally, then record the justified retry/cancel. Retrying retains the transport send key, but SMTP cannot guarantee deduplication.

| Delivery state | Meaning and next permitted work |
|---|---|
| queued | Durable job exists; worker has not claimed transmission. Queueing is not receipt. |
| sending | Worker holds a 180-second lease; cancellation is blocked. |
| sent | Matching ERP acknowledgment or SMTP acceptance recorded. SMTP acceptance does not prove inbox receipt. |
| retryable | Transport/receipt failed; remote outcome can still be unknown. Reconcile before explicit retry. |
| ambiguous | Worker lease expired with unknown remote outcome. Reconcile before retry/cancel. |
| blocked | Source, permission, recipient or destination changed. Investigate; cancel/recreate only after correction and reconciliation. |
| cancelled | Explicitly cancelled job retained with its history. |

`delivery_contacts`, `delivery_jobs`, `delivery_attempts` and `delivery_events` hold this workflow. Source export batches/notifications remain in integration tables. The worker rechecks authority, release snapshot, contact revision, payload hash and destination before transmission and again before acknowledging success. The configured adapter implements HTTPS ERP and authenticated TLS SMTP, disabled unless explicitly enabled. Local injected/mock transport tests do not establish real ERP/email delivery. Deployment configuration and a separate delivery worker are required; browser queueing alone never sends. Validate disabled configuration, obsolete contact/source blocking, durable idempotency, failed/expired attempt recovery, matching receipts and inability to cancel sent work.

## Reports for these screens

All nine reports use the existing Reports & exports screen and support CSV, XLSX, PDF and JSON. Course membership and blind-review redaction remain enforced; requesting an export creates an audit event. Empty report rows mean no authorized records, not that a system was validated.

| Report key | Authorized roles | Content |
|---|---|---|
| `workflow_assignments` | owner, operator, moderator, release, auditor | Latest slot allocations, cycles, deadlines, completion and overdue status. |
| `workflow_conflicts` | owner, operator, auditor | Immutable prospective recusals. |
| `workflow_issues` | owner, operator, moderator, release, auditor | Issue scope, impact, replacement, investigation resolution and current status. |
| `governance_assets` | owner, operator, moderator, release, analyst, auditor | Targets, provenance, approvals, availability, integrity and calibration student counts. |
| `governance_labels` | Same six governance roles | Partitions, result/reference marks, critical-error flags, revisions and approvals. |
| `governance_monitoring` | Same six governance roles | Window counts, rates, coverage, breach, suspension/pause and reference currency. |
| `governance_quickchecks` | Same six governance roles | Assignments, evidence, outcomes and responsible staff. |
| `delivery_outbox` | operator, release, auditor | Delivery channel/source, current status, attempts, receipt and payload hash. |
| `delivery_attempts` | operator, release, auditor | Per-attempt start/end, outcome and receipt. Operator remains email-only. |

Source basis: `static/app.js`, `static/v13_ui.js`, `workflow.py`, `workflow_schema.sql`, `governance.py`, `governance_schema.sql`, `delivery.py`, `delivery_schema.sql` and authenticated routing in `web.py` from the current implementation package. These chapters document the implemented design; they do not certify completed browser or institutional acceptance.


# Version 1.4 GUI additions: current implementation design

This chapter describes the five additional sections in the synchronized CertiGrade 1.4.2 source. It is a design and procedure specification derived from the shipped JavaScript, Python action handlers and module guides. It contains no claimed browser screenshots. The local browser acceptance run remains blocked; backend/HTTP tests and JavaScript syntax checks are separate evidence.

## Shared interaction and access rules

Sign in with an assigned staff account, choose an authorized course and open the required section. The full application has seventeen distinct navigation sections across eight roles; each account sees a subset. Curriculum sources, Formative feedback, Reviewer study, and Corrections & assurance are available to the seven nonadministrator roles. Experiments is available to owner, moderator, analyst and auditor. Tab visibility does not grant every action or expose every record.

Forms use the existing modal shell, labeled controls, Cancel and submit buttons, completion notices and displayed error messages. A failed request does not constitute a saved event. Refresh before retrying a stale version conflict. Server checks enforce session, CSRF on mutation, role, course membership, independent approval, bounds and current workflow state; changing HTML or calling an action directly does not bypass these checks. JSON fields must contain valid JSON and pass the server schema. Example values are starting templates, not approved academic data.

All five sections use the same SQLite database and shared audit mechanism. Historical records are retained through versioned or append-only events. Ordinary student implementation should use application actions, not direct SQL edits. Reports are requested through **Reports**, selecting the permitted family, scope and CSV, XLSX, PDF or JSON format. JSON retains nested records most completely. A separately signed evidence ZIP is an additional authorized workflow, not another standard report format.

## Curriculum sources

The page contains **Curriculum source versions** and **Governed assessment package activation**. The source table shows ID/title, version, access class, inclusive effective interval and current status. The package table shows package/assessment key, approval, current execution eligibility and controls. Inspect is available according to source visibility; ownership and approval are separate responsibilities.

| Dialog or control | Fields and action | State, authority and validation |
|---|---|---|
| Register source version | Course; stable source key; title; version label; TXT/PDF/DOCX file; rights basis/reference; access class; rights-confirmation checkbox; effective-from/until; OCR fallback checkbox; installed OCR language; module/CO/concept tags JSON. Action `curriculum_upload`. | Owner only. Stable key uses letters, digits, underscore, dot or hyphen. GUI cap is 8 MB; server cap is 8 MiB. PDF permits 1–10 pages. Rights basis is institution-owned, permission, open license or public domain. Required declared authority does not itself obtain permission. |
| Inspect source | Original digest, rights, interval, parser metadata and all chunks with anchors, character offsets and text; Download original source uses `curriculum_download`. | Course access is enforced. Faculty-restricted passages are visible only to owner, reviewer, moderator and release officer. Other course roles receive permitted metadata. Restricted sources cannot bind into general assessment packages. |
| Approve source and extraction | Confirm original/every chunk inspected; confirm rights/access checked; approval reason. `curriculum_source_approve`. | A separate moderator approves. Incorrect extraction requires a corrected new source version; the approval form does not edit immutable text. |
| Author or revise gold set | Gold version label and complete queries/retrieval/thresholds JSON. `curriculum_gold_save`. | Owner labels every chunk for every query, using relevance 0–3 and at least one positive per query. `judgments_complete` must explicitly be true. Zero-filled template labels cannot be accepted as genuine gold. |
| Approve gold set; Run approved retrieval gate | Approval reason via `curriculum_gold_approve`; execution via `curriculum_gold_run`. | Separate moderator approves; owner/moderator runs. Inspection shows recent runs, query counts, recall, MRR and nDCG. Execution failures retain unavailable metrics rather than fabricated values. |
| Activate, Suspend, Retire source | Required reason; action `curriculum_source_status` includes the expected event ID. | Owner/moderator. Activation requires independent approvals and the exact current successful run. Effective intervals for active versions of the same logical source cannot overlap. Retirement is terminal for that source version. |
| Build package binding | Assessment date, logical assessment-question key and comma-separated selected chunk keys; `curriculum_bind_preview`. | Owner/moderator, active course-access source. Returns canonical `curriculum` and `retrieval` JSON with content/gate commitments. |
| Package gold gate | Selected canonical evidence table; version label; complete combined-pool gold JSON; independent approval and run controls. `curriculum_package_gold_save`, `curriculum_package_gold_approve`, `curriculum_package_gold_run`. | Owner authors for an approved bound package; separate moderator approves; owner/moderator executes. Every query explicitly judges every evidence ID in the combined pool. Source tests alone do not measure this combined retrieval pool. |
| Activate/Reactivate/Retire package | Required reason and expected activation ID; `curriculum_package_activate`. | Moderator only. One current package per course and logical assessment-question key; activation binds the exact passed combined-package gate. Earlier versions remain readable. |

The practical sequence is: register source → inspect → independently approve → author complete gold labels → independently approve labels → run gate → explicitly activate → build binding → create/approve package → author/approve/run combined-package gold → activate package. Every query must pass every declared threshold; a favorable average cannot conceal one failed query. A source supports up to 100 chunks and a package up to 100 selected chunks. Gold sets contain 1–20 queries. Retrieval top-k is 1–10, with candidate pool at most 100. Configuration and approved model pins must match the frozen gate configuration.

Copy the binding builder's wrapper into **Question packages → Model configuration (JSON, optional)**, merging other model settings. A structurally valid binding disables the manual evidence controls and their required flags; the server materializes the canonical chunk text. It still validates rights, course, hashes, dates and gates. Malformed JSON blocks submission; clearing the binding restores manual controls and their retained values. Manual evidence also supports an optional inclusive end date, preserved when copying a package revision.

**Reactivation is explicit.** A new source run does not automatically reactivate a previously active source: its status remains gate-pending until activation records that exact run and rechecks overlap. Changed source commitments require affected package versions to be rebuilt and independently approved. Revised package gold requires approval, success and package reactivation. The package table distinguishes **Active for new work**, **Activation recorded · new work blocked**, and **Inactive**, displaying the current block reason. An archived package cannot execute despite an old activation record.

Extraction is bounded: DOCX covers main-document paragraph/table text; PDF OCR is a fallback for pages without extracted text. Headers, drawings, formulas and handwritten semantics still require faculty inspection. BM25 and lexical reranking work without model assets. Dense/hybrid retrieval and the local-model reranker require actual installed, pinned assets. MMR uses token-Jaccard redundancy. Gold metrics do not become online correctness guarantees for unseen answers.

## Formative feedback

This page presents **Versioned selective policies**, **Selective formative routes**, and **Faculty formative checks**. It governs separately labeled practice feedback. It cannot change official final marks or bypass two independent reviews, moderation and separate summative release.

| Dialog or control | Fields and action | Key checks |
|---|---|---|
| Propose selective policy | Approved package and calibration asset; formative/summative context; title; local start/expiry times; accept/quick probabilities; normalized maximum interval width; audit fraction; comma-separated boundaries; institutional authorization reference; reason. `selective_policy_create`. | Owner. Times convert to UTC; positive duration at most 366 days. Probabilities/width are 0–1; audit fraction 0.01–1. At most twenty unique boundaries strictly between 0 and 1. Thresholds cannot weaken the approved calibration asset. |
| Inspect/Approve policy | Inspect version/body; independent approval uses `selective_policy_approve`. | Moderator distinct from author. Entering an institutional reference records a declaration; it does not grant institutional approval. |
| Suspend immediately; Activate policy | Reason; `selective_policy_status`. | Owner/moderator can activate or suspend. Release officer can suspend, not activate. Current access revalidates dependent feedback. |
| Calculate selective route | Approved policy, response ID; `selective_route` also sends expected version and idempotency key. | Owner/operator. Current package/model/source provenance, response cycle, monitoring, flags and boundaries are rechecked. Reusing an idempotency key with changed parameters is rejected. |
| Assign formative verification | Eligible faculty member and reason; `selective_assign`. | Owner/operator for unchecked quick/audit cases. Independent reviewer/moderator required; assignments are versioned and conflicts/exclusions checked. |
| Open formative evidence | Explicit acknowledgement of permanent official-assessment exclusion; `selective_inspect`. | Assigned reviewer/moderator only. This is a mutation because it records exposure. Opening metadata alone does not authorize hidden content. |
| Record formative decision | Confirm, override or escalate; every criterion mark with live total; missed-critical-error checkbox; evidence checked; feedback; reason. `selective_check`. | Requires prior authorized inspection. Marks stay within criterion maxima and sum exactly. A missed critical error cannot be confirmed. Decisions are immutable. |

Actual calibrated references and an independently approved active asset are prerequisites. Demo model references are ineligible. A current healthy scheduled monitoring window is mandatory: approval alone, missing initial monitoring, a stopped worker with stale results or a suspended source cannot qualify acceptance.

Eligible formative cases route to `AUTO_ACCEPT`, `AUDIT_REVIEW`, `QUICK_VERIFY` or `FULL_REVIEW`. Summative context always routes to full review. Audit selection is deterministic for the response cycle and policy, using a hidden frozen seed; repeated routing does not reroll the sample. A sampled case stays withheld until the assigned audit completes. Expiry, invalid provenance, unsafe flags, consequential boundary crossings, appeal or withdrawal cause full review or withholding.

**Before inspection, blind reviewer/moderator state substitutes `WITHHELD` for the decision and removes decision-bearing details.** The table displays “Hidden before assigned inspection”; assignment reasons and completed checks are also withheld where required. After explicit authorized inspection, the reviewer sees the original answer, uncertain criteria first, exact answer/source spans, structured observations and provenance. Citations are inspectable evidence links, not proof of semantic correctness.

The exposure remains recorded after reassignment or escalation and excludes that account from official blind marking, moderation or release for that response. Prior official participants, package authors/approvers, conflicts and relevant issue responsibilities can also prevent assignment. Confirm retains the calibrated target; override records corrected criterion marks; escalate releases no formative mark. Candidate access rechecks current eligibility instead of trusting an old route.

## Reviewer study and signed evidence archives

This section separates course-manager controls from dedicated participant tasks. Owner/moderator/analyst/auditor can inspect their permitted research management projection. Participants use dedicated reviewer accounts without source-course membership; they do not inherit staff access to source answers, reference marks or machine output.

| Form or workflow | Fields and actions |
|---|---|
| Create research protocol | Owner supplies course, title, version, institutional approval reference, full consent notice, configuration JSON and frozen case annotations JSON. `study_protocol_create` snapshots cases and hashes. Configuration declares display mode, seed, analytic/fuzzy machine target, serious-error/tolerance values per ten marks, purpose, retention instruction and reference-annotation reason. Cases give response ID and explicit critical-reference/machine-detection labels. |
| Inspect and approve | A separate moderator checks frozen protocol, source snapshots and annotations; `study_protocol_approve`. Cases require released assessments, successful stored machine results and approved packages. Use 3–300 cases, a multiple of three, within the aggregate snapshot bound. |
| Invite participants | Owner enters comma-separated dedicated reviewer user IDs; `study_invite`. Invitations are limited to 300 accounts per request. |
| Consent and withdrawal | The participant reads the full notice, explicitly confirms voluntary agreement and submits `study_consent` bound to the protocol digest. Withdrawal requires a reason via `study_withdraw`. Staff cannot consent for somebody else. |
| Freeze randomized allocation | Owner uses `study_allocate` after eligible participants consent. Participant count is a multiple of three. Allocation freezes seeded order and condition/position counterbalance. |
| Start/Open task | `study_start` records timing; subsequent `study_view` opens the authorized projection. Complete preceding allocated tasks first. Restarting does not reset the clock. |
| Initial/final judgment | Every criterion mark, critical-error yes/no, confidence 1–5, intervention (independent/accept/edit/override/escalate), and reason; `study_judge`. Each stage commits once; the server computes the total. |
| Reveal and inspect | `study_reveal` permits the assigned condition's machine projection only at its valid stage. Evidence inspection records `study_event`. |
| Post-block questionnaire | Ten individual ratings (1–5 or not applicable), raw-DC probability comprehension answer, and optional comments on missing evidence, confusing display, time and forced review; `study_feedback`. No unvalidated aggregate trust score is created. |
| Close study | Owner/moderator records a reason via `study_close`; historical records remain. |

In `unaided`, machine output stays hidden even after completion. In `machine_first`, the permitted machine projection appears from task start; its initial judgment is therefore already assisted. In `human_first`, initial independent judgment precedes explicit reveal and final judgment. The protocol fixes `display_mode` to `score_only` or `evidence`. Score-only withholding is server-side: hidden evidence, uncertainty and provenance are absent from the response, not merely collapsed in HTML. Evidence mode distinguishes raw fuzzy DC from available calibrated probability and displays missing calibration as unvalidated.

Current guards also reject **prior official marking or formative inspection of the same case**, and **overlapping cases already started by the same account in another protocol**. New protocol IDs do not reset exposure. Use independent participants or disjoint case blocks for interface comparisons. Dedicated-account checks cannot detect off-system discussions or one person using multiple accounts; institutional study procedures remain necessary.

The system measures elapsed wall-clock intervals, including interruptions. Allocation balances three assistance conditions and positions; it is not a claim of complete carryover balance. Recorded retention text is not an automatic deletion timer. Withdrawal blocks further participation while preserving records according to the stated consent arrangement.

Signed export has two dialogs. **Request export permission** takes approved package, analyst/moderator grantee ID, exact purpose, source/response redistribution evidence and future timezone-aware expiry (`replay_permission_request`). A separate moderator who is neither requester nor recipient approves; grants can be revoked. **Signed evidence archive** takes up to twenty response IDs, purpose, permission/custody reference and a default-on redaction checkbox (`replay_export`). Moderator/analyst/auditor accounts must have every selected course; auditors always receive redaction. Full content requires a current approved grant for the exact package and matching purpose, plus validated source rights. Faculty-restricted sources and unknown legacy redistribution rights cannot be exported in full. Blinded source-case restrictions also apply.

The archive dialog returns a ZIP download, digest and verification instructions. The host must already hold its protected signing key. Verify against an independently obtained public key. A signature establishes integrity, not encryption, academic correctness or the right to redistribute. Redacted commitments cannot perform numeric replay. Full replay uses stored observations and compatible installed code; it does not rerun an external model.

## Corrections & assurance

The main page shows **Your current reviews**, **Review correction history**, **Faculty evidence links**, **Monitoring schedules**, and **Scheduled execution history**. Case-specific editing buttons are reached by opening the response in **Submissions & review**. This placement matters: history inspection alone is not the correction editor.

**Correct blind review** collects every corrected criterion mark, reason category, justification and feedback (`assurance_review_correct`). The form submits response revision, original review ID and expected correction version. The account must own a sealed current review and retain valid assignment/course authority. Correction is available before a second review and before adjudication/cycle change; machine/peer outputs remain hidden. The server verifies maxima and the exact sum, preserves the original row and appends the correction. After the window closes, use independent adjudication or appeal. Migrated unsealed reviews cannot claim newly established blindness.

**Link faculty evidence** collects criterion, approved source, answer start/end, source start/end, supports/contradicts/insufficient relation, reason category and justification (`assurance_evidence_link`). Both texts are displayed. Offsets count Unicode characters, start inclusive and end exclusive. The server checks exact substring equality, source membership, inclusive effective dates, response cycle and expected annotation version. Unknown sources, mismatched text, reversed/out-of-range offsets and stale edits fail. An annotation preserves the machine trace and does not change marks. A new version supersedes only that actor's link for that criterion; peer annotations stay hidden during independent assessment.

The reason categories are manual assessment, arithmetic, rubric application, misread response, alternative valid answer, missing evidence, mislinked evidence, span boundary and contradiction. A selected category does not replace explanatory text.

**Create monitoring schedule** requires an active approved calibration asset, interval of 5–43,200 minutes and reason (`assurance_schedule_create`, owner). A separate moderator approves (`assurance_schedule_approve`); owner/moderator can disable with a reason (`assurance_schedule_disable`). Changing interval requires a new approved schedule. Run the monitoring worker separately; the first slot is due one interval after approval. The worker rechecks the author's current authority and consumes all unused monitoring references for the exact asset, rather than a selected favorable subset. Unique schedule/slot keys prevent duplicate windows.

Execution history distinguishes completed, invalid, no-labels, blocked and failed runs and links the underlying monitoring window. Missing/invalid/failed monitoring suspends the asset; stale or disabled monitoring withholds formative eligibility. Recovery requires correcting the underlying cause, the prescribed asset approval/reactivation and a new valid run. Current GUI/report projections preserve blind marking restrictions.

## Experiments

The page has **Research datasets** and **Persisted research runs**. Owner/analyst register datasets and queue approved work; a separate moderator approves data. Auditors see permitted operational/aggregate projections, not raw dataset details or prediction exports.

**Register annotated dataset** takes course, title, faculty/source reference, institutional research/consent reference and rows JSON (`research_dataset_save`). Supply 8–2,000 pseudonymous rows, at most 1.8 MB. Required row content includes student/question/course/exam identifiers, answer, maximum mark, two human marks, adjudication and method-specific critical-error labels. Explicit splits are train, development, calibration or test; omitting all split values requests the grouped split. Synthetic mode requires `SYNTHETIC_` student IDs. Detected personal identifiers are rejected; this is not a complete anonymization guarantee.

**Inspect dataset** uses `research_dataset_detail`, returning fifty records per page with Previous/Next controls, total rows and page count. Inspect all pages before approval; the summary count is not the whole dataset. **Approve dataset** records a reason against the immutable digest (`research_dataset_approve`).

**Queue experiment** sends configuration JSON and an idempotency key (`research_run_queue`). The template exposes mode, methods, seed, four split ratios, near-duplicate threshold, scoring policy, calibration, bootstrap repetitions, ablations and question-to-package mapping. The server also accepts one holdout dimension and supported `method_options`. Ratios must be positive and sum to one; methods must be distinct B0–B7; bootstrap is 100–2,000; at most twenty named ablation recipes are accepted. Unknown keys fail. Predeclare methods, policies and split decisions before viewing test outcomes.

Lexical mode executes B0 only; synthetic mode is explicitly artificial; local mode requires configured real assets. B0 is TF-IDF/exemplar scoring. B1 supports a learned CPU encoder or optional registered pretrained transformer. B2/B3 are holistic/criterion local-model baselines; B4/B5 add actual retrieval/repeated-view aggregation; B6 applies the fuzzy mechanism; B7 adds frozen calibration/conformal research outputs. These jobs cannot release official marks.

GUI `method_options` currently permits requested **B1** options, not arbitrary options for every method. Optional pretrained execution uses `encoder: local_transformer` and a server-approved `asset_id`. Students cannot submit model directories. The administrator installs licensed safe local weights, records their complete-file digest in `CERTIGRADE_RESEARCH_ENCODER_REGISTRY`, and configures the writable trained-artifact directory. The queued job freezes this registry binding; execution rechecks exact files. Bounded settings include 1–5 epochs, batch size 1–16, 32–512 tokens, learning rate 0.000001–0.001 and up to 1,000 steps. Dependencies and genuine assets are external prerequisites; synthetic/loader tests do not prove successful real pretrained fine-tuning.

Keep the research worker running. **Inspect run** calls `research_run_detail`, displays retained configuration/splits/attempts/results/errors and offers **Download run JSON**. Cancel queued work uses `research_run_cancel` with a reason. **Recover expired worker** uses `research_run_recover`; a still-valid lease is not recoverable merely because the button is visible. Attempt fencing prevents a late worker from overwriting recovered work. Failures remain recorded instead of substituted demo predictions.

## Report permissions for these sections

All listed families use the shared four-format exporter and authorized course scope. Per-row blind restrictions apply in addition to these role lists.

| Families | Permitted roles and restrictions |
|---|---|
| `curriculum_register` | Seven nonadministrator course roles; metadata register, not unrestricted original content. |
| `curriculum_retrieval_tests` | Owner, moderator, analyst, auditor; source and combined-package runs, including failed execution with unavailable metrics. |
| `selective_policies`, `selective_routes`, `selective_checks` | Owner, operator, release, analyst, auditor. Blind reviewer/moderator cannot export these families. |
| `study_protocols`, `study_assignments`, `study_judgments`, `study_events`, `study_feedback`, `study_metrics` | Owner, moderator, analyst, auditor. Source marking visibility can block staff export; auditor snapshots/free text are restricted. Dedicated participants do not receive manager reports. |
| `assurance_corrections`, `assurance_evidence`, `assurance_monitoring` | Seven nonadministrator roles, with own/peer and blind-review projections enforced. |
| `research_runs`, `research_metrics`, `operations_metrics` | Owner, moderator, analyst, auditor. |
| `research_predictions` | Owner, moderator, analyst; auditor explicitly denied. |

These sections add eighteen report families. Their presence and synthetic verification do not establish live-model academic accuracy, browser acceptance, institutional authorization or production capacity. Retain actual acceptance records separately from this design description.


# Report catalogue and export behaviour

There are 55 report families and four supported formats per family: CSV, XLSX, PDF and JSON, giving 220 family-format combinations. The role list is an eligibility list; server-side course scope, blind-review restrictions, approved academic plans and report-specific data projection still apply. The separate controlled ERP release batch offers CSV or JSON and has its own immutable delivery contract.

| Exact report key | Module | Authorized roles |
|---|---|---|
| `academic_co` | academic | analyst, auditor, moderator, operator, owner, release |
| `academic_co_detail` | academic | analyst, auditor, moderator, operator, owner, release |
| `academic_course` | academic | analyst, auditor, moderator, operator, owner, release |
| `academic_cumulative` | academic | analyst, auditor, moderator, operator, owner, release |
| `academic_exam` | academic | analyst, auditor, moderator, operator, owner, release |
| `academic_outcomes` | academic | analyst, auditor, moderator, operator, owner, release |
| `academic_semester` | academic | analyst, auditor, moderator, operator, owner, release |
| `academic_survey` | academic | analyst, auditor, moderator, operator, owner, release |
| `appeals` | service | auditor, moderator, operator, release |
| `assurance_corrections` | assurance | analyst, auditor, moderator, operator, owner, release, reviewer |
| `assurance_evidence` | assurance | analyst, auditor, moderator, operator, owner, release, reviewer |
| `assurance_monitoring` | assurance | analyst, auditor, moderator, operator, owner, release, reviewer |
| `audit` | service | admin, auditor |
| `candidate_requests` | integrations | auditor, operator, release |
| `criterion` | service | analyst, auditor, moderator, release, reviewer |
| `curriculum_register` | curriculum | analyst, auditor, moderator, operator, owner, release, reviewer |
| `curriculum_retrieval_tests` | curriculum | analyst, auditor, moderator, owner |
| `delivery_attempts` | delivery | auditor, operator, release |
| `delivery_outbox` | delivery | auditor, operator, release |
| `errors` | service | analyst, auditor, moderator, operator |
| `evidence` | service | analyst, auditor, moderator, owner, release, reviewer |
| `feedback` | service | analyst, auditor, moderator, operator, owner, release, reviewer |
| `governance_assets` | governance | analyst, auditor, moderator, operator, owner, release |
| `governance_labels` | governance | analyst, auditor, moderator, operator, owner, release |
| `governance_monitoring` | governance | analyst, auditor, moderator, operator, owner, release |
| `governance_quickchecks` | governance | analyst, auditor, moderator, operator, owner, release |
| `ingestion_register` | ingestion | analyst, auditor, moderator, operator, owner, release, reviewer |
| `integration_outbox` | integrations | auditor, release |
| `marks` | service | analyst, auditor, moderator, operator, owner, release, reviewer |
| `moderation` | service | auditor, moderator, release |
| `operations_metrics` | research | analyst, auditor, moderator, owner |
| `package` | service | analyst, auditor, moderator, owner, release, reviewer |
| `provisional` | service | analyst, moderator, release |
| `release_history` | service | analyst, auditor, moderator, operator, owner, release |
| `research` | service | analyst |
| `research_metrics` | research | analyst, auditor, moderator, owner |
| `research_predictions` | research | analyst, moderator, owner |
| `research_runs` | research | analyst, auditor, moderator, owner |
| `selective_checks` | selective | analyst, auditor, operator, owner, release |
| `selective_policies` | selective | analyst, auditor, operator, owner, release |
| `selective_routes` | selective | analyst, auditor, operator, owner, release |
| `study_assignments` | study | analyst, auditor, moderator, owner |
| `study_events` | study | analyst, auditor, moderator, owner |
| `study_feedback` | study | analyst, auditor, moderator, owner |
| `study_judgments` | study | analyst, auditor, moderator, owner |
| `study_metrics` | study | analyst, auditor, moderator, owner |
| `study_protocols` | study | analyst, auditor, moderator, owner |
| `summary` | service | analyst, auditor, moderator, operator, owner, release, reviewer |
| `transcription_audit` | ingestion | analyst, auditor, moderator, operator, owner, release, reviewer |
| `workflow_assignments` | workflow | auditor, moderator, operator, owner, release |
| `workflow_conflicts` | workflow | auditor, operator, owner |
| `workflow_issues` | workflow | auditor, moderator, operator, owner, release |
| `workload` | service | analyst, auditor, moderator, operator, owner, release, reviewer |


## Scope and privacy rules

Academic reports require a matching approved plan: exam for academic_exam/academic_co/academic_co_detail, course for academic_course, semester for academic_semester, outcomes for academic_outcomes/academic_survey, and cumulative for academic_cumulative. Referenced courses, plans, roster revisions and released marks are revalidated. A missing required answer, unapproved attendance change or unresolved appeal remains incomplete rather than becoming an invented zero.

The visible submission search/page/status does not restrict a report. Supply the course and approved plan in the report card. Reports retrieve the full permitted scope independently of the bounded screen page. Owners/operators do not obtain hidden peer review text through core reports. Auditor output excludes original answer/model traces; research_predictions is denied to auditors even if a generic card is offered. Reviewer-study exports are manager-scoped and preserve protocol boundaries. Selective reports are withheld from blind reviewer/moderator roles. Delivery operators remain email-only; auditors receive a contact hash instead of the raw email address.

Curriculum reports export metadata and retrieval-test results, not original source passages. Restricted faculty source content is additionally gated. Failed retrieval execution records null metrics and the failure reason. Study and research records are research evidence; their existence does not change the official released ledger.

## Download and archival formats

The GUI requests GET `/api/report` with kind, format, optional course_id and the required plan_id. The attachment is named `certigrade_<kind>.<format>`. JSON preserves structured records and metadata. CSV is a flat formula-safe projection: null is blank and potentially executable text receives a protective prefix. XLSX separates Records and Metadata and validates spreadsheet limits, unsupported XML controls and 32,767 UTF-16-unit cell text. PDF validates supported glyphs and script rendering. Exporters return an explicit error rather than silently truncating an oversized record. Preserve JSON with a human-readable report when exact archival detail matters.

The report_requested audit event records a scoped request and selected row count, not successful browser saving. The two ingestion report handlers currently enforce permissions but do not append a report-request audit event. A requirement to audit every export must account for that known exception. External SMTP acceptance is not proof of inbox receipt, and a queued ERP job is not an institutional acknowledgment.

A downloaded report remains a historical file when the underlying case enters appeal or a later policy supersedes it. Before circulation, reconcile the candidate set, policy/plan IDs, current release cycle and withheld reasons. Do not add release_history rows as though each were a distinct student result; marks is the current official released subset.

## Verification and operational acceptance

The release verification artifacts identify executed synthetic correctness tests and populated format readbacks. Their results must be read together with mode and scope. They do not establish the academic validity of a live model, representative subgroup performance, capacity under institutional load, actual ERP/email delivery or completed browser acceptance. The current source retains scripts and acceptance procedures for those separately executed gates.

For changes, test positive and denied actions, concurrent/stale edits, response replacement/appeal cycles, source retirement, monitoring expiry, worker failure/lease recovery, backup and upgrade, and populated exports. Use the application's check/backup/restore/upgrade commands rather than editing stored marks or executing ad hoc SQL against an operating database. The complete current use-case catalogue is docs/USE_CASE_AUDIT.md with docs/use_cases.json; this design guide is a field/schema reference, not a claim that every imaginable case has been tested.


# Database architecture and domain relationships

## The physical database and schema version

CertiGrade-ZD 1.4.2 uses Python's SQLite interface and schema version 5. In the student procedure, the physical database is `data/training.sqlite3`, relative to the project directory. The application also accepts another path through the global `--db` option. Database initialization creates the structure; a downloaded source archive containing `.sql` definitions is not itself a populated database.

The current source defines **96 application tables, 759 columns, 19 explicitly named indexes and 234 triggers**. The 349 named schema objects exclude SQLite internal tables and implicit indexes. There are 234 foreign-key column references and 146 CHECK expressions. The dictionary was independently compared with `docs/SCHEMA_V14.md`: all 96 tables and 759 columns match the shipped SQL.

Thirteen schema files define the core and academic, ingestion, integration, security, workflow, delivery, governance, curriculum, selective, study, assurance and research domains. The accompanying `CertiGrade_ZD_schema_v5.sql` concatenates their actual definitions in loader order. The application and domain modules validate transactions; the browser never opens SQLite directly.

## How to read the relationship figures

The figures deliberately show selected relationships at a readable scale. Solid arrows denote SQL foreign keys; dashed arrows denote identifiers stored within JSON and checked by application logic. They do not depict every one of the 96 tables. The complete dictionary below records every declared column and foreign-key target. A foreign key alone permits multiple child rows; a primary-key or unique constraint can reduce a relationship to one-to-one. Repeated names such as candidate_code do not create a foreign key automatically.

![Figure 2 Selected package and curriculum relationships](/workspace/scratch/bf2b8176d146/sync_revision/editorial/figures/fig04_curriculum_evidence_model.png)

![Figure 3 Selected core assessment relationships](/workspace/scratch/bf2b8176d146/sync_revision/editorial/figures/fig09_data_model.png)

## Identity course membership and access

`users` holds staff identities and one of the eight role values. `course_members` is a many-to-many bridge with the composite key `(course_id, user_id)`. Role checks and membership checks are both performed by the service. An account's presence in `users` does not give unrestricted access to assessment records.

`password_hash` stores a salted scrypt representation. Session and candidate access tokens are stored as hashes. `mfa_credentials` stores encrypted authenticator secret material; the deployment key is supplied outside the database. `login_limits` records hashed usernames and lockout counters without an account FK, so attempted unknown usernames can also be limited. The role/course design should be tested through denied actions as well as successful actions.


## Assessment evidence and decision history

A `packages` row is one immutable version of a question, rubric and reference configuration. The package JSON sits in `data`; there are no separate `rubrics` or `criteria` tables. Independent package approval is recorded through approval fields and `package_review_events`. An approved package may receive many `responses`.

A response stores submitted content, the marking cycle, current state and current released-mark projection. The partial unique index allows only one non-withdrawn response for a package/candidate pair. Corrections use withdrawal and an immutable `response_replacements` link. They do not overwrite the original answer. The replacement must preserve the candidate and package.

`jobs` retains processing attempts and leases; the partial unique index permits only one queued or running job per response. Each job can produce at most one `results` row. Separate `reviews` retain two independent human reviews per cycle, and `decisions` retains one moderation decision per cycle. Appeals advance the cycle. Current release fields live on `responses`; there is no separate `releases` table. SQL triggers and service rules require a matching decision and enforce permitted state transitions.


## Uploaded originals OCR and transcription provenance

The original file is the `ingestion_documents.original` BLOB. Rendered page PNGs are BLOBs in `ingestion_pages`. The original is limited to 8 MiB, documents to 1–10 pages, and an individual page to 16 million pixels by schema constraints; ingestion code adds further processing checks.

Every saved transcription revision is retained in `ingestion_drafts`. OCR attempts retain engine, language, confidence metadata, output hash and outcome in `ingestion_ocr_runs`. The verification link binds the selected draft to the exact response text and hash. One document can be verified once, and a response can be linked to at most one verification. Storage and verification support traceability; they do not establish that OCR or handwriting recognition is academically correct. Diagram and mixed answers follow the implemented human-marking path.


## Academic plans JSON references and calculations

`academic_plans` stores grading, exam, course and semester versions. `academic_governed_plans` stores outcomes and cumulative versions. The two tables share an application-managed numeric ID namespace, protected against collisions by triggers. The JSON `config` column is immutable; a changed configuration requires a new version and independent approval.

Exam JSON references package IDs in question groups. Course JSON references exam-plan IDs; semester JSON references course-plan IDs. Governed plans reference relevant exam, semester, grading and course plan IDs. These are application-validated references, not ordinary SQL foreign-key columns. Consequently, `PRAGMA foreign_key_check` alone cannot verify every academic dependency; plan validation, approval rules and report diagnostics are also required.

Roster, not-attempted question and survey rows retain revision histories with separate approval records. Survey counts enforce `attained_count <= respondent_count <= population_count`. An absent candidate, exempt candidate, unattempted question and unfinished marking record have different meanings and must not be reduced to an undifferentiated zero. Marks, grades, CO/PO/PSO attainment and SGPA/CGPA reports are derived from approved configuration and eligible records. They are not stored in a generic reports table.


## Assignment histories recusals and assessment issues

Workflow policy events and approvals determine whether assignments are required. Assignment rows retain slot, cycle, version, assignee, due time and assigning actor; a newer event changes the current assignment projection. A null assignee can represent an unassigned slot. Recusal records remain attached to the affected response and user.

Issues can concern a whole package or one response. Issue impacts preserve the affected response's source cycle and status, with an optional appeal link. A corrected issue identifies a different replacement package. Inspections record which staff member inspected the issue. Final dispositions and immutable histories support later explanation rather than erasing the original assessment context.


## Candidate access and integration records

Candidates are scoped through pseudonymous `candidate_code` values; this release has no separate `students` master table. Candidate tokens reference a course and candidate code. A candidate request identifies the exact released response, marking cycle and release timestamp. Acceptance can link the request to an actual appeal; merely submitting a request does not itself change the mark.

Notifications are immutable rows with audience, kind and entity ID. Their entity association is interpreted by application logic rather than enforced through one polymorphic SQL FK. Read receipts use a composite key. Staff records, candidate tokens and notification reader keys are distinct identity mechanisms and should not be treated as interchangeable user accounts.


## Export snapshots and delivery attempts

An ERP export batch freezes CSV or JSON content, its hash, manifest and row count. Export events retain creation, failure, retry and acknowledgement history. `delivery_jobs` references either an ERP batch or an eligible candidate notification and verified contact, depending on channel. Contacts carry a revision so an address change cannot silently alter an already identified delivery.

Delivery attempts and events retain leases, outcomes, receipts and actions. A send outcome can remain ambiguous; an automatic retry is not proof of exactly-once external delivery. Endpoints, credentials and server-side delivery configuration are deployment concerns. The presence of these tables and GUI forms does not certify connectivity to VCET's ERP or mail server.


## Calibration evidence and monitoring records

Governance labels freeze the response, result, cycle and partition used for calibration, monitoring or test evidence. Revisions identify the preceding label, and independent approvals are retained. Assets store versioned calibration bodies and hashes. Asset events record activation or suspension; monitoring windows reference approved evidence through label links.

Quick-check assignments retain the assessed response, result, assigned person and assessment snapshot. A decision belongs to the assignment and must be made by its assigned person. These records preserve who checked which model result. They do not remove the mandatory human assessment and release workflow or establish model accuracy without the required experimental data.


## Current curriculum formative study assurance and research storage

Curriculum originals, extracted chunks, independent approvals, source gold labels/runs and activation events are versioned. Combined-package gold and activation records bind the exact immutable evidence pool, source run identities and successful package run. Changed gold evidence requires a new passing run and explicit reactivation. Source suspension or invalid activation blocks current machine and selective use while retaining historical evidence.

Selective policies, approval/status events, immutable routing decisions, assigned inspections, checks and overrides preserve each formative decision. Route bodies freeze policy/asset/input/result hashes, the evaluated timestamp, eligibility outcome and deterministic audit selection. An exposed formative inspector is excluded from official blind marking of that answer. Historical replay does not establish present eligibility.

Reviewer-study protocols freeze consent, conditions, case snapshots, allocation and analysis settings. Invitations, consent events, assignments, judgments, feedback and timing events retain their own history. Prior recorded official/formative exposure and an already viewed overlapping case in another protocol cannot be reused as a fresh blind condition. A retention date is recorded instruction, not an automatic deletion task.

Assurance tables seal initial human reviews, append corrections and exact evidence links, and govern independently approved monitoring schedules and runs. Effective-review projections read the applicable correction without overwriting the initial award. Missing, failed or stale monitoring withholds selective eligibility. Research tables separately hold annotated datasets, approvals, frozen queued run configurations and outputs; they do not update official response marks. Queue leases and worker tokens fence stale completion.

## Transactions checks backup and operational limits

Service connections enable foreign keys, use a 30-second busy timeout and request `synchronous=FULL`. Writes use `BEGIN IMMEDIATE`; reads run in a query-only transaction. Initialization selects WAL or rollback-journal `DELETE` mode according to the SQLite-version conditions implemented in `Service.initialize`. Students should inspect the actual journal mode rather than assume every installation uses WAL. Deploy one authoritative database on an appropriate local filesystem and validate expected concurrent workload before adoption.

The `check` command compares schema definitions with packaged templates, runs SQLite integrity and foreign-key checks and verifies the audit hash chain. The backup command uses SQLite's backup API, refuses an existing destination and verifies source and copied database. Restore requires a new destination; upgrade requires a backup path. These operations preserve original BLOBs and database histories. Runtime keys and external configuration require their own controlled recovery arrangements.

Audit triggers prevent ordinary updates/deletes, while hash linking helps detect alteration of retained rows. A person controlling the database file and application environment can bypass local safeguards or replace the entire database. The code explicitly identifies this limit: local checks cannot prove academic correctness or detect whole-database replacement without an external checkpoint. Retain independent backup and audit-head evidence, and use application workflows for corrections rather than manual SQL changes.

Source basis: the thirteen schema files, `service.py`, `academic.py`, `security.py`, `db_integrity.py` and `__main__.py` from the current CertiGrade ZD package. The figures describe that code; they are not evidence of a live VCET deployment.


# Complete database dictionary

This is the full physical schema dictionary: 96 tables and 759 columns, in alphabetical order. Definitions are derived from the thirteen shipped schema files and independently matched to docs/SCHEMA_V14.md. The accompanying SQL is the executable source of every constraint, index and trigger; students should initialize through the application rather than manually transcribing this dictionary.

## Dictionary notation

PK n is the position in the declared primary key; a compound key has more than one numbered member. NN means an explicit NOT NULL declaration. Nullable means the SQL declaration can store null unless a separate check, trigger or application rule restricts it. INTEGER PRIMARY KEY aliases SQLite's rowid: its raw PRAGMA not-null flag is false, but stored identifiers are non-null and inserting null generates an integer. This distinction is shown explicitly. Default none means no explicit SQL DEFAULT clause, not a guaranteed null value. FK names the referenced table.column; actions are NO ACTION unless stated. TEXT columns that contain JSON, hashes, timestamps or enumerations remain TEXT in SQLite; their application semantics are enforced by module validators and the exact checks/triggers in the DDL.

CHECK and uniqueness clauses follow each table. The named-trigger count connects each table to the accompanying complete DDL; this guide does not replace trigger source with a guessed prose rule. No stored generic reports table, separate criteria/rubric table, or student master table is invented.

## 1 academic governed approvals

**Table:** `academic_governed_approvals`. Source: `certigrade/academic_schema.sql`. Columns: 3. Triggers: 3.

| Column | SQL type | Nullability key default and reference |
|---|---|---|
| `plan_id` | INTEGER | Rowid alias; non-null storage; PK 1; Default none; FK academic_governed_plans.id |
| `approved_by` | INTEGER | NN; Default none; FK users.id |
| `approved_at` | TEXT | NN; Default none |

## 2 academic governed plans

**Table:** `academic_governed_plans`. Source: `certigrade/academic_schema.sql`. Columns: 9. Triggers: 3.

| Column | SQL type | Nullability key default and reference |
|---|---|---|
| `id` | INTEGER | Rowid alias; non-null storage; PK 1; Default none |
| `course_id` | INTEGER | NN; Default none; FK courses.id |
| `kind` | TEXT | NN; Default none |
| `title` | TEXT | NN; Default none |
| `version_label` | TEXT | NN; Default none |
| `config` | TEXT | NN; Default none |
| `revision` | INTEGER | NN; Default 1 |
| `author_id` | INTEGER | NN; Default none; FK users.id |
| `created_at` | TEXT | NN; Default none |

**Checks:** `kind IN('outcomes','cumulative')`; `json_valid(config)`; `revision=1`.

**Uniqueness:** `UNIQUE (course_id, kind, title, version_label)`.

## 3 academic plan approvals

**Table:** `academic_plan_approvals`. Source: `certigrade/academic_schema.sql`. Columns: 3. Triggers: 3.

| Column | SQL type | Nullability key default and reference |
|---|---|---|
| `plan_id` | INTEGER | Rowid alias; non-null storage; PK 1; Default none; FK academic_plans.id |
| `approved_by` | INTEGER | NN; Default none; FK users.id |
| `approved_at` | TEXT | NN; Default none |

## 4 academic plans

**Table:** `academic_plans`. Source: `certigrade/academic_schema.sql`. Columns: 9. Triggers: 3.

| Column | SQL type | Nullability key default and reference |
|---|---|---|
| `id` | INTEGER | Rowid alias; non-null storage; PK 1; Default none |
| `course_id` | INTEGER | NN; Default none; FK courses.id |
| `kind` | TEXT | NN; Default none |
| `title` | TEXT | NN; Default none |
| `version_label` | TEXT | NN; Default none |
| `config` | TEXT | NN; Default none |
| `revision` | INTEGER | NN; Default 1 |
| `author_id` | INTEGER | NN; Default none; FK users.id |
| `created_at` | TEXT | NN; Default none |

**Checks:** `kind IN('grading','exam','course','semester')`; `json_valid(config)`; `revision=1`.

**Uniqueness:** `UNIQUE (course_id, kind, title, version_label)`.

## 5 academic question approvals

**Table:** `academic_question_approvals`. Source: `certigrade/academic_schema.sql`. Columns: 3. Triggers: 3.

| Column | SQL type | Nullability key default and reference |
|---|---|---|
| `entry_id` | INTEGER | Rowid alias; non-null storage; PK 1; Default none; FK academic_questions.id |
| `approved_by` | INTEGER | NN; Default none; FK users.id |
| `approved_at` | TEXT | NN; Default none |

## 6 academic questions

**Table:** `academic_questions`. Source: `certigrade/academic_schema.sql`. Columns: 9. Triggers: 3.

| Column | SQL type | Nullability key default and reference |
|---|---|---|
| `id` | INTEGER | Rowid alias; non-null storage; PK 1; Default none |
| `plan_id` | INTEGER | NN; Default none; FK academic_plans.id |
| `candidate_code` | TEXT | NN; Default none |
| `question_id` | TEXT | NN; Default none |
| `status` | TEXT | NN; Default none |
| `reason` | TEXT | NN; Default none |
| `revision` | INTEGER | NN; Default none |
| `author_id` | INTEGER | NN; Default none; FK users.id |
| `created_at` | TEXT | NN; Default none |

**Checks:** `status IN('not_attempted','clear')`; `revision>0`.

**Uniqueness:** `UNIQUE (plan_id, candidate_code, question_id, revision)`.

## 7 academic roster

**Table:** `academic_roster`. Source: `certigrade/academic_schema.sql`. Columns: 8. Triggers: 3.

| Column | SQL type | Nullability key default and reference |
|---|---|---|
| `id` | INTEGER | Rowid alias; non-null storage; PK 1; Default none |
| `plan_id` | INTEGER | NN; Default none; FK academic_plans.id |
| `candidate_code` | TEXT | NN; Default none |
| `status` | TEXT | NN; Default none |
| `reason` | TEXT | NN; Default none |
| `revision` | INTEGER | NN; Default none |
| `author_id` | INTEGER | NN; Default none; FK users.id |
| `created_at` | TEXT | NN; Default none |

**Checks:** `status IN('present','absent','exempt')`; `revision>0`.

**Uniqueness:** `UNIQUE (plan_id, candidate_code, revision)`.

## 8 academic roster approvals

**Table:** `academic_roster_approvals`. Source: `certigrade/academic_schema.sql`. Columns: 3. Triggers: 3.

| Column | SQL type | Nullability key default and reference |
|---|---|---|
| `roster_id` | INTEGER | Rowid alias; non-null storage; PK 1; Default none; FK academic_roster.id |
| `approved_by` | INTEGER | NN; Default none; FK users.id |
| `approved_at` | TEXT | NN; Default none |

## 9 academic survey approvals

**Table:** `academic_survey_approvals`. Source: `certigrade/academic_schema.sql`. Columns: 3. Triggers: 3.

| Column | SQL type | Nullability key default and reference |
|---|---|---|
| `survey_id` | INTEGER | Rowid alias; non-null storage; PK 1; Default none; FK academic_surveys.id |
| `approved_by` | INTEGER | NN; Default none; FK users.id |
| `approved_at` | TEXT | NN; Default none |

## 10 academic surveys

**Table:** `academic_surveys`. Source: `certigrade/academic_schema.sql`. Columns: 11. Triggers: 3.

| Column | SQL type | Nullability key default and reference |
|---|---|---|
| `id` | INTEGER | Rowid alias; non-null storage; PK 1; Default none |
| `plan_id` | INTEGER | NN; Default none; FK academic_governed_plans.id |
| `outcome_id` | TEXT | NN; Default none |
| `population_count` | INTEGER | NN; Default none |
| `respondent_count` | INTEGER | NN; Default none |
| `attained_count` | INTEGER | NN; Default none |
| `reason` | TEXT | NN; Default none |
| `evidence_reference` | TEXT | NN; Default none |
| `revision` | INTEGER | NN; Default none |
| `author_id` | INTEGER | NN; Default none; FK users.id |
| `created_at` | TEXT | NN; Default none |

**Checks:** `typeof(population_count)='integer' AND population_count>=0`; `typeof(respondent_count)='integer' AND respondent_count>=0 AND respondent_count<=population_count`; `typeof(attained_count)='integer' AND attained_count>=0 AND attained_count<=respondent_count`; `revision>0`.

**Uniqueness:** `UNIQUE (plan_id, outcome_id, revision)`.

## 11 appeals

**Table:** `appeals`. Source: `certigrade/schema.sql`. Columns: 8. Triggers: 0.

| Column | SQL type | Nullability key default and reference |
|---|---|---|
| `id` | INTEGER | Rowid alias; non-null storage; PK 1; Default none |
| `response_id` | INTEGER | NN; Default none; FK responses.id |
| `cycle` | INTEGER | NN; Default none |
| `opened_by` | INTEGER | NN; Default none; FK users.id |
| `reason` | TEXT | NN; Default none |
| `status` | TEXT | NN; Default none |
| `created_at` | TEXT | NN; Default none |
| `resolved_at` | TEXT | Nullable; Default none |

**Checks:** `status IN('open','resolved')`.

**Uniqueness:** `UNIQUE (response_id, cycle)`.

## 12 assurance evidence links

**Table:** `assurance_evidence_links`. Source: `certigrade/assurance_schema.sql`. Columns: 12. Triggers: 3.

| Column | SQL type | Nullability key default and reference |
|---|---|---|
| `id` | INTEGER | Rowid alias; non-null storage; PK 1; Default none |
| `response_id` | INTEGER | NN; Default none; FK responses.id |
| `course_id` | INTEGER | NN; Default none; FK courses.id |
| `cycle` | INTEGER | NN; Default none |
| `criterion_id` | TEXT | NN; Default none |
| `version` | INTEGER | NN; Default none |
| `prior_link_id` | INTEGER | Nullable; Default none; FK assurance_evidence_links.id |
| `body` | TEXT | NN; Default none |
| `reason_code` | TEXT | NN; Default none |
| `reason` | TEXT | NN; Default none |
| `actor_id` | INTEGER | NN; Default none; FK users.id |
| `created_at` | TEXT | NN; Default none |

**Checks:** `cycle>=0`; `version>0`; `json_valid(body)`; `reason_code IN('manual_assessment','arithmetic','rubric_application','misread_response','alternative_valid','missing_evidence','mislinked_evidence','span_boundary','contradiction')`.

**Uniqueness:** `UNIQUE (response_id, cycle, criterion_id, actor_id, version)`.

## 13 assurance monitor runs

**Table:** `assurance_monitor_runs`. Source: `certigrade/assurance_schema.sql`. Columns: 8. Triggers: 3.

| Column | SQL type | Nullability key default and reference |
|---|---|---|
| `id` | INTEGER | Rowid alias; non-null storage; PK 1; Default none |
| `schedule_id` | INTEGER | NN; Default none; FK assurance_monitor_schedules.id |
| `course_id` | INTEGER | NN; Default none; FK courses.id |
| `due_slot` | INTEGER | NN; Default none |
| `status` | TEXT | NN; Default none |
| `window_id` | INTEGER | Nullable; Default none; FK governance_windows.id |
| `body` | TEXT | NN; Default none |
| `created_at` | TEXT | NN; Default none |

**Checks:** `due_slot>0`; `status IN('completed','invalid','no_labels','blocked','failed')`; `json_valid(body)`.

**Uniqueness:** `UNIQUE (schedule_id, due_slot)`.

## 14 assurance monitor schedules

**Table:** `assurance_monitor_schedules`. Source: `certigrade/assurance_schema.sql`. Columns: 7. Triggers: 3.

| Column | SQL type | Nullability key default and reference |
|---|---|---|
| `id` | INTEGER | Rowid alias; non-null storage; PK 1; Default none |
| `asset_id` | INTEGER | NN; Default none; FK governance_assets.id |
| `course_id` | INTEGER | NN; Default none; FK courses.id |
| `interval_minutes` | INTEGER | NN; Default none |
| `author_id` | INTEGER | NN; Default none; FK users.id |
| `reason` | TEXT | NN; Default none |
| `created_at` | TEXT | NN; Default none |

**Checks:** `interval_minutes BETWEEN 5 AND 43200`.

## 15 assurance review corrections

**Table:** `assurance_review_corrections`. Source: `certigrade/assurance_schema.sql`. Columns: 15. Triggers: 3.

| Column | SQL type | Nullability key default and reference |
|---|---|---|
| `id` | INTEGER | Rowid alias; non-null storage; PK 1; Default none |
| `review_id` | INTEGER | NN; Default none; FK reviews.id |
| `response_id` | INTEGER | NN; Default none; FK responses.id |
| `course_id` | INTEGER | NN; Default none; FK courses.id |
| `cycle` | INTEGER | NN; Default none |
| `version` | INTEGER | NN; Default none |
| `prior_correction_id` | INTEGER | Nullable; Default none; FK assurance_review_corrections.id |
| `mark` | REAL | NN; Default none |
| `criterion_marks` | TEXT | NN; Default none |
| `reason_code` | TEXT | NN; Default none |
| `reason` | TEXT | NN; Default none |
| `feedback` | TEXT | NN; Default none |
| `actor_id` | INTEGER | NN; Default none; FK users.id |
| `created_at` | TEXT | NN; Default none |
| `payload_sha256` | TEXT | NN; Default none |

**Checks:** `cycle>=0`; `version>0`; `mark>=0`; `json_valid(criterion_marks)`; `reason_code IN('manual_assessment','arithmetic','rubric_application','misread_response','alternative_valid','missing_evidence','mislinked_evidence','span_boundary','contradiction')`.

**Uniqueness:** `UNIQUE (review_id, version)`.

## 16 assurance review seals

**Table:** `assurance_review_seals`. Source: `certigrade/assurance_schema.sql`. Columns: 4. Triggers: 2.

| Column | SQL type | Nullability key default and reference |
|---|---|---|
| `review_id` | INTEGER | Rowid alias; non-null storage; PK 1; Default none; FK reviews.id |
| `initial_action` | TEXT | NN; Default 'independent_review' |
| `reason_code` | TEXT | NN; Default none |
| `created_at` | TEXT | NN; Default none |

**Checks:** `initial_action='independent_review'`; `reason_code IN('manual_assessment','arithmetic','rubric_application','misread_response','alternative_valid','missing_evidence','mislinked_evidence','span_boundary','contradiction')`.

## 17 assurance schedule approvals

**Table:** `assurance_schedule_approvals`. Source: `certigrade/assurance_schema.sql`. Columns: 3. Triggers: 3.

| Column | SQL type | Nullability key default and reference |
|---|---|---|
| `schedule_id` | INTEGER | Rowid alias; non-null storage; PK 1; Default none; FK assurance_monitor_schedules.id |
| `approved_by` | INTEGER | NN; Default none; FK users.id |
| `approved_at` | TEXT | NN; Default none |

## 18 assurance schedule disables

**Table:** `assurance_schedule_disables`. Source: `certigrade/assurance_schema.sql`. Columns: 4. Triggers: 2.

| Column | SQL type | Nullability key default and reference |
|---|---|---|
| `schedule_id` | INTEGER | Rowid alias; non-null storage; PK 1; Default none; FK assurance_monitor_schedules.id |
| `actor_id` | INTEGER | NN; Default none; FK users.id |
| `reason` | TEXT | NN; Default none |
| `created_at` | TEXT | NN; Default none |

## 19 audit

**Table:** `audit`. Source: `certigrade/schema.sql`. Columns: 9. Triggers: 2.

| Column | SQL type | Nullability key default and reference |
|---|---|---|
| `seq` | INTEGER | Rowid alias; non-null storage; PK 1; Default none |
| `timestamp` | TEXT | NN; Default none |
| `actor_id` | INTEGER | Nullable; Default none; FK users.id |
| `action` | TEXT | NN; Default none |
| `entity` | TEXT | NN; Default none |
| `course_id` | INTEGER | Nullable; Default none; FK courses.id |
| `payload` | TEXT | NN; Default none |
| `prev_hash` | TEXT | NN; Default none |
| `event_hash` | TEXT | NN; Default none |

## 20 candidate requests

**Table:** `candidate_requests`. Source: `certigrade/integrations_schema.sql`. Columns: 16. Triggers: 4.

| Column | SQL type | Nullability key default and reference |
|---|---|---|
| `id` | INTEGER | Rowid alias; non-null storage; PK 1; Default none |
| `course_id` | INTEGER | NN; Default none; FK courses.id |
| `candidate_code` | TEXT | NN; Default none |
| `response_id` | INTEGER | NN; Default none; FK responses.id |
| `cycle` | INTEGER | NN; Default none |
| `source_released_at` | TEXT | NN; Default none |
| `reason` | TEXT | NN; Default none |
| `token_id` | INTEGER | NN; Default none; FK candidate_tokens.id |
| `idempotency_key` | TEXT | NN; Default none |
| `request_hash` | TEXT | NN; Default none |
| `status` | TEXT | NN; Default 'pending' |
| `decision_reason` | TEXT | Nullable; Default none |
| `decided_by` | INTEGER | Nullable; Default none; FK users.id |
| `decided_at` | TEXT | Nullable; Default none |
| `appeal_id` | INTEGER | Nullable; Default none; FK appeals.id |
| `created_at` | TEXT | NN; Default none |

**Checks:** `status IN('pending','accepted','rejected')`.

**Uniqueness:** `UNIQUE (response_id, cycle)`; `UNIQUE (course_id, candidate_code, idempotency_key)`.

## 21 candidate tokens

**Table:** `candidate_tokens`. Source: `certigrade/integrations_schema.sql`. Columns: 10. Triggers: 3.

| Column | SQL type | Nullability key default and reference |
|---|---|---|
| `id` | INTEGER | Rowid alias; non-null storage; PK 1; Default none |
| `course_id` | INTEGER | NN; Default none; FK courses.id |
| `candidate_code` | TEXT | NN; Default none |
| `token_hash` | TEXT | NN; Default none |
| `issued_by` | INTEGER | NN; Default none; FK users.id |
| `created_at` | TEXT | NN; Default none |
| `expires_at` | REAL | NN; Default none |
| `revoked_at` | TEXT | Nullable; Default none |
| `revoked_by` | INTEGER | Nullable; Default none; FK users.id |
| `revoke_reason` | TEXT | Nullable; Default none |

**Uniqueness:** `UNIQUE (token_hash)`.

## 22 course members

**Table:** `course_members`. Source: `certigrade/schema.sql`. Columns: 2. Triggers: 0.

| Column | SQL type | Nullability key default and reference |
|---|---|---|
| `course_id` | INTEGER | NN; PK 1; Default none; FK courses.id |
| `user_id` | INTEGER | NN; PK 2; Default none; FK users.id |

**Uniqueness:** `UNIQUE (course_id, user_id)`.

## 23 courses

**Table:** `courses`. Source: `certigrade/schema.sql`. Columns: 4. Triggers: 0.

| Column | SQL type | Nullability key default and reference |
|---|---|---|
| `id` | INTEGER | Rowid alias; non-null storage; PK 1; Default none |
| `code` | TEXT | NN; Default none |
| `title` | TEXT | NN; Default none |
| `created_at` | TEXT | NN; Default none |

**Uniqueness:** `UNIQUE (code)`.

## 24 curriculum chunks

**Table:** `curriculum_chunks`. Source: `certigrade/curriculum_schema.sql`. Columns: 10. Triggers: 3.

| Column | SQL type | Nullability key default and reference |
|---|---|---|
| `id` | INTEGER | Rowid alias; non-null storage; PK 1; Default none |
| `source_id` | INTEGER | NN; Default none; FK curriculum_sources.id |
| `chunk_key` | TEXT | NN; Default none |
| `ordinal` | INTEGER | NN; Default none |
| `anchor` | TEXT | NN; Default none |
| `start_offset` | INTEGER | NN; Default none |
| `end_offset` | INTEGER | NN; Default none |
| `text` | TEXT | NN; Default none |
| `text_sha256` | TEXT | NN; Default none |
| `tags_json` | TEXT | NN; Default none |

**Checks:** `ordinal>0`; `start_offset>=0`; `end_offset>start_offset`; `length(text) BETWEEN 1 AND 4000`; `length(text_sha256)=64`; `json_valid(tags_json)`.

**Uniqueness:** `UNIQUE (source_id, ordinal)`; `UNIQUE (source_id, chunk_key)`.

## 25 curriculum gold approvals

**Table:** `curriculum_gold_approvals`. Source: `certigrade/curriculum_schema.sql`. Columns: 4. Triggers: 3.

| Column | SQL type | Nullability key default and reference |
|---|---|---|
| `gold_id` | INTEGER | Rowid alias; non-null storage; PK 1; Default none; FK curriculum_gold_sets.id |
| `approved_by` | INTEGER | NN; Default none; FK users.id |
| `reason` | TEXT | NN; Default none |
| `approved_at` | TEXT | NN; Default none |

## 26 curriculum gold runs

**Table:** `curriculum_gold_runs`. Source: `certigrade/curriculum_schema.sql`. Columns: 8. Triggers: 2.

| Column | SQL type | Nullability key default and reference |
|---|---|---|
| `id` | INTEGER | Rowid alias; non-null storage; PK 1; Default none |
| `gold_id` | INTEGER | NN; Default none; FK curriculum_gold_sets.id |
| `source_id` | INTEGER | NN; Default none; FK curriculum_sources.id |
| `result_json` | TEXT | NN; Default none |
| `result_sha256` | TEXT | NN; Default none |
| `passed` | INTEGER | NN; Default none |
| `actor_id` | INTEGER | NN; Default none; FK users.id |
| `created_at` | TEXT | NN; Default none |

**Checks:** `json_valid(result_json)`; `length(result_sha256)=64`; `passed IN(0,1)`.

## 27 curriculum gold sets

**Table:** `curriculum_gold_sets`. Source: `certigrade/curriculum_schema.sql`. Columns: 8. Triggers: 2.

| Column | SQL type | Nullability key default and reference |
|---|---|---|
| `id` | INTEGER | Rowid alias; non-null storage; PK 1; Default none |
| `source_id` | INTEGER | NN; Default none; FK curriculum_sources.id |
| `version_label` | TEXT | NN; Default none |
| `config_json` | TEXT | NN; Default none |
| `config_sha256` | TEXT | NN; Default none |
| `source_sha256` | TEXT | NN; Default none |
| `author_id` | INTEGER | NN; Default none; FK users.id |
| `created_at` | TEXT | NN; Default none |

**Checks:** `json_valid(config_json)`; `length(config_sha256)=64`.

**Uniqueness:** `UNIQUE (source_id, version_label)`.

## 28 curriculum package activations

**Table:** `curriculum_package_activations`. Source: `certigrade/curriculum_schema.sql`. Columns: 9. Triggers: 4.

| Column | SQL type | Nullability key default and reference |
|---|---|---|
| `id` | INTEGER | Rowid alias; non-null storage; PK 1; Default none |
| `course_id` | INTEGER | NN; Default none; FK courses.id |
| `assessment_key` | TEXT | NN; Default none |
| `package_id` | INTEGER | NN; Default none; FK packages.id |
| `gold_run_id` | INTEGER | Nullable; Default none; FK curriculum_package_gold_runs.id |
| `status` | TEXT | NN; Default none |
| `reason` | TEXT | NN; Default none |
| `actor_id` | INTEGER | NN; Default none; FK users.id |
| `created_at` | TEXT | NN; Default none |

**Checks:** `status IN('active','retired')`.

## 29 curriculum package gold approvals

**Table:** `curriculum_package_gold_approvals`. Source: `certigrade/curriculum_schema.sql`. Columns: 4. Triggers: 3.

| Column | SQL type | Nullability key default and reference |
|---|---|---|
| `gold_id` | INTEGER | Rowid alias; non-null storage; PK 1; Default none; FK curriculum_package_gold_sets.id |
| `approved_by` | INTEGER | NN; Default none; FK users.id |
| `reason` | TEXT | NN; Default none |
| `approved_at` | TEXT | NN; Default none |

## 30 curriculum package gold runs

**Table:** `curriculum_package_gold_runs`. Source: `certigrade/curriculum_schema.sql`. Columns: 8. Triggers: 2.

| Column | SQL type | Nullability key default and reference |
|---|---|---|
| `id` | INTEGER | Rowid alias; non-null storage; PK 1; Default none |
| `gold_id` | INTEGER | NN; Default none; FK curriculum_package_gold_sets.id |
| `package_id` | INTEGER | NN; Default none; FK packages.id |
| `result_json` | TEXT | NN; Default none |
| `result_sha256` | TEXT | NN; Default none |
| `passed` | INTEGER | NN; Default none |
| `actor_id` | INTEGER | NN; Default none; FK users.id |
| `created_at` | TEXT | NN; Default none |

**Checks:** `json_valid(result_json)`; `length(result_sha256)=64`; `passed IN(0,1)`.

## 31 curriculum package gold sets

**Table:** `curriculum_package_gold_sets`. Source: `certigrade/curriculum_schema.sql`. Columns: 8. Triggers: 2.

| Column | SQL type | Nullability key default and reference |
|---|---|---|
| `id` | INTEGER | Rowid alias; non-null storage; PK 1; Default none |
| `package_id` | INTEGER | NN; Default none; FK packages.id |
| `version_label` | TEXT | NN; Default none |
| `config_json` | TEXT | NN; Default none |
| `config_sha256` | TEXT | NN; Default none |
| `package_sha256` | TEXT | NN; Default none |
| `author_id` | INTEGER | NN; Default none; FK users.id |
| `created_at` | TEXT | NN; Default none |

**Checks:** `json_valid(config_json)`; `length(config_sha256)=64`; `length(package_sha256)=64`.

**Uniqueness:** `UNIQUE (package_id, version_label)`.

## 32 curriculum source approvals

**Table:** `curriculum_source_approvals`. Source: `certigrade/curriculum_schema.sql`. Columns: 4. Triggers: 3.

| Column | SQL type | Nullability key default and reference |
|---|---|---|
| `source_id` | INTEGER | Rowid alias; non-null storage; PK 1; Default none; FK curriculum_sources.id |
| `approved_by` | INTEGER | NN; Default none; FK users.id |
| `reason` | TEXT | NN; Default none |
| `approved_at` | TEXT | NN; Default none |

## 33 curriculum source events

**Table:** `curriculum_source_events`. Source: `certigrade/curriculum_schema.sql`. Columns: 7. Triggers: 3.

| Column | SQL type | Nullability key default and reference |
|---|---|---|
| `id` | INTEGER | Rowid alias; non-null storage; PK 1; Default none |
| `source_id` | INTEGER | NN; Default none; FK curriculum_sources.id |
| `action` | TEXT | NN; Default none |
| `gold_run_id` | INTEGER | Nullable; Default none; FK curriculum_gold_runs.id |
| `reason` | TEXT | NN; Default none |
| `actor_id` | INTEGER | NN; Default none; FK users.id |
| `created_at` | TEXT | NN; Default none |

**Checks:** `action IN('active','suspended','retired')`; `action!='active' OR gold_run_id IS NOT NULL`.

## 34 curriculum sources

**Table:** `curriculum_sources`. Source: `certigrade/curriculum_schema.sql`. Columns: 18. Triggers: 2.

| Column | SQL type | Nullability key default and reference |
|---|---|---|
| `id` | INTEGER | Rowid alias; non-null storage; PK 1; Default none |
| `course_id` | INTEGER | NN; Default none; FK courses.id |
| `source_key` | TEXT | NN; Default none |
| `title` | TEXT | NN; Default none |
| `version_label` | TEXT | NN; Default none |
| `filename` | TEXT | NN; Default none |
| `format` | TEXT | NN; Default none |
| `original` | BLOB | NN; Default none |
| `original_sha256` | TEXT | NN; Default none |
| `rights_basis` | TEXT | NN; Default none |
| `rights_reference` | TEXT | NN; Default none |
| `access_class` | TEXT | NN; Default none |
| `effective_from` | TEXT | NN; Default none |
| `effective_until` | TEXT | Nullable; Default none |
| `parser_json` | TEXT | NN; Default none |
| `content_sha256` | TEXT | NN; Default none |
| `author_id` | INTEGER | NN; Default none; FK users.id |
| `created_at` | TEXT | NN; Default none |

**Checks:** `format IN('txt','pdf','docx')`; `length(original) BETWEEN 1 AND 8388608`; `length(original_sha256)=64`; `rights_basis IN('institution_owned','permission','open_license','public_domain')`; `access_class IN('course','faculty_restricted')`; `json_valid(parser_json)`; `length(content_sha256)=64`; `effective_until IS NULL OR effective_until>=effective_from`.

**Uniqueness:** `UNIQUE (course_id, source_key, version_label)`.

## 35 decisions

**Table:** `decisions`. Source: `certigrade/schema.sql`. Columns: 9. Triggers: 3.

| Column | SQL type | Nullability key default and reference |
|---|---|---|
| `id` | INTEGER | Rowid alias; non-null storage; PK 1; Default none |
| `response_id` | INTEGER | NN; Default none; FK responses.id |
| `cycle` | INTEGER | NN; Default none |
| `actor_id` | INTEGER | NN; Default none; FK users.id |
| `mark` | REAL | NN; Default none |
| `reason` | TEXT | NN; Default none |
| `feedback` | TEXT | NN; Default none |
| `kind` | TEXT | NN; Default none |
| `created_at` | TEXT | NN; Default none |

**Checks:** `kind IN('adjudicate','appeal')`.

**Uniqueness:** `UNIQUE (response_id, cycle)`.

## 36 delivery attempts

**Table:** `delivery_attempts`. Source: `certigrade/delivery_schema.sql`. Columns: 8. Triggers: 3.

| Column | SQL type | Nullability key default and reference |
|---|---|---|
| `id` | INTEGER | Rowid alias; non-null storage; PK 1; Default none |
| `job_id` | INTEGER | NN; Default none; FK delivery_jobs.id |
| `attempt` | INTEGER | NN; Default none |
| `lease_token` | TEXT | NN; Default none |
| `started_at` | TEXT | NN; Default none |
| `finished_at` | TEXT | Nullable; Default none |
| `outcome` | TEXT | NN; Default 'sending' |
| `receipt` | TEXT | NN; Default '' |

**Uniqueness:** `UNIQUE (job_id, attempt)`; `UNIQUE (lease_token)`.

## 37 delivery contacts

**Table:** `delivery_contacts`. Source: `certigrade/delivery_schema.sql`. Columns: 9. Triggers: 3.

| Column | SQL type | Nullability key default and reference |
|---|---|---|
| `id` | INTEGER | Rowid alias; non-null storage; PK 1; Default none |
| `course_id` | INTEGER | NN; Default none; FK courses.id |
| `candidate_code` | TEXT | NN; Default none |
| `email` | TEXT | NN; Default none |
| `revision` | INTEGER | NN; Default none |
| `active` | INTEGER | NN; Default none |
| `verified_by` | INTEGER | NN; Default none; FK users.id |
| `verified_at` | TEXT | NN; Default none |
| `reason` | TEXT | NN; Default none |

**Checks:** `revision>0`; `active IN(0,1)`.

**Uniqueness:** `UNIQUE (course_id, candidate_code)`.

## 38 delivery events

**Table:** `delivery_events`. Source: `certigrade/delivery_schema.sql`. Columns: 6. Triggers: 2.

| Column | SQL type | Nullability key default and reference |
|---|---|---|
| `id` | INTEGER | Rowid alias; non-null storage; PK 1; Default none |
| `job_id` | INTEGER | NN; Default none; FK delivery_jobs.id |
| `actor_id` | INTEGER | Nullable; Default none; FK users.id |
| `action` | TEXT | NN; Default none |
| `reason` | TEXT | NN; Default none |
| `created_at` | TEXT | NN; Default none |

## 39 delivery jobs

**Table:** `delivery_jobs`. Source: `certigrade/delivery_schema.sql`. Columns: 21. Triggers: 5.

| Column | SQL type | Nullability key default and reference |
|---|---|---|
| `id` | INTEGER | Rowid alias; non-null storage; PK 1; Default none |
| `course_id` | INTEGER | NN; Default none; FK courses.id |
| `channel` | TEXT | NN; Default none |
| `batch_id` | INTEGER | Nullable; Default none; FK release_export_batches.id |
| `notification_id` | INTEGER | Nullable; Default none; FK integration_notifications.id |
| `contact_id` | INTEGER | Nullable; Default none; FK delivery_contacts.id |
| `contact_revision` | INTEGER | Nullable; Default none |
| `created_by` | INTEGER | NN; Default none; FK users.id |
| `created_at` | TEXT | NN; Default none |
| `idempotency_key` | TEXT | NN; Default none |
| `request_hash` | TEXT | NN; Default none |
| `send_key` | TEXT | NN; Default none |
| `payload_sha256` | TEXT | NN; Default none |
| `status` | TEXT | NN; Default 'queued' |
| `attempts` | INTEGER | NN; Default 0 |
| `lease_token` | TEXT | Nullable; Default none |
| `lease_until` | REAL | Nullable; Default none |
| `receipt` | TEXT | NN; Default '' |
| `last_outcome` | TEXT | NN; Default '' |
| `updated_at` | TEXT | NN; Default none |
| `target_hash` | TEXT | NN; Default '' |

**Checks:** `channel IN('erp','email')`; `status IN('queued','sending','retryable','ambiguous','blocked','sent','cancelled')`; `(channel='erp' AND batch_id IS NOT NULL AND notification_id IS NULL AND contact_id IS NULL AND contact_revision IS NULL) OR
 (channel='email' AND batch_id IS NULL AND notification_id IS NOT NULL AND contact_id IS NOT NULL AND contact_revision IS NOT NULL)`.

**Uniqueness:** `CREATE UNIQUE INDEX delivery_live_notification ON delivery_jobs(channel,notification_id) WHERE status NOT IN('blocked','cancelled')`; `CREATE UNIQUE INDEX delivery_live_batch ON delivery_jobs(channel,batch_id) WHERE status NOT IN('blocked','cancelled')`; `UNIQUE (created_by, idempotency_key)`; `UNIQUE (send_key)`.

## 40 governance asset approvals

**Table:** `governance_asset_approvals`. Source: `certigrade/governance_schema.sql`. Columns: 3. Triggers: 3.

| Column | SQL type | Nullability key default and reference |
|---|---|---|
| `asset_id` | INTEGER | Rowid alias; non-null storage; PK 1; Default none; FK governance_assets.id |
| `approved_by` | INTEGER | NN; Default none; FK users.id |
| `approved_at` | TEXT | NN; Default none |

## 41 governance asset events

**Table:** `governance_asset_events`. Source: `certigrade/governance_schema.sql`. Columns: 6. Triggers: 2.

| Column | SQL type | Nullability key default and reference |
|---|---|---|
| `id` | INTEGER | Rowid alias; non-null storage; PK 1; Default none |
| `asset_id` | INTEGER | NN; Default none; FK governance_assets.id |
| `status` | TEXT | NN; Default none |
| `reason` | TEXT | NN; Default none |
| `actor_id` | INTEGER | NN; Default none; FK users.id |
| `created_at` | TEXT | NN; Default none |

**Checks:** `status IN('active','suspended')`.

## 42 governance assets

**Table:** `governance_assets`. Source: `certigrade/governance_schema.sql`. Columns: 11. Triggers: 2.

| Column | SQL type | Nullability key default and reference |
|---|---|---|
| `id` | INTEGER | Rowid alias; non-null storage; PK 1; Default none |
| `course_id` | INTEGER | NN; Default none; FK courses.id |
| `package_id` | INTEGER | NN; Default none; FK packages.id |
| `title` | TEXT | NN; Default none |
| `version_label` | TEXT | NN; Default none |
| `target` | TEXT | NN; Default none |
| `body` | TEXT | NN; Default none |
| `body_sha256` | TEXT | NN; Default none |
| `author_id` | INTEGER | NN; Default none; FK users.id |
| `reason` | TEXT | NN; Default none |
| `created_at` | TEXT | NN; Default none |

**Checks:** `target IN('analytic_mark','fuzzy_mark')`; `json_valid(body)`.

**Uniqueness:** `UNIQUE (package_id, title, version_label)`.

## 43 governance label approvals

**Table:** `governance_label_approvals`. Source: `certigrade/governance_schema.sql`. Columns: 3. Triggers: 3.

| Column | SQL type | Nullability key default and reference |
|---|---|---|
| `label_id` | INTEGER | Rowid alias; non-null storage; PK 1; Default none; FK governance_labels.id |
| `approved_by` | INTEGER | NN; Default none; FK users.id |
| `approved_at` | TEXT | NN; Default none |

## 44 governance labels

**Table:** `governance_labels`. Source: `certigrade/governance_schema.sql`. Columns: 14. Triggers: 3.

| Column | SQL type | Nullability key default and reference |
|---|---|---|
| `id` | INTEGER | Rowid alias; non-null storage; PK 1; Default none |
| `course_id` | INTEGER | NN; Default none; FK courses.id |
| `package_id` | INTEGER | NN; Default none; FK packages.id |
| `response_id` | INTEGER | NN; Default none; FK responses.id |
| `result_id` | INTEGER | NN; Default none; FK results.id |
| `cycle` | INTEGER | NN; Default none |
| `partition` | TEXT | NN; Default none |
| `snapshot` | TEXT | NN; Default none |
| `snapshot_sha256` | TEXT | NN; Default none |
| `author_id` | INTEGER | NN; Default none; FK users.id |
| `reason` | TEXT | NN; Default none |
| `created_at` | TEXT | NN; Default none |
| `revision` | INTEGER | NN; Default 1 |
| `replaces_label_id` | INTEGER | Nullable; Default none; FK governance_labels.id |

**Checks:** `partition IN('calibration','monitoring','test')`; `json_valid(snapshot)`; `revision>0`.

**Uniqueness:** `UNIQUE (response_id, cycle, revision)`.

## 45 governance quick assignments

**Table:** `governance_quick_assignments`. Source: `certigrade/governance_schema.sql`. Columns: 11. Triggers: 2.

| Column | SQL type | Nullability key default and reference |
|---|---|---|
| `id` | INTEGER | Rowid alias; non-null storage; PK 1; Default none |
| `course_id` | INTEGER | NN; Default none; FK courses.id |
| `asset_id` | INTEGER | NN; Default none; FK governance_assets.id |
| `response_id` | INTEGER | NN; Default none; FK responses.id |
| `result_id` | INTEGER | NN; Default none; FK results.id |
| `cycle` | INTEGER | NN; Default none |
| `assigned_to` | INTEGER | NN; Default none; FK users.id |
| `assigned_by` | INTEGER | NN; Default none; FK users.id |
| `reason` | TEXT | NN; Default none |
| `assessment` | TEXT | NN; Default none |
| `created_at` | TEXT | NN; Default none |

**Checks:** `json_valid(assessment)`.

**Uniqueness:** `UNIQUE (asset_id, response_id, result_id, cycle)`.

## 46 governance quick decisions

**Table:** `governance_quick_decisions`. Source: `certigrade/governance_schema.sql`. Columns: 6. Triggers: 3.

| Column | SQL type | Nullability key default and reference |
|---|---|---|
| `assignment_id` | INTEGER | Rowid alias; non-null storage; PK 1; Default none; FK governance_quick_assignments.id |
| `outcome` | TEXT | NN; Default none |
| `reason` | TEXT | NN; Default none |
| `evidence` | TEXT | NN; Default none |
| `checked_by` | INTEGER | NN; Default none; FK users.id |
| `checked_at` | TEXT | NN; Default none |

**Checks:** `outcome IN('confirm','escalate')`.

## 47 governance window labels

**Table:** `governance_window_labels`. Source: `certigrade/governance_schema.sql`. Columns: 3. Triggers: 2.

| Column | SQL type | Nullability key default and reference |
|---|---|---|
| `window_id` | INTEGER | NN; Default none; FK governance_windows.id |
| `asset_id` | INTEGER | NN; PK 1; Default none; FK governance_assets.id |
| `label_id` | INTEGER | NN; PK 2; Default none; FK governance_labels.id |

**Uniqueness:** `UNIQUE (asset_id, label_id)`.

## 48 governance windows

**Table:** `governance_windows`. Source: `certigrade/governance_schema.sql`. Columns: 7. Triggers: 2.

| Column | SQL type | Nullability key default and reference |
|---|---|---|
| `id` | INTEGER | Rowid alias; non-null storage; PK 1; Default none |
| `asset_id` | INTEGER | NN; Default none; FK governance_assets.id |
| `course_id` | INTEGER | NN; Default none; FK courses.id |
| `body` | TEXT | NN; Default none |
| `body_sha256` | TEXT | NN; Default none |
| `actor_id` | INTEGER | NN; Default none; FK users.id |
| `created_at` | TEXT | NN; Default none |

**Checks:** `json_valid(body)`.

## 49 ingestion documents

**Table:** `ingestion_documents`. Source: `certigrade/ingestion_schema.sql`. Columns: 17. Triggers: 3.

| Column | SQL type | Nullability key default and reference |
|---|---|---|
| `id` | INTEGER | Rowid alias; non-null storage; PK 1; Default none |
| `course_id` | INTEGER | NN; Default none; FK courses.id |
| `package_id` | INTEGER | NN; Default none; FK packages.id |
| `candidate_code` | TEXT | NN; Default none |
| `filename` | TEXT | NN; Default none |
| `mime_type` | TEXT | NN; Default none |
| `kind` | TEXT | NN; Default none |
| `original` | BLOB | NN; Default none |
| `sha256` | TEXT | NN; Default none |
| `page_count` | INTEGER | NN; Default none |
| `uploaded_by` | INTEGER | NN; Default none; FK users.id |
| `idempotency_key` | TEXT | NN; Default none |
| `request_hash` | TEXT | NN; Default none |
| `status` | TEXT | NN; Default 'draft' |
| `revision` | INTEGER | NN; Default 1 |
| `created_at` | TEXT | NN; Default none |
| `updated_at` | TEXT | NN; Default none |

**Checks:** `mime_type IN ('image/png','image/jpeg','application/pdf')`; `kind IN ('text','diagram','mixed')`; `length(original)>0 AND length(original)<=8388608`; `length(sha256)=64`; `page_count BETWEEN 1 AND 10`; `status IN ('draft','verified')`; `revision>0`.

**Uniqueness:** `UNIQUE (uploaded_by, idempotency_key)`.

## 50 ingestion drafts

**Table:** `ingestion_drafts`. Source: `certigrade/ingestion_schema.sql`. Columns: 8. Triggers: 3.

| Column | SQL type | Nullability key default and reference |
|---|---|---|
| `id` | INTEGER | Rowid alias; non-null storage; PK 1; Default none |
| `document_id` | INTEGER | NN; Default none; FK ingestion_documents.id |
| `revision` | INTEGER | NN; Default none |
| `text` | TEXT | NN; Default none |
| `sha256` | TEXT | NN; Default none |
| `source` | TEXT | NN; Default none |
| `actor_id` | INTEGER | NN; Default none; FK users.id |
| `created_at` | TEXT | NN; Default none |

**Checks:** `length(text)<=20000`; `source IN ('manual','ocr')`.

**Uniqueness:** `UNIQUE (document_id, revision)`.

## 51 ingestion ocr runs

**Table:** `ingestion_ocr_runs`. Source: `certigrade/ingestion_schema.sql`. Columns: 13. Triggers: 2.

| Column | SQL type | Nullability key default and reference |
|---|---|---|
| `id` | INTEGER | Rowid alias; non-null storage; PK 1; Default none |
| `document_id` | INTEGER | NN; Default none; FK ingestion_documents.id |
| `document_revision` | INTEGER | NN; Default none |
| `engine` | TEXT | NN; Default none |
| `language` | TEXT | NN; Default none |
| `status` | TEXT | NN; Default none |
| `mean_confidence` | REAL | Nullable; Default none |
| `word_count` | INTEGER | NN; Default none |
| `text_sha256` | TEXT | Nullable; Default none |
| `pages_json` | TEXT | NN; Default none |
| `error` | TEXT | Nullable; Default none |
| `actor_id` | INTEGER | NN; Default none; FK users.id |
| `created_at` | TEXT | NN; Default none |

**Checks:** `status IN ('succeeded','failed')`; `mean_confidence IS NULL OR mean_confidence BETWEEN 0 AND 100`; `word_count>=0`.

## 52 ingestion pages

**Table:** `ingestion_pages`. Source: `certigrade/ingestion_schema.sql`. Columns: 6. Triggers: 3.

| Column | SQL type | Nullability key default and reference |
|---|---|---|
| `document_id` | INTEGER | NN; PK 1; Default none; FK ingestion_documents.id |
| `page_number` | INTEGER | NN; PK 2; Default none |
| `png` | BLOB | NN; Default none |
| `sha256` | TEXT | NN; Default none |
| `width` | INTEGER | NN; Default none |
| `height` | INTEGER | NN; Default none |

**Checks:** `page_number BETWEEN 1 AND 10`; `length(sha256)=64`; `width>0`; `height>0`; `width*height<=16000000`.

**Uniqueness:** `UNIQUE (document_id, page_number)`.

## 53 ingestion verifications

**Table:** `ingestion_verifications`. Source: `certigrade/ingestion_schema.sql`. Columns: 7. Triggers: 3.

| Column | SQL type | Nullability key default and reference |
|---|---|---|
| `document_id` | INTEGER | Rowid alias; non-null storage; PK 1; Default none; FK ingestion_documents.id |
| `response_id` | INTEGER | NN; Default none; FK responses.id |
| `draft_id` | INTEGER | NN; Default none; FK ingestion_drafts.id |
| `verified_by` | INTEGER | NN; Default none; FK users.id |
| `statement` | TEXT | NN; Default none |
| `created_at` | TEXT | NN; Default none |
| `request_hash` | TEXT | NN; Default none |

**Checks:** `length(request_hash)=64`.

**Uniqueness:** `UNIQUE (response_id)`.

## 54 integration notification reads

**Table:** `integration_notification_reads`. Source: `certigrade/integrations_schema.sql`. Columns: 3. Triggers: 2.

| Column | SQL type | Nullability key default and reference |
|---|---|---|
| `notification_id` | INTEGER | NN; PK 1; Default none; FK integration_notifications.id |
| `reader_key` | TEXT | NN; PK 2; Default none |
| `read_at` | TEXT | NN; Default none |

**Uniqueness:** `UNIQUE (notification_id, reader_key)`.

## 55 integration notifications

**Table:** `integration_notifications`. Source: `certigrade/integrations_schema.sql`. Columns: 8. Triggers: 2.

| Column | SQL type | Nullability key default and reference |
|---|---|---|
| `id` | INTEGER | Rowid alias; non-null storage; PK 1; Default none |
| `course_id` | INTEGER | NN; Default none; FK courses.id |
| `candidate_code` | TEXT | Nullable; Default none |
| `audience` | TEXT | NN; Default none |
| `kind` | TEXT | NN; Default none |
| `entity_id` | INTEGER | NN; Default none |
| `message` | TEXT | NN; Default none |
| `created_at` | TEXT | NN; Default none |

**Checks:** `audience IN('staff','candidate')`; `(audience='candidate' AND candidate_code IS NOT NULL) OR audience='staff'`.

## 56 jobs

**Table:** `jobs`. Source: `certigrade/schema.sql`. Columns: 10. Triggers: 0.

| Column | SQL type | Nullability key default and reference |
|---|---|---|
| `id` | INTEGER | Rowid alias; non-null storage; PK 1; Default none |
| `response_id` | INTEGER | NN; Default none; FK responses.id |
| `attempt` | INTEGER | NN; Default none |
| `status` | TEXT | NN; Default none |
| `lease_token` | TEXT | Nullable; Default none |
| `lease_until` | REAL | Nullable; Default none |
| `created_at` | TEXT | NN; Default none |
| `started_at` | TEXT | Nullable; Default none |
| `finished_at` | TEXT | Nullable; Default none |
| `error` | TEXT | Nullable; Default none |

**Checks:** `status IN('queued','running','done','failed','recovered','cancelled')`.

**Uniqueness:** `CREATE UNIQUE INDEX one_live_job ON jobs(response_id) WHERE status IN('queued','running')`; `UNIQUE (response_id, attempt)`.

## 57 login limits

**Table:** `login_limits`. Source: `certigrade/schema.sql`. Columns: 3. Triggers: 0.

| Column | SQL type | Nullability key default and reference |
|---|---|---|
| `username_hash` | TEXT | Nullable; PK 1; Default none |
| `failures` | INTEGER | NN; Default none |
| `locked_until` | REAL | NN; Default none |

**Uniqueness:** `UNIQUE (username_hash)`.

## 58 metadata

**Table:** `metadata`. Source: `certigrade/schema.sql`. Columns: 2. Triggers: 0.

| Column | SQL type | Nullability key default and reference |
|---|---|---|
| `key` | TEXT | Nullable; PK 1; Default none |
| `value` | TEXT | NN; Default none |

**Uniqueness:** `UNIQUE (key)`.

## 59 mfa credentials

**Table:** `mfa_credentials`. Source: `certigrade/security_schema.sql`. Columns: 8. Triggers: 0.

| Column | SQL type | Nullability key default and reference |
|---|---|---|
| `user_id` | INTEGER | Rowid alias; non-null storage; PK 1; Default none; FK users.id |
| `secret_ciphertext` | TEXT | NN; Default none |
| `enabled` | INTEGER | NN; Default 0 |
| `expires_at` | REAL | NN; Default none |
| `last_step` | INTEGER | NN; Default -1 |
| `failures` | INTEGER | NN; Default 0 |
| `locked_until` | REAL | NN; Default 0 |
| `created_at` | TEXT | NN; Default none |

**Checks:** `enabled IN(0,1)`.

## 60 package review events

**Table:** `package_review_events`. Source: `certigrade/schema.sql`. Columns: 6. Triggers: 3.

| Column | SQL type | Nullability key default and reference |
|---|---|---|
| `id` | INTEGER | Rowid alias; non-null storage; PK 1; Default none |
| `package_id` | INTEGER | NN; Default none; FK packages.id |
| `actor_id` | INTEGER | NN; Default none; FK users.id |
| `outcome` | TEXT | NN; Default none |
| `reason` | TEXT | NN; Default none |
| `created_at` | TEXT | NN; Default none |

**Checks:** `outcome IN('approved','rejected')`.

**Uniqueness:** `UNIQUE (package_id)`.

## 61 packages

**Table:** `packages`. Source: `certigrade/schema.sql`. Columns: 10. Triggers: 3.

| Column | SQL type | Nullability key default and reference |
|---|---|---|
| `id` | INTEGER | Rowid alias; non-null storage; PK 1; Default none |
| `course_id` | INTEGER | NN; Default none; FK courses.id |
| `title` | TEXT | NN; Default none |
| `version_label` | TEXT | NN; Default none |
| `data` | TEXT | NN; Default none |
| `status` | TEXT | NN; Default none |
| `author_id` | INTEGER | NN; Default none; FK users.id |
| `approved_by` | INTEGER | Nullable; Default none; FK users.id |
| `created_at` | TEXT | NN; Default none |
| `approved_at` | TEXT | Nullable; Default none |

**Checks:** `status IN('draft','approved','archived')`.

**Uniqueness:** `UNIQUE (course_id, title, version_label)`.

## 62 policies

**Table:** `policies`. Source: `certigrade/schema.sql`. Columns: 5. Triggers: 0.

| Column | SQL type | Nullability key default and reference |
|---|---|---|
| `course_id` | INTEGER | Rowid alias; non-null storage; PK 1; Default none; FK courses.id |
| `paused` | INTEGER | NN; Default 0 |
| `reason` | TEXT | NN; Default none |
| `updated_by` | INTEGER | NN; Default none; FK users.id |
| `updated_at` | TEXT | NN; Default none |

**Checks:** `paused IN(0,1)`.

## 63 release export batches

**Table:** `release_export_batches`. Source: `certigrade/integrations_schema.sql`. Columns: 14. Triggers: 3.

| Column | SQL type | Nullability key default and reference |
|---|---|---|
| `id` | INTEGER | Rowid alias; non-null storage; PK 1; Default none |
| `course_id` | INTEGER | NN; Default none; FK courses.id |
| `package_id` | INTEGER | Nullable; Default none; FK packages.id |
| `format` | TEXT | NN; Default none |
| `destination` | TEXT | NN; Default none |
| `content` | TEXT | NN; Default none |
| `content_sha256` | TEXT | NN; Default none |
| `manifest` | TEXT | NN; Default none |
| `row_count` | INTEGER | NN; Default none |
| `created_by` | INTEGER | NN; Default none; FK users.id |
| `created_at` | TEXT | NN; Default none |
| `idempotency_key` | TEXT | NN; Default none |
| `request_hash` | TEXT | NN; Default none |
| `status` | TEXT | NN; Default 'pending' |

**Checks:** `format IN('csv','json')`; `row_count>0`; `status IN('pending','failed','acknowledged')`.

**Uniqueness:** `UNIQUE (created_by, idempotency_key)`.

## 64 release export events

**Table:** `release_export_events`. Source: `certigrade/integrations_schema.sql`. Columns: 9. Triggers: 2.

| Column | SQL type | Nullability key default and reference |
|---|---|---|
| `id` | INTEGER | Rowid alias; non-null storage; PK 1; Default none |
| `batch_id` | INTEGER | NN; Default none; FK release_export_batches.id |
| `actor_id` | INTEGER | NN; Default none; FK users.id |
| `action` | TEXT | NN; Default none |
| `reason` | TEXT | NN; Default none |
| `receipt` | TEXT | NN; Default '' |
| `idempotency_key` | TEXT | NN; Default none |
| `request_hash` | TEXT | NN; Default none |
| `created_at` | TEXT | NN; Default none |

**Checks:** `action IN('created','failed','retry','acknowledged')`.

**Uniqueness:** `UNIQUE (batch_id, idempotency_key)`.

## 65 replay export permissions

**Table:** `replay_export_permissions`. Source: `certigrade/study_schema.sql`. Columns: 12. Triggers: 3.

| Column | SQL type | Nullability key default and reference |
|---|---|---|
| `id` | INTEGER | Rowid alias; non-null storage; PK 1; Default none |
| `package_id` | INTEGER | NN; Default none; FK packages.id |
| `grantee_id` | INTEGER | NN; Default none; FK users.id |
| `package_sha256` | TEXT | NN; Default none |
| `purpose` | TEXT | NN; Default none |
| `rights_reference` | TEXT | NN; Default none |
| `expires_at` | TEXT | NN; Default none |
| `requested_by` | INTEGER | NN; Default none; FK users.id |
| `requested_at` | TEXT | NN; Default none |
| `approved_by` | INTEGER | Nullable; Default none; FK users.id |
| `approved_at` | TEXT | Nullable; Default none |
| `revoked_at` | TEXT | Nullable; Default none |

**Checks:** `approved_by IS NULL OR (approved_by!=requested_by AND approved_by!=grantee_id)`.

## 66 research dataset approvals

**Table:** `research_dataset_approvals`. Source: `certigrade/research_schema.sql`. Columns: 4. Triggers: 3.

| Column | SQL type | Nullability key default and reference |
|---|---|---|
| `dataset_id` | INTEGER | Rowid alias; non-null storage; PK 1; Default none; FK research_datasets.id |
| `approved_by` | INTEGER | NN; Default none; FK users.id |
| `reason` | TEXT | NN; Default none |
| `approved_at` | TEXT | NN; Default none |

## 67 research datasets

**Table:** `research_datasets`. Source: `certigrade/research_schema.sql`. Columns: 9. Triggers: 2.

| Column | SQL type | Nullability key default and reference |
|---|---|---|
| `id` | INTEGER | Rowid alias; non-null storage; PK 1; Default none |
| `course_id` | INTEGER | NN; Default none; FK courses.id |
| `title` | TEXT | NN; Default none |
| `source_reference` | TEXT | NN; Default none |
| `ethics_reference` | TEXT | NN; Default none |
| `body` | TEXT | NN; Default none |
| `body_sha256` | TEXT | NN; Default none |
| `author_id` | INTEGER | NN; Default none; FK users.id |
| `created_at` | TEXT | NN; Default none |

## 68 research run attempts

**Table:** `research_run_attempts`. Source: `certigrade/research_schema.sql`. Columns: 9. Triggers: 2.

| Column | SQL type | Nullability key default and reference |
|---|---|---|
| `id` | INTEGER | Rowid alias; non-null storage; PK 1; Default none |
| `run_id` | INTEGER | NN; Default none; FK research_runs.id |
| `attempt` | INTEGER | NN; Default none |
| `outcome` | TEXT | NN; Default none |
| `body` | TEXT | Nullable; Default none |
| `body_sha256` | TEXT | Nullable; Default none |
| `error` | TEXT | Nullable; Default none |
| `started_at` | TEXT | NN; Default none |
| `finished_at` | TEXT | NN; Default none |

**Checks:** `outcome IN('done','failed','recovered')`.

**Uniqueness:** `UNIQUE (run_id, attempt)`.

## 69 research runs

**Table:** `research_runs`. Source: `certigrade/research_schema.sql`. Columns: 14. Triggers: 2.

| Column | SQL type | Nullability key default and reference |
|---|---|---|
| `id` | INTEGER | Rowid alias; non-null storage; PK 1; Default none |
| `dataset_id` | INTEGER | NN; Default none; FK research_datasets.id |
| `course_id` | INTEGER | NN; Default none; FK courses.id |
| `config` | TEXT | NN; Default none |
| `config_sha256` | TEXT | NN; Default none |
| `requested_by` | INTEGER | NN; Default none; FK users.id |
| `idempotency_key` | TEXT | NN; Default none |
| `request_sha256` | TEXT | NN; Default none |
| `status` | TEXT | NN; Default none |
| `lease_token` | TEXT | Nullable; Default none |
| `lease_until` | REAL | Nullable; Default none |
| `attempt` | INTEGER | NN; Default 0 |
| `created_at` | TEXT | NN; Default none |
| `updated_at` | TEXT | NN; Default none |

**Checks:** `status IN('queued','running','done','failed','cancelled')`.

**Uniqueness:** `UNIQUE (requested_by, idempotency_key)`.

## 70 response replacements

**Table:** `response_replacements`. Source: `certigrade/schema.sql`. Columns: 5. Triggers: 3.

| Column | SQL type | Nullability key default and reference |
|---|---|---|
| `original_id` | INTEGER | Rowid alias; non-null storage; PK 1; Default none; FK responses.id |
| `replacement_id` | INTEGER | NN; Default none; FK responses.id |
| `reason` | TEXT | NN; Default none |
| `actor_id` | INTEGER | NN; Default none; FK users.id |
| `created_at` | TEXT | NN; Default none |

**Checks:** `original_id!=replacement_id`.

**Uniqueness:** `UNIQUE (replacement_id)`.

## 71 responses

**Table:** `responses`. Source: `certigrade/schema.sql`. Columns: 19. Triggers: 4.

| Column | SQL type | Nullability key default and reference |
|---|---|---|
| `id` | INTEGER | Rowid alias; non-null storage; PK 1; Default none |
| `package_id` | INTEGER | NN; Default none; FK packages.id |
| `course_id` | INTEGER | NN; Default none; FK courses.id |
| `candidate_code` | TEXT | NN; Default none |
| `answer` | TEXT | NN; Default none |
| `answer_hash` | TEXT | NN; Default none |
| `source_type` | TEXT | NN; Default none |
| `transcription_confirmed` | INTEGER | NN; Default none |
| `submitted_by` | INTEGER | NN; Default none; FK users.id |
| `idempotency_key` | TEXT | NN; Default none |
| `request_hash` | TEXT | NN; Default none |
| `status` | TEXT | NN; Default none |
| `final_mark` | REAL | Nullable; Default none |
| `feedback` | TEXT | NN; Default '' |
| `revision` | INTEGER | NN; Default 1 |
| `cycle` | INTEGER | NN; Default 0 |
| `created_at` | TEXT | NN; Default none |
| `updated_at` | TEXT | NN; Default none |
| `released_at` | TEXT | Nullable; Default none |

**Checks:** `status IN('submitted','queued','running','awaiting_review','failed','reviewed','adjudicated','released','appeal_open','withdrawn')`.

**Uniqueness:** `CREATE UNIQUE INDEX one_current_candidate ON responses(package_id,candidate_code) WHERE status!='withdrawn'`; `UNIQUE (submitted_by, idempotency_key)`.

## 72 results

**Table:** `results`. Source: `certigrade/schema.sql`. Columns: 6. Triggers: 3.

| Column | SQL type | Nullability key default and reference |
|---|---|---|
| `id` | INTEGER | Rowid alias; non-null storage; PK 1; Default none |
| `response_id` | INTEGER | NN; Default none; FK responses.id |
| `job_id` | INTEGER | NN; Default none; FK jobs.id |
| `result_json` | TEXT | Nullable; Default none |
| `error` | TEXT | Nullable; Default none |
| `created_at` | TEXT | NN; Default none |

**Checks:** `result_json IS NOT NULL OR error IS NOT NULL`.

**Uniqueness:** `UNIQUE (job_id)`.

## 73 reviews

**Table:** `reviews`. Source: `certigrade/schema.sql`. Columns: 9. Triggers: 3.

| Column | SQL type | Nullability key default and reference |
|---|---|---|
| `id` | INTEGER | Rowid alias; non-null storage; PK 1; Default none |
| `response_id` | INTEGER | NN; Default none; FK responses.id |
| `cycle` | INTEGER | NN; Default none |
| `reviewer_id` | INTEGER | NN; Default none; FK users.id |
| `mark` | REAL | NN; Default none |
| `reason` | TEXT | NN; Default none |
| `criterion_marks` | TEXT | NN; Default none |
| `feedback` | TEXT | NN; Default none |
| `created_at` | TEXT | NN; Default none |

**Uniqueness:** `UNIQUE (response_id, cycle, reviewer_id)`.

## 74 selective assignments

**Table:** `selective_assignments`. Source: `certigrade/selective_schema.sql`. Columns: 7. Triggers: 3.

| Column | SQL type | Nullability key default and reference |
|---|---|---|
| `id` | INTEGER | Rowid alias; non-null storage; PK 1; Default none |
| `route_id` | INTEGER | NN; Default none; FK selective_routes.id |
| `version` | INTEGER | NN; Default none |
| `assigned_to` | INTEGER | NN; Default none; FK users.id |
| `assigned_by` | INTEGER | NN; Default none; FK users.id |
| `reason` | TEXT | NN; Default none |
| `created_at` | TEXT | NN; Default none |

**Checks:** `version>0`.

**Uniqueness:** `UNIQUE (route_id, version)`.

## 75 selective checks

**Table:** `selective_checks`. Source: `certigrade/selective_schema.sql`. Columns: 12. Triggers: 3.

| Column | SQL type | Nullability key default and reference |
|---|---|---|
| `route_id` | INTEGER | Rowid alias; non-null storage; PK 1; Default none; FK selective_routes.id |
| `assignment_id` | INTEGER | NN; Default none; FK selective_assignments.id |
| `outcome` | TEXT | NN; Default none |
| `mark` | REAL | Nullable; Default none |
| `criterion_marks` | TEXT | NN; Default none |
| `critical_error_missed` | INTEGER | NN; Default none |
| `audit_error` | INTEGER | NN; Default none |
| `feedback` | TEXT | NN; Default none |
| `evidence` | TEXT | NN; Default none |
| `reason` | TEXT | NN; Default none |
| `checked_by` | INTEGER | NN; Default none; FK users.id |
| `created_at` | TEXT | NN; Default none |

**Checks:** `outcome IN('confirm','override','escalate')`; `json_valid(criterion_marks)`; `critical_error_missed IN(0,1)`; `audit_error IN(0,1)`; `(outcome='escalate' AND mark IS NULL) OR (outcome IN('confirm','override') AND mark>=0)`.

## 76 selective exposures

**Table:** `selective_exposures`. Source: `certigrade/selective_schema.sql`. Columns: 4. Triggers: 2.

| Column | SQL type | Nullability key default and reference |
|---|---|---|
| `response_id` | INTEGER | NN; PK 1; Default none; FK responses.id |
| `user_id` | INTEGER | NN; PK 2; Default none; FK users.id |
| `first_route_id` | INTEGER | NN; Default none; FK selective_routes.id |
| `created_at` | TEXT | NN; Default none |

**Uniqueness:** `UNIQUE (response_id, user_id)`.

## 77 selective policies

**Table:** `selective_policies`. Source: `certigrade/selective_schema.sql`. Columns: 12. Triggers: 3.

| Column | SQL type | Nullability key default and reference |
|---|---|---|
| `id` | INTEGER | Rowid alias; non-null storage; PK 1; Default none |
| `course_id` | INTEGER | NN; Default none; FK courses.id |
| `package_id` | INTEGER | NN; Default none; FK packages.id |
| `asset_id` | INTEGER | NN; Default none; FK governance_assets.id |
| `context` | TEXT | NN; Default none |
| `title` | TEXT | NN; Default none |
| `version` | INTEGER | NN; Default none |
| `body` | TEXT | NN; Default none |
| `body_sha256` | TEXT | NN; Default none |
| `author_id` | INTEGER | NN; Default none; FK users.id |
| `reason` | TEXT | NN; Default none |
| `created_at` | TEXT | NN; Default none |

**Checks:** `context IN('formative','summative')`; `version>0`; `json_valid(body)`.

**Uniqueness:** `UNIQUE (package_id, context, version)`.

## 78 selective policy approvals

**Table:** `selective_policy_approvals`. Source: `certigrade/selective_schema.sql`. Columns: 3. Triggers: 3.

| Column | SQL type | Nullability key default and reference |
|---|---|---|
| `policy_id` | INTEGER | Rowid alias; non-null storage; PK 1; Default none; FK selective_policies.id |
| `approved_by` | INTEGER | NN; Default none; FK users.id |
| `approved_at` | TEXT | NN; Default none |

## 79 selective policy events

**Table:** `selective_policy_events`. Source: `certigrade/selective_schema.sql`. Columns: 6. Triggers: 2.

| Column | SQL type | Nullability key default and reference |
|---|---|---|
| `id` | INTEGER | Rowid alias; non-null storage; PK 1; Default none |
| `policy_id` | INTEGER | NN; Default none; FK selective_policies.id |
| `status` | TEXT | NN; Default none |
| `actor_id` | INTEGER | NN; Default none; FK users.id |
| `reason` | TEXT | NN; Default none |
| `created_at` | TEXT | NN; Default none |

**Checks:** `status IN('active','suspended')`.

## 80 selective routes

**Table:** `selective_routes`. Source: `certigrade/selective_schema.sql`. Columns: 15. Triggers: 3.

| Column | SQL type | Nullability key default and reference |
|---|---|---|
| `id` | INTEGER | Rowid alias; non-null storage; PK 1; Default none |
| `course_id` | INTEGER | NN; Default none; FK courses.id |
| `response_id` | INTEGER | NN; Default none; FK responses.id |
| `result_id` | INTEGER | Nullable; Default none; FK results.id |
| `policy_id` | INTEGER | NN; Default none; FK selective_policies.id |
| `cycle` | INTEGER | NN; Default none |
| `version` | INTEGER | NN; Default none |
| `route` | TEXT | NN; Default none |
| `body` | TEXT | NN; Default none |
| `body_sha256` | TEXT | NN; Default none |
| `actor_id` | INTEGER | Nullable; Default none; FK users.id |
| `actor_key` | TEXT | NN; Default none |
| `idempotency_key` | TEXT | NN; Default none |
| `request_hash` | TEXT | NN; Default none |
| `created_at` | TEXT | NN; Default none |

**Checks:** `version>0`; `route IN('AUTO_ACCEPT','QUICK_VERIFY','AUDIT_REVIEW','FULL_REVIEW')`; `json_valid(body)`.

**Uniqueness:** `UNIQUE (actor_key, idempotency_key)`; `UNIQUE (response_id, policy_id, version)`.

## 81 sessions

**Table:** `sessions`. Source: `certigrade/schema.sql`. Columns: 4. Triggers: 0.

| Column | SQL type | Nullability key default and reference |
|---|---|---|
| `token_hash` | TEXT | Nullable; PK 1; Default none |
| `user_id` | INTEGER | NN; Default none; FK users.id |
| `csrf` | TEXT | NN; Default none |
| `expires_at` | REAL | NN; Default none |

**Uniqueness:** `UNIQUE (token_hash)`.

## 82 study assignments

**Table:** `study_assignments`. Source: `certigrade/study_schema.sql`. Columns: 9. Triggers: 3.

| Column | SQL type | Nullability key default and reference |
|---|---|---|
| `id` | INTEGER | Rowid alias; non-null storage; PK 1; Default none |
| `protocol_id` | INTEGER | NN; Default none; FK study_protocols.id |
| `participant_id` | INTEGER | NN; Default none; FK users.id |
| `case_id` | INTEGER | NN; Default none; FK study_cases.id |
| `condition` | TEXT | NN; Default none |
| `position` | INTEGER | NN; Default none |
| `started_at` | REAL | Nullable; Default none |
| `revealed_at` | REAL | Nullable; Default none |
| `finished_at` | REAL | Nullable; Default none |

**Checks:** `condition IN('unaided','machine_first','human_first')`; `position>0`.

**Uniqueness:** `UNIQUE (protocol_id, participant_id, position)`; `UNIQUE (protocol_id, participant_id, case_id)`.

## 83 study cases

**Table:** `study_cases`. Source: `certigrade/study_schema.sql`. Columns: 6. Triggers: 3.

| Column | SQL type | Nullability key default and reference |
|---|---|---|
| `id` | INTEGER | Rowid alias; non-null storage; PK 1; Default none |
| `protocol_id` | INTEGER | NN; Default none; FK study_protocols.id |
| `response_id` | INTEGER | NN; Default none; FK responses.id |
| `result_id` | INTEGER | NN; Default none; FK results.id |
| `snapshot` | TEXT | NN; Default none |
| `snapshot_sha256` | TEXT | NN; Default none |

**Checks:** `json_valid(snapshot)`.

**Uniqueness:** `UNIQUE (protocol_id, response_id)`.

## 84 study events

**Table:** `study_events`. Source: `certigrade/study_schema.sql`. Columns: 7. Triggers: 2.

| Column | SQL type | Nullability key default and reference |
|---|---|---|
| `id` | INTEGER | Rowid alias; non-null storage; PK 1; Default none |
| `protocol_id` | INTEGER | NN; Default none; FK study_protocols.id |
| `assignment_id` | INTEGER | Nullable; Default none; FK study_assignments.id |
| `actor_id` | INTEGER | NN; Default none; FK users.id |
| `kind` | TEXT | NN; Default none |
| `payload` | TEXT | NN; Default none |
| `recorded_at` | REAL | NN; Default none |

**Checks:** `json_valid(payload)`.

## 85 study feedback

**Table:** `study_feedback`. Source: `certigrade/study_schema.sql`. Columns: 6. Triggers: 2.

| Column | SQL type | Nullability key default and reference |
|---|---|---|
| `protocol_id` | INTEGER | NN; PK 1; Default none; FK study_protocols.id |
| `participant_id` | INTEGER | NN; PK 2; Default none; FK users.id |
| `items` | TEXT | NN; Default none |
| `comments` | TEXT | NN; Default none |
| `comprehension` | INTEGER | Nullable; Default none |
| `created_at` | TEXT | NN; Default none |

**Checks:** `json_valid(items)`; `json_valid(comments)`; `comprehension IN(0,1)`.

**Uniqueness:** `UNIQUE (protocol_id, participant_id)`.

## 86 study judgments

**Table:** `study_judgments`. Source: `certigrade/study_schema.sql`. Columns: 9. Triggers: 2.

| Column | SQL type | Nullability key default and reference |
|---|---|---|
| `assignment_id` | INTEGER | NN; PK 1; Default none; FK study_assignments.id |
| `stage` | TEXT | NN; PK 2; Default none |
| `criterion_marks` | TEXT | NN; Default none |
| `mark` | REAL | NN; Default none |
| `critical_error` | INTEGER | NN; Default none |
| `reason` | TEXT | NN; Default none |
| `intervention` | TEXT | NN; Default none |
| `confidence` | INTEGER | NN; Default none |
| `recorded_at` | REAL | NN; Default none |

**Checks:** `stage IN('initial','final')`; `json_valid(criterion_marks)`; `mark>=0`; `critical_error IN(0,1)`; `confidence BETWEEN 1 AND 5`.

**Uniqueness:** `UNIQUE (assignment_id, stage)`.

## 87 study participants

**Table:** `study_participants`. Source: `certigrade/study_schema.sql`. Columns: 7. Triggers: 1.

| Column | SQL type | Nullability key default and reference |
|---|---|---|
| `protocol_id` | INTEGER | NN; PK 1; Default none; FK study_protocols.id |
| `user_id` | INTEGER | NN; PK 2; Default none; FK users.id |
| `invited_by` | INTEGER | NN; Default none; FK users.id |
| `invited_at` | TEXT | NN; Default none |
| `consented_at` | TEXT | Nullable; Default none |
| `consent_digest` | TEXT | Nullable; Default none |
| `withdrawn_at` | TEXT | Nullable; Default none |

**Uniqueness:** `UNIQUE (protocol_id, user_id)`.

## 88 study protocols

**Table:** `study_protocols`. Source: `certigrade/study_schema.sql`. Columns: 13. Triggers: 3.

| Column | SQL type | Nullability key default and reference |
|---|---|---|
| `id` | INTEGER | Rowid alias; non-null storage; PK 1; Default none |
| `course_id` | INTEGER | NN; Default none; FK courses.id |
| `title` | TEXT | NN; Default none |
| `version_label` | TEXT | NN; Default none |
| `approval_reference` | TEXT | NN; Default none |
| `consent_notice` | TEXT | NN; Default none |
| `config` | TEXT | NN; Default none |
| `protocol_sha256` | TEXT | NN; Default none |
| `author_id` | INTEGER | NN; Default none; FK users.id |
| `created_at` | TEXT | NN; Default none |
| `approved_by` | INTEGER | Nullable; Default none; FK users.id |
| `approved_at` | TEXT | Nullable; Default none |
| `closed_at` | TEXT | Nullable; Default none |

**Checks:** `json_valid(config)`; `approved_by IS NULL OR approved_by!=author_id`.

**Uniqueness:** `UNIQUE (course_id, title, version_label)`.

## 89 users

**Table:** `users`. Source: `certigrade/schema.sql`. Columns: 6. Triggers: 0.

| Column | SQL type | Nullability key default and reference |
|---|---|---|
| `id` | INTEGER | Rowid alias; non-null storage; PK 1; Default none |
| `username` | TEXT | NN; Default none |
| `password_hash` | TEXT | NN; Default none |
| `role` | TEXT | NN; Default none |
| `active` | INTEGER | NN; Default 1 |
| `created_at` | TEXT | NN; Default none |

**Checks:** `role IN ('admin','owner','operator','reviewer','moderator','release','analyst','auditor')`; `active IN(0,1)`.

**Uniqueness:** `UNIQUE (username)`.

## 90 workflow assignment events

**Table:** `workflow_assignment_events`. Source: `certigrade/workflow_schema.sql`. Columns: 11. Triggers: 3.

| Column | SQL type | Nullability key default and reference |
|---|---|---|
| `id` | INTEGER | Rowid alias; non-null storage; PK 1; Default none |
| `response_id` | INTEGER | NN; Default none; FK responses.id |
| `course_id` | INTEGER | NN; Default none; FK courses.id |
| `cycle` | INTEGER | NN; Default none |
| `slot` | TEXT | NN; Default none |
| `user_id` | INTEGER | Nullable; Default none; FK users.id |
| `due_at` | TEXT | Nullable; Default none |
| `version` | INTEGER | NN; Default none |
| `reason` | TEXT | NN; Default none |
| `assigned_by` | INTEGER | NN; Default none; FK users.id |
| `created_at` | TEXT | NN; Default none |

**Checks:** `cycle>=0`; `slot IN('review1','review2','moderator','release')`; `version>0`.

**Uniqueness:** `UNIQUE (response_id, cycle, slot, version)`.

## 91 workflow conflicts

**Table:** `workflow_conflicts`. Source: `certigrade/workflow_schema.sql`. Columns: 6. Triggers: 3.

| Column | SQL type | Nullability key default and reference |
|---|---|---|
| `id` | INTEGER | Rowid alias; non-null storage; PK 1; Default none |
| `response_id` | INTEGER | NN; Default none; FK responses.id |
| `course_id` | INTEGER | NN; Default none; FK courses.id |
| `user_id` | INTEGER | NN; Default none; FK users.id |
| `reason` | TEXT | NN; Default none |
| `created_at` | TEXT | NN; Default none |

**Uniqueness:** `UNIQUE (response_id, user_id)`.

## 92 workflow issue impacts

**Table:** `workflow_issue_impacts`. Source: `certigrade/workflow_schema.sql`. Columns: 5. Triggers: 2.

| Column | SQL type | Nullability key default and reference |
|---|---|---|
| `issue_id` | INTEGER | NN; PK 1; Default none; FK workflow_issues.id |
| `response_id` | INTEGER | NN; PK 2; Default none; FK responses.id |
| `source_cycle` | INTEGER | NN; Default none |
| `source_status` | TEXT | NN; Default none |
| `appeal_id` | INTEGER | Nullable; Default none; FK appeals.id |

**Uniqueness:** `UNIQUE (issue_id, response_id)`.

## 93 workflow issue inspections

**Table:** `workflow_issue_inspections`. Source: `certigrade/workflow_schema.sql`. Columns: 3. Triggers: 2.

| Column | SQL type | Nullability key default and reference |
|---|---|---|
| `issue_id` | INTEGER | NN; PK 1; Default none; FK workflow_issues.id |
| `user_id` | INTEGER | NN; PK 2; Default none; FK users.id |
| `created_at` | TEXT | NN; Default none |

**Uniqueness:** `UNIQUE (issue_id, user_id)`.

## 94 workflow issues

**Table:** `workflow_issues`. Source: `certigrade/workflow_schema.sql`. Columns: 14. Triggers: 4.

| Column | SQL type | Nullability key default and reference |
|---|---|---|
| `id` | INTEGER | Rowid alias; non-null storage; PK 1; Default none |
| `package_id` | INTEGER | NN; Default none; FK packages.id |
| `response_id` | INTEGER | Nullable; Default none; FK responses.id |
| `course_id` | INTEGER | NN; Default none; FK courses.id |
| `title` | TEXT | NN; Default none |
| `reason` | TEXT | NN; Default none |
| `opened_by` | INTEGER | NN; Default none; FK users.id |
| `created_at` | TEXT | NN; Default none |
| `status` | TEXT | NN; Default 'open' |
| `version` | INTEGER | NN; Default 1 |
| `resolution_reason` | TEXT | Nullable; Default none |
| `replacement_package_id` | INTEGER | Nullable; Default none; FK packages.id |
| `resolved_by` | INTEGER | Nullable; Default none; FK users.id |
| `resolved_at` | TEXT | Nullable; Default none |

**Checks:** `status IN('open','dismissed','corrected')`; `version IN(1,2)`; `(status='open' AND version=1 AND resolved_by IS NULL AND resolved_at IS NULL AND resolution_reason IS NULL AND replacement_package_id IS NULL) OR
 (status IN('dismissed','corrected') AND version=2 AND resolved_by IS NOT NULL AND resolved_by!=opened_by AND resolved_at IS NOT NULL AND resolution_reason IS NOT NULL AND
 ((status='dismissed' AND replacement_package_id IS NULL) OR (status='corrected' AND replacement_package_id IS NOT NULL AND replacement_package_id!=package_id)))`.

## 95 workflow policy approvals

**Table:** `workflow_policy_approvals`. Source: `certigrade/workflow_schema.sql`. Columns: 3. Triggers: 3.

| Column | SQL type | Nullability key default and reference |
|---|---|---|
| `policy_id` | INTEGER | Rowid alias; non-null storage; PK 1; Default none; FK workflow_policy_events.id |
| `approved_by` | INTEGER | NN; Default none; FK users.id |
| `approved_at` | TEXT | NN; Default none |

## 96 workflow policy events

**Table:** `workflow_policy_events`. Source: `certigrade/workflow_schema.sql`. Columns: 7. Triggers: 3.

| Column | SQL type | Nullability key default and reference |
|---|---|---|
| `id` | INTEGER | Rowid alias; non-null storage; PK 1; Default none |
| `course_id` | INTEGER | NN; Default none; FK courses.id |
| `version` | INTEGER | NN; Default none |
| `required` | INTEGER | NN; Default none |
| `reason` | TEXT | NN; Default none |
| `actor_id` | INTEGER | NN; Default none; FK users.id |
| `created_at` | TEXT | NN; Default none |

**Checks:** `version>0`; `required IN(0,1)`.

**Uniqueness:** `UNIQUE (course_id, version)`.

# Release 1 4 2 research interface and persistence

This chapter specifies the additions and corrections in application 1.4.2. The physical database remains schema 5, with 96 application tables and 759 columns. The release adds a paired intervention research workflow and two controlled report kinds, bringing the common export registry to 55 kinds in CSV, XLSX, PDF and JSON. Existing institutional approval, blinded review, moderation and summative release remain enforced.

## Paired intervention audit in Experiments

The **Experiments** section remains visible to owner, moderator, analyst and auditor roles. Owners and analysts can register datasets and queue runs; a separate moderator approves the immutable dataset. The new **Queue paired intervention audit** action appears next to **Queue baseline experiment** for approved datasets. It submits the existing `research_run_queue` action with `config.experiment_kind` set to `paired_intervention`. It does not add a public API action or a new database table.

The paired experiment executes a fixed arm and a bounded diagnostic-controller arm on each selected held-out answer and intervention. Both receive the same frozen input and resource ceilings. Retrieval coverage may trigger one bounded expansion; evaluator dispersion may request unused registered views; unknown semantic support may request a separately pinned verifier. These computations precede the completed-predictor calibration and formative gate. Calibrated final risk is not fed back into intermediate stopping decisions.

| Form group | Exact fields and supported behavior |
|---|---|
| Execution mode | **Synthetic fixtures only** or **Pinned local model · approved research data**. Synthetic mode requires explicitly synthetic participant identifiers; local mode requires configured approved model assets. |
| Interventions | Unchanged control; restricted retrieval to one evidence chunk; no authorized evidence; evidence dated after assessment; synthetic disagreeing views; synthetic unknown verifier. The two fixture interventions are rejected in local mode. |
| Package mapping | **Dataset question ID to package ID (JSON)** maps every dataset question to one approved package in the same course. The displayed package table supplies actual IDs; the system checks compatible maximum marks. |
| Split controls | Frozen seed; train/development/calibration/test ratios; near-duplicate threshold; optional entire-question or entire-course holdout identifier. Complete existing split assignments are retained and audited. |
| Grading policy | Approved pass percentage, grade thresholds and acceptable-error tolerance on the normalized 0–10 scale. Synthetic example values have no institutional authority. |
| Diagnostic thresholds | Minimum lexical coverage and view dispersion threshold, each within 0–1. They are frozen configuration values, not tuned after examining test cases. |
| Per-arm ceilings | Extra views 0–2; model-call reservations 3–32; output-token reservations 12,288–32,768. These control bounded work and do not imply that every reserved operation completes. |
| Whole-run ceilings | Maximum paired cases 1–100; model-call reservations 6–6,400; output-token reservations 24,576–6,553,600. Incompatible or excessive workloads are rejected; rows are not silently truncated to fit. |

The form defaults to four nonfixture interventions, three initial registered views, at most two extra views and the stated upper budgets. An intervention list must be selected before results are inspected. `methods` is fixed to `['B7']` for this execution kind; this selects the paired engine treatment, not a completed calibration study. Baseline calibration/bootstrap/ablation options are not accepted as if they configured the paired audit. Frozen configuration, server model pin and dataset/package bindings are retained with the run. Packages must remain approved at queue, start and commit; archiving during execution prevents the result body from being accepted. Historic approved source snapshots may support an offline audit without asserting that they are currently eligible for production scoring.

Only test-partition responses enter the paired execution. Student, examination, exact-answer and near-duplicate leakage guards are evaluated before the run. An absent eligible source must cause a stopped or unavailable machine prediction. A separate provider initialization failure leaves the source gate unobserved and must not be counted as a confirmed source-gate block. A deliberately wrong source does not become production-authorized because it appears in a research configuration.

## Run inspection and recovery

**Persisted research runs** now includes an **Experiment** column identifying a baseline comparison or paired intervention. Existing **Queued**, **Running**, **Done** and **Failed** states are retained. A research worker must run against the same database. **Cancel queued run** and **Recover expired worker** retain their existing role, lease and status checks; manually editing run rows is not a recovery procedure.

**Inspect run** displays the following alongside the complete stored attempt evidence:

| Panel | Displayed information |
|---|---|
| Intervention summary | Intervention key, pair count, evaluable/resolved diagnostics, mean extra reserved calls, expected/confirmed source-gate blocked counts, unobserved source-gate count and provenance escape count. |
| Held-out paired observations | Participant/question, intervention, fixed/cause-aware mark or abstention, each arm's reserved calls, diagnostic-resolution availability and provenance escapes. |
| Complete stored run and attempt evidence | The retained structured result, including manifests, split audit, hashes, stop flags, traces and attempt history. |
| Download run JSON | Downloads the authorized stored run evidence. Auditor restrictions are applied server-side; hiding a panel in the browser is not the access control. |

Diagnostic resolution means that a specified observable deficiency present in the fixed arm is absent in the cause-aware arm. It does not prove that the remaining text is semantically correct. Reserved model calls and output tokens are upper-bound accounting quantities; actual provider telemetry is separately recorded when available. Failed or missing predictions remain explicit. This experiment does not establish matched-risk superiority, safe automatic coverage, real faculty-time savings or patentability from synthetic success.

## New export reports

| Report key | GUI label | Authorized roles | Content and boundary |
|---|---|---|---|
| `intervention_pairs` | Intervention pairs | Owner, moderator, analyst | Per-pair participant/question identifiers, intervention, prediction availability, marks/errors where defined, operation reservations, diagnostics, guard outcomes and frozen identity hashes. Auditors cannot retrieve participant-level pair records. |
| `intervention_summary` | Intervention summary | Owner, moderator, analyst, auditor | Aggregate pair/diagnostic/guard counts and defined summary measurements by intervention and run. Aggregation is not an assertion of academic validity. |

Both reports use the common CSV/XLSX/PDF/JSON controls in **Reports**. Course membership, experiment status and role projection are checked independently for every request. Include the run ID when comparing repeated exercises; a new model, seed, intervention or threshold constitutes a new configuration. Full original answers and model traces belong to purpose-specific authorized run inspection, not a generic flat report export.

## Existing tables that persist the new workflow

The following is a JSON-contract extension within the existing database. No new table, column, foreign key, trigger or SQL migration is introduced by the paired audit. The preceding complete physical dictionary therefore remains applicable.

| Existing record | New or retained data used by the paired experiment |
|---|---|
| `research_datasets.body` | Frozen pseudonymous rows, reference labels and optional declared split assignments. The original dataset digest and separate approval apply. |
| `research_dataset_approvals` | Independent dataset approval remains necessary before queuing. |
| `research_runs.config` | `experiment_kind`, mode, method selection, seed/split/holdout controls, academic policy, package IDs and `intervention_audit` thresholds/intervention list/budgets. |
| `research_runs` identity and lifecycle columns | Configuration hash, creator, dataset, status, attempt, worker lease and timestamps continue to govern execution and recovery. |
| `research_run_attempts.body` | `manifest.kind = paired_intervention_audit`; frozen inputs/configuration, paired predictions and traces, split audit, `metrics.interventions`, and `artifacts.intervention_pairs`. |
| `research_run_attempts` integrity and outcome columns | Attempt body hash, final status, retained error and start/finish times identify the exact result or failure. |
| `audit` | Existing dataset, approval, queue, worker and report actions record actor, scope and outcome without changing official released marks. |

An illustrative configuration selects the four nonfixture interventions:

```json
{
  "experiment_kind": "paired_intervention",
  "mode": "synthetic",
  "methods": ["B7"],
  "seed": 42,
  "ratios": [0.4, 0.2, 0.2, 0.2],
  "near_threshold": 0.9,
  "package_ids": {"Q1": 12},
  "policy": {
    "pass_percent": 40,
    "grade_thresholds": [40, 60, 80],
    "tolerance": 1
  },
  "intervention_audit": {
    "interventions": [
      "none", "restricted_top_k",
      "no_authorized_evidence", "future_dated_sources"
    ],
    "minimum_lexical_coverage": 0.8,
    "dispersion_threshold": 0.15,
    "max_extra_views": 2,
    "max_total_calls": 32,
    "max_output_tokens": 32768,
    "max_cases": 100,
    "max_run_model_calls": 6400,
    "max_run_output_tokens": 6553600
  }
}
```

Here `12` is an illustration, not a guaranteed package ID. Replace it with the actual independently approved package ID for Q1. Only the supplied synthetic exercise may use artificial labels; authentic research needs the approved source and consent reference.

## Formative history completeness and local inference safeguards

Selective policy, route and check reports now iterate their full authorized report scope independently of the GUI's bounded state projection. Historical checks remain present even when their route lies outside the newest displayed records. Missing related records fail explicitly rather than silently dropping evidence. This fixes export completeness; it does not make the browser load all history into one page.

Live provider adapters reject model inventory/completion metadata that identifies cloud routing. Model identity is checked at the relevant before/after boundaries. Operators must still configure the Ollama daemon for local-only execution, restart it and retain the configuration and runtime evidence; a trusted daemon and network policy are institutional responsibilities. A loopback URL or an absent remote marker is not independent network attestation.

See `docs/HARDWARE_AND_DEPLOYMENT.md` for student procurement and same-host model/OCR setup. Existing computers are sufficient to begin; no special electronic device is required. The full GUI remains native browser JavaScript served by Python/WSGI, and SQLite remains a local database created by the supplied initialization command.

