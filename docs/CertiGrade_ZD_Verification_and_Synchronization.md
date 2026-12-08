# CertiGrade-ZD: verification and dissertation synchronization

**Current release: 1.4.2 · Engine: certigrade-research-1.4.2 · Database schema: 5**  
**Verification date: 20 September 2026, UTC**

The supplied implementation contains executable paths for the dissertation's **22 functional requirements, six principal use cases and 14 experimental ablation families**, within the boundaries described below. It includes the browser GUI, SQLite persistence, independent faculty review, reports, research instruments and audit/replay facilities. It expands the proposal with operational controls and corrects concrete defects identified during synchronization. These implementation statements do not mean that all proposed scientific outcomes or VCET deployment targets have been demonstrated.

This document describes the latest synchronized release. Earlier 1.3, 1.4.0 and 1.4.1 reports and packages are historical. Paths below are relative to the extracted `certigrade/` project unless explicitly identified as accompanying documents.

## 1. Final recorded checks

| Check | Result for version 1.4.2 |
|---|---|
| Full automated suite | **982 tests passed; no failures, errors or skips; 94.643 seconds** |
| Populated report export/readback | **55 reports in CSV, JSON, XLSX and PDF: all 220 combinations passed** |
| Operational catalogue | **158 cases** map all **126 public actions, 14 primary CLI commands and 55 reports**; **494 test-reference occurrences passed** |
| Concurrency | **200 responses, eight workers, 200 duplicate retries and 200 unique results**; database integrity, foreign-key, audit and schema checks passed |
| Package verification | Fresh **1.4.2 wheel** passed RECORD hashing, exact current source/asset comparison, isolated import-origin checks and new database initialization |
| Source stability | All **13 sequential verification stages** ran against unchanged application, experiment, test, tool, example, catalogue and build/dependency bytes |
| GUI syntax | **11 JavaScript/browser-script files passed syntax checking**; this is not rendered-browser acceptance |
| Independent release consistency | All **seven reconciliation checks passed** |

The database design remains schema 5: **96 tables, 759 columns, 234 foreign-key column references and 234 triggers**, with **349 verified schema objects**. Existing schema-5 installations do not require a fabricated new migration merely because the application patch version changed. Follow the supplied backup and upgrade instructions for older schemas.

Evidence: `artifacts/unittest_summary.json`, `unittest_output.txt`, `sync_verification_run.json`, `sync_assurance_audit.json`, `install_verification.json`, `load_verification.json` and `use_case_verification.json`. All four report groups are retained in `export_readback.json`, `extension_verification.json`, `v13_verification.json` and `v14_verification.json`.

The full suite includes the focused audit/regression tests. Do not add focused counts to 982. Counts describe executed cases, not a line/branch coverage percentage or proof of all possible inputs.

## 2. Where students find the implementation

| Component | Location and use |
|---|---|
| Complete procedure | `docs/STUDENT_IMPLEMENTATION_V14.md`: installation, initial accounts, roles, packages, workers, research, reports and recovery |
| Browser GUI | `certigrade/static/index.html`, `app.js` and module UI files; run the supplied local server and open **http://127.0.0.1:8080** |
| Server and workflow | `certigrade/service.py`, `web.py` and extension modules |
| Database design | `certigrade/schema.sql`, module `*_schema.sql` files and `schema_history/`; SQLite file is created at the configured `--db` path |
| Full requirement mapping | `docs/DISSERTATION_TRACEABILITY_V14.md` |
| Research procedure | `docs/V14_EXPERIMENTS.md`; `experiments/workflow.py` and `ablation_catalog.py` |
| Source/package governance | `docs/V14_CURRICULUM.md` |
| Human study and signed archives | `docs/V14_STUDY_REPLAY.md` |
| Current test interpretation | `docs/TEST_RESULTS_V14.md` and `docs/SYNC_ASSURANCE_AUDIT.md` |

The implemented stack is Python/WSGI, browser JavaScript and SQLite. References to a proposed FastAPI/PostgreSQL/vector-server/UUID architecture should be revised to match these actual choices. Genuine model services and optional native dependencies require installation and approval on the institution's host. The package does not ship a production student database, live credentials or a private signing key.

