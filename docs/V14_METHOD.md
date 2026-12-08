# v1.4 numerical engine, adaptive evaluation and measured diagnostics

This document describes executable code in `certigrade/fuzzy.py`, `adaptive.py`,
`diagnostics.py` and `engine.py`. It supplements the installation, GUI, governance
and experiment guides. The code is tested against independent arithmetic and
bounded-provider fixtures. These tests do not establish live-model accuracy,
independence of controlled views, or VCET acceptance. The engine produces a
proposal and an audit record; a separate approved governance policy controls
operational routing and publication.

## Reproduce the numerical and controller tests

From the extracted project directory, using the same Python environment as the
application:

```sh
python -m unittest tests.test_engine tests.test_retrieval tests.test_v14_method tests.test_v14_diagnostics tests.test_sync_numerical -v
```

The v1.4-specific tests use explicit synthetic providers and require no model
server. `tests/test_v14_method.py` reproduces the dissertation's two distinct
rule tables, seven macro observations, criterion expectation arithmetic, exact
printed DM propagation and route arithmetic. `tests/test_v14_diagnostics.py`
checks fitted measurement contracts, split leakage, profile pinning, robust
possibility alternatives and offline replay.

The dissertation's printed six-decimal degree vectors and two original rule
tables give **6.72318205204979 / 10**, with fuzzy support **0.607330**. The primary
seven criterion distributions give analytic **6.8275 / 10**; a separately
recorded human correction of criterion C6 to zero gives **6.29125 / 10**.
These are illustrative arithmetic, not measured assessment performance.

The seven original macro observations reproduce the source's approximate CNFN
widths when using the exact empirical-bootstrap standard deviation. A finite
seeded bootstrap is a different estimator and will have small simulation error.
The tests distinguish the exact printed-DM golden from the reconstructed
seven-view golden. The fixture's per-criterion probability vectors were
constructed to recover the printed macro observations; the dissertation does
not supply seven real model response envelopes.

## Ready-to-use seven-view example

`examples/dissertation_package_v14.json` is a complete validated synthetic package
with the seven registered views, original criterion maxima/dimension mapping,
original first-stage and final-stage rule tables, and exact empirical-bootstrap
mode. `examples/dissertation_answer_v14.txt` is an intentionally synthetic input.
Students can run it directly from the project directory:

```python
import json
from pathlib import Path
from certigrade import engine

package = json.loads(Path("examples/dissertation_package_v14.json").read_text())
answer = Path("examples/dissertation_answer_v14.txt").read_text().strip()
engine.validate_package(package)
result = engine.evaluate(package, answer, provider=engine.DemoProvider())
assert len(result["trace"]["judge_runs"]) == 7
assert engine.replay(result)["matches"]
print(result["analytic_mark"], result["fuzzy_mark"], result["route"])
```

This checks seven-view wiring and replay using the explicit lexical demo.
It produces 10/10 for the supplied keyword-only input; that number is not an
academic judgment or the dissertation's 6.7232 worked result. The dissertation's
constructed probability/observation arithmetic is independently reproduced by
`tests.test_v14_method`. Use the separately pinned live provider and approved
real content only after institutional validation. A standalone JSON
`teacher_approved` field never substitutes for application package approval.

## Package configuration and versioned node rules

Existing packages retain the original three-view schedule and single shared
rule table. The following optional package fragment enables all seven frozen
views and the original two-node hierarchy:

```json
{
  "evaluation": {
    "schema_version": 1,
    "views": [
      "criterion-first-v1", "counterexample-first-v1", "evidence-first-v1",
      "rubric-first-v1", "alternative-answer-v1", "mechanism-check-v1",
      "consistency-audit-v1"
    ],
    "adaptive": {"enabled": false}
  },
  "fuzzy": {
    "teacher_approved": true,
    "hierarchy": [["A", "M"], "H"],
    "rule_schema_version": 2,
    "node_rules": {
      "root.L": {
        "version": "original-AM-v1",
        "table": [[0,0,0,1,1],[0,1,1,2,2],[1,2,2,2,3],[2,2,3,3,3],[2,3,3,4,4]]
      },
      "root": {
        "version": "original-KH-v1",
        "table": [[0,0,0,0,1],[0,1,1,1,2],[1,2,2,2,3],[2,2,2,3,3],[2,3,3,4,4]]
      }
    },
    "cnfn_method": "bootstrap",
    "dm_variant": "max_min",
    "n_boot": 1000
  }
}
```

