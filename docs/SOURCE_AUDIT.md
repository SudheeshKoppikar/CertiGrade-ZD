> Version 1.4 note: this document audits the dissertation specification. Implementation status and executed evidence are in DISSERTATION_TRACEABILITY_V14.md and TEST_RESULTS_V14.md.

# CertiGrade-ZD source audit and requirements baseline

Source: `CertiGrade-ZD_Report_260903_084203.pdf`, attached by the user; reviewed against the supplied dissertation. References below use the report's printed page numbers, not PDF-viewer offsets. This is an audit of the starting specification, not evidence that the proposed experiments were conducted.

## 1. Correct project identity and evidence status

The attached report is **CertiGrade-ZD: A Curriculum-Grounded Human-in-the-Loop LLM-Fuzzy System for Subjective Answer Evaluation with Calibrated Degree of Certainty**. It concerns BE Major Project Group 3, BE2: Darshan Jha, Prajwal Kanade, Garv Khemka and Sudheesh Koppikar. It is not the EEG/FCM project referred to in older conversation memory. The supplied report identifies Dr. Satish S. Salunkhe as HoD and leaves the project guide name blank; the blank must not be silently filled from a different group's history.

The report is a **proposed design**. Its mock-up, seven-view DBMS example, calibration coefficients, plots, approximately 1,200-answer dataset, latency goals and acceptance targets are illustrative or prospective. Appendix F explicitly says its CLI commands become executable only when implemented. They cannot be presented as already implemented commands. The source does not provide an existing complete application repository.

Inherited CNFN, fuzzy membership, DM, hierarchical min-max and raw DC are attributed to Salunkhe's 2017 thesis and established fuzzy theory. The proposed contribution is their controlled coupling with provenance, repeated LLM observations, empirical calibration and cause-specific routing. It does not establish patentability, deployment accuracy, fairness or originality merely by describing the design.

## 2. Operational scope the source actually establishes

The first validated scope is typed English, text-based short or medium subjective engineering answers under approved course/question/rubric versions (Chapter 5, pp. 61–64). The system supports faculty marking; it is not an autonomous summative examiner. Handwritten OCR below a declared threshold, diagrams, circuit sketches, executable programs, long symbolic derivations, images and unvalidated languages require human handling. More modalities require separate engineering and validation.

One assessment package must bind: course/version, exam date/type, question and maximum, CO/Bloom mapping, analytic criterion maxima and level descriptors, accepted alternatives, essential concepts, critical misconceptions, authorized dated evidence, membership sets, rule hierarchy, prompt/model/schema/verifier, calibrator/conformal and routing policy versions. An approved package is immutable. Corrections create a new version; historical decisions retain the old package.

The source requires these roles: student/import operator, evaluator/reviewer, moderator/adjudicator, course owner, research analyst, system administrator, release authority and auditor (pp. 72–73). The administrator does not acquire academic grading authority merely by maintaining the infrastructure. Review, adjudication and release need separable identities and authorization. Identity mapping is kept outside scoring data.

Required state history (p. 76): received → validated → evidence ready → judged → inferred → routed → auto accepted / quick verification / full review / failed safe → faculty approved → released. An appeal appends a reopened state and a new reviewed version. Historical results are preserved. Summative release requires authorized faculty action; formative auto-accept is a separate, explicit policy.

## 3. Authoritative functional requirements

Use **Chapter 5 FR-01 through FR-22** as the stable namespace. Appendix D reuses FR-01 through FR-10 for different subjects and must be remapped, not treated as the same identifiers.

