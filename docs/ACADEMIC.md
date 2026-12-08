> Historical foundation document retained from version 1.3. Read STUDENT_IMPLEMENTATION_V14.md and DISSERTATION_TRACEABILITY_V14.md for version 1.4 changes and current verification.

# Academic plans, semester results and course outcomes

This module implements versioned grading policies, multi-question exam results, course-component results, credit-weighted semester and cumulative GPA, question-weighted direct CO attainment, governed CO–PO/PSO mappings and explicitly weighted direct/indirect attainment. The example policies below are **synthetic teaching examples**, not approved VCET examination regulations. Enter the actual approved rules before operating on institutional records.

## 1. Roles and order of work

1. Administrator creates each course, user accounts and course memberships using the existing administration screen.
2. Owner creates the question packages. A separate moderator approves each package.
3. Owner creates a **grading** plan. A separate moderator approves it.
4. Owner creates an **exam** plan referencing that grading plan and approved question packages. Moderator approves it.
5. Operator imports the exam roster or enters candidates individually. Moderator checks and approves each attendance entry. Presence options are `present`, `absent` and `exempt`.
6. Operator submits typed or verified transcribed answers. Two reviewers assess each response; an independent moderator adjudicates; release authority releases each response.
7. For a genuinely unanswered question, operator enters `not_attempted` with a reason after checking the original. Moderator approves it. Missing data otherwise remains **withheld**, not zero.
8. Owner creates and moderator approves **course** plans combining exams, then a **semester** plan combining courses.
9. Select the relevant approved plan in Reports and export CSV, XLSX, PDF or JSON. Examine status and pending counts before treating any aggregate as complete.

Owners cannot approve their own plans. Operators cannot approve their attendance or unanswered-question declarations. Moderators require course membership. Semester creation, approval and reporting check access to every referenced course; parent-course membership alone does not authorize another course's marks. Administrators manage identities but cannot generate these academic reports.

## 2. Database and history

The original six persistent academic tables introduced in schema version 3 are: `academic_plans`, `academic_plan_approvals`, `academic_roster`, `academic_roster_approvals`, `academic_questions`, `academic_question_approvals`. All are retained and protected against modification/deletion by database triggers. Approval and mutation audit events share the transaction with their corresponding records.

Plans are immutable versions. To change a rule, create a new `version_label`; do not overwrite an approved plan. New plans reference the exact IDs of their grading policy, packages, exams or courses. Existing reports therefore continue to use their original rule versions.

Roster and question corrections append a new revision, preserving previous approvals. A newly submitted correction immediately makes the affected candidate's result **withheld** until that newest revision is approved. The previous approved attendance must not silently remain effective. Both correction and approval validate revision numbers to prevent stale updates. Direct SQL guards also reject skipped revisions, stale approvals and alterations to retained records.

## 3. Grading-plan configuration

In Academic plans, select `grading`, enter title and version, and supply this configuration. Replace its synthetic values with formally agreed rules.

```json
{
  "pass_percent": 40,
  "max_grade_points": 10,
  "fail_grade": "F",
  "fail_points": 0,
  "rounding": {"digits": 2, "mode": "half_up"},
  "pass_on": "raw",
  "bands": [
    {"min_percent": 80, "grade": "A", "points": 10},
    {"min_percent": 60, "grade": "B", "points": 8},
    {"min_percent": 40, "grade": "P", "points": 5}
  ],
  "co": {
    "student_threshold_percent": 40,
    "cohort_target_percent": 60,
    "denominator": "enrolled",
    "levels": [
      {"min_percent": 80, "level": 3},
      {"min_percent": 60, "level": 2},
      {"min_percent": 0, "level": 1}
    ]
  }
}
```

Grade-band thresholds must be distinct and descending. The lowest passing band starts exactly at `pass_percent`. Higher bands cannot award fewer points. `max_grade_points` identifies the scale and must agree across courses in a semester. Failure has its own grade and points, which cannot exceed the lowest passing grade points.

Rounding modes are `half_up`, `half_even` and `down`, with 0–4 decimal places. Decimal arithmetic is used for calculations. With raw percentage 39.999 and two places, display becomes 40.00. `pass_on: "raw"` still fails that candidate; `pass_on: "rounded"` passes. This is an explicit policy decision. Rounding is performed at the policy boundary; course aggregation uses the exam's unrounded internal percentage rather than its displayed value.

