> Historical foundation document retained from version 1.3. Read STUDENT_IMPLEMENTATION_V14.md and DISSERTATION_TRACEABILITY_V14.md for version 1.4 changes and current verification.

# GUI operation guide — version 1.3

The GUI is the working application served by `python -m certigrade --db data/training.sqlite3 serve`. It uses the same database transactions, permissions and validation as the API. Create the disposable demonstration database using the main handbook before practicing. Production setup uses the separate operations instructions.

## Navigation and permissions

Sign in with the account for your assigned role. An optional **Authenticator code · if enabled** field accompanies the password. Staff never choose their own role after signing in. **Course scope** limits the visible working course. Tabs are role dependent. The administrator manages accounts and access; the administrator does not receive student answer content or grading privileges.

| GUI area | Purpose |
| --- | --- |
| Overview | Counts of responses matching the current server filters and assessment readiness |
| Question packages | Immutable question, rubric, evidence and inference configuration versions |
| Submissions & review | Intake, response correction, independent criterion awards, moderation, release and appeals |
| Academic plans | Approved grading policies, exam/course/semester structures, PO/PSO mapping, surveys, CGPA and attendance |
| Originals & OCR | Original PDF/PNG/JPEG, page inspection, draft OCR and verified transcription |
| Candidate portal & ERP | Scoped candidate tokens, appeal intake, inbox and tracked release exports |
| Reports | Role-authorised report downloads in CSV, XLSX, PDF or JSON |
| Assignments & issues | Independent staff allocations, deadlines, recusals and assessment holds |
| Calibration & monitoring | Approved faculty reference labels, calibration assets, advisory checks and monitored windows |
| Outbound delivery | Verified email contacts, queued ERP/email work and delivery attempt history |
| Governance | Processing pauses and permitted audit activity |
| Administration | Identity and course membership management |

## Question, rubric and model configuration

The owner selects **Question packages → Create question package**, enters the question and maximum mark, adds rubric criteria whose maxima sum to the total, and supplies permitted reference excerpts with effective dates. Saving creates a draft; a separate moderator uses **Inspect → Approve package**. If the draft is unsuitable, the moderator uses **Reject package** and records the reason. The rejected immutable record remains archived with its decision and reason. The author opens it and uses **Create new version** to correct it; rejection is not silently overwritten.

Each criterion also has **Criterion detail (JSON, optional)**. The optional keys are `level_descriptors` (five strings, Incorrect through Excellent), `acceptable_alternatives` and `critical_errors` (string arrays). Evidence has an optional `citation_metadata` object with author, title, URI, locator, version and license strings. These values are part of the immutable package.

**Retrieval and semantic verification** expands an optional model-configuration JSON field. See the model adapter guide for `retrieval` and `semantic_verification` examples, exact digest configuration and live tests. An empty object retains the ordinary BM25 route. Creating a revised package preserves existing advanced fields. Configure installed local models before enabling an adapter; unknown or failed verification must not become an unsupported machine award.

## Typed answers, search and assessment

The operator uses **Submissions & review → Submit answer** or **Import CSV**. The initial typed answer is retained exactly. A transcription must be confirmed as checked. To correct an incorrect intake, withdraw it with a reason, then use **Create corrected replacement** on the withdrawn case. The original and replacement stay linked.

Responses are paged by the server. **Previous page** and **Next page** show the total number of matching records. Typing in the search box narrows the loaded page immediately. Press Enter or **Search all records** to search candidate codes across the whole authorised database. Status selection and course scope are also server filters. The overview counts describe those current filters. Clear search and select all statuses for a complete course overview. Linked original/replacement cases can be opened even when they are outside the current page.

For typed or verified text-only responses, **Enqueue assessment** sends the persisted job to the separately running worker. Independent reviewers may also assess without machine output. Each reviewer opens **Record independent review**, awards each approved criterion, supplies a rationale and candidate feedback, and saves. The total is calculated from criteria and checked again by the server. Two distinct reviewers are required. An independent moderator records the adjudication; a separate release officer publishes the result. Appeals require fresh reviews, a different moderator and a new release.

