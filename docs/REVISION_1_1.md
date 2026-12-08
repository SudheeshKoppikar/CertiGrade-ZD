> Historical foundation document retained from version 1.3. Read STUDENT_IMPLEMENTATION_V14.md and DISSERTATION_TRACEABILITY_V14.md for version 1.4 changes and current verification.

# CertiGrade ZD revision 1 1 audit and implementation changes

This revision replaces the previous package. It implements the supervised single-question text assessment workflow; it does not implement every research component or every possible institution-wide use case. Start with README.md, then the updated handbook. The expanded 62-case operational checklist is docs/USE_CASE_AUDIT.md. The original PDF has six numbered use cases and 22 functional requirements; the 62 operational scenarios are an additional engineering checklist.

## Corrections and additions

| Area | Revised behavior |
| --- | --- |
| Incorrect submitted answer | Withdraw with a reason; an operator creates a linked corrected replacement for the same candidate and package. Original content remains immutable. Correction chains are retained; conflicting forks are rejected. |
| Database upgrade | Version 1 to 2 migration preserves IDs, child rows and audit history. The upgrade command creates a verified backup first. Failed migration rolls back. |
| GUI | Replacement form and history, historical decisions, appeal resolution and review cycles; new report cards; precision and input-boundary corrections. |
| Reports | Fourteen types: marks, provisional, feedback, moderation, appeals, evidence, workload, audit, package, research, errors, summary, criterion, release_history. |
| Summary semantics | Per-package counts and statistics from current authoritative releases. No invented semester totals, pass policy or CO attainment. |
| Criterion semantics | Individual reviewer criterion marks subject to visibility rules; not adjudicated criterion scores inferred from a total. |
| Release history | Retained earlier/current release cycles and explicit superseded or under-appeal labels. |
| Export integrity | CSV formula protections, strict row/metadata checks, lossless XLSX text/control/precision handling or explicit rejection; PDF font/script checks prevent unreadable output. JSON remains canonical. |
| Authorization | Corrected auditor replay leakage and cross-course audit metadata disclosure; role/course controls exercised through actual HTTP. |
| HTTP boundary | Full Origin validation, malformed Host rejection, duplicate query rejection, bounded JSON nesting and controlled invalid-text errors. |
| Worker state | Invalid huge results are rejected; a newer failed attempt cannot display an older attempt as its current result. |
| Mathematics | Correct decimal conformal rank; complete-student coverage denominator; student-based small-group flags; replay validates provenance as well as score. |
| Backup and check | Read-only existing-file verification of application schema, integrity, foreign keys and audit. Missing/unrelated databases fail; destinations cannot be overwritten. |
| Startup | New initialization validates credentials before creating the database. Existing nonempty files require upgrade, not initialization. |

## Executed evidence

The final automated run passed 232 tests with zero failures, errors or skips. Read artifacts/unittest_summary.json and artifacts/unittest_output.txt for exact environment and test names. This is a count of executed tests, not a completeness percentage.

All 56 combinations of 14 report types and four formats were generated and independently read back with every report populated. Evidence is artifacts/export_readback.json. Reproduce it with requirements-test.txt and tools/verify_exports.py. The integrated workflow exercised two independent reviews, adjudication, release, appeal, fresh reviews, a new moderator, revised release, deterministic replay, audit verification and consistent backup reopening. The real HTTP test additionally exercises separate authenticated sessions and the report authorization matrix.

A Python wheel was built and inspected for required GUI/schema/experiment files; isolated imports and module entry points passed. artifacts/install_verification.json records that check. Dependency installation on a clean VCET host and the Waitress/TLS service deployment have not been executed here.

## Existing installation upgrade

Stop the web and worker before replacing source or upgrading. Keep the previous source archive. Run from the revised extracted project root, using its virtual environment:

```text
python -m certigrade --db data/training.sqlite3 check
python -m certigrade --db data/training.sqlite3 upgrade --backup data/before-v2.sqlite3
python -m certigrade --db data/training.sqlite3 check
```

Choose an unused backup filename. Inspect schema_version 2 before restarting. For rollback, restore the pre-upgrade backup to a new path and run the earlier compatible source against it. Preserve later records for reconciliation. Detailed Windows and Linux instructions are in the handbook and OPERATIONS.md.

The offline experiment evaluator is now version 2. Retain old manifests/results; fit a newly named version-2 manifest and evaluate again. Do not rewrite an old manifest version by hand. The supplied synthetic examples have been regenerated from the unchanged sample dataset.

## Remaining completion boundaries

A Chromium process restriction prevented browser execution in this environment. The expanded Playwright script is supplied but is not recorded as passed. Real-model accuracy, faculty usability, campus concurrency, power-loss behavior, TLS deployment and institutional acceptance require actual local execution.

Raw PDF/OCR and diagram ingestion, dense hybrid retrieval, independently validated semantic entailment, online calibration/selective acceptance, automated drift monitoring, SSO/MFA, student self-service and full examination/semester/CO-attainment integration remain outside this release. GUI state currently loads the authorized course data without server pagination; establish a measured workload limit before real use. The requirements matrix and use-case checklist name these gaps explicitly.

No automatic grade release is enabled. This package is suitable for reproducible student implementation and supervised evaluation within its stated scope; no defect-free or universal-coverage certification is claimed.