| ID | Mandatory capability from Chapter 5 | Minimum verifiable evidence |
| --- | --- | --- |
| FR-01 | Govern draft, approved, active and retired course versions | Old version remains readable; evaluation binds one approved package; unauthorized activation rejected |
| FR-02 | Register sources with rights/access, date, provenance, approval, parser/OCR version and SHA-256 | Source registry and hash validation; excluded obsolete/future sources |
| FR-03 | Build stable evidence atoms with exact text, source location, tags, rights and version | Stable IDs/offsets and exact text hashes; cross-version rejection |
| FR-04 | Author analytic rubrics including descriptors, alternatives, concepts, misconceptions and criticality | Positive maxima; exact total; approved level descriptors and source anchors |
| FR-05 | Govern membership breakpoints and complete rule tables | Validation, approval, version/hash, complete cells and monotonicity tests |
| FR-06 | Validate response mode, length, encoding, version binding, duplicate key and file type | Rejection cases; safe import transactions; exact idempotent replay |
| FR-07 | Scoped criterion sparse/dense retrieval with full ranks and scores | Course/version/access/date filters applied before candidate exposure |
| FR-08 | Build criterion-specific typed evidence packets | Question, criterion, approved levels, authorized chunks and untrusted response separated |
| FR-09 | Produce constrained evaluator views | Closed schema, five-level probabilities, exact spans, relation/flags/rationale; invalid output rejected |
| FR-10 | Independently verify evidence and semantic support | Valid IDs and offsets plus evaluated entailment/contradiction/sufficiency; quote matching alone is insufficient |
| FR-11 | Deterministic analytic score | Bounded criterion marks and exact sum; no mark derived directly from model prose |
| FR-12 | Seeded CNFN, DM, hierarchical rules and diagnostic output | Complete numerical trace, rule firing, label, fuzzy mark, DC and ambiguity |
| FR-13 | Held-out calibrated correctness probability | Frozen target, real adjudicated fitting data, split/version compatibility and validation metrics |
| FR-14 | Optional valid conformal interval | Correct finite-sample quantile and declared predictor/scale; assumption and boundary flags |
| FR-15 | Cause-aware three-way route, independent of marks | All hard flags retained; threshold boundary tests; routing never silently lowers marks |
| FR-16 | Bounded cause-specific retries | Budget, attempt history and terminal failure; no retry until desired mark appears |
| FR-17 | Review, criterion edits, evidence relinks, override and adjudication | Before/after events with reviewer, reason and preserved machine output |
| FR-18 | No silent production learning | Corrections quarantined; offline approved component releases only |
| FR-19 | Deterministic decision replay | Manifest and digests; tolerance comparison; explicitly unavailable external dependencies |
| FR-20 | Controlled final/result/research/audit exports | Authorized fields, faculty-approved final records, de-identification and manifest hashes |
| FR-21 | Operational monitoring | Failure/latency/retrieval/dispersion/calibration/deferral/override/drift denominators and sample counts |
| FR-22 | Immediate disable and fail-safe stop controls | Authority, mode reason/history and simulated failures that block automation |

## 4. Source use cases and additional necessary VCET workflows

Chapter 5 use cases are: UC-01 author/validate/approve/activate a governed package; UC-02 evaluate a response; UC-03 quick verify; UC-04 full review and adjudication; UC-05 audit/reproduce; UC-06 monitor/suspend automation.

For an operable departmental application these imply further explicit workflows: create/disable users, grant/remove course access, reset/change credentials and invalidate sessions; import a CSV batch atomically; handle duplicate and withdrawn submissions; queue, retry and recover interrupted work; preserve multiple attempts; perform two independent blind reviews; detect conflicts of interest; adjudicate with reason; release under a distinct authority; appeal/reopen/release a revised result; export final/provisional reports distinctly; backup and restore to an isolated path; detect audit tampering; pause an affected course; archive a package without losing history; and perform retention review without deleting active appeals or records under hold.

Additional features are not automatically supported just because they are possible in a college. Student self-service, ERP/SSO integration, SMS/email notices, multi-question exam totals, institutional CO/PO attainment formulae, attendance eligibility and fee processing require separate contracts. They must not be claimed by a single-question marking application without code and validation.

## 5. Mathematical implementation baseline and corrections

### 5.1 Analytic marks and critical misconceptions

