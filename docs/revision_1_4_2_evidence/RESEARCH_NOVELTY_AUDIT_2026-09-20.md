# CertiGrade-ZD research novelty and synchronization audit

Audit date: 20 September 2026. Scope: the supplied 1.4.1 dissertation source and implementation, plus targeted primary-paper and reproduced patent-publication comparisons. This is a bounded technical review, not an exhaustive search or a patentability, infringement, ownership or journal-acceptance opinion.

## Finding

The title's broad subject is implemented: authorized curriculum retrieval, structured LLM adapter, inherited Zadeh–Deshpande fuzzy computation, a distinct held-out calibration workflow, human assessment and reporting. However, the dissertation's strongest novelty paragraph overstates the implemented control coupling. Current code has a cause-based computation stage followed by a separate calibrated formative-routing stage. It does **not** feed calibrated probability or conformal bounds back into selection of the next retrieval, judge or verifier operation. This should be corrected explicitly, or implemented with the additional statistical design described below; renaming the product or adding generic hardware does not remedy it.

The existing Appendix E appropriately attributes the fuzzy foundations and declines to claim proven novelty. It should retain those distinctions. RAG, calibrated confidence, selective human review, source verification, repeated judgments, fuzzy scoring and a grading GUI are all known individually and in substantial combinations. A credible research contribution is therefore an precisely specified, evaluated interaction with a falsifiable benefit, not a list of components.

## Verified primary comparisons