An absent candidate never passes an exam even if a policy uses a zero pass threshold. An entirely absent course does not pass either. An absence conflicting with an active answer submission is withheld for correction.

## 4. Multi-question exam plans and best-of rules

Replace IDs 1, 2 and 3 below with the saved grading plan and approved package IDs in your database.

```json
{
  "grading_policy_id": 1,
  "groups": [
    {
      "id": "G1",
      "label": "Compulsory questions",
      "rule": "all",
      "take": 2,
      "weight": 100,
      "questions": [
        {"id": "Q1", "package_id": 2, "co_weights": {"CO1": 1}},
        {"id": "Q2", "package_id": 3, "co_weights": {"CO1": 0.4, "CO2": 0.6}}
      ]
    }
  ]
}
```

Group weights must sum exactly to 100. Question IDs are unique across the whole exam; a package can appear only once. Packages belong to the same course as the exam. Each question's CO weights must be positive and sum exactly to 1.

For `all`, `take` equals the question count. For `best`, `take` selects that many questions from the group. Selection ranks released or independently confirmed unanswered questions by **mark / maximum mark**, descending; equal ratios use the question ID in ascending lexical order. Thus `Q10` precedes `Q2` on a tie. Use padded identifiers such as `Q01`, `Q02`, `Q10` if numeric ordering is desired.

For each selected group:

`group percentage contribution = group weight × sum(selected marks) / sum(selected maxima)`

Exam percentage is the sum of group contributions. If Q1 is 8/10 and Q2 is 6/10 in an all group of weight 100, the result is 70%. Different maxima retain their raw-mark weighting inside a group. For normalized-equal-weight questions, configure separate equal-weight groups.

Even a question that might not eventually enter the best-of subset must have a released mark or approved unanswered declaration. An unresolved or appealed question could change the selected subset; the result therefore remains withheld until the entire exam is resolved.

## 5. Roster, attendance and unanswered questions

CSV import headers must be exactly:

```csv
candidate_code,status,reason
VCET-001,present,Checked against the signed attendance register
VCET-002,absent,Recorded absent in the signed register
VCET-003,exempt,Exemption order reference EX-001 verified
```

Maximum 1,000 rows per import. Candidate codes are strings, preserving leading zeros. Duplicate candidates, missing fields, malformed statuses or an existing candidate make the whole import fail without partial writes. Imports add new candidates only; use an individual revision for a correction. A moderator can approve a selected batch atomically, or each row individually.

`present` means marks are expected. `absent` means a zero exam result after independent approval, provided no active answer contradicts the absence. `exempt` means no mark and no grade; it is not equivalent to absence or zero. A pending roster row never contributes an accepted mark.

For each blank question, use `not_attempted`. Use a new `clear` declaration to remove a mistaken unanswered declaration; `clear` restores the requirement for an actual released answer. An active answer and an approved `not_attempted` declaration conflict, so the aggregate is withheld until corrected.

## 6. Course plans

```json
{
  "grading_policy_id": 1,
  "credits": 3,
  "exempt_components": "incomplete",
  "components": [
    {"id": "IA1", "exam_plan_id": 4, "weight": 40, "required_pass_percent": null},
    {"id": "ESE", "exam_plan_id": 5, "weight": 60, "required_pass_percent": 40}
  ]
}
```

Weights sum exactly to 100. Components are independently approved exam plans in the same course. Repeating an exam component is rejected. Two components also cannot reuse any question-package ID: that would count one candidate response twice as separate assessments. Create distinct package versions for distinct exam attempts, even when the wording is identical.

`course percentage = sum(exam unrounded percentage × component weight) / sum(included component weights)`

For IA1 = 80%, ESE = 50%, weights 40 and 60, course percentage is 62%. `required_pass_percent` can require an individual component to pass independently; `null` means no additional component threshold. A candidate can fail the course despite a passing aggregate if a compulsory component threshold is not met. The course grading policy decides whether those comparisons use raw or rounded component percentages.

With `exempt_components: "incomplete"`, any exempt component withholds the course result. With `exclude_and_renormalize`, exempt components are excluded and remaining weights are renormalized. If every component is exempt, the course is exempt. Missing roster entries, pending records and open appeals are never treated as exemptions.

## 7. Semester plans and SGPA

