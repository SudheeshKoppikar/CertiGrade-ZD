> Historical foundation document retained from version 1.3. Read STUDENT_IMPLEMENTATION_V14.md and DISSERTATION_TRACEABILITY_V14.md for version 1.4 changes and current verification.

# CertiGrade ZD 1.3 implementation and student laboratory handbook

VCET Department of Computer Science and Engineering Data Science

BE Major Project Group 03 | Academic year 2026 to 2027

Students: Darshan Jha, Prajwal Kanade, Garv Khemka and Sudheesh Koppikar

Faculty reference: Dr Satish S Salunkhe, Head of Department

## 1 What students are building

CertiGrade-ZD supports typed subjective engineering answers, verified scanned-answer transcription, and faculty assessment of retained diagram pages. A course owner supplies an approved question, a criterion-based marking rubric and dated curriculum evidence. A grading worker proposes criterion scores and records the evidence used. A fuzzy engine represents disagreement across evaluator views, computes Degree of Match and propagates a rule hierarchy. Two faculty reviewers mark independently, a moderator adjudicates and a separate release authority publishes the mark. The system preserves earlier machine outputs, human reviews, appeals and audit events.

This package contains working Python source, a browser GUI, an SQLite database schema, a background worker, report exporters, automated tests and an offline experiment toolkit. It is a controlled pilot implementation. Institutional deployment still requires tests on the intended hardware, an approved local model, authentic double-marked answers and faculty acceptance. A passing synthetic test does not demonstrate grading accuracy on VCET examinations.

The supplied PDF is the research starting point. This handbook resolves operational choices that the PDF leaves open. The implementation uses Appendix A max-min Degree of Match as its primary definition and retains area-normalized variants as diagnostics. It does not claim a new fuzzy formalism. Salunkhe's inherited fuzzy foundations and standard calibration methods must be attributed in the dissertation.

There are two deliberately distinct execution modes. Demonstration mode works without an LLM and uses a transparent lexical fixture so students can exercise the complete software workflow. Its marks are not academic evidence. Local-model mode calls an installed Ollama model and validates its structured responses. Both modes require human review. Offline calibration experiments are runnable. The application also supports explicitly registered, independently approved calibration assets with provenance checks, target-specific critical-error labels and monitoring. A fitted asset provides research advisories only; it never bypasses the official faculty assessment and release workflow.

## 2 Read this package in the correct order

1. Read README.md and Sections 1–14 of this handbook. Install a new training database and complete the basic review/release/appeal exercise.
2. Read docs/GUI.md for exact screen names and click paths, then docs/INGESTION.md for originals, verified OCR and faculty diagram assessment.
3. Read docs/ACADEMIC.md for approved grading, roster, exam/course/semester plans, CO and PO/PSO attainment, survey evidence and cumulative grades.
4. Read docs/WORKFLOW.md for named responsibilities, due dates, conflicts, assignment-policy approval and independent issue investigation.
5. Read docs/INTEGRATIONS.md for candidate access and ERP export batches, then docs/DELIVERY.md for optional verified-contact email and HTTPS ERP delivery.
6. Read docs/GOVERNANCE.md for reference-label revisions, target-specific critical errors, calibration assets, quick-verification advisories and monitoring windows.
7. Complete the mathematical laboratory, docs/MODEL_VALIDATION.md and docs/EXPERIMENTS.md. Keep synthetic fixtures separate from authentic approved research observations.
8. Read docs/SECURITY.md and docs/OPERATIONS.md before configuring a host, upgrading databases, enabling outbound delivery or conducting recovery drills.
9. Review docs/USE_CASE_AUDIT.md and its machine-readable companion docs/use_cases.json. The 126-case catalogue records actors, normal and failure paths, GUI/API/CLI entry points, persisted records, reports, named tests and residual scope. It expands the six initial PDF use cases; the new OP identifiers are not source-PDF identifiers.
10. Run the full automated suite and report readers, then browser, real-model and VCET acceptance exercises in docs/ACCEPTANCE.md. Use docs/REQUIREMENTS_TRACEABILITY.md, docs/SOURCE_AUDIT.md and docs/API.md to verify coverage. Only docs/TEST_RESULTS.md and recorded artifacts establish what actually ran successfully.

Keep a project log containing the date, source archive checksum, Python version, model digest, command run, expected result, actual result and corrective action. Every screenshot in the dissertation must identify whether it used synthetic or authentic data. Keep authentic answer text out of public repositories and screenshots.

## 3 Software and hardware

Use Python 3.11 or later. The core application uses Python's standard library: sqlite3 for persistence, urllib for the local model API, unittest for tests and WSGI for HTTP integration. The GUI uses HTML, CSS and JavaScript directly; Node.js, npm, React, MySQL, a paid API account and a cloud subscription are not required.

The linked SQLite library must support JSON functions because database mark-bound constraints inspect immutable package JSON. Use a supported Python distribution with SQLite 3.38 or later and confirm `SELECT json_extract('{"value":1}', '$.value')` returns 1 on the target runtime. Journal-mode selection separately checks the SQLite WAL-fix versions described in OPERATIONS.md.

Install the pinned packages in requirements.txt. ReportLab provides PDF export and Waitress serves the network-facing application. Pillow supports image validation/rendering and cryptography protects MFA secrets. Tesseract and Poppler are separate operating-system tools for OCR/PDF rendering; install them following docs/INGESTION.md. CSV, JSON and XLSX export use the supplied implementation. requirements-docs.txt is needed only when rebuilding Word documentation. A model server is optional for the first laboratory exercise and necessary for genuine LLM experiments.

