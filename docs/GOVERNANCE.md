> Historical foundation document retained from version 1.3. Read STUDENT_IMPLEMENTATION_V14.md and DISSERTATION_TRACEABILITY_V14.md for version 1.4 changes and current verification.

# Approved calibration, research routing and labeled monitoring

Version 1.3 adds persistent governance around the existing offline calibration mathematics. It does not replace faculty marking. `ACCEPT` means a research recommendation to accept the machine estimate; it never means an officially accepted or released mark. Every answer still requires two independent faculty reviews, independent moderation and a separate release officer.

## What students implement and demonstrate

The supplied `certigrade/governance.py` and `governance_schema.sql` provide the complete implementation. Database initialization installs these tables automatically; do not paste SQL into a running database. Use the Governance tab for the actions below and the Reports tab for exports. API examples use the existing authenticated JSON action endpoint and CSRF mechanism described in API.md. Never expose credentials, candidate identifiers or model access tokens in a URL.

| Use case | Actor | Persisted result or safe outcome |
|---|---|---|
| Import faculty reference labels | Operator | Immutable reference snapshot linked to a response, machine result, cycle, two actual faculty reviews and adjudication |
| Review imported reference labels | Separate moderator | Immutable independent approval |
| Correct a mistaken reference annotation | Operator, then separate moderator | New immutable revision with reason; old dependent assets become unavailable until refitted |
| Prevent reuse across data partitions | All imports | Same course student or identical answer cannot cross calibration, monitoring and test partitions |
| Register a calibration artifact | Owner | Server-fitted, immutable isotonic model and conformal quantile with exact provenance |
| Approve an artifact | Separate moderator | Approved research artifact; no automatic official grading |
| Request advice for a held-out response | Owner, operator, release officer, analyst or auditor | Applicable recommendation and interval, or FULL_REVIEW with a reason |
| Protect blind faculty marking | Reviewer and moderator | Reviewers cannot access governance; moderators cannot request per-response machine advice |
| Handle unsafe output or diagrams | Assessment | FULL_REVIEW; no advice from a diagram or mixed original, critical error, unknown safety flag or mismatched provenance |
| Suspend or reactivate an approved artifact | Owner or moderator | Append-only status event with reason; reactivation never unpauses a course |
| Assign a quick check | Moderator | Course owner assignment linked to the exact response, machine result and faculty cycle |
| Confirm or escalate quick check | Assigned owner | Immutable decision, reason and evidence; faculty release requirements remain intact |
| Reject stale quick-check decisions | Assigned owner | Conflict after an appeal, changed recommendation, suspension or course pause |
| Record a complete monitoring window | Owner or moderator | Immutable denominators, eligible counts, error rate, student coverage and threshold outcome |
| Reject cherry-picked monitoring subsets | Owner or moderator | Every registered, unused monitoring label for the exact artifact must be included |
| Handle a small or incomplete window | Monitoring | Invalid window, unavailable rates, no automatic suspension or pause |
| Handle a valid threshold breach | Monitoring | Artifact suspension and, only if the approved configuration selected it, course pause |
| Export governance evidence | Course-authorized staff except reviewers/admin | Four report kinds in CSV, XLSX, PDF and JSON |
| Detect record alteration | Reads and assessment | Hash mismatch or immutable SQL guard; advice withheld |
| Preserve an appeal's blind cycle | Moderator | Historical reference marks and quick-check outcome/evidence are redacted while the current cycle is unresolved |

## Prerequisites and data collection