```json
{
  "grading_policy_id": 1,
  "courses": [
    {"course_plan_id": 6},
    {"course_plan_id": 7}
  ]
}
```

A semester may reference courses in different course scopes, provided the acting user has access to every one. Each underlying course can appear only once, preventing duplicate versions from counting the same credits twice. All use the same maximum grade-point scale.

`SGPA = sum(course credits × awarded grade points) / sum(non-exempt course credits)`

A failed course remains in the denominator. It earns no credits; its points come from the approved failure policy. Exempt courses contribute neither points nor credits. Any incomplete course withholds the semester SGPA. The semester result lists failed course-plan IDs, registered credits, earned credits and pass status.

Example: a three-credit course earns 8 points and a four-credit course fails with 0 points. SGPA is 24/7 = 3.43 with two-place half-up rounding. Registered credits are 7; earned credits are 3. The semester is failed although SGPA is nonzero.

## 8. CO attainment method

The exam CO report implements **direct question-weighted attainment**. It does not infer final criterion-level marks from reviewer proposals. Version 1.3 additionally supports governed CO–PO/PSO mapping and indirect survey aggregates in separate outcomes plans, described below. None of these reports claims NBA approval or supplies institutional target rules.

For a selected question mapped to CO j with fraction f:

`CO earned contribution = question mark / selected group maximum × group weight × f`

`CO possible contribution = question maximum / selected group maximum × group weight × f`

Sum these per candidate and CO. Candidate CO percentage is earned / possible × 100. Compare the unrounded percentage against `student_threshold_percent`. Each question's fixed mapping is part of the approved exam version. For present candidates, only selected best-of questions contribute; a CO with no selected opportunity for that candidate is ineligible, and the detail report makes that visible.

An enrolled-denominator absence is a zero attainment opportunity across **all** mapped questions in each group. This prevents lexical best-of ties among all-zero absent answers from accidentally removing a CO from the denominator. A present denominator excludes absent candidates. Both policies exclude exemptions. Absence never counts as attained, including when a policy sets the student threshold to zero.

`cohort attainment percentage = attaining eligible candidates / eligible candidates × 100`

The report compares this rate with `cohort_target_percent` and the configured level thresholds. If any candidate has pending required data, the final attainment percentage and level are withheld, with pending counts shown. The report never silently removes unresolved roster candidates and claims a complete cohort rate. The cohort is the explicit latest exam roster. Active submissions on mapped packages from candidates outside that roster are not automatically enrolled, because a package may serve a separate cohort. Every report includes per-exam `cohort_diagnostics` listing outside-roster candidate codes, counts and response IDs, with a prominent metadata warning when any exist. Reconcile that list before certifying cohort completeness; add missing students to the roster or establish that they belong to a different intended cohort. Metadata records this scope explicitly, including recursively for course and semester reports. Every report row also includes `scope_warning` and `outside_roster_candidates` columns, so CSV retains the warning even though it omits the metadata object. A report with no roster candidates but existing mapped active submissions is rejected until the intended roster is established. An empty eligible denominator produces `no_eligible_candidates` and a null rate rather than division by zero.

## 9. Reports and API payloads

| Report kind | Required plan | Output |
| --- | --- | --- |
| `academic_exam` | Exam | Candidate status, raw/display percentage, pass flag, grade, points, withholding reason |
| `academic_course` | Course | Weighted final course result and compulsory-component failures |
| `academic_semester` | Semester | SGPA, credits, semester pass flag, failed course IDs, withholding reason |
| `academic_co` | Exam | CO denominator counts, attained/pending/exempt/absent counts, percentage, target and level |
| `academic_co_detail` | Exam | Candidate-by-CO eligibility, earned/possible allocation, percentage and attainment |
| `academic_outcomes` | Outcomes | PO/PSO direct, indirect and combined percentages, targets, source counts and withholding reasons |
| `academic_survey` | Outcomes | Latest survey aggregates, denominator, evidence reference, revision and approval status |
| `academic_cumulative` | Cumulative | CGPA, attempted/included/earned credits, repeat policy and selected/excluded attempt IDs |

All eight are available in CSV, XLSX, PDF and JSON using the standard report exporter. Metadata retains plan ID, title, version, grading-policy ID, course, approving actor, rounding policy and generation time. This is a point-in-time calculation; opening an appeal can cause a later report to become withheld. Retain the exported artifact and audit context when an official snapshot is required.

