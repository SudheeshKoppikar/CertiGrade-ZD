# Recorded verification: CertiGrade-ZD 1.4.2

Generated 2026-09-20T03:57:49+00:00 from the retained artifacts. Database target: **schema 5**. This report records what ran and what remains unavailable; it is not proof of all possible use cases, academic validity or a defect-free system. Generation does not execute any tests or turn absent/blocked evidence into a pass.

## Automated suite

The recorded suite ran **982 tests**, with **0 failures, 0 errors and 0 skips** in 94.643 seconds. Recorded outcome: **successful**. Runtime: Python 3.12.14, SQLite 3.53.1, Linux-6.18.44-x86_64-with-glibc2.39.

These counts describe `artifacts/unittest_summary.json` and its associated `unittest_output.txt`; they must be refreshed after the final source freeze. Counts by module are execution inventory, not a line/branch-coverage percentage. New modules or later source edits are explicitly flagged below.

Sequential source-bound local release checks reconcile with the current source, tools, examples, catalogue and artifact hashes: **true**. See `docs/SYNC_ASSURANCE_AUDIT.md` for the independent report/installation/log reconciliation and retained external limitations.

| Test module | Recorded tests |
|---|---:|
| `test_academic` | 80 |
| `test_audit_regressions` | 4 |
| `test_benchmark_delivery_v142` | 2 |
| `test_cli` | 13 |
| `test_curriculum_v14` | 60 |
| `test_delivery` | 35 |
| `test_engine` | 66 |
| `test_experiments` | 33 |
| `test_extension_regressions` | 3 |
| `test_extensions_http` | 7 |
| `test_governance` | 38 |
| `test_gui_form_contracts` | 3 |
| `test_http_workflow` | 1 |
| `test_ingestion` | 19 |
| `test_integrations` | 34 |
| `test_intervention_integration` | 18 |
| `test_interventions_v142` | 51 |
| `test_recovery_workflows` | 7 |
| `test_release_evidence_sync` | 10 |
| `test_reports` | 27 |
| `test_research_ops` | 29 |
| `test_retrieval` | 41 |
| `test_security_pagination` | 15 |
| `test_selective` | 19 |
| `test_service` | 63 |
| `test_sync_numerical` | 16 |
| `test_sync_research_audit` | 22 |
| `test_sync_workflow` | 11 |
| `test_v13_http` | 7 |
| `test_v14_assurance` | 18 |
| `test_v14_benchmark` | 9 |
| `test_v14_diagnostics` | 24 |
| `test_v14_experiments` | 24 |
| `test_v14_experiments_pretrained` | 8 |
| `test_v14_integration` | 15 |
| `test_v14_method` | 30 |
| `test_v14_replay` | 35 |
| `test_v14_study` | 24 |
| `test_web` | 33 |
| `test_workflow` | 28 |

## Current release-evidence gaps

- The recorded dependency-install attempt did not complete; production serving remains unverified.
- Rendered browser acceptance remains pending: No current successful run recorded.
- Actual pinned local-model acceptance remains pending; the probe is missing or failed.

No actual VCET grading accuracy, handwriting accuracy, live destination receipt or institutional acceptance is inferred from these checks. Failures listed here are retained rather than omitted from the release record.

## Version 1.4 integrated workflows

The retained integration artifact has status **passed**. Its sources are synthetic and its faculty accounts are test accounts.

| Integration check | Recorded outcome |
|---|---|
| Approved original source, immutable chunks and passed real BM25 gold retrieval gate | Recorded pass |
| Persisted blind correction and exact source/answer evidence links | Recorded pass |
| Actual 20-label scheduled monitor, approved policy, system quick route, faculty verification, formative feedback, stale revocation and no-label suspension | Recorded pass |
| All three counterbalanced study conditions completed by three isolated synthetic participants, including final judgments and questionnaire | Recorded pass |
| Queued approved dataset executes actual B0 lexical research workflow, leakage audit and held-out metrics | Recorded pass |
| Approved queued paired intervention audit executes the actual bounded engine for frozen held-out synthetic answers and both report projections | Recorded pass |

The monitoring/verification scenario uses actual application monitoring and policy functions over stored synthetic reference labels. The clock is moved only to make a due schedule immediately executable; no health/probability success is substituted. Faculty verification and later stale withholding remain separate from official final marks. The B0 research case executes the algorithm locally on synthetic annotations; it is not a live LLM accuracy result. The three synthetic study participants establish software sequence/condition behavior, not a human usability or automation-bias finding.

Numerical tests exercise declared fuzzy node rules, CNFN/matching variants, diagnostics, calibration, finite-sample conformal boundaries and bounded retries. Signed-archive tests exercise signatures, external trust, rights grants, retained histories, tamper rejection and deterministic replay boundaries. These are tested contracts, not proof that authentic source labels or model judgments are correct.