1. Create and approve a question package using the normal independent approval workflow. The package fixes the rubric, maximum mark, evidence, retrieval configuration, semantic checks and fuzzy settings.
2. Configure a real, locally hosted model as described in MODEL_VALIDATION.md. Its stored provider metadata must declare `mode: "live"` and an exact SHA-256 model digest. Demonstration results cannot become calibration assets. A stored result must include engine, code, configuration, system policy, output schema and approved-package hashes.
3. Before collecting data, write the sampling plan, intended population, student grouping, data partitions, target mark, error tolerance and thresholds. The system records and enforces partition separation but cannot establish that an externally chosen sample is representative or that a teacher actually followed the research protocol.
4. Collect at least the configured minimum number of distinct students. Twenty is only the software's minimum floor; it is not evidence that twenty students provide sufficient statistical precision. Choose the actual study size with the guide and the planned uncertainty analysis.
5. Complete two independent blind faculty reviews and separate adjudication for every reference response. The importer copies those stored marks. It cannot replace them with arbitrary marks from a spreadsheet.
6. Assign `critical_errors` separately for `analytic_mark` and `fuzzy_mark`, each as integer `0` or `1`, with a documented reason. These are method-specific labels: one target can contain a material grading error while the other does not. A low numerical error alone cannot make the selected target acceptable when its critical-error label is one.
7. Use separate candidates and answer content for calibration and later monitoring/test partitions. Within a course, the same candidate code or identical answer hash cannot occur in two partitions. The application assumes a candidate code consistently identifies the same student; institutional pseudonym management remains essential.

## Import and approve reference labels

Operator action `governance_reference_import`:

```json
{
  "entries": [
    {
      "response_id": 101,
      "partition": "calibration",
      "critical_errors": {"analytic_mark": 0, "fuzzy_mark": 0},
      "reason": "Two blind faculty reviews and adjudication verified against the rubric."
    }
  ]
}
```

The response returns `label_ids` and `approved: false`. Up to 500 entries can be imported in one atomic transaction. `result_id` is optional; omission selects the latest stored result. An explicitly supplied result must belong to this response. Only a successful eligible machine result is accepted. Reference revisions are retained per response and faculty cycle. To correct only a mistaken critical-error annotation or its explanation, resubmit the entry with `replaces_label_id` set to the latest label ID, the same partition/result and a correction reason. The application appends revision 2, 3 and so on; a different moderator must approve the correction. Pending corrections make dependent old calibration assets unavailable. Build a new artifact with the latest approved label IDs. To correct the actual adjudicated mark, use the normal appeal/review cycle and import the new cycle; never edit historical faculty marks.

An ambiguous scalar `critical_error` is rejected. Compatibility input accepts a scalar only when accompanied by the explicit declaration `critical_error_scope: "both_targets"`, which records the same declared value for both targets. Prefer the method-specific map.

A different moderator calls `governance_reference_approve` with `{"label_ids": [1, 2]}`. The application verifies current faculty decisions again. A withdrawn or currently appealed response is not a usable reference. A later appeal makes an existing calibration reference stale, so dependent advice fails closed until a new valid asset is built.

## Register and approve the exact artifact

The owner calls `governance_asset_register`. All current registered calibration labels for the exact package and provenance must be included; unapproved labels prevent fitting. The server computes the fitted values. No uploaded executable, pickle file or arbitrary fitted coefficient is accepted.

```json
{
  "package_id": 1,
  "title": "Approved assessment calibration",
  "version_label": "pilot-1",
  "target": "analytic_mark",
  "label_ids": [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20],
  "config": {
    "alpha": 0.1,
    "tolerance_per_10_marks": 1.0,
    "accept_probability": 0.95,
    "quick_probability": 0.8,
    "max_interval_width_fraction": 0.2,
    "min_calibration_students": 20,
    "min_monitoring_students": 20,
    "max_error_rate": 0.1,
    "min_coverage": 0.9,
    "pause_on_breach": false
  },
  "reason": "Approved protocol and reference cohort reviewed."
}
```

Replace every example identifier with actual returned IDs. Do not invent IDs or copy the demonstration's synthetic marks into a live academic dataset. `target` must be `analytic_mark` or `fuzzy_mark`; each target receives its own artifact. Both student minima must be integers from 20 through 5000. All configuration fields are required. Alpha is strictly between zero and one; probabilities, interval width, error threshold and coverage threshold are between zero and one. Quick-verification probability must be lower than acceptance probability.

The returned artifact is a draft. A separate moderator reviews its reference cohort, fitted values, protocol and configuration, then calls `governance_asset_approve` with `{"asset_id": 1}`. Independent software approval records responsibility; it does not itself validate a model scientifically.

The artifact binds the exact package ID/content, maximum mark, target, model digest, full provider metadata, engine version and code, configuration, system policy, output schema and decision-margin definition. Changing a package, provider or scoring configuration requires new matching evidence. Historic artifacts remain available for audit. The report distinguishes recorded status from current availability; an active artifact can become unavailable after a stale reference or a course pause.

