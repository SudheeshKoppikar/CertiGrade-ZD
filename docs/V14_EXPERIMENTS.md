# Executable research workflows, version 1.4.2

This extension generates predictions from raw answers, trains a real ordinal encoder, runs actual package ablations and evaluates a locked test partition. It does not write academic marks, approve a deployment or establish that a model is accurate on VCET answers. Synthetic results are prominently labelled `SYNTHETIC_DEMONSTRATION`. Real-model and institutional evidence must be collected separately.

## Installation and first complete run

Use Python 3.12 and the normal application environment, then install the separately pinned numerical dependencies:

```sh
python -m pip install -r experiments/requirements-research.txt
python -m unittest tests.test_v14_experiments -v
python -m experiments.workflow demo --out artifacts/my-synthetic-experiment --n 40
```

The output directory must not already exist. It contains `dataset.json`, `config.json` and `results.json`. The demonstration has 40 artificial cases, ten in each of four distinct fixture partitions, executes all eight methods and produces 320 prediction records. B1 really trains its weights. The B2/B3 judge and B4–B7 engine providers are deterministic lexical fixtures in this demonstration; they are not live language-model experiments. No artificial duration or price is inserted: wall-clock duration is measured and missing token/cost information stays null.

The Python API used by the research GUI/worker is:

```python
from experiments.workflow import run_workflow
output = run_workflow(rows, config)
# output keys: predictions, metrics, manifest, artifacts
```

`predictions` retains failed and abstained cases. `metrics` contains method reports and paired contrasts; `manifest` hashes the dataset/configuration and records the leakage audit/origin. `artifacts` holds trained weights and frozen calibration assets. These functions do not open or modify the application database. The application research extension handles independent dataset approval, persisted jobs and course/role authorization before calling this API.

## Paired intervention audit added in 1.4.2

The distinct paired-audit workflow executes the shared B6/B7 **pre-calibration** scorer under fixed and cause-aware computation. It does not fit B7 probability calibration or conformal intervals, and it does not treat a final-result calibrator as an online stopping rule. Its public API is `experiments.interventions_v142.run_intervention_audit(rows, config)`, returning the same four top-level sections as the ordinary research workflow. `verify_intervention_artifact(result)` checks retained case/reference/source bindings and outcome projections without invoking a model.

Use the supplied complete artificial example rather than filling schema placeholders:

```console
python -m experiments.interventions_v142 run --dataset examples/intervention_dataset_v142.json --config examples/intervention_config_v142.json --output artifacts/intervention_teaching_run.json
python -m experiments.interventions_v142 verify artifacts/intervention_teaching_run.json
```

The CLI refuses an existing output file. The example contains 16 artificial records, four per independent partition, and invented values in the reference-mark fields. All six selected interventions produce **24 pairs / 48 arm records**. The four default GUI interventions produce **16 pairs / 32 arm records**. These are deterministic case counts, not authentic educational results. Read `examples/INTERVENTION_EXAMPLE_V142.md` for the complete GUI procedure and interpretation.

The offline configuration embeds `packages` and uses `provider: "synthetic"` or `"ollama"`. The application GUI instead queues `experiment_kind: "paired_intervention"`, `mode: "synthetic"` or `"local"`, `methods: ["B7"]`, `intervention_audit` options, and database-approved `package_ids`. Do not paste the standalone embedded-package config into the GUI's package-ID mapping. The `B7` selector identifies the shared engine family here; the paired protocol's manifest explicitly states that calibration/conformal treatment is omitted. Inapplicable ablations, method overrides, calibration and bootstrap options are rejected for this run type.

