# Reviewer study and signed evidence replay — v1.4

This chapter describes the implemented research GUI, database records and offline replay commands. Start with `STUDENT_IMPLEMENTATION_V14.md` for installation, account creation, database migration and normal assessment. These study judgments never update official marks, reviews, decisions or releases. Synthetic test success is not a VCET human-study result or live-model validation.

## 1. Files and prerequisites

| Component | Location |
|---|---|
| Study actions, access checks, metrics and reports | `certigrade/study.py` |
| Study and export-permission database tables | `certigrade/study_schema.sql` |
| Reviewer study GUI | `certigrade/static/study_ui.js` |
| Signed ZIP creation, verification and numeric replay | `certigrade/replay.py` |
| Automated tests | `tests/test_v14_study.py`, `tests/test_v14_replay.py` |

Install the project's pinned requirements in the active Python environment; Ed25519 signing uses the included `cryptography` dependency. Initialize a training database, or follow the documented backed-up migration to schema 5. Open the application and use **Reviewer study**. Study record creation uses authenticated application actions; do not populate the SQL tables manually.

The eight study-extension tables are `study_protocols`, `study_cases`, `study_participants`, `study_assignments`, `study_judgments`, `study_events`, `study_feedback` and `replay_export_permissions`. SQL foreign keys link them to existing courses, users, packages, responses and results. Cases, allocations, judgments, events and questionnaires are immutable histories. Corrections to the research design require a new protocol version.

## 2. Prepare roles and source cases

1. An administrator creates a course and normal staff accounts. The owner, independent moderator and analyst receive explicit membership of this course. Use separate individuals for independent approvals; multiple accounts belonging to one person do not establish independence.
2. Complete a normal approved question-package assessment, including two independent faculty reviews, adjudication and release. The owner creating a study can use released cases visible to that account. Each case needs a stored successful machine result and an approved question package.
3. Obtain the institution's actual protocol and data-use approval, including permitted participants, source cases, study purpose, retention, withdrawal arrangements and contact details. Enter its reference in the application. Typing an approval reference records the declaration; it does not obtain institutional approval.
4. Create **dedicated reviewer accounts for study participants with no membership in the source course**. The participant uses this account only for the study. Do not give the participant a second staff login that exposes the same reference cases. The application cannot prevent participants sharing credentials, discussing cases or remembering cases they previously marked.
5. Choose a multiple of three participants and a multiple of three distinct cases. This implementation accepts 3–300 cases and at most 300 invited accounts per invitation. Predeclare an adequate sample size and case selection; three synthetic participants demonstrate software operation only.

## 3. Create and approve the frozen protocol

As the course owner, select **Create research protocol**. Enter the course, title, unique version, approval reference and full consent notice. Replace the example values below with the approved design:

```json
{
  "display_mode": "evidence",
  "seed": 20260919,
  "machine_target": "analytic_mark",
  "serious_error_per_10": 2,
  "acceptance_tolerance_per_10": 0.25,
  "purpose": "Approved formative faculty-assistance experiment",
  "retention_until": "2027-06-30; follow institutional retention decision",
  "reference_annotation_reason": "Independent faculty coding of critical misconceptions"
}
```

`machine_target` is `analytic_mark` or `fuzzy_mark`. `display_mode` is `evidence` or `score_only`, fixed for the entire protocol. Score-only participants receive just the stored mark and target when their condition allows a reveal; evidence, uncertainty and provenance fields are withheld by the server. To compare interface modes, use separately approved protocols and predeclared disjoint case blocks or independent cohorts. Do not repeat previously seen cases across modes and interpret the resulting learning as an interface effect. The system counterbalances the three assistance conditions within a protocol; it does not automatically allocate participants between separate interface protocols.

Enter actual response IDs and explicit faculty annotations:

```json
[
  {"response_id": 101, "critical_reference": 0, "machine_critical_detected": 0},
  {"response_id": 102, "critical_reference": 1, "machine_critical_detected": 0},
  {"response_id": 103, "critical_reference": 1, "machine_critical_detected": 1}
]
```