## 3. Functional requirements: all 22 mapped

“Implemented” below means an executable path and relevant regression evidence exist. Each qualification remains part of the implementation claim. FR identifiers use Chapter 5's FR-01–FR-22 consistently.

| Requirement | Implemented behavior | Source/evidence and necessary boundary |
|---|---|---|
| FR-01 | Immutable course/assessment source and package versions; independent activation | `curriculum.py`, `service.py`; integer IDs/versioned assets implement the conceptual version model |
| FR-02 | Original source registration, rights, dates, digests, extraction/OCR and approval | `curriculum.py`, `ingestion.py`; approved originals and optional Poppler/Tesseract remain deployment inputs |
| FR-03 | Stable exact-text evidence atoms, anchors, checksums and package binding | `curriculum.py`, `retrieval.py`; exact candidate-pool gold gates enforced |
| FR-04 | Bounded criterion maxima, five-level descriptors, concepts and misconceptions | `engine.validate_package`; subject experts must validate rubric content |
| FR-05 | Versioned membership sets, hierarchy and complete node-specific rule tables | `fuzzy.py`, `engine.py`; monotone rule indices do not prove monotone final height scores |
| FR-06 | Scoped response intake, answer hashes, size checks, idempotency and transcription review | `service.py`, `ingestion.py`, `web.py`; heuristics do not guarantee de-identification or attack detection |
| FR-07 | Course/version/access/date-filtered BM25, dense/hybrid and controlled reranking | `retrieval.py`, `curriculum.py`; actual dense/reranker model quality remains unmeasured |
| FR-08 | Criterion-specific evidence packets; untrusted text remains data | `engine.py`; research controls do not disable production source authorization |
| FR-09 | One-to-seven registered views with closed probability/span/rationale schema | `adaptive.py`, `engine.py`; views may be statistically dependent |
| FR-10 | Exact citation/span validation and optional pinned semantic verification | `retrieval.py`, `engine.py`; exact text matching alone is not entailment |
| FR-11 | Deterministic analytic criterion/total arithmetic | `engine.py`, `service._review_marks`; model prose does not set official totals |
| FR-12 | CNFN possibility constructions, degree of match, rule traces, fuzzy mark and raw DC | `fuzzy.py`, `adaptive.py`; possibility variability is not a calibrated probability |
| FR-13 | Measured diagnostics and independently fitted isotonic/logistic/beta/composite mappings | `diagnostics.py`, `governance.py`, `calibration_v14.py`; lexical shift is a proxy and missing components remain unavailable |
| FR-14 | Finite-sample conformal score intervals with full-support extreme-rank handling | `governance.py`, `calibration_v14.py`; student-cluster exchangeability is an assumption |
| FR-15 | Separate formative accept, quick verification, full review and audit sampling | `selective.py`; summative grades retain independent faculty release gates |
| FR-16 | Bounded retrieval expansion, extra views, schema repair and verifier fallback | `adaptive.py`, `engine.py`; actual batch/token reservations and hard stop conditions enforced |
| FR-17 | Criterion review/correction, exact evidence relinking, reasons, override and escalation | `assurance.py`, `workflow.py`, `selective.py`; closed or exposed reviews use adjudication/appeal |
| FR-18 | Immutable review/reference/configuration histories; explicit approval for new assets | Schemas, assurance/governance/research modules; no silent online retraining |
| FR-19 | Signed scoped archives, external trusted-key checks and deterministic retained replay | `replay.py`, `study.py`; external weights are identified, not bundled; archived code is not automatically executed |
| FR-20 | Role/scoped CSV, XLSX, PDF and JSON reports | `reports.py` and module reports; all 220 populated combinations passed readback |
| FR-21 | Operational/research diagnostics, monitor windows, approved schedules and benchmarks | `research.py`, `governance.py`, `assurance.py`; fixtures do not establish GPU cost or fairness |
| FR-22 | Policy suspension, current-gate revalidation and stale/failure withholding | `selective.py`, `assurance.py`, `workflow.py`; historical records remain retained |

