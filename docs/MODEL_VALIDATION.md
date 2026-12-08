> Historical foundation document retained from version 1.3. Read STUDENT_IMPLEMENTATION_V14.md and DISSERTATION_TRACEABILITY_V14.md for version 1.4 changes and current verification.

# Local model, retrieval and semantic verification guide

This extension adds working local Ollama adapters for dense embeddings, hybrid retrieval and citation-level semantic verification. The application continues to require two independent markers, moderation and authorised release. Optional model checks are advisory; no model result, cosine similarity or fuzzy rule support is a validated probability that an academic mark is correct.

The supplied `artifacts/live_model_probe.json` records the actual probe made in this build environment. The local Ollama endpoint was unavailable. It is a failed probe, not a fabricated pass. Automated tests use deterministic local HTTP fixtures and explicitly labelled fake vectors/verdicts to test transport and decision rules. Students must run the live probe on the installed VCET workstation before conducting the faculty-labelled acceptance study.

## 1. Software and model preparation

1. Complete the main README installation and create an isolated demonstration database.
2. Install Ollama using its official installation instructions on the same host as the application worker. This integration accepts only an HTTP loopback origin, normally `http://127.0.0.1:11434`. It rejects external hosts, URL credentials, paths, query strings, redirects and inherited HTTP proxies.
3. Install a text judge model capable of structured JSON output, an embedding model and, if required, a vision-capable model. Model weights are external dependencies and are not embedded in this source archive. Select and document versions that fit the available workstation; obtain the appropriate model licence and institutional approval.
4. Inventory the installed names and digests. A name/tag alone is not the approved version. Obtain the exact 64-character lowercase digest from the local inventory:

```bash
python -c "import json,urllib.request;print(json.dumps(json.load(urllib.request.urlopen('http://127.0.0.1:11434/api/tags')),indent=2))"
```

5. Record the installed model name, digest, licence, quantisation, available RAM/VRAM and model installation date in the acceptance evidence. Do not edit a recorded digest to make a mismatch disappear; create and approve a new package revision when changing an academic model configuration.
6. Set the worker environment. The following names/digest are placeholders that must be replaced with the actual inventory values. Use the Windows or Linux environment syntax in the main handbook.

```bash
export CERTIGRADE_PROVIDER=ollama
export CERTIGRADE_OLLAMA_URL=http://127.0.0.1:11434
export CERTIGRADE_OLLAMA_MODEL=INSTALLED_JUDGE_MODEL
export CERTIGRADE_OLLAMA_EXPECTED_DIGEST=ACTUAL_64_CHARACTER_DIGEST
export CERTIGRADE_OLLAMA_TIMEOUT=30
```

`CERTIGRADE_OLLAMA_TIMEOUT` must be between 1 and 60 seconds per request. The worker and HTTP service should run separately as described in OPERATIONS.md. A model timeout produces an inspectable failed advisory result; it does not invent a mark or auto-release an assessment.

## 2. Approved package options

Owners configure these fields in the package editor's advanced JSON. Another authorised person approves the immutable package revision. Existing packages with no extension fields continue to use BM25 lexical retrieval and no semantic verifier.

A complete optional retrieval object is:

```json
{
  "mode": "hybrid",
  "top_k": 5,
  "embedding_model": "INSTALLED_EMBEDDING_MODEL",
  "embedding_digest": "ACTUAL_64_CHARACTER_LOWERCASE_SHA256_DIGEST",
  "rrf_k": 60,
  "min_cosine": 0
}
```

Store that object as the package's `retrieval` field. Its digest placeholder is intentionally not valid; substitute the installed digest. To use the default lexical mode explicitly, use `{"mode":"bm25","top_k":5}` without embedding fields.

| Field | Accepted value | Meaning |
|---|---|---|
| mode | bm25 or hybrid | Lexical retrieval alone, or lexical plus local dense retrieval |
| top_k | Integer 1–10 | Maximum retrieved evidence records per criterion |
| embedding_model | Installed model name | Required in hybrid mode |
| embedding_digest | Exact 64 lowercase hexadecimal characters | Approved installed model fingerprint |
| rrf_k | Integer 1–100, default 60 | Reciprocal-rank-fusion smoothing constant |
| min_cosine | Finite number −1 through 1, default 0 | Minimum cosine for the dense ranking only |

Retrieval searches only evidence in the approved question package. A source effective after the examination date is excluded before embedding, ranking and judge prompting. No website, filesystem, other course or future source is searched. Citation metadata is descriptive and does not cause URL fetching.

