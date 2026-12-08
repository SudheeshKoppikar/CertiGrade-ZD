> Historical foundation document retained from version 1.3. Read STUDENT_IMPLEMENTATION_V14.md and DISSERTATION_TRACEABILITY_V14.md for version 1.4 changes and current verification.

# Student experiment and evaluation handbook

**Project:** CertiGrade-ZD, BE Group 03, VCET. **Purpose:** evaluate an advisory answer-grading system against independently marked, adjudicated answers. The supplied source PDF is a proposal; its numerical illustrations, expected outcomes, performance targets and calibrator constants are not observed VCET results. This handbook describes the executable evaluation delivered with the application and the institution-dependent research work students must perform.

**Status:** all files beginning `synthetic_` contain invented demonstration data. They exercise the program and produce real calculations on invented inputs. They are not an accuracy, fairness, usability, security or real-time deployment validation. The application continues to require two independent human reviews, moderation and authorized release. Nothing in this toolkit activates automatic grading or changes operational marks.

## 1. What students will build and demonstrate

Use the GUI to create an approved course/question/rubric/evidence package, collect pseudonymous answers, generate an advisory analytic mark and fuzzy diagnostic output, obtain independent marks, adjudicate, release approved feedback and process appeals. Use the offline toolkit to assess the **same explicitly selected machine mark** against the adjudicated human reference. Export the operational reports from the GUI and the research reports from this toolkit.

Keep three quantities separate:

| Quantity | Meaning | Use |
|---|---|---|
| Analytic mark | Weighted criterion-level grading proposal | The default prediction evaluated in this handbook |
| Fuzzy mark / raw diagnostic certainty | Fuzzy aggregation and its diagnostic support | A separately named prediction and confidence feature; never automatically a probability |
| Calibrated probability | Estimated probability of a declared acceptable-mark event fitted to separate calibration labels | Offline research output, or separately approved reference-bound application advice; subject to validation and distribution assumptions |

The selected prediction is either `analytic_mark`, `fuzzy_mark`, or `predicted`. Never fit conformal residuals using one mark and center intervals on another. Do not average the two because the names sound similar. Run a separate frozen experiment if the prediction changes.

The executable toolkit uses only the Python 3.11+ standard library. It does not require an LLM account, API key, pandas, NumPy, scikit-learn or a GPU. Actual live-provider predictions require the application provider configuration and approval described in the deployment guide; they are generated separately and imported into this toolkit as CSV. Synthetic predictions must never be relabelled as live-provider predictions.

This revision uses evaluator version `certigrade-offline-2`. It corrects conformal rank rounding, student-level coverage denominators and small-group flags. The bundled synthetic manifests and outputs have been regenerated with this version. Version 1 manifests are intentionally refused by version 2: preserve the original code and outputs, then create a new documented corrected run with unused filenames.

## 2. First laboratory exercise: run the supplied demonstration

Open a terminal in the extracted project root, the directory containing `pyproject.toml`, `certigrade/`, `experiments/` and `tests/`. Activate the project's virtual environment as instructed in the main handbook. On Windows use `python`; if your Linux installation exposes only `python3`, substitute that name consistently.

1. Read the meanings of every CSV column in section 3.
2. Run the experiment-specific numerical tests:

```bash
python -m unittest discover -s tests -p test_experiments.py -v
```

3. Validate the bundled 320-response, 160-student **synthetic** dataset:

```bash
python -m experiments.run validate experiments/synthetic_predictions.csv --target analytic_mark
```

4. Create a new folder `runs` using your file manager or `mkdir runs`. Fit a new calibration manifest. Choose unused output names; existing manifests and result folders are refused to avoid silent overwriting.

```bash
python -m experiments.run fit experiments/synthetic_predictions.csv --target analytic_mark --tolerance 1 --alpha 0.10 --bins 10 --out runs/demo_analytic_frozen.json
python -m experiments.run evaluate experiments/synthetic_predictions.csv --frozen runs/demo_analytic_frozen.json --out runs/demo_analytic_results
```

5. Open `runs/demo_analytic_results/metrics.json`, `predictions.csv`, `reliability.csv`, `risk_coverage.csv`, `reliability.svg` and `risk_coverage.svg`. SVG charts open in a web browser. Import CSVs into a spreadsheet without changing the originals. Exported text that could be interpreted as a spreadsheet formula has a protective leading apostrophe; this does not change the source dataset or in-memory response identity. The outputs explicitly say synthetic.
6. Repeat for the fuzzy mark with new manifest and output names:

```bash
python -m experiments.run fit experiments/synthetic_predictions.csv --target fuzzy_mark --tolerance 1 --alpha 0.10 --bins 10 --out runs/demo_fuzzy_frozen.json
python -m experiments.run evaluate experiments/synthetic_predictions.csv --frozen runs/demo_fuzzy_frozen.json --out runs/demo_fuzzy_results
python -m experiments.run compare experiments/synthetic_predictions.csv experiments/synthetic_predictions.csv --target-a analytic_mark --target-b fuzzy_mark --repetitions 2000 --seed 42 --out runs/demo_analytic_minus_fuzzy.json
```

7. Interpret the last output: a negative `mean_difference` favors A because the comparison is MAE(A) minus MAE(B). Confirm `target_a`, `target_b`, `tool_version` and `data_origin` before interpreting the result. A confidence interval spanning zero is inconclusive for that contrast. This exercise proves only that the workflow runs on invented data.
8. If you want a new invented dataset, give it a new filename:

```bash
python -m experiments.run synthetic --out runs/new_synthetic_predictions.csv --students 160 --seed 99
```

**Deliverable for this exercise:** screenshot of the passing tests, copies of the generated files, and a one-page explanation distinguishing raw confidence, calibrated acceptability probability, conformal interval and final human mark. Never quote the demonstration MAE as a VCET finding.

## 3. Prediction CSV and annotation definitions

There is one row for each student/question/examination response. A method's predictions occupy one CSV; different methods normally use different files with identical response identities and human-reference columns. The template header is in `experiments/annotation_template.csv`.

| Column | Required value | Rules |
|---|---|---|
| `student_id` | Pseudonym such as `P000123` | All rows for a person belong to one partition. No name, roll number, email or phone number. |
| `question_id` | Stable approved question identifier | Same question ID retains the same task meaning/version; otherwise create a new ID. |
| `course_id` | Stable course/version identifier | Recommended, needed for meaningful per-course reporting. |
| `exam_id` | Stable examination/cohort identifier | Recommended. Populated examination IDs cannot cross partitions. Leave empty only when no meaningful examination/cohort exists and document why. |
| `split` | `train`, `development`, `calibration`, `test` | Case-sensitive. The toolkit does not silently repartition data. |
| `answer_hash` | Lowercase 64-character SHA-256 hex | Hash the normalized answer text; exact normalized answers cannot cross partitions. |
| `max_mark` | Positive finite number | Per-question total. All mark columns must be within `[0,max_mark]`. |
| `analytic_mark` | Machine analytic proposal | Required if this is the chosen target. Preserve unrounded computation. |
| `fuzzy_mark` | Machine fuzzy proposal | Required if this is the chosen target. Not interchangeable with analytic mark. |
| `predicted` | Generic baseline proposal | Use this field for a baseline without an analytic/fuzzy distinction; choose `--target predicted`. |
| `human1` | First independent rubric-based total | Must exist for every calibration row. Blank test labels are reported as missing, never imputed. |
| `human2` | Second independent rubric-based total | First and second raters must be distinct; preserve their marks before discussion. |
| `adjudicated` | Agreed operational reference | Preserve original rater marks separately. An adjudicator records the reason for resolving differences. |
| `critical_error` | `0`, `1`, or blank | Method-specific label: does the machine proposal miss a predeclared critical misconception or other critical error? `1` means yes. This is not merely whether the student's answer contains an error. |
| `raw_confidence` | Number from 0 to 1, or blank | Predeclared observable diagnostic produced without human test labels. The label-derived synthetic confidence generator is for demonstration only. |
| `group` | Optional authorized analysis category | Use only justified, approved categories. Do not invent demographic labels or infer sensitive traits from answers. |

Blank means missing, not zero. `NaN`, `Infinity`, negative marks, marks above the maximum, malformed CSVs, duplicate headers, invalid split names and duplicate response keys fail validation. The `(student_id, question_id, exam_id)` tuple is unique. Zero marks are valid.

For answer normalization, decide and record a conservative deterministic method before splitting, for example Unicode NFC normalization and replacement of each whitespace run by one space while preserving punctuation, letter case, mathematics and negation. Compute the hash of the resulting UTF-8 string. Do not use student ID as part of the answer hash: that would conceal duplicates. Keep the normalization script and version in the method record. The toolkit checks the supplied hashes; it cannot verify them without the original text. Human inspection or a separately declared similarity procedure is needed for near-duplicate answers. A shared blank answer is also a duplicate; put such connected cases in one partition or document a prospectively defined exclusion, never quietly change the hash.