Criteria must actually use dimensions `A`, `M` and `H` for this hierarchy.
A standalone JSON `teacher_approved` value is a numerical research configuration;
it cannot substitute for the application's authenticated package approval.

Internal paths are `root`, `root.L`, `root.R`, and so on. Schema 2 requires an
asset for every internal node, with no extras. Every table is 5 by 5, contains
integer levels 0 through 4, and is monotone along each input. The traversal
records the table, version, digest and all 25 rule activations for every node.
Schema 1 keeps the backward-compatible global `rule_table`. Unknown configuration
keys, floating-point schema versions, duplicate hierarchy leaves, missing nodes
and out-of-order sets are rejected before model calls.

Monotone consequent indices do not guarantee a monotone height-defuzzified
score. The supplied set family with the monotone default table gives normalized
outputs 1/28 and 1/32 for singleton inputs (.16,.11) and (.17,.11), respectively.
The synchronization audit retains this counterexample; it does not change the
inherited method to force a favorable result.

Each criterion may also contain `misconception_ids` (unique string IDs),
`criticality` (`normal` or `critical`), and `source_anchors` objects with exactly
`evidence_id`, `start`, `end`. Offsets refer to the exact package evidence text;
`text[start:end]` must lie in its valid range. These fields accompany the judge
packet. Existing concepts, ordered level descriptors and acceptable alternative
answers remain available. Misconception flags trigger review; the engine never
silently turns a detector flag into a teacher's academic mark deduction.

The analytic scorer converts validated probability values and approved maxima
using `Decimal(str(value))`, computes each ordinal expectation and view mean
with an explicit local context of 50 decimal digits and half-even rounding,
then sums decimal criterion marks. Ambient Decimal precision, rounding and
inexact traps cannot change this arithmetic.
Conversion to binary float occurs at the JSON output boundary. Exact decimal
criterion mark strings and the total are retained in `trace.analytic_decimal`
and checked during replay. Possibility widths and fuzzy propagation use bounded
floating-point arithmetic and declared tolerances. Degree-of-match geometry
uses exact rational values for the validated binary64 vertices, as detailed below.

## Registered possibility and matching alternatives

| `cnfn_method` | Executed construction |
|---|---|
| `bootstrap` | Mean ± twice the sample SD of at least 1,000 seeded bootstrap means. |
| `exact_bootstrap` | Mean ± twice `population_SD(view_values)/sqrt(B)`, the exact empirical-bootstrap mean SD. No random draws. |
| `point` | Singleton at the arithmetic mean. |
| `mean_std` | Mean ± twice sample SD of the observed view values; a sensitivity analysis, not a standard error. |
| `median_mad` | Median ± `2 * 1.4826 * median(abs(value - median))`. |
| `empirical_quantile` | Triangle at empirical 2.5%, 50%, 97.5% quantiles. |
| `empirical_quantile_trapezoid` | Trapezoid at empirical 2.5%, 25%, 75%, 97.5% quantiles. |

All vertices are bounded to [0,1]. Quantiles linearly interpolate at index
`(B-1)*p`. The quantile levels and MAD scaling are explicit implementation
registrations for the source's proposed ablations; they were not selected using
VCET test outcomes. A singleton is valid. Controlled prompts can be correlated:
these possibility widths are diagnostics and are not confidence intervals.

The returned record contains `possibility_vertices`, `shape`, `center`, `mean`,
`method`, original values, and actual `resamples_executed`. `triangle` is null
for a trapezoid. `bootstrap_std` is populated only for bootstrap methods;
`dispersion` identifies the applicable spread for other symmetric methods.
`n_boot` and `seed` preserve supplied configuration, while `seed_used` is null
when no random sampling occurs.

| `dm_variant` | Formula |
|---|---|
| `max_min` | Exact supremum of the pointwise minimum, the registered main method. |
| `fact_normalized` | Exact overlap area divided by possibility/fact area. |
| `set_normalized` | Exact overlap area divided by linguistic-set area. |
| `symmetric_normalized` | Fuzzy Jaccard: overlap / (fact area + set area − overlap). |

