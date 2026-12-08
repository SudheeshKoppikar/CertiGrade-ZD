# Independent intervention-audit review

Review date: 20 September 2026. Scope: `experiments/interventions_v142.py`, its application integration in `certigrade/research.py`, report projections, and research GUI. This was an independent review of the new implementation while its owners corrected findings. It does not establish novel priority or real-model effectiveness.

## Confirmed findings and final disposition

| Reproduction | Original behavior | Corrected behavior independently observed |
|---|---|---|
| Change a paired mark while leaving stored engine output unchanged, then recalculate summary | Artifact verifier returned valid | Rejected as paired outcome projection mismatch |
| Remove an entire pair and its two arms without changing the frozen protocol | Artifact verifier returned valid | Rejected against the frozen case roster |
| Replace all shared-input hashes with the same invented digest | Artifact verifier returned valid | Rejected after recomputing the input hash from stored package, answer and seed |
| Replace expert reference marks and recalculate error summary | Artifact verifier returned valid | Rejected against roster-bound reference metadata |
| Alter a prediction's normalized answer hash | Artifact verifier returned valid | Rejected after recomputing it from raw saved answer |
| Relabel a synthetic execution as a local-model execution | Artifact verifier returned valid | Rejected by origin/version/authority derivation |

Unchanged fresh artifacts remained valid. These checks detect the tested inconsistencies under an unchanged frozen protocol; they do not supply authenticity against an actor who can replace all records, hashes and signing keys.

Two interpretation issues were also corrected. A missing mark caused by an unavailable provider no longer counts as confirmed source-gate blocking: confirmation requires the actual missing-authorized-retrieval flag and retrieval trace. The GUI names the comparison as a fixed versus cause-aware **pre-calibration engine** audit, avoiding the claim that it executes B7's external probability calibration and conformal stage. The retained metrics explicitly withhold matched-risk cost reduction and calibrated online-stopping conclusions.

The application worker now rechecks configured package approval at result commit, in addition to queue/start checks and requesting-user authority. The owning integration agent added an archive-during-execution regression. Offline research uses approved immutable historical package snapshots; it is not permission to activate that snapshot for current production assessment.

## Scientific and operational properties reviewed

- Every held-out response multiplied by every selected intervention produces both arms, or preflight rejects the whole oversized/invalid configuration. No successful-path truncation is used.
- The same input/source snapshot, initial registered views and evaluator seeds are used for both arms. Arm order is shuffled from the frozen seed.
- Expert marks are used for retrospective reporting, not supplied to either evaluator as control inputs.
- Missing expert labels and abstentions remain in the retained records. Descriptive error summaries identify their complete-pair denominator.
- Synthetic injected providers are explicitly labeled and refused in live mode. Live execution requires frozen local-model identity.
- Per-arm and whole-run computation reservations are bounded. Reserved tokens/calls are separated from actual measured usage; missing measurements are not imputed as favorable values.
- Reports preserve course/role controls. Auditors receive aggregate summaries; case-level exports are denied. The case roster in the aggregate manifest contains hashes rather than readable participant identifiers or expert marks.
- Research jobs do not create official marks, reviews, releases or calibrated operational authorization.

## Retained evidence

- `intervention_verifier_adversarial.json`: first three failures before correction.
- `intervention_verifier_adversarial_after.json`: all three rejected after correction.
- `intervention_verifier_label_origin_audit.json`: label/hash/origin failures before correction.
- `intervention_verifier_label_origin_after.json`: all three rejected after correction.

The final frozen release suite and populated report-format readback checks must run after integration is complete. Passing research fixtures do not establish better real grading accuracy, reduced faculty workload, or a patentable invention.
