# v1.4 curriculum sources and retrieval governance

This module implements bounded source ingestion, immutable anchored chunks, independent approval, explicit gold retrieval evaluation and one active package per logical assessment question. Faculty still decide whether the reference material, relevance labels, rubric and released marks are academically correct. Automated test results are not evidence of model accuracy on VCET examination scripts.

## Installation and dependencies

Use the project's v1.4 installation instructions and install its pinned `requirements.txt`. The application uses its existing SQLite database and same authenticated GUI; no separate vector database or hosted service is required. Python's standard library extracts UTF-8 text and DOCX main-document paragraphs. PDF text extraction requires the `pdfinfo` and `pdftotext` programs from Poppler. Scanned PDF fallback additionally requires `pdftoppm`, Tesseract and the selected language packs, as described in the original-answer OCR installation guide. On the documented Debian/Ubuntu host, install `poppler-utils`, `tesseract-ocr` and `tesseract-ocr-eng`. Additional languages must actually be installed before selecting them.

BM25, lexical reranking and token-Jaccard MMR run locally without a model. Dense/hybrid retrieval requires a local embedding model. The Ollama reranker requires a locally installed text model that supports the structured response contract. Use the existing loopback Ollama configuration and record the exact 64-character lowercase SHA-256 model inventory digest; a model name alone is not a pin. No model weights are bundled and the tests do not claim that a particular model has passed VCET academic acceptance.

Run `python -m unittest tests.test_curriculum_v14 tests.test_retrieval -v` from the project directory. These tests include real Poppler extraction and a local HTTP protocol fixture for the actual reranker adapter. The fixture validates networking, schemas, batching and pin drift; it is not a live-model quality study.

## Student and faculty GUI procedure

1. An administrator creates the course and explicit memberships. Use separate owner and moderator accounts. Technical administrators cannot approve academic source material merely because they administer the host.
2. As the course owner, open **Curriculum sources → Register source version**. Choose the course, stable source key, title, version label and source file. Supply a rights basis and a concrete rights reference, confirm reproduction and assessment-use authority, choose an access class and enter an inclusive effective interval. Add optional module/CO/concept tags. Select OCR only when needed for PDF pages without extractable text.
3. Inspect the registered original and every chunk. Verify paragraph/page anchor, character offsets and text against the original. A document containing incorrect OCR or omitted important material must be corrected outside the immutable record and registered as a new source version. Approval does not repair extraction automatically.
4. A different moderator opens **Inspect source → Approve source and extraction**, checks both explicit confirmations and records the review reason. Approval alone does not activate the source.
5. The owner opens **Author or revise gold set**. Replace the example questions with actual faculty retrieval questions. For **each** question, assign every displayed chunk key a relevance grade: `0` irrelevant, `1` marginal, `2` relevant, `3` highly relevant. At least one positive judgment is required for every question. Set `judgments_complete` to `true` only after judging the whole source pool. The zero-filled GUI template is deliberately invalid until completed.
6. Choose the retrieval settings and minimum acceptable recall, reciprocal rank and nDCG, with a declared minimum query count. These thresholds are a local validation policy, not a scientifically established default. A different moderator reviews the actual labels, query coverage and thresholds and chooses **Approve gold set**.
7. The owner or moderator chooses **Run approved retrieval gate**. Inspect every query result and the recorded ranking. Every query must meet every threshold; high averages cannot hide a failing query. Execution failures are retained as failed runs with null metrics, never fabricated zero accuracy or successful validation. Only after a passed current gate choose **Activate source** and record a reason.
8. For an active course-access source, choose **Build package binding**. Enter the examination date, selected chunk keys and a stable logical assessment question key such as `2026-SEM3-IA1-Q1`. The examination must lie within every selected source's inclusive interval. Copy the generated `curriculum` and `retrieval` keys into **Question packages → Model configuration (JSON, optional)**, merging them with any existing semantic/evaluation settings. The server reconstructs the canonical reference evidence. Do not alter manifest hashes or put the binding in the evidence text box.
9. Complete the question, rubric, maximum mark, CO/Bloom metadata and package version. Save the draft. A different moderator inspects and approves that exact package. A package referencing several sources may contain up to 100 selected chunks; every source must be active and use compatible approved retrieval settings. Advanced users can combine source references in the same `curriculum.sources` array. The ordinary binding helper builds one source reference at a time.
10. Open **Curriculum sources → Governed assessment package activation → Package gold gate** for the approved package. As owner, choose **Author or revise package gold**. Label **every evidence ID in the actual combined package pool** for each actual faculty query. The identifiers now look like `S12_C0001`, not just `C0001`. A source-only gold set does not establish relevance for the combined package. Keep the approved package retrieval configuration unchanged.
11. A different moderator chooses **Approve package gold**. The owner or moderator runs **Run combined-package gate**. Inspect the complete rankings and metrics. This gate hashes the exact approved package and full selected pool; partial labels, stale packages and changed configurations are rejected.
12. The moderator chooses **Activate package** with a reason. Only one package version is active per course and logical assessment key. Activating a replacement preserves the previous version and its history but blocks new submissions/evaluations against that old version. Different questions must use different keys.
13. The operator can now submit against the active package and follow the normal review workflow. Submission, job admission and worker boundaries enforce current source and package gates. Faculty review and release controls remain in force.
14. In **Reports & exports**, select **Curriculum register** or **Curriculum retrieval tests** and the authorized course. Use the standard application report export buttons. The retrieval report distinguishes source runs from combined-package runs and includes retained failed runs. Review the actual query labels and full traces in the corresponding source/package dialog.