The critical-reference field says whether the reference identifies a critical misconception; the machine field records whether this frozen machine output detected it. These are explicit research annotations, not automatically established facts. The protocol freezes the answer, rubric, faculty reference, stored model output and hashes. A separate course moderator selects **Inspect frozen protocol**, checks the source snapshots and annotations, then **Approve protocol**. Approved content cannot be edited.

The retention value is a recorded instruction, not an automatic deletion timer. Apply the institution's documented retention procedure to the application, backups and exported research data. Withdrawal blocks future study actions while preserving already recorded data under the displayed consent terms.

## 4. Consent, allocation and participant sequence

1. The owner selects **Invite participants** and supplies the dedicated reviewer user IDs. An account already belonging to the source course is rejected.
2. Each participant signs in, reads the displayed consent notice and explicitly accepts that protocol version. The server binds consent to its SHA-256 digest. Staff cannot submit consent for another account.
3. After all included participants have consented, the owner selects **Freeze randomized allocation**. The application freezes a seeded random order with Latin-square rotations. Each participant sees each case once. Every case and ordinal position covers all three conditions across each group of three participants. This is condition/position balance, not a claim of full Williams-design carryover balance.
4. Participants open the next task in order and select **Start timed task**. The server records start time; starting again does not reset it. The question, rubric and answer become available only after starting.
5. Complete the condition-specific sequence below. Enter every criterion mark, critical-error judgment, confidence from 1–5, intervention type and rationale. The total is computed by the server and each judgment is committed once.
6. After the allocated block, submit the ten-item reviewer questionnaire, optional open responses and raw-DC comprehension check. A participant may select **Withdraw** with a reason instead of continuing. The owner/moderator closes the protocol when the approved collection period ends.

| Condition | What the participant sees | Required sequence |
|---|---|---|
| `unaided` | Question, answer and rubric; no machine output, including after completion | Start → initial judgment → final judgment |
| `machine_first` | Allowed machine projection from task start | Start with machine → initial judgment → final judgment |
| `human_first` | Machine projection withheld until the initial judgment is committed | Start → initial judgment → reveal → final judgment |

The human-first initial judgment is the unaided pre-reveal measure. The machine-first initial judgment already follows exposure and must not be interpreted as an unaided baseline. The unaided final judgment permits a second inspection without a machine reveal.

The server checks participant identity, course isolation, consent, order and reveal state on every relevant action. Direct calls to the API cannot bypass the reveal sequence. An active study participant cannot be granted source-course membership through the normal member action until the protocol closes. Keep dedicated accounts isolated after closure if later studies need the same blinding protection.

The evidence interface displays the stored criterion information, raw fuzzy DC and available stored calibrated probability. Missing calibrated probability is shown as not validated; raw DC is never relabeled a probability. Evidence-inspection events are logged only when evidence is permitted. Start/reveal/judgment timestamps measure elapsed wall-clock time, including interruptions. The API also accepts focus/blur events for instrumented clients; the shipped UI does not infer verified active-attention time from them.

## 5. Export and interpret the study data

Open **Reports & exports**, select the authorized course and export CSV, XLSX, PDF or JSON. JSON preserves nested protocol snapshots and is the preferred complete archival research dataset. The six populated report families are:

| Report kind | Contents |
|---|---|
| `study_protocols` | Frozen protocol/configuration, source-case snapshots for authorized staff, participant invitation/consent/withdrawal records |
| `study_assignments` | Condition, position, case and participant IDs, initial/final/reference/machine marks, elapsed time and per-case metric components |
| `study_judgments` | Both immutable judgment stages, criterion marks, confidence, intervention and rationale |
| `study_events` | Server event order/times for approval, consent, allocation, start, reveal, judgments, permitted inspection, feedback and withdrawal |
| `study_feedback` | Individual ten-item responses, open comments and comprehension result |
| `study_metrics` | Per-condition counts, missingness, reviewer count, MAE per ten marks, critical misses, median time and machine-error acceptance denominators |