| Registered intervention | Actual change and research boundary |
|---|---|
| `none` | Baseline source snapshot; no target-deficiency repair endpoint is invented. |
| `restricted_top_k` | Restrict initial retrieval to one source; the cause-aware arm can expand only the same authorized frozen corpus. Lexical coverage is an observable diagnostic, not semantic correctness. |
| `no_authorized_evidence` | Remove evidence and its dangling anchors in the isolated copy; expected result is source-guard abstention, not fabricated replacement evidence. |
| `future_dated_sources` | Move copied source effective dates after the examination; retain original bytes/provenance separately and test the effective-date gate. |
| `fixture_view_disagreement` | Inject explicitly named synthetic view distributions to exercise bounded extra-view logic; prohibited with live models. |
| `fixture_verifier_unknown` | Inject separately identified synthetic unknown/entailed verifier fixtures to exercise fallback logic; prohibited with live models and not semantic-validation evidence. |

Both arms use the same answer, transformed sources, seed, three initial registered views and equal per-arm budgets; only the cause-aware enable flag differs. Arm order is shuffled reproducibly. Four nonempty partitions pass the existing leakage audit, and only test responses are evaluated. Test labels never control a request. A protocol exceeding `max_cases` or the predeclared whole-run worst-case call/output-token cap is rejected before any arm runs; no partial population is silently reported.

Every pair retains raw engine observations, source-change ledger, flags/actions, marks, stop reasons, measured latency, reserved inference calls/output tokens and available provider token telemetry. Missing actual usage remains null. Diagnostic resolution is reported only where the fixed-arm deficiency and cause-aware final status are observable. Extra reserved calls without resolution have an explicit diagnostic denominator; they are not an economic-waste or matched-risk claim. Confirmed source blocking requires the missing-authorized-retrieval flag and retrieval trace; provider failure alone is recorded as abstention. Descriptive held-out error requires both expert marks, adjudication and both scored arms, with excluded/unscored cases retained. The supplied artificial reference fields cannot substantiate grading accuracy.

The approved GUI run is stored in existing research dataset/run/attempt tables; no database migration is needed. `intervention_pairs` and `intervention_summary` are available in CSV, XLSX, PDF and JSON, alongside the general research reports. Participant-level pairs are restricted to authorized owner/moderator/analyst roles in the relevant course; auditors receive aggregates. Package approval and actor authority are checked again before result commit. Neither the CLI nor application workflow authorizes official mark release.

For real-model research, freeze an approved protocol before examining test outcomes, use genuine independent faculty labels and exact installed local model digests, and select only non-fixture interventions. Retain all failures and their denominators. Validating this instrument is distinct from demonstrating a novel scientific effect, a calibrated sequential guarantee or readiness for institutional deployment.

## Dataset and independence requirements

Supply UTF-8 JSON arrays or JSONL. Every row requires `student_id`, `question_id`, `course_id`, `exam_id`, raw `answer`, positive `max_mark`, and a `split` in `train`, `development`, `calibration`, `test`. Optional reference fields `human1`, `human2`, `adjudicated` are finite marks in range. Calibration needs all three marks and complete method-specific expert critical annotations. `critical_errors` maps each evaluated method (`B0`–`B7`) to integer 0/1 or null. A prediction-changing ablation requires its own expert key, for example `B6@point`; a generic `B6` label is never substituted. Calibration/routing-only comparisons can reuse the unchanged predictor's label. Raw imports cannot supply runner-owned marks, probabilities, diagnostic features or engine traces. Do not reuse one method's critical-error assessment as every method's ground truth. `group` is an optional explicitly approved audit label; no protected characteristic is inferred from text.

Example of one row (values are illustrative, not observed):

```json
{"student_id":"P014","question_id":"Q1","course_id":"C1","exam_id":"EXAM_A",
 "answer":"A stack uses last in first out ordering.","max_mark":10,"split":"calibration",
 "human1":3,"human2":3,"adjudicated":3,"critical_errors":{"B0":0,"B1":0,"B2":null,"B3":null,"B4":null,"B5":null,"B6":null,"B7":null}}
```

