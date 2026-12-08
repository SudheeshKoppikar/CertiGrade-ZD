> Historical foundation document retained from version 1.3. Read STUDENT_IMPLEMENTATION_V14.md and DISSERTATION_TRACEABILITY_V14.md for version 1.4 changes and current verification.

# CertiGrade-ZD revision 1.3

Release date: 2026-09-19. Application version **1.3.0**; database schema **4**. This revision adds missing operational workflows, strengthens integrity controls and expands the student implementation and acceptance material. It preserves the rule that official marks require two independent faculty reviews, moderation and separate release.

## Added and completed workflows

- **Package rejection and recovery:** an independent moderator can reject a draft with an immutable reason/history, requiring a new package version. An authorized local server administrator can recover a lost password through a prompted, audited command that revokes sessions while preserving role, disabled status and MFA enrollment.
- **Faculty allocation and conflicts:** independently approved assignment policy; distinct per-response, per-cycle review/moderation/release assignments; versioned reassignment of unfinished work; advisory deadlines and overdue reporting; prospective recusals enforced by both GUI and direct service actions.
- **Assessment defects and investigation:** response-specific or package-wide issue holds retain impact snapshots, cancel live jobs, fence late completions and reopen affected releases for fresh review. Issue dismissal/correction requires independent investigation. Reporters and investigators remain excluded from affected marking/release, including later appeal cycles. Corrections link a different approved package without silently transferring old marks.
- **Academic outcomes:** approved PO/PSO mappings combine explicitly weighted exam CO attainment and optional approved survey aggregates. Survey revisions, response minima, respondents/population denominators and pending-data withholding are explicit. Cumulative plans support declared curriculum equivalences, credit rules and latest/highest/all-attempts repeat policies, with earned-credit deduplication.
- **Research governance:** independent reference-label approval, target-specific critical-error annotations, append-only reference corrections, frozen isotonic/conformal assets, exact package/model/engine binding and held-out research advice. Assigned owners can record research quick checks. Labeled monitoring preserves denominator and reference validity, can suspend an asset and optionally pause a course. Advice and quick checks cannot release or change official marks.
- **Opt-in delivery:** staff-verified candidate email mappings; explicitly queued generic SMTP notifications; configured HTTPS ERP transfer; durable jobs, bounded attempts, matching receipts, stable retry keys and stale-source checks. Release, appeal and revised-release events create candidate notifications. No authentic external message or ERP transfer was performed during development verification.
- **Owner OCR preparation:** the GUI now exposes the already-authorized owner upload, OCR and draft-edit operations. Final transcription verification remains operator-only. The strengthened existing HTTP exercise checks owner preparation, denied owner verification and successful operator handoff.
- **GUI, database and exports:** new workflow, academic, governance and delivery controls are connected to persisted service actions. Twelve added report kinds extend the catalogue from 23 to **35**, all through the shared CSV/XLSX/PDF/JSON exporters.

The twelve new report keys are `academic_outcomes`, `academic_survey`, `academic_cumulative`, `workflow_assignments`, `workflow_conflicts`, `workflow_issues`, `governance_assets`, `governance_labels`, `governance_monitoring`, `governance_quickchecks`, `delivery_outbox` and `delivery_attempts`.

## Concrete defects corrected during rechecking

| Finding | Correction and practical result |
| --- | --- |
| Database `check` accepted a missing immutability trigger, a same-name no-op trigger or a removed live-job unique index. | Version-aware schema-object verification now checks supported definitions and rejects altered schemas. Check, backup and startup inherit the protection; verification does not silently repair the source. Four independent regressions first reproduced the failures and then passed. |
| A timezone conversion overflow could become a server error; assignments could be created after a stage had already completed. | Input validation now rejects invalid date boundaries and impossible completed-stage allocations. Concurrent assignment revisions retain one winning update. |
| Investigation/assignment text could expose previous marks to blind faculty, while hiding all investigation notes could make accountable issue resolution impossible. | Ordinary state/reports preserve blindness. An explicit inspection records the investigator, reveals purpose-specific notes and permanently excludes that person from affected marking/release. Research quick-check reasons receive corresponding blinding. |
| Appealed or corrected monitoring references could disappear from a denominator or make historical validation appear current. | Registered stale cases remain visible and block valid rates until an eligible approved replacement exists. Prior monitoring windows keep historical values and expose whether their references remain current. |
| One ambiguous critical-error flag could be reused for different analytic/fuzzy targets; correcting a reference risked losing provenance. | Critical errors are method-specific, with a documented explicit shared-scope compatibility declaration. Corrections append independently approved label revisions; dependent old assets become unavailable and require explicit refitting/approval. |
| A held-out candidate could repeat calibration answer content under a different candidate code. | Assessment advice rejects matching calibration answer hashes as well as calibration-student reuse. |
| Highest-attempt cumulative selection could choose a compulsory-component failure over a pass when grade points tied. | Passing status now breaks a grade-point tie before raw percentage, then semester order resolves remaining ties. Credit and pending-attempt controls remain explicit. |
| Transport retry/configuration and receipt ambiguity could cause a misleading local acknowledgment. | Endpoint/recipient/source bindings, strict bounded receipt parsing, unchanged remote idempotency keys, lease fencing and post-send revalidation distinguish acknowledged, blocked, retryable and ambiguous outcomes. Expired-lease recovery commits before checking new transport configuration, so a disabled or misconfigured destination cannot roll back crash recovery. An external send still requires destination reconciliation when its outcome is uncertain. |
| All-course governance reports could lack a course-visible export audit entry. | Each authorized course receives its own report-request event and scoped row count, with consistent report metadata. |