requirements-test.txt supplies optional independent XLSX/PDF readers for `tools/verify_exports.py`; it is not required to run the application or core unit suite. Install it in the same virtual environment and run that script without Python's `-O` flag to reproduce the 14-report, four-format read-back exercise on a temporary synthetic database. The result is saved to artifacts/export_readback.json. Also run tools/verify_extensions.py for the nine version 1.2 reports and tools/verify_v13.py for 12 further report kinds, each in four formats with synthetic workflow evidence. The combined catalogue contains 35 reports and 140 report-format combinations; actual executed counts belong in TEST_RESULTS.md.

A current Windows or Linux computer with a modern browser, 8 GB RAM and several GB free disk space is enough for the software demonstration. These are starting estimates, not benchmarked capacity requirements. Local-model RAM, VRAM, disk and throughput depend on the selected model and quantization. The faculty team must select the model before committing to hardware procurement. Do not state a sub-30-second inference claim until measuring the selected hardware.

For the departmental pilot use a dedicated host with a local disk, UPS, restricted operating-system accounts, TLS and controlled backups. SQLite is designed here for a single-host deployment. Do not place a live WAL database on a shared network drive, OneDrive, Dropbox or a synchronized folder. Back up through the supplied backup command and transfer the completed backup separately.

## 4 Install and start on Windows

Extract the source ZIP. Open PowerShell in the extracted certigrade directory, where requirements.txt is visible. Do not run commands from inside the compressed ZIP preview.

```powershell
py -3 --version
py -3 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m certigrade --db data\training.sqlite3 demo
.\.venv\Scripts\python.exe -m certigrade --db data\training.sqlite3 serve
```

Open http://127.0.0.1:8080. The demo command writes unique, randomly generated account passwords to data/demo_credentials.json. Open that file locally. No universal administrator password is embedded in the source. Each demonstration account has one role, so students must sign out before switching roles.

Open a second PowerShell terminal in the same extracted directory and start the worker:

```powershell
.\.venv\Scripts\python.exe -m certigrade --db data\training.sqlite3 worker
```

Keep both terminals open. The first serves the GUI. The second processes queued grading jobs. Closing the browser does not delete database records. Closing the worker stops new grading until it is restarted. An interrupted in-progress job is recovered using the expired-lease recovery workflow; do not edit its database row manually.

Run tests in a third terminal:

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

To create an empty non-demonstration database, use a different filename:

```powershell
.\.venv\Scripts\python.exe -m certigrade --db data\pilot.sqlite3 init
```

Enter the administrator password when prompted. Do not copy demo accounts or answers into that database. Do not run demo again against an existing database.

Both `init` and `demo` refuse a nonempty existing database. If an earlier training database has schema version 1, 2 or 3, the server and worker require the explicit backup-and-upgrade procedure in Section 13; initialization is not an upgrade shortcut.

## 5 Install and start on Linux

```bash
python3 --version
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python -m certigrade --db data/training.sqlite3 demo
.venv/bin/python -m certigrade --db data/training.sqlite3 serve
```

In a second terminal:

```bash
.venv/bin/python -m certigrade --db data/training.sqlite3 worker
```

The application directory is the working directory for all commands. For authentic data, use an absolute database path in CERTIGRADE_DB so different terminals cannot accidentally open different databases. See the service templates and operations runbook for the departmental server. The built-in development server intentionally binds only to loopback; it is not the deployment server.

## 6 Accounts roles and course access

An administrator creates accounts and courses and assigns course membership. The administrator does not automatically receive permission to read student answer content or release marks. Each non-administrator must be explicitly assigned to the relevant course. A reviewer assigned to one course cannot obtain another course's answers by guessing record identifiers.

| Role | Main responsibility |
| --- | --- |
| admin | Create accounts and courses, grant or remove membership and disable accounts |
| owner | Author assessment packages and inspect the course workflow |
| operator | Enter verified pseudonymous answers and queue evaluations |
| reviewer | Mark answers independently and enter criterion feedback |
| moderator | Independently approve packages and adjudicate disagreements |
| release | Publish independently moderated marks |
| analyst | Access permitted de-identified research reports |
| auditor | Inspect permitted audit and provenance records |

Use two different reviewer accounts for the two independent marks. Use a moderator who did not supply either review and a separate release account. The software records user identity for accountability. Sharing passwords defeats this separation even if the account names differ.

For an authentic pilot, the department keeps the candidate-code-to-student-identity mapping in its existing approved examination process. Core assessment records use candidate codes rather than student names or Aadhaar details. The optional delivery module also stores an explicitly verified candidate email address in a separate course-scoped contact record; auditors see only its hash. Do not enable or populate delivery unless authorised for the institutional purpose. A pseudonym is still sensitive when another system can link it to a student. Students implementing this project must use synthetic codes in demonstrations.

Exercise: create course DEMO-DSGT, assign an owner, an operator, two reviewers, one moderator, one release authority, an analyst and an auditor. Create a second course with no membership for the first reviewer. Sign in as that reviewer and verify that the second course is absent. The automated tests also exercise direct unauthorized identifier access.

## 7 Build a governed assessment package

An assessment package binds one question to its marking scheme and evidence. The binding is immutable after creation: corrections create a new package. A package can be inspected in draft, independently approved, rejected with a recorded reason, or archived. A moderator uses **Reject package** when the draft is unsuitable. The rejected record stays immutable and visible with its reason; the author uses **Create new version**, corrects the content and obtains fresh independent approval. Historical answers retain the exact package against which they were submitted.

