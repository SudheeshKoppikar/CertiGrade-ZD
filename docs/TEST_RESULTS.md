> Historical foundation document retained from version 1.3. Read STUDENT_IMPLEMENTATION_V14.md and DISSERTATION_TRACEABILITY_V14.md for version 1.4 changes and current verification.

# Executed verification for version 1.3

## Observed local results

Generated on 2026-09-19T12:56:36+00:00 from the included artifacts. The final automated suite ran **550 tests with 0 failures, 0 errors and 0 skipped tests**. It used Python 3.12.14 and SQLite 3.53.1 and took 39.112 seconds. These are actual recorded development-environment checks, not a percentage of all possible behavior, an academic acceptance certificate or a guarantee of defect freedom.

| Verification area | Executed tests |
| --- | --- |
| Academic policies, CO/PO/PSO attainment, surveys and cumulative GPA | 80 |
| Exact schema objects and restored database integrity guards | 4 |
| Initialization, migration, backup and restoration commands | 13 |
| ERP/email outbox, transport contracts, receipts and retry ambiguity | 35 |
| Structured grading, fuzzy mathematics and adversarial inputs | 64 |
| Offline calibration and experimental metrics | 33 |
| Independent extension and migration regressions | 3 |
| OCR, academic, portal and security actions through HTTP | 7 |
| Approved labels, calibration, conformal intervals and monitoring | 38 |
| Complete core workflow through loopback HTTP | 1 |
| Originals, actual OCR, diagrams and concurrent correction | 19 |
| Candidate access, appeals, ERP snapshots and privacy | 34 |
| Password recovery and package rejection history | 7 |
| CSV, JSON, XLSX and PDF boundaries and formula protection | 27 |
| Hybrid retrieval, semantic verification and model adapters | 39 |
| Encrypted TOTP, replay/lockouts and response paging | 15 |
| Core faculty workflow and persistent database invariants | 63 |
| New workflow, delivery, governance and academic HTTP contracts | 7 |
| HTTP authentication, authorization and transport validation | 33 |
| Faculty assignments, conflicts, issue holds and investigation | 28 |

Complete test names and observed outcomes are retained in `artifacts/unittest_output.txt` and `artifacts/unittest_summary.json`. The interface ledger reads the recorded log; it does not manufacture passes from the existence of test methods. HTTP tests exercise real application requests and responses. JavaScript syntax checks and HTTP checks do not establish rendered browser layout, keyboard accessibility or every click path.

## Use-case completeness and remaining scope

The checked catalogue contains **126 defined operational use cases** and maps all **78 public API actions, 12 CLI commands and 35 report kinds**. The verifier checks those mappings against the actual implementation, database tables and named test methods. It is an interface and evidence reconciliation check, not proof that all conceivable real-world use cases have been implemented.

| Catalogue disposition | Cases |
| --- | --- |
| Implemented with local acceptance evidence | 104 |
| Partial, with explicit remaining limits | 5 |
| Not implemented | 16 |
| Deployment or institutional validation required | 1 |

“Implemented with local acceptance evidence” describes the implemented case and its declared local evidence. It does not imply that a browser, real model, real delivery destination or VCET operator accepted it. `docs/USE_CASE_AUDIT.md` supplies prerequisites, actors, normal/alternate/error flows, GUI/API entry points, persistent records, reports, evidence and explicit limits. The machine-readable source is `docs/use_cases.json`; executed reconciliation is `artifacts/use_case_verification.json`.

The remaining dispositions are retained openly rather than reclassified as complete:

| Case | Required capability or remaining scenario | Disposition |
| --- | --- | --- |
| OP-20 | Author per-level descriptors, accepted alternatives, misconception IDs, criticality and source anchors. | Partial, with explicit remaining limits |
| OP-26 | Identify affected cohort and create approved reassessment without silent mark overwrite. | Partial, with explicit remaining limits |
| OP-38 | Choose auto-accept, quick-verify or full review with cause-aware retry and monitored limits. | Partial, with explicit remaining limits |
| OP-48 | Reassign conflict-free reviewer, expire assignment, record conflict and escalation. | Partial, with explicit remaining limits |
| OP-49 | Correct erroneous review without deleting original and without losing independence. | Not implemented |
| OP-62 | Follow approved retention/erasure, access revocation, key/backup handling and notification procedure. | Partial, with explicit remaining limits |
| OP-108 | Automatic curriculum-source registration and licensed chunk extraction | Not implemented |
| OP-109 | Institutional SSO/LDAP login and automated affiliation lifecycle | Not implemented |
| OP-110 | Autonomous diagram interpretation and vision grading validation | Not implemented |
| OP-111 | Activate source three-way selective grading and quick-verify branch | Not implemented |
| OP-112 | Cause-specific automatic retries and adaptive evidence retrieval | Not implemented |
| OP-113 | Correct a submitted review while retaining independent scoring conditions | Not implemented |
| OP-114 | Correct candidate identity or migrate assessment versions in bulk | Not implemented |
| OP-115 | Apply approved retention erasure and legal-hold lifecycle | Not implemented |
| OP-116 | Signed archival exports and complete model/index replay | Not implemented |
| OP-117 | Continuous scheduled drift and subgroup monitoring | Not implemented |
| OP-118 | Institutional browser, accessibility, deployment and live-model acceptance | Deployment or institutional validation required |
| OP-122 | Govern assessment/source-version effective intervals and gold-retrieval activation gates | Not implemented |
| OP-123 | Configure and validate a governed retrieval reranker | Not implemented |
| OP-124 | Relink criterion evidence and use a governed review-reason taxonomy | Not implemented |
| OP-125 | Record complete retrieval, latency and token-cost telemetry | Not implemented |
| OP-126 | Demonstrate multi-host failover and distributed queue consistency | Not implemented |

## OCR, academic calculations and complete workflows

The ingestion tests and extension harness ran actual Tesseract on a generated PNG and a scanned PDF rendered by Poppler. They retained original bytes, checked original/page hashes, corrected a draft, created an immutable verified answer and completed two faculty reviews, moderation and release. A diagram original followed faculty marking, with the text-only machine path refused. These clean printed English fixtures do not validate handwriting, Marathi OCR or automatic diagram interpretation. Every real transcription still requires human verification.

Academic checks cover required and best-of questions, explicit not-attempted versus missing answers, absent/exempt rosters, required-component failures, weighted grades, semester aggregation, CO denominators, approved PO/PSO mapping, survey corrections and cumulative GPA. Values come from current released faculty decisions and approved policy versions. Missing or unapproved required data and open appeals withhold final aggregates.

The saved PO/PSO sample has direct attainment **100%**, independently approved indirect attainment **75%**, direct/indirect weights 80/20, and combined attainment **95%**. Its survey contains six attaining responses among eight respondents from a population of ten. The cumulative fixture gives GPA 8 with three included and earned credits. Separate tests verify 3-credit/8-point plus 4-credit/0-point courses give CGPA 3.43 and three earned credits. Retakes test latest, highest and all-attempts rules, without repeated earned curriculum credits. A same-point pass outranks a compulsory-component failure under highest selection. These policies and records are synthetic examples, not VCET regulations.

Faculty workflow checks cover independently approved assignment policies, conflict declarations, expired/reassigned work, issue-driven holds and investigator separation from marking. They verify rejection of a defective package with retained reasons and an approved corrected version, plus audited password recovery. Candidate checks cover released-only access, token revocation/expiry, appeal intake, staff verification, fresh marking and rerelease. Export snapshots become stale when a source release changes. Backup/restore checks retain originals, academic reports, institutional workflow records and audit history.

## Calibration governance and outbound delivery

Governance tests use a provider explicitly named **SYNTHETIC_TEST_DOUBLE**. Its synthetic live-mode metadata exists to exercise provenance checks; it is not a real-model run. The checks cover independent reference/asset approval, target-specific critical-error annotations, annotation correction history, student and identical-answer separation, held-out advice, exact PAVA/conformal mathematics, safe abstention, quick-check assignments and monitoring denominators. An unresolved appealed monitoring label cannot silently disappear from the census. Pending annotation corrections invalidate dependent assets until approval and refitting. Official grading always retains two independent faculty reviews, moderation and separate release; research ACCEPT/QUICK_VERIFY advice does not release marks automatically.

Delivery tests exercise a persisted outbox and controlled transport doubles. They check ERP snapshot freshness, endpoint/receipt contracts, stable idempotency, bounded retry and ambiguous outcomes, email contact revisions, redaction, concurrent workers and cancellation. The populated version 1.3 export fixture uses an injected ERP receipt. **No real VCET ERP request or actual recipient email was sent by these tests.** Supplied HTTPS ERP and SMTP adapters require configured destinations, credentials and separately recorded live acceptance. “Sent” in a synthetic fixture describes the mocked transport acknowledgement, not confirmed institutional receipt.