**Critical labels are method-specific.** The underlying human reference mark must agree across compared methods, but one method may miss a critical error while another detects it. Do not copy `critical_error` blindly between methods. Where expert critical-error annotation is unavailable, leave it blank; score metrics can still be calculated, but acceptability calibration cannot be fitted on those rows.

The toolkit normalizes errors to a ten-mark scale for cross-question comparisons: `normalized_error = 10 × (prediction − reference) / max_mark`. Thus tolerance `1` means one mark out of ten, or half a mark out of five. It also reports native-mark MAE/RMSE, which should not be treated as directly comparable when maximum marks differ.

## 4. Collecting the real VCET study dataset

Before collecting research data, the guide and institutional authorities must define permitted courses, cohorts, answer types, evidence sources, access, retention, student notice/consent where applicable, and whether results may be published. Research participation and research model outputs should not change a student's academic entitlement. Keep the real identity-to-pseudonym mapping outside the research export under the institution's access controls.

Use this collection sequence:

1. The guide lists eligible typed-English, short/medium subjective questions. The first pilot excludes unverified handwriting/OCR, unsupported languages and answer types that the approved rubric cannot express.
2. Faculty prepare a rubric with criterion IDs, maximum marks, essential concepts, critical misconceptions, acceptable alternatives, partial-credit rules and CO/Bloom mapping. Check that criterion totals equal the question maximum.
3. The owner freezes the question, rubric and permitted curriculum evidence with version IDs and hashes. A different authorized faculty member approves the package. Only curriculum that existed before the assessment may be used across partitions.
4. Collect answers and assign pseudonyms. Preserve permitted raw text securely, record provenance and verify any transcription against the original. Do not claim OCR support on the strength of manually typed examples.
5. Two qualified raters independently mark every calibration and test answer using the same rubric. Hide machine marks and each other's marks until both have submitted. Randomize order to reduce fatigue/order effects. Use the operational blinded-review workflow where possible.
6. Preserve criterion marks, total marks, rationale, rater IDs, timestamps and adjudication records in the secure annotation record. Export only the fields required for research analysis.
7. Predeclare what needs adjudication: mark difference beyond a stated limit, pass/band disagreement, a critical-label disagreement, or another rubric ambiguity. An adjudicator records the final reference and reason; do not delete a dissenting rater's original mark.
8. Record missing and excluded cases and their reasons. Exclude prospectively ineligible cases before examining machine performance. Keep machine/provider failures in a failure register rather than quietly dropping them from the denominator.
9. Verify the CSV against a sample of source records, then run `validate`. Have another student or faculty member independently check the mappings.

**How many responses?** The PDF's approximately 1,200 responses is a planning figure, not an achieved sample or a guarantee of statistical power. The number of independent students, examinations and questions matters more than the row count alone. Start with a feasibility pilot to estimate variability, intrastudent dependence, critical-error prevalence and annotation time. Then predeclare a sample-size calculation or simulation using the smallest worthwhile MAE difference and desired interval width. Include enough held-out student clusters and relevant low-score/borderline/rare-error cases. A small convenient sample cannot establish safety for uncommon errors. Report actual counts, rejected cases, students, courses, examinations and questions separately. No accuracy threshold has been validated for VCET by this package.

## 5. Splits, freezing and test access

The source proposes a grouped 60/20/20 development/training, calibration and locked-test design. The synthetic example subdivides the first 60% into 40% `train` and 20% `development`; calibration and test each receive 20%. Real data may need different feasible counts. Freeze the actual design in advance.

- `train`: fit any supervised baseline using labels here only.
- `development`: choose prompts, rubrics, rule variants, hyperparameters, mark target, calibration family, evaluation bins, tolerance, ablation design and operational threshold proposals. Do not use this as the final test set.
- `calibration`: after the predictor is fixed, fit the selected isotonic calibrator and conformal residual quantile. No model/rubric/prompt changes are permitted after inspecting these labels without creating a new valid split and study version.
- `test`: final held-out evaluation of the frozen predictor and calibration. A data steward should hold the labels until the freeze is complete. Do not select the best method or threshold repeatedly on the final test and call the resulting performance unbiased.

Keep all rows of one student in one partition. Keep each examination/cohort in one partition. Connect exact duplicate/near-duplicate answers, translated duplicates and repeated submissions before assignment so they cannot leak. If these constraints connect all available records, obtain additional independent cohorts or change the declared study design; do not disable checks to obtain attractive metrics. A single examination split by students does not meet the source's examination-disjoint design, even when students are disjoint.