The source names a symmetric overlap ablation without specifying its denominator;
the Jaccard definition is therefore a labelled implementation choice. Exact
piecewise-affine intersections support both triangular and trapezoidal facts.
Intersections and lower-envelope integration use exact rational arithmetic on
the supplied binary64 vertices, avoiding cancellation for adjacent vertices.
Ratios are computed before converting output values to JSON floats. A positive
area that underflows at that reporting boundary retains exact fraction strings
and an explicit `area_reporting_underflow` indicator. No numerical grid or
artificial denominator epsilon is used. An area-normalized match with a truly
zero denominator is null and the engine stops with
`numerical_dm_undefined`. A point model should ordinarily use `max_min`.

## Bounded cause-aware execution

A typical adaptive configuration starts with three views and permits at most
two additional frozen views:

```json
{
  "evaluation": {
    "schema_version": 1,
    "views": ["criterion-first-v1", "counterexample-first-v1", "evidence-first-v1"],
    "adaptive": {
      "enabled": true,
      "max_retrieval_retries": 1,
      "max_extra_views": 2,
      "extra_view_ids": ["rubric-first-v1", "mechanism-check-v1"],
      "max_verifier_retries": 1,
      "max_schema_repairs": 0,
      "max_judge_calls": 8,
      "max_total_calls": 32,
      "max_output_tokens": 32768,
      "minimum_lexical_coverage": 0.8,
      "dispersion_threshold": 0.15
    }
  }
}
```

| Observed cause | Permitted bounded action and stopping rule |
|---|---|
| Empty retrieval or lexical concept coverage below threshold | One expansion of `top_k` to `min(10,2*top_k+1)` within the same approved corpus and criterion query; reranking/MMR reruns if enabled. No student answer is inserted into the retrieval query. |
| Unresolved retrieval after expansion | Retain a review packet and hard review flag; retrieval uncertainty never reduces academic criterion marks. |
| Adequate evidence but fewer than two views or maximum criterion SD above threshold | Add the next frozen extra view; check again, stopping when resolved or extras/budget are exhausted. No repeated favorable-output search. |
| One outer JSON Markdown fence | Optional one-time syntax-only fence removal; preserve original raw text and both hashes. No invented field values or changed citation content. |
| Independent verifier returns unknown | At most one separately pinned fallback verifier, if explicitly configured and budgeted. |
| Contradiction, invalid citation, invalid schema, unsupported evidence, injection or model identity failure | Stop machine scoring and return full-review flags. Contradictions are never retried away. |
| Call or token reservation exhausted | Stop before the next provider request and record the budget failure. |

A verifier fallback is optional `adaptive.verifier_fallback` with exactly
`model` and 64-character lowercase `expected_digest`. Semantic verification must
also be enabled. The primary semantic verifier cannot reuse the judge's model
digest. A fallback's weight digest must differ from both the judge and the
initial verifier, even if aliases have different model names. Its outcome
remains in the same trace with the first attempt.

At most seven distinct registered judge views exist. Embedding batches, judges,
rerankers and verifiers share the inference-call budget. Every generation
reserves up to 4,096 output tokens before execution. A configuration can exhaust
its budget even when an unused retry exists; it then escalates rather than
silently exceeding the limit. Identity probes are not inference calls and have
adapter-level network limits. Semantic citation pairs and request sizes have
separate validated limits. Large rubrics may need a smaller citation set or a
question split approved by faculty; no adapter silently truncates an invalid
semantic request.

Reranker admission counts the actual candidate-pool batches before any reranker
generation: at most eight documents, 46,000 raw text/query characters and 48,000
canonical JSON payload characters per batch. The same batching function performs
execution and call counting, including escaping overhead. A failed reservation
records `BudgetExceeded` without partially starting the reranking pool.

`trace.adaptive.events`, `retrieval_attempts`, `semantic_attempts`, and
`trace.adaptive.stop_reason` explain executed branches. Cost records distinguish
reserved upper bounds from provider-reported input/output tokens. Missing token
telemetry is null. Elapsed time is measured for packages with explicit
`evaluation`; legacy configurations preserve deterministic null timing records.
HTTP identity probes, monetary charges and unreported hidden provider operations
are not fabricated into these measurements.

## Observe first; never fill missing diagnostics with favorable constants

Without a `diagnostic_reference`, the engine computes lexical coverage, view
stability, maximum criterion dispersion, normalized predictive entropy, exact
citation presence, contradiction-free observation fraction, fuzzy margin and
analytic–fuzzy gap. Verifier advice is labelled advisory. Semantic grounding,
OOD risk and composite c0 remain null when their measured prerequisites are
absent. Future human marks and adjudication outcomes are never online features.

A complete optional profile executes the raw formula:

`c0 = (.30*D + .20*R + .20*G + .15*S + .10*margin + .05*F) * (1-O)`

D is raw fuzzy support; with at least two views, S is
`1-min(1,2*maximum_criterion_population_SD)`; otherwise S is null.
F is the observed contradiction-free fraction. R, G and O come only from the
frozen measurement assets below, or a registered local measurement provider.
This formula is not calibrated acceptability, and it does not alter marks.
The illustrative source's `.700770635` scalar is separately tested from its
constructed component values; it is not injected into runtime observations.

All present components must still be finite unit values when another component
is unavailable. Missingness cannot conceal malformed observations.

### Build a profile using the Python API

The workflow is: freeze the package; collect independently authorized past
training/reference measurements; fit each asset; fit/evaluate downstream
calibration on disjoint partitions; approve the application policy separately.
Save the resulting profile in the package's advanced `diagnostic_reference`
JSON field before package approval. Any question, criterion, evidence, exam date,
retrieval configuration or verifier change invalidates its scope. Execution IDs
and correlation IDs do not enter this scope.

```python
import json
from certigrade.diagnostics import (
    diagnostic_scope, fit_ood_reference, fit_grounding_reference,
    build_retrieval_reference, build_diagnostic_reference,
)

# These input files contain YOUR documented past measurements, not test fixtures.
package = json.load(open("frozen_package.json", encoding="utf-8"))
train_texts = json.load(open("train_texts.json", encoding="utf-8"))
ground_train = json.load(open("grounding_train.json", encoding="utf-8"))
ground_validation = json.load(open("grounding_validation.json", encoding="utf-8"))
relevance = json.load(open("retrieval_reference_criteria.json", encoding="utf-8"))
scope = diagnostic_scope(package)
lexical = fit_ood_reference(train_texts, scope, version="course-lexical-1")
grounding = fit_grounding_reference(
    ground_train, ground_validation, scope,
    package["semantic_verification"]["expected_digest"],
    version="course-support-1",
    validation_reference="Documented independent annotation protocol and held-out report ID",
)
retrieval = build_retrieval_reference(
    package, relevance,
    validation_reference="Documented teacher relevance/anchor/source-quality report ID",
)
package["diagnostic_reference"] = build_diagnostic_reference(
    package, ood_reference=lexical, grounding_reference=grounding,
    retrieval_reference=retrieval, version="course-diagnostics-1",
)
with open("package_with_diagnostics.json", "w", encoding="utf-8") as stream:
    json.dump(package, stream, ensure_ascii=False, indent=2, allow_nan=False)
```

The data files above must have these exact row contracts:

| Input | Contract |
|---|---|
| `train_texts.json` | Array of 5–10,000 objects `{ "id": "opaque-ID", "split": "train", "text": "past response text" }`; unique IDs and text hashes. Test and validation text are rejected. |
| `grounding_train.json` | At least 10 objects `{ "id": "pair-ID", "group_id": "independent-group-ID", "pair_sha256": "64 lowercase hex digits", "split": "train", "verdict": "entailed", "supported": true }`. |
| `grounding_validation.json` | Same contract with `split: "validation"`; IDs, pair hashes and groups must be disjoint from training. |
| `verdict` / `supported` | Verdict is `entailed`, `contradicted` or `unknown`; `supported` is an independently adjudicated boolean, never the verifier's self-label. Both label classes must occur in each split. |
| `retrieval_reference_criteria.json` | Object keyed by every criterion ID, as described next. |

Five training observations per used verdict bin are only a technical minimum.
They are not an adequate sample-size recommendation or evidence of acceptable
precision. The fitted profile retains label rows with hashes and opaque IDs,
counts and held-out Brier score, allowing validation to recompute the mapping.
Do not place names, roll numbers or protected demographic attributes in IDs.
The profile contains past labels, so use the application's staff-only package
administration and appropriate course access controls.

For each criterion, the retrieval reference object has exactly:

```json
{
  "relevance": {"E1": 3, "E2": 0},
  "concept_anchors": {
    "essential concept 1": [{"evidence_id": "E1", "start": 0, "end": 40}],
    "essential concept 2": []
  },
  "source_quality": {"E1": 0.95, "E2": 0.80}
}
```