Raw hashes are recomputed using Unicode NFC plus collapsed whitespace; case/punctuation remain significant. A supplied mismatching hash is rejected. Student, examination and exact-answer groups are unioned with near-duplicate word-bigram Jaccard groups. Near-duplicate matching is a disclosed lexical heuristic, not proof that paraphrases cannot leak. The built-in exact pairwise audit supports up to 2,500 records; a larger dataset must use an independently reviewed scalable duplicate audit, rather than silently skip this step.

```sh
python -m experiments.workflow split unpartitioned.json --out split.json --seed 42
python -m experiments.workflow audit split.json --out audit.json
python -m experiments.workflow split unpartitioned.json --holdout-question Q7 --out leave-question.json
python -m experiments.workflow split unpartitioned.json --holdout-course C3 --out leave-course.json
```

The default four fractions are 40/20/20/20: train plus development combine to the dissertation's 60%, with 20% calibration and 20% test. The Python `grouped_split` API accepts other positive, predeclared fractions. Actual achieved counts are reported because connected groups cannot be cut. Leave-question/course-out moves the entire connected component of each held-out answer to test; related non-target answers carry `transfer_target=false`. If every student/examination touches the held-out question, a usable independent training partition may be impossible: the splitter refuses the design. Obtain independent cohorts rather than removing the guard. Report transfer-target results separately from contextual test answers.

## Real prediction run and configuration

Create a configuration with explicit policy, immutable packages and the exact installed model digest. The following policy numbers are examples that must be replaced or explicitly approved for the experiment; they are not assumed VCET regulations. Package dictionaries are the same validated package format used by the engine, keyed by dataset question ID.

```json
{
 "methods":["B0","B1","B2","B3","B4","B5","B6","B7"],
 "provider":"ollama",
 "provider_config":{"model":"YOUR_INSTALLED_MODEL","expected_digest":"REPLACE_WITH_64_LOWERCASE_HEX_SHA256","base_url":"http://127.0.0.1:11434","timeout":30},
 "packages":{"Q1":{"question":"YOUR_APPROVED_QUESTION","max_mark":10,"criteria":[],"evidence":[]}},
 "seed":42,"bootstrap":1000,"min_group_n":20,
 "policy":{"pass_percent":40,"grade_thresholds":[40,60,80],"tolerance":1},
 "calibration":{"method":"isotonic","features":["raw_confidence"],"alpha":0.1},
 "routing":{"mode":"cause_aware","accept":0.85,"quick":0.70},
 "method_options":{"B1":{"epochs":300,"dimension":24,"learning_rate":0.15},"B5":{"aggregation":"mean"}}
}
```

The empty criteria/evidence arrays above are schema placeholders and intentionally will not execute. Paste a complete, approved package export such as the structure in `examples/assessment_package.json`, replace its synthetic question/content and verify maxima/provenance. Never call an incomplete configuration a completed experiment.

```sh
python -m experiments.workflow run split.json --config approved-config.json --out artifacts/live-results.json
```

Only loopback Ollama is supported by this adapter. It verifies the exact model digest before and after inference, rejects incomplete or mismatched completions and validates structured output. No student identity, reference mark, split, subgroup, adjudication text or other student's answer is sent in a B2/B3 prompt. Engine methods use their approved question/rubric/source packet and the current response. Dense retrieval, local reranking and semantic verification require their own correctly pinned configured assets. A missing asset produces an explicit failed/abstained record, never a substituted synthetic prediction.

## What B0–B7 actually execute