Enter a descriptive title, version label, question, maximum mark, examination date, course outcome and Bloom level. The course-outcome field is a label, not a claim that the software has measured CO attainment. The academic module provides separate, independently approved grading/exam/course/semester, outcomes and cumulative plans. CO attainment uses declared question weights, student threshold and cohort denominator; it is never inferred from this single package label. Follow docs/ACADEMIC.md.

Each criterion has a stable ID, label, positive maximum, required concepts and macro-dimension. Optional rich criteria add exactly five level descriptors, accepted alternative answers and critical-error descriptions; optional evidence citation metadata records author, source title, URI, locator, version and license. These fields are immutable with the approved package. The criterion maxima must sum to the question maximum. A criterion ID should remain recognizable to the teacher; for example, C1 for definition, C2 for mechanism and C3 for example. Do not split a rubric merely to obtain a preferred fuzzy score.

Example question: Explain a stack, its main operations and one application. Maximum: 10. C1 definition has 3 marks, C2 operations has 4 marks and C3 application has 3 marks. Concepts may include last in first out, push, pop and undo. The real marking scheme must include valid alternative explanations and acceptable terminology; literal keyword presence is not sufficient evidence of understanding.

For each evidence record enter a unique ID, source title, verified text and effective date. Only authorized text effective by the assessment date is eligible. The teacher must inspect the extracted passage for correctness and copyright or access restrictions before approval. Do not paste a whole textbook when a short authorized passage is sufficient. Scanned-answer upload and OCR are provided in the ingestion module. Original answer pages are retained and a human verifies transcription before grading. Evidence passages in a package still require faculty selection and verification; answer OCR is not an automatic licensed curriculum-source ingestion service.

Open the advanced fuzzy configuration section to inspect the five linguistic triangles, the complete 5 by 5 rule table, bootstrap count and binary dimension hierarchy. The application saves explicit defaults when no custom values are supplied. The moderator approves this exact immutable content; a separate database approval envelope binds the content digest to that decision. A client-supplied teacher_approved flag cannot grant approval.

The independent moderator checks question clarity, total marks, alternative valid answers, outdated sources, missing concepts, rubric ambiguity and the mapping of criteria to dimensions. Approving an invalid rubric does not make it scientifically valid. The software enforces structural constraints; the teacher supplies the disciplinary judgement.

Exercise: try to save a 10-mark package whose criteria total 9. Try an evidence date later than the assessment. Try duplicate criterion IDs. Each must be rejected or explicitly prevented from being used. Then correct the package, approve it under a different account and inspect its stored digest.

## 8 Submit single answers and batches

The operator selects an approved package and enters a candidate code and answer. Typed input and human-verified transcription are supported. If an answer originated on paper, compare the transcription with the script, correct OCR errors and mark it as verified before submission. For diagrams/mixed answers upload the original with the corresponding input kind. Reviewers inspect the retained page image and enter criterion marks; the text-only worker is blocked for these responses. Manual diagram grading is fully part of review/moderation/release, while optional local vision observations remain advisory.

A submission uses an idempotency key so retrying the same request cannot silently create multiple answers. There can be only one nonwithdrawn answer for a candidate and package. Correct an intake or transcription error by following this exact workflow:

1. Sign in as operator, open the incorrect case and withdraw it with a specific reason. Only an unadjudicated record can be withdrawn; released results use appeals.
2. Reopen the withdrawn case and select **Create corrected replacement**. The package must still be approved and the course unpaused.
3. Enter the **Corrected complete answer**, select **Answer source**, verify any transcription against the original and enter **Correction reason**. Candidate and package remain fixed.
4. Select **Submit corrected replacement**. A new response begins at submitted; the original remains withdrawn with its previous answer, attempts and reviews intact. The GUI supplies a new idempotency key for this correction.
5. Use **Inspect original** or **Inspect replacement** and the correction-history table to verify the link and reason. Open the new response, enqueue it if required, and perform fresh reviews, moderation and release. No old mark is carried forward.

If the replacement itself has an intake error, withdraw and replace that latest record; retain the complete chain. Do not change the candidate code or create an unrelated package to evade a duplicate error. A candidate-allocation mistake and a genuinely defective marking package require separately authorized reassignment or reassessment procedures; this correction action does not change either identity or question.

Use the CSV import screen for a batch. Download or inspect examples/answers.csv. The schema, encoding and preview are explained beside the form. Quote answers that contain commas or line breaks. The import is transactional: an invalid row must prevent a partially accepted batch. Fix the indicated error in the source file and retry. Save an untouched copy of the approved batch as examination evidence outside the application.

Do not put passwords, names, email addresses, phones or other identifying information inside answers. Automated identity checks can catch common patterns but cannot certify de-identification. The operator remains responsible for inspecting input before local-model processing.

After submission, queue evaluation. Watch status change from submitted to queued, running and awaiting review, or failed. A failed model call is not a zero mark. Read the recorded reason, fix the underlying issue and retry if permitted. Earlier attempts remain in the trace.

## 9 Understand the machine result

The analytic mark is the sum of criterion maxima multiplied by expected satisfaction over five levels: 0, 0.25, 0.50, 0.75 and 1. A valid probability vector sums to one. Out-of-range, missing and nonfinite values are rejected. The model cannot directly choose the official final total.

