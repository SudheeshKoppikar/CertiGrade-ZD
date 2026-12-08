# CertiGrade ZD hardware and research readiness

Application 1.4.2 and database schema 5. This guide explains the physical resources students actually need, how optional capture and local inference connect to the application, and what evidence is still needed for research and Indian intellectual-property assessment. No custom electronics are required.

CertiGrade-ZD is a software application. Its title and implemented method do not require a sensor, Arduino, Raspberry Pi, custom circuit, wearable, camera driver or fabricated electronic device. Students can implement the GUI, database, deterministic inference, review workflow and synthetic experiments on an existing computer. Physical answer capture is optional; a scanner or phone supplies a file through the normal upload form.

This guide distinguishes a planning specification from an executed capacity measurement. The recommended quantities below are procurement starting points, not measured minimum requirements or a guarantee that an arbitrary model will fit. Use an existing institutional machine first and benchmark the actual approved model, context length and workload before purchasing upgrades.

## 1. What students need

| Item | Quantity for a four-student team | Purpose and connection | Procurement decision |
|---|---:|---|---|
| Existing Windows/Linux laptop or desktop | One shared machine is sufficient to begin; existing student machines may each run an isolated demo | Browser, Python application, SQLite and CPU tests on the same machine | No project-specific electronics purchase is required |
| Development computer planning profile | One shared host with about 8 logical CPU cores, 16 GB RAM and 100 GB protected free SSD space | Python/research dependencies, code, test artifacts and a small approved model inventory | A conservative planning target; smaller existing machines may support the demo. Measure before upgrading |
| Institutional pilot host planning profile | One host with 32–64 GB RAM; roughly 200 GB protected working storage plus independently sized backup capacity | Application, SQLite, workers and local model runtime in one host environment | Final capacity depends on actual model weights, context, retained originals and concurrent work |
| GPU | Zero required for the software demo; optional one GPU on the model host | Ollama may execute approved model inference on a supported GPU | A 16–24 GB VRAM class is a planning option, not a universal fit guarantee. Check the current official compatibility list and actual memory measurement before any purchase |
| Flatbed/ADF scanner | Zero, or one shared scanner if paper intake is required | Vendor scan software saves PNG/JPEG/PDF; operator selects that file in the GUI | Prefer an existing college scanner. An ADF is useful for volume; no TWAIN/WIA/SANE device-control integration is supplied |
| Existing phone camera | Optional alternative to scanner | Camera application captures a page; authorized transfer saves JPEG/PNG to the operator computer | No new phone is required. The application does not open a camera stream or grade diagrams automatically |
| Backup destination | One institution-approved destination separate from the working disk | Verified database backups and separately protected model, configuration and key records | Size from real retention and restore requirements; an ordinary second folder on the same disk is not failure-independent storage |
| LAN, HTTPS and power protection | Reuse institutional facilities; UPS only if selected by IT | Browser clients reach the approved HTTPS application; host shutdown protects ongoing work | No new networking appliance is required by the algorithm |