For each criterion, lexical ranking uses the question, criterion label and concept list. Dense retrieval embeds the same query and eligible evidence text. The fused score of source d is the sum of `1/(rrf_k + rank)` over the lexical and dense rankings in which d appears; ranks start at 1. Positive lexical scores are used. Dense scores must meet `min_cosine`. Sources with the same fused score sort by source ID. A source can be selected through either ranking. Scores express retrieval order, not academic correctness.

For example, with k=60 and rankings lexical=[A,B], dense=[B,C], A scores 1/61, B scores 1/62+1/61 and C scores 1/62. B ranks first. The test suite checks this arithmetic independently.

Embedding requests use `/api/embed` with `truncate:false`, so oversized model contexts fail explicitly. The application allows at most 132 inputs, 20,000 characters per input, 300,000 characters across the operation, batches of at most eight inputs, and finite nonzero vectors of a consistent dimension from 2 through 4,096. Input exceeding these limits requires smaller approved evidence chunks or BM25 mode; it is never silently truncated. The model inventory digest is verified before and after embedding.

## 3. Citation semantic verification

An optional package field `semantic_verification` enables a separate structured local-model check:

```json
{
  "enabled": true,
  "model": "INSTALLED_SEMANTIC_MODEL",
  "expected_digest": "ACTUAL_64_CHARACTER_LOWERCASE_SHA256_DIGEST",
  "max_pairs": 24
}
```

The verifier receives the exact cited source span as the premise, the exact cited student span as the claim, and the rubric criterion. It does not receive unrestricted external knowledge or tool access. Duplicate pairs across the three judge views are collapsed using their content digest. The result must contain every pair ID once, no extra fields, a reason of at most 1,000 characters and exactly one of `entailed`, `contradicted` or `unknown`. Empty premises or claims must remain unknown.

| Outcome | Application behaviour |
|---|---|
| Every pair entailed | Retain advisory scores; continue the mandatory full human workflow |
| Any contradicted pair | Withhold all aggregate machine marks; flag the contradiction for teachers |
| Any unknown pair | Withhold all aggregate machine marks; request full human review |
| More than max_pairs, or context above 48,000 characters | Stop automated scoring; do not sample or silently truncate citations |
| Wrong model, changed digest, malformed output or network failure | Stop automated scoring and preserve failure diagnostics |

The maximum configured pair count is 24. Claims and cited passages are combined per criterion and per judge view before duplicate removal. This deliberately conservative check may withhold marks for fragmentary phrases or large answers. Teachers can grade those responses normally. An entailed result is a model opinion, not independent proof or academic acceptance.

Do not enable this option merely to make a completeness checklist green. First run the known-fact live probes and then the faculty-labelled study. The original engine result remains uncalibrated. Version 1.3 separately implements approved, reference-bound advice through the Governance module: eligible results can receive an estimated acceptable-event probability and conformal interval only after the exact artifact is registered and independently approved. Fitting an offline isotonic/conformal file does not activate it, import it into governance or change an official mark. Follow [GOVERNANCE.md](GOVERNANCE.md) for the complete contract.

## 4. Rich rubric and source metadata

Each criterion may additionally contain:

```json
{
  "level_descriptors": [
    "No relevant support",
    "A relevant fact with a substantial misconception",
    "Partly correct explanation with omissions",
    "Mostly complete and correct explanation",
    "Complete and correct explanation supported by an example"
  ],
  "acceptable_alternatives": ["A correct equivalent transaction example is acceptable"],
  "critical_errors": ["Claims that partial completion is atomic"]
}
```

Descriptors correspond in order to normalized levels 0, 0.25, 0.5, 0.75 and 1. Exactly five nonempty strings are required, each at most 2,000 characters. Alternatives and critical errors allow up to 40 strings each, with the same length limit. Critical errors remain teacher-visible evidence; they do not trigger an unapproved automatic mark cap.

Each evidence record may contain a `citation_metadata` object with any of `author`, `title`, `uri`, `locator`, `version` and `license`. Each supplied value must be a nonempty string of at most 1,000 characters. Unknown metadata keys are rejected. This metadata accompanies retrieved citations and is included in the immutable package provenance.

## 5. Run the actual live harness

Replace all uppercase placeholders before running the following command as one line:

```bash
python tools/verify_live_model.py --model INSTALLED_JUDGE_MODEL --expected-digest JUDGE_DIGEST --embedding-model INSTALLED_EMBEDDING_MODEL --embedding-digest EMBEDDING_DIGEST --semantic-model INSTALLED_SEMANTIC_MODEL --semantic-digest SEMANTIC_DIGEST --out artifacts/live_model_probe.json
```

The harness makes actual HTTP requests. It inventories and checks the model, verifies a structured generation result, runs the full three-view judge on a synthetic transaction question, replays its recorded trace offline, obtains embeddings and checks known supporting/contradicting citation pairs. It records tool/engine hashes, versions, times, response envelopes and errors. Any required check failing returns process exit code 1. There is no demo fallback.