## Original scans, OCR and diagrams

1. The operator chooses **Originals & OCR → Upload original**. Select the approved package, pseudonymous candidate code, text/diagram/mixed content type and original PNG, JPEG or PDF. The GUI accepts files up to 8 MB; the server also enforces file, page and pixel limits.
2. Open **Inspect original**. The original SHA-256 checksum is displayed. Select each page and click **Show page**. **Download original** returns the retained original bytes.
3. For text, choose the installed Tesseract language such as `eng` or `eng+mar`, then **Run OCR**. This creates a draft. A processor or missing-language failure is displayed as a failure, while the previous draft remains intact.
4. Compare every original page with **Verified answer transcription**. Correct only transcription mistakes; preserve the candidate's answer and errors. For diagrams, supply the faithful text/diagram description needed for indexing and retain the original for grading. **Save transcription draft**, then reopen the document.
5. Check **I checked every original page**, then **Verify and submit**. If the document corrects a withdrawn response, enter its response ID and a correction reason. Verification creates the assessment response and immutable provenance link.
6. Open the assessment case. Reviewers can inspect the original pages from the case and review form. A diagram or mixed answer is routed to faculty review; the GUI offers no text-only assessment queue button and the server rejects that route. Independent faculty award the approved diagram criteria, followed by moderation and separate release.

Do not infer that OCR confidence measures grading correctness. Inside a review form, expand **Original answer pages · inspect without leaving this form**, select a page and choose **Show original page**. This inline preview preserves unsaved criterion marks and rationale. **Download attached original** retrieves the retained bytes. Elsewhere, explicitly opening another dialog replaces the current dialog contents.

## Academic plans and attendance

Use the full examples in `ACADEMIC.md`; the example values are not claimed to be VCET's approved policy.

1. The owner selects **Academic plans → Grading plan**, enters the actual grading policy JSON, and saves. The moderator inspects the full configuration and approves the plan.
2. **Exam plan** is a guided form for an approved grading policy and one question group. Add approved packages, unique question IDs and CO weights. Select all questions or best N. Use **Advanced plan JSON** for multiple groups and other supported configurations.
3. Open the exam plan as the operator. **Record roster status** sets present, absent or exempt with a reason. **Import roster CSV** accepts exact headers `candidate_code,status,reason`. The moderator inspects the entries and approves individually or as a pending batch.
4. An unanswered question must be recorded explicitly using **Record question status → Confirmed not attempted**, with a reason and separate approval. Use **Clear a previous not-attempted entry** to correct the declaration. Missing responses do not silently become zero.
5. The owner uses **Course plan** to select approved exam plans, component weights totalling 100, credits, optional component pass requirements and explicit exempt-component handling. The moderator approves it.
6. **Semester plan** selects approved course plans and the grading policy. Select **All authorised courses** to access cross-course plans where authorised. The moderator approves it.
7. In **Reports**, choose the matching approved plan in each academic report card. Exam, course, semester, CO summary and CO detail reports use that stored policy and approved attendance. The four export buttons are disabled if no suitable approved plan exists.

## Candidate access and appeals

An operator or release officer opens **Candidate portal & ERP → Issue candidate access token**. Select a course, a candidate who has an existing response, and validity in hours. The secret appears once. Verify the recipient's identity and share only through the institution's approved channel. Never paste the token into a URL. The staff table can revoke access with a reason.

The candidate uses **Candidate results portal** on the sign-in page, enters the token and selects **View my released results**. The portal shows only released decisions and permitted feedback, appeal request status and notifications. **Request appeal** creates an intake request. The token stays in page memory, is not saved in browser storage, and is cleared when the portal dialog closes.

The operator uses **Decide intake** to accept or reject a request with a reason. Accepting requires explicit identity confirmation and opens the formal appeal workflow. A result under appeal is withheld from the candidate portal until a new release. A stale request referring to an earlier release cannot be accepted as if it referred to the current release.

## ERP exports and notifications

