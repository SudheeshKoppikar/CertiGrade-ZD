> Historical foundation document retained from version 1.3. Read STUDENT_IMPLEMENTATION_V14.md and DISSERTATION_TRACEABILITY_V14.md for version 1.4 changes and current verification.

# Faculty allocation, conflicts and assessment issues

This module supplies persistent faculty assignments, advisory due dates, prospective conflict declarations, independent issue investigation and source-correction holds. It is available from the Workflow workspace. Course membership and the server-side role remain authoritative; hiding a button is not the security control.

## Roles and separation

| Activity | Authorized role | Additional condition |
|---|---|---|
| Propose assignment requirement | Owner | Course member; current policy version |
| Approve requirement or its removal | Moderator | Different person from proposer; latest proposal only |
| Allocate, reassign or remove unfinished work | Owner or operator | Active eligible course member; current cycle and assignment version |
| Declare personal conflict | Reviewer, moderator or release officer | Before that person has participated in any marking, adjudication or release of the response |
| Raise an assessment issue | Owner, operator, reviewer, moderator or release officer | Member of the affected course |
| Inspect an issue as investigator | Moderator | Different from reporter; never previously marked, adjudicated or released an affected response |
| Resolve the issue | Moderator | Must first inspect it and remain independent of all affected work |
| Export assignments | Owner, operator, moderator, release officer or auditor | Authorized course scope; blind free text remains hidden |
| Export conflicts | Owner, operator or auditor | Recusal reasons are confidential |
| Export issues | Owner, operator, moderator, release officer or auditor | Investigator access does not authorize grading |

An investigator or issue reporter cannot subsequently review, moderate or release a response within that issue's scope, even after dismissal. This exclusion applies to later appeal cycles as well. An investigator's explicit action allows them to read the issue explanation while keeping independent graders blind. Provision enough separate staff: a response still needs two reviewers, an independent moderator and a separate release officer; a disputed assessment may additionally need a distinct issue investigator and a fresh appeal moderator.

## Faculty allocation: complete student exercise

1. As administrator, create active reviewer, moderator and release accounts and grant course membership. Administrative accounts cannot allocate or grade answers.
2. As owner, open Workflow. Select the course, set the proposed assignment requirement and provide an operational reason. The initial expected policy version is 0. Save the proposal.
3. As another person with moderator role, inspect the proposal and approve it. Until approval, the last approved policy stays effective. A newer proposal makes an older unapproved proposal ineligible for approval. Turning the requirement off also needs separate approval.
4. As operator, submit a response. Its initial marking cycle is 0. In Workflow, select the response and allocate four distinct people to review1, review2, moderator and release. Each slot starts at assignment version 0; saving creates version 1.
5. Enter a date and time with a timezone. The database stores UTC. For example, `2026-10-01T15:30:00+05:30` is stored as `2026-10-01T10:00:00+00:00`. A missing due date is permitted. Overdue means the current-cycle allocation is unfinished and its due date has passed. A due date is a scheduling indicator; it does not silently invalidate a completed result or automatically reassign work.
6. Each assigned reviewer independently submits one review. The moderator adjudicates only after two reviews, and the release officer publishes only after that decision. Allocation never bypasses these existing checks.
7. If an assigned person becomes unavailable before completing their slot, select that slot, its current version, a replacement member and a reason. The original allocation remains in the append-only event table and audit history. A concurrent edit returns a conflict; refresh and reassess instead of replaying stale data.
8. Removing an unfinished assignment uses an empty assignee and still requires the current version and reason. If course policy requires allocation, the empty slot cannot act until reassigned. If any reviewer slots are explicitly allocated, only those allocated reviewers may act in that stage, even when the course-wide requirement is optional.
9. A completed assignment cannot be changed or deleted. Retrospective allocation of an already-completed review or moderation is rejected. Correct a marking concern through the issue/appeal workflow; allocation does not rewrite authorship.
10. Opening an appeal increments the response cycle. Previous-cycle assignments remain visible as history and do not authorize the new cycle. Allocate the appeal team anew. The previous adjudicator cannot become an appeal reviewer or appeal moderator. A person who has reviewed the response cannot adjudicate it.

Assignments are not grants of access: disabling an account or removing its course membership prevents action. An inactive or wrong-role account cannot receive a new allocation. If staff membership changes, the owner/operator must choose another eligible person.

## Conflicts and recusal

