# Paired intervention experiment for students

This experiment tests whether the implemented diagnostic controller changes computation appropriately when its authorized evidence or evaluator observations become inadequate. It compares two executions of the same held-out answer and evidence snapshot. It does not train a new language model, prove patentability or authorize a student mark. Synthetic fault fixtures test software behavior; they cannot be reported as real model findings.

## Research question and comparison

The fixed arm uses its registered initial evaluator views. The cause-aware arm can expand retrieval, request an additional registered view or use an independently pinned verifier fallback when the corresponding diagnostic condition is met. Both arms have the same initial inputs and resource ceilings. The existing completed-predictor calibration and formative routing remain separate. This experiment does not reuse a final calibrator at intermediate checkpoints or claim an anytime-valid uncertainty guarantee.

Freeze the question package, data splits, intervention list, thresholds, seed and budgets before executing the held-out cases. Define the expected action for each intervention. A negative result, no diagnostic improvement, an abstention, or higher compute cost must remain in the results.

## Complete the synthetic GUI exercise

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

## Supplied files and exact package form values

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

## Execute and verify the standalone artifact

The same supplied example can run from the extracted project directory without a model server. This standalone command creates an offline JSON artifact; use the GUI workflow above when the result must appear in the database and GUI reports.

```console
python -m experiments.interventions_v142 run --dataset examples/intervention_dataset_v142.json --config examples/intervention_config_v142.json --output artifacts/intervention_teaching_run.json
python -m experiments.interventions_v142 verify artifacts/intervention_teaching_run.json
```

Use a new output filename on every run. The supplied offline configuration selects all six interventions, so expect 24 pairs and 48 arm records. The verifier must report `"valid": true`; its consistency check covers the frozen population, both inputs, metadata, source snapshots, outcome projections and recomputed summary. The remaining 12 train/development/calibration rows contribute to the split audit; they are not scored by this paired experiment. No calibration probability or conformal interval is fitted here. All 16 answers and all fields named `human1`, `human2` and `adjudicated` in this file are explicitly artificial fixture values.

Read `examples/INTERVENTION_EXAMPLE_V142.md` for the complete core contract. Hash consistency detects accidental alteration; an actor who can rewrite every hash is outside that proof. Use the signed archive and controlled database workflows for their documented stronger provenance.

## Read the measurements correctly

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

## Move to real research data

Use institutionally authorized, pseudonymous data with independently recorded faculty references. Register local mode only after configuring and verifying the approved local model and its exact digest. Synthetic evaluator and verifier fault injection is prohibited in local mode. Run the full B0–B7 and relevant nonfuzzy/calibrated baselines alongside the intervention study. Record model versions, uncertainty assumptions, unavailable cases, dependence between views and the actual hardware. Measure confidence intervals with the student as the clustering unit where the protocol requires it. Repeat the final evaluation independently without changing the frozen test specification.

The strongest research claim supported by this implementation is a testable, provenance-bound two-stage method and a reproducible diagnostic intervention experiment. Its empirical benefit and distinction from the closest prior art must still be demonstrated with real observations.
