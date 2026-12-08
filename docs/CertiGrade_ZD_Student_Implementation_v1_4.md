# CertiGrade-ZD 1.4.2: complete student implementation procedure

**Application version:** 1.4.2. **Database schema:** 5. This guide accompanies the executable source package. It replaces the 1.3 installation instructions where behavior changed. Use the current 1.4.2 GUI and database design guide together with this procedure, the unchanged schema-5 SQL and the current traceability document. Older release documents remain historical.

The application is a local web application: Python runs the server; a browser displays the GUI; SQLite stores accounts, course packages, submissions, original documents, review history, governance and research records. Students do not need to implement a new GUI, write SQL by hand, install MySQL, or reconstruct code from dissertation screenshots. They must configure their installation, supply authorized course materials and real reference data, run the supplied tests, and record what actually passes.

A successful demonstration proves that the supplied workflow executes on the tested fixtures. It does not establish a real model's academic accuracy, the dissertation's proposed numerical performance targets, or VCET acceptance. Those require the actual faculty dataset, models, machines and institutional decisions.

## 1. Locate the project and understand its files

Extract the implementation ZIP to a writable folder. The **project directory** is the folder containing `pyproject.toml`, `requirements.txt`, `certigrade/`, `experiments/`, `tests/`, `tools/` and `examples/`. Open a terminal in that directory. Do not run Python from inside the inner `certigrade/` module directory. If a long command wraps in the Word/PDF layout, copy its single-line source from this supplied Markdown file; visual wrapping is not an instruction to split a shell command.

| Location | What is supplied |
|---|---|
| `certigrade/static/index.html`, `app.js`, `style.css` | Browser GUI and shared forms |
| `certigrade/static/*_ui.js` | Academic, curriculum, formative, study, assurance and research GUI modules |
| `certigrade/web.py` | Authenticated HTTP/JSON API and static-file server |
| `certigrade/service.py` | Course-scoped transactions, marking, moderation, release and extensions |
| `certigrade/schema.sql`, `*_schema.sql` | Actual database tables, constraints, indexes and history triggers |
| `certigrade/schema_history/` | Previous schema definitions used by upgrade/integrity checks |
| `certigrade/engine.py`, `fuzzy.py`, `adaptive.py`, `retrieval.py` | Scoring, per-node fuzzy inference, bounded adaptive control and evidence retrieval |
| `experiments/` | Executable baselines, ablations, splits, calibration and statistical analysis |
| `tests/` | Automated numerical, persistence, authorization, failure and export tests |
| `tools/browser_smoke.mjs`, `browser_v14_smoke.mjs` | Actual-browser acceptance scripts; require a browser installation |
| `tools/v14_benchmark.py` | Demo or actual local-model performance measurement |
| `data/` after initialization | Your SQLite database and, in training only, generated credential file |
| `artifacts/` | Retained execution evidence; inspect its mode/status before citing it |

Do not upload real student identity mappings, passwords, keys or the production database to the dissertation repository. Candidate codes are pseudonyms assigned under the institution's process.

## 2. Install the software