The release officer chooses **Create release export batch**, a course, destination reference, CSV/JSON format and an optional package. The stored batch contains released results only. **Download batch** retrieves those immutable bytes. Import them through the institution's ERP procedure, then **Record delivery** with a receipt reference. Failed imports and retry states are retained. This manual acknowledgement records a human-confirmed import. Use the separate **Outbound delivery** section for a configured automatic HTTPS transfer. Do not manually acknowledge a pending batch while its transfer is being processed.

**Staff inbox** shows permitted notifications. **Mark read** records the current reader without erasing the notification. Candidate notifications are separate and accessible only using the scoped candidate token.

## Authenticator setup

The account **Authenticator** button starts setup when the administrator has configured the MFA encryption key. Re-enter the current password; add the displayed setup secret to a time-based authenticator; then enter its current six-digit code. Enabling or disabling MFA revokes active sessions. Sign in again with the password and a fresh code. The setup dialog does not store secrets in browser storage. Recovery requires the documented administrator command and audit procedure.


## PO/PSO attainment and indirect survey evidence

1. Finish and approve the grading policy and CO-mapped exam plans. As owner, open **Academic plans → Outcomes plan**. Enter title, version and approved policy. Each guided row has the PO/PSO ID, label, target percentage and one CO source with a positive mapping weight. Add a row for every outcome. Use **Advanced plan JSON** for multiple CO sources within an outcome; the complete structure is in `ACADEMIC.md`.
2. Enter direct and indirect weights totalling 100. Choose whether survey attainment uses actual respondents or the eligible population. Enter the minimum number of responses. These values must come from the institution-approved policy; example defaults are not VCET policy.
3. The moderator opens **Inspect plan**, reads the complete stored configuration and approves it. Course scope must permit all referenced plans.
4. The operator opens the approved outcomes plan and selects **Record survey evidence**. Enter eligible population, actual respondents, respondents meeting the documented threshold, evidence reference and reason. Counts must be consistent: attained ≤ respondents ≤ population. Do not enter percentages into count fields.
5. A separate moderator inspects the counts and source reference, then uses **Approve survey**. A revised survey creates a new revision requiring fresh approval. Unapproved or insufficient survey evidence remains incomplete; it does not become zero automatically.
6. In **Reports**, select the approved outcomes plan for **Academic outcomes** and **Academic survey**, then export any of the four formats. Inspect the direct, indirect and combined attainment, denominators and missing-evidence status before circulation.

## Cumulative grades, repeat attempts and stable course identity

1. Approve the grading, course and semester plans first. As owner, choose **Academic plans → Cumulative plan**.
2. Add semester plans in chronological order. Choose the approved repeated-course policy: latest attempt, highest grade point or all attempts. The first two require repeated attempts of the same academic course to have the same stable course key.
3. After selecting every semester, click **Fill course keys**. The form generates a mapping for every referenced course plan. Replace the provisional keys with institution-approved course identities. If course-plan IDs 12 and 31 are attempts of the same course, both must map to a stable key such as `DSGT-CS301`; different subjects must never share that key.
4. Check that every referenced course plan appears exactly once in the mapping. Save, independently approve and use **Reports → Academic cumulative** with the approved plan. Missing or withheld components remain visible as incomplete. This report does not invent grace marks, condonation or policy exceptions.

## Staff assignments, due dates and recusals

1. The administrator grants the required reviewers, moderators and release officers membership in the course. Use separate accounts for independent responsibilities. A second or additional moderator is needed for appeals and issue investigation.
2. The operator or owner opens a response and chooses **Assign responsibility**. Select first review, second review, moderation or release; choose an eligible staff member, optional due date/time and reason. The GUI converts local browser time to a timezone-qualified UTC timestamp. Saving is version checked. Clear the staff selection to explicitly unassign a responsibility with a reason.
3. Assign both independent review slots and the separate moderator/release officer. The server rejects conflicting assignments and ineligible staff. Assignments belong to a particular review cycle; an appeal needs fresh current-cycle assignments.
4. The owner opens **Assignments & issues → Set assignment policy**. Choose whether named assignments are mandatory. The proposal does not become effective immediately. The moderator reviews **Effective policy** versus **Proposed / approval**, then clicks **Approve assignment policy**. Existing explicit assignments constrain their stage even if the course policy otherwise allows eligible staff.
5. Staff use **Assigned responsibilities** to see due dates, pending/completed work and overdue tasks, then **Open assessment case**. The table is scoped by course and role; reviewers see their own allocations.
6. Before participating, a reviewer, moderator or release officer opens the response and chooses **Declare conflict / recuse** with a reason. This blocks their participation. A conflict discovered after participation must be reported as an assessment issue; a retrospective recusal cannot erase work already performed.