## Report and export verification

All **35 report kinds** support CSV, XLSX, PDF and JSON. Independent readers reopened **140 report-format combinations** with populated synthetic records:

| Report group | Report kinds | Passed format combinations |
| --- | --- | --- |
| Core | 14 | 56 |
| Version 1.2 extensions | 9 | 36 |
| Version 1.3 additions | 12 | 48 |

Evidence is in `artifacts/export_readback.json`, `artifacts/extension_verification.json` and `artifacts/v13_verification.json`. Readers use Python csv/json, openpyxl 3.1.5 and pypdf 6.10.0. Checks reconcile report rows and exported representations. Formula injection, Unicode/leading-zero preservation, authorization and released-only outputs have separate regressions. PDF text extraction does not establish every page's visual layout or every spreadsheet application's interoperability.

## Database, concurrency and packaged installation

The installed wheel initialized **schema 4** and verified **211 exact database schema objects**, including required trigger/index definitions. SQLite integrity, foreign keys and the audit chain passed. Regression checks reject a removed immutability trigger, a same-name no-op substitute and a missing unique worker index. This closes the earlier gap where checking only table names could mistake an incompletely protected database for a valid one. It does not detect replacement of the entire database without an independent external audit checkpoint.

The local synthetic concurrency fixture processed 200 submissions using 8 workers and 200 duplicate submission retries. It produced exactly 200 persisted results with all jobs completed. Intake took 1.6832 seconds, fixture worker processing 1.0051 seconds, and a 50-response page 0.0055 seconds. This measures local application concurrency; it does not measure LLM inference, sustained OCR throughput, campus networking or multi-host failover.

Wheel `certigrade_zd-1.3.0-py3-none-any.whl` passed isolated imports, packaged SQL/static-asset checks and fresh database initialization. `artifacts/install_verification.json` records the exact package version and available runtime dependencies. The runtime did not have waitress installed. This is not a clean dependency-download test or a production Waitress/TLS deployment test. Migration, schema-guard checking, rollback and restore behavior have their own regression evidence.

## External checks and acceptance still required

The actual local-model probe **did not pass its recorded service probes**. Its recorded endpoint is `http://127.0.0.1:11434` and `academic_acceptance` is `false`. Recorded unsuccessful checks: URLError: <urlopen error [Errno 111] Connection refused>; inventory_and_judge_identity; ValueError: explicit installed model name and approved SHA-256 digest required for each enabled probe; ValueError: explicit installed model name and approved SHA-256 digest required for each enabled probe. The actual evidence is `artifacts/live_model_probe.json`; a synthetic provider is never substituted for this result. Hybrid/semantic adapter tests establish interfaces and deterministic behavior, not real-model academic quality.

The browser artifact records status **not_run**, reason **browser_runtime_unavailable**. See `artifacts/browser_verification.json` for the launch attempt and environment error. No successful rendered browser, accessibility, mobile/zoom, click-through or download acceptance is claimed here. Execute the supplied browser checks on a workstation with the required browser runtime, then conduct the human acceptance scenarios.

VCET must approve actual grading, CO/PO/PSO thresholds, survey evidence, curriculum equivalence and retake rules; establish candidate identity and ERP field mappings; select/pin a model; validate representative faculty-labelled examples; configure and test live transports; and sign the deployment acceptance record. Institutional SSO, autonomous diagram grading, automatic official acceptance, submitted-review revision, bulk identity/version migration, approved erasure/legal hold, signed complete archives and multi-host failover remain subject to the catalogue's explicit boundaries. No authentic VCET grading accuracy, handwriting accuracy or fault-free guarantee is claimed.

## Reproduce the verification

From the extracted project directory after installing the documented Python/native dependencies:

```bash
python tools/run_tests.py
python tools/verify_system.py
python tools/verify_exports.py --out artifacts/export_readback.json
python tools/verify_extensions.py
python tools/verify_v13.py
python tools/verify_use_cases.py
python tools/verify_load.py
python -m compileall -q certigrade experiments tools
```

Build and inspect the wheel with the installation instructions, then run `tools/verify_install.py` on that exact wheel. Run the real-model probe using the explicit installed model names/digests documented in MODEL_VALIDATION.md, and the browser scripts using GUI.md. Retain failed and unavailable results as evidence. Run `python tools/write_test_report.py` only after the recorded evidence is current. Do not use Python -O or PYTHONOPTIMIZE for assertion-based verification scripts. All supplied fixture records and benchmark samples are synthetic.