A reviewer, moderator or release officer who recognizes a personal conflict selects the response and declares a reason before participating. The declaration is immutable and blocks that person from every subsequent marking/release stage of that response, including appeals. It also blocks assignment to that person. An owner/operator reassigns unfinished work to a different eligible member.

Only the declaring person, owner, operator and auditor receive the recusal reason. Other faculty do not receive colleagues' confidential reasons. The three governance roles may export the conflict register.

If a conflict is discovered after participation, do not attempt to backdate a recusal. The declaration endpoint rejects this case because it cannot erase immutable reviews or silently leave a tainted result current. Raise a response-scoped assessment issue, identify the concern in its explanation, and have an independent investigator decide the remedy. Use a corrected package and fresh assessment when the original assessment cannot safely stand. A dismissal is an accountable finding that no correction is needed, not a way to delete the concern.

## Source/package or individual-response issue

An issue can cover an entire approved package or one response. A package issue is appropriate for an incorrect source passage, wrong rubric, missing alternative answer or erroneous assessment configuration. A response issue is appropriate for a late conflict concern or a problem limited to one student's record. The source package itself remains immutable; correction creates a new package version.

Opening an issue performs one atomic transaction:

- Saves the concern and an immutable snapshot of affected, non-withdrawn response identifiers, source cycles and source statuses.
- Holds review, moderation and release in that scope. Package-wide issues also prevent new submission to that package. Response-scoped issues leave other responses usable.
- Cancels queued/running evaluation jobs and changes those responses to failed. An already-running worker cannot commit its stale output after cancellation. After dismissal, an operator may retry the failed response, subject to the existing rule that machine evaluation cannot follow human marking.
- For each currently released result, immediately opens a fresh appeal cycle and clears the current mark, feedback and release timestamp. The original decision and release audit remain historical evidence. Candidate access, current marks reports, academic aggregation and new ERP exports see the withheld status rather than the old mark.
- Adds a candidate notification that the result is withheld for independent review. It does not disclose issue allegations or marks. An already-exported ERP snapshot becomes stale and cannot be fetched or acknowledged as current.

The issue action explicitly authorizes withholding; it does not authorize its reporter to change a mark. A release officer or reviewer can therefore raise a concern without being given the operator's unrelated intake powers. All affected release withdrawals and their appeal identifiers are audited.

## Investigation, dismissal and correction

1. An independent moderator opens the issue list. Issue titles and explanations stay hidden from reviewers and moderators unless they reported the issue or explicitly became its investigator. This applies even when no response existed when the issue was opened, because notes may bias later submissions.
2. Choose **Investigate issue** only when taking the investigator role. The system records this decision permanently. It reveals the full issue explanation and excludes that person from all later marking and release of affected responses. A prior affected marker or the reporter cannot independently investigate or resolve the issue.
3. Inspect the immutable approved package, cited materials and response-impact list; obtain documented institutional evidence where necessary. This application does not determine whether an academic allegation is true.
4. Choose one disposition, enter the current issue version (initially 1) and provide a substantive reason.

| Disposition | Requirements | Consequence |
|---|---|---|
| Dismissed | Independent investigator confirms the original package can stand | Removes the issue hold. Results already moved to appeal stay withheld until two fresh reviews, a fresh independent adjudication and release are completed. |
| Corrected | A different approved package in the same course is selected | The affected old scope remains permanently barred from grading/release. A package-wide correction archives the old package. New work uses the approved replacement; old evidence stays intact. |

Correction does not silently copy old marks into a new assessment. Follow this exact operational recovery:

1. Owner creates a new package version, incorporating the verified source/rubric correction; a separate moderator approves it.
2. The issue investigator records that package as the replacement and resolves the issue as corrected.
3. Operator obtains/verifies the student's original answer against the retained evidence and submits it to the replacement package using a new idempotency key. Re-upload and verify the original when the response has an image/PDF source. Candidate codes must remain correct. Merely copying an OCR draft without checking the original is not sufficient.
4. Owner creates and independently approves revised academic assessment plans that reference the replacement package. Roster/absence/CO policy approval remains required. The old plan and old response are historical records, not silently repointed rows.
5. Allocate fresh eligible faculty, perform the complete grading/release workflow, generate replacement marks/academic reports and create a new ERP export. An already imported ERP file requires the institution's documented correction procedure; the application cannot revoke an external import.