The fuzzy mark is a separate diagnostic obtained from macro-dimension distributions and rule aggregation. The raw Degree of Certainty reports fuzzy support for a label. A support of 0.8 does not mean an 80 percent probability of a correct grade. The ordinary machine trace leaves calibrated probability unavailable. A separately registered, independently approved and provenance-compatible governance asset can provide a calibrated research advisory through **Calibration & monitoring**. That advisory never changes the mandatory faculty review or official release rules.

The machine trace records criterion observations, answer spans, cited evidence, selected passages, controlled views, CNFNs, match values, fired rules, diagnostic flags and version information. An exact citation establishes only that a passage exists. The optional separately pinned local semantic model supplies an advisory support/contradiction verdict; model failure or unsupported verdict withholds machine marks. Faculty still checks semantic correctness. See docs/MODEL_VALIDATION.md for activation and measured-validation requirements.

The demonstration provider is labeled prominently. It is a lexical software fixture, not a substitute for an LLM and not a publishable grading baseline for claims about reasoning. Use it to test workflow, not academic correctness. The local-model provider remains a suggestion system even when every schema test passes.

High model disagreement, missing evidence, unsupported content, suspected prompt instructions embedded in an answer and unvalidated settings trigger human review. Uncertainty changes the workflow; it does not justify reducing the student's academic mark. Do not confuse a missing answer with a service failure. A genuinely blank submitted answer is handled by the declared examination policy and faculty, while a network failure must preserve an ungraded status.

## 10 Faculty review moderation and release

Reviewer one opens an assigned course response. Before saving the independent review, the GUI conceals the machine suggestion and other reviewers' scores where required for blinding. The reviewer reads the question, rubric, answer and evidence, assigns marks, checks the criterion sum and records clear feedback. A reason is mandatory for an override or special decision.

Reviewer two repeats the process independently. A second review from the same account does not satisfy the two-marker requirement. The moderator then inspects both reviews and the machine trace, resolves disagreements, enters the adjudicated mark and records the reason. Academic judgement remains with the moderator; averaging two marks automatically is not the same as adjudication.

A separate release authority reviews the adjudicated result and publishes it. Only published results appear in the final marks and released feedback reports. Provisional reports are visibly distinct. Queued, failed, awaiting review and merely adjudicated answers cannot silently enter the official marks file.

Exercise: grade a demonstration response 6/10 as reviewer one and 8/10 as reviewer two, then adjudicate 7/10 with a written rationale. Attempt release from a reviewer account and verify rejection. Release under the designated role. Export final marks and confirm the released 7/10 appears while the two reviewer marks and machine suggestion remain in their own reports.

Do not change a package simply because a machine or reviewer result is inconvenient. A genuine rubric defect requires a new approved version and a documented reassessment decision. The record should explain which students were affected and how consistency was restored.

## 11 Appeals withdrawal and operational interruptions

Record an appeal against a released response with its reason. The appeal is an attributable workflow event. The two reviewers submit new independent reviews for the appeal cycle. A new independent moderator (the training account moderator2) then considers the original answer and prior decisions, records the resolution and, where appropriate, a revised mark. A revised adjudication must pass release again before it becomes the current official mark. An export downloaded before the appeal remains an historical file; recipients must receive the revised release through the department's normal correction process.

Withdrawal is a recorded administrative action, not deletion. State-changing operations must preserve the historical machine and faculty evidence. Do not delete rows using a database viewer. An operating-system administrator can technically alter local files; the audit chain is tamper-evident application evidence, not protection against a privileged administrator who rewrites the entire database and all backups.

The **Release history** report retains every actual release across an appeal. While a new appeal is pending, its previous latest release is labeled under_appeal; after a revised release, that earlier row is superseded and the new release is current. Use **Marks** for the current official released subset. Do not add historical release rows together.

If the worker stops, submitted and queued records remain stored. If a lease expires after an interrupted evaluation, use recovery and then retry. An older worker must not overwrite a newer result. If the database is unavailable, the application must not acknowledge a completed grade change. Refresh the record after an error before repeating a consequential action.

A course pause is a stop control. It suspends evaluation or release according to the implemented policy and leaves existing evidence readable. Record why the pause was applied. Test this behaviour before using it during a real incident. No automatic acceptance path exists in this release, so a pause is not a replacement for faculty review.

## 12 Source code map and data flow