HTTP reports use `GET /api/report?kind=academic_exam&plan_id=4&format=xlsx` with the authenticated session. An optional `course_id` must agree with the selected plan. Plan IDs are required; all-course aggregation is not substituted silently.

Mutation requests use `POST /api/<action>`, session cookie and `X-CSRF-Token`. Exact payloads:

```json
{"action":"academic_plan_save","course_id":1,"kind":"grading","title":"Approved policy","version_label":"v1","config":{}}
```

Here `action` describes the URL action; omit that key from the actual body if desired, and replace the empty config with the complete applicable configuration above.

| Action | Body fields |
| --- | --- |
| `academic_plan_save` | `course_id`, `kind`, `title`, `version_label`, `config` |
| `academic_plan_approve` | `plan_id`, `revision: 1` |
| `academic_roster_set` | `plan_id`, `candidate_code`, `status`, `reason`, `revision` |
| `academic_roster_approve` | `roster_id`, `revision` |
| `academic_roster_import` | `plan_id`, `csv` text |
| `academic_roster_approve_batch` | `roster_ids` array of IDs |
| `academic_question_set` | `plan_id`, `candidate_code`, `question_id`, `status`, `reason`, `revision` |
| `academic_question_approve` | `entry_id`, `revision` |
| `academic_survey_set` | `plan_id`, `outcome_id`, `population_count`, `respondent_count`, `attained_count`, `reason`, `evidence_reference`, `revision` |
| `academic_survey_approve` | `survey_id`, `revision` |

New roster/question records use revision 0 in the request and return revision 1. A correction supplies the latest revision and returns the next one. Approval supplies the revision displayed to the moderator. State returns `academic.plans`, latest `academic.roster` entries and latest `academic.questions` and `academic.surveys`, including approving actor/time when approved.

## 10. Student verification exercise

1. Initialize a disposable demonstration database; create the roles, packages and approved plans described above.
2. Enter one present candidate with 8/10 and 6/10, one absent candidate and one exempt candidate; independently approve attendance.
3. Complete the two reviews, moderation and release for the present candidate's responses. Verify exam 70%, grade B, points 8 in the synthetic example.
4. Export the five original academic reports in all four formats, then complete the three new report exercises below. Confirm Unicode candidate strings and leading zeros survive CSV/XLSX/JSON. PDF requires appropriate supported fonts.
5. With an enrolled denominator and both questions mapping fully to their separate COs, confirm cohort CO attainment is 50% (one attaining present candidate of two eligible candidates); the exempt candidate is excluded.
6. Open an appeal. Confirm exam, course, semester and final CO rates are withheld. Resolve through the normal independent review and release cycle before expecting final aggregates again.
7. Submit an attendance correction without approving it. Confirm the old attendance is retained in history but no longer silently controls a final report.
8. Attempt a stale correction, cross-course report and operator approval. Each must be rejected.
9. Run `python -m unittest tests.test_academic -v`, then run the complete suite and extension verification tool. Record actual outcomes; do not replace failed or unexecuted results with assumed success.

Live VCET acceptance must check the entered policy against the applicable approved rules, roster consistency and independently calculated institutional samples. Those checks require the institution's actual records and decisions.

## 11. Governed PO/PSO and direct/indirect attainment

The owner creates an `outcomes` plan. Its title identifies the program/cohort and academic year; its parent course is the administrative scope, and every referenced exam remains independently course-scoped. Select the actual approved exam and grading-policy IDs. A different moderator approves the plan before any survey entry or report can use it. The following numbers and outcome names are teaching examples.

```json
{
  "grading_policy_id": 1,
  "direct_weight": 80,
  "indirect_weight": 20,
  "survey_denominator": "respondents",
  "survey_min_responses": 8,
  "outcomes": [
    {
      "id": "PO1",
      "kind": "PO",
      "label": "Engineering knowledge",
      "target_percent": 60,
      "sources": [
        {"exam_plan_id": 2, "co": "CO1", "weight": 3},
        {"exam_plan_id": 2, "co": "CO2", "weight": 1}
      ]
    }
  ]
}
```

Use `kind: "PSO"` for a program-specific outcome. Add one explicit outcome entry for each PO/PSO that the approved curriculum requires. The tool does not guess missing mappings. Mapping strengths are positive relative weights; they are normalized by their sum and do not need to sum to 100. Each `(exam_plan_id, co)` source can occur only once per outcome. Distinct source exams cannot reuse the same assessment package. Referencing several COs in one exam is permitted. A CO identifier must actually appear in the approved exam. Every included source requires current access to its course when the plan is created, approved and reported.