Named per-requirement tests and dissertation page references are retained in the detailed traceability document. The mapping includes declared architecture and scope differences; it does not silently assert that every earlier proposal detail was implemented verbatim.

## 4. Principal use cases: all six mapped

| Use case | Implemented sequence | Important alternate path |
|---|---|---|
| UC-01: govern and activate package | Source upload/inspection → independent source/gold approval → passing gate → binding/rubric/rules → package approval → combined gate → activation | Changed gold or overlapping versions require explicit valid reactivation |
| UC-02: evaluate response | Authorized intake → queue → current-gate checks → retrieval/views/verification → retained analytic/fuzzy result | Lost authorization before publication discards machine output; missing model/support fails closed |
| UC-03: quick verification | Formative allocation → recorded inspection → confirm/criterion override/escalate → separate feedback | Expiry, stale monitoring, suspended source or prior participation withholds feedback/excludes reassignment |
| UC-04: full review/adjudication | Two independent blinded faculty reviews → permitted corrections → independent moderation → separate release → formal appeal | Closed correction windows and new cycles preserve history and participant exclusions |
| UC-05: reproduce/audit | Authorized inspection/export → independently trusted signature → manifest checks → deterministic replay | Redaction, missing rights/assets, tampering or incompatible provenance produce explicit limits/failure |
| UC-06: monitor/suspend | Approve reference asset/schedule → due worker window → inspect metrics → suspend or governed recovery | Missing labels, stale monitoring, lost authority and failed runs prevent selective acceptance |

Official response/review/release state and formative route/check state are separate persisted histories. Research and study outputs do not overwrite official marks.

## 5. Experimental scope: B0–B7 and 14 ablation families

The final synthetic research run processed **40 artificial records** and produced **320 predictions across B0–B7**. B0 executed actual TF-IDF nearest-exemplar regression. Default B1 trained a small ordinal neural encoder from scratch on invented labels. **B2–B7 used explicitly synthetic judge fixtures, not a live language model.** B1's optional pinned local pretrained-Transformer path exists, but its genuine dependency/weight/training run remains pending. These results do not demonstrate superiority on real student answers.

| Family | Executable comparison/instrument | Boundary |
|---|---|---|
| 1 | Matched with-context versus no-context research scoring | Same views, rubric, seeds and CNFN/rules; operational retrieval gates retained |
| 2 | BM25 versus dense versus hybrid RRF | Real pinned embeddings and gold labels required for authentic evaluation |
| 3 | Reranking/diversification switches | Record actual adapter execution and failures |
| 4 | Random/wrong-course context control | Research-only donor control; source-scope denial remains a result |
| 5 | Holistic versus criterion judge | Declare all changed factors |
| 6 | One versus multiple registered views | No assumption of independent errors |
| 7 | Crisp point versus CNFN possibility construction | Undefined zero-area combinations fail closed |
| 8 | Mean, majority, Mamdani, Sugeno and ZD aggregation | Preserve compatible common factors and actual configuration |
| 9 | Max–min versus declared area-based degree of match | Different denominators remain distinct methods |
| 10 | Mean/SD, median/MAD and empirical-quantile shapes | Possibility constructions are not interchangeable confidence intervals |
| 11 | Leave-one-feature-out uncertainty fitting | Missing measured features stay unavailable |
| 12 | Raw DC versus isotonic, logistic, beta and composite calibration | Raw comparator retains null calibrated probability/interval |
| 13 | Threshold-only versus cause-aware research routing | Research labels do not authorize operational feedback |
| 14 | Score-only versus evidence/uncertainty human review | Separate approved study protocols/cohorts and genuine consented participants required |

Families 1–13 use executable constructors in `experiments/ablation_catalog.py`; family 14 uses the separate human-study application. **Fourteen implemented families do not mean fourteen authentic experiments have been completed.** Prediction-changing variants require suitable expert outcome labels; missing labels are not copied from a different predictor.