## Executed verification

The final recorded automated run passed **550 tests, with zero failures, zero errors and zero skips**. Independent readers checked **140 report-format combinations: 35 report kinds × four formats**, with all combinations populated and no failures. The three read-back evidence groups contain 56 original, 36 revision 1.2 and 48 revision 1.3 combinations.

The use-case verifier maps every implemented **78 public API actions, 12 CLI commands and 35 report kinds** to the ledger. It validates referenced database tables and named test methods. Its evidence is in `artifacts/use_case_verification.json`; the suite and export evidence are in `unittest_summary.json`, `export_readback.json`, `extension_verification.json` and `v13_verification.json`.

These checks use the documented development environment and synthetic records. Model-protocol doubles and injected transport receipts are not actual model, SMTP or VCET ERP acceptance. PDF read-back verifies extracted content and record information; it does not prove every visual property or every spreadsheet application's interoperability. `TEST_RESULTS.md` is the detailed evidence record.

## Use-case completeness and remaining scope

The reviewed ledger contains **126 cases**: **104 implemented with local acceptance obligations, five partial, 16 explicitly unimplemented and one external-acceptance case**. The catalogue is exhaustive against the reviewed source requirements and implemented public interfaces. It does not claim to enumerate or solve every possible future institutional scenario. Missing cases are backlog entries, not passing tests or completed functionality.

The remaining engineering scope includes automatic licensed curriculum-source ingestion, institutional SSO, autonomous diagram interpretation, the source's production selective-release/quick-verification branch, cause-specific automatic retries, direct review supersession, governed identity reassignment/bulk assessment migration, retention erasure/legal holds, signed full model/index archives and continuous monitoring, governed effective-interval activation/gold-query gates, a separate retrieval reranker, granular evidence relinking/reason taxonomy, complete retrieval/latency/token-cost telemetry and multi-host failover. OP-49 and OP-113 overlap intentionally because the earlier direct-review-correction identifier is retained; they do not represent two distinct implemented features or two unique engineering gaps. Implementing these capabilities needs additional engineering and, where relevant, actual institutional policies or service contracts. This release does not claim that every source gap is closed.

Real browser execution/accessibility, selected live-model grading validity, authentic handwriting/languages, approved VCET academic rules, target-host capacity/recovery and actual ERP/SMTP destination acceptance remain outstanding. Current browser/model artifacts report their actual unavailable outcomes. Running HTTP tests or supplying a browser script cannot convert those exercises into passes. Actual department use requires the scoped acceptance exercises in `ACCEPTANCE.md`.

## Upgrade and student starting point

Preserve the earlier matching source release and stop the web, grading worker and delivery worker. Schema **1, 2 and 3** databases have supported migration paths to **4** through a verified exclusive backup:

```bash
python -m certigrade --db data/training.sqlite3 upgrade --backup data/training-before-v4.sqlite3
python -m certigrade --db data/training.sqlite3 check
```

Choose a new backup filename. Restart only when the check confirms schema 4 and valid integrity/audit/schema evidence. Unsupported or altered source schemas must not be relabeled manually. A failed migration rolls back its transaction. Restore an untouched backup to a new path and use its matching earlier application for rollback; retain post-upgrade work for reconciliation. Protect the MFA master key separately from database backups. Database backups do not include model weights or institution-owned transport credentials.

Students should start at `README.md` and the student handbook, then use `WORKFLOW.md`, `ACADEMIC.md`, `GOVERNANCE.md`, `DELIVERY.md`, `SECURITY.md` and the existing ingestion/model guides. `USE_CASE_AUDIT.md` is the readable detailed ledger; `use_cases.json` is its machine-readable counterpart. The revision 1.1/1.2 notes remain historical records; the current traceability matrix and this release note supersede their implementation-status statements.