The direct calculation uses the **cohort attainment percentage** for each mapped exam CO, not its average raw marks and not its ordinal attainment level:

`direct = sum(source CO cohort percentage × mapping weight) / sum(mapping weights)`

Each source applies its own approved student CO threshold, present/enrolled denominator and question weights. Pending attendance, pending marks, an active appeal or no eligible candidates in any mapped source withholds that outcome. Exempt candidates and absent candidates retain the original CO rules. The `source_details` report column preserves eligible, attained and pending counts, mapping weights and denominator policy as JSON text even in CSV.

### Survey entry and approval

Survey data is an **aggregate** whose original evidence is retained under the supplied evidence reference. The system does not collect individual survey responses or verify that an external survey was conducted. The operator must check the source population, response count, attained count and criterion used to label a response attained. The moderator independently checks that evidence before approval.

Use the academic survey form, or `POST /api/academic_survey_set` with this body after replacing plan ID 10:

```json
{
  "plan_id": 10,
  "outcome_id": "PO1",
  "population_count": 10,
  "respondent_count": 8,
  "attained_count": 6,
  "reason": "Exit survey checked against signed aggregate register",
  "evidence_reference": "DEMO/2026/Survey/PO1/001",
  "revision": 0
}
```

The response contains the new survey `id` and revision 1. The moderator sends `{"survey_id": ID, "revision": 1}` to `/api/academic_survey_approve`, or approves the displayed survey revision in the GUI. New corrections pass the current revision and create the next revision. A correction immediately supersedes the earlier aggregate for computation and withholds the combined outcome until the correction is independently approved. Approved rows cannot be edited or deleted.

Counts must be whole numbers with `0 ≤ attained ≤ respondents ≤ population`. Missing data, an unapproved newest revision, a zero denominator or fewer responses than the configured minimum produce a withheld indirect result. They never silently become zero. With denominator `respondents`, this example gives `6/8 × 100 = 75%`. With denominator `population`, it gives `6/10 × 100 = 60%`; nonrespondents then remain in the denominator because that policy was explicitly selected. A minimum count is not a claim of statistical representativeness.

`combined = (direct × direct_weight + indirect × indirect_weight) / 100`

Direct and indirect weights must sum exactly to 100. Direct weight must be positive. An indirect weight of zero supports a direct-only plan and labels survey status `not_required`. Otherwise the approved survey is mandatory. For CO percentages 100% and 0% with mapping weights 3 and 1, direct attainment is 75%. An approved survey giving 75% and weights 80/20 gives combined attainment `75 × 0.8 + 75 × 0.2 = 75%`. Against the example 60% target, the outcome is attained. Calculations compare unrounded values to the target; only presentation uses the grading policy's rounding rule.

Export `academic_outcomes` and `academic_survey` with the approved outcomes plan selected. They support CSV, XLSX, PDF and JSON. Correct a survey without approving it and confirm combined attainment becomes withheld. Open an appeal on a mapped assessment and verify direct/combined attainment also becomes withheld. The survey register may still display its approved aggregate because the survey itself has not changed.

## 12. Cumulative GPA and repeated attempts

A `cumulative` plan contains independently approved semester plans and explicit curriculum equivalence keys. It computes from course grade points and credits rather than averaging rounded semester GPA values. The owner enters the approved repeat-attempt policy and the moderator checks it against the actual institutional rule. The software supplies three explicit policies; it does not select a VCET rule automatically.

```json
{
  "grading_policy_id": 1,
  "repeat_policy": "latest",
  "semesters": [
    {"semester_plan_id": 5, "order": 1},
    {"semester_plan_id": 9, "order": 2}
  ],
  "course_keys": [
    {"course_plan_id": 4, "course_key": "CS101"},
    {"course_plan_id": 8, "course_key": "CS101"}
  ]
}
```

Here course plans 4 and 8 represent two distinct assessment attempts of the same curriculum course. The semester orders determine chronology and must be distinct positive integers; they are not inferred from filenames, row IDs or titles. Each actual course plan must have exactly one equivalence mapping. Distinct curriculum courses use distinct keys. All plans for one underlying course must share one key so it cannot be disguised as two courses to inflate credits. Equivalent attempts must have identical credits. All included courses must use the same grade-point scale, and every included course remains authorization-scoped.