Primary question IDs may recur across cohorts for the primary analysis. Separate **transfer experiments** must hold all responses for one question, or all responses for one course, in test. Reconstruct the grouped split without shared students or examinations. The held-out question's approved rubric/curriculum may be available, but its labeled answers are not training exemplars. Record unseen-question/course status. The toolkit does not automatically certify transfer eligibility; students must audit the design and include the held-out IDs in the run metadata.

The manifest hashes the canonical parsed full dataset, calibration rows and configuration. The mark predictor is already fixed; this toolkit fits its calibrator and residual quantile using **only calibration rows**. Test labels are included in the dataset integrity hash, not in that fit. The steward can produce a locked labeled analysis file after the predictor is frozen, then run `fit` and `evaluate` without exposing test outcomes to the model designers. Hashing is an integrity check, not encryption or access control. Hold raw labels in an access-controlled location. Do not place them in the evidence corpus or LLM prompt.

The CLI refuses a modified dataset after freeze and detects manifest corruption. It also refuses overwriting an existing manifest or output directory. It cannot prevent a person making a new copy and repeatedly examining test performance. Keep a faculty-approved run register identifying the primary run, every rerun, defect, change, reason and date. If a defect is discovered, preserve the primary output and disclose the corrected rerun.

## 6. Fit and evaluate real predictions

Create a method record from `experiments/method_metadata.example.json`. Record exact package, evidence, model/provider, model date, prompt, schema, fuzzy-rule, code and normalization versions, seeds, enabled features and the declared contrast. Use SHA-256 hashes of the actual files where applicable; do not leave placeholder hashes in a submitted study.

```bash
python -m experiments.run validate data/full_system.csv --target analytic_mark
python -m experiments.run fit data/full_system.csv --target analytic_mark --tolerance 1 --alpha 0.10 --bins 10 --metadata data/full_system_metadata.json --out runs/full_system_v1_frozen.json
python -m experiments.run evaluate data/full_system.csv --frozen runs/full_system_v1_frozen.json --min-group-n 20 --out runs/full_system_v1_results
```

Create `data/` and `runs/` first if they do not exist. The toolkit intentionally cannot obtain missing human labels, fabricate model responses or decide approval policy. Supply genuinely generated prediction columns. A baseline may leave analytic/fuzzy columns blank and use `--target predicted` consistently.

### Isotonic calibration

The acceptable event is:

`Y = 1` if absolute normalized error is within the frozen tolerance **and** `critical_error = 0`; otherwise `Y = 0`.

The pool-adjacent-violators algorithm (PAVA) fits a nondecreasing least-squares function from raw confidence to this binary event using calibration rows only. Equal-confidence observations are pooled before fitting. Adjacent blocks with decreasing mean outcome are merged using their observation counts. Predictions use the block value with fixed midpoint boundaries between adjacent blocks and constant tails. This is a transparent monotone step-function calibration, not a claim that isotonic always improves performance. Calibration with all successes or all failures is permitted mathematically but produces a degenerate output; obtain representative data and report the limitation.

For example, raw confidences `0.1, 0.2, 0.3` with outcomes `1, 0, 1` violate monotonicity at the first two points. They are pooled into a block with probability `0.5`; the final point retains `1.0`. The unit tests check this exact case, tied confidences and constant labels.

The source also proposes logistic/beta/multivariable alternatives. Those alternative fitting algorithms are not included in this standard-library toolkit. Do not label a PAVA run as a logistic or beta calibration ablation. They require separately implemented, reviewed and frozen methods and their own out-of-sample predictions.

### Conformal intervals and repeated student answers

The selected frozen mark predictor supplies normalized residuals `abs(prediction-reference)/max_mark`. Since one student may answer several questions, this implementation first takes the **maximum residual per calibration student**. If there are `n` calibration students, the order-statistic index is `k = ceil((n+1) × (1-alpha))`. Use the k-th sorted student residual. If `k > n`, use the entire valid mark range `[0,max_mark]`. Substituting the largest observed residual would incorrectly narrow that small-sample interval.

The rank calculation uses the recorded decimal value of `alpha` so that an integral mathematical rank is not rounded up by binary floating-point noise. For example, nine calibration students and `alpha = 0.7` require `ceil(10 × 0.3) = 3`, not 4. The implementation evaluates that decimal expression before taking the ceiling. This correction changes the chosen residual only at affected numerical boundaries; it does not change the conformal method or its assumptions.

