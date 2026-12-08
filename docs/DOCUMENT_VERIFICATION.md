# Document verification — CertiGrade-ZD v1.4.2

The delivered Word dissertation and its **313-page PDF** passed the documented content and layout checks, with one accepted minor table-header wrapping note. This record describes the checks actually performed; it does not certify universal correctness or research outcomes.

## Primary dissertation

| Check | Verified result |
|---|---|
| Page coverage | 100 final pages directly inspected at full 144 dpi resolution; 213 page bodies exactly match accepted, previously reviewed bodies; 313 / 313 covered. |
| Inheritance rule | Exact 108 dpi RGB body pixels, full width excluding bottom 60 pt; the validated v1.4.1 baseline and explicitly accepted pages of the intermediate 316-page render form the reference chain. Pending defects were excluded. |
| Footer coverage | All 313 footer bands visually checked on 8 contact sheets; extracted numbering has no mismatches. Title page blank; Roman ii–xxvi; Arabic 1–287. |
| Figures | 19 figures and 19 captions; all 19 standalone assets individually inspected. SVG, PDF, PNG and EPS assets use black/white or neutral gray. |
| Tables | 116 numbered table captions and 119 Word table objects. These count different document structures and are not expected to be equal. |
| Mathematics | 505 Word OMML objects; 275 source math markers. These are structural counts, not 505 independently distinct equations. |
| Commands and examples | All 51 verbatim source blocks retained; 386 readback lines checked with no missing blocks or lines reported. |
| Contents and lists | Final page-map rebuild stable: 0 changed entries, 0 missing captions; saved map contains 546 entries. |
| Monochrome and bounds | Word text black; neutral gray table fills. No colored rendered pages in the 36 dpi whole-document scan; no extracted text spans outside page bounds. |

The comparison is an evidence reuse method, not a claim that all 313 final pages were newly opened individually. The 100 changed or previously unvalidated pages were inspected directly by four reviewers. The remaining 213 have exact rendered-body equivalence to accepted review evidence. Footer changes were checked separately.

Table 16 on physical pages 72–73 still wraps two narrow headers across lines. The content is legible, the first-column names are improved, and the proposed-design row is no longer isolated on a third page. This was accepted as a nonblocking visual note.

## Companion documents

| Document | Pages | Coverage |
|---|---:|---|
| GUI and database design | 100 | 2 final pages directly inspected; 13 bodies equal directly inspected drafts; 85 equal the validated baseline. |
| Student implementation procedure | 21 | 2 final pages directly inspected; 5 bodies equal directly inspected drafts; 14 equal the validated baseline. |
| Hardware and research readiness | 7 | All 7 final pages directly inspected. |
| Total | 128 | 11 direct final inspections and 117 exact grayscale body matches to accepted pages. |

Companion comparisons use 108 dpi grayscale body pixels, excluding top 40 pt and bottom 35 pt. Headers, footer numbering, black text, neutral table fills and text bounds were checked separately. Readback found no missing candidate paragraphs; the GUI guide preserved the inherited database dictionary tables.

## Alternate LaTeX build

The source bundle also compiles successfully to a **341-page alternate LaTeX PDF**, with 0 overfull boxes, no undefined-reference warnings and no out-of-page text spans in the reported checks. All 51 source verbatim blocks were checked for retained content. Only **12 selected pages** received the documented visual review: 1, 11, 28, 29, 175, 282, 302, 308, 327, 328, 337 and 341. This does not establish full visual QA of the alternate output. It is not the primary delivered PDF, and the alternate PDF is not packaged.

## Artifact identity and evidence

| Artifact | SHA-256 |
|---|---|
| Primary PDF | `8492bc9f048428ae588552fff91c427cb9093cda746db5a68fe29d987a2d43d5` |
| Word dissertation | `b905ff0513c6fd054701b41839dd2607e4ee7d8988afcf0518ed7cdc0a95c809` |
| LaTeX source | `acae5f8a54abb1b5e736da77e5fa13fc4eeebaec73f5541c74175efc43206250` |

The [aggregate coverage record](revision_1_4_2_evidence/document_qa/document_verification_summary.json) lists every primary PDF page and its review method. The [evidence manifest](revision_1_4_2_evidence/document_qa/evidence_manifest.json) binds the retained JSON records to their hashes. The compact bundle includes current reviewer records, intermediate and baseline comparison evidence, structural readback, figure checks, companion checks and the saved page map; rendered PNGs are omitted.

These checks address document content, preservation and presentation. Live-model performance, VCET acceptance testing, research novelty validation, patent eligibility and journal acceptance remain separate evidence requirements.