Semester references must be unique. A course plan cannot appear in two included semesters. Retakes require distinct approved exam/question packages; reusing an existing response through a new plan wrapper is rejected. This prevents accidental double counting of the same assessment evidence. A curriculum equivalence across two differently named database courses is allowed only by the explicit independently approved mapping.

| Repeat policy | GPA inclusion | Tie handling |
| --- | --- | --- |
| `latest` | One completed nonexempt attempt per curriculum key: greatest configured semester order | Semester order is unique |
| `highest` | One completed nonexempt attempt per curriculum key: highest grade points | Then passing status, then highest unrounded course percentage, then latest semester order |
| `all_attempts` | Every completed nonexempt enrolled attempt contributes its credits and grade points | All included attempt IDs are reported |

For `highest`, passing status breaks a grade-point tie before raw percentage. This matters if an approved policy assigns the same points to a failure and its lowest passing grade: an attempt that failed a compulsory component must not outrank a passing attempt solely because its aggregate percentage is higher. For example, a pass at 45%/5 points outranks a compulsory-component failure at 70%/5 points.

The `all_attempts` policy deliberately counts repeat attempts in the **GPA denominator** because that is the selected rule. **Earned curriculum credits still count each key only once**, if any included attempt passed. The report distinguishes `attempted_credits`, `included_credits` and `earned_credits` to make this visible. Under latest/highest, failed selected attempts do not earn credits. All nonexempt attempts, including failed attempts, contribute to the attempted credit total.

`CGPA = sum(included course grade points × course credits) / sum(included course credits)`

Example: a 3-credit course first earns 8 grade points, and a distinct retake earns 5. Latest gives CGPA 5; highest gives 8; all-attempts gives `(3×8 + 3×5)/(3+3) = 6.5`. Attempted credits are 6 in every case. Included credits are 3, 3 and 6 respectively. Earned curriculum credits are 3 in all three examples, because the curriculum course is passed and counted only once. With separate courses of 3 credits at 8 points and 4 credits at 0 points, CGPA is `24/7 = 3.428571…`, displayed as 3.43 under the example rounding policy; earned credits are 3, not 7.

A missing retake roster does not invent a retake enrollment when the candidate already has another rostered attempt for that curriculum key. However, if a candidate has no rostered attempt for an entire required curriculum key, the cumulative result is withheld with a missing-course-roster reason. If **any rostered attempt** is pending, unapproved or under appeal, the cumulative result is withheld even when a previous grade is complete; latest/highest must not hide the unresolved attempt. Approved exemptions are excluded from GPA. An all-exempt curriculum has status `exempt` and null CGPA; an empty cohort yields no invented candidate rows.

Use report `academic_cumulative` with the approved cumulative plan. Inspect selected/excluded course-plan IDs, failed curriculum keys and reasons before official use. Confirm a pending correction or appeal withholds the GPA. Resolve it through the normal workflow and export again. Scope warnings for unrostered submissions continue to accompany the report and CSV rows.

## 13. Version 1.3 database and migration contract

Schema version 4 adds `academic_governed_plans`, `academic_governed_approvals`, `academic_surveys` and `academic_survey_approvals` without rebuilding or altering legacy academic history. Outcomes/cumulative plans occupy the new governed table; grading/exam/course/semester remain in the original table. The service allocates **one shared positive plan-ID namespace under its write transaction** across both tables. Database insertion triggers reject cross-table collisions, including explicit SQL inserts. The GUI and API expose a unified plan list.

New plan and approval rows are immutable. Survey corrections append consecutive revisions, with triggers rejecting revision gaps, unknown outcomes, unapproved plans, stale approvals, self-approval and deletion/modification. Survey-to-plan and approval foreign keys are enforced. Referenced plans inside JSON retain the existing model: server validation checks exact type, approval and course access at save/approval, and report traversal rechecks current access. JSON references do not become fabricated SQL foreign keys.

Run the supplied migration command after backing up the existing database; do not manually edit an old `CHECK` constraint or copy rows between plan tables. Run the academic tests and full validation suite after migration. The checks use synthetic records and explicit policy examples; institutional acceptance requires VCET to validate its approved grading, repeated-attempt and attainment rules against independent calculations.