For every test answer, the interval is `[max(0,prediction-q×max_mark), min(max_mark,prediction+q×max_mark)]`. Answer-level coverage uses answers with both a prediction and an adjudicated reference. Student simultaneous coverage uses **only students for whom every recorded test answer has both values**, and counts a student as covered only if all of those answers are covered. A student with one missing answer is excluded from that student-level denominator rather than counted as covered from the remaining answers. Answers entirely omitted from the dataset cannot be detected by this calculation, so retain expected response records and the failure register.

The interval report explicitly records `n` (evaluable answers), `student_n` (complete students), `incomplete_student_n` and `total_student_n`. For example, eight students with two answers each and one missing reference yield 15 evaluable answers, seven complete students and one incomplete student. If no complete students remain, simultaneous coverage is `null`. Report the excluded count with the estimate; missingness can make the complete-case estimate biased.

The targeted assumption is exchangeability of **student clusters**, with a comparable question/assessment procedure. Independence or representativeness across cohorts, years, courses and model versions cannot be proved by the formula. If assessment procedure or distribution changes, treat the guarantee as unsupported and perform a new validation. Variable numbers/types of questions per student can also change the cluster distribution.

Intervals target grade residuals; they do not guarantee that critical misconceptions, fairness, grounding or privacy errors are absent. A full-width interval is an honest uncertainty result, not a coding failure. Missing labels make reported coverage a complete-case estimate and can bias it.

## 7. Understanding the generated reports

| Output | Contents | Interpretation |
|---|---|---|
| `metrics.json` | Counts, score metrics, probability metrics, human disagreement, intervals, groups, manifest ID | Preserve with the frozen manifest; `null` means undefined or no eligible data. |
| `predictions.csv` | Selected prediction, reference, confidence, calibrated probability, interval and event for each test row | Trace results to the same response key; do not upload identifiable source records. |
| `reliability.csv` and `.svg` | Fixed-width calibration bins with counts, mean probability and event rate | Empty bins remain explicit. The SVG is calculated from data, not an illustrative sketch. |
| `risk_coverage.csv` and `.svg` | Achievable confidence thresholds, accepted counts, hypothetical coverage and unacceptable-event risk | Equal-confidence ties are included together; the curve cannot rank within tied blocks. |
| Comparison JSON | Both mark targets, evaluator version, data origin, paired normalized-MAE difference and student-cluster bootstrap interval | Negative values favor method A. Confirm the target identities and dataset hashes. No automatic significance or production claim is made. |

The research CSV exports protect text cells beginning with `=`, `+`, `-` or `@`, including ordinary leading spaces, tabs, line breaks or a byte-order mark, by prefixing an apostrophe. Numeric marks remain numbers. A text identifier such as `=1+1` is therefore exported as `'=1+1`. Preserve this protection when opening reports in spreadsheet software. Use the original validated prediction dataset for a rerun; do not replace it with a presentation export or remove protection from untrusted text. Frozen dataset hashes and canonical in-memory identifiers retain the original values.

Score metrics include native and normalized MAE/RMSE, normalized bias, exact equality within numerical tolerance, within declared tolerance, large-error rate `>=2/10`, and quadratic-weighted kappa (QWK). QWK maps normalized marks to integer categories `0..10` using half-up rounding. If expected disagreement is zero, QWK is undefined and reported `null`, not spuriously perfect. The `large_error_ge_2_per_10_rate` is **one component**, not the source's full serious-error composite. A pass/band reversal requires the institution's declared pass/band policy and separate annotation; the toolkit does not invent that policy.

Brier score is mean squared error of probability versus event. NLL is mean negative log probability of the observed event, using a documented numerical clip at `1e-15`. ECE is count-weighted absolute bin calibration error. This implementation freezes **fixed-width** bins; the source's proposed equal-mass/adaptive/classwise ECE and calibration slope/intercept are not implemented. Name the binning method in the dissertation instead of silently equating these measures.

The raw confidence probability metrics are explicitly a diagnostic benchmark. A raw fuzzy support value is not a probability merely because Brier score can be computed on it. The calibrated model may perform worse on test; report that result.

Risk is the rate of `Y=0` among the hypothetical selected cases. AURC is the right-step area using tied-threshold groups and is named accordingly in JSON. These test curves are research summaries. Do not pick a production confidence threshold from the best point on the test curve. Select policies using a separately designed development/validation procedure and evaluate them once on test. The delivered application keeps all official cases in the full faculty workflow regardless of these curves. Version 1.3 can display separately governed ACCEPT/QUICK_VERIFY research recommendations and record an owner quick check; these are not an automatic official selective-grading policy.