For machine-assisted conditions, a machine-error opportunity requires a completed final judgment and either a score error at least the predeclared threshold or a missed critical misconception. Error acceptance means the final mark matches an erroneous machine mark within the predeclared tolerance, or the final judgment retains its missed critical misconception. It is an operational descriptive proxy; it does not establish the participant's intent or a causal automation-bias effect. Unaided acceptance rates and zero-denominator rates are unavailable, not zero. Human-first shift is the initial distance from the machine mark minus the final distance; positive values indicate movement toward it.

The ten questionnaire items follow the proposal's custom reviewer instrument and are exported individually. They are not a validated aggregate trust scale, SUS score or NASA-TLX score. Conduct the predeclared paired or mixed-effects analysis with participant/case clustering using the exported data. This GUI does not claim inferential significance, non-inferiority or a completed institutional acceptance study. Do not treat incomplete blocks as completed cases. Auditors receive restricted snapshots/free text; participants cannot export staff study reports. Reports may be withheld if current source-case marking controls again hide machine results after an appeal.

## 6. Configure archive signing once

Run these commands from the project directory with the Python environment activated. Choose a protected directory outside the project, download folder and web-served files. The following Linux paths are examples:

```bash
python -m certigrade.replay keygen --private-key /secure/certigrade-export-private.pem --public-key /secure/certigrade-export-public.pem
export CERTIGRADE_EXPORT_SIGNING_KEY=/secure/certigrade-export-private.pem
python -m certigrade --db data/training.sqlite3 serve
```

PowerShell uses Windows paths and a process environment variable:

```powershell
python -m certigrade.replay keygen --private-key C:\VCET_Secrets\export-private.pem --public-key C:\VCET_Trust\export-public.pem
$env:CERTIGRADE_EXPORT_SIGNING_KEY = 'C:\VCET_Secrets\export-private.pem'
python -m certigrade --db data\training.sqlite3 serve
```

Key generation refuses to overwrite either path. On POSIX the private file is created with mode 0600; on Windows set the directory/file ACL to the authorized service and custodians using the institution's normal administration process. The signing key is unencrypted PEM for unattended server use: filesystem access is the protection. Never paste it into the GUI, commit it, email it with an archive, or include it in a student ZIP. Keep a protected backup. Separately distribute the public key and its printed SHA-256 fingerprint through the institution's trusted channel. A public key included inside an untrusted ZIP cannot establish who signed that ZIP.

## 7. Download a GUI evidence archive

1. For a content-free audit commitment, an authorized analyst/moderator/auditor uses **Reviewer study → Signed evidence archive**, chooses up to 20 response IDs, purpose and approval/custody reference, and leaves redaction enabled. The account must belong to every selected course. A moderator still in independent blinded marking cannot export that case. Auditors are always redacted.
2. For full content, the owner/analyst selects **Request export permission** for each approved package, names an authorized analyst/moderator recipient, records the specific purpose, source-redistribution and response-data permission evidence, and sets a future ISO timestamp with timezone.
3. A separate moderator who is neither requester nor recipient inspects and approves the grant. Source rights are required independently of this approval. Bound curriculum sources must match their immutable course/content commitments and be course-access sources; faculty-restricted sources are rejected. Legacy embedded evidence requires a recognized explicit license declaration. An unknown declaration permits only redacted export; create an approved licensed package version instead of editing an immutable one.
4. The named recipient supplies the authorized purpose/reference and clears redaction. The purpose must exactly match the approved grant. A current independently approved grant tied to the exact package digest is required. Expired/revoked grants cannot export. An included calibration reference currently hidden from a moderator also blocks full export.
5. Download the returned ZIP, record its SHA-256 and verify it offline. The GUI caps archives at 32 MiB uncompressed; split a large selection into separately documented exports. Compression does not make an oversized source set eligible. Full archives contain confidential plaintext data; the signature proves integrity under the trusted key, not encryption or academic correctness.