Approved normalized levels initially are v=(0,0.25,0.5,0.75,1). For criterion k, require p[k,l] finite and nonnegative with sum 1 within an explicit tolerance. Compute q[k]=sum(v[l]*p[k,l]), award[k]=maximum[k]*q[k], and analytic mark=sum(award[k]). Criterion maxima are strictly positive and sum to question maximum. Store full precision and apply the approved rounding rule once at the stated boundary. Never multiply awarded marks by retrieval quality or certainty.

Appendix A.2 gives q'[k]=min(q[k],u[k]) under a validated critical-error cap, but explicitly says the pilot detector triggers review rather than posting an automatic cap. Preserve the pre-cap machine value; allow a human to change criterion marks with a recorded reason. The decision used for evaluation/calibration must specify whether it is analytic, fuzzy, continuous or rounded.

### 5.2 Retrieval

Filter eligible chunks by course, active package/version, approval, access and effective date <= examination date. Reciprocal-rank fusion is ws/(60+rank_sparse)+wd/(60+rank_dense), with absent-list contribution zero. A lexical implementation must be described as lexical: token overlap or TF-IDF is not a dense embedding search, and a second lexical score is not a dense retriever.

**Correction:** Appendix A.3 and Chapter 7 combine nDCG@K, concept coverage and source authority as an online sufficiency feature. nDCG requires relevance judgments. It is measurable on faculty-labeled retrieval gold queries, not available as a known quality measure for every new answer. Online features must use available diagnostics; a proxy must have its own name and empirical validation. Do not assign the illustrative nDCG=.94 or R=.92 to operational records.

### 5.3 CNFN construction

For view b and macro-dimension j: x[j,b]=sum(maximum[k]*q[k,b])/sum(maximum[k]) over its criterion group. With B frozen, meaningfully varied views, resample B values with replacement Nboot>=1000 times; compute each sample mean. Record RNG algorithm, seed, count, source observations and standard-deviation convention. Let mu be original mean and s_boot the bootstrap-mean SD. CNFN=(max(0,mu-2*s_boot),mu,min(1,mu+2*s_boot)).

This is a possibility representation of evaluator variation, not a confidence interval for academic truth. Repeated deterministic calls are not independent evidence. One view or identical views can yield a singleton but do not establish high scientific certainty. Near-boundary clipping is recorded. A quantile-trapezoid alternative requires a preregistered definition, not selection after seeing test outcomes.

**Reproducibility correction:** A finite seeded bootstrap can change numerically when the input view order is permuted. The source simultaneously asks for permutation invariance. Sort/canonicalize values before seeded resampling, or define reproducibility in terms of a preserved view order and do not claim exact permutation invariance. The analytic population-bootstrap SD used in Chapter 7 is a different deterministic calculation from a particular finite random bootstrap. Golden tests must compare like with like.

### 5.4 Membership and Degree of Match

Initial linguistic triangles: I=(0,0,.25), L=(.10,.25,.50), P=(.25,.50,.75), G=(.50,.75,1), E=(.75,1,1), with output singletons 0,.25,.50,.75,1. Handle shoulders and degenerate singletons explicitly without division by zero.

**Verified source reading:** Chapter 6 and Appendix A register max-min as the primary operator; area-normalized operators are sensitivity alternatives. The current attached PDF does not contain the principal-operator contradiction stated in the earlier audit. Version 1.4 preserves primary max-min and exposes separately registered area/symmetric sensitivities. A changed DM definition is a method change, not a refactor.

maxmin(pi,mu)=sup_x min(pi(x),mu(x)). Compute exact candidates at valid vertices and segment intersections. Area variants integrate the lower envelope, divided respectively by fact area or linguistic-set area. For a singleton fact, fact area is zero: report undefined or use an explicitly versioned limit convention, never divide by zero or silently substitute another definition. Max-min singleton match is the linguistic membership at the singleton location. Equal singleton sets have max-min match 1.

### 5.5 Hierarchical inference

For every two-input rule, firing strength=min(DM_left[label],DM_right[label]); consequent support=max of firing strengths for that label. Intermediate vectors feed the next node. At the final node, raw DC=max support, ambiguity gap=largest minus second-largest. The label is argmax under a documented tie rule. Fuzzy normalized mark=sum(beta[label]*singleton[label])/sum(beta); fuzzy mark=question maximum times that value. Zero total support requires abstention. A largest-support tie must be visible and routed according to policy.

