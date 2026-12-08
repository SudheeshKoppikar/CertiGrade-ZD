# GUI, database and report completeness audit

The 20 September 2026 revision rechecked the delivered implementation rather than assuming that an enumerated use-case list proves completeness. The frozen incoming baseline passed all 897 automated tests, with no failures, errors or skips, in 85.275 seconds. Its 53 registered report kinds passed 212 populated independent CSV/XLSX/PDF/JSON readback checks. These are baseline figures: the final release evidence supersedes them after the new research reports are integrated.

## Confirmed defect and correction

The selective formative report implementation reused a GUI projection limited to the newest 500 routes in each course. A public-service reproduction retained 503 routes and one completed faculty check, but exported only 500 routes and zero checks. That was a real omission, despite the existing tests passing.

The report path now requests the full retained authorized history and applies a selected course before projecting records. Normal GUI history retains its 500-route window, supplemented by all current unchecked quick-verification/audit cases and the viewer's older assignments. The GUI states this boundary. Thus unrelated new routes do not hide an older assigned case that still needs action. Existing role, course, exposure and blindness controls still apply.

The added regression creates more than 500 routes through application actions; verifies exact report IDs, row counts and an older completed check; checks JSON and CSV readback; verifies that an older assignment remains usable; and checks cross-course denial and pre-exposure concealment. Shared writer tests separately check XLSX/PDF structure, data preservation, spreadsheet formula handling and explicit unsupported-character errors.

## Local inference boundary correction

A loopback Ollama URL does not by itself prove local model execution. Ollama supports cloud models through its local daemon. The judge, embedding, reranker and semantic-verifier paths now reject advertised nonempty or malformed `remote_model` / `remote_host` metadata in the model inventory and reported response. Inventory checks occur before sending an initial inference request and after operations where the existing pin check applies. Tests verify that an advertised cloud model receives no initial prompt or embedding request, and that remote execution reported in a response is rejected.

These field names come from Ollama's official API types, including `ListModelResponse`, `ShowResponse`, `ChatResponse` and `GenerateResponse`, rather than an inferred model-name convention. The existing `/api/tags` inventory therefore supplies this metadata without a new `/api/show` request. See the [official API types](https://github.com/ollama/ollama/blob/main/api/types.go) and [model inventory endpoint](https://docs.ollama.com/api/tags).

The deployment must also disable Ollama cloud features with `OLLAMA_NO_CLOUD=1` or the documented server setting, then restart the daemon and inspect its startup confirmation. A post-response rejection cannot undo a transmission already performed by a misconfigured daemon; metadata checks are not independent network attestation. See the [official local-only configuration](https://docs.ollama.com/faq#how-do-i-disable-ollama-cloud-features).

## Scope checked

| Area | Concrete verification | Interpretation |
|---|---|---|
| Database | Fresh initialization; 96 application tables and 759 columns; SQLite integrity and foreign-key checks | Actual schema and constraints, not a design-only mockup |
| GUI report cards | Role-projected `report_kinds` compared with all server report-role registries | A role sees the report choices the server permits |
| Forbidden report access | Every report disallowed to each of eight roles requested through the service | All tested forbidden requests rejected before returning report data |
| GUI resources | Every HTML-linked JavaScript file exists and passes Node syntax parsing | Resource linkage and syntax; not rendered-browser acceptance |
| Report data | Core, academic, intake, governance, delivery, curriculum, formative, study and research report families exercised with populated synthetic fixtures | Coverage of implemented registries and tested cases |
| Export fidelity | CSV, XLSX, PDF and JSON read back independently | Tested record values preserved subject to explicit format limits |
| Official records | Review, moderation, release, appeal and rerelease exercised | Only currently released authoritative results enter final mark/feedback reports |

Reports are deliberately available under different roles. Academic reports require the relevant independently approved plan. JSON retains the canonical structured record; CSV flattens nested values and uses blank cells for nulls; XLSX rejects values outside worksheet/XML limits; PDF rejects unsupported script/font combinations instead of silently replacing characters. No report format grants additional course access or bypasses release controls.

## Remaining boundaries

The operational catalogue explicitly distinguishes implemented workflows, limited support, and external acceptance. Institutional SSO, automatic diagram interpretation, bulk identity/mark migration, retention-erasure/legal-hold automation and multi-host failover remain outside this release. The initial validated automatic-grading scope is typed or verified-transcription text; original diagrams can be retained and marked by faculty. Formative automatic acceptance is separate from official summative release.

Rendered-browser accessibility and download acceptance, real pinned models, actual institutional study data, deployment throughput, and VCET sign-off require their documented executions. A GUI resource or HTTP test is not evidence that keyboard, zoom, screen-reader or mobile interactions have been accepted in a real browser. The use-case catalogue is a traceable defined scope, not a claim to cover every conceivable institutional policy.

Detailed execution artifacts are retained under the revision audit directory during integration and the release artifacts directory after the final source freeze. Final verification must be rerun after every implementation change; passing incoming-baseline evidence must not be presented as final-release evidence.
