# Version 1.4 selective formative workflow

This module implements governed selective **formative practice feedback**. It does not authorize autonomous summative grading or assert that VCET has approved any policy or model. Existing official responses still require two independent reviews, moderation and separate release. No selective action writes the official `responses.status`, `final_mark`, feedback or release timestamp.

## Preconditions and approval

1. Approve the question package and obtain real, independently adjudicated reference labels with pinned live-model provenance. Demo results are not eligible calibration references.
2. Fit and independently approve a calibration asset with disjoint calibration/monitoring/test students and exact package/model/configuration provenance.
3. Configure and independently approve scheduled assurance monitoring. A valid first run and current healthy monitoring are mandatory; absent, stale, invalid or failed monitoring prevents selective acceptance. Policy approval alone is insufficient.
4. Owner chooses package, calibration asset and context (`formative` or `summative`) and proposes an immutable policy version. Required fields are start/expiry (timezone-aware, positive interval at most 366 days), accept probability, quick-verification probability, maximum normalized interval width, audit sampling fraction (0.01–1), normalized consequential boundaries (at most 20 unique values strictly between 0 and 1), and genuine institutional authorization reference. A required reason records the purpose.
5. A different moderator approves the latest proposal. Thresholds cannot weaken the approved calibration asset: selective acceptance/quick thresholds must be at least as high, and maximum interval width no larger. New proposals do not supersede earlier approved policies until approved.
6. Owner/moderator may activate or suspend; release authority may immediately suspend but cannot activate. Expiry and suspension immediately withhold dependent formative feedback on its next access.

## Operational route

The successful-result hook `route_result(svc, db, response, result=None)` evaluates the latest approved policy for each package/context after the result is persisted and the response transitioned. No approved policy means no operation. An authenticated owner/operator can also call `selective_route` with policy ID, response ID, expected route version and idempotency key. Idempotent repeats return the same immutable record; changed parameters under a reused key fail.

All missing/stale provenance, calibration, monitoring, policy, source holds, unsafe machine flags, withdrawn/appealed answers and consequential interval crossings select FULL_REVIEW. A policy in summative context always selects FULL_REVIEW. For eligible formative responses, probability above accept threshold selects AUTO_ACCEPT unless selected for AUDIT_REVIEW; probability between quick and accept thresholds selects QUICK_VERIFY; otherwise FULL_REVIEW. Autoaccept exposes only a separately labeled formative outcome.

Audit selection is deterministic pseudorandom hashing of a server-generated policy seed plus response ID/cycle/policy ID. The seed is frozen with the approved policy and is omitted from ordinary GUI/report policy bodies. Re-routing the same response cycle under the same policy does not reroll the audit selection. The policy digest, input/result digests, calibrated advice, sampling fraction/hash and every reason are stored in each immutable route. A sampled high-probability answer remains withheld until checked, rather than being silently treated as an audited success.

Each route also freezes `replay_context`: the exact evaluation timestamp used for policy dates, whether policy/asset/monitor/source/response eligibility passed, any eligibility failure reason, calibration asset digest and policy status. Signed replay can reproduce historical routing without substituting today's clock or current monitoring state. A recorded eligibility result is evidence of the historical checks, not proof that the policy remains eligible today; candidate access always rechecks current conditions.

## Quick verification and audit

Owner/operator assigns an eligible independent reviewer/moderator. Prior official participants, recused staff, affected issue reporters/investigators and package authors/approvers cannot be assigned. Reassignment is versioned. The assigned faculty member explicitly acknowledges evidence exposure before opening the case. That exposure permanently excludes the person from official blind review, moderation or release of the response, even after reassignment or escalation.

The GUI presents critical/contradictory/missing-evidence criteria first, then descending view dispersion. It shows the original answer, exact answer character spans, exact source IDs/offsets/text, stored structured judgments and full provenance. These are inspectable citations, not a claim that quote matching proves semantic correctness. Available outcomes:

- Confirm: retain the calibrated target prediction as formative feedback.
- Override: enter one bounded mark per criterion; the server requires the explicit total to equal the deterministic sum. Criterion marks, evidence, reason and feedback are preserved.
- Escalate: withhold formative marks and require the existing full official workflow.

A missed critical error cannot be confirmed. Every check records target-relative error against the asset's tolerance, critical-error flag and escalation. Decisions are immutable. A changed result, appeal cycle, calibration source or policy invalidates the old route instead of silently publishing stale feedback. Formative quality audits use `selective_checks`; they are not substitutes for blinded academic calibration labels.

## Integration contracts

- Register `selective.py` ACTIONS/state/report in the shared service extension registry; load `selective_schema.sql` in schema 5 and integrity/migration checks.
- Call `route_result` after successful result persistence and the response transition, in the same transaction. Do not pass a stale pre-transition response row.
- Call `guard_official_participant(db, response, user)` in official review/moderation/release guards. This is mandatory for safe separation of formative exposure from independent assessment.
- Mount `window.CertigradeSelective(ctx).render(target)` using the existing authenticated GUI helper contract; load `static/selective_ui.js` through the local web asset allow-list.
- Optional candidate integration: only after verifying token course/candidate scope, call `candidate_outcomes(svc, db, course_id, candidate_code)`. This returns separately labeled formative outcomes and revalidates every record. It never returns an official released mark.

Seven action keys: `selective_policy_create`, `selective_policy_approve`, `selective_policy_status`, `selective_route`, `selective_assign`, `selective_inspect`, `selective_check`. Inspection is POST because it records exposure. All mutations require existing session/CSRF and course authorization. Route history is append-only with expected versions and scoped idempotency.

Seven tables: `selective_policies`, `selective_policy_approvals`, `selective_policy_events`, `selective_routes`, `selective_assignments`, `selective_exposures`, `selective_checks`. Each carries immutable-history guards and relevant scope/version/independence constraints.

Three reports: `selective_policies`, `selective_routes`, `selective_checks`; owner/operator/release/analyst/auditor, course scoped, audit logged, using the common CSV/XLSX/PDF/JSON exporter. Blind reviewers/moderators receive only restricted operational lists until assigned inspection; they cannot export these reports. The complete policy digest includes the private audit seed; ordinary redacted policy bodies cannot reproduce that full digest without authorized database access.

## Validation scope

`tests/test_selective.py` uses explicit synthetic stored-model fixtures. It tests operative formative acceptance, deterministic sampling, audit withholding, quick checks, criterion sum validation, immutable decisions, evidence exposure exclusion, summative retention, authorization, expired/suspended policy and monitoring, source holds, consequential boundaries, invalid calibration, replay context and idempotency. Focused tests mock healthy monitoring only where necessary to isolate selective logic. `tests/test_v14_assurance.py` verifies the actual 20-label scheduled monitor through system routing, faculty verification, candidate feedback, stale withholding and failed-monitor suspension with no fabricated health or probabilities. `python tools/verify_v14.py` independently reads all 18 new populated report kinds in CSV, XLSX, PDF and JSON and exercises the actual B0 research worker. Passing these checks is not evidence of live model accuracy, browser acceptance, institutional authorization or production capacity.