## Complete illustrative gold configuration

For a source consisting of exactly one chunk `C0001` whose entire text is `Atomicity means all or nothing.`, the following is a structurally valid, intentionally small teaching example. The single query is not a sufficient real-course validation study. For real material, faculty must write a representative approved query set and judge all chunks. Replace `C0001` with the exact selected package evidence ID, for example `S12_C0001`, when authoring the corresponding one-chunk combined-package gold set.

```json
{
  "queries": [
    {
      "id": "G1",
      "query": "Atomicity all or nothing",
      "relevance": {"C0001": 3}
    }
  ],
  "retrieval": {"mode": "bm25", "top_k": 5},
  "thresholds": {
    "min_recall": 0.8,
    "min_mrr": 0.8,
    "min_ndcg": 0.8,
    "min_queries": 1
  },
  "judgments_complete": true
}
```

For two selected chunks, each query must explicitly contain both keys, including an explicit `0` if the faculty judge the second chunk irrelevant. Missing labels are rejected. nDCG uses graded gain `2^relevance - 1`, logarithmic rank discount and the ideal ranking of the **fully judged frozen pool**. Recall counts retrieved positive-label chunks divided by all positive-label chunks. MRR is the reciprocal rank of the first positive-label result. These metrics belong only to those labeled gold queries; unseen student answers are never assigned an invented gold nDCG.

## Retrieval settings and replay

`retrieval.mode` accepts `bm25`, `dense` or `hybrid`. Dense mode ranks actual cosine similarities from pinned local embeddings; hybrid mode combines lexical and dense rankings using reciprocal-rank fusion. `top_k` is 1–10; `candidate_k` is between `top_k` and 100, default 100. The optional `rrf_k` is 1–100 and `min_cosine` is finite in [-1,1]. Dense/hybrid settings require both `embedding_model` and `embedding_digest`.

Optional reranking:

```json
{
  "mode": "bm25",
  "top_k": 5,
  "candidate_k": 40,
  "reranker": {"mode": "lexical"},
  "mmr": {"enabled": true, "lambda": 0.7}
}
```

The lexical reranker is explicitly a deterministic query-token coverage baseline. It is not a semantic entailment model. For actual local model reranking use `"reranker":{"mode":"ollama","model":"YOUR_INSTALLED_MODEL","expected_digest":"YOUR_ACTUAL_64_CHARACTER_LOWERCASE_SHA256"}`; replace both placeholders with the installed and independently approved values. The adapter sends real loopback structured chat requests in batches of at most eight candidates, checks exact IDs and finite 0–1 relevance scores, rejects omissions/duplicates, and checks the model pin before and after the operation. A model reranking score is advisory relevance, not a student mark.

MMR balances normalized nonnegative relevance against maximum token-Jaccard overlap with already selected passages. `lambda` is finite in [0,1], default 0.7. This implementation explicitly uses lexical token overlap for redundancy and does not claim an embedding-based MMR similarity. Stable evidence-ID tie breaking makes the selection reproducible. Disabling reranking uses `{"mode":"none"}`; disabling MMR uses `{"enabled":false}` or omission.

The retrieval trace records the candidate IDs, returned relevance scores/reasons, selected IDs, MMR decisions, configuration/input digest and model identity. Replay consumes the saved vectors and reranking scores without a network call, reconstructs the selections and rejects altered traces. Package gold evaluates the approved initial retrieval configuration. If the assessment controller performs a bounded adaptive expansion, its expanded attempt and settings are recorded separately; the initial gold score is not relabeled as a measured score for that expanded online query.

## Data model and API

The extension adds eleven append-only tables to the existing database:

| Table | Retained record |
|---|---|
| `curriculum_sources` | Original bytes, course, stable key/version, declared rights/access, dates, parser and content hashes |
| `curriculum_chunks` | Ordered immutable text, source-local key, anchor, exact offsets, tags and hash |
| `curriculum_source_approvals` | Independent source accuracy/rights approval |
| `curriculum_gold_sets` | Versioned complete source-pool labels, retrieval configuration and thresholds |
| `curriculum_gold_approvals` | Independent source gold approval |
| `curriculum_gold_runs` | Source retrieval traces, actual metrics, failure records and digest |
| `curriculum_source_events` | Source activation, suspension and retirement history |
| `curriculum_package_gold_sets` | Complete combined-pool labels bound to an exact package hash |
| `curriculum_package_gold_approvals` | Independent combined-package gold approval |
| `curriculum_package_gold_runs` | Actual combined-package rankings, metrics and failures |
| `curriculum_package_activations` | Active/retired package projection history, logical key and passed package gold run |

