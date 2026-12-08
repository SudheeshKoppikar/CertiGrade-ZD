# Paired intervention teaching example

This is an artificial software-contract example, not an experiment on students.
All 16 answers and the `human1`, `human2` and `adjudicated` values are invented.
The word `human` is the research dataset schema's field name; these values were
not collected from human markers. Do not use the example results as educational
accuracy, fairness, patentability or publication evidence.

## Supplied files

- `intervention_dataset_v142.json`: 16 pseudonymous artificial records, with four
  separate records in each of train, development, calibration and test.
- `intervention_package_v142.json`: a 10-mark teaching package with two separate
  source records. Its `teacher_approved` Boolean enables the software fixture;
  it does not supply database approval by a real teacher.
- `intervention_config_v142.json`: standalone CLI protocol, including the complete
  package snapshot and all six registered interventions.

## Run without a model server

From the extracted project directory, after the normal Python setup:

```console
python -m experiments.interventions_v142 run --dataset examples/intervention_dataset_v142.json --config examples/intervention_config_v142.json --output artifacts/intervention_teaching_run.json
python -m experiments.interventions_v142 verify artifacts/intervention_teaching_run.json
```

The output filename must be new. Keep each run as separate evidence. The verifier
checks the frozen case population, both arm inputs, reference metadata, source
snapshots, arm and outcome projections, hashes and recomputed summary. Hash
consistency is accidental-change detection; signed exports and controlled
database records are needed for stronger provenance.

Expected result: **24 pairs and 48 arm records** (four test responses × six
interventions × two policies). The verifier prints `"valid": true`. The other
12 records participate in the split audit; they are not evaluated in this paired
audit. No calibrator or conformal interval is fitted by this command.

The first four source interventions are `none`, `restricted_top_k`,
`no_authorized_evidence` and `future_dated_sources`. The last two,
`fixture_view_disagreement` and `fixture_verifier_unknown`, deliberately inject
named synthetic provider fixtures. The program prohibits these two injected
fixtures in live-model mode. Source perturbations affect isolated research
copies; the original package and official marks remain unchanged.

## Run through the GUI and database

1. Start the application and research worker using the Student Implementation
   Guide. Use an isolated training database for this example.
2. As a teacher in the chosen course, create an assessment package using the
   content of `intervention_package_v142.json`. Submit it through the normal
   independent approval workflow. Note the resulting approved package ID.
3. As owner or analyst, open the Research area. Create a dataset, paste the full
   JSON array from `intervention_dataset_v142.json`, and label both its source
   and ethics reference `SYNTHETIC TEACHING FIXTURE — NO HUMAN PARTICIPANTS`.
4. A separate moderator approves the dataset. A dataset author cannot approve
   their own dataset.
5. Queue a **Paired intervention audit**, select synthetic execution, and map
   research question `Q1` to the approved package ID from step 2. The course
   must match the package and dataset. Retain the supplied splits.
6. Select all six interventions to reproduce the CLI example. The GUI defaults
   to the four source interventions; with that default, expect **16 pairs and
   32 arm records** instead of 24 and 48.
7. Leave the documented default budgets and thresholds. The program rejects an
   oversized protocol before running either arm; it never silently truncates
   the requested cases.
8. Open the completed run. Inspect both fixed and cause-aware results, actions,
   source-boundary checks and hashes. Export **Intervention pairs** and
   **Intervention summary** from Reports in CSV, XLSX, PDF or JSON. Research
   predictions and research metrics remain available as general exports.

The existing immutable research dataset, run and attempt tables retain the
results. This feature needs no additional database table, device or hardware
interface. The core Python API is `run_intervention_audit(rows, config)`; the GUI
uses database-approved package IDs rather than the CLI's embedded `packages`.

## Read the result correctly

Each pair uses the same answer, source snapshot, initial three views and random
seed. The two concrete policy packages differ only in whether cause-aware
computation is enabled. Arm execution order is randomized reproducibly. Both
arms have equal predeclared call and reserved output-token caps; the entire run
also has a checked worst-case cap.

The scorer shared by B6/B7 is used before probability calibration. Selecting
`B7` in the research protocol identifies that engine family; this experiment
does not execute the full B7 calibration and conformal workflow.

- **Diagnostic resolution** means the declared observable deficiency was
  present in the fixed arm and absent in the cause-aware arm. It is not proof
  that a mark became correct.
- **Reserved model calls** are computation-budget reservations. They are not
  substituted for measured network requests or token usage. Missing measured
  tokens remain null. BM25 expansion can resolve coverage with zero extra
  model calls.
- **Confirmed source blocking** requires the source guard and its retrieval
  trace. A null mark caused by a dead model server is recorded as abstention;
  it does not count as successful source-boundary testing.
- **Extra calls without diagnostic resolution** count a precisely defined
  observable outcome. They are not a general economic-waste measure.
- **Error comparison** is descriptive and requires both expert fields,
  adjudication and both scored arms. In this teaching example, all labels are
  artificial; the resulting numbers are not research findings.
- Matched-risk cost reduction, calibrated online stopping and operational
  release authorization are not produced. Every official assessment still
  follows independent faculty review and moderation.

For a real study, obtain the institution's approved independent dataset and
reference marks, register the protocol before examining test outcomes, use
exact local model digests, select only allowed non-fixture interventions, and
retain every failure and abstention. A passing synthetic exercise demonstrates
the software path only.