| ID | Executed method and qualification |
|---|---|
| B0 | Fit TF-IDF vocabulary/IDF on training text; cosine nearest training exemplars predict normalized reference marks. Same-question exemplars are preferred; a held-out question uses the declared shared training pool. Zero overlap uses training mean with zero lexical similarity. |
| B1 | Choose `encoder=learned` (default CPU TF-IDF/tanh encoder trained from scratch) or `encoder=local_transformer` (actual optional fine-tuning of a registry-pinned pretrained transformer plus cumulative ordinal head). Both optimize training marks only and yield 11 ordered class probabilities. The CPU alternative does not establish the strength of a pretrained semantic baseline; the optional pretrained implementation still needs real-asset execution/validation. |
| B2 | Pinned holistic LLM prompt; no rubric decomposition/retrieval packet. Optional self-reported confidence remains raw. |
| B3 | Pinned criterion LLM prompt; five-level probability vectors and weighted crisp sum; no retrieval packet. |
| B4 | Actual criterion RAG engine with one registered view by default and analytic weighted sum. |
| B5 | Actual repeated RAG views; explicit mean, lower-modal-tie majority, conventional Mamdani or zero-order Sugeno. Conventional variants fuzzify crisp dimension means without CNFN matching using the shared frozen rule hierarchy. Mamdani uses max/min clipped triangular consequents and a frozen 1,001-point centroid; Sugeno uses singleton consequents 0/.25/.5/.75/1. |
| B6 | Actual registered views, CNFN/DM and fuzzy hierarchy from the engine, before external probability mapping. |
| B7 | Same predicted mark as B6 plus independent frozen acceptable-event calibration, conformal intervals and research-only routing simulation. These outputs cannot release marks. |

B0/B1 fit only training rows. Train-row predictions are retained for debugging, and never included in final held-out metrics. All numerical scoring outcomes use a normalized 0–10 reporting scale; native maxima are retained. Run manifests record actual package configuration hashes and retained judge traces.

## Optional pretrained B1: administrator setup and student execution

This is a real fine-tuning implementation in `experiments/pretrained_v14.py`, not a prediction-file importer. **Torch/Transformers and a genuine pretrained asset were unavailable in the development environment.** The supplied tests verify loader flags, registry/file protection, training partition isolation, bounds and dispatch using explicitly labelled test doubles. They do not establish successful pretrained optimization or academic accuracy.

1. In an isolated research environment, install the optional dependency constraints and record the resolved installation. The file confines Transformers to the reviewed 4.57 major series (`>=4.57,<5`), Torch to `>=2.6,<3`, and safetensors to `>=0.6,<1`. These are candidate compatibility bounds, not a tested institutional lock:

```sh
python -m pip install -r experiments/requirements-pretrained.txt
python -m pip check
python -c "import torch,transformers,safetensors; print(torch.__version__,transformers.__version__,safetensors.__version__)"
python -m pip freeze > pretrained-environment-lock.txt
```

2. The administrator obtains an institution-approved, licensed, built-in encoder snapshot from an exact upstream revision and installs a standalone local directory, for example `/srv/certigrade/encoder-assets/encoder_a`. Include `config.json`, a fast `tokenizer.json`, necessary tokenizer files and `.safetensors` model weights (and safe shard index if applicable). The adapter requires an encoder exposing `hidden_size` and `last_hidden_state`, limits it to 150 million parameters and a snapshot to 2 GB. It rejects symlinks, custom `auto_map`, Python files, pickle/PyTorch `.bin`/`.pt`/`.pth` weights and shard references outside the directory. Retain upstream revision, license and approved source provenance separately; a local checksum does not establish licensing or academic fitness.

3. From the application directory, the administrator generates the registry using the adapter's complete-file digest algorithm. Replace the example absolute paths with the actual installation paths:

```python
import json
from pathlib import Path
from experiments.pretrained_v14 import encoder_directory_digest
directory = "/srv/certigrade/encoder-assets/encoder_a"
registry = {"encoder_a": {"directory": directory,
                           "sha256": encoder_directory_digest(directory)}}
Path("/srv/certigrade/encoder-registry.json").write_text(json.dumps(registry, indent=2))
```

4. Configure the **server/worker environment**, not the student's request JSON. Protect the registry and source snapshots from student writes. The trained-artifact directory must be writable by the research worker:

```sh
export CERTIGRADE_RESEARCH_ENCODER_REGISTRY=/srv/certigrade/encoder-registry.json
export CERTIGRADE_RESEARCH_ENCODER_ARTIFACTS=/srv/certigrade/trained-encoders
```