## Populated reports and independent readback

The current application registry contains **55 report kinds**, each with CSV, JSON, XLSX and PDF, for **220 expected combinations**. Reconciliation with recorded populated readers: **complete**.

| Report group | Evidence status | Distinct kinds | Successful populated readbacks / recorded |
|---|---|---:|---:|
| Core reports | Recorded pass | 14 | 56/56 |
| Earlier extension reports | Recorded pass | 9 | 36/36 |
| Version 1.3 extension reports | Recorded pass | 12 | 48/48 |
| Version 1.4 extension reports | Recorded pass | 20 | 80/80 |

Readers reopen real generated bytes using csv/json, openpyxl and pypdf. Each counted successful record has positive row count and a passed read-back result; every current kind/format must appear exactly once across the four groups to establish completeness. Data are synthetic, including model provenance fixtures and injected outbound transport receipts. PDF text extraction is not every page's visual QA; openpyxl readback is not every spreadsheet application's interoperability. ERP-specific batch contracts may expose fewer formats than general reports.

The supplied OCR scenarios use clean generated English print and require actual installed OCR/PDF executables when exercised. They do not establish handwriting/Marathi recognition or automatic diagram interpretation. Diagram/mixed originals retain a faculty route. Academic report fixtures use explicit artificial policy/roster/marks, not inferred VCET grading regulations.

## Database, installation and local load

The schema inventory records 96 tables, 759 columns, 234 foreign-key columns, 234 triggers and 349 schema objects. This is an introspection inventory; a deployed database still needs its own `check` result.

Recorded **pass** for `certigrade_zd-1.4.2-py3-none-any.whl`, application 1.4.2, schema 5. Its integrity, foreign-key, audit and exact schema checks passed; 349 schema objects were checked.

Wheel verification checks packaged assets, isolated imports and a newly initialized database. It does not claim a clean dependency download or a deployed Waitress/TLS service. Current installed runtime-dependency versions, when measured, are recorded in the wheel artifact.

Recorded dependency attempt for `waitress==3.0.2`: attempted=True, installed=False. Command: `python -m pip install waitress==3.0.2 --disable-pip-version-check --retries 0 --timeout 15`. Outcome: No matching distribution found; available versions: none from the configured package source. Does not establish absence of the published package. The configured execution environment could not supply it. Install the pinned requirements on the target lab environment and verify the production server there. The wheel-check environment recorded missing runtime packages: waitress. Package asset checks are distinct from exercising those runtime services.

Recorded schema-5 synthetic concurrency **pass**: 200 responses, 8 workers, 200 duplicate retries and 200 persisted results. Intake 2.5952 s; fixture processing 2.8584 s; a 50-response page 0.0075 s.

These are local synthetic application timings, not LLM throughput, sustained OCR capacity, campus network performance or multi-host failover. The separate `v14_benchmark_demo.json` is explicitly a synthetic engine benchmark and cannot substantiate model latency. No real GPU/model accuracy measurement is inferred from a synthetic benchmark. Successful database hashes/constraints do not detect replacement of an entire database and keys without an independently retained checkpoint.

## Browser and actual-model status

Current browser artifact: **not_run**, passed=False. Reason: No current successful rendered run is recorded.

JavaScript syntax evidence covers 11 files; all current file hashes reconcile: true. This is syntax validation only.

JavaScript syntax and HTTP transport checks are useful but do not establish rendered layout, focus/keyboard behavior, accessible controls, clicks or browser downloads. Only a successful actual browser run can close that gate.

Current live probe: passed=false, endpoint `http://127.0.0.1:11434`, academic_acceptance=False.

| Actual service probe | Outcome | Recorded cause |
|---|---|---|
| inventory_and_judge_identity | Failed/blocked | URLError: <urlopen error [Errno 111] Connection refused> |
| generation_and_judge | Failed/blocked | inventory_and_judge_identity |
| pinned_embeddings | Failed/blocked | ValueError: explicit installed model name and approved SHA-256 digest required for each enabled probe |
| pinned_semantic_known_fact_probe | Failed/blocked | ValueError: explicit installed model name and approved SHA-256 digest required for each enabled probe |

A live connectivity/structured-output pass would still not establish academic acceptance. Authentic held-out faculty data, selected pinned model/embedding/verifier assets, hardware measurements and institutional sign-off remain required. Local synthetic providers are never substituted for failed real service probes. Any optional pretrained B1 run requires its actual pinned local weights and tokenizer; small fixture or tanh-encoder runs do not establish pretrained-model accuracy. Optional crossed mixed-effects analysis requires pandas/statsmodels, suitable measured rows, successful convergence and retained results; absence of an executed fit is not a pass.

## Traceability and evidence custody