## Numerical explanation and interpretation

For target prediction `m`, reference mark `h`, maximum mark `M` and tolerance `t` per ten marks, the acceptable event is:

```text
abs(m - h) / M * 10 <= t AND critical_errors[selected_target] == 0
```

Equal-weight isotonic regression fits `P(acceptable event | raw_dc)` on the approved calibration data. Tied raw supports are pooled first; the pooled-adjacent-violators algorithm then merges decreasing fitted blocks. Prediction uses the midpoint between adjacent blocks and constant end tails. The output is an estimated event probability, not a probability that a mark is exactly correct.

For conformal intervals, compute each student's maximum absolute normalized residual across their included responses. With `n` students and error level `alpha`, use order statistic `k = ceil((n + 1) * (1 - alpha))`. If `k > n`, use the full support, `q = 1`; do not substitute the largest observed residual. Otherwise `q` is the kth residual. The interval is `[max(0, m - q*M), min(M, m + q*M)]`.

A synthetic numerical test uses 20 students, raw support 0.8 for every student, 18 acceptable predictions and two unacceptable predictions. The isotonic probability is `18/20 = 0.9`. Eighteen normalized residuals are 0.1 and two are 0.5. At alpha 0.2, `k = ceil(21*0.8) = 17` and `q = 0.1`. For predicted mark 8/10, the interval is [7,9]. With acceptance threshold 0.95, quick threshold 0.8 and maximum width fraction 0.2, the research route is QUICK_VERIFY. The official route remains FULL_REVIEW.