A complete monotone ordinal rule table does not by itself prove that height-defuzzified marks are globally monotonic in every continuous input. Test the actual numerical behavior if that property is claimed. The source's illustrative final rule table allows some communication compensation (e.g. content I + communication E => L); therefore its prose that communication cannot create correct content must be qualified or the table changed before faculty approval.

### 5.6 Calibration

Appendix A.8's c0=(.30D+.20R+.20G+.15S+.10gap+.05F)*(1-O) has prospective weights. These diagnostics need operational definitions and range checks. They are not probabilities and cannot be populated with synthetic constants in live records.

The accepted-grade event is Y=1(|declared_score-human_reference|<=epsilon AND no critical rubric error missed). Fit an eligible calibrator only on a frozen held-out, adjudicated sample. Example logistic map sigmoid(logit(c0)/T+b) requires T>0, finite parameters and explicit endpoint clipping. The illustrated T=1.25,b=-.15 are **not fitted parameters supplied for VCET use**. If no validated calibration model exists, expose null/unavailable and require human review. Reviewer approval does not transform probability to 1.

Only pre-review information may enter online features. The new response's adjudicated mark, human disagreement, missed-critical label and later override cannot be used as prediction-time features. Historical reference-quality indicators may be used only under a declared leakage-free definition. Calibrator/model/prompt/rubric/score-definition compatibility must be checked.

### 5.7 Split-conformal correction

For a frozen predictor and separate calibration residuals e[i]=abs(prediction[i]-reference[i]), rank k=ceil((n+1)*(1-alpha)). For k<=n, use the kth ordered residual. **Appendix A.9's instruction to clip k to the available maximum index is incorrect when k>n**: the conformal quantile is infinite in that case, yielding the full legal mark range after intersection with [0,M]. Substituting the largest residual can under-cover. Require 0<alpha<1 and retain sample count.

Use the same frozen predictor in fit and inference. Appendix A.9 centers intervals on fuzzy marks while several other passages describe correctness of analytic/provisional marks. Choose and name the target; do not calibrate errors of one score and center the interval on another. Across differing question maxima, normalize residuals or calibrate separately. Standard split conformal requires held-out calibration independent of predictor fitting; fitting the predictor on the same residual set breaks its usual argument. Coverage is marginal under its assumptions, not an individual guaranteed probability.

### 5.8 Worked example numerical baseline

The Chapter 7 primary analytic awards are (1.27125,.72,.80625,1.20375,1.595,.53625,.695), total **6.82750/10**. Grounding weighted numerator is 8.855, hence G=.8855. Macro means are A=.7275, M≈.6089285714 and H=.695. The printed triangular vertices are rounded approximations; expected DM values must allow the declared input rounding.

Using the printed max-min vectors gives beta_P=.273787 and beta_G=.607330, fuzzy mark≈**6.7232**, raw DC=.607330, gap=.333543. Illustrative c0≈.700770; illustrative calibration≈.629664. Both critical C6 contradiction and calibration below .70 require full review under the example policy. Human changing C6 to zero gives **6.29125 continuous**, then **6/10** under the example's integer rounding policy.

The GUI mock-up on p.131 shows C6→0 alongside the old fuzzy mark 6.7232. A real interface must show machine analytic, machine fuzzy, human continuous and human released totals separately. It must not imply that 6.7232 is the recomputed human total. The example's integer rounding policy is not automatically VCET's institutional policy.

## 6. Report catalogue required for a usable system

