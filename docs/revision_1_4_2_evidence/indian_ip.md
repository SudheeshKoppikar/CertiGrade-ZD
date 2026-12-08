# CertiGrade-ZD: Indian intellectual-property and research-readiness note

Checked 20 September 2026. This is a student planning note, not a patentability opinion or an application for filing. No patent grant, design registration, or journal acceptance is established by this implementation.

## 1. Two distinct protection routes

In Indian project documents, use **patent for an invention under the Patents Act, 1970** for the functional invention and **registration under the Designs Act, 2000** for qualifying visual appearance. The user's expressions “utility patent” and “design patent” describe these ambitions, but they should not replace the Indian statutory terminology. A patent requires novelty, an inventive step and industrial applicability; novelty alone is insufficient. A registered design concerns eligible visual features applied to an article, rather than the grading algorithm or database schema. [Patents Act, section 2](https://ipindia.gov.in/acts/patent-act-1970/section-2-5), [Designs Act, section 2](https://ipindia.gov.in/acts/designs-act-2000/section-2-4).

## 2. Software patent eligibility and hardware

Section 3(k) excludes mathematical or business methods, computer programs *per se*, and algorithms. Sections 3(m) and 3(n), concerning mere mental-act schemes/rules/methods and presentation of information, can also be relevant to assessment software. Renaming a scoring rule a “system”, adding a processor, or drawing a hardware block does not itself resolve these exclusions. [Patents Act, section 3](https://ipindia.gov.in/acts/patent-act-1970/section-3).

The official **CRI Guidelines 2025** explain that novel hardware is not required. They assess the substance of the claimed invention and whether technical means solve a technical problem with a technical effect beyond an incidental effect. The current official catalogue lists the guidelines separately from the consultation drafts. These are examination guidelines, not an amendment removing section 3(k). [Official guidelines catalogue](https://ipindia.gov.in/resource/patents-resources-guidelines), [CRI Guidelines 2025, section 4.5.4, printed page 35](https://ipindia.gov.in/storage/uploads/docs-operator/7fdd559b-1ff8-4a87-8c36-033e7356b39b.pdf).

**Project implication:** do not procure sensors, a microcontroller, or a custom enclosure simply to suggest patentability. Ordinary computers, an optional supported scanner/camera and appropriately sized inference hardware serve implementation needs. Better educational scores, confidence displays or administrative efficiency do not by themselves establish the required technical contribution. A possible technical contribution must be identified in the actual mechanism, compared against prior art and supported by reproducible evidence. This is a project-specific inference, not a determination that CertiGrade-ZD is patentable.

## 3. GUI design registration: conditional, separate assessment

The Designs Act protects qualifying appearance and excludes a mode/principle of construction or a mere mechanical device. A design must be new or original and significantly distinguishable from known designs; prior public disclosure can defeat registration. The relevant article and claimed visual features must be specified. [Designs Act, section 2](https://ipindia.gov.in/acts/designs-act-2000/section-2-4), [section 4](https://ipindia.gov.in/acts/designs-act-2000/section-4-4).

In **NEC Corporation v. Controller of Patents and Designs**, 2026:CHC-OS:69, dated 9 March 2026, the Calcutta High Court rejected a categorical exclusion of GUIs and remanded the refusals for fresh consideration. Paragraphs 18 and 25–27 explain that Locarno classification does not guarantee registration; a GUI must satisfy the statutory tests, be properly identified with an article, and not comprise solely functional design elements. The judgment supports case-specific consideration, not automatic protection for every dashboard. [Judgment text, reproduced by Indian Kanoon](https://indiankanoon.org/doc/188297923/).

For CertiGrade-ZD, retain original GUI sketches, dated screen versions, authorship records and comparable-interface searches. Distinguish a potentially distinctive visual composition from standard tables, buttons, workflows and functional labels. A database ER diagram or a black-and-white dissertation figure does not itself establish a registrable product design. Ask the institution's IP professional to assess the actual interface and appropriate article/classification. No new dedicated hardware product is needed merely to create a design-right narrative.

## 4. Publication and evidence planning

Treat public dissertation repositories, preprints, GitHub releases, demonstrations and public screenshots as potential disclosures. Coordinate the disclosure and filing sequence with VCET's IP cell before publication. Record any disclosure already made; do not erase or backdate the history. Patent novelty and design novelty have different statutory tests and limited exceptions; students should not assume a general grace period protects an earlier public release. [Patents Act, sections 2 and 29–34](https://ipindia.gov.in/acts/patent-act-1970), [Designs Act, section 4](https://ipindia.gov.in/acts/designs-act-2000/section-4-4).

Recommended research record for this project:

1. Maintain a dated claim-to-code matrix: proposed contribution, exact algorithm/state transitions, implementation entry points, tests, evidence and known limitations.
2. Search both patent and scholarly prior art for curriculum retrieval, fuzzy grading, selective prediction, calibration, conformal intervals and governed human review. Keep queries, dates, closest references and feature-by-feature differences. Combining known components is a research hypothesis, not proof of novelty.
3. Predefine a precise hypothesis and matched ablations. Measure calibration and coverage, abstention/risk, human-review burden, subgroup performance and failure behavior using separated training, development, calibration and test data.
4. If asserting a technical effect, measure the specific effect with controlled baselines: computation, memory, latency, reliability or data-integrity behavior, as appropriate to the mechanism. Do not substitute educational accuracy or a synthetic demo for that evidence.
5. Preserve code/model/data versions, licenses, seeds, configurations, raw results, negative results, independent reruns and human contributions. Identify inventorship and ownership with VCET; an author list does not establish inventorship.
6. Keep visual-design evidence separate from functional-invention evidence. Obtain a qualified Indian IP review of the closest prior art, exclusions, disclosure history and claim support before filing.

A strong dissertation can provide a reproducible foundation for a future research paper. Patentability, design registrability, empirical research novelty and journal acceptance remain separate assessments.
