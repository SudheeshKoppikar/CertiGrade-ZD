# Independent hardware and dissertation synchronization audit

Audit date: 20 September 2026. Inspected source: `revision_v142/project/certigrade` and the canonical `revision_v142/source/CertiGrade-ZD_LaTeX_Project/CertiGrade-ZD_Report.tex`. Findings below come from executable code inspection, not an assumption that the older traceability document is correct. This audit does not certify authentic VCET grading or legal novelty.

## Hardware finding

The implemented project is software-only apart from its ordinary host computer. No sensor, Arduino, Raspberry Pi, custom circuit, TWAIN/WIA/SANE scanner-control API or live camera stream is required by the dissertation title or present code. Optional capture devices produce normal files outside the application. A GPU is optional for supported local Ollama inference. The optional pretrained B1 backend is explicitly CPU-only float32, so students must not buy a GPU on the assumption that it accelerates the supplied B1 training implementation.

| Evidence | Verified behavior |
|---|---|
| `certigrade/static/extension_ui.js`, `upload`, `renderIngestion`, `inspectDocument` | Browser file selection accepts PNG/JPEG/PDF and sends file bytes; user inspects retained page images. There is no device capture API. |
| `certigrade/ingestion.py`, `render_document`, `_image`, `_ocr` | Local bounded Poppler, Pillow and Tesseract execution; native tools run without a shell. Original bytes and normalized pages have separate hashes. |
| `certigrade/ingestion.py`, `action` for `ingestion_verify`, `requires_human_review` | Human verification binds the exact saved transcription; diagram/mixed originals are routed to faculty assessment. |
| `certigrade/engine.py`, `OllamaProvider.__init__` and `judge` | Loopback HTTP origin; installed tag/digest checks; 16,384-token context and 4,096-token output cap. No arbitrary hosted provider implementation. |
| `experiments/pretrained_v14.py`, `_TorchOrdinalBackend` | Registered local pretrained encoder, 150-million-parameter bound, `to('cpu').float()`, CPU generator and retained `device: cpu` training metadata. |
| `tools/v14_benchmark.py`, `benchmark` | CPU/platform/RAM/client RSS and actual engine-request timing; explicit `gpu_measurement: null`, not model-server telemetry. |

