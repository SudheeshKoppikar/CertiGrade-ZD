> Historical foundation document retained from version 1.3. Read STUDENT_IMPLEMENTATION_V14.md and DISSERTATION_TRACEABILITY_V14.md for version 1.4 changes and current verification.

# CertiGrade-ZD revision 1.2

Release date: 2026-09-19. Application version 1.2.0; database schema version 3. This revision extends the previously delivered 1.1 implementation. It preserves existing package/answer/review/release history and the mandatory human-authority workflow.

## Added application capabilities

- **Scanned answers and originals:** bounded PNG/JPEG/PDF validation, retained original bytes and page hashes, local Tesseract OCR with engine/language/confidence history, editable transcription drafts, explicit original comparison and verification, linked corrections and original-page faculty inspection. Diagram/mixed answers use human criterion grading; the text worker is blocked for them.
- **Academic governance and reports:** independently approved immutable grading/exam/course/semester plans, all/best-of question selection, explicit present/absent/exempt roster and not-attempted declarations, weighted course components, required-component pass rules, semester credit/grade-point calculation, exam CO summary and candidate detail. Missing required releases withhold results; policy examples are synthetic.
- **Candidate and exchange workflows:** confidential expiring revocable candidate tokens, current released marks/feedback, appeal intake and staff identity-verification/disposition, in-application notifications, immutable CSV/JSON ERP batches, source fingerprints, stale rejection and accountable receipt history. No external message or ERP write is sent by this implementation.
- **Model support:** optional immutable rich rubric/critical-error/alternative-answer fields and evidence citation metadata; digest-pinned local embedding/cosine/RRF hybrid retrieval and semantic support/contradiction advisory, stored observations and offline replay. Real-model probe covers configured judge/embedding/semantic/vision paths and fails visibly when unavailable.
- **Security and capacity:** optional encrypted TOTP enrollment, replay-resistant OTP handling, accountable local recovery/reset, bounded response pages and authorized detail retrieval. TOTP enrollment is optional; no institution-wide enforcement or SSO integration is implied.
- **Reports:** nine new report kinds extend the original 14 to **23**, each using the shared CSV/XLSX/PDF/JSON exporters. Academic reports require approved plans; role and scope restrictions remain authoritative.

The nine added keys are academic_exam, academic_course, academic_semester, academic_co, academic_co_detail, ingestion_register, transcription_audit, integration_outbox and candidate_requests.

## Student documentation and software

Start with README.md and STUDENT_HANDBOOK.md. Follow INGESTION.md, ACADEMIC.md, INTEGRATIONS.md, MODEL_VALIDATION.md and SECURITY.md for the exact extended GUI/API exercises. These guides are included in the source archive and printable handbook. Requirements files pin the Python dependencies. Tesseract, Poppler, optional local model weights and optional browser-test tooling are installed separately using the guides.

The complete source and test suite is supplied. Examples contain only synthetic candidates and policies. No actual VCET marks, student identities, model weights, master encryption key or reusable account password is included.

## Verification evidence

`tools/verify_extensions.py` is an independent end-to-end synthetic exercise using the public dispatcher. It executes actual Tesseract OCR on generated PNG and scanned PDF, checks original bytes/hashes, completes diagram/text faculty marking, calculates all/best-of exam totals of 86/72/70 percent by independent expectation, tests absence/exemption, checks a 3/4 CO denominator of 75 percent, performs candidate appeal and revised release, rejects stale ERP fetch/acknowledgement, verifies cross-course denials, and restores a database containing original bytes and matching academic reports. It independently reads all nine new reports in all four formats using csv/json/openpyxl/pypdf.

`tests/fixtures/schema_v2.sql` preserves the actual prior schema. `tests/test_extension_regressions.py` verifies schema 1 and 2 upgrades to 3 with historical releases and audit rows unchanged, repeat-upgrade stability, untouched rollback copies, transaction rollback on foreign-key failure and rejection of unknown schema versions. The old schema is not reconstructed from current SQL for these tests.

The restored revision's actual full test totals, 56 original plus 36 new report read-back outcomes, browser execution status, live-model probe and environment details are recorded in TEST_RESULTS.md and the corresponding artifacts. Evidence from an interrupted or removed workspace is not silently counted as a new successful execution.

## Upgrade

Stop web and worker, retain the earlier matching source release and run:

```bash
python -m certigrade --db data/training.sqlite3 upgrade --backup data/training-before-v3.sqlite3
python -m certigrade --db data/training.sqlite3 check
```

Choose a never-used backup filename. Restart only after the check confirms schema 3 and integrity. To roll back, restore the untouched backup into a new database path and run the matching earlier source release. Preserve any post-upgrade work for reconciliation; do not overwrite or relabel the old database. If MFA is enabled, preserve its master key separately from backups.

## Remaining evidence and scope

Actual browser operation, authentic handwriting/languages, actual pinned-model grading quality, VCET policy approval, target-host capacity, campus security/restore drills and faculty acceptance require their recorded executions. Clean synthetic OCR proves recognition only for that fixture; model-protocol mocks are not real-model evidence. Official marks remain under faculty control.

Online calibrator/conformal activation, calibrated quick verification/automatic acceptance, cause-aware selective retries, labeled drift monitoring, PO/PSO and indirect attainment, cross-semester cumulative GPA, institutional SSO, a campus-specific ERP transport, email/SMS, automated retention/legal holds and multi-host high availability remain undeployed scope. A human diagram workflow does not promise autonomous diagram understanding. No finite test suite certifies a system as free of every possible fault.
