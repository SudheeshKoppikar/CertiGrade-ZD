# Alternate LaTeX source-bundle validation, v1.4.2

`python build_pdf.py` completed successfully against the final canonical source. This is a build check and a limited layout review of the alternate LaTeX rendering. It is **not** the final Word-exported PDF and is **not** a claim that all 341 alternate pages were visually inspected. The alternate PDF is excluded from delivery.

| Check | Result |
|---|---|
| Compile exit code / source changed during compile | 0 / no |
| Physical pages | 341 |
| Overfull boxes | 0 |
| Undefined references or multiply defined labels | None |
| Source duplicate label/anchor identifiers | None |
| Verbatim blocks / nontrivial source lines read back | 51 / 362 |
| Missing checked code lines | 0 |
| Text spans outside A4 page bounds | 0 |
| Scoped visual pages | 1, 11, 28, 29, 175, 282, 302, 308, 327, 328, 337, 341 |
| Remaining warnings | 16 underfull spacing notices; 10 hyperref outline auto-adjustment notices |

Code-line readback removes whitespace and LaTeX's explicit wrapping markers. It checks retained content, not whether a PDF-copied wrapped shell command can be executed unchanged. Students should copy commands from the supplied source guide, as the procedure states. Short brace-only lines are outside the 362-line count.

The selected images cover the title, contents/list, corrected traceability table, Windows/local-model commands, continued hardware table, experiment form values and final monochrome figure. No clipping or overlapping content was seen on those pages. The corrected list-of-tables number columns now remain separated from their caption text. All other pages received compiler and text-bound checks only; these checks cannot prove absence of every visual defect.

Corrections reproduced and applied during this audit: missing Pandoc code-environment support; retained verbatim command blocks in the canonical conversion; long inline path/hash wrapping; proper Arabic main-body numbering; unique imported appendix anchors; captions/labels outside repeated table heads; appropriate imported subsection numbering; breakable slash-separated labels; and adequate list-number spacing. Scientific content was not changed by this audit. Root synchronized all persistent generator changes.

- Final canonical TeX SHA-256: `acae5f8a54abb1b5e736da77e5fa13fc4eeebaec73f5541c74175efc43206250`.
- Portable builder SHA-256: `4260a7bc951958373620fc6c7188bff6e00711dfe15fc8f86f3f95b0033cafa0`.
- Alternate PDF SHA-256: `fa396364ae250928d897f02e770b12e45ff1e06dc554cdc38b0e4ae75b8848e3`.

Retained evidence: `latex_build_v142_final_execution.json`, `latex_build_v142_final_output.txt`, `latex_build_v142_final_tex.log`, `latex_build_v142_validation.json`, and the selected `latex_pages/` images. Earlier failed-build logs remain as historical correction evidence; they are not the current result. Application source/test freeze remains unaffected.