5. Students select only an approved registry ID and bounded settings. In the research GUI use `mode: "local"`; with B1 alone no Ollama model is needed. The offline workflow uses its ordinary `provider: "ollama"` configuration field, but B1 itself is a measured algorithm run and never contacts Ollama. Add:

```json
{"methods":["B1"],"method_options":{"B1":{
 "encoder":"local_transformer","asset_id":"encoder_a","epochs":2,
 "batch_size":4,"max_tokens":256,"learning_rate":0.00002,"max_steps":500}}}
```

Keep the explicit policy and four independent dataset partitions from the main configuration. No model directory, tokenizer path or checkpoint path is accepted in `method_options`. The GUI resolves and stores the registry binding when the job is queued; execution verifies those exact frozen file bytes, even if an environment variable later points to another registry. Direct CLI runs resolve the configured registry when started.

```sh
python -m experiments.workflow run split.json --config pretrained-config.json --out artifacts/pretrained-results.json
python -m unittest tests.test_v14_experiments_pretrained -v
```

6. The adapter fine-tunes **all encoder parameters plus a new ordinal head**, on CPU float32, with attention-mask mean pooling, AdamW, cumulative binary cross-entropy, sorted ordinal thresholds and gradient clipping. It accepts 1–5 epochs, batch size 1–16, 32–512 tokens, learning rate 1e-6–1e-3 and 1–1,000 total optimizer steps; at most 2,500 training records are allowed. A full requested epoch plan exceeding `max_steps` is rejected, not silently shortened. Token truncation is explicit and should be assessed for long-answer tasks. Labels/answers from development, calibration and test never enter optimization.

7. Each completed fine-tune writes a fresh server-controlled artifact directory containing `trained.safetensors`, tokenizer/configuration and `training_manifest.json`. The research result includes its opaque artifact ID, safe-weight hash, original asset hash, configuration, training hash and measured training diagnostics. These checkpoints contain the project's encoder/head state keys; do not mislabel them as an unmodified Hugging Face `AutoModel` checkpoint. Failed saves carry an `INCOMPLETE` marker and are never advertised as complete. Preserve these artifacts alongside the exported research result and resolved software lock for reproducibility.

The loader's `local_files_only`, `use_safetensors`, `weights_only`, `output_loading_info` and dtype options are documented in the [Transformers 4.57.1 model API](https://huggingface.co/docs/transformers/v4.57.1/en/main_classes/model); disabling custom model/tokenizer code follows the [4.57.1 Auto Classes API](https://huggingface.co/docs/transformers/v4.57.1/en/model_doc/auto). The adapter additionally rejects incomplete/mismatched checkpoints rather than falling back to randomly initialized encoder weights. Missing dependencies, assets, registry pins or permissions fail explicitly.

## Actual ablations

`experiments.ablation_catalog.recipes(group, ...)` constructs executable recipes for dissertation groups 1–13. Group 14 belongs to the counterbalanced human interface study; it is not simulated as a model switch. Each recipe has `name`, `method`, `options`; optional `calibration` and `routing` override that variant only.

```python
import json
from experiments.ablation_catalog import recipes
from experiments.workflow import run_ablations
result = run_ablations(rows, config, recipes(8))
# Or config['ablations'] = recipes(8); result = run_workflow(rows, config)
```

```sh
python -m experiments.workflow ablate split.json --config approved-config.json --recipes frozen-recipes.json --out artifacts/ablations.json
```