Use actual IDs, exact valid offsets and every actual essential concept. Relevance
and quality must name every package evidence ID. Relevance is an independently
authored integer grade 0–3. `source_quality` is an independently documented unit
measurement of authority/integrity/OCR suitability; the software cannot infer
that score from a document title. Empty concept-anchor lists explicitly record
missing support. Runtime R uses `.4*nDCG + .4*anchored_coverage + .2*source_quality`,
then weights criteria by maximum marks. nDCG uses the package's frozen `top_k`
(default 5), including unreturned relevant ranks in IDCG and excluding expired
or future evidence. It is measurable here because teacher gold relevance is
provided; normal online retrieval has no fabricated nDCG.

G maps independently pinned verifier verdicts through past TRAIN support rates,
whose Brier score is measured on disjoint VALIDATION pairs. Scores average pairs
within each criterion, then weight criteria by maximum mark. A model mismatch,
empty claim/premise, missing bin, or current pair appearing in fitting/validation
records leaves G null. A distinct model is necessary for separate verification
but does not establish statistical independence or academic reliability.

O uses TRAIN-only TF-IDF cosine distance from the normalized training centroid.
It records the distance, unseen-token fraction, sample count and empirical
midrank percentile of the reference distances. This is explicitly a **lexical
shift proxy, not a true probability of being out of distribution**. A current
answer equal to a training text cannot masquerade as a new observation and
leaves O null. The profile stores a vocabulary, normalized vectors and text
hashes rather than training text. An empty-token answer also leaves O null.
When this proxy fills O, the c0 record prominently states that interpretation;
external validation must assess whether this chosen diagnostic is useful.

A missing part produces `diagnostic_reference_incomplete`, null c0 and the exact
missing component names. It does not lower academic marks. An invalid digest,
wrong scope or malformed measurement contract fails the engine gate. Digests
establish integrity and replay consistency; authenticated application approval,
independent labels and empirical validity are separate requirements.

### Inject a different measured diagnostic without changing model adapters

`build_diagnostic_reference(..., provider=spec)` accepts a pure-local, versioned
measurement implementation for any nonempty subset of R, G, O. It cannot overlap
built-in fields. Its specification has exactly `id`, `version`, `asset_sha256`,
`fields` (a dictionary of signal names to precise measurement meanings), and
`validation_reference`. Pass an object as `evaluate(..., diagnostic_provider=x)`
whose `metadata` is exactly the first three identity fields and whose
`measure(request)` returns:

```json
{
  "schema_version": 1,
  "signals": {"O": 0.23},
  "evidence": {
    "O": {
      "measurement_sha256": "64 lowercase hex digits",
      "sample_count": 120,
      "note": "Frozen measurement source, computation and uncertainty interpretation"
    }
  }
}
```

Every registered field must appear, with a finite unit value or explicit null
and its evidence record. The numerical adapter must not make network/model
calls; those belong in separately budgeted engine adapters. Its request contains
only the present answer, frozen profile/scope, retrieval, observed judge outputs,
fuzzy result, criteria and optional verifier output. It contains no future human
review labels. The trace binds input, asset, evidence and output hashes; replay
uses the stored output without invoking the provider. This interface does not
certify an arbitrary supplied measurement: its declared validation and approved
use must be assessed independently.

## Routing, provenance and replay

`adaptive.route_policy` validates probability/interval inputs and applies hard
flags before numerical thresholds. A missing valid calibration, boundary-crossing
interval (including equality), hard risk flag, or missing institutional authority
requires human review. Human-reference ambiguity routes to two-marker
adjudication. The illustrative .70/.85 thresholds are configurable engineering
hypotheses; the helper never releases a result and always returns
`auto_release: false`. The application's selective-governance implementation
owns actual approved policy decisions, audit assignment and release authority.

`engine.evaluate` retains its existing arguments and adds optional
`reranker_provider`, `fallback_semantic_provider` and `diagnostic_provider` keyword
adapters. `engine.replay(saved_result)` requires the same archived engine code,
package/configuration/assets and complete accepted structured outputs. It makes
no model calls, reruns retrieval/postprocessing and numeric decisions from saved
integration data, and compares diagnostics, fuzzy arithmetic, flags, stopping
branches and cost reservations. It checks stored measurement and adaptive hashes;
timing and actual provider token telemetry are retained but not remeasured.

The code digest includes engine, fuzzy, adaptive, diagnostics and retrieval modules. Package
configuration binds the diagnostic profile and selected rule/method assets.
`manifest.execution_context` preserves parent job ID, response ID, attempt and
correlation ID, while these ephemeral fields stay outside the calibration
configuration digest. Existing approved source-package digests and append-only
application audit records provide the other provenance layers.