## Source problems, incorrect rubrics and assessment issue resolution

An issue may concern one response or an entire question package. Use **Report assessment issue** inside a case for one response. Use **Assignments & issues → Package-wide issue** when the question, approved reference source or rubric affects all answers. Enter the factual title and reason. The server holds affected marking/release and moves any affected released decisions into fresh appeal cycles so candidates and export consumers do not receive an invalid current result.

The issue opener is excluded from affected marking. An independent moderator uses **Investigate issue (excludes you from marking)**. The confirmation explains that viewing the full issue commits the investigator to an independent investigation role and permanently excludes that account from affected assessment decisions. After confirmation, reopen **Inspect issue** to inspect the full description and impact. This process keeps complaint wording out of a blinded marker's view.

The eligible investigator uses **Resolve issue** with a reason. **Dismiss issue after independent investigation** removes the hold but does not silently republish previous marks: affected appeals still need fresh reviews, moderation and release. **Confirmed error; use a corrected approved package** requires a different approved package in the same course and permanently blocks the affected old responses. Create a corrected package, obtain independent approval, then ingest and assess the original candidate answer under that corrected package. Keep the issue, original record and new record in the audit trail. Do not manufacture a corrected candidate answer or copy old marks across packages.

## Governed calibration, monitoring and quick verification

These controls implement a research advisory workflow. They do not automatically publish marks or remove any mandatory independent faculty role. A passed synthetic test or a stored approval does not prove live model accuracy.

1. Obtain actual live model results with complete pinned model/code/package provenance and two independent faculty reviews followed by adjudication. Demonstration model records are rejected as calibration evidence. Retain pseudonymous candidate identity consistently so one student or duplicate answer cannot leak across calibration, monitoring and test partitions.
2. As operator, open **Calibration & monitoring → Import faculty reference labels**. Enter a JSON array with `response_id`, `partition`, `critical_errors` with separate `analytic_mark` and `fuzzy_mark` values (each 0 or 1) and an explanatory reason for each row. Optional `result_id` selects a stored machine result; omitting it selects the latest successful stored result. The system copies actual stored faculty marks and decisions rather than accepting invented reference marks.
3. The moderator chooses **Inspect reference** and **Approve reference** for each eligible label. Labels must remain consistent with the current response cycle and provenance. Stale references cannot support a fresh fit. If a target-specific critical-error label was wrong, the operator uses **Correct reference**, records the correction reason and retains `replaces_label_id` in the prefilled entry. The correction must keep the same response/result/partition, creates a new immutable revision and needs new approval. Superseded references cannot be approved or reused. A pending correction invalidates assets depending on the old reference; register a new asset with the current approved reference census.
4. The owner chooses **Register calibration asset**. Select the exact approved question package, a title/version, the analytic or fuzzy target and all eligible approved calibration label IDs for that exact provenance. Do not select only favourable records; the server requires the complete eligible calibration census. Inspect every field of the calibration and monitoring policy before saving. At least 20 distinct candidates are required; these minimums are safeguards, not a claim that 20 is statistically adequate for the research question. Refer to `GOVERNANCE.md` for formulas and conditions.
5. The moderator opens **Inspect asset**, examines the full configuration and fit, then uses **Approve asset**. The owner or moderator may **Suspend asset** with a reason. **Activate asset** revalidates the registered evidence; it does not automatically resume a paused course.
6. An authorised nonblinded role uses **Calculate advisory**, enters the response ID and inspects the interval, calibrated value, provenance checks and advisory route. A missing, stale, suspended or incompatible asset yields full review without a supported calibrated recommendation.
7. For a current QUICK_VERIFY recommendation, the moderator can **Assign quick verification** to an eligible course owner. The assigned owner finds the entry in **Quick verification assignments**, inspects the actual rubric/evidence and uses **Record quick verification** to confirm or escalate with rationale and evidence. This separate immutable research check never releases an official mark. Blinded moderators do not see the research decision before their assessment gate allows it.
8. The owner/moderator uses **Run monitoring** with approved monitoring-partition label IDs. Inspect **Monitoring windows → Inspect monitoring** for eligible records, actual denominators, coverage, error rate and thresholds. A breach can suspend the asset and pause processing when configured. Investigate before resuming through the separately audited course policy.
9. Export **Governance assets**, **Governance labels**, **Governance monitoring** and **Governance quickchecks**. Empty reports mean no recorded evidence, not a validated system.