Optional vision transport can be tested by adding:

```bash
--vision-model INSTALLED_VISION_MODEL --vision-digest VISION_DIGEST --vision-image samples/diagram.png
```

Provide a real local PNG/JPEG no larger than 500,000 bytes. This asks the model for a bounded diagram description and records the image hash. It tests image transport and schema support; it does not demonstrate correct diagram grading. The diagram workflow in the application uses the preserved image and faculty review. Do not interpret a successful description request as recognition accuracy.

A passing software probe still sets `academic_acceptance:false`. The VCET acceptance study must use authorised, pseudonymised, faculty-labelled responses with independent student groups for calibration and evaluation, subject-appropriate error tolerances and faculty review of adverse cases. Record the installed digest and approved package for every study. The source-code archive supplies the implementation and experiments; it cannot supply institutional decisions or real student labels that have not been collected.

## 6. Replay and regression checks

```bash
python -m unittest tests.test_engine tests.test_retrieval -v
```

Hybrid records contain the input/configuration hash, exact model pin, numeric vectors and vector-trace hash. Semantic records retain the paired spans, schema/policy-bound input hash, verdicts and trace hash. Offline replay reconstructs rankings and scores from these saved records and never requests a model. Changing the question, model pin, vectors, verdicts, schema configuration or engine source is detected as a mismatch, refusal or non-replayable trace. Retain the archived engine version when replaying a result created before an upgrade. A hash detects inconsistency; it is not a signature proving who produced an independently edited file. Operational records remain protected by database permissions and the application audit chain.

The tests cover RRF arithmetic and ties; dense retrieval without lexical overlap; source/date boundaries; strict options and rich metadata; vector length, finiteness and zero norms; batching; wrong model and digest drift; semantic unknown/contradiction/failure; pair limits; retained malformed output; deterministic replay and tampering; and refusal of external endpoints. These are implementation tests, not exhaustive proofs of model correctness.

## 7. Governed advice after real-model validation

Version 1.3 supplies the governance implementation needed to connect an approved reference cohort to later model results. The operational sequence is: obtain successful pinned-model results; complete two blind faculty marks and separate adjudication; import target-specific reference labels; independently approve them; register an immutable server-fitted artifact; have a separate moderator approve it; then explicitly request advice for a held-out response. Exact package, model, engine and configuration bindings must agree. No default or synthetic calibration asset is preapproved.

The standalone experiment toolkit and the application serve different records. An offline frozen JSON artifact protects a research run and its dataset. An application artifact is generated from approved database references, carries independent approval and suspension history, and is checked against the current response. The application never executes an imported pickle or assumes that an arbitrary calibration JSON has been validated. Use [EXPERIMENTS.md](EXPERIMENTS.md) for locked research comparisons and [GOVERNANCE.md](GOVERNANCE.md) for registered advice and monitoring.

A valid advice result can say ACCEPT or QUICK_VERIFY, but its official route remains FULL_REVIEW and automatic release remains false. The recorded quick check is a separate owner's advisory task, not a substitute for either independent faculty marker. Missing/stale references, provenance mismatch, critical/safety flags, diagram/mixed originals and suspended assets withhold that advice. The model output alone cannot establish representativeness, exchangeability or institutionally approved error thresholds.

Use labeled monitoring windows to record error and coverage with their actual denominators. Valid threshold breaches suspend the artifact and optionally pause the course according to its independently approved configuration. Small or incomplete windows cannot fabricate a pass, rate or automatic pause. A correction/appeal can make prior evidence stale; inspect availability and current-reference flags before interpreting reports.

The local live-model probe and VCET acceptance study remain separate gates. A passing program test, a registered artifact, an independent software approval or a transport receipt does not constitute faculty acceptance. Faculty allocation/recusal and source-correction issues are implemented in [WORKFLOW.md](WORKFLOW.md); PO/PSO and cumulative policies in [ACADEMIC.md](ACADEMIC.md); explicit outbound adapters in [DELIVERY.md](DELIVERY.md). These modules do not make an unvalidated model suitable for academic decisions.

## 8. Official API references

Ollama accepts text or an array at the embedding endpoint and supports rejecting oversized inputs with `truncate:false`. See [Generate embeddings](https://docs.ollama.com/api/embed).

The local chat API supports structured output through `format`, and its responses expose completion state and assistant content. See [Generate a chat message](https://docs.ollama.com/api/chat) and [Structured outputs](https://docs.ollama.com/capabilities/structured-outputs).

Model identity is obtained from the inventory name and digest. See [List local models](https://docs.ollama.com/api/tags). These references were checked on 19 September 2026; the acceptance artifact captures the actual installed service behaviour.