Use a supported Python interpreter compatible with the locked dependencies; Python 3.12 is the runtime family used for the supplied local tests. The project requires Python 3.11 or later. Install Python and pip from the [official Python downloads page](https://www.python.org/downloads/). A current browser is needed to use the GUI.

The supplied Python dependency files pin application dependencies and optional scientific/export-test packages. Install those files rather than selecting unrelated library versions. No Node build or npm installation is needed to run the application GUI.

Additional capabilities require external executables:

- **PDF parsing/rendering:** Poppler commands `pdfinfo`, `pdftotext` and `pdftoppm` on `PATH`.
- **OCR:** Tesseract and the required language data. The Tesseract project documents engine and language-data installation separately; installing a Python package alone does not install the OCR executable. See [Tesseract installation](https://tesseract-ocr.github.io/tessdoc/Installation.html).
- **Actual model inference:** a running local Ollama service and installed, institution-selected models with recorded SHA-256 digests. This application uses a loopback endpoint. See [Ollama quickstart](https://docs.ollama.com/quickstart).
- **Browser acceptance automation:** Node.js and Playwright/Chromium. This is a test dependency, not the application's frontend runtime. See [Playwright installation](https://playwright.dev/docs/intro).

For a Linux lab managed by the department, the administrator can install the distribution packages for Python/venv, `tesseract-ocr`, its `eng` language pack and `poppler-utils`. On Windows, use the department-approved distributions of Tesseract and Poppler and add their executable directories to the user/service `PATH`. Do not assume that an executable available in a student's terminal is also on the service account's path.

Check optional OCR/PDF tools before selecting those features:

```console
tesseract --version
tesseract --list-langs
pdfinfo -v
pdftotext -v
pdftoppm -v
```

### Windows PowerShell

Replace the directory below with the extracted project directory:

```powershell
Set-Location C:\VCET\certigrade
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-research.txt
.\.venv\Scripts\python.exe -m pip install -r requirements-test.txt
.\.venv\Scripts\python.exe -m pip install --no-deps -e .
.\.venv\Scripts\python.exe -m pip check
.\.venv\Scripts\Activate.ps1
python --version
```

If PowerShell blocks activation, do not change the institution's execution policy merely for this project. Run each subsequent `python ...` command as `.\.venv\Scripts\python.exe ...`; activation is a convenience, not a requirement. Activate the same environment, or use that full executable path, in every additional terminal.

### Linux

```bash
cd ~/VCET/certigrade
python3.12 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements-research.txt
python -m pip install -r requirements-test.txt
python -m pip install --no-deps -e .
python -m pip check
python --version
```

If your lab supplies another supported Python interpreter, substitute that interpreter in the venv-creation command and retain its version in your evidence. Do not mix the operating-system interpreter's packages with the virtual environment.

## 3. Start a disposable training installation

Use a new database path and new credential-file path. Initialization refuses to overwrite an existing database.

```console
python -m certigrade --db data/training.sqlite3 demo --credentials data/training_credentials.json
python -m certigrade --db data/training.sqlite3 check
python -m certigrade --db data/training.sqlite3 serve --host 127.0.0.1 --port 8080
```

Keep the server terminal running. Open **http://127.0.0.1:8080** in your browser. The login page is the GUI. Read the generated private `data/training_credentials.json` file to obtain the training usernames and passwords. It contains accounts such as `owner`, `operator`, `reviewer1`, `reviewer2`, `moderator`, `moderator2`, `release`, `analyst` and `auditor`. Use these only with disposable synthetic data.

Open a second terminal in the same project directory and activate the same venv. Explicitly select demo inference:

PowerShell:

```powershell
$env:CERTIGRADE_PROVIDER = "demo"
python -m certigrade --db data/training.sqlite3 worker --interval 1
```

Linux:

```bash
export CERTIGRADE_PROVIDER=demo
python -m certigrade --db data/training.sqlite3 worker --interval 1
```

The demo is a lexical fixture, not an LLM. Generated results say so. An answer containing attack-like instructions can stop without a machine mark; inspect the failure/flags and continue through faculty review. This is a safety outcome, not a reason to delete the guard.

The database is now the real file `data/training.sqlite3`. It is not a missing external download. Backups and restores must use the CLI, not copying an open database and ignoring its journal/WAL files.

## 4. Complete one official assessment in the GUI

1. Sign in as `owner`. In **Question packages**, inspect the approved training rubric and its criteria/evidence. Creating a revised package creates a new version; approved content is immutable.
2. Sign in as `operator`. In **Submissions & review**, submit a fresh pseudonymous answer or inspect the seeded responses. Enqueue assessment if it has not already been queued. A running assessment worker is required; refreshing a browser does not process jobs.
3. Sign in as `reviewer1`. Open the response, inspect the original answer and rubric, choose **Record independent review**, enter every criterion mark, a reason category, rationale and feedback. The total is computed from the criterion marks.
4. While only one review exists, machine/peer scores remain hidden. If an error is found, **Correct blind review** appends a versioned correction; it does not erase the original. **Link faculty evidence** records exact answer/source spans and a reason without rewriting the model trace.
5. Sign in as `reviewer2` and independently review the response. Both reviews must come from distinct eligible faculty accounts. Once the second review is submitted, the blind correction window closes.
6. Sign in as `moderator`. Open **Adjudicate reviews**, compare the effective review values and record the final moderated mark and explanation. A faculty member who reviewed the response cannot adjudicate it.
7. Sign in as `release`. Inspect the adjudicated case and **Release final result**. An earlier marker/adjudicator cannot become the independent releaser for that response.
8. Open **Reports** and download the released marks and feedback. Provisional reports remain explicitly provisional.
9. To test an appeal, sign in as `operator`, open an appeal on the released response, obtain two reviews in the new cycle and use a fresh eligible moderator such as `moderator2`. Release the new decision separately. Historical releases and corrections remain retained.
10. Test the failed paths too: wrong course, missing second review, stale browser revision, expired assignment, contradictory criterion total and prior adjudicator attempting appeal moderation must be rejected.

**Assignments & issues** lets authorized staff allocate reviewer/moderator/release responsibilities, declare conflicts and open assessment holds. A due timestamp now expires the authority to act. An operator can renew/reassign incomplete work through a new event. Expired completed review assignments do not reopen blind correction. A confirmed defective package requires an independently approved replacement and fresh review; marks are not silently transferred.

## 5. Create a clean institutional installation

Stop the training processes with Ctrl+C when finished. Keep training and institutional databases separate. Create a new institutional database; do not reuse seeded training accounts:

```console
python -m certigrade --db data/vcet.sqlite3 init --username admin
python -m certigrade --db data/vcet.sqlite3 check
python -m certigrade --db data/vcet.sqlite3 serve --host 127.0.0.1 --port 8080
```

The command asks twice for a new administrator password of at least 12 characters. As administrator, use **Administration** to create the institution's course records, separate role accounts and explicit course memberships. A system administrator does not gain grading privileges merely by being administrator. Assign owners, operators, independent reviewers, independent moderators, release officers, analysts and auditors according to actual responsibilities.

Use pseudonymous candidate codes consistently. Create dedicated study accounts separately; do not give those accounts membership of the courses from which their blinded research cases will be drawn.

## 6. Register governed curriculum and activate a package

Follow `docs/V14_CURRICULUM.md` for the exact gold-query JSON and combined-package gate, in addition to these steps.

1. **Owner → Curriculum sources → Register source version.** Supply a stable source key, version label, authorized course, source title, original TXT/PDF/DOCX, rights basis/reference, access class, effective dates and module/CO/concept tags. Use only material the institution can reproduce and use for assessment. PDF source input is bounded; split long documents into allowed source units.
2. Inspect the original, parser/OCR metadata and every anchored chunk. If extraction is wrong, register a corrected new source version; do not approve incorrect text merely because parsing succeeded.
3. **Independent moderator → Inspect source → Approve source and extraction.** Confirm the original/chunks and rights/access checks. Approval is a recorded action by a different account.
4. **Owner → Author or revise gold set.** Enter actual faculty retrieval queries and relevance 0–3 for every candidate chunk. The automatically displayed zero-filled query examples are not usable gold data. Include positive evidence, hard negatives and boundary cases. Mark judgments complete only after inspection.
5. **Independent moderator → Approve gold set.** Run the approved retrieval gate and inspect recall, MRR and nDCG. Activate the source only when its current approved gate passes.
6. **Build package binding.** Select the assessment date, a stable logical assessment-question key and permitted chunk keys. The GUI returns a canonical object to merge into **Question packages → Model configuration (JSON, optional)**. Preserve its source/gold digests and other existing model options. General packages cannot bind faculty-restricted sources.
7. **Owner → Question packages → New/revised draft.** Enter the question, version, maximum mark, CO/Bloom mapping and rubric criteria. Criterion maxima must equal the question maximum. Enter five ordered level descriptors, alternatives, essential concepts, misconception IDs/criticality and exact source anchors where appropriate. Merge the curriculum binding and configure the fuzzy/evaluation options described below. The server reconstructs bound evidence from approved chunks.
8. Independently approve the package. In **Curriculum sources → Package gold gate**, the owner selects **Author or revise package gold** and labels every exact bound evidence ID, including explicit zeros. A different moderator selects **Approve package gold**. The owner/moderator then selects **Run combined-package gate** on that exact candidate pool and retrieval configuration. A collection of individually passing sources is not proof that the combined retrieval pool performs correctly.
9. An eligible moderator activates the passing package for its logical assessment-question key. Only one package version is current for that course/key. Prior versions remain readable. New source/gold/package versions require their own current approvals and tests.
10. Confirm that out-of-course, future, expired, suspended, unapproved and obsolete material cannot become selected evidence. Do not work around an activation failure by removing its curriculum binding.

## 7. Configure dissertation views and fuzzy rules

A complete ready-to-inspect synthetic dissertation configuration is supplied in **`examples/dissertation_package_v14.json`**, paired with **`examples/dissertation_answer_v14.txt`**. It contains all seven registered views and both original node-rule versions, so students do not need to reconstruct the package from test code. This wiring demonstration uses a lexical provider; its result is not the dissertation's illustrative 6.7232 numerical reconstruction or an actual model accuracy measurement. The golden numerical tests address the original arithmetic separately.

In **Question packages**, the **Model configuration (JSON, optional)** object can contain an `evaluation` member. This complete example registers all seven views and permits one schema repair/retrieval retry within fixed budgets:

```json
{
  "evaluation": {
    "schema_version": 1,
    "views": [
      "criterion-first-v1", "counterexample-first-v1", "evidence-first-v1",
      "rubric-first-v1", "alternative-answer-v1", "mechanism-check-v1",
      "consistency-audit-v1"
    ],
    "adaptive": {
      "enabled": true,
      "max_retrieval_retries": 1,
      "max_extra_views": 0,
      "max_verifier_retries": 0,
      "max_schema_repairs": 1,
      "max_judge_calls": 8,
      "max_total_calls": 32,
      "max_output_tokens": 32768,
      "minimum_lexical_coverage": 0.8,
      "dispersion_threshold": 0.15,
      "extra_view_ids": []
    }
  }
}
```

Merge this into the existing object; do not remove `curriculum`, retrieval, verifier or diagnostic settings when adding it. All seven views are already present, so no eighth distinct view is available. To study adaptive extra-view requests, begin with the first three registered views, set `max_extra_views` to 1 or 2, and supply unused registered `extra_view_ids`. The controller records why it retries or stops; it cannot change an official mark/release policy. Repeated views are not assumed statistically independent.

The fuzzy configuration supports separate rules at each hierarchy node. For the dissertation dimensions A, M and H, an exact node configuration is:

```json
{
  "teacher_approved": true,
  "rule_schema_version": 2,
  "hierarchy": [["A", "M"], "H"],
  "cnfn_method": "exact_bootstrap",
  "n_boot": 1000,
  "node_rules": {
    "root.L": {
      "version": "original-AM-v1",
      "table": [[0,0,0,1,1],[0,1,1,2,2],[1,2,2,2,3],[2,2,3,3,3],[2,3,3,4,4]]
    },
    "root": {
      "version": "original-KH-v1",
      "table": [[0,0,0,0,1],[0,1,1,1,2],[1,2,2,2,3],[2,2,2,3,3],[2,3,3,4,4]]
    }
  }
}
```

Use this only where the rubric really uses dimensions `A`, `M`, `H` with the dissertation's intended meaning. A stack rubric using `concept`, `mechanism`, `application` needs matching dimension names and an independently reviewed rule asset; copying A/M/H names into an unrelated assessment does not validate it. Setting `teacher_approved` in draft JSON is not the database's independent approval action. Use the supplied numerical reconstruction test to check the printed original rule tables rather than changing the golden target to match arbitrary code output:

```console
python -m unittest tests.test_v14_method -v
```

## 8. Connect an actual local model

The application does not include model weights or invent a model digest. Install the faculty-selected local model in Ollama, run its service and inspect its installed inventory. The actual tag and digest are deployment inputs that students must record.

PowerShell inventory:

```powershell
$inventory = Invoke-RestMethod http://127.0.0.1:11434/api/tags
$inventory.models | Select-Object name,digest
```

Linux inventory:

```bash
python -c "import json,urllib.request; print(json.dumps(json.load(urllib.request.urlopen('http://127.0.0.1:11434/api/tags')),indent=2))"
```

Set the following values in each server/research-worker/assessment-worker service environment as applicable. Replace the two descriptive placeholders with the exact installed values; do not leave placeholder text or an arbitrary repeated-character digest.

PowerShell:

```powershell
$env:CERTIGRADE_PROVIDER = "ollama"
$env:CERTIGRADE_OLLAMA_URL = "http://127.0.0.1:11434"
$env:CERTIGRADE_OLLAMA_MODEL = "ACTUAL_INSTALLED_MODEL_TAG"
$env:CERTIGRADE_OLLAMA_EXPECTED_DIGEST = "ACTUAL_64_CHARACTER_SHA256_DIGEST"
$env:CERTIGRADE_OLLAMA_TIMEOUT = "30"
python -m certigrade --db data/vcet.sqlite3 worker --interval 1
```

Linux:

```bash
export CERTIGRADE_PROVIDER=ollama
export CERTIGRADE_OLLAMA_URL=http://127.0.0.1:11434
export CERTIGRADE_OLLAMA_MODEL=ACTUAL_INSTALLED_MODEL_TAG
export CERTIGRADE_OLLAMA_EXPECTED_DIGEST=ACTUAL_64_CHARACTER_SHA256_DIGEST
export CERTIGRADE_OLLAMA_TIMEOUT=30
python -m certigrade --db data/vcet.sqlite3 worker --interval 1
```

For dense retrieval, a reranker or a separate semantic verifier, install the declared additional model and bind its exact name/digest in the package's retrieval/verifier configuration. The curriculum gold gate and live contract tests must succeed before activation. A second call to the same model family is not evidence of statistically independent semantic verification. Do not replace missing verified grounding/OOD diagnostics with the number 1 to obtain a desired confidence value.

For the dissertation's complete composite diagnostic, follow the executable profile-building procedure and exact input contracts in **docs/V14_METHOD.md → Observe first; never fill missing diagnostics with favorable constants**. Fit the lexical shift reference on past training answers only; fit verifier-support rates on independently labeled training pairs and evaluate them on disjoint validation pairs; supply faculty relevance, exact concept anchors and measured source-quality values for every criterion/evidence ID. Save the resulting frozen `diagnostic_reference` in the package's advanced configuration before approval. Changes to its bound question/rubric/source/retrieval/verifier scope invalidate the profile. The implemented OOD component is a declared lexical shift proxy, not a probability of being out of distribution. Missing components leave composite c0 unavailable; neither raw c0 nor fuzzy DC is calibrated acceptability.

## 9. Build approved labels, calibration and monitoring

1. Collect authentic authorized answers and execute the exact frozen package/model/configuration. Independently review twice and adjudicate reference marks. Keep calibration, monitoring and final test students disjoint; repeated/copy-connected answers cannot be used to manufacture independence.
2. **Operator → Calibration & monitoring → Import faculty reference labels.** Supply actual response IDs and the chosen partition. Critical-error annotations are separate for `analytic_mark` and `fuzzy_mark`; they require faculty judgment. Omit a result ID only when the latest successful result is the intended frozen result.
3. **Independent moderator → Approve reference.** Labels copy stored faculty decisions; the API does not accept an invented substitute reference mark.
4. **Owner → Register calibration asset.** Select the exact package, machine target and every eligible approved calibration label for that provenance. At least 20 distinct calibration students are required by the minimum policy; greater sample sizes may be needed for the institution's validation target.
5. Choose an approved calibration/monitoring policy. The example thresholds are starting configuration, not a claim of institutional approval. Probability calibrator JSON supports `isotonic`, `logistic`, `beta` or multivariable `composite`; use only measured inference-time features. Composite requires at least two available features. Non-isotonic fitting requires the research dependencies installed earlier. A fit with unavailable diagnostics or insufficient outcome variation fails instead of inventing probabilities.
6. **Independent moderator → Approve asset.** Fit and approval do not constitute held-out validation. The stored conformal construction uses the maximum normalized residual within each student cluster; its coverage unit is stated explicitly. If the finite-sample quantile rank exceeds the calibration sample count, the interval becomes the full score range.
7. Register/approve the disjoint monitoring references. **Owner → Corrections & assurance → Create monitoring schedule**, choose the asset, interval and reason; a separate moderator approves it.
8. Start a third terminal:

```console
python -m certigrade --db data/vcet.sqlite3 monitor-worker --interval 30
```

9. Inspect the first due run and the underlying monitoring window. A valid first scheduled window is required for selective formative acceptance. A missing/invalid/failed/blocked window suspends the asset. Stale monitoring also withholds formative outcomes even when the worker is stopped.
10. Reference corrections are append-only, require fresh approval and invalidate dependent stale fits/windows. Resolve the cause and build/approve fresh artifacts; do not edit database rows or silently relax thresholds.

Detailed procedures and error outcomes are in `docs/V14_ASSURANCE.md`.

## 10. Enable governed formative routes and quick verification

Only proceed under the institution's actual authorization. The supplied architecture retains full independent faculty workflow for official summative marks.

1. **Owner → Formative feedback → Propose selective policy.** Select the approved package/asset, `formative` context, title, start/expiry, accept/quick thresholds, maximum interval width, audit fraction, consequential boundaries and genuine authorization reference.
2. The thresholds cannot weaken the approved calibration asset. The audit fraction is at least 1%. Boundary-crossing intervals force full review. Expired, suspended or stale assets/policies cannot publish formative feedback.
3. A different moderator approves the latest policy. The assessment worker now records a separate selective route after successful evaluation; **Calculate selective route** is also available to an owner/operator.
4. `AUTO_ACCEPT` exposes only separately labeled formative feedback. A case sampled for `AUDIT_REVIEW` is withheld until faculty inspection. `QUICK_VERIFY` requires assigned faculty verification. `FULL_REVIEW` retains the normal independent process.
5. Owner/operator assigns an independent eligible reviewer/moderator. The assignee acknowledges that seeing this machine advice permanently excludes them from official blind marking/moderation/release of the same response.
6. The GUI shows uncertain/critical criteria, original text, exact citations, provenance and reasons. The assignee confirms, edits all criterion marks with an exact recomputed total, or escalates. A missed critical error cannot be confirmed.
7. Candidate-token access displays formative outcomes separately from official released results. Current policy, monitoring and provenance are checked again at access time; a formerly visible outcome can become withheld after suspension.
8. Release authority can immediately suspend automation; owners/moderators can suspend appropriate approved policies. Resolve the cause through governed recovery before reactivation.

## 11. Run the dissertation experiments

Install `requirements-research.txt` as in step 2. The training-only CLI run is immediately executable without institutional model/data access:

```console
python -m experiments.workflow demo --out artifacts/student_synthetic_experiment --n 40
```

Use a new output path for a new run; preserve the first run's artifacts. These synthetic outputs exercise the experiment machinery and must not be described as measured LLM accuracy.

The demo command writes `dataset.json`, `config.json` and `results.json` in the new output directory. Students can paste the supplied generated `dataset.json` array into a training GUI dataset form. To execute a first GUI experiment on that synthetic dataset, the following complete queue configuration runs the actual lexical baseline on synthetic references:

```json
{
  "mode": "synthetic",
  "methods": ["B0"],
  "seed": 42,
  "ratios": [0.4, 0.2, 0.2, 0.2],
  "near_threshold": 0.9,
  "policy": {"pass_percent": 40, "grade_thresholds": [40, 60, 80], "tolerance": 1},
  "calibration": {"method": "isotonic"},
  "bootstrap": 100,
  "ablations": []
}
```

These are synthetic demonstration thresholds. For authentic study data, replace them with the preregistered institutional policy before approval and evaluation. B2–B7 need the package mapping and actual live-model configuration described in the experiment module guide; synthetic mode explicitly substitutes a demonstration provider for model experiments.

For GUI experiments:

1. **Owner/analyst → Experiments → Register annotated dataset.** Supply pseudonymous rows, actual faculty marks/critical-error annotations, source reference and institutional research/consent reference. Inspect the whole frozen dataset. Do not submit empty example arrays as a dataset.
2. A separate moderator inspects the dataset and approves it.
3. **Queue experiment.** Declare methods, random seed, split ratios, leakage threshold, approved grading policy, calibration configuration, method/package mapping and any explicit ablation recipes before opening test results. Lexical mode runs B0; local mode uses actual trained/model predictors; synthetic mode is restricted to synthetic data and explicitly labeled.
4. Start a fourth terminal:

```console
python -m certigrade --db data/vcet.sqlite3 research-worker --interval 5
```

5. Inspect the queued/running/completed/failed run and retained attempts. Missing model dependencies produce a failure record. Recover only an expired worker lease. A late worker cannot overwrite a newer attempt.
6. Download research predictions, metrics and complete run JSON. Record dataset, split, code/configuration and model hashes with each dissertation result table. Research jobs never change official marks.
7. For larger approved offline data, run:

```console
python -m experiments.workflow split approved_dataset.json --out artifacts/approved_split.json --seed 42
python -m experiments.workflow audit artifacts/approved_split.json --out artifacts/approved_split_audit.json
python -m experiments.workflow run artifacts/approved_split.json --config approved_experiment_config.json --out artifacts/approved_experiment_result.json
python -m experiments.workflow ablate artifacts/approved_split.json --config approved_experiment_config.json --recipes approved_ablation_recipes.json --out artifacts/approved_ablation_result.json
```

### Optional pretrained B1 experiment

The default B1 actually trains a small TF-IDF/tanh ordinal encoder from scratch. For the dissertation's pretrained-encoder comparison, select the separate `local_transformer` implementation. Its real loading/fine-tuning path is supplied, but real pretrained weights and Torch/Transformers execution were unavailable in the development environment; the adapter's contract/security tests use labeled doubles. Those tests are not a completed pretrained training result.

1. In a separate research environment, install the additional bounded dependencies and retain the resolved versions:

```console
python -m pip install -r experiments/requirements-pretrained.txt
python -m pip check
python -c "import torch, transformers, safetensors; print(torch.__version__, transformers.__version__, safetensors.__version__)"
python -m pip freeze > artifacts/pretrained_environment.txt
```

These optional bounds are not a tested institutional lock. The administrator must validate the chosen resolved versions and preserve approved wheels/hashes. Ordinary GUI assessment does not require these libraries.

2. The administrator obtains an approved licensed encoder snapshot at an exact upstream revision, with local fast tokenizer/configuration and safetensors weights. Follow **docs/V14_EXPERIMENTS.md → Optional pretrained B1** to compute `encoder_directory_digest` and create the protected registry JSON. The adapter refuses custom executable model code, pickle weights, symlinks, unsafe shards and incomplete/mismatched checkpoints. Students select an approved registry ID; requests cannot supply local model/checkpoint paths.
3. Configure the registry file and trained-output directory in both server and research-worker environments. Replace these example absolute paths with the administrator's actual paths before running the commands:

PowerShell:

```powershell
$env:CERTIGRADE_RESEARCH_ENCODER_REGISTRY = "C:/VCET_Research/encoder-registry.json"
$env:CERTIGRADE_RESEARCH_ENCODER_ARTIFACTS = "C:/VCET_Research/trained-encoders"
```

Linux:

```bash
export CERTIGRADE_RESEARCH_ENCODER_REGISTRY=/srv/certigrade/encoder-registry.json
export CERTIGRADE_RESEARCH_ENCODER_ARTIFACTS=/srv/certigrade/trained-encoders
```

4. Merge the following selection into the already complete research configuration, preserving its explicit grading policy and independent dataset partitions. Use GUI `mode: "local"`; an experiment containing only B1 does not need Ollama:

```json
{
  "methods": ["B1"],
  "method_options": {
    "B1": {
      "encoder": "local_transformer", "asset_id": "encoder_a",
      "epochs": 2, "batch_size": 4, "max_tokens": 256,
      "learning_rate": 0.00002, "max_steps": 500
    }
  }
}
```

5. Queue the approved GUI experiment and run its research worker, or use the documented `experiments.workflow run` command with the complete CLI configuration. The package trains only on `train` rows. It rejects a requested epoch plan above the maximum step budget instead of silently shortening it. Inspect the real result/failure, retained trained-artifact ID, `trained.safetensors`, tokenizer/configuration and training manifest; keep those artifacts with the result and software lock. Measure actual held-out performance before claiming pretrained-model validity.

The executable ablation catalog now provides a matched source-context removal comparison in group 1: registered views/order/seeds, rubric/model and CNFN/DM/rules remain matched while adaptive extras are disabled. Its isolated research scorer leaves missing evidence diagnostics unavailable and cannot become an operational marking bypass. Group 12 separately executes a raw-DC comparator whose `calibrated_probability` remains null; its uncalibrated selection score is explicitly named for risk/coverage analysis. Use the frozen recipe constructors in `experiments/ablation_catalog.py` and the full procedures in `docs/V14_EXPERIMENTS.md` rather than relabeling precomputed prediction files.

### Optional crossed mixed-effects analysis

For the optional crossed mixed-effects diagnostic, install its additional packages in the active research environment. These dependencies are not part of ordinary prediction/calibration installation. The fixed versions below are an explicit optional configuration; they are not a claim that a statistical fit was executed during this release:

```console
python -m pip install pandas==2.2.3 statsmodels==0.14.6
python -m pip check
python -c "import pandas, statsmodels; print(pandas.__version__, statsmodels.__version__)"
python -m pip freeze > artifacts/mixed_effects_environment.txt
python -m experiments.workflow mixed-effects approved_mixed_effects_rows.json --out artifacts/mixed_effects_result.json
```

`approved_mixed_effects_rows.json` is a UTF-8 array of actual observations, each with `student_id`, `question_id`, `course_id`, `rater_id`, finite `observed` and finite `predicted`. Use real repeated/clustering identifiers and the approved analysis dataset; one illustrative row does not support fitting the model. The output records convergence, fixed effects and crossed random-intercept variance components. Check convergence/singularity and the preregistered design before interpretation. The package supports pip installation as documented by [statsmodels](https://www.statsmodels.org/stable/install.html); [the pinned 0.14.6 distribution](https://pypi.org/project/statsmodels/0.14.6/) is available separately. No completed authentic mixed-effects analysis is supplied.

The split output contains `rows` and `manifest`; the supplied loader accepts that exact wrapper, so the four commands above can be run in sequence without manually extracting its rows. `docs/V14_EXPERIMENTS.md` documents the schema and other analysis commands. That module guide provides complete method and ablation configurations. Predeclare the scientific contrasts, hyperparameters and grade boundaries. Keep held-out question/course cohorts and duplicate/exam/student connected components together. If a single exam identifier joins the whole dataset into one component, obtain independent cohorts; inventing a different exam ID per answer is not a valid fix.

## 12. Run the faculty interface study

1. Obtain the actual institutional study/consent approval. Create dedicated reviewer study accounts with **no source-course membership**.
2. **Course owner → Reviewer study → Create research protocol.** Enter title/version, actual approval reference, complete participant notice, preregistered settings, retention statement and independently adjudicated case IDs/critical labels. Use a case count divisible by three. Choose frozen `display_mode` as `evidence` or `score_only`. Comparing those interface modes requires separately approved protocols and predeclared disjoint case blocks or independent cohorts; the built-in allocation counterbalances assistance conditions within a protocol, not interface modes across protocols.
3. An independent moderator inspects and approves the frozen protocol and case snapshots.
4. Owner invites the dedicated accounts. Each participant signs in, reads the notice and records their own voluntary consent. Invite at least three participants in a multiple of three, obtain consent from every included participant, and then freeze the seeded counterbalanced allocation. Allocations are not repeatedly randomized until convenient.
5. Participants use **Start timed task**. Unaided cases never expose a machine mark; human-first cases require a committed independent judgment before reveal; machine-first cases disclose the assigned stored recommendation. Enter initial/final criterion marks and required reason/critical-error/confidence responses as permitted by the condition.
6. Complete the post-block questionnaire. Withdrawal and closure stop further study activity without changing official grades.
7. Export study protocol, assignment, judgment, feedback and metric reports under the authorized role. Analyze timing and machine-error acceptance with the predeclared unit of analysis. A functioning randomization/timing instrument is not a completed VCET faculty study.

## 13. Signed evidence archive and deterministic replay

The server administrator creates a signing key outside the source package and protects it under the service account. Do not include the private key in a student ZIP or source-control repository:

```console
python -m certigrade.replay keygen --private-key ../vcet-secrets/export-private.pem --public-key ../vcet-secrets/export-public.pem
```

Set `CERTIGRADE_EXPORT_SIGNING_KEY` to the **absolute private-key path** in the web-server environment before starting it. Retain the public key through an independent trusted channel; an archive cannot establish its own trust merely by containing a public key.

1. In **Reviewer study**, an owner/analyst can request full-content export permission for a package and authorized recipient, with actual source-redistribution/response-data authority and expiry.
2. A separate moderator who is neither requester nor recipient approves the grant. Full exports require permitted source rights and a current package-specific grant; otherwise use a redacted archive. Auditors always receive redacted archives.
3. An authorized moderator/analyst/auditor chooses **Signed evidence archive**, up to 20 response IDs, purpose and permission/custody reference. For full content, the named recipient clears redaction and uses the exact approved purpose; the GUI limit is 32 MiB uncompressed. Download the ZIP and retain its SHA-256.
4. Verify and replay using a trusted locally installed application version:

```console
python -m certigrade.replay verify CertiGrade_Signed_Evidence.zip --trusted-public-key ../vcet-secrets/export-public.pem
python -m certigrade.replay checkpoint CertiGrade_Signed_Evidence.zip --trusted-public-key ../vcet-secrets/export-public.pem
python -m certigrade.replay replay CertiGrade_Signed_Evidence.zip --trusted-public-key ../vcet-secrets/export-public.pem
```

The archive retains frozen package/input/observations/configuration and included code assets where rights permit. It does not bundle external model weights or execute archived Python automatically. Redacted archives verify commitments but cannot replay withheld content. A changed local engine must report incompatibility instead of pretending to reproduce an older method. Preserve failed-safe and non-reproducible statuses with their causes.

## 14. Generate reports, OCR records and academic reports

The current registry contains **55 general report types**, each supporting four formats (**220 report-format combinations**). The GUI shows only the reports allowed for the signed-in role and course. In **Reports**, select the authorized course and report; click **CSV**, **XLSX**, **PDF** or **JSON**. The server applies the same role/course/blinding rules to every format. Report downloads may be empty legitimately when no eligible records exist; an empty PDF is not evidence of completed grading.

Academic exam/course/semester/CO/PO/PSO/CGPA reports require approved academic plans, grading policies, roster/attendance and released marks. Create the grading plan first, then exam, course, semester and outcome/cumulative plans in **Academic plans**. Obtain independent approvals for plans and required evidence. Missing results remain incomplete according to the approved policy; they are not guessed as zero or passed.

For a scanned answer, **Originals & OCR** retains the original, renders pages, performs optional OCR and requires a human to inspect every page and verify transcription before submission. Diagram/mixed originals are routed to faculty review; text-only grading does not become automatic diagram grading. Unsupported or poor-quality handwriting/language input needs an institution-approved process.

Candidate portal tokens are issued through authorized staff and entered in the portal form. Tokens are not placed in a URL. ERP export batches and outbound delivery are separately configured integrations: a queued job is not evidence of receipt. Do not send real email or ERP records while using training data; institution-approved destinations and credentials are required. General reports have four export formats; ERP batch contracts may expose only their supported CSV/JSON formats.

## 15. Validate, benchmark and retain evidence

Run the automated suite after installation and before institutional acceptance:

```console
python tools/run_tests.py
python -m certigrade --db data/training.sqlite3 check
python tools/v14_benchmark.py --package examples/assessment_package.json --cases examples/v14_benchmark_cases.json --mode demo --workers 2 --repetitions 3 --warmups 1 --output artifacts/student_demo_benchmark.json
```

The test runner writes `artifacts/unittest_output.txt` and `artifacts/unittest_summary.json`, including failures and skipped tests. `docs/TEST_RESULTS_V14.md` reconciles the recorded evidence; regenerate it with `python tools/write_test_report.py` after refreshing the final test/export/install artifacts. It flags stale or blocked evidence rather than treating it as passed.

The benchmark reports attempts, failures, successful-only and all-attempt latency, throughput and hardware/runtime metadata. Use `--mode live --model ACTUAL_TAG --expected-digest ACTUAL_DIGEST` for actual-model performance. Do not quote demo timing as model timing or inference accuracy.

To run browser acceptance, create a separate **new** disposable database and credentials file as described at the beginning of `tools/browser_smoke.mjs`, start its server, then install the script's pinned Playwright dependency and its browser:

```console
npm install --no-save playwright@1.62.1
npx playwright install chromium
node tools/browser_smoke.mjs data/browser_credentials.json http://127.0.0.1:8080
```

Browser binaries and operating-system dependencies must actually be available. If launch/download is blocked, retain that failure and mark browser acceptance **pending**; passing HTTP tests or a JavaScript syntax check does not substitute for rendered GUI execution. This package includes added 1.4 browser steps, but their status must come from an actual run on the target lab machine.

Retain the interpreter/SQLite version, dependency lock, test log, database check, numerical reconstruction, all populated report readbacks, browser evidence, actual-model contract/robustness results, held-out accuracy/calibration results and faculty acceptance signatures. Quote measured results and confidence intervals only from the appropriate frozen run.

## 16. Back up, upgrade, restore and deploy

Stop the web server and all workers before an upgrade. Keep the old source package and a verified old database backup. From the new 1.4 project directory:

```console
python -m certigrade --db data/vcet.sqlite3 upgrade --backup backups/vcet_before_v14.sqlite3
python -m certigrade --db data/vcet.sqlite3 check
python -m certigrade --db data/vcet.sqlite3 schema
```

`upgrade` creates a new backup path, checks it, migrates supported historical versions to schema 5 and checks the result. Do not run `init` against an existing installation. The schema command prints the current executable SQL design; redirect it to a file if required for the dissertation appendix.

Routine backup and a restore drill into a **new** path:

```console
python -m certigrade --db data/vcet.sqlite3 backup backups/vcet_verified_snapshot.sqlite3
python -m certigrade --db data/restore_drill.sqlite3 restore backups/vcet_verified_snapshot.sqlite3 --confirm-new-database
python -m certigrade --db data/restore_drill.sqlite3 check
```

Every destination must be a new file; select a dated filename for each actual backup. Verify the restored application in an isolated training/test environment before relying on the recovery procedure.

For a LAN production service, the institution's administrator must configure HTTPS/TLS termination, service identity, protected secrets, access controls and process supervision. The built-in development server intentionally binds only to loopback. Production serving uses the installed Waitress dependency and requires `CERTIGRADE_SECURE_COOKIE=1` behind TLS:

PowerShell:

```powershell
$env:CERTIGRADE_SECURE_COOKIE = "1"
python -m certigrade --db data/vcet.sqlite3 serve --production --host 127.0.0.1 --port 8080
```

Linux:

```bash
export CERTIGRADE_SECURE_COOKIE=1
python -m certigrade --db data/vcet.sqlite3 serve --production --host 127.0.0.1 --port 8080
```

Access this production service through its administrator-configured HTTPS URL. A secure session cookie is not sent by a normal browser over plain HTTP; use the earlier development command for the loopback training exercise.

Run the assessment, monitoring and research workers under supervised services with the same database path, Python environment and required frozen model settings. Run a delivery worker only for institution-authorized configured outbound work. Do not point several hosts at a SQLite file on a network share or claim multi-host failover is implemented.

## 17. Common problems and exact next action

| Symptom | Next action |
|---|---|
| Browser cannot connect | Confirm the server terminal is still running, correct venv/database, and URL/port. Use `127.0.0.1`; inspect the server error. |
| GUI opens but jobs remain queued | Start the assessment worker against the same database; check paused course, active package and worker/model configuration. |
| “Upgrade required” | Stop services and run `upgrade --backup NEWFILE`; then `check`. |
| “Refresh before continuing” | Reload the case; another actor/version changed the response. Do not resend a stale correction blindly. |
| Live result failed | Check local service, exact installed model name/digest, bounded timeout, schema and flags. Retain the failed attempt. |
| Calibration unavailable | Verify real pinned result provenance, approved current labels, disjoint students, all required diagnostics and both outcome classes for the selected calibrator. |
| Formative feedback withheld | Inspect policy dates, active asset, exact package/result provenance, monitoring freshness, hard flags and boundary crossing. Repeatedly rerouting does not reroll an audit sample. |
| Source/package cannot activate | Inspect every independent approval and current gold gate, rights/access, effective interval and latest version. Fix the cause and create governed replacements where needed. |
| OCR/PDF error | Confirm Tesseract, language data and Poppler commands are on the server account's path; inspect the original and input limits. |
| Export denied | Check role/course/blinding. Full signed content needs current source-rights grants and the configured signing key. |
| Archive verifies but replay is unavailable | Check redaction, retained inputs, exact compatible engine and missing model dependencies. Verification and complete replay are different outcomes. |
| Research run failed | Inspect retained attempt status, dataset/split audit, required policy, method configuration and actual dependency/model setup. Do not replace failure with a precomputed favourable CSV. |

## 18. Check hardware and local model execution

This project requires an ordinary computer, not a sensor, microcontroller or custom electronic device. Paper capture is optional: an existing scanner or phone saves a PNG/JPEG/PDF for **Originals & OCR**. The optional inference GPU serves local Ollama; the supplied optional pretrained B1 training backend explicitly uses CPU float32. Read `docs/HARDWARE_AND_DEPLOYMENT.md` before purchasing anything. Its detailed procurement, software connection, OCR and capacity procedures distinguish planning specifications from measurements.

Configure `OLLAMA_NO_CLOUD=1` in the Ollama daemon environment, restart the daemon and retain the local-only log/configuration. Approved local tags and exact digests are required. The adapters reject known cloud-routing metadata, but a loopback URL or absent remote marker does not independently attest network locality. Run the application and model worker in the same operating-system network environment; a Windows service and WSL do not automatically share loopback.

Benchmark runs require new filenames. An existing path, dangling symlink or competing writer is refused without replacing earlier evidence. Atomic publication requires a local filesystem with hard-link support. Release verification separately retains unique raw benchmark results and an explicitly refreshed latest snapshot.

## 19. Execute the paired intervention experiment

This experiment tests whether the implemented diagnostic controller changes computation appropriately when its authorized evidence or evaluator observations become inadequate. It compares two executions of the same held-out answer and evidence snapshot. It does not train a new language model, prove patentability or authorize a student mark. Synthetic fault fixtures test software behavior; they cannot be reported as real model findings.

### Research question and comparison

The fixed arm uses its registered initial evaluator views. The cause-aware arm can expand retrieval, request an additional registered view or use an independently pinned verifier fallback when the corresponding diagnostic condition is met. Both arms have the same initial inputs and resource ceilings. The existing completed-predictor calibration and formative routing remain separate. This experiment does not reuse a final calibrator at intermediate checkpoints or claim an anytime-valid uncertainty guarantee.

Freeze the question package, data splits, intervention list, thresholds, seed and budgets before executing the held-out cases. Define the expected action for each intervention. A negative result, no diagnostic improvement, an abstention, or higher compute cost must remain in the results.

### Complete the synthetic GUI exercise

1. Start the disposable training installation using the main student procedure. Keep the server running. In another activated terminal start `python -m certigrade --db data/training.sqlite3 research-worker`.
2. Sign in as an owner. Create a question package from `examples/intervention_package_v142.json`, using the field mapping below and obtain a separate moderator's approval. Record its actual integer package ID; never assume the ID is 1 in an existing database.
3. Open **Experiments** and choose **Register annotated dataset**. Paste the complete JSON array from `examples/intervention_dataset_v142.json`. Give it a title beginning with “Synthetic intervention exercise”; state that the answers and reference labels are artificial and that no participants are involved.
4. Sign in as a separate moderator, inspect the dataset, then choose **Approve dataset**. This approval checks the exercise inputs; it is not VCET deployment approval or validation of a grading model.
5. Sign in as the owner or analyst and choose **Queue paired intervention audit** for that dataset. Select synthetic mode. Map the dataset question identifier to the approved package ID in the package-mapping field. For example, `{"Q1": 12}` means the actual approved package 12 supplies question Q1.
6. Choose the no-change, restricted-retrieval, no-authorized-evidence and future-dated-source interventions. The two explicitly named evaluator/verifier fault fixtures are available only in synthetic mode. Keep the supplied thresholds, seed and budgets for the first run and retain the resulting configuration.
7. Retain the predefined train, development, calibration and test partitions in the example. Only test responses enter the paired audit. The server checks student/examination/exact/near-duplicate separation before invoking the experiment. Do not move failed cases or tune thresholds after seeing the test output.
8. Queue the run once. Observe **Queued**, **Running**, then **Done** or **Failed** in the persisted run list. A worker must be running for queued work to progress. Recover an expired worker through the supplied recovery action; never edit the SQLite job rows by hand.
9. Choose **Inspect run** and **Download run JSON**. Retain the manifest, configuration, split audit, predictions and paired artifacts. Each arm preserves the input/result hashes, engine trace, stop flags, operation reservations and available provider telemetry.
10. Open **Reports & exports**, select the correct course, then download **Intervention pairs** and **Intervention summary** in CSV, XLSX, PDF and JSON. Use the run ID to distinguish repeated exercises. Other approved research runs remain available in the normal research reports.
11. For the no-authorized-evidence and future-dated-source interventions, check that the source gate was reached and unsupported machine scoring was blocked. A model initialization failure leaves that source gate unobserved; it is not a confirmed source-gate pass. Inspect any reported provenance escape as a failure, not as a successful answer. For restricted retrieval or disagreement, inspect the diagnostic before/after fields and the additional reserved inference calls.
12. Preserve the complete run even if its hypothesis is unsupported. Changing a threshold, seed, model, package or intervention defines a new configuration and requires a new recorded run. Official response marks, reviews and releases must remain unchanged.

### Supplied files and exact package form values

| File | How students use it |
|---|---|
| `examples/intervention_package_v142.json` | Read the package and enter the corresponding fields below in **Question packages → Create question package**. |
| `examples/intervention_dataset_v142.json` | Paste the full artificial row array into **Register annotated dataset**; preserve all identifiers, labels and split fields. |
| `examples/intervention_config_v142.json` | Offline Python experiment configuration containing embedded packages and `provider`. It is not the GUI request format; the GUI uses `mode` and actual database `package_ids`. |

For the disposable synthetic course, enter the following. Course outcome and Bloom values below are training metadata, not approved VCET assessment policy.

| GUI field | Value for this exercise |
|---|---|
| Course | The disposable training course to which the owner and moderator both belong. |
| Package title | `SYNTHETIC paired-intervention teaching package` |
| Version label | `synthetic-intervention-v1` |
| Maximum marks | `10` |
| Exam / assessment date | `2026-09-01` |
| Course outcome and Bloom level | `CO1` and `L2` |
| Question | `Explain transaction atomicity and isolation.` |
| Criterion ID and label | `c1`; `Atomicity and isolation concepts` |
| Criterion maximum and dimension | `10`; `accuracy` |
| Required concepts | `atomicity, isolation` |
| Criterion detail JSON | Leave the optional field `{}` for this synthetic fixture. |
| First evidence ID and title | `atomicity_source`; `Artificial training source A` |
| First reference excerpt | `Atomicity means all or nothing: a transaction completes wholly or rolls back.` |
| Second evidence ID and title | Click **Add evidence**; use `isolation_source`; `Artificial training source B`. |
| Second reference excerpt | `Isolation prevents interference between concurrent transactions.` |
| Effective date for both sources | `2026-01-01`; leave the optional end date blank. |
| Citation metadata JSON | Leave each optional field `{}` because these are original artificial exercise statements. |
| Model configuration JSON | `{"retrieval":{"mode":"bm25","top_k":5}}` |
| Fuzzy configuration JSON | Retain the supplied form defaults for this exercise. Saving materializes the actual assets; separate moderator approval is still required. |

Click **Save immutable draft**, sign out, then use the independent moderator account to inspect and approve it. Record the displayed package ID and map Q1 to that integer in the paired-audit form. The saved GUI package includes course, outcome, approval and fully materialized fuzzy metadata, so its digest need not equal the minimalist offline JSON file; each run records its actual frozen package. Do not claim identical file hashes across those distinct representations. Keep the package approved through queueing, execution and commit. Archiving it during a run prevents its result from being accepted.

The default GUI includes the four nonfixture interventions. With the supplied four test responses this produces 16 paired cases and 32 arm executions. If both synthetic-only fixtures are selected, it produces 24 paired cases and 48 arm executions. These are counts of registered executions, not measured educational accuracy. All cases must fit the frozen whole-run ceilings; the application rejects oversize runs instead of dropping cases.

### Execute and verify the standalone artifact

The same supplied example can run from the extracted project directory without a model server. This standalone command creates an offline JSON artifact; use the GUI workflow above when the result must appear in the database and GUI reports.

```console
python -m experiments.interventions_v142 run --dataset examples/intervention_dataset_v142.json --config examples/intervention_config_v142.json --output artifacts/intervention_teaching_run.json
python -m experiments.interventions_v142 verify artifacts/intervention_teaching_run.json
```

Use a new output filename on every run. The supplied offline configuration selects all six interventions, so expect 24 pairs and 48 arm records. The verifier must report `"valid": true`; its consistency check covers the frozen population, both inputs, metadata, source snapshots, outcome projections and recomputed summary. The remaining 12 train/development/calibration rows contribute to the split audit; they are not scored by this paired experiment. No calibration probability or conformal interval is fitted here. All 16 answers and all fields named `human1`, `human2` and `adjudicated` in this file are explicitly artificial fixture values.

Read `examples/INTERVENTION_EXAMPLE_V142.md` for the complete core contract. Hash consistency detects accidental alteration; an actor who can rewrite every hash is outside that proof. Use the signed archive and controlled database workflows for their documented stronger provenance.

### Read the measurements correctly

| Measurement | Interpretation |
|---|---|
| Paired prediction availability | Whether each arm produced a valid machine prediction or abstained; unavailable predictions remain in the denominator |
| Diagnostic resolution | Whether a specified observable deficiency present in the fixed arm is absent in the adaptive arm; this does not establish semantic correctness |
| Added reserved inference calls | Difference in engine call reservations; it is not automatically the measured count of completed network requests |
| Calls added without diagnostic resolution | Resource reservations spent on cases whose named diagnostic was not resolved; interpret alongside the reason and failure trace |
| Provider token telemetry | Observed input/output tokens when the provider reports them; unavailable values remain null |
| Provenance guard outcome | Whether a case designed to lack eligible evidence was blocked from producing a machine mark |
| Reference-based error | Descriptive difference from supplied reference marks on available labeled pairs; synthetic references are fixture values |

The audit does not estimate safe auto-accept coverage, a validated reduction in faculty workload, or matched-risk superiority merely because two arms run successfully. Those conclusions require the separately approved reference dataset, completed-predictor calibration, adequate sample size and a prespecified comparative analysis.

### Move to real research data

Use institutionally authorized, pseudonymous data with independently recorded faculty references. Register local mode only after configuring and verifying the approved local model and its exact digest. Synthetic evaluator and verifier fault injection is prohibited in local mode. Run the full B0–B7 and relevant nonfuzzy/calibrated baselines alongside the intervention study. Record model versions, uncertainty assumptions, unavailable cases, dependence between views and the actual hardware. Measure confidence intervals with the student as the clustering unit where the protocol requires it. Repeat the final evaluation independently without changing the frozen test specification.

The strongest research claim supported by this implementation is a testable, provenance-bound two-stage method and a reproducible diagnostic intervention experiment. Its empirical benefit and distinction from the closest prior art must still be demonstrated with real observations.