The declared institutional/open-license/permission basis is not automatic legal clearance to redistribute. The recorded independent rights grant covers the stated source and response-data purpose, including necessary reference/monitoring records in the package. Recheck consent and handling requirements before using exported data outside that purpose.

## 8. Authorized local-custodian export, verify and replay

The command-line export reads an existing database with a read-only transaction. It is for an authorized server custodian who already has filesystem access; it is not a replacement for GUI account authorization. Choose new output filenames:

```bash
python -m certigrade.replay export --db data/training.sqlite3 --response-ids 101,102,103 --private-key /secure/certigrade-export-private.pem --output evidence-101-103.zip --purpose "Approved reproducibility examination" --permission-reference "VCET-approved-custody-reference"
python -m certigrade.replay verify evidence-101-103.zip --trusted-public-key /secure/certigrade-export-public.pem
python -m certigrade.replay replay evidence-101-103.zip --trusted-public-key /secure/certigrade-export-public.pem
python -m certigrade.replay checkpoint evidence-101-103.zip --trusted-public-key /secure/certigrade-export-public.pem
```

Add `--redacted` to export commitments without answers or replay inputs. Verification checks the external public key, Ed25519 signature, complete signed member inventory, every SHA-256 and byte length. Duplicate/missing/extra members, unsafe paths, symbolic links, directories and encrypted members are rejected. The CLI/verifier bounds are 100 MiB compressed and expanded, and 2,000 members. Verification reads ZIP members in memory without extracting or executing them.

Full archives include exact approved package JSON; selected answers and all stored attempts; original/follow-up faculty history and evidence links; original answer files and transcription verification when available; referenced curriculum originals/chunks/approvals/gold checks; package calibration assets, reference labels/approvals, monitoring and policy histories; selected routing/check records; source code, pinned requirements, model/prompt/configuration metadata; and the database schema version. Relevant package reference and monitoring records may describe additional reference candidates; export permission must cover them. It excludes user passwords, session tables and the private signing key. Original model weights and external services are identified through stored metadata and remain external dependencies.

`replay` first verifies the archive, then uses the compatible locally installed engine to recompute deterministic marks from stored structured model/retrieval observations. It does not call a model or execute archived Python. Changed engine code or incomplete/error-only observations are reported as unavailable, not successful reproduction. The software must be reviewed and installed separately if an exact archived version is needed.

Frozen selective routes also replay calibrated probability, conformal interval, thresholds, boundary checks and deterministic audit sampling from the archived calibration asset, policy, result and historical timestamp. The route's frozen authorization/monitoring observations establish historical eligibility; replay does not infer today's operational permission or rerun past human approvals. Missing historical replay context makes that route unavailable. A policy that has expired today can still reproduce its valid historical route. Compare `matches`, `replayable`, per-attempt results and `routing_replay_complete`; signature success alone is not numeric agreement. A redacted archive cannot replay.

`checkpoint` returns the signed manifest hash, trusted-key fingerprint and whole-database audit-head commitment. This is a scoped export with a checkpoint; it does not contain or validate the entire cross-course audit chain. Retain the separately controlled original database/audit history for a full institutional audit. Full-model reproducibility requires an additional authorized experiment using the recorded model digest and environment; this utility makes no claim that an unavailable hosted model can be recreated. Commands return exit code 0 for success, 2 for invalid/unverifiable inputs, and replay returns 3 when reproduction is unavailable or does not match.

## 9. Run the dedicated checks

```bash
python -m unittest tests.test_v14_study tests.test_v14_replay -v
node --check certigrade/static/study_ui.js
```

The tests cover all three reveal conditions, score-only server redaction, consent and identity, order, counterbalance, immutable judgments, invalid numbers/IDs, course-membership isolation, unchanged official marks, questionnaires, missing denominators, all six populated reports in four formats, independent rights grants/revocation, archive tampering and trust-key failures, unsafe ZIP members and size bounds, no-model deterministic replay, and historical routing probability/interval/threshold/audit decisions. Execute the full project suite and the institution's documented GUI, live-model and deployment acceptance procedures before operational use.
