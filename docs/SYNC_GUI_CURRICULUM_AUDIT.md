# Synchronized GUI and curriculum audit

This audit describes the implementation in this project tree, retaining version 1.4.1. It separates executed backend/transport evidence from browser acceptance. The dissertation must use these current feature names and limits, without presenting design illustrations as application screenshots.

## Executed verification and browser boundary

The local host has no installed Chromium, Chrome or Firefox binary. The apparent `/tmp/chromium` file is empty. The supported cloud browser initialized successfully, but its attempt to open a temporary loopback probe returned `net::ERR_BLOCKED_BY_CLIENT`. The probe was stopped. The application was not published externally; no alternate network path or repeated blocked download was attempted. **The full browser acceptance script remains unexecuted, and no live application screenshot was captured in this audit.** Use explicitly labeled GUI design diagrams in the dissertation until the test-host browser gate runs.

The retained browser script `tools/browser_smoke.mjs` includes the v1.4 module navigation, blind correction, evidence linking and curriculum package form regressions. The curriculum regression prepares a permitted synthetic source with independent approval and a passed gate, saves a bound package through the actual form with blank manual evidence, checks malformed JSON rejection, restores manual mode, and checks copied evidence text and expiry preservation. A script's presence and syntax validity do not establish a browser pass.

`artifacts/sync_gui_syntax.json` records successful Node syntax checks for all eight application JavaScript files and all three browser scripts. `artifacts/browser_sync_status.json` records the current browser limitation.

The executed real-HTTP curriculum test uses a loopback WSGI server, separate authenticated cookie jars and CSRF tokens. It covers source upload, independent source approval, complete source gold labels, independent gold approval, actual BM25 gate execution, explicit source activation, canonical binding preview, package creation with an empty manual-evidence array, independent package approval, complete combined-package gold labels, independent approval, actual gate execution, package activation and operator submission. It verifies exact saved source text, wrong-course/role and missing-CSRF denials, eight report exports (two curriculum report families × four formats), and a new-work denial after the source gate changes. This is transport/backend acceptance, not visual browser acceptance.

Executed focused suite: `python -m unittest tests.test_curriculum_v14 tests.test_retrieval tests.test_web -q` — **132 tests passed**, including **60 curriculum/retrieval governance tests**. These are bounded implemented cases, not an assertion about every possible real-world scenario.

## Corrected defects

| Finding | Correction | Regression evidence |
|---|---|---|
| A previously active source with new gold labels could regain active status merely when the new run passed, bypassing an overlap check performed during an intervening version activation. | Active status now requires the exact passed run recorded by the activation event. Every new source run requires explicit reactivation, which rechecks overlapping intervals. | New-run reactivation and late-pass/overlapping-version tests. |
| A package with a retained activation event could appear “Active” even when new package gold invalidated that activation. | State exposes current new-work eligibility and the block reason; the GUI distinguishes an activation record from current permission to process. It offers explicit reactivation after the current gate passes. | State/gate-drift/reactivation test. |
| An archived governed package could satisfy the standalone activation guard. | The guard explicitly requires approved package status. | Archived-package execution denial test. |
| Revising a manually authored package dropped the optional evidence end date. | Evidence forms now display, submit and copy an optional inclusive end date; inspection displays the full interval. | Extended executable browser regression; backend date/retrieval tests remain applicable. |
| Reranker model-call reservation could count criteria instead of real batches. Long or escaped evidence can require more than one generation per criterion. | A pure `reranker_call_count(package, retrieved)` shares exact batching with the adapter. The numerical controller uses it before admission. | Actual local HTTP fixture compares reserved batch count with requests for long and escaped passages and empty pools. |
| Raw character sums could underestimate serialized reranker context after JSON escaping. | Each actual batch is bounded by eight documents, the raw 46,000-character budget and the serialized 48,000-character budget. Oversized individual inputs are rejected. | Escaped-text HTTP fixture verifies every serialized request remains within the bound. |

The earlier curriculum form fix is retained: a structurally valid binding disables manual evidence controls and required flags, preserves entered values when switching back, and omits unused manual evidence parsing. The server, not that client-side structure check, decides whether the bound sources, course, dates, hashes and gates are authorized.

## Current screen inventory for dissertation chapter 9

There are **17 distinct navigation sections across eight roles**. A user sees only the applicable subset; no role sees all 17. Roles are administrator, owner, operator, reviewer, moderator, release officer, analyst and auditor. Account functions and the candidate portal are separate entry/dialog flows, not extra navigation tabs.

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

Additional flows are staff sign-in, password change, authenticator setup/confirmation/removal and the token-based candidate results portal. These are implemented GUI paths, but their inclusion here does not imply live browser acceptance. Candidate-visible feedback is subject to the relevant release/formative policy; reviewer-study blinding is an independent workflow.