GPU compatibility, driver and operating-system requirements change. Use [Ollama hardware support](https://docs.ollama.com/gpu) and [Ollama Windows requirements](https://docs.ollama.com/windows) for the selected host. The Windows page also distinguishes runtime installation space from the additional, potentially much larger model inventory. This guide does not quote prices or promise availability of a particular card.

The optional pretrained B1 research backend is different from Ollama inference. `experiments/pretrained_v14.py` explicitly trains its registered encoder on **CPU float32**, with a 150-million-parameter limit and bounded batches/sequence lengths. Buying a GPU does not make that supplied training backend use CUDA. Its genuine pretrained dependencies and approved local weights must be installed separately. The default B1 is a learned CPU text encoder; a synthetic or default B1 result is not a fine-tuned pretrained-Transformer result.

## 2. How the hardware and software connect

| Input or operation | Exact implemented path | Retained record |
|---|---|---|
| Typed answer | Browser submission → authenticated WSGI action → SQLite response → grading worker | Answer digest, package/version, job, result and audit history |
| Scanner/phone file | External capture application → local PNG/JPEG/PDF file → GUI **Originals & OCR → Upload original** | Immutable original bytes, SHA-256, source kind and normalized page images |
| Text recognition | `ingestion.py` invokes local Poppler/Pillow/Tesseract → operator inspects and corrects → operator verifies | OCR engine/version/TSV, every saved draft, verifier identity and response link |
| Diagram or mixed response | Uploaded original → two independent faculty reviews → moderation → release | Original images, criterion reviews, decision and current release |
| Live text judging | Grading worker → HTTP loopback `127.0.0.1:11434` → local Ollama → CPU or GPU selected by that runtime | Exact requested model/digest, structured observations, calls and available timing/token telemetry |
| Database | Application and workers → one local SQLite database file | Versioned schema, transactions, role/course scope, immutable histories and audit chain |
| Reports | GUI **Reports** → authorized report projection → CSV/XLSX/PDF/JSON download | Request/scope audit and exported snapshot |

The loopback endpoint is enforced by `OllamaProvider`; a remote LAN GPU server, arbitrary hosted API or tunnel is not a supplied deployment mode. Keep the application workers and model runtime in the same operating-system network environment. In particular, a service inside WSL does not automatically share the native Windows daemon's loopback interface. Run both together in WSL, or both natively, and verify the inventory from the worker environment.

Ollama itself also offers cloud features. A loopback URL alone does not prove that the selected model executes locally. For this local deployment set `OLLAMA_NO_CLOUD=1` in the **Ollama service's** environment, restart Ollama and confirm its log records cloud disabled; select installed local weights. This setting belongs to the model daemon, not merely the CertiGrade worker. The [official Ollama FAQ](https://docs.ollama.com/faq) documents that switch, service configuration and the `ollama ps` processor column. Retain the runtime configuration with the institutional acceptance record.

## 3. Establish the software-only training instance first

1. Extract the implementation ZIP to an ordinary local directory. Open a terminal inside the directory containing `pyproject.toml`, `requirements-research.txt` and `certigrade/`.
2. Install Python 3.11 or newer and create the project environment:

```console
python -m venv .venv
```

3. Activate using `.venv\Scripts\Activate.ps1` in PowerShell or `source .venv/bin/activate` on Linux. Then run:

```console
python -m pip install -r requirements-research.txt -r requirements-test.txt
python -m certigrade --db data/training.sqlite3 demo --credentials data/training_credentials.json
python -m certigrade --db data/training.sqlite3 serve
```

4. Open `http://127.0.0.1:8080`. Use the locally generated training credentials. This command creates the database; students do not need MySQL, PostgreSQL or an existing student-data database.
5. In a second activated terminal run `python -m certigrade --db data/training.sqlite3 worker`. Complete the documented synthetic package/submission/review/release/report exercise. Follow [the complete student procedure](STUDENT_IMPLEMENTATION_V14.md) for each role and approval.
6. Run `python tools/run_tests.py` and the documented export checks on disposable data. Record failures before proceeding. The training provider is a synthetic demonstration, not an actual grading model.

## 4. Add paper capture only when required

1. Install the scanner manufacturer's supported software if using a scanner. Connect its USB/network interface using that software. Alternatively capture an existing phone photo with even lighting, a flat page, correct orientation and legible text.
2. Use a question-specific, pseudonymous file. Do not combine unrelated students in one upload. Capture ordinary printed text at about 300 dpi where possible: Tesseract's [image-quality guidance](https://tesseract-ocr.github.io/tessdoc/ImproveQuality.html) recommends that resolution and explains skew, noise and contrast problems. This is acquisition guidance, not an achieved handwriting-recognition result.
3. Save PNG, JPEG or PDF. For consistent GUI/API compatibility keep the file at or below **8,000,000 bytes**. The API ceiling is 8 MiB, while the current GUI applies the smaller decimal 8 MB bound. PDFs allow at most ten pages and must also satisfy the independent total-pixel limit; ten pages are not guaranteed to fit. Normalized images have a 16-million-pixel per-page bound and PDFs a 40-million-pixel total bound. PDF display/OCR rendering caps the long edge at 3,000 pixels, so it does not preserve a claimed 300-dpi raster at every page size. The original bytes remain unchanged.
4. Install native OCR/PDF tools in the server's environment. For an institution-managed Ubuntu/Debian host:

```bash
sudo apt-get update
sudo apt-get install tesseract-ocr tesseract-ocr-eng poppler-utils
tesseract --version
tesseract --list-langs
pdfinfo -v
pdftoppm -v
```

5. On Windows, use the matching native installations and their PATH, or run the application and tools together in WSL as described in [INGESTION.md](INGESTION.md). The [Tesseract installation guide](https://tesseract-ocr.github.io/tessdoc/Installation.html) identifies platform installation options. Installing a Python wrapper does not install Tesseract's executable or its language data.
6. As operator, choose **Originals & OCR → Upload original**. Select the approved package, pseudonymous candidate and correct `text`, `diagram` or `mixed` kind. Inspect every page. Run OCR for text; correct and save the transcription; verify only after comparing it against all originals.
7. For `diagram` or `mixed`, faculty mark the original pages. Automatic text scoring is blocked. The application has no autonomous vision-grading claim.
8. Export `ingestion_register` and `transcription_audit` in all four formats, and download the original to compare its checksum. These reports contain provenance metadata, not the private original images.

## 5. Connect the approved local model

1. Install Ollama for the host from its [official quickstart](https://docs.ollama.com/quickstart). Faculty choose approved model weights, licence and version; students must not substitute a convenient model and label it validated.
2. Configure local-only operation as above. Install the approved weights, start the daemon and obtain the full tag/digest from its `/api/tags` inventory. Run the inventory command in the same environment as the worker:

```bash
python -c "import json,urllib.request; print(json.dumps(json.load(urllib.request.urlopen('http://127.0.0.1:11434/api/tags')),indent=2))"
```

3. Follow section 8 of the student procedure to set `CERTIGRADE_PROVIDER=ollama`, `CERTIGRADE_OLLAMA_MODEL`, `CERTIGRADE_OLLAMA_EXPECTED_DIGEST`, the loopback URL and bounded timeout in each relevant worker service. The actual tag and 64-character digest come from the approved installed asset; this guide intentionally does not fabricate them.
4. Start the intended worker and submit approved synthetic test cases. Run `ollama ps` while the model is loaded to observe CPU/GPU allocation. Retain the observation; do not infer GPU use because a card is physically present.
5. If the package uses dense retrieval, reranking or a separate semantic verifier, install and pin every additional asset according to [MODEL_VALIDATION.md](MODEL_VALIDATION.md). Model loading and context/concurrency consume additional memory; the judge's supported live request uses a 16,384-token context and a 4,096-token output limit.
6. Execute the supplied live-model protocol checks and then actual faculty-labeled validation. Missing service, insufficient memory, changed digest, timeout or malformed output must stay recorded as failures. Do not replace a failed live run with a demo result.

## 6. Measure before committing institutional hardware

Use `tools/v14_benchmark.py` with a registered package, synthetic or approved de-identified case file and a **new** output filename. `--mode live` requires the exact model/digest. Start at one worker; change concurrency only as a declared new configuration.

```console
python tools/v14_benchmark.py --package examples/assessment_package.json --cases YOUR_CASES.json --mode live --model ACTUAL_TAG --expected-digest ACTUAL_DIGEST --workers 1 --repetitions 3 --output data/benchmarks/live_run_001.json
```

Replace the three named deployment placeholders before running. The supplied benchmark publishes complete JSON exclusively: an existing output name, dangling symlink or competing writer is rejected without replacing earlier evidence. Use a local filesystem with hard-link support for atomic publication. Even a failed live run is retained with failures in its denominator.

The runner records actual engine-request latency, attempts/failures, throughput, platform, CPU count and available RAM/client-process RSS. It does **not** measure the external Ollama process memory, GPU utilization, power, billing cost, GUI responsiveness or database load. Preserve `ollama ps` and institutional host-monitoring observations separately, with their times and units; unmeasured values remain unavailable. Run the separate database load/export checks and browser walkthrough. A single fast engine request is not evidence for a whole-campus capacity claim.

## 7. Move to the institutional instance

Create a fresh institutional database using the documented `init` command and separately provisioned staff accounts. Do not copy seeded training users into the institutional instance. Apply the supplied `deploy/` service and HTTPS examples with actual institutional values, protected local storage, externally retained audit checkpoints and verified backups. Set workload/retention responsibility and rehearse restore on a separate path.

Read [ACCEPTANCE.md](ACCEPTANCE.md) and the current verification report for browser, local model, authentic study and VCET acceptance that remains to be performed. Hardware ownership and passing software fixtures do not establish educational accuracy, research novelty or permission to publish summative marks.

## Research contribution and evidence needed

The implemented title describes authorized curriculum grounding, structured LLM observations, inherited Zadeh–Deshpande fuzzy inference, separate held-out calibration and human review. The research contribution is proposed at the interaction between these mechanisms, not in any component considered alone. The pipeline uses two stages: observable diagnostic triggers govern bounded evidence/evaluator computation, then a separately approved calibration asset and formative policy assess completed results. It does not claim calibrated online stopping or an anytime-valid conformal guarantee.

The added paired intervention audit makes a concrete question testable: do targeted diagnostic actions change the intended failure condition while preserving source constraints, and at what recorded computational cost? It executes both arms on the same held-out inputs and retains their hashes, traces, stops and failures. Synthetic fixtures demonstrate execution; authentic model and faculty-labeled comparisons are necessary for a claimed technical or educational benefit.

Existing work includes rubric-distribution calibration, retrieval-grounded grading, calibrated selective review and adaptive retrieval. Relevant primary comparisons include [LLM-Rubric](https://aclanthology.org/2024.acl-long.745/), [GradeRAG](https://arxiv.org/abs/2504.05276), [Adaptive-RAG](https://aclanthology.org/2024.naacl-long.389/) and [Corrective RAG](https://arxiv.org/abs/2401.15884). These comparisons narrow the contribution; they do not prove that no closer prior art exists. The dissertation retains explicit inherited, adapted, proposed and measured categories.

Before a future journal submission, freeze student-disjoint data, independent double marking/adjudication, question/course holdouts, exact models, strong reproduced baselines, a simple nonfuzzy calibrated comparator and component ablations. Report clustered intervals, failed/abstained denominators, uncertainty assumptions, subgroup limits, runtime resources and the consented faculty review study. Preserve negative results and independent reruns. This guide is a project-readiness document; it does not prepare the journal paper or promise acceptance.

## Indian intellectual property and disclosure planning

Checked 20 September 2026. This is a student planning note, not a patentability opinion or an application for filing. No patent grant, design registration, or journal acceptance is established by this implementation.

### 1 Two distinct protection routes

In Indian project documents, use **patent for an invention under the Patents Act, 1970** for the functional invention and **registration under the Designs Act, 2000** for qualifying visual appearance. The user's expressions “utility patent” and “design patent” describe these ambitions, but they should not replace the Indian statutory terminology. A patent requires novelty, an inventive step and industrial applicability; novelty alone is insufficient. A registered design concerns eligible visual features applied to an article, rather than the grading algorithm or database schema. [Patents Act, section 2](https://ipindia.gov.in/acts/patent-act-1970/section-2-5), [Designs Act, section 2](https://ipindia.gov.in/acts/designs-act-2000/section-2-4).

### 2 Software patent eligibility and hardware

Section 3(k) excludes mathematical or business methods, computer programs *per se*, and algorithms. Sections 3(m) and 3(n), concerning mere mental-act schemes/rules/methods and presentation of information, can also be relevant to assessment software. Renaming a scoring rule a “system”, adding a processor, or drawing a hardware block does not itself resolve these exclusions. [Patents Act, section 3](https://ipindia.gov.in/acts/patent-act-1970/section-3).

The official **CRI Guidelines 2025** explain that novel hardware is not required. They assess the substance of the claimed invention and whether technical means solve a technical problem with a technical effect beyond an incidental effect. The current official catalogue lists the guidelines separately from the consultation drafts. These are examination guidelines, not an amendment removing section 3(k). [Official guidelines catalogue](https://ipindia.gov.in/resource/patents-resources-guidelines), [CRI Guidelines 2025, section 4.5.4, printed page 35](https://ipindia.gov.in/storage/uploads/docs-operator/7fdd559b-1ff8-4a87-8c36-033e7356b39b.pdf).

**Project implication:** do not procure sensors, a microcontroller, or a custom enclosure simply to suggest patentability. Ordinary computers, an optional supported scanner/camera and appropriately sized inference hardware serve implementation needs. Better educational scores, confidence displays or administrative efficiency do not by themselves establish the required technical contribution. A possible technical contribution must be identified in the actual mechanism, compared against prior art and supported by reproducible evidence. This is a project-specific inference, not a determination that CertiGrade-ZD is patentable.

### 3 GUI design registration: conditional, separate assessment

The Designs Act protects qualifying appearance and excludes a mode/principle of construction or a mere mechanical device. A design must be new or original and significantly distinguishable from known designs; prior public disclosure can defeat registration. The relevant article and claimed visual features must be specified. [Designs Act, section 2](https://ipindia.gov.in/acts/designs-act-2000/section-2-4), [section 4](https://ipindia.gov.in/acts/designs-act-2000/section-4-4).

In **NEC Corporation v. Controller of Patents and Designs**, 2026:CHC-OS:69, dated 9 March 2026, the Calcutta High Court rejected a categorical exclusion of GUIs and remanded the refusals for fresh consideration. Paragraphs 18 and 25–27 explain that Locarno classification does not guarantee registration; a GUI must satisfy the statutory tests, be properly identified with an article, and not comprise solely functional design elements. The judgment supports case-specific consideration, not automatic protection for every dashboard. [Judgment text, reproduced by Indian Kanoon](https://indiankanoon.org/doc/188297923/).

For CertiGrade-ZD, retain original GUI sketches, dated screen versions, authorship records and comparable-interface searches. Distinguish a potentially distinctive visual composition from standard tables, buttons, workflows and functional labels. A database ER diagram or a black-and-white dissertation figure does not itself establish a registrable product design. Ask the institution's IP professional to assess the actual interface and appropriate article/classification. No new dedicated hardware product is needed merely to create a design-right narrative.

### 4 Publication and evidence planning

Treat public dissertation repositories, preprints, GitHub releases, demonstrations and public screenshots as potential disclosures. Coordinate the disclosure and filing sequence with VCET's IP cell before publication. Record any disclosure already made; do not erase or backdate the history. Patent novelty and design novelty have different statutory tests and limited exceptions; students should not assume a general grace period protects an earlier public release. [Patents Act, sections 2 and 29–34](https://ipindia.gov.in/acts/patent-act-1970), [Designs Act, section 4](https://ipindia.gov.in/acts/designs-act-2000/section-4-4).

Recommended research record for this project:

1. Maintain a dated claim-to-code matrix: proposed contribution, exact algorithm/state transitions, implementation entry points, tests, evidence and known limitations.
2. Search both patent and scholarly prior art for curriculum retrieval, fuzzy grading, selective prediction, calibration, conformal intervals and governed human review. Keep queries, dates, closest references and feature-by-feature differences. Combining known components is a research hypothesis, not proof of novelty.
3. Predefine a precise hypothesis and matched ablations. Measure calibration and coverage, abstention/risk, human-review burden, subgroup performance and failure behavior using separated training, development, calibration and test data.
4. If asserting a technical effect, measure the specific effect with controlled baselines: computation, memory, latency, reliability or data-integrity behavior, as appropriate to the mechanism. Do not substitute educational accuracy or a synthetic demo for that evidence.
5. Preserve code/model/data versions, licenses, seeds, configurations, raw results, negative results, independent reruns and human contributions. Identify inventorship and ownership with VCET; an author list does not establish inventorship.
6. Keep visual-design evidence separate from functional-invention evidence. Obtain a qualified Indian IP review of the closest prior art, exclusions, disclosure history and claim support before filing.

A strong dissertation can provide a reproducible foundation for a future research paper. Patentability, design registrability, empirical research novelty and journal acceptance remain separate assessments.