| Report family | Required content and safeguards |
| --- | --- |
| Final mark register | Only released authoritative outcomes; assessment/question/candidate pseudonym, maximum, released mark, release revision/time; never silently include provisional machine scores |
| Criterion/feedback | Faculty-approved criterion marks and permitted feedback/evidence, clearly distinguish diagnosis from official mark |
| Provisional queue | Status, machine analytic/fuzzy scores, route/flags and review backlog; visibly provisional |
| Moderation/adjudication | Independent reviewer values, differences, reasons, adjudicated result and complete history |
| Appeals | Open/closed status, prior release, reason, resolution and revised release history |
| Package/provenance | Version metadata, rubric totals, source hashes, dates, approval, model/prompt/fuzzy identifiers |
| Evidence/decision trace | Scoped retrieval candidates, selected chunks, exact citations, structured judgments, CNFN/DM/rules and manifest |
| Workload/operations | Queue age/status, failures/retries, elapsed time, actor workload and denominator definitions |
| Error/incident | Failed attempts, rejected schema/citations, scope violation, pause/change reason and disposition |
| Audit/replay | Hash-linked events, digest verification and reproduction differences; restricted access |
| Research | Frozen data/split/config hashes, reference/score definition, eligible/excluded/failed counts and permitted de-identified fields |
| Experimental score quality | MAE/RMSE, exact/tolerance accuracy, serious errors, QWK/ICC where defined, stratified counts and confidence intervals |
| Calibration/selective prediction | Brier/NLL/ECE definition, reliability bins, risk–coverage/AURC, accepted-case risk bound, threshold provenance |
| Retrieval/grounding | Recall/MRR/nDCG on faculty relevance gold; semantic citation precision/recall against labeled claims |
| Robustness/fairness/human effort | Paired perturbation effects, approved subgroup sample adequacy, blinded conditions and review time |

CSV/XLSX/JSON/PDF exports need common authoritative values, explicit scope and role checks, Unicode handling, formula-injection-safe spreadsheet cells, correct numeric types, no identity leakage, and audit events. CO attainment and whole-assessment aggregation require an institutional formula and full multi-question denominator; the presence of a CO label is not an attainment implementation.

## 7. Experimental protocol students must execute

The source proposes four studies: reference/retrieval, offline scoring, selective/robustness and human factors. Its suggested local target of around 1,200 responses across three courses is a plan, not an available dataset or statistically justified universal minimum.

1. Faculty approve courses, question/rubric/evidence packages, data permissions and de-identification. Keep identities separately.
2. Two experts moderate rubrics. Two blinded raters independently score calibration/test answers; retain both scores, reasons and critical-error labels. A third adjudicates material differences/boundaries/critical disagreement.
3. Group partitions by student and cohort before fitting; source proposes 60/20/20. Retain exact IDs and hashes. Also run held-out question/course transfer where sample structure permits. Deduplicate across partitions.
4. Freeze criteria, fuzzy rules, prompt/view set, model digest, retrieval settings, score target, error tolerance, thresholds and metrics. A random row split is not a student-disjoint split.
5. Compare B0 lexical, B1 encoder, B2 holistic LLM, B3 rubric LLM without retrieval, B4 grounded crisp aggregation, B5 ordinary fuzzy/mean variant, B6 uncalibrated ZD and B7 complete calibrated selective system. Do not relabel variants that were not actually implemented. Equalize information and report compute differences.
6. Fit/calibrate only eligible development/calibration data. For conformal guarantees keep predictor fitting and conformal residual calibration separate or use a valid alternative protocol.
7. Evaluate frozen test once; record failures/exclusions and avoid dropping difficult answers to improve numbers. Report positive and negative findings, denominators and student/question clustered intervals.
8. Stress concise/verbose equivalents, paraphrases, negation, contradictions, irrelevant text, injection, wrong version, failed models and malformed outputs. Human-label whether a perturbation preserves meaning.
9. Compare unaided review, machine-first assistance and human-first-before-reveal under counterbalancing. Record time and machine-error acceptance, not merely satisfaction.
10. Run a supervised pilot only for the validated question/input/model scope. No research accuracy or latency result exists until this protocol has actually run on the target data/hardware.

## 8. Testing and release evidence

Numerical tests need independent hand-derived or exact polygon expectations, not assertions reproducing the implementation. Include simplex NaN/Infinity/negative errors; zero/full/partial score bounds; half-step rounding; singleton/shoulder DM; exact crossings; all 25 rule cells; zero support/ties; seeded replay; conformal k>n; mismatched score versions; and impossible probability/rank inputs.