The mathematical conditions matter: conformal coverage relies on an exchangeable future student population and an appropriately separated calibration sample. Coverage is marginal for the specified student-cluster unit, not a guarantee for each individual, subgroup, future semester or distribution shift. It is also not a conditional guarantee after selecting only ACCEPT or QUICK_VERIFY recommendations. Isotonic fitting can overfit small samples. Software checks do not establish these assumptions. See [Angelopoulos and Bates, conformal prediction tutorial](https://arxiv.org/abs/2107.07511) and the [scikit-learn probability calibration documentation](https://scikit-learn.org/stable/modules/calibration.html).

## Request advice and record quick checks

`governance_assess` takes `{"asset_id": 1, "response_id": 145}`. It is a read-only action. No artifact is silently selected and no original machine result is changed. Its response contains:

- `available`, `reason`, `asset_id`, `response_id` and, when applicable, `result_id`;
- `advisory_route`: ACCEPT, QUICK_VERIFY or FULL_REVIEW;
- `calibrated_probability`, interval endpoints, target prediction and nominal coverage when applicable;
- `official_route: "FULL_REVIEW"`, `auto_release: false` and an interpretation caveat.

A sufficiently narrow interval is required before either ACCEPT or QUICK_VERIFY. A calibration student or an answer with identical calibration content cannot receive held-out advice from the same artifact. Missing assets, unapproved/suspended assets, stale labels, mismatches, course pause, open appeals, withdrawals, diagrams/mixed originals, critical/safety flags and unknown new flags return FULL_REVIEW without a calibrated probability. A result with an inapplicable interval never automatically accepts an answer.

For QUICK_VERIFY, a moderator calls `governance_quick_assign` with `asset_id`, `response_id`, `assigned_to` and `reason`. The assignee must be an active course owner. This role performs an advisory check separate from the independent faculty marks. The returned `id` is the assignment ID. In the GUI, choose an active owner from the scoped list.

The assigned owner calls `governance_quick_check` with `assignment_id`, `outcome` (`confirm` or `escalate`), `reason` and `evidence`. Evidence should identify the authorized source, rubric criterion and observed issue. A check cannot be overwritten. Confirmation records agreement with the recommendation; escalation records why a full check is needed. Neither changes an official mark, skips a faculty reviewer or releases a result. If the artifact/response/cycle changes, the old assignment cannot receive a decision. Moderator state never exposes the stored assessment JSON; prior quick-check decision details are hidden during an unresolved faculty cycle.

## Monitoring with explicit denominators

Import and independently approve later responses with `partition: "monitoring"`. Call `governance_monitor` with `asset_id` and all registered, unused monitoring `label_ids` for that exact artifact. Pending labels count as registered, so omitting their approvals cannot silently improve measured performance. An appealed old-cycle label also remains registered and makes the window invalid until it has a valid newer same-provenance reference; it cannot disappear from the denominator merely because its faculty cycle changed. A newer pending correction supersedes the old label but still blocks a valid rate until independently approved. A valid window consumes its labels for that artifact; repeating it is rejected. If a consumed reference is later corrected or appealed, its old window retains the historical rate and is explicitly flagged `references_current: false` in state/reports. It must not be treated as current validation evidence. The new reference belongs to a later window; it does not silently rewrite the old one. An invalid small window does not consume them and can later be extended.

The persisted window includes all selected label IDs, registered rows, eligible rows, distinct eligible students, error numerator/denominator, coverage numerator/denominator, rates, thresholds, exclusions/issues, integrity hash and actor.

- Error denominator: every eligible labeled answer. Error numerator: answers exceeding the declared normalized tolerance or carrying a critical error for the selected target. This is the error rate across all eligible registered answers, not an ACCEPT-only or QUICK_VERIFY-only selective error rate.
- Coverage denominator: distinct eligible students. Coverage numerator: students for whom every eligible answer falls within its interval.
- A stale/unapproved reference or fewer than the required distinct students makes the window invalid. The displayed rates are null, and the window cannot trigger an automatic pause or suspension.
- A valid window breaches its policy when error rate is strictly greater than `max_error_rate`, or coverage is strictly lower than `min_coverage`. Equality does not breach.
- A valid breach appends a suspension event. If the approved artifact selected `pause_on_breach: true`, it also activates the existing course pause. That course policy blocks normal processing actions until a responsible owner/moderator reviews and explicitly resumes it. No monitoring action automatically resumes a course.

Example: 20 eligible later students, no critical labels, all errors within tolerance, and all intervals covering their references gives error rate 0/20 and student coverage 20/20. If every one carries a critical-error label, error rate becomes 20/20 while interval coverage can still be 20/20. These measure different properties. Ten labeled students under a 20-student minimum yield an invalid window, not an estimated zero-error pass.

The window covers registered labels only. It does not measure unknown unregistered answers, prove that the cohort was randomly sampled, estimate population drift without labels or implement an independent streaming drift detector. Predeclare when and how all eligible outcomes enter the monitoring register; retain signed study/acceptance records.

## Suspension, correction and reports

`governance_asset_status` accepts `asset_id`, `status` (`suspended` or `active`) and a nonempty reason. Every change is retained. Resuming requires current valid reference labels. It never clears a course pause or edits an old monitoring result. A policy/configuration correction requires a new versioned artifact.

| Report | Contents |
|---|---|
| `governance_assets` | Package/target, version, approval, status, current availability, model digest, calibration size and hash |
| `governance_labels` | Faculty-reference provenance, partition, response/result/cycle, approval, reference mark, target-specific critical labels, correction revisions and hash; blind-role redaction applies |
| `governance_monitoring` | Immutable windows, validity, all denominators, errors, coverage, breaches, suspension/pause and hashes |
| `governance_quickchecks` | Assignments, owner, exact response/result, confirmation/escalation, reason and evidence with blind-role redaction |

All four use the normal CSV/XLSX/PDF/JSON export mechanism. An empty report is an empty register, not proof of calibration or successful monitoring. SQL update/delete guards protect the governance history; application reads verify stored hashes. An administrator with unrestricted database/server access remains outside this accidental-corruption boundary and must be controlled through institutional operating procedures and independent backups.

## Reproducible verification

Run `python -m unittest tests.test_governance -v` after installing the supplied project. Tests use clearly identified synthetic provider fixtures. They verify exact isotonic/conformal values, probability/width routing, retained faculty release, partition/sample validation, authorization, immutability/tamper detection, changed model binding, safety/diagram abstention, stale appeals, monitoring denominator/census behavior, small invalid windows, suspension/pause and quick-check stale/assignee controls. These tests validate program behavior; they are not live-model or VCET academic acceptance evidence.