## Automatic ERP delivery and notification email

Server configuration and worker installation are prerequisites; see `DELIVERY.md`. The GUI never accepts arbitrary destination URLs or credentials. It uses a fixed administrator-configured HTTPS ERP endpoint and configured TLS SMTP service. The normal acceptance tests use local fakes and do not send messages to students.

1. First create the candidate response. The operator/release officer opens **Outbound delivery → Verified email contact**, selects the course and candidate, enters the address, confirms verified identity/address/authority, and records a reason. A stale revision must be refreshed before retry. **Revise contact** creates a new revision; **Disable contact** prevents further delivery through that mapping. Auditors see an address hash.
2. Candidate notifications are generated by supported release and appeal events. Choose **Queue notification email** and select a notification. The outbound body is a fixed minimal notice; it carries neither marks nor an access token. Queueing is an explicit staff action, not an automatic mass mailing.
3. For ERP, create a release export batch in **Candidate portal & ERP**. The release officer chooses **Outbound delivery → Queue ERP transfer**, selecting a pending batch. Only released records are included and the source is revalidated before and after the worker transfer. A changed or appealed source blocks delivery/acknowledgement.
4. Inspect **Outbound delivery jobs**. Queued work requires the separately running delivery worker. **Inspect delivery** shows attempts, recorded receipts, outcomes and staff events. `sent` means the configured transport acknowledged the operation; email transport acceptance is not proof the person read the email.
5. `retryable` means a recorded delivery failure; `ambiguous` means the worker cannot determine the external outcome. Reconcile the destination before **Retry delivery**, preserving the same idempotency identity. `blocked` requires correcting the source/recipient/authorisation and creating eligible new work. **Cancel delivery** applies before sending or to eligible failed work; an acknowledged or in-flight transfer cannot be recalled through this GUI.
6. Export **Delivery outbox** and **Delivery attempts** in the four supported formats. Real VCET ERP schema/receipt mapping, SMTP connectivity, identities and institutional acceptance remain deployment-specific checks.

## Report export and verification

All implemented report kinds are distributed across authorised roles; a single role will not see every report. Each visible report supports CSV, XLSX, PDF and JSON. Academic reports require an approved plan. Candidate-request, ERP-outbox, responsibility, issue, governance and delivery reports follow the selected course scope, including all authorised courses. PO/PSO outcome and survey reports require an approved outcomes plan; cumulative grade reports require an approved cumulative plan. Final marks and feedback contain released decisions only. The report request is audited; successful saving by the browser is outside that audit.

Browser rendering and download acceptance require a working Chromium runtime. Run `tools/browser_smoke.mjs` against a disposable seeded database as documented in the script. It imports `browser_extension_smoke.mjs` and uses `tools/fixtures/ocr_sample.png` to exercise original upload, page preview, real OCR, verification, academic configuration, roster and survey approval, PO/PSO and cumulative plans, candidate access, appeal intake, ERP receipt entry, verified contact registration and cancelled delivery queue entry, in addition to the existing review/release/appeal workflow and report downloads. Do not use this test on a production database.

The supplied HTTP transport tests exercise the same endpoints and permissions, but are not claimed to be a passed live browser run. The current runtime evidence is recorded in `artifacts/browser_verification.json`.
