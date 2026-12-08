# CertiGrade ZD 1.4

This release implements the dissertation workflow in the existing faculty assessment application. It includes the browser GUI, SQLite database and upgrade path, governed curriculum sources, configurable seven-view grading, node-specific fuzzy rules, bounded adaptive retries, calibrated formative routing, reviewer studies, executable B0–B7 experiments, signed archives and 55 controlled report kinds in CSV, XLSX, PDF and JSON.

Start with **[the complete student procedure](docs/STUDENT_IMPLEMENTATION_V14.md)**. The application code is in `certigrade/`; the GUI is in `certigrade/static/`; database definitions are `certigrade/schema.sql` and every `*_schema.sql`. The database is created by the initialization command, not downloaded from a shared student-data file.

## Install and open the training GUI

Use Python 3.11 or newer. In the extracted project directory:

```bash
python -m venv .venv
```

On Windows PowerShell activate with `.venv\Scripts\Activate.ps1`; on Linux/macOS use `source .venv/bin/activate`. Then:

```bash
python -m pip install -r requirements-research.txt -r requirements-test.txt
python -m certigrade --db data/training.sqlite3 demo --credentials data/training_credentials.json
python -m certigrade --db data/training.sqlite3 serve
```

Open **http://127.0.0.1:8080**. Read the generated local credentials file and sign in with the account for the required role. Training accounts and answers are synthetic. Initialization refuses to overwrite an existing database or credentials file.

Keep the server running. In additional activated terminals, start the required workers:

```bash
python -m certigrade --db data/training.sqlite3 worker
python -m certigrade --db data/training.sqlite3 monitor-worker
python -m certigrade --db data/training.sqlite3 research-worker
```

The delivery worker is needed only when independently configured outbound jobs are deliberately queued. The formative monitor must produce current valid evidence before automatic formative feedback can become available. Official summative marks still require two independent reviews, moderation and a separate release officer.

## Existing installations

Version 1.4 uses **schema 5**. Preserve the previous application release, stop every service and choose a new backup filename:

```bash
python -m certigrade --db data/certigrade.sqlite3 upgrade --backup backups/before_v14.sqlite3
python -m certigrade --db data/certigrade.sqlite3 check
```

Schemas 1, 2, 3 and 4 are supported upgrade sources. Existing released records, versions and audit history are retained. Historical reviews are not retrospectively declared eligible for blind correction. Restore to a new path with the matching old application if rollback is necessary; never overwrite the original database.

## Student and examiner documentation

- [Complete student procedure](docs/STUDENT_IMPLEMENTATION_V14.md)
- [Hardware procurement and software connections](docs/HARDWARE_AND_DEPLOYMENT.md)
- [Dissertation requirement mapping](docs/DISSERTATION_TRACEABILITY_V14.md)
- [Numerical method and adaptive controller](docs/V14_METHOD.md)
- [Curriculum ingestion and gold retrieval gates](docs/V14_CURRICULUM.md)
- [Formative routing and quick verification](docs/V14_SELECTIVE.md)
- [Research experiments and statistical analysis](docs/V14_EXPERIMENTS.md)
- [Reviewer study and signed replay](docs/V14_STUDY_REPLAY.md)
- [Corrections and monitoring schedules](docs/V14_ASSURANCE.md)
- [Complete database dictionary](docs/SCHEMA_V14.md)
- [Executed verification and pending acceptance](docs/TEST_RESULTS_V14.md)

Earlier documents describe the retained 1.3 foundation. This README, the v1.4 procedure and the executable source take precedence for this release.

## Reproduce verification

```bash
python tools/run_tests.py
python tools/verify_exports.py
python tools/verify_extensions.py
python tools/verify_v13.py
python tools/verify_v14.py
python tools/verify_load.py --responses 200 --workers 8
python -m experiments.workflow demo --out data/research_demo --n 48
```

Use a new output directory for the experimental demo. Its synthetic results verify execution, not academic effectiveness. Browser acceptance, live model probes and VCET acceptance have separate procedures and evidence; an unexecuted test is not a pass.

## Deployment and acceptance

Live grading requires locally installed, explicitly pinned judge, embedding/reranker and verifier assets for whichever approved package enables them. OCR requires Poppler and Tesseract. Composite calibration and the research baselines require NumPy and SciPy. Missing models or prerequisites produce withheld results or explicit failed runs; they are not replaced with invented confidence values.

Deploy with the provided Waitress/systemd/TLS examples, institutional storage encryption, an externally retained signing public key and tested backups. Configure actual institutional policies and use approved, de-identified data. Software tests do not prove a foolproof grading system: real-model accuracy, latency, fairness, source rights, usability and VCET authorization must be demonstrated on the intended deployment before use with consequential student results.

## Release 1.4.2 research and completeness revision

The paired intervention audit compares fixed and cause-aware computation on identical held-out snapshots with explicit resource budgets. Its GUI jobs, persisted traces and two dedicated export families support reproducible hypothesis testing; they do not establish novelty or model accuracy. Selective reports include the complete authorized history, and benchmark evidence refuses existing output paths. See `docs/REVISION_1_4_2.md`, `docs/HARDWARE_AND_DEPLOYMENT.md` and the updated dissertation. Database schema remains 5. The engine identity changes; old model/calibration bindings require fresh equivalence and approval checks before reuse.