The local load exercise measured intake **2.5952 s**, synthetic worker processing **2.8584 s** and a 50-response page query **0.0075 s**. The demo engine benchmark succeeded on **4/4 attempts**. Neither measurement establishes live-model capacity, GPU usage or VCET network performance.

## 6. Corrections in the synchronized release

| Area | Principal corrections | Detailed audit |
|---|---|---|
| Numerical/controller | Narrow/subnormal overlap arithmetic, independent Decimal context, exact conformal rank, real reranker batch reservations, verifier identity checks, single-view uncertainty and valid monotonicity limitation | `docs/SYNC_NUMERICAL_AUDIT.md` |
| Research/statistics | Raw/runtime feature separation, leakage/model/prediction-variant binding, label-independent selection, missingness denominators, complete-student paired tests, variant labels and prediction validation | `docs/SYNC_RESEARCH_AUDIT.md` |
| Workflow/governance | Authorization rechecks around machine execution, current source gates for formative feedback, fair due-schedule processing, blinded route withholding and cross-study exposure exclusion | `docs/SYNC_WORKFLOW_AUDIT.md` |
| GUI/curriculum | Exact-gate reactivation, current eligibility display, preserved evidence expiry, bound-package form handling and bounded serialized reranker batches | `docs/SYNC_GUI_CURRICULUM_AUDIT.md` |
| Release integrity | Unsafe/aliased archive rejection, RECORD verification, missing-asset/stale-wheel detection, source-ZIP omission checks and source-bound result reconciliation | `docs/SYNC_ASSURANCE_AUDIT.md`; `tests/test_release_evidence_sync.py` |

The corrected worked-example two-rule-table result remains **6.72318205204979/10** with raw fuzzy support **0.607330**. The constructed composite is **0.700770635**, rounded **0.700771**; the illustrative sigmoid value is **0.6296641301468849**. Its temperature/bias parameters are unfitted illustrations. These values must not be described as observed VCET acceptability probabilities.

## 7. What remains untested externally

| Acceptance item | Current evidence and required next step |
|---|---|
| Rendered GUI | Local browser unavailable; supported browser access to loopback blocked. Run the supplied real browser scenarios on the authorized lab host. HTTP/syntax tests already passed but do not replace this. |
| Live judge/embedding/semantic models | Retained probe of `127.0.0.1:11434` failed with connection refused; approved assets/digests absent. Install and pin the actual approved models, then retain successful probes and held-out evaluations. |
| Optional pretrained B1 and mixed effects | Genuine pretrained dependencies/assets and optional statistical execution remain unavailable. Contract doubles and synthetic CPU training do not supply these results. |
| Production HTTP service | Configured package source could not supply pinned Waitress. Install requirements on the target host and test supervised HTTPS deployment. |
| Academic validity and human study | Collect approved independent faculty labels, rights-cleared sources and consented participants; freeze the protocol/splits before authentic evaluation. |
| Handwriting/diagrams and excluded answer forms | Clean printed OCR fixture checks do not establish handwriting or diagram grading. Automatic diagram grading, long symbolic proofs, executable code and unsupported/illegible inputs are outside the validated automatic scope. |
| Institutional integration and recovery | Verify real ERP destination receipt, chosen thresholds, role identities, backup/restore drill, retention responsibility, target hardware/network capacity and VCET sign-off. |

The evidence does not support calling the system “100% foolproof,” claiming every possible scenario has been tested, or treating proposed accuracy/performance targets as achieved results. It supports a specific implemented release, broad executed regression/integration checks and a transparent list of remaining acceptance work.

## 8. Provenance and reproduction

The unchanged release-verification interval was **2026-09-20T03:55:17.421665+00:00–2026-09-20T03:57:24.975856+00:00**.

- Full-suite application/experiment/test manifest SHA-256: `b03879317920a066046af46c48176389e4f47aefc7f7c9f8857758c0fa61e34c`.
- Extended release manifest SHA-256: `f6c599317e5268059b2e0fbb32e3569f318a03db85713d51374fb3c8dbd4afa6`.
- Current wheel SHA-256: `c1b8e569f2b5f6c56acee9e0a03b8f325c551f15b65fca00e05a855941039330`.