## Report family inventory

The current source registers **53 report family keys: 14 core and 39 extension keys**. CSV, XLSX, PDF and JSON are formats of a family, not four separate families. Scope, role and approved-plan requirements remain server-side; a navigation tab does not imply permission to export every report.

| Family | Exact keys |
|---|---|
| Core (14) | `marks`, `provisional`, `feedback`, `moderation`, `appeals`, `evidence`, `workload`, `audit`, `package`, `research`, `errors`, `summary`, `criterion`, `release_history` |
| Academic (8) | `academic_exam`, `academic_course`, `academic_semester`, `academic_co`, `academic_co_detail`, `academic_outcomes`, `academic_survey`, `academic_cumulative` |
| Original answers (2) | `transcription_audit`, `ingestion_register` |
| Portal/integration (2) | `integration_outbox`, `candidate_requests` |
| Workflow (3) | `workflow_assignments`, `workflow_conflicts`, `workflow_issues` |
| Outbound delivery (2) | `delivery_outbox`, `delivery_attempts` |
| Scientific governance (4) | `governance_assets`, `governance_labels`, `governance_monitoring`, `governance_quickchecks` |
| Curriculum (2) | `curriculum_register`, `curriculum_retrieval_tests` |
| Selective formative (3) | `selective_policies`, `selective_routes`, `selective_checks` |
| Reviewer study (6) | `study_assignments`, `study_judgments`, `study_events`, `study_feedback`, `study_metrics`, `study_protocols` |
| Assurance (3) | `assurance_corrections`, `assurance_evidence`, `assurance_monitoring` |
| Experiments/operations (4) | `research_runs`, `research_predictions`, `research_metrics`, `operations_metrics` |

Security/MFA contributes no report family. The curriculum register permits the seven nonadministrator course roles. Curriculum retrieval tests permit owner, moderator, analyst and auditor. The retrieval report distinguishes source and package runs and preserves execution failures with null metrics. It exports metadata/results, not original source passages.

## Curriculum/retrieval contracts and limits

Sources are course scoped and versioned, with declared reproduction/assessment-use authority, access class, inclusive effective interval, immutable original bytes and exact extracted-text anchors. Source upload is owner-only; independent source/gold approval is moderator-only. `faculty_restricted` content is readable only by owner/reviewer/moderator/release and cannot be copied into general assessment packages. Other authorized course roles receive restricted metadata without text-bearing gold traces.

Each source gate explicitly judges every source chunk for every faculty query. Each combined-package gate independently judges every selected evidence ID in the actual combined immutable pool. Neither missing relevance judgments nor execution failures are converted into invented metrics. Every query must satisfy every declared threshold; aggregate success cannot conceal one failing query. Approved source retrieval settings and package retrieval settings must match. The activation event binds an exact successful combined-package run, and the worker rechecks source/package eligibility.

The retrieval modes are BM25, actual pinned dense cosine retrieval, and BM25/dense reciprocal-rank fusion. Reranking is either disabled, an explicitly lexical baseline, or an actual pinned loopback Ollama adapter. MMR uses token-Jaccard redundancy, not an unimplemented embedding-similarity claim. Saved vectors and reranking scores support offline replay; they do not establish that a new external-model call will return identical output.

Limits include an 8 MiB server upload (8 MB GUI cap), 1–10 PDF pages, 200,000 extracted characters, 1–100 chunks per source, up to 100 selected package chunks, 1–20 gold queries, top-k 1–10 and candidate pool at most 100. DOCX extraction covers main-document paragraphs/table text; headers, footnotes, images and formula/diagram semantics require faculty handling. PDF OCR is a fallback for pages with no extracted text, not a guarantee that every graphic or handwritten symbol is interpreted correctly. The original and extraction require independent inspection.

A new successful source run remains `gate_pending` until explicit reactivation checks overlap. A changed source gate requires affected packages to be rebuilt and independently approved. A changed package gate requires reactivation. Retained historical packages/results remain readable; legacy unbound packages retain migration compatibility and must not be described as having passed the new curriculum gates.

## Dissertation wording and remaining acceptance

Describe the implementation as a faculty-controlled, evidence-grounded assessment system with tested numerical/transport controls. Distinguish (a) implemented capability, (b) automated synthetic verification, (c) live-model evaluation and (d) VCET operational/academic acceptance. Browser execution, representative VCET labeled evaluation, actual approved local-model measurements and live institution integration sign-off remain separate gates unless accompanied by their own newly executed evidence. Do not write “100% foolproof”, “all possible use cases passed”, or “production validated” on the strength of this audit.