Sources, chunks, approvals, gold sets, runs and lifecycle events have database update/delete guards. A new gold version is a new row, not an edit. Current status is derived from retained records. Original and chunk hashes are checked before approval, download, binding and live package use. These application/database guards do not claim protection from a malicious host administrator who can replace the database and application.

All actions use the existing authenticated same-origin `/api/<action>` contract and CSRF protection; authenticated role plus explicit course membership are checked server-side. Source parsing and model/gold execution run outside SQLite write transactions, with authorization and immutable inputs rechecked before commit.

| Action | Authorized role and purpose |
|---|---|
| `curriculum_upload` | Owner: register immutable source version; long action |
| `curriculum_download` | Authorized course content reader: exact original bytes, MIME type and SHA-256 |
| `curriculum_source_approve` | Independent moderator: approve original/chunks and rights |
| `curriculum_gold_save` | Owner: save complete source gold labels/configuration |
| `curriculum_gold_approve` | Independent moderator: approve latest source gold set |
| `curriculum_gold_run` | Owner/moderator: run approved source gate; long action |
| `curriculum_source_status` | Owner/moderator: active/suspended/retired with reason and expected event ID |
| `curriculum_bind_preview` | Owner/moderator: reconstruct canonical selected evidence and binding |
| `curriculum_package_gold_save` | Owner: save complete gold set for independently approved bound package |
| `curriculum_package_gold_approve` | Independent moderator: approve latest exact-package gold set |
| `curriculum_package_gold_run` | Owner/moderator: run exact combined-package gate; long action |
| `curriculum_package_activate` | Independent moderator: activate or retire with expected activation ID and reason |

Package gold save accepts `package_id`, `version_label`, and `config` in the exact illustrated shape with package evidence IDs. Approval accepts `package_id`, `gold_id`, and `reason`. Running accepts `package_id`. Activation accepts `package_id`, `status` (`active` or `retired`), `reason`, and `expected_activation_id` (`0` when no earlier activation exists). Source actions use `source_id`; source approval additionally requires both `rights_checked:true` and `original_and_chunks_checked:true`. Source status uses `expected_event_id`. The GUI supplies current IDs; stale dialogs fail with a refresh conflict instead of overwriting another actor's decision.

`curriculum_register` is available to owner, operator, reviewer, moderator, release, analyst and auditor within their courses. `curriculum_retrieval_tests` is available to owner, moderator, analyst and auditor. Reports contain metadata and measured retrieval metrics, not original source text. Report requests are audited. The content download and binding preview endpoints are read-only and do not themselves append an audit event.

## Boundaries, correction and recovery

- Uploads are at most 8 MiB server-side (the GUI conservatively caps at 8 MB); PDF sources have 1–10 pages; extracted text totals at most 200,000 characters; chunks normally contain at most 2,000 characters with exact original-segment offsets; a source has 1–100 chunks. Gold sets have 1–20 queries. Split larger course packs into separately versioned sources.
- TXT must be UTF-8. DOCX extraction covers main-document paragraphs and table text. Images, headers and footnotes are not silently claimed as extracted material; supply separate reviewed sources when needed. Formula and diagram semantics require faculty inspection. PDF OCR processes only pages lacking text; a partially textual page may still contain an important diagram and must be checked against the original.
- Rights are explicit faculty declarations, not automated legal determinations. `course` permits content to authorized course staff and package binding. `faculty_restricted` permits content to owner/reviewer/moderator/release and blocks copying into general assessment packages. Analysts/operators/auditors cannot read restricted source text, originals or gold traces containing that text. Recording a license basis does not itself grant external redistribution permission; evidence archive permissions remain a separate workflow.
- Two active versions of the same course/source key cannot have overlapping inclusive dates. Nonoverlapping historical/future intervals may both be active. A retired source cannot be reactivated; register a new version. Suspended sources may be reactivated after current approvals/gates and a recorded reason.
- New source gold or package gold immediately makes the older gate ineligible. A failed rerun also blocks eligibility. Passing a new source gate changes its run identity and requires explicit source reactivation, which rechecks overlapping active versions: affected packages must be reconstructed and independently approved as new versions. Passing a new package gate requires package reactivation. Retained historical packages/results remain readable.
- Legacy packages without a `curriculum` binding retain their previous behavior for migration compatibility. This is deliberate and visible, not a claim that historic packages passed the new gates. For deployment requiring mandatory curriculum governance, migrate the live assessment packages and operate only their activated governed versions.
- The frozen package gold gate validates explicitly labeled retrieval queries over its exact pool. It does not establish examiner agreement, OCR correctness, fairness, grading accuracy, local-model quality, production load capacity or final VCET acceptance. Those are separate real-data and operational validation tasks.