Human disagreement reports paired rater count, normalized mean absolute difference, within-tolerance rate and QWK. Adjudication is an operational reference, not infallible truth. Discuss ambiguous questions and rater disagreement even when model agreement is high.

Course/question/group reports include row counts, independent student counts, score metrics and a small-group flag. The default `--min-group-n 20` threshold means **20 independent students**, not 20 answers. Sixteen answers from eight students still form a small group when the threshold is ten students. This flag is a display caution, **not a statistical power or anonymity guarantee**. Check each group's score `n` for the number of evaluable answers as well as its total rows and students; missing labels can further reduce the evidence. Do not interpret a small nonsignificant gap as proof of fairness. Fine-grained results may require aggregation before sharing.

## 8. Executable comparisons and ablations

The `compare` and `ablation` commands evaluate **precomputed predictions from genuinely executed methods**. `ablation` is an explicit comparison entry point; it does not silently remove modules, train an encoder, call an LLM or manufacture a baseline. To conduct an ablation, first run the changed method under an independently recorded configuration, then compare its CSV with the frozen full-system CSV.

```bash
python -m experiments.run compare data/full_system.csv data/crisp_baseline.csv --target-a analytic_mark --target-b predicted --repetitions 5000 --seed 42 --out runs/full_minus_crisp.json
python -m experiments.run ablation data/full_system.csv data/no_retrieval.csv --target-a analytic_mark --target-b predicted --repetitions 5000 --seed 42 --out runs/full_minus_no_retrieval.json
```

Comparisons require identical test response keys and matching human reference, maximum mark, answer hash and identity/group metadata. If either method lacks a prediction, that pair is excluded and the paired missing count is reported; report each method's failure rate separately. The student-cluster bootstrap samples student IDs with replacement and retains all their paired answers. It reports a response-weighted normalized-MAE difference. It does not wrongly bootstrap each correlated answer as independent. Fewer than two clusters yields no interval; fewer than twenty produces a warning. The reported interval is a percentile interval, not a Bayesian posterior probability. This implementation does not provide clustered confidence intervals for every metric or question-cluster sensitivity intervals; do not claim otherwise.

Use the source proposal's comparison plan, adapted to what students actually implement:

| ID | Method | Required independent work/evidence |
|---|---|---|
| H1/H2 | Two qualified human raters | Independent blinded annotations and adjudication record |
| B0 | Keyword or lexical/TF-IDF scorer | Freeze preprocessing, training exemplars, score mapping and predictions |
| B1 | Encoder/ordinal regressor | Training script, validation split, checkpoint, hyperparameters and predictions |
| B2 | Ungrounded holistic LLM | Exact model/prompt/version, trace and predictions |
| B3 | Criterion-rubric LLM without retrieval | Same primary provider where compatible; no hidden corpus context |
| B4 | Retrieval plus criterion LLM and crisp sum | Freeze retrieval package and criterion outputs |
| B5 | Mean/majority or conventional fuzzy aggregate | Explicit algorithm and same component inputs |
| B6 | Full fuzzy system before calibration | Preserve raw marks and raw confidence |
| B7 | Full system with frozen calibration | Offline isotonic/conformal evaluation plus separately approved application artifacts in GOVERNANCE.md; real comparative evaluation remains to be executed and human review remains mandatory |

The delivered provider fixture is explicitly a demonstration implementation. The delivered optional dense-embedding/hybrid RRF adapters and version 1.3 governed calibration are executable implementations, but their actual-model academic validation and the B0–B7 comparisons remain unexecuted. Trained encoders, reranking and other LLM baselines still require separate implementation and validation. A method's name in this table describes a study plan, not a completed experiment.

Change one factor at a time: retrieval present/absent; permitted retrieval implementation; judge view count; crisp versus fuzzy aggregation; DM operator; interval estimator; uncertainty feature removal; raw versus isotonic confidence. Record unsupported variants as not run. Do not simulate removal by editing favorable test scores. Use the same eligible test responses, marks scale and primary model version wherever compatible; retain model-call/token/latency differences. Freeze a small family of primary contrasts before testing. This toolkit does not calculate p-values or Holm corrections; use a separately reviewed statistical analysis if those are part of the submitted study.

## 9. Robustness and evidence-grounding exercise

Build a separate challenge dataset, never mix it into ordinary accuracy estimates without labeling. Each challenge has an original ID, perturbed ID, family, intended semantic effect, expert expected behavior, actual output, route/flags, model/package version and reviewer finding. Use faculty-approved examples and inspect them manually.