| Dissertation group | Concrete recipe/required input |
|---|---|
| 1 | `matched_with_context` versus `matched_no_context`: same registered view IDs/order/seeds, rubric/model, Decimal analytic scoring, CNFN/DM/rules and aggregation; adaptive extras disabled in both. The isolated research scorer removes only the supplied source context. No citation is invented, evidence diagnostics remain unavailable and operational retrieval gates remain unchanged. B6-versus-B3 remains a separately labelled joint architectural baseline contrast. |
| 2 | BM25/dense/hybrid; `embedding` argument supplies `embedding_model`, exact `embedding_digest`, `min_cosine`. |
| 3 | Disable reranker and MMR separately; the reference package must actually enable the corresponding component. |
| 4 | Explicit `donor_question`; isolated in-memory random/different-course evidence substitution. Wrong-course donor and target must have different declared course IDs. Source guards remain enabled; rejection/abstention is a measured outcome. No unauthorized source is activated in the application. |
| 5 | B2 holistic versus B3 criterion judge without retrieval. |
| 6 | 1/3/5/7 registered views, adaptive extras disabled. |
| 7 | Full CNFN versus crisp score and point matching; predeclare whether the one-view crisp B4 comparison or matched multi-view point comparison is primary. |
| 8 | ZD versus mean/majority/Mamdani/Sugeno, using real aggregation execution. |
| 9 | `max_min`, `fact_normalized`, `set_normalized`, `symmetric_normalized`; symmetric overlap is the registered fuzzy-Jaccard denominator, not an asserted unique dissertation formula. |
| 10 | `mean_std`, `median_mad`, `empirical_quantile`, `empirical_quantile_trapezoid`, with the engine's explicit mathematical definitions. |
| 11 | All declared observed features then each omitted individually. Unavailable semantic/OOD features are never filled with favourable constants. |
| 12 | Explicit `raw_dc` (`calibration.method=raw`) versus isotonic/logistic/beta/composite. Raw keeps `calibrated_probability=null` and uses an explicitly named uncalibrated `selection_score` for risk–coverage/AURC and fixed-coverage comparisons. No calibrated probability or conformal interval is fabricated. |
| 13 | Threshold-only numerical comparator versus cause-aware routing; both remain research-only and `auto_release=false`. |
| 14 | Score-only versus evidence/uncertainty interface study with measured human outcomes, randomized/counterbalanced assignments and study-specific GUI/records. See the human-study extension. |

Each recipe merges its declared options into the same frozen baseline method options, preserving unaffected settings. The first recipe is the frozen reference; each subsequent recipe is compared to it on matching test keys. Do not interpret a no-op component removal as an ablation. Variants involving a different prompt or number of calls change more than one computational cost; report actual latency/call/token budget along with accuracy. The shared engine retains diagnostic traces even when another aggregation is selected; timing therefore measures this implementation, not an optimized standalone literature baseline.

The matched no-context control is implemented only in the `experiments` package. It retains strict observation validation: a model inventing a source ID is rejected because its experimental packet contains no source IDs. Successful experimental marks remain review-only, with explicit missing-evidence flags. Missing semantic/retrieval measurements are null; they are not replaced by success values. This control is not an alternative operational marking path.

## Calibration API and absence semantics

`fit_observable_calibrator(feature_rows, labels, method, features, regularization)` and `predict_observable_calibrator(asset, feature_dict)` are public APIs in `experiments.calibration_v14`. Isotonic is PAVA; logistic is regularized logistic regression; composite is logistic with at least two allowlisted observed features; beta uses log(p), −log(1−p) with nonnegative slopes. Means/scales are fitted only on calibration rows. Both outcome classes are required. Every asset is versioned and digest-checked.

The acceptable event requires normalized error within the predeclared tolerance **and expert critical-error label 0**. Labels, references and post-review outcomes are forbidden model features. The fitting algorithm uses equal response weights; conformal calibration gives each complete student cluster equal weight using its maximum normalized residual. Conformal finite-sample rank beyond the observed sample returns full support. This targets simultaneous observed-answer coverage for a new exchangeable student cluster, not certainty about an individual answer.