The impact list records the scope at issue opening and shows each affected response's current cycle/status. Response-specific correction does not archive the package for unaffected candidates; package-wide correction does. Repeated resolution or a stale issue version is rejected. Multiple concerns about different scopes may coexist; resolving one does not override another open or corrected hold.

## API contracts

All staff actions use an authenticated, same-origin JSON POST to `/api/<action_name>`, for example `/api/workflow_assignment_set`, with the session cookie and `X-CSRF-Token` header returned at login. The JSON body contains the data fields below directly; there is no extra action envelope. IDs are positive integers. Cycle/version fields below are JSON integers, not strings or booleans.

| Action | Required data | Optional data / result |
|---|---|---|
| `workflow_policy_set` | `course_id`, `required` boolean, `expected_version`, `reason` | Returns proposal `id`, new `version`, `status: pending` |
| `workflow_policy_approve` | `policy_id` | Returns `status: approved`; activates that policy |
| `workflow_assignment_set` | `response_id`, `cycle`, `slot`, `user_id` or null, `expected_version`, `reason` | `due_at`: timezone-aware ISO timestamp or null; returns assignment id/version |
| `workflow_conflict_declare` | `response_id`, `reason` | Exact repeat returns existing declaration; changed text conflicts |
| `workflow_issue_open` | `package_id`, `title`, `reason` | Optional `response_id`; returns id/version/status and response/appeal impacts |
| `workflow_issue_inspect` | `issue_id` | Returns full issue and `investigator_excluded_from_marking: true` |
| `workflow_issue_resolve` | `issue_id`, `expected_version`, `disposition`, `reason` | `replacement_package_id` required for corrected; forbidden for dismissed |

Allowed assignment slots are `review1`, `review2`, `moderator`, `release`. Disposition is `dismissed` or `corrected`. A reason is mandatory. Due dates may be historical to represent already-overdue work; malformed, timezone-less or out-of-range timestamps are rejected.

State adds `workflow.policies`, `workflow.staff`, `workflow.assignments`, `workflow.conflicts`, and `workflow.issues`. Policy `required` is the latest proposal; `active_required` is the effective approved value. Their distinction prevents a pending proposal from being mistaken for an active policy. The staff list appears only to owner/operator allocators. A reviewer sees only their own assignments and recusal; marks and other reviewers' notes are not added here.

Each issue includes `impact`, `can_inspect`, `inspected_by_me` and `can_resolve`. These fields guide the GUI; every action rechecks permissions, independence and the current database state. Never decide authorization using a cached button or client-provided role.

## Reports, storage and verification

| Report kind | Content | Formats |
|---|---|---|
| `workflow_assignments` | Latest allocation per response/cycle/slot, actor, due date, completion, overdue and current-cycle flags | CSV, XLSX, PDF, JSON |
| `workflow_conflicts` | Immutable recusal register with response, declaring person, reason and timestamp | CSV, XLSX, PDF, JSON |
| `workflow_issues` | Issue scope, concern, disposition, independent resolver, replacement package and nested impact list | CSV, XLSX, PDF, JSON |

Choose an authorized course or all your courses. JSON preserves nested impact detail; CSV/XLSX/PDF serialize nested values for review. Exporting a report creates a scoped audit event. A moderator's export always hides issue notes unless they reported or explicitly investigated the issue; allocation notes remain hidden while that moderator is blind.

Schema 4 adds `workflow_policy_events`, `workflow_policy_approvals`, `workflow_assignment_events`, `workflow_conflicts`, `workflow_issues`, `workflow_issue_impacts` and `workflow_issue_inspections`. Foreign keys preserve relationships. Policy/assignment events, approvals, recusals, impact snapshots and inspection records have no-update/no-delete triggers. Issue content is immutable; one independently authored disposition is allowed and then becomes final. SQLite transactions serialize competing version updates. Database-file administrators still control the file and backups; triggers are not protection against a malicious operating-system administrator.

Run the tests from the project directory:

```bash
python -m unittest tests.test_workflow -v
```

The tests exercise optional/required policy, separate approval, stale versions, concurrent reassignment, wrong-role/cross-course/disabled assignees, retrospective/completed work rejection, timezone edge values, due status, recusal before/after participation, appeal-cycle allocation, source and response scopes, release withholding, export staleness, queued and in-flight cancellation, correction recovery, investigator exclusions, blind state/reports, database immutability, and independent read-back of all twelve report-format combinations. They verify implementation invariants using synthetic records. VCET's actual academic authority, staffing sufficiency and interpretation of disputed evidence require institutional acceptance.
