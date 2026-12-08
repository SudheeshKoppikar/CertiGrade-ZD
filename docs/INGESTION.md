> Historical foundation document retained from version 1.3. Read STUDENT_IMPLEMENTATION_V14.md and DISSERTATION_TRACEABILITY_V14.md for version 1.4 changes and current verification.

# Scan, OCR and diagram implementation guide

This module is working application code in `certigrade/ingestion.py` and `certigrade/ingestion_schema.sql`. It stores originals and normalized pages in SQLite, performs local OCR, keeps every saved transcription revision, and links the exact human-verified transcription to the assessment response. Diagram and mixed answers are marked from the retained original by two independent faculty reviewers, then moderated and released through the ordinary application workflow.

## 1. Install software

Use the project Python environment and install `requirements.txt`. Pillow handles image decoding and EXIF orientation. Native tools required for PDF/OCR are `tesseract`, `pdfinfo` and `pdftoppm`.

Ubuntu/Debian, in a terminal:

```bash
sudo apt-get update
sudo apt-get install tesseract-ocr tesseract-ocr-eng poppler-utils
python -m pip install -r requirements.txt
tesseract --version
tesseract --list-langs
pdfinfo -v
pdftoppm -v
```

Optional Marathi recognition requires its language pack:

```bash
sudo apt-get install tesseract-ocr-mar
tesseract --list-langs
```

Select `eng+mar` in the OCR language field only after both packs appear. OCR accuracy on actual handwritten Marathi is not established by installing a language pack. Operators must still compare every page and edit the transcription.

On Windows, run the application and these tools together inside an Ubuntu WSL environment. Install WSL/Ubuntu using the institution's approved Windows setup process, open the Ubuntu terminal, extract the source package into your Linux home directory, and follow the Linux commands above plus the main README. Keep the database and working virtual environment on the Linux filesystem. Open the local application URL from the Windows browser. A native Windows alternative requires Tesseract and Poppler executables on the same account's PATH as the Python server; verify all four commands above before using ingestion. Tesseract's upstream installation page links Windows installers and explains PATH configuration. This package does not bundle native OCR binaries or language models.

The application does not invoke a shell for uploaded files or OCR languages. Only PNG, JPEG and PDF signatures are accepted. Tool paths resolve from the server process PATH; restart the service after changing PATH. If a service account runs the application, verify the tools as that account, not only in your personal terminal.

## 2. Prepare a question and original

1. An owner creates a course-scoped question package with criterion IDs, descriptions, maxima, CO and approved evidence. A different moderator approves it.
2. For a diagram question, write criteria that a reviewer can observe: correct entities, relationships, labels, direction of arrows, boundary conditions and explanation. Criteria must sum to the question maximum. For example, a 10-mark process-isolation diagram may allocate five marks to correct isolation and five to the virtual-memory representation.
3. Crop or scan the answer for this candidate and this question. Use the pseudonymous candidate code already used for the course. Do not combine several candidates or unrelated questions in one document.
4. Upload one PNG/JPEG or a PDF containing 1–10 pages. Maximum original size is 8 MiB. Images may contain at most 16 million pixels. PDF rendering is bounded to 3,000 pixels on its longest edge per page and 40 million pixels total. Very long PDFs must be split into question-specific documents before upload.
5. Choose `text`, `diagram`, or `mixed`. Use `mixed` whenever the answer includes a diagram that contributes to marks. This choice is retained with the original and cannot be silently changed later.

## 3. Upload, recognize and verify in the GUI

Sign in as the course operator. Open the scan/diagram section, select the approved package, enter the candidate code, select the answer kind, choose the file and upload it. Owners can upload and prepare drafts; final transcription verification/submission requires an operator account.

Use the page controls to view every normalized page. The original download is the original uploaded byte sequence, with its SHA-256 checksum. The page images have separate checksums and EXIF orientation has been normalized. A PDF is displayed through rendered image pages rather than executing its embedded content.

For printed text, run OCR with `eng` or another installed language combination. The server invokes the actual local Tesseract engine, retains its version and complete TSV word output, and creates a draft. It reports recognized-word count and the arithmetic mean of valid word confidence values. These values describe OCR recognition; they are not the model's marking confidence and never authorize a mark.

Read the draft beside every original page. Correct missing words, mathematical symbols, identifiers, punctuation and line order. Save the transcription before verifying it. Blank OCR output is possible and can be replaced with manual text. A failed OCR run is retained as a failed provenance record; the previous saved draft remains intact.

For diagrams, enter a faithful description for discoverability and context, then inspect the actual page. Do not invent diagram details that are unclear. Both `diagram` and `mixed` answers bypass machine evaluation: enqueue/retry are rejected, and faculty mark from the retained image. The description is not a substitute for the original.

Select the confirmation that every original page and the full transcription have been checked. Submit verification. This creates the core assessment response with `source_type=verified_transcription` and a permanent link to the document, exact saved draft, operator and verification timestamp. Subsequent page or transcription edits are refused. Repeating the same verification request after a network interruption returns the existing response when its operator and idempotency key match.

