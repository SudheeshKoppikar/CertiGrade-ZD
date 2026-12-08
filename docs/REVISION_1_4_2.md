# CertiGrade-ZD 1.4.2 revision notes

Application version **1.4.2**, database schema **5**. The actual stack remains
Python/WSGI, browser JavaScript and SQLite. This revision retains the existing
22 dissertation functional requirements and six principal use cases, and brings
the documented operational catalogue to **158 defined use cases**. It registers
**55 report kinds** in CSV, XLSX, PDF and JSON: **220 report-format combinations**.
Consult the final release verification report for execution outcomes; these
notes intentionally do not copy an earlier release's test count or hashes.

## Added research implementation

The Research GUI now queues a **Paired intervention audit** using independently
approved datasets and approved question packages. The existing research worker,
SQLite run/attempt records, course permissions, idempotency and lease fencing
retain its results. Package eligibility and operator authority are rechecked
before execution and commit. Official marks are never changed by this workflow.

`experiments/interventions_v142.py` executes fixed and cause-aware policies on
the same held-out answer/source snapshot, initial views, seed and equal arm
budgets. The cause-aware enable flag is the only policy difference. A frozen
protocol declares six supported interventions, per-arm and whole-run limits,
and reproducible arm order. Source restrictions operate on isolated copies;
injected view-disagreement and verifier fixtures are allowed only in synthetic
mode. The shared B6/B7 scorer is compared **before** probability calibration.

Results retain both arms, failures, source changes, marks, diagnostic states,
actions, reserved computation, available measured telemetry and provenance.
Artifact verification binds the full case population, original source packages,
raw-answer hashes, expert-reference metadata and reported outcome projections.
`intervention_pairs` and `intervention_summary` expose scoped reports in all four
formats; auditors receive aggregate summaries only.

The teaching example is ready to run:

```console
python -m experiments.interventions_v142 run --dataset examples/intervention_dataset_v142.json --config examples/intervention_config_v142.json --output artifacts/intervention_teaching_run.json
python -m experiments.interventions_v142 verify artifacts/intervention_teaching_run.json
```

The output filename must be new. The supplied 16 artificial records have four
records per partition. All six interventions produce 24 pairs / 48 arm records;
the four default GUI interventions produce 16 pairs / 32 arm records. All supplied
reference marks are invented fixture data. See
`examples/INTERVENTION_EXAMPLE_V142.md` for GUI approval and execution steps.

## Corrected implementation defects

- Authorized selective route/check reports now include complete retained
  history beyond the recent 500-route GUI window. Current unchecked cases and
  older assignments remain visible within permissions.
- The shared checkbox helper sends the normal checked `on` value, preserves
  explicit values and leaves unchecked controls absent. Executable GUI
  component contracts cover curriculum rights/OCR and research selections.
- Local-model adapters reject reported cloud/remote execution metadata in
  model inventories and responses. Deployment still requires daemon-side
  cloud disabling and a trusted local runtime; loopback alone is insufficient.
- Repeated release verification retains previous benchmark snapshot bytes and
  hashes before updating its latest-result alias. Corrupt history stops the
  update instead of silently replacing evidence.

Verification anchors include `test_interventions_v142.py`,
`test_intervention_integration.py`, `test_gui_form_contracts.py`, the history
regression in `test_selective.py`, remote-model checks in `test_engine.py` and
`test_retrieval.py`, and `test_benchmark_delivery_v142.py`. Final report-format
readback and full-suite outcomes are documented separately.

## Hardware and research scope

No custom electronic hardware is required. Optional scanners/phones supply
files through external capture software and the upload GUI; no device driver or
camera-stream integration is claimed. Local Ollama inference can use supported
CPU/GPU hardware selected by that runtime. The supplied optional pretrained B1
training backend uses CPU float32. Procurement profiles are planning guidance,
not measured model-fit or institutional-capacity guarantees. See
`CertiGrade_ZD_Hardware_Research_Readiness.md`.

The implemented computation policy uses observable diagnostic triggers, followed
by separate post-result calibration/routing when approved assets exist. The new
paired experiment does not implement calibrated online stopping, anytime-valid
conformal coverage or matched-risk cost savings. Diagnostic resolution is not
proof of a corrected grade, and a failed provider is not counted as a confirmed
source-guard success. Reserved calls/tokens are distinguished from measured
usage; unavailable measurements remain null.

Rendered-browser acceptance, actual pinned-model/pretrained execution,
independent faculty-labeled VCET studies and institutional deployment acceptance
remain separate evidence gates. Automatic diagram grading is outside the
validated scope. This revision makes a candidate research contribution testable;
it does not establish journal acceptance, patent novelty or universal
correctness. The dissertation, GUI/database design, hardware guide and student
procedure preserve these distinctions.