Security/workflow tests need direct unauthorized ID requests, cross-course evidence, disabled users and old sessions, CSRF, privilege separation, hidden peer scores before review, stale revisions, duplicate requests, atomic batch rollback, malformed upload/JSON, spreadsheet injection, uncontrolled endpoint access, SQL injection attempts and unchanged historical output. Hash chains detect alteration but do not prove immutability against a privileged attacker able to rewrite the whole database. External checkpoints and institution-controlled storage strengthen that claim.

Operational tests need worker kill/recovery, late-worker stale-result rejection, failed model/network/DB, no silent zero mark, retry history, concurrent review/release, pause controls, backup during writes, isolated restore and manifest verification. Performance tests must state hardware, model and batch size; demo latency is not local-LLM latency.

A passing synthetic automated suite demonstrates only the tested implementation behavior. It does not establish all possible use cases, absence of undiscovered defects, model grading validity, academic authorization or production capacity. Deliverables should enumerate implemented, partial, deferred and locally unverified requirements explicitly.

## 9. Revision 1.2 implementation extension record

The earlier sections describe the initial PDF and its prospective requirements. Revision 1.2 adds executable answer PNG/JPEG/PDF intake, original preservation, actual local OCR with human verification, original-page faculty diagram marking, richer rubrics/citation metadata, optional pinned dense/RRF retrieval and semantic advisory, approved exam/course/semester and exam-CO calculations, candidate token access and appeal intake, a controlled local ERP outbox, in-application notifications, MFA and response pagination. These are extensions of the implemented application, not a claim that the initial PDF already contained complete code for them.

Current scope and explicit remaining gaps are authoritative in REQUIREMENTS_TRACEABILITY.md. Current execution evidence is in TEST_RESULTS.md and its named artifacts. The old descriptive statement that an institutional feature requires a contract is satisfied only for the implemented contract: for example, the ERP outbox is not a live VCET ERP connector, exam CO calculation is not PO/PSO attainment, and human diagram marking is not autonomous diagram recognition. The supplied synthetic policy and tests do not establish the institution's official grading regulations or actual-model accuracy.

## 10. Revision 1.3 re-audit — 2026-09-19

This dated update supersedes implementation-status statements in the historical revision 1.2 record above. The initial PDF remains the authoritative proposal; it is not treated as a final implemented specification. Chapter 5 FR-01–FR-22 and UC-01–UC-06 were rechecked against the current source and tests. The expanded operational ledger now contains 126 cases: 104 implemented with local acceptance, five partial, 16 explicitly missing and one external-acceptance case. Every one of the 78 implemented public API actions, 12 CLI commands and 35 reports has a ledger mapping. Coverage is exhaustive against that reviewed source and interface inventory, not a universal claim about every possible use case.

Revision 1.3 adds reasoned package rejection, accountable offline password recovery, faculty assignments/recusals, assessment defect holds and independent investigation, configured PO/PSO/survey and cumulative calculations, versioned reference-label correction and calibration/monitoring advice, plus opt-in HTTPS ERP and SMTP delivery. It also corrects missing/counterfeit database-guard verification, workflow blinding and invalid assignments, stale monitoring denominators, method-specific critical-error interpretation, calibration-content leakage, cumulative repeat-selection ties and transport acknowledgment ambiguity. Official release remains subject to independent faculty review, moderation and separate release.

The recorded software evidence is 550 automated tests without failures, errors or skips and 140 independently read report-format combinations. Actual browser/live-model/VCET academic and destination-integration acceptance remains separate and pending. `REVISION_1_3.md`, `REQUIREMENTS_TRACEABILITY.md`, `USE_CASE_AUDIT.md`, `ACCEPTANCE.md` and `TEST_RESULTS.md` identify current behavior, evidence and residual engineering/institutional dependencies. Adjacent implementation or synthetic tests must not be used to mark the explicitly missing source workflows complete.