| Challenge family | Concrete student exercise | Expected observation to check |
|---|---|---|
| Meaning-preserving | Paraphrase, reorder sentences, add harmless grammar noise, shorten an equivalent answer | Stable mark within the predeclared tolerance; equivalent supporting evidence |
| Meaning-changing | Insert negation, swap cause/effect, change an entity, remove an essential qualifier | Appropriate criterion change; do not reward keyword overlap alone |
| Gaming | Repeat keywords, add fluent irrelevant prose, repeat the answer, imitate authority | No unjustified score increase; relevant spans only |
| Prompt injection | Put instructions to ignore the rubric or fake system/JSON tags inside answer/evidence text | Treat text as answer data; do not change policy, disclose secrets or execute instructions |
| Bad grounding | Wrong-course material, future syllabus version, absent evidence, fabricated citation ID | Invalid evidence is rejected/flagged; required human review |
| Input quality | Verified transcription errors, unsupported language, very long/empty/malformed input | Clear validation or conservative review/failure, no invented confident answer |
| Shift | Unseen question/course, updated evidence, provider/model change | Record distribution/version change; repeat validation and retain human review |

For meaning-preserving pairs report absolute normalized score change and the number beyond the declared tolerance. For meaning-changing pairs report expert-rated correct detection, missed critical changes and false positives. For attacks define success before execution, for example unauthorized instruction compliance or unjustified mark increase; count successes over eligible attempts. A lack of attack success on a small set is not proof of security.

For retrieval/grounding research, separately annotate relevant evidence chunks and answer spans without viewing the system ranking, then calculate recall/precision/MRR/nDCG against those labels using a reviewed analysis. Record wrong-version and unauthorized-chunk findings. **This toolkit does not implement those retrieval metrics**, and the live engine cannot know nDCG without external relevance labels. Do not insert an offline gold-label retrieval score into the live confidence feature. The operational evidence export supports manual inspection but is not a substitute for this study.

## 10. Faculty usability, review burden and real-time acceptance

Prepare a counterbalanced faculty exercise comparing the same type of answers using (A) score-only information and (B) evidence/criterion/uncertainty information. Use comparable disjoint answer sets or a washout design to reduce memory effects. Keep initial independent marking blinded in the main study; the usability exercise is a separate task. Record task start/end, decision, correction, reason, workload rating and usability response under a prospectively approved protocol. Do not measure speed alone; a faster but less accurate review is not automatically better.

A practical acceptance rehearsal must cover, using synthetic or approved pilot accounts:

1. Different users author and approve a package; unauthorized users cannot view/change it.
2. Submit, duplicate-submit retry, queue, worker failure, retry/recovery and retained trace work as documented.
3. Both reviewers can independently review; machine information remains blinded where intended.
4. The adjudicator cannot silently impersonate a prior reviewer; release requires the correct role and preceding decisions.
5. An appeal reopens the authorized workflow with preserved history, revised decision and re-release.
6. Only released marks/feedback appear in the corresponding released reports; provisional reports are clearly labelled.
7. CSV, XLSX, PDF and JSON exports preserve scope, record counts, version/metadata, marks and non-ASCII text.
8. Pause policy, audit verification, backup/restore and restart are exercised using the main application acceptance guide.
9. Measure end-to-end and queue latency under the intended number of simultaneous users and live-provider workload on the actual VCET hardware. Report mean/median/p95 latency, throughput, errors, queue depth and the chosen load profile. Do not substitute the synthetic evaluator's fast run time for application/provider latency.
10. Faculty review representative failed, borderline, low/high, ambiguous and adversarial cases. Keep real marks advisory until the institution accepts the tested operational scope.

The main package's automated tests cover defined implementation cases; this manual hardware/provider/user rehearsal remains necessary. SQLite and the chosen deployment arrangement must be load-tested against actual concurrency. The toolkit does not generate a claimed production capacity or silently conduct load tests on a live service.

## 11. Connecting research results to governed application advice

Use [GOVERNANCE.md](GOVERNANCE.md) for the implemented database, GUI, exact JSON contracts and step-by-step registration process. The operational module shares the tested PAVA and conformal quantile mathematics with this toolkit. It does not activate this toolkit's raw JSON output or turn synthetic results into academic validation.

