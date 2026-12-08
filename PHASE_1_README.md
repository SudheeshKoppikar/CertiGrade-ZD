# CertiGrade-ZD: Phase 1 Documentation

**Phase 1 Focus:** Graphical User Interface (GUI), Database Design, and Core Entity Integration  
**Academic Project:** B.E. Major Project — Curriculum-Grounded Academic Answer Evaluation System

---

## 1. What Phase 1 Contains

Phase 1 delivers a fully functional, demonstrable local web application connected to the SQLite database (Schema Version 5).

- **Complete Web Application & GUI**: Modern, responsive, faculty-focused web workspace with role-based navigation, accessible modals, and real-time validation.
- **Authentication & Role-Based Access Control**:
  - 8 distinct institutional roles: `admin`, `owner`, `operator`, `reviewer`, `moderator`, `release`, `analyst`, and `auditor`.
  - Secure scrypt password hashing, session tokens (`cg_session` cookie), CSRF protection (`X-CSRF-Token`), and timing-safe comparisons.
- **Database & Persistence Layer**:
  - Backed by the official `data/training.sqlite3` database containing 97 relational tables.
  - Foreign key integrity (`PRAGMA foreign_keys = ON`), immediate transactions, and tamper-evident SHA-256 audit log chaining.
- **Academic Entity CRUD Operations**:
  - **Courses**: Creation, inspection, staff membership assignment, and revocation.
  - **Question Packages**: Authoring question text, course outcome (CO) and Bloom level alignments, analytic rubric criteria, permitted reference evidence excerpts, and versioned fuzzy membership configurations.
  - **Independent Moderation & Approval**: Separation of concerns ensuring authors cannot approve their own packages.
  - **Curriculum Management**: Registering licensed source versions, bounded text extraction into anchored chunks, and independent moderator approval.
  - **Submissions & Intake**: Pseudonymous candidate submission (`candidate_code`), idempotent intake, clerical withdrawal, and linked replacement workflows.
  - **Reports & Data Export**: Multi-format exports (JSON, CSV, PDF, XLSX) filtered by role and course scope.
- **Automation & Operational Tooling**:
  - `SETUP_CERTIGRADE.ps1`: Automated Python and environment verification.
  - `START_CERTIGRADE.ps1`: Automatic port conflict resolution (preferred 8090), browser launch, and PID tracking.
  - `STOP_CERTIGRADE.ps1`: Clean and safe process termination without affecting other Python tasks.
  - `CHECK_CERTIGRADE.ps1`: Comprehensive 7-point health check.

---

## 2. What Phase 1 Does NOT Contain (Phase 2 Deferred Scope)

To preserve architectural boundaries and maintain strict academic honesty, the complex evaluation backend is intentionally deferred to Phase 2:

- **LLM Pipeline & Ollama Integration**: No live LLM inference, API prompts, or local model execution is performed in Phase 1.
- **OCR Pipeline**: Document OCR engines (Tesseract / external OCR) are not required for Phase 1 typed intakes.
- **Curriculum RAG & Embedding Models**: Vector search, MMR diversification, dense embeddings, and cross-encoders are deferred.
- **Multi-View & Adaptive Evaluation**: Baseline, critique, rubric-aligned multi-view aggregation, and retry loops are deferred.
- **ZD Mathematics & CNFN Inference**: Zero-Defect uncertainty intervals, bootstrap confidence bounds, and fuzzy rule aggregation algorithms are deferred.
- **Conformal Prediction & Selective Routing**: Empirical error guarantees, non-conformity score quantile calculation, and automated abstention routing are deferred.
- **Automated Human Adjudication & Bulk Processing**: High-throughput automated batch worker queues and external ERP automated connectors are deferred.

> [!NOTE]
> All existing Phase 2 algorithm files (`engine.py`, `fuzzy.py`, `adaptive.py`, `retrieval.py`, `selective.py`, `governance.py`) remain completely intact and preserved in the repository ready for Phase 2 connection.

---

## 3. Quick Start Guide

### Step 1: Environment Setup
Open PowerShell in the project directory and run:
```powershell
.\SETUP_CERTIGRADE.ps1
```
This script detects Python 3.13 / 3.11+, activates `.venv`, validates dependencies via `pip check`, and verifies the integrity of `data/training.sqlite3`.