## 4. Mark diagrams and mixed answers

1. Reviewer A opens the verified document pages and enters each rubric criterion mark, total, reason and feedback. The total must equal the sum of criterion marks.
2. Reviewer B independently inspects the same original and records another criterion-level review. Existing review blindness rules still apply.
3. A separate moderator resolves disagreement and records the adjudicated mark and rationale.
4. The release authority releases the moderated result. A diagram does not receive an automatic mark from OCR or an unvalidated vision model.
5. A subsequent appeal follows the existing appeal workflow with fresh independent reviews. The original document and verification remain available to authorized faculty.

Text-only verified transcriptions may enter the existing local-model queue. Its outputs remain advisory and require the same human review/moderation/release policy.

## 5. Correct a verified original or transcription

An operator withdraws the incorrect response with a reason. Upload the corrected original as a new document using the same package and candidate code and a new upload key. Save and verify the corrected transcription. In verification, select the withdrawn response as `replaces_response_id` and provide a reason. The system retains both originals, both verification records and the `response_replacements` link. It rejects changing the candidate/package, replacing a live response, or creating a second replacement for the same original.

Ordinary text-only response replacement is blocked for an ingested response because it would discard the original-document relationship. Use the scan replacement path above. Verified originals cannot be deleted or overwritten from the application.

## 6. Reports, access and backup

`ingestion_register` lists original IDs, scope, candidate, kind, filename, original hash, page count, lifecycle, response link and uploader. `transcription_audit` lists OCR attempts, draft revisions and human verification, with actor IDs, hashes, OCR metadata and timestamps. Both export to CSV, XLSX, PDF and JSON through the normal report controls. Reports deliberately contain metadata and checksums rather than original images or answer text.

Owners/operators can inspect unverified originals for their courses. Reviewers, moderators and release authorities can inspect verified originals for their courses. Analysts and auditors receive metadata reports, not original downloads or draft text. Administrators manage identities and have no academic-original access. Every operation checks current account status and course membership.

Original BLOBs, normalized page BLOBs, OCR TSV records, draft revisions and verification links reside in SQLite. The existing database backup/restore commands preserve all of them. Scans increase database and backup size; use actual cohort volumes to size storage. Database files and backups contain student work and must remain protected by the institution's operating-system permissions and backup controls.

## 7. API contracts

All mutations use the existing authenticated same-origin JSON API and CSRF header. No endpoint accepts a local file path from the browser.

| Action | Required JSON fields | Returned fields |
|---|---|---|
| `ingestion_upload` | `package_id`, `candidate_code`, `filename`, `content_base64`, `kind`, `idempotency_key` | `id`, `document_id`, `revision`, `page_count`, `duplicate` |
| `ingestion_ocr` | `document_id`, `revision`; optional `language` (default `eng`) | `document_id`, new `revision`, `ok`, `error`, `text`, `mean_confidence`, `word_count`, `run_id` |
| `ingestion_draft` | `document_id`, `revision`, `text` | `document_id`, new `revision`, `draft_id` |
| `ingestion_verify` | `document_id`, `revision`, `confirmed:true`, `idempotency_key`; optional `replaces_response_id` and mandatory replacement `reason` | response `id`, `response_id`, `document_id`, `document_revision`, response `revision`, `status`, `requires_human_review` |
| `document_download` | `document_id`; optional one-based `page` | `filename`, `mime_type`, `content_base64`, `sha256` |

Always refresh and use the latest document revision before editing, OCR or verification. A stale edit returns HTTP 409 instead of overwriting another operator's work. OCR and PDF rendering run outside database transactions. Before saving their results the application checks the current account, course policy and revision again. Revocation or a concurrent edit prevents stale results from being committed.

`state.ingestion` exposes the accessible document metadata plus OCR attempt summaries. Owner/operator state also includes the latest draft text. The `can_download` flag controls whether a GUI original/page action is available; server authorization is enforced independently of that flag.

## 8. Execute the tests

From the source package root:

```bash
python -m unittest discover -s tests -p test_ingestion.py -v
```

These tests actually create an image and a scanned PDF, invoke installed Poppler/Tesseract, check recognized text and recorded hashes, run diagram review through release, exercise access restrictions, test immutable originals and corrections, inject account revocation during rendering and a concurrent transcription edit during OCR, and export both metadata reports in all four formats. Native tools and Pillow are required; missing binaries produce a test failure rather than a misleading success/skip. The OCR samples are synthetic printed English and do not establish recognition accuracy on VCET handwritten answer books. Record word/character error rates against faculty-corrected VCET samples separately before relying on OCR for operator efficiency.

References: [Tesseract installation](https://tesseract-ocr.github.io/tessdoc/Installation.html), [Tesseract command-line and TSV usage](https://tesseract-ocr.github.io/tessdoc/Command-Line-Usage.html), [Pillow EXIF orientation handling](https://pillow.readthedocs.io/en/stable/reference/ImageOps.html).