| Work and primary source | Verified relevant disclosure | Consequence for CertiGrade-ZD |
|---|---|---|
| Hashemi et al., **LLM-Rubric**, ACL 2024. [Publisher page and paper](https://aclanthology.org/2024.acl-long.745/) | Multiple rubric-question output distributions are combined with a small learned model to predict human judgments; judge-specific and shared parameters are used. | Rubric-level distributions and fitting to human labels are prior work. CertiGrade must distinguish its inherited fuzzy trace and operational evidence lifecycle, rather than claim these general ideas. |
| Qiu et al., **SteLLA**, arXiv record 2025, journal reference to IEEE BigData 2024. [Author preprint](https://arxiv.org/abs/2501.09092) | Instructor reference/rubric information grounds structured RAG grading and criterion-level feedback. | Structured RAG and decomposed educational feedback are established comparison points. Record preprint and conference dates distinctly. |
| Chu et al., **GradeRAG**, 2025. [Author paper](https://arxiv.org/html/2504.05276v2) | A grading system retrieves curated domain knowledge and expert-scored examples; retrieval settings are evaluated. | Curriculum/domain retrieval is not a sufficient distinction; retrieval efficiency must be compared against a frozen RAG baseline. |
| Raikote et al., **CHiL(L)Grader**, 2026 preprint. [Author paper](https://arxiv.org/html/2603.11957v1) | Temperature scaling, confidence-based selective prediction, teacher correction and continual learning address short-answer grading and shift. | A calibrated human-review queue is direct prior work. CertiGrade differs in its declared acceptable-event target, source and model binding, fuzzy trace and conservative summative workflow, but these are candidate system distinctions rather than proven inventive steps. |
| Xu et al., **Curriculum-Grounded Marking Pipeline**, 2026 preprint. [Author paper](https://arxiv.org/html/2606.17507v1) | Authorized syllabus artifacts, staged criteria construction, coherence verification and traceable marking are first-class architectural elements. | Authorized curriculum and verification cannot be claimed new generally. Its term “performance calibration” concerns quality-level descriptors; do not equate that alone with statistical probability calibration. |
| Asai et al., **Self-RAG**, 2023 preprint / ICLR 2024. [Author preprint](https://arxiv.org/abs/2310.11511) | Retrieval and generation are controlled using reflection tokens. | Adaptive retrieve/critique operations are known outside grading. |
| Yan et al., **Corrective RAG**, 2024. [Author preprint](https://arxiv.org/abs/2401.15884) | A retrieval evaluator's confidence selects different retrieval actions. | “Evidence quality controls the next retrieval action” is not a safe broad novelty claim. CertiGrade's authorized-corpus restriction and fail-closed evidence handling need direct evaluation. |
| Jeong et al., **Adaptive-RAG**, NAACL 2024. [Publisher page](https://aclanthology.org/2024.naacl-long.389/) | A classifier selects among retrieval strategies of differing complexity. | Adaptive computation for efficiency is known. A matched-risk resource claim requires measured comparative evidence. |
| Sanmartino et al., **Stretto**, 2026 preprint. [Author preprint](https://arxiv.org/abs/2602.04430) | LLM data-system planning jointly selects operators and allocates error budgets to trade runtime against accuracy. | Even a general runtime/quality controller is crowded; application to grading alone does not establish a new technical mechanism. |
| Angelopoulos and Bates, **Conformal prediction tutorial**. [Author paper](https://arxiv.org/abs/2107.07511) | Conformal uncertainty sets wrap a pretrained model under declared statistical conditions. | Standard conformal construction is inherited methodology; validity must match the actual frozen predictor and sampling unit. |

The papers' reported performance is not evidence of CertiGrade's performance. Preprints are identified as such. Two existing MDPI leads, `10.3390/math14010137` and `2504-4990/8/3/74`, could not be read from the primary publisher in this audit and should remain unverified leads, not sole support for any claim. An unsuccessful retrieval does not prove a reference false.

## Selected patent-publication comparison

| Publication | Specific text inspected | Technical overlap and limit |
|---|---|---|
| [US11450225B1, Machine grading of short answers with explanations](https://patents.google.com/patent/US11450225B1/en) | Independent claim 1 and explanation disclosure. | Claim 1 describes Transformer teacher models, an ensemble-distilled student, short-answer grading and GUI correction output. The disclosure includes attribution and perturbation explanations. A grading ensemble, explanation panel or GUI cannot be treated as a new concept by itself. |
| [US11967253B2, Semi-automated evaluation of long answer exams](https://patents.google.com/patent/US11967253B2/en) | Independent claim 1, dependent claims and evaluator-interface disclosure. | Claim 1 describes construct-based grading and priority markers on answer portions for evaluator review. The description includes confidence bands, overrides, escalation and timing. Human prioritization and review-time measurement are prior disclosed concepts. |

These are publication-text comparisons, not determinations of claim scope, anticipation, infringement, current status or Indian family coverage. They do not establish that the whole CertiGrade coupling is absent elsewhere.

## Exact implementation evidence and required textual correction

| Code location | Observed behavior | Dissertation consequence |
|---|---|---|
| `certigrade/engine.py`, `evaluate`, around lines 490–780 | Starts with `calibrated_probability=None`; performs retrieval expansion before judges, adds views for dispersion, retries an unknown verifier at most once, then computes fuzzy output/diagnostics. | State that online computation is controlled by validated diagnostics and fixed budgets, not calibrated acceptance probability. |
| `certigrade/adaptive.py`, `Budget`, `view_dispersion` | Records reservations and observed telemetry; controlled views may be dependent. | Reservations are upper bounds. Missing measured cost remains null. Do not call view agreement independent evidence. |
| `certigrade/governance.py`, `assess` | Requires a stored successful result, matching live-provider/configuration binding, approved labels/assets; computes calibrated advice afterwards. | Calibration is a downstream, provenance-bound assessment of a completed predictor. |
| `certigrade/selective.py`, `route_result`, `_route`, `_fresh` | Routes persisted results under approved formative policy; stale evidence or invalid authorization disables advice/exposure. | Governance is an implemented lifecycle mechanism; it is not a loop scheduling another judge invocation. |
| Appendix A.10; Appendix B.1 steps 17–18; Appendix E.5 and E.11 | Some prose suggests calibrated risk decides the next computation or produces compute early stop. | Revise the order and scope. Existing Appendix B.4 is closer to actual two-stage behavior. |

Additional precision: the runtime leaves human-reference uncertainty unavailable unless real reference data exist, and lexical shift is a proxy. Do not describe these as four fully measured causal uncertainties. “Cause-aware” here means an operational diagnostic trigger, not causal identification.

## Defensible project contribution

The strongest supported scope is an **implemented, provenance-constrained two-stage assessment system whose diagnostic resource controls, inherited fuzzy representation and calibrated formative routing can be tested jointly**. Its specific research questions are whether: (a) source lifecycle validation reduces invalid evidence exposure; (b) targeted retries improve resource use relative to fixed computation; (c) ZD representation adds predictive information beyond straightforward scores and dispersion; and (d) version-bound acceptable-event calibration remains useful under held-out questions and explicitly measured curriculum shifts. Each can fail empirically. The dissertation must permit a negative result, especially if fuzzy inference adds no benefit over a simpler calibrated model.

The novelty claim should be a **proposed contribution**, supported by explicit contrasts and ablations. The bounded search does not establish firstness or patentable novelty. A complete GUI/database and many unit tests demonstrate engineering work; they do not establish a research contribution or journal acceptance.

## Feasible bounded implementation improvement

Add a **paired intervention audit** to the research workflow, with GUI report/export access, to make the proposed cause-based mechanism falsifiable. It should execute both arms rather than inventing a counterfactual from a single trace.

1. Freeze response, rubric, authorized evidence snapshot, model identities, seeds, controller settings and intervention before either arm.
2. Execute a fixed-computation policy and the diagnostic adaptive policy on the same input; persist distinct arm identities and actual traces. Randomize arm order when measuring wall time on a shared server.
3. Use declared test interventions: missing-but-available authorized evidence, empty authorized evidence, controlled view disagreement, unknown verifier support, a malformed citation, and source revocation/expiry. Benign paraphrase is a robustness input, not guaranteed semantic equivalence unless annotated.
4. Record trigger, permitted action, actual action, evidence hashes before/after, call/token reservations and actual telemetry, flags, score availability, and failure reason. Source-revocation checks belong in service/governance testing, not merely a fake model callback.
5. Export operation counts, action agreement, abstention, unauthorized-source escape count, and paired cost differences. Label hard-coded fixtures as software-control tests. Do not attach educational accuracy labels to fixtures.
6. Where independent human labels exist, add paired acceptable-event outcomes and cost differences at predeclared risk/coverage operating points, with student-cluster uncertainty. Report failed/missing pairs in denominators.
7. Do not call before/after change a causal treatment effect without an appropriate paired/randomized design and assumptions. Do not assert the audit mechanism itself is unprecedented.

This is a useful addition because the current research outputs aggregate cost and predictive metrics but do not provide a predeclared operation-level intervention contrast. It can be developed without changing official release behavior or confusing final calibration with checkpoint calibration.

## If a calibrated online controller is implemented instead

A scientifically valid implementation needs more than a call to the existing calibrator:

1. Define checkpoint contexts: exact retrieval policy, selected view prefix, verifier state, scoring target, feature schema and evidence hash. Missing stage features must not be imputed favorably.
2. Fit any stage confidence models using development data that are separate from final calibration and test students. Do not load a calibrator bound to a completed full schedule at an earlier prefix.
3. Freeze the action/stopping policy, including tie-breaking, caps, hard gates and failure behavior, before executing final calibration.
4. Treat that **entire frozen adaptive procedure** as the final predictor. Execute it on an untouched calibration partition and fit final acceptable-event calibration/conformal bounds to its selected outputs. Then evaluate on untouched test students.
5. If validity is claimed separately at every checkpoint or under arbitrary stopping, derive a simultaneous/anytime-valid construction. Ordinary final split-conformal coverage does not automatically establish such claims.
6. Bind all assets to the full policy and stage contracts; changing any inference-affecting component invalidates the prior binding. Preserve no-label-leakage and the official independent review path.
7. Require genuine live-provider and faculty-labeled evidence for performance conclusions. Software fixtures can verify mechanics but cannot certify calibrated academic safety.

This path is much larger than the intervention audit and requires real data for its scientific validation.

## Research evidence still needed

For a strong future journal submission, complete a preregistered, consented study with independent double marking, adjudication, student-level splits, unseen-question/course evaluation, near-duplicate leakage checks, strong reproduced baselines, an explicitly calibrated simple nonfuzzy baseline, ablations, paired confidence intervals, multiplicity handling, operational cost and reviewer-time measurements, error analysis, and a real deployment acceptance record. Use actual machine results and report negative outcomes. No present artifact guarantees Q1 classification at submission time or acceptance.

## Suggested source additions

Add Corrective RAG, Adaptive-RAG and Stretto to the prior-work discussion. Self-RAG is already in the bibliography but should be included in the novelty comparison, not only the retrieval background. Use the accompanying `.bib` snippets. Keep the current title unless the institution approves a change; it is broad enough for the implemented system and does not itself assert firstness.

## Revision implementation checkpoint

Following the baseline audit, a dedicated implementation agent added `experiments/interventions_v142.py`, and a separate agent connected it to the existing research GUI and persisted run/attempt records. The registered interventions are `none`, `restricted_top_k`, `no_authorized_evidence`, `future_dated_sources`, `fixture_view_disagreement` and `fixture_verifier_unknown`. The final two are synthetic-only contract fixtures. Reports are `intervention_pairs` and `intervention_summary`, exported through the existing four-format reporting system. The exact dissertation corrections are in `research_revisions.json` (18 unique old/new replacements), prepared without directly editing the canonical source. They accurately describe diagnostic resolution, actual paired execution and descriptive labeled error without claiming matched-risk savings or online calibrated stopping. Final pass counts and release readiness must come from the root agent's completed regression and integration evidence, not this checkpoint.

## Title-to-code check

| Title phrase | Concrete implementation | Necessary interpretation |
|---|---|---|
| Curriculum-grounded | Governed source/package activation and authorized retrieval | Grounding mechanics exist; authentic retrieval quality still requires gold labels. |
| Human-in-the-loop | Independent review, moderation and separate official release; separate formative checks | No machine-only summative release. |
| LLM | Pinned local Ollama adapter, explicit demo/synthetic distinction | Adapter implementation is not a completed real-model validation study. |
| Fuzzy / ZD | Attributed possibility/CNFN, DM and hierarchical inference implementation | Inherited mathematical foundations; no new fuzzy formalism claimed. |
| Calibrated Degree of Certainty | Held-out acceptable-event fitting, exact provider/package bindings, approved assets and fail-closed formative assessment | A supported fitting/evaluation capability, not a claim of achieved VCET calibration. |

The engine's raw support and optional raw `c0` are not relabeled as probabilities. The governance layer requires matching live-provider provenance and withholds advice for invalid assets or missing required features. This supports retaining the title provided the abstract and results keep the implementation/empirical-validation distinction explicit.