The selected interface ledger records catalogue 1.4, 155 defined use cases, 126 API actions, 14 CLI commands and 53 report kinds. Current interface reconciliation: false. Its 716 observed test outcomes do not reconcile with this suite; its execution references must be refreshed after the final test run. An interface mapping is not proof of every conceivable scenario or authentic institutional acceptance.

Use `docs/DISSERTATION_TRACEABILITY_V14.md` for the current 22 functional requirements, six use cases, B0–B7 and 14 ablation families. This matrix maps implementation and procedures; authentic experiments, consented faculty study, numerical performance targets and VCET deployment acceptance remain distinct deliverables.

Source/test manifest digest at report generation: `b03879317920a066046af46c48176389e4f47aefc7f7c9f8857758c0fa61e34c`. **Executed-source reconciliation: true.** The suite recorded identical source/test bytes before and after execution, and its retained per-file manifest exactly matches the current files. The following hashes identify the exact evidence consumed:

| Artifact under `artifacts/` | SHA-256 |
|---|---|
| `browser_sync_status.json` | `ec4e82e39ae336ebc2e99ec8521e2e7adbd67f208ea70cf73b7ef53d7c8ae389` |
| `dependency_install_status.json` | `da86b61953474c59a78b887e87c6482d0076eebf3e83ccbfb6ed42ae54b0a771` |
| `export_readback.json` | `703e9e5be9ddce9f83b62938d2ba71a76dfa4e6feee2e1cf8ebe8be1e961701f` |
| `extension_verification.json` | `f12a46e35050277836d385ed080a0af110f29afc137e43195051f76933da1358` |
| `install_verification.json` | `d2d21b7b38dd1e99ae2f88457a2e5ef904d6aff9449e2e07b7f9c2cb90375360` |
| `javascript_syntax_v14.json` | `b2ce60e459c7cba66d84dbaaf01562ead835cbc251569fcca95f6efa78ca6a74` |
| `load_verification.json` | `9dbc48ad8ae07957f671ca9e498bf30092e74e5a2218c082a62c0deaf153297a` |
| `schema_v14_inventory.json` | `a90533a6bb761486ca95d5ec6c6920a410f4f1e14d2bf50dbf6544ac3de336fc` |
| `sync_frozen_source_manifest.json` | `a92bfa68f57c7f0406ed9f2030042d90591b3a39b1c34ec03efe65493854da98` |
| `sync_verification_run.json` | `57e929a6c959e12af282169aa699e30464d93c6a6bfbfb23712a005e1cb7fb04` |
| `unittest_source_manifest.json` | `ff5e3fa63a6c6aea79d5258dbf4256edb855d0566ff8088f0e3da0da4ff9d460` |
| `unittest_summary.json` | `7cb311ebe50cbc4ee741c18040547513a84f199f51d25df2252e70eed46756af` |
| `use_case_verification.json` | `47d91fec60cef4fdb3348438418e4c8a9b548b2dcce6ebdf6c191b0c7adf55c8` |
| `use_case_verification_v14_static.json` | `6f0b45f39dc1e2f0cf5259ea8373c1e038e3e6d4abb0bf8967206c220762abe7` |
| `v13_verification.json` | `88500596c95627fdd9dea6af41f302f195373def4d559536887e053ca96f3c7e` |
| `v14_benchmark_demo.json` | `bc1f21762775a81424626ff6a331d98e37fc55702ae04aed7dd1ec05be78916f` |
| `v14_live_model_probe.json` | `b202c23dc6da6389c551154681cfd8c9f688820e201f290ee0b3fd9a28da671a` |
| `v14_verification.json` | `846d772baaaaf5954f60d7650e61b8a02a0433bd5be0f054638a6c2ea78e36ae` |

## Reproduce and update

Install the documented dependencies/native tools, freeze the source, and run the supplied harnesses. Use a disposable database for fixtures and retain actual failures:

```console
python tools/run_tests.py
python tools/verify_exports.py --out artifacts/export_readback.json
python tools/verify_extensions.py
python tools/verify_v13.py
python tools/verify_v14.py --output artifacts/v14_verification.json
python tools/verify_load.py
python -m pip wheel --no-deps --no-build-isolation --wheel-dir dist .
python tools/verify_install.py dist/certigrade_zd-1.4.2-py3-none-any.whl --out artifacts/install_verification.json
python tools/write_test_report.py
```

Build the wheel before its verification command; the student/module guides explain the environment, GUI/native tools and actual-model setup. Run browser and actual-model probes only with their real prerequisites, preserve failed attempts, and regenerate this report after updating artifacts. The report writer itself does not rerun or repair evidence. Institutional evaluation additionally covers approved grading/attainment policies, source and participant rights, candidate identity/ERP mappings, actual delivery receipt, TLS/service operations and a restore drill.