Official primary documentation checked: [Ollama hardware support](https://docs.ollama.com/gpu), [Windows requirements](https://docs.ollama.com/windows), [FAQ](https://docs.ollama.com/faq), [Tesseract image quality](https://tesseract-ocr.github.io/tessdoc/ImproveQuality.html). Local-only daemon configuration is necessary because Ollama can proxy cloud models through its local daemon. A loopback URL is not independent attestation of local processing. The new hardware guide explains `OLLAMA_NO_CLOUD=1`, restart/log confirmation and actual CPU/GPU observation.

## Concrete synchronization gaps found

1. **Hosted endpoint in procurement table:** the dissertation's resource row advertised approved hosted inference, but the adapter rejects non-loopback origins. Exact correction supplied in `hardware_rq_replacements.json`: local approved Ollama only, hosted execution not presented as implemented.
2. **Research-question numbering:** Chapter 1 defines six questions, while the Chapter 5 traceability and Chapter 14 anticipated-answer tables reduce these to five and change RQ5 from generalization to fairness/human quality. The exact replacement file preserves RQ1 grounding, RQ2 incremental ZD value, RQ3 calibration, RQ4 acquisition/formative-workflow efficiency, RQ5 question/course shift and RQ6 fairness.
3. **Overstated controller coupling:** Appendix E says externally calibrated risk determines the next computational action. Actual `engine.evaluate` performs lexical-coverage retrieval expansion, then dispersion-driven extra registered views, then unknown-support verifier fallback; fuzzy summaries/diagnostics follow. `selective.route_result` and `governance.assess` act after persisted inference, applying calibrated formative gates. The correct description is bounded diagnostic-driven acquisition followed by a separate post-inference risk gate. This finding was sent to root and the research/controller agents for coordinated revision. Do not insert calibration-dependent stopping into the old calibrator without a separately frozen and calibrated policy.
4. **Telemetry overstated:** dissertation text said GPU/CPU memory and queue delay are measured separately. Existing portable engine runner measures client RSS and has no GPU telemetry. Exact replacement distinguishes implemented measurements from required institutional measurement.
5. **Stale acceptance residual paragraph:** `docs/ACCEPTANCE.md` still listed governed curriculum ingestion, cause-specific retries, review correction and signed archives as absent, despite the schema-5 implementation. The paragraph now names the current implemented mechanisms and the genuine residual scope.
6. **Benchmark overwrote research evidence:** `tools/v14_benchmark.py main` previously used `write_text` on any output path. This contradicted the documented nonoverwriting run record. Fixed in this audit's assigned implementation scope; details below.

## Reports and genuine residual scope

Direct import of `service.REPORT_KINDS` and every `extension_modules()` registry yielded **53 distinct report kinds**: core 14, academic 8, ingestion 2, integrations 2, workflow 3, delivery 2, governance 4, curriculum 2, selective 3, study 6, assurance 3 and research 4. `static/app.js renderReports/downloadReport` exposes the returned authorized kinds in CSV/XLSX/PDF/JSON. `reports.export` provides the shared format implementations. Academic reports include exam, course, semester, cumulative, CO summary/detail, outcomes and survey. This establishes executable paths; independent export tests and browser acceptance remain separate evidence.

The baseline catalogue has 155 entries: 141 implemented with local acceptance, eight partial, five unimplemented and one local-validation entry. The five explicit unimplemented entries are institutional SSO/affiliation lifecycle, autonomous diagram interpretation, bulk identity/assessment migration, automated retention erasure/legal holds and multi-host failover. These are genuine documented boundaries, not missing microcontrollers. They must not be represented as delivered. The title-level subjective text-assessment pipeline can be synchronized without inventing those excluded enterprise or vision capabilities.

Input details that must stay honest in student guidance: GUI upload uses 8,000,000 bytes while API accepts 8 MiB; at most ten PDF pages still must satisfy the independent 40-million-total-pixel bound; per-page bound is 16 million; PDF long edge caps at 3,000. Capturing at 300 dpi does not imply every normalized PDF page retains 300 dpi.

## Assigned fixes and checks

- Added `docs/HARDWARE_AND_DEPLOYMENT.md` and linked it from README: concrete procurement decisions, student setup, GUI/database/file intake, same-host model connection, optional GPU versus CPU pretrained backend, measured versus planned capacity and honest acceptance gates.
- Fixed benchmark evidence publication using a same-directory `mkstemp` file (exclusive creation), flush/fsync and atomic non-replacing hard-link publication. Existing names, dangling symlinks and publication races preserve earlier evidence. Unsupported hard-link filesystems fail explicitly.
- Added five regression tests covering preflight rejection before model/input work, competing writer, dangling symlink, failed publication cleanup and retained failed-run JSON/stdout/exit semantics.
- Updated release verification to use unique timestamp/random benchmark raw paths. Its explicitly mutable `v14_benchmark_demo.json` convenience snapshot is only refreshed after successful raw generation; prior snapshots are preserved under a content hash. Both raw and latest hashes are recorded, and earlier evidence is not silently deleted.
- Added two tests for repeat-run exact-byte preservation/hashes and corrupt-history refusal. Focused execution: `python -m unittest tests.test_v14_benchmark tests.test_benchmark_delivery_v142 -v`: **11 passed**, no failures/errors/skips. This is a focused result; root owns the final source-frozen whole-suite result.
- Prepared eight exact source replacements in `audits/hardware_rq_replacements.json`, each asserted to match exactly once in the inspected source; canonical dissertation was not edited by this agent. Ready-to-insert academic hardware section is `audits/hardware_dissertation_insert.md`.

No claim of universal correctness, demonstrated academic superiority, patentability or guaranteed journal acceptance follows from this audit. The useful novelty target must be a narrowly specified, actually implemented interaction tested against matched alternatives, with measured technical and educational effects on approved data.