| File | Student responsibility |
| --- | --- |
| certigrade/service.py | Transactions, permissions, sessions, assessment lifecycle and audit |
| certigrade/schema.sql | Tables, constraints, indexes and immutable-record protections |
| certigrade/web.py | HTTP boundary, cookies, CSRF, JSON limits and download responses |
| certigrade/engine.py | Evidence retrieval, evaluator contracts, provider calls and replay |
| certigrade/fuzzy.py | CNFN construction, exact match calculation and fuzzy inference |
| certigrade/reports.py | CSV, JSON, XLSX and printable PDF generation |
| certigrade/static/app.js | GUI actions, forms, state and result views |
| certigrade/static/extension_ui.js | Academic plans, OCR originals, candidate portal and MFA forms |
| certigrade/static/v13_ui.js | Allocation, issue investigation, calibration and outbound-delivery GUI |
| certigrade/academic.py | Approved academic policies, roster, CO/PO/PSO, survey and cumulative calculations |
| certigrade/ingestion.py | Original files, page integrity, bounded OCR and verified transcription |
| certigrade/integrations.py | Candidate capabilities, appeal intake and immutable ERP export batches |
| certigrade/workflow.py | Independent allocations, recusals, issue holds and investigation exclusions |
| certigrade/governance.py | Approved reference revisions, calibration assets, monitoring and advisory checks |
| certigrade/delivery.py | Verified contacts, durable outbound jobs and HTTPS/TLS SMTP transports |
| certigrade/security.py | Encrypted MFA enrollment and replay-resistant authentication |
| certigrade/*_schema.sql | Extension tables, indexes, immutable history and database constraints |
| certigrade/static/style.css | Layout, focus visibility, readability and print behaviour |
| certigrade/__main__.py | Setup, demo, worker, serving, integrity and backup commands |
| experiments/run.py | Offline evaluation and calibration experiments |
| tests | Reproducible regression tests and expected failure cases |

The browser sends JSON to the WSGI application. The HTTP boundary authenticates the session and checks the CSRF token. Service methods validate permissions and inputs inside database transactions. Enqueueing inserts a persistent job. The worker claims the job, performs inference outside the write transaction and saves its result only if it still owns the lease. Human decisions are separate records. Report builders apply the same course scope and release conditions as the GUI.

A student should be able to follow one answer from its input form to the response row, job, machine result, reviews, adjudication, release and export. Never add a new GUI button without an implemented server action, input validation, permission rule and test for its unauthorized use.

## 13 Database setup and inspection

The init and demo commands create the schema; students do not need to enter SQL statements by hand. View the exact schema with the command below. The packaged schema is authoritative when this description and a table name differ.

```bash
python -m certigrade schema
python -m certigrade --db data/training.sqlite3 check
```

The schema separates users, sessions, course memberships, assessment versions, answers, grading jobs, review decisions, appeals, policy and audit history. Foreign keys protect references. Numerical marks require finite values within the approved maximum. Unique constraints protect identifiers and idempotent submissions. Immutability protects source and machine history; corrections append a new decision or version.

For learning, open a disposable backup with Python's sqlite3 module or a trusted database browser. Select rows; do not update the running database. The application may use WAL files in addition to the main database file. Copying only the main file while the application is running can lose recent changes, which is why the backup command uses SQLite's backup API.

Example read-only inspection on a disposable copy:

```python
import sqlite3
con = sqlite3.connect('file:data/training-copy.sqlite3?mode=ro', uri=True)
print(con.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall())
print(con.execute('PRAGMA integrity_check').fetchone())
con.close()
```

An integrity check establishes structural consistency, not the correctness of marking decisions. The audit verification and workflow tests serve different purposes. Retain all three kinds of evidence.

The supplied `check` command opens an existing application database read-only, verifies the expected schema/version, runs SQLite integrity and foreign-key checks and verifies the local audit chain. A missing or foreign database fails; the command does not create or repair it. A valid hash chain still cannot detect replacement of the entire database without a separately retained trusted checkpoint.

New databases use schema version 4, which includes the complete version 1.3 extension tables and constraints. If students already used an earlier schema version 1, 2 or 3 package, stop the web, grading worker and optional delivery worker, keep the earlier source directory and run:

```powershell
.\.venv\Scripts\python.exe -m certigrade --db data\training.sqlite3 upgrade --backup data\training-before-v4.sqlite3
.\.venv\Scripts\python.exe -m certigrade --db data\training.sqlite3 check
```

Use a fresh backup filename. On Linux replace the executable with `.venv/bin/python` and use forward-slash paths. The upgrade verifies a backup before migrating; it preserves IDs, existing attempts, reviews, decisions and audit events. Start the revised web and worker only after successful verification. For rollback, restore the backup to a new path and use the earlier source release against that restored path. Do not delete migration tables or manually rewrite a schema version. The operations runbook gives the service-maintenance sequence.

## 14 Reports and export use

| Report | Purpose and interpretation |
| --- | --- |
| marks | Current released marks only; the official result subset |
| provisional | Pending machine and workflow information subject to role and blinding |
| feedback | Released feedback for controlled distribution |
| moderation | Independent reviews and adjudication evidence |
| appeals | Appeal reasons, progress and resolution |
| evidence | Evidence references and permitted provenance |
| workload | Course processing and review workload |
| audit | Authorized event history and chain information |
| package | Assessment and rubric version records |
| research | Permitted de-identified research fields |
| errors | Failed jobs and operational exceptions |
| summary | Per-package counts and statistics of currently released marks |
| criterion | Individual human-review criterion marks, cycles and reviewer identity under role/blinding controls |
| release_history | Actual release events labeled current, under_appeal or superseded |
| academic_exam | Approved exam totals, selected questions, grade and explicit incomplete/absent/exempt states |
| academic_course | Approved weighted assessment totals and course grade points |
| academic_semester | Approved course-credit calculation and semester grade-point result |
| academic_co | Exam CO aggregate using declared student/cohort thresholds and denominator |
| academic_co_detail | Candidate-level CO contribution and inclusion detail |
| ingestion_register | Original document kind, hashes, OCR and verified-response status |
| transcription_audit | Attributable original/draft/verification history |
| integration_outbox | Immutable ERP export batches, current/stale state and acknowledgement history |
| candidate_requests | Candidate appeal requests and staff dispositions |
| academic_outcomes | Approved CO-to-PO/PSO mappings, direct/indirect components and combined attainment |
| academic_survey | Approved and pending indirect survey evidence, counts and references |
| academic_cumulative | Credit-based cumulative grades with explicit repeat-course policy and incompleteness |
| workflow_assignments | Current-cycle allocations, due dates, completion and workload history |
| workflow_conflicts | Scoped prospective recusals and recorded conflict reasons |
| workflow_issues | Response/package holds, affected cases and independent dispositions |
| governance_assets | Immutable approved calibration assets, target, provenance and status |
| governance_labels | Faculty reference revisions, target-specific critical-error labels and approval |
| governance_monitoring | Monitoring windows, eligible denominators, coverage/error and pause decisions |
| governance_quickchecks | Assigned advisory checks, evidence and role-permitted outcomes |
| delivery_outbox | Durable ERP/email jobs, payload references, states and receipts |
| delivery_attempts | Transfer attempts, failures, uncertainty and recorded outcomes |

There are 35 report types, each offered as CSV, XLSX, JSON or PDF where the role is authorized: 140 report-format combinations. Select the course in the GUI, open **Reports**, select the relevant card and its format button. Academic reports additionally require the matching approved plan; the Academics guide explains the calculation inputs. XLSX contains a Records sheet and a Metadata sheet. JSON is the canonical lossless record with metadata. CSV is a flat interchange format: null becomes blank, spreadsheet-sensitive text is protected, and not every metadata item is embedded. Retain the paired JSON for research or archival use. PDF is a human-readable rendering.

The summary mean, minimum, maximum and population standard deviation use only currently released marks in the particular question package. No released marks means null statistics, not a zero mean. One released mark gives standard deviation zero. Counts distinguish pending, released and withdrawn records; because correction originals are retained, the response count is not automatically a unique-candidate count. The criterion report contains reviewer marks. A moderator enters a total and cannot be assumed to have assigned final criterion marks that do not exist in the database.

Formula-like text in CSV is neutralized before spreadsheet opening, including after leading whitespace/control characters. XLSX text is stored as text, not as executable formulae. Excel exports reject cell text exceeding 32,767 UTF-16 code units, worksheet-size limits or control characters that XML cannot represent. Exact large numeric values may be stored as text to avoid Excel's precision loss. The exporter does not silently truncate or discard text.

PDF export checks font glyph coverage and script support. Set CERTIGRADE_FONT to an installed, approved TrueType font if needed. Missing glyphs, unsupported right-to-left layout and unsupported complex-script shaping produce a clear error; use JSON, CSV or XLSX for such content. Installing a font alone does not prove Marathi/Hindi shaping is readable. These are explicit format boundaries, not a claim that every Unicode script works in PDF with the default dependencies. Protect all downloaded files as assessment records.

Export exercise: generate all four formats for one authorized report. Open CSV in a text editor, XLSX in Excel or LibreOffice, JSON in a text editor and PDF in a PDF reader. Verify row count, candidate code, maximum mark, final mark, status and Unicode text. Try the same URL from an unassigned account. Downloading a link must not bypass authorization.

Academic reports calculate only their explicitly approved policies. CO attainment uses traceable declared question allocations. PO/PSO reports use approved CO mappings, explicit direct/indirect weights and independently approved survey counts. Cumulative reports use stored semester order, stable course identities and the declared repeat-attempt policy. These mechanisms do not infer mappings or certify accreditation compliance. Missing or unreleased required marks are shown as incomplete, not zero. There is no fabricated fairness or grading-accuracy conclusion.

Report requests are audited with their authorized scope and row count. A successful request or “download started” message does not certify that the file was saved or opened. Check the browser download result and inspect the actual artifact; an unsupported format/font can fail after the request event is recorded.

Reports use the complete authorized course/plan scope. The response GUI uses bounded server pages and detail retrieval; reports are independent of the current page. Auxiliary lists and exports still need realistic memory/latency measurement. A small synthetic demonstration does not establish capacity for thousands of long answers and scanned documents.

## 15 Mathematical laboratory

Start with a three-criterion, ten-mark rubric. Give each criterion a five-element probability vector and compute its expectation manually. For example, probabilities [0, 0, 0.2, 0.6, 0.2] have expected satisfaction 0.75. A four-mark criterion therefore contributes 3.0 marks. Repeat for all criteria and compare the sum with the engine analytic mark.

For a standalone numerical exercise collect seven controlled-view satisfaction values for one macro-dimension, as in the source worked example. The executable application uses three explicitly frozen prompt views; do not report a live seven-view experiment unless you implement and freeze that change. Fix the random seed and bootstrap 1000 means. Compute their standard deviation. The triangular CNFN uses the original mean as its centre and two bootstrap standard deviations on either side, clipped to the unit interval. Identical views produce a singleton. A singleton is a legitimate edge case and must not cause division by zero.

The primary Degree of Match is the greatest common membership between the fact triangle and a linguistic triangle. The exact implementation evaluates all relevant vertices and line intersections rather than relying on a coarse grid. Independently test identical triangles, disjoint supports, shoulders and singletons. Area-normalized values are saved under different names because their denominators have different meanings.

Each rule takes the minimum of its antecedent supports. Rules sharing a consequent combine using maximum. The final support vector yields the label, maximum support, ambiguity margin and height-weighted fuzzy mark. A tie or missing support is a reason for review. A complete table is structurally necessary but does not prove educational validity; teachers must review the proposed rule semantics.

The provided default hierarchy is an explicit implementation choice. Macro-dimension order and rule table must remain fixed for a frozen experiment. Changing the tree, label sets or default table creates a new model version. Do not tune any of them by inspecting the final test set.

Conformal intervals use the order statistic at ceil((n+1)(1-alpha)). When that rank is greater than the number of calibration residuals, the correct conservative bounded interval is the entire mark range. Taking only the largest observed residual would produce an unjustifiably narrow interval. Interpret coverage as marginal under exchangeability, not a guarantee for each answer or subgroup.

## 16 Live local model laboratory

Complete the demonstration workflow before installing a model. Obtain the department's chosen Ollama model, record its exact model identifier and digest, and run Ollama on the permitted local endpoint. Read the actual engine configuration in docs/OPERATIONS.md. Environment variables are read by the worker process, so restart the worker after changing them.

Keep names and candidate identifiers out of model prompts. The provider receives question, rubric, selected evidence and de-identified answer content. Treat the answer as untrusted data, not a new system instruction. The evaluator has no tool-execution authority. Invalid JSON, wrong criterion IDs, bad probability vectors and unsupported citations must fail into review rather than become marks.

Run at least ten teacher-inspected answers through the live integration first: fully correct, fully incorrect, partial, terse correct, verbose irrelevant, valid alternate terminology, contradictory, blank or missing, evidence-insufficient and prompt-injection attempt. Compare the raw structured responses, selected evidence and criteria against teacher expectations. These ten are smoke tests, not validation data for an accuracy claim.

Repeated calls from one model are correlated. Different prompt views are a robustness device, not seven independent examiners. Store prompt settings and outputs. Replaying deterministic post-processing can reproduce the saved decision; a fresh model generation can differ even with the same apparent model name. The code records this limitation rather than promising exact external regeneration.

## 17 Experimental work and novelty evaluation

Use docs/EXPERIMENTS.md as the detailed experiment workbook. It provides the CSV contract, synthetic exercise, frozen calibration pipeline, metrics and comparison procedure. Students must first reproduce the synthetic pipeline and then replace synthetic rows with authorized, double-marked, adjudicated observations.

Separate development, calibration and final test data by student or another defensible grouping. Detect duplicate answers across partitions. Choose a single mark target, such as the fuzzy mark, before fitting calibration. Do not fit against one mark and report intervals for another. Never call fitted diagnostic support an empirical correctness probability without labels for the declared correctness event.

Compare declared baselines and ablations on identical frozen examples. At minimum compare human disagreement, a transparent lexical baseline, a single LLM view, multiple-view analytic aggregation and the fuzzy aggregation. A RAG ablation must change retrieval while preserving the remaining settings. Evaluate MAE, RMSE, agreement, within-tolerance correctness, calibration, deferral and error at different coverage levels. Report speed and failure rate separately from accuracy.

The possible contribution is the evaluated integration of curriculum evidence, fuzzy uncertainty, calibration and accountable review. Integration alone does not establish novelty, patentability or journal suitability. Conclusions must follow the observed experiments, and negative results must be retained. No synthetic result supplied in this package is evidence of a new scientific contribution.

## 18 Student work allocation and completion evidence

Assign ownership but require cross-review. One student can own assessment and database transactions, another GUI and reports, another model and fuzzy engine, and another experiments and test automation. Each student must still execute the entire workflow and explain one result trace without assistance.

Milestone one is installation and a complete synthetic release-and-appeal workflow. Milestone two is a verified rubric and locally running provider. Milestone three is an approved dataset and independent annotation. Milestone four is frozen experiments and an error analysis. Milestone five is a faculty-observed pilot, restore drill and documented limitations. The dates depend on faculty availability and dataset approval; do not invent completed milestones.

For every milestone retain the source version, test report, command log, relevant screenshots, failures and fixes. Before review, another group member should reproduce the result on a clean environment. A screen recording alone does not replace source, data schema and test evidence.

## 19 Troubleshooting

If the browser cannot connect, check that the serve terminal is running and the URL uses the same port. If login fails, read the locally generated credentials file, confirm the database path and distinguish an inactive account from a wrong password. Do not paste the credentials into a chat or report.

If all usable administrator passwords are lost, stop web and both workers. The authorised operating-system administrator runs the following against the correct existing database; it prompts for the new password twice and records an audited recovery reason. Never include the password itself in the command line, transcript or project report.

```bash
python -m certigrade --db data/pilot.sqlite3 password-reset --username NAME --reason "Approved account recovery"
```

Use the installed virtual-environment Python executable on the target operating system. The reset revokes sessions; it does not silently disable MFA. Follow the separate MFA recovery procedure in SECURITY.md when required. Ordinary staff who still have access should use **Password**, and an authenticated administrator can reset another account through **Administration**.

If the queue does not move, check that the worker uses the same database file and that the course is not paused. If an in-progress job remains after a crash, wait for its configured lease to expire and recover it through the permitted action. If PDF export fails, confirm ReportLab is installed in the same virtual environment used to launch the server.

If a CSV fails, check the exact header, UTF-8 encoding, quoted multiline cells, candidate uniqueness and approved package. If a package cannot be approved, use a different authorized moderator account. If release fails, check that two distinct reviews and independent adjudication exist and that there is no unresolved appeal or pause.

If a second independent demonstration database refuses to start because credentials already exist, specify another new credentials path using `demo --credentials data/demo2_credentials.json`. Keep the first database and its credentials together; do not delete the first credentials file to work around the warning. If a corrected answer is rejected as duplicate, use the withdrawn original's **Create corrected replacement** action.

If the local model is unavailable, confirm its endpoint and model ID directly before restarting the worker. Do not substitute demonstration results for a failed live run. If a fuzzy result looks wrong, save the full trace and compare probabilities, criterion maxima, dimension grouping, primary DM version and rule order before changing the code.

## 20 Added workflow laboratory

Complete the following in a disposable training database after the core release exercise. docs/GUI.md provides the exact screen and button names. The separate module guides contain forms, payloads, policies and expected outcomes.

1. Install the ingestion prerequisites. Upload a synthetic PNG and scanned PDF as operator, run OCR, correct a deliberate OCR error and compare every line with the retained original before verifying. Check the document hash, OCR confidence, operator and resulting response link. Reject an unknown document type and a stale edit.
2. Upload a diagram or mixed answer. Reviewers inspect its pages and mark every rubric criterion independently. Verify that the text worker cannot process this case, and that release still requires moderation. Download the original only with an authorized account.
3. Read docs/ACADEMIC.md. Author a synthetic grading policy and have a different moderator approve it. Build an exam using approved question packages, then a roster with present, absent and exempt examples. Approve roster changes before reporting. Complete one all-questions group and one best-of group and calculate the expected percentage manually.
4. Add weighted exam components to a course and course credits to a semester. Export exam, course, semester, CO and candidate CO-detail reports. Remove one required release through an appeal and verify totals become incomplete rather than silently using the previous release.
5. Read docs/INTEGRATIONS.md. Issue a short-lived candidate token, open the candidate view, inspect only that candidate's current released results and lodge an appeal request. Staff must verify identity and record the disposition; a request alone does not revise a mark. Revoke the token and confirm access fails.
6. Create an ERP export batch, retrieve its exact content and record the receipt only after a controlled external-import exercise. Open an appeal affecting one source result: the old batch must become stale and its fetch/acknowledgement must fail. After fresh review and release, create a new batch.
7. Enable MFA following docs/SECURITY.md. Protect the external key backup. Test wrong/expired/reused OTP, ordinary sign-in, the documented local administrator recovery command and account disable. Repeat with two course memberships and verify bounded response pages never bypass course scope.
8. Author a new immutable package with rich rubric descriptors, optional hybrid retrieval and semantic verification as described in docs/MODEL_VALIDATION.md. Run the real-model harness only against the installed pinned models. A missing model is a failed integration check; do not replace its result with demo output.

9. Create an outcomes plan with explicit CO-to-PO/PSO mapping and direct/indirect weights. Record survey counts and obtain independent approval. Manually compute one combined attainment value, then revise a survey and confirm the pending revision makes dependent output incomplete until approved.
10. Create a cumulative plan across semesters, map repeated course attempts to stable course keys and compare latest/highest/all-attempts policies on a synthetic example. Missing releases and unresolved appeals must remain explicit.
11. Use docs/WORKFLOW.md to assign all independent responsibilities, record due dates, propose and independently approve a mandatory-assignment policy, and verify an unassigned reviewer is blocked. Declare a conflict before participation. Open a response-level and package-wide issue, investigate using a separate moderator, and confirm releases are withheld and investigator/marker independence persists.
12. Use docs/GOVERNANCE.md to practice the reference and asset workflow with the supplied synthetic test harness. For authentic research, use actual pinned-model outputs, separate target-specific critical-error labels, approved faculty references and disjoint cohorts. Correct one reference by appending a replacement revision, verify old assets become ineligible and build a new approved fit. Inspect an advisory and monitoring window without treating it as an official mark.
13. Use docs/DELIVERY.md to configure only an approved test endpoint/recipient. Register a verified contact, queue/cancel a notification and inspect its audit. Test retryable and ambiguous delivery using the local harness. Authentic email and ERP acceptance require the institution's actual SMTP service and an ERP bridge implementing the documented request/receipt contract.
14. Reject an unsuitable draft question package with a moderator reason. Create and approve a corrected version and verify the rejected record still exists. Conduct the offline password-reset drill on a disposable database and verify old sessions cease working.

Run tools/verify_extensions.py, tools/verify_v13.py and tools/verify_use_cases.py after the prerequisites are installed. Retain its evidence JSON alongside the unit, baseline report and browser results.

## 21 Completion boundary

Version 1.3 supplies scanned-answer OCR with human verification; retained diagram pages for independent faculty grading; candidate access and appeal intake; immutable ERP exchange batches; exam/course/semester, CO, PO/PSO survey and cumulative calculations; rich rubrics; optional hybrid retrieval and local semantic checks; MFA; response pagination; assignments and recusals; source/assessment issue holds; approved calibration and monitoring advisories; and optional queued HTTPS ERP and TLS SMTP delivery. The 126-case ledger names supported paths, residual scope and acceptance requirements.

Calibration ACCEPT and QUICK_VERIFY are advisory classifications, never automatic official acceptance or release. Monitoring can suspend an asset and pause processing under its approved policy. These controls do not establish live-model accuracy, representative cohorts or exchangeability. The optional network adapters provide a complete application-side contract, but the actual VCET ERP must implement or be connected through a tested bridge with correct institutional field and receipt mapping; SMTP delivery requires the approved account and endpoint. No external delivery is claimed from mocked transport tests.

Automatic arbitrary diagram interpretation, guaranteed handwriting recognition, institutional SSO, SMS, complex-script PDF shaping and multi-host high availability remain outside this implemented deployment scope. Browser execution, actual model validation and institutional acceptance are separate gates wherever the current evidence still records them as pending. No finite catalogue or test suite establishes every possible future use case or a defect-free system.

Before real use, the department must confirm marking policy, role assignments, data retention, deployment security, backup ownership and acceptance on representative answers. The supplied test evidence establishes only what was actually exercised in the development environment. Keep the application in supervised use until the institution accepts the measured behaviour.