### Step 2: Start Application
Run:
```powershell
.\START_CERTIGRADE.ps1
```
- Checks port 8090 (or selects the next free port 8091+ if 8090 is in use).
- Starts the CertiGrade web server.
- Automatically opens the GUI at `http://127.0.0.1:8090`.
- Streams console status while keeping the process alive.

### Step 3: Stop Application
To safely stop CertiGrade without terminating any unrelated Python processes:
```powershell
.\STOP_CERTIGRADE.ps1
```
Or press `Ctrl+C` in the terminal running `START_CERTIGRADE.ps1`.

### Step 4: Health Check
To check the complete status of the environment, database, ports, and endpoints at any time:
```powershell
.\CHECK_CERTIGRADE.ps1
```

---

## 4. Default Training Accounts

The training database is pre-configured with the following verified accounts (from `data/training_credentials.json`):

| Username | Role | Password | Primary Capabilities |
| :--- | :--- | :--- | :--- |
| `admin` | System administrator | `Demo-qjPQqrhtt9CRrkmKkKKV` | Manage staff accounts, create courses, assign course access |
| `owner` | Course author | `Demo-daqPAOs5gH78U8V020Sv` | Author question packages, rubrics, curriculum sources, academic plans |
| `operator` | Submission operator | `Demo-Mjm5iLPkgf29Op8RGfDu` | Intake candidate answers, manage withdrawals & replacements |
| `reviewer1` | Independent reviewer | `Demo-sWh0X5vwUo02twMQeWJo` | Record independent faculty marks against analytic rubrics |
| `reviewer2` | Independent reviewer | `Demo-AiEdpdkt4M3KBr7cIZw1` | Second independent review (two distinct reviews required) |
| `moderator` | Course moderator | `Demo-psNibXrQYPyuhujpsZm2` | Approve question packages, moderate reviews, resolve appeals |
| `release` | Release officer | `Demo-m7NYTg0NGqJexWjdmq3w` | Formally publish moderated results to candidate portal / export |
| `analyst` | Research analyst | `Demo-jLGp7rYFZWrL0dIDlGeZ` | Inspect research datasets and download anonymized analytical reports |
| `auditor` | Auditor | `Demo-52ciR33MyIvy9_7YGXIO` | Cryptographically verify SHA-256 audit chain; inspect compliance logs |

---

## 5. Database Architecture & Safety

- **Primary Database File**: `data/training.sqlite3`
- **Backup Copy**: `data/training.sqlite3.bak`
- **Schema Version**: 5
- **SQLite Version**: 3.45.3+
- **Integrity Rule**: Never delete or run initializing/demo wipe commands against `data/training.sqlite3`.
- **Integrity Verification Command**:
  ```powershell
  python -m certigrade --db data/training.sqlite3 check
  ```
  Returns `{"integrity": "ok", "foreign_key_errors": [], "schema_version": "5", "audit_valid": true}`.

---

## 6. Current Limitations (Phase 1)

1. **Browser Automated Testing**: Headless browser automation via Playwright may encounter download restrictions in isolated Windows environments. Direct system browser execution and HTTP API verification are standard for Phase 1.
2. **Machine Assessment Placeholders**: Responses submitted in Phase 1 do not have automated LLM marks generated. Machine result cards in the GUI are marked with explicit demonstration disclaimers.
3. **Single Process Worker**: The background evaluation worker command (`python -m certigrade worker`) polls the queue but does not invoke real neural models in Phase 1.

---

## 7. Phase 2 Roadmap

1. **Local Ollama Inference Engine**: Connect `certigrade/engine.py` to local quantized LLM endpoints (e.g. Llama 3 / Mistral / Gemma).
2. **Dense & Hybrid Curriculum RAG**: Activate FAISS / BM25 hybrid retrieval with cross-encoder reranking over anchored curriculum chunks.
3. **Zero-Defect Mathematics**: Execute the 5x5 linguistic fuzzy inference engine and CNFN bootstrap confidence intervals.
4. **Conformal Prediction Calibration**: Implement exchangeable non-conformity calibration sets and selective routing for high-uncertainty answers.
5. **Human-in-the-Loop Adjudication Interface**: Streamline the dual-blind reviewer comparison and moderation workspace.