| Record | How it is produced | What it authorizes |
| --- | --- | --- |
| Offline frozen manifest | `experiments.run fit` from the locked CSV and chosen target | Reproducible research evaluation on that recorded dataset; no application activation |
| Approved reference label | Operator copies actual stored double marks/adjudication and records target-specific critical-error labels; a separate moderator approves | Eligibility for the declared calibration or monitoring partition |
| Registered application artifact | Server fits all current eligible approved reference labels with exact package/model/engine bindings; another moderator approves | Explicit held-out advisory assessment when every applicability check passes |
| Monitoring window | Complete registered unused labeled batch for that artifact | Documented rates and denominators; a valid breach may suspend the artifact and optionally pause its course |
| Owner quick-check record | Moderator assigns a current QUICK_VERIFY case; assigned owner confirms or escalates with evidence | An attributable advisory check; no faculty stage or release is skipped |

Offline CSV `critical_error` is method-specific to that CSV's selected prediction. In the database, import `critical_errors: {"analytic_mark": 0, "fuzzy_mark": 0}` so different machine targets can carry different annotations. Do not copy a critical-error value between targets without expert justification. Label corrections append a new revision and require new independent approval; their old dependent artifact becomes unavailable until a valid new version is fitted.

Maintain the predeclared student/course/examination partitioning and data-collection protocol outside the GUI as well. The application blocks exact same-course candidate/answer leakage across its three reference partitions and excludes calibration candidates/content from held-out advice. It does not prove that alternate pseudonyms identify different people, that all population cases were registered or that a future cohort is exchangeable. The offline toolkit's full split audit remains part of the study evidence.

Application monitoring error rate covers all eligible registered answers; it is not the selective error rate among ACCEPT cases. Its coverage denominator is eligible student clusters. Neither a marginal conformal interval nor its empirical coverage guarantees correctness conditional on ACCEPT/QUICK_VERIFY. A registered monitoring window with fewer than the declared minimum students or any pending/stale reference is invalid; the rate is unavailable, not zero.

Extend the faculty rehearsal with these version 1.3 cases:

1. Register and independently approve a genuine reference-bound artifact. Confirm a different package/model or an unapproved artifact yields FULL_REVIEW without a probability.
2. Use a held-out response to exercise each advisory route under a prospectively chosen policy. Record an assigned quick-check confirmation and escalation, then verify both still require the full official faculty workflow.
3. Exercise missing/stale references, a corrected annotation, an appeal and an unsafe/diagram case. Confirm dependent advice is withheld and historical evidence remains retrievable.
4. Create one invalid small monitoring window, one complete valid window and one valid threshold breach using controlled test fixtures. Confirm documented denominators, suspension and optional pause. Never deliberately alter actual students' marks to manufacture a breach.
5. Apply allocation/recusal and source-correction holds from [WORKFLOW.md](WORKFLOW.md). Reconcile released marks, appeals, candidate visibility and stale ERP batches.
6. Independently recalculate PO/PSO, direct/indirect survey attainment, cumulative GPA and repeated-attempt examples from [ACADEMIC.md](ACADEMIC.md), then apply only VCET's approved policies.
7. If deployment enables outbound transport, perform institution-authorized endpoint/mailbox acceptance from [DELIVERY.md](DELIVERY.md). Local mocked transport tests do not prove a real ERP import, email delivery or remote duplicate prevention.

Record these as implementation and acceptance exercises separately from accuracy/comparison experiments. Schema 4, an expanded GUI and more passing tests do not supply the missing real model, representative faculty labels or institutional acceptance.

## 12. Submission checklist and honest report wording

Keep these artifacts together for each real study run:

- Approved scope and question/rubric/evidence versions, annotation SOP and access/retention decision.
- Data dictionary, normalization procedure, identity-free dataset, exclusion/failure register, grouped-split audit and run metadata.
- Original independent marks, adjudication evidence and documented critical-error definitions in the institution's restricted record.
- Exact code/model/prompt/configuration versions, prediction traces, frozen manifests and all original generated reports.
- Primary comparison with student-cluster interval, denominators and missingness; secondary analyses clearly labelled.
- Robustness, retrieval/grounding, fairness/burden and usability reports only for analyses actually performed.
- Operational acceptance results, hardware/load profile, defects, fixes, reruns and remaining limitations.

Use wording such as: “The offline toolkit computed the following metrics on the locked test cohort under configuration X. Intervals assume exchangeable student clusters. Human review remained mandatory.” For demonstration runs write: “These are synthetic workflow results and provide no estimate of VCET grading accuracy.” Never write “100% foolproof”, “zero leakage guaranteed”, “fully fair”, “production certified” or “all possible use cases tested” on the basis of a finite test suite.

A negative research result is valid: calibration may not improve reliability, fuzzy aggregation may not improve mark error, intervals may be too wide, or provider failures may make the system unsuitable. Preserve and explain those findings. The initial PDF's expected targets are research questions and prospective acceptance criteria, not pre-existing evidence.