Missing requested features refuse fitting; unavailable prediction features yield null. Missing blind double marks/adjudication/critical labels refuse calibration. Methods/features/hyperparameters and risk threshold must be preregistered or chosen using development only. Test labels are used for final diagnostics, not deployed coefficients. `calibration_diagnostic` fits slope/intercept on held-out outcomes solely as an explicitly named diagnostic and refuses constant/separated cases. Changing labels only in test cannot change the frozen asset. The research freeze also checks predictor/aggregation/trained-model identity, prediction-option/seed/provider-mode/variant digest and critical-label identity, known-question package versions, and reuse of calibration students, examinations or exact answers. Its leakage audit uses the same declared near-duplicate threshold as the workflow. Application governance additionally binds assets to approved package/model/task versions.

## Metrics, inference and recorded limits

Reports include MAE/RMSE/exact/tolerance/QWK, ICC(2,1) absolute agreement and ICC(3,1) consistency, grade-band macro-F1/balanced accuracy, Bland–Altman bias/limits, pass/grade reversals and serious-error components. Human–human scores never inherit machine-specific critical-error labels. Calibrated and raw diagnostic reports include Brier/NLL, fixed-width and equal-mass ECE (ties preserved), maximum bin error, slope/intercept, risk–coverage/AURC, score-class calibration when an ordinal distribution exists, student conformal coverage and interval width. Fixed 25/50/75% coverage ranks every available score before examining outcome availability, never splits equal-confidence ties, and reports actual coverage against all held-out answers. Selected unlabelled cases stay selected. Risk uses the explicitly reported labelled-selected denominator. Full-cohort AURC is unavailable if any held-out answer lacks a score or outcome; complete-case curves, AURC and their intervals are separately identified as conditional diagnostics.

Student-cluster bootstrap intervals are supplied for headline score/probability statistics, plus question-cluster sensitivity for MAE. Paired contrasts include MAE/QWK/AURC interval estimates, cluster sign permutation, Wilcoxon on cluster means and exact McNemar on independent student all-acceptable events. Holm adjusts the declared family of every listed method versus its first baseline. Permutation/response-weighted MAE and equal-weight Wilcoxon are explicitly different estimands. McNemar excludes an entire student if any paired answer has an unavailable acceptable-event outcome, including a missing prediction, and reports both complete and incomplete student counts. Single/insufficient clusters or undefined metrics stay null. Student-cluster intervals condition on the sampled examination/question structure; exam-disjoint partitions alone do not eliminate common-exam dependence within the test set. Risk gating uses a one-sided exact upper bound on selected-student any-failure risk, requires complete labels and an already frozen threshold, and never authorizes operation.

```sh
python -m experiments.workflow grounding faculty-grounding-labels.json --out grounding-results.json
python -m experiments.workflow human-study measured-study-rows.json --out study-results.json
python -m experiments.workflow holm declared-p-values.json --out corrected-p-values.json
```

Grounding records use `ranked_ids`, `gold_relevance` (0–5), citation/answer-span predicted and gold identity lists, and expert entailment labels. They produce precision/recall@K, MRR, graded nDCG, exact-span precision/recall and faithfulness. Optional `concept_gold`, `concept_predicted`, `retrieved_metadata` with authorized/current-version labels, measured retrieval latency and context tokens add concept coverage and source-scope audit. Missing reviewed gold is not guessed from lexical overlap.

Human-study rows require reviewer/response/condition/presentation order and genuinely measured duration; optional marks and annotated acceptance errors support descriptive comparisons. The separate study extension handles experimental assignments and interface conditions. A secondary crossed student/question/course/rater random-intercept model is available with `mixed-effects` after separately installing the declared optional `pandas==2.2.3` and `statsmodels==0.14.6`; this environment has not executed that fit. Follow `STUDENT_IMPLEMENTATION_V14.md` for installation, row fields and command. Inspect convergence/singularity, sample size and study design before interpretation.

This code supplies reproducible measurement and execution paths. It does not supply authentic expert annotations, pretrained encoder weights, installed live LLM/embedding assets, approved source rights, human-study observations, production concurrency/operational acceptance or proof of exhaustive correctness. The dissertation's illustrative numbers must remain illustrative until a frozen approved real dataset and those actual external assets produce reviewed evidence.