Run these commands from the project directory after following the dependency procedure and freezing the source:

```bash
python tools/run_release_verification.py
python tools/verify_release_consistency.py
python tools/write_test_report.py
```

The first command runs the full local suite and supporting checks; the second independently reconciles their artifacts; the third writes the readable test report. Browser and authentic model acceptance require the separate procedures and real prerequisites in the student guide. Preserve failures and pending results. Final dissertation/source-ZIP hashes are supplied by the final packaging verification after document rendering.

## 9. Version 1.4.2: research, hardware and corrected scope

The catalogue has 144 implemented paths subject to local acceptance, eight partial-scope scenarios, five unimplemented scenarios and one local-validation activity. The five absent facilities are SSO/affiliation lifecycle, autonomous diagram interpretation, bulk identity/mark migration, automated retention-erasure/legal-hold lifecycle and multi-host failover. Counts of documented scenarios must not be reported as counts of fully implemented capabilities. The supported alternatives are local accounts, faculty original-image marking, governed reassessment, controlled access revocation and single-host backup/restore. The source does not contain every possible institutional integration.

The dissertation retains its title and now states the implemented two-stage method precisely: measured diagnostics allocate bounded retrieval, evaluator and verifier operations; calibration and conformal intervals are applied to the completed predictor for separately governed formative routing. Current inference does not use a final fitted calibrator for partially completed observations. Adaptive calibrated stopping is therefore not claimed.

`experiments/interventions_v142.py` adds a preregistered paired fixed/cause-aware comparison on identical transformed held-out snapshots. The existing research dataset, independent approval, queue, lease, authorization and immutable attempt records persist the work; schema 5 is unchanged. Research & operations provides the form, outcomes and raw JSON; Reports offers `intervention_pairs` and `intervention_summary` in all four formats. Pair exports use a closed scalar projection, and auditors receive aggregates only.

Six declared interventions, strict whole-run bounds, source/input/reference digests, retained abstentions/failures, randomized arm ordering, immutable change ledgers and action traces make the protocol auditable. Reference labels are outcome data, never controller inputs. Synthetic evaluator/verifier faults are rejected for real local-model mode. The supplied 16-record artificial exercise retains four disjoint partitions, executes only four test rows, and produces 24 pairs/48 arm records when all six interventions are selected. The default four GUI interventions produce 16 pairs/32 arms. Fresh execution and verification evidence is retained under `artifacts/release_intervention_example/`.

Diagnostic resolution, source-guard success, score error, resource reservations and measured time have distinct denominators. The code distinguishes confirmed source-gate blocks from unrelated provider failures. Missing token telemetry stays unavailable. This experiment does not establish matched-risk savings, academic correctness or a novel scientific result. Independent artifact review reproduced and corrected six consistency defects; subsequent checks reject tampered marks, omitted pairs, forged shared inputs, relabeled origin, changed reference outcomes and answer bindings.

Other corrected defects include selective report history being limited to 500 routes, omission of older pending/assigned checks from the GUI, cloud-backed model metadata passing a loopback-only assumption, empty checkbox values in rights/approval handlers, and benchmark output replacing earlier evidence. Report history is now complete within authorized scope; the GUI explicitly distinguishes its recent window. The local adapter rejects reported cloud metadata and deployment instructions require disabling Ollama cloud operation. Benchmark publication is exclusive and repeated release runs preserve the prior benchmark snapshot.

No custom electronics are necessary. The hardware guide documents a computer, optional scanner/phone file acquisition, optional supported model-inference GPU, local OCR tools and the loopback model connection. The optional pretrained B1 training path remains CPU-only. Automatic diagram grading and direct scanner/camera control are not delivered capabilities; original diagrams use independent faculty review.

All revised dissertation figures and tables use black and white/neutral gray. The source bundle includes 19 figures in four synchronized formats. The dissertation distinguishes established prior components from a falsifiable proposed coupling; neither adding hardware nor implementing the experiment establishes patentability. Indian invention-patent and visual-design registration routes are separately explained using official sources. No paper or patent application is part of this release.
