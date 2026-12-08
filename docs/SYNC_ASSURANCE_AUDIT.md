# Independent synchronized-release assurance audit

Application **1.4.2**. Generated 2026-09-20T03:57:33.506209+00:00.

Local frozen-source verification consistency: **PASS**. Current local software/artifact consistency only. No proof of all inputs, live-model accuracy, production capacity or VCET acceptance.

| Check | Result | Evidence |
|---|---|---|
| Executed source snapshot | PASS | {"current_source_sha256": "b03879317920a066046af46c48176389e4f47aefc7f7c9f8857758c0fa61e34c", "tests": 982} |
| Suite log/summary reconciliation | PASS | {"passed": 982} |
| Every registered populated report in four formats | PASS | {"report_kinds": 55, "exports": 220, "expected_exports": 220, "groups": [{"artifact": "export_readback.json", "exports": 56, "passed": true}, {"artifact": "extension_verification.json", "exports": 36, "passed": true}, {"artifact": "v13_verification.json", "exports": 48, "passed": true}, {"artifact": "v14_verification.json", "exports": 80, "passed": true}]} |
| Every verification result bound to unchanged release source | PASS | {"steps": ["unittest", "system", "exports_core", "exports_extension", "exports_v13", "exports_v14", "load", "catalogue", "wheel_build", "wheel_install", "research_demo", "benchmark_demo", "javascript"], "artifact_hash_errors": [], "source_sha256": "f6c599317e5268059b2e0fbb32e3569f318a03db85713d51374fb3c8dbd4afa6"} |
| Use-case interfaces and executed references | PASS | {"cases": 158, "reference_occurrences": 494, "outcomes": {"passed": 494}} |
| Current built wheel exact bytes and isolated installation | PASS | {"wheel": "certigrade_zd-1.4.2-py3-none-any.whl", "source": {"files": 64, "manifest_sha256": "338d72bda2adac331fc9d1b15aaf30d583504a51e1ebf1ee89066517f2e77859", "version": "1.4.2", "all_source_bytes_match": true}, "record": {"record": "certigrade_zd-1.4.2.dist-info/RECORD", "files": 68, "all_hashes_verified": true}} |
| All current GUI/browser-script syntax files | PASS | {"files": 11} |

Recorded suite: 982 tests, 0 failures, 0 errors, 0 skips; 94.643 seconds. These are executed cases, not a line/branch coverage percentage.

## Limits and external acceptance

- Source and tool hashes cover the same unchanged execution interval; generated documents are separately rendered and reviewed. Archive validation, when requested, checks every final distributable file and does not execute arbitrary archive code.
- The 200-response/eight-worker concurrency exercise uses synthetic results. Engine benchmarks and research demos are explicitly synthetic; they do not establish model grading accuracy or the dissertation's real-hardware targets.
- Report readback checks all registered CSV/JSON/XLSX/PDF combinations with populated records. XLSX is parsed with openpyxl; PDF text/record extraction is checked. This is not universal Excel interoperability or exhaustive PDF visual inspection.
- Signed replay tests verify signatures, rights, tamper rejection and deterministic retained calculations; model judgments and genuine assessor labels still need independent academic validation.
- Actual pinned Ollama/pretrained models, genuine human study participants, handwriting/diagram performance, external ERP destination receipt, campus TLS/service deployment and institutional acceptance require their real approved environment and data.

### browser

```json
{
  "status": "not_run",
  "passed": false,
  "local_browser": "No installed browser binary. /tmp/chromium is a zero-byte file.",
  "supported_cloud_browser": "Initialized successfully, but loopback probe http://127.0.0.1:8097 was blocked with net::ERR_BLOCKED_BY_CLIENT.",
  "external_publishing": false,
  "screenshot_claim": "No application screenshots captured; dissertation illustrations must be labeled design diagrams.",
  "acceptance_script": "tools/browser_smoke.mjs",
  "next_step": "Execute the existing full browser script on the authorized VCET test host with an installed Chromium and disposable synthetic database."
}
```

### live model

```json
{
  "harness": "certigrade-live-model-1.2",
  "started_at": "2026-09-19T17:34:11.016514+00:00",
  "tool_sha256": "b52081d618117dcbc027a6b8b4716aa5f972cc86fbbd943341f8a2e6338318e3",
  "engine_sha256": "1edc6be0a680d39d88e8cc93ab038689dc254545029352e3897f3e0e930a388a",
  "python": "3.12.14",
  "platform": "Linux-6.18.44-x86_64-with-glibc2.39",
  "endpoint": "http://127.0.0.1:11434",
  "academic_acceptance": false,
  "note": "Real service probes verify connectivity, pins and bounded structured responses; VCET academic acceptance requires held-out faculty-labelled data and authorised sign-off.",
  "checks": [
    {
      "name": "inventory_and_judge_identity",
      "passed": false,
      "error": "URLError: <urlopen error [Errno 111] Connection refused>",
      "elapsed_seconds": 0.004
    },
    {
      "name": "generation_and_judge",
      "passed": false,
      "blocked_by": "inventory_and_judge_identity"
    },
    {
      "name": "pinned_embeddings",
      "passed": false,
      "error": "ValueError: explicit installed model name and approved SHA-256 digest required for each enabled probe",
      "elapsed_seconds": 0.0
    },
    {
      "name": "pinned_semantic_known_fact_probe",
      "passed": false,
      "error": "ValueError: explicit installed model name and approved SHA-256 digest required for each enabled probe",
      "elapsed_seconds": 0.0
    }
  ],
  "envelopes": [],
  "passed": false,
  "finished_at": "2026-09-19T17:34:11.023904+00:00"
}
```

### production dependency install

```json
{
  "recorded_at": "2026-09-19T16:39:51.809413+00:00",
  "package": "waitress==3.0.2",
  "attempted": true,
  "installed": false,
  "command": "python -m pip install waitress==3.0.2 --disable-pip-version-check --retries 0 --timeout 15",
  "error": "No matching distribution found; available versions: none from the configured package source",
  "scope": "Does not establish absence of the published package. The configured execution environment could not supply it. Install the pinned requirements on the target lab environment and verify the production server there."
}
```

## Reproduction

```bash
python tools/run_release_verification.py
python tools/verify_release_consistency.py
python tools/write_test_report.py
```

Run after a declared code/tool/example/catalogue freeze. Build and installation are included. Keep unavailable external probes recorded as failures or pending; do not relabel them as passed. After final document packaging, run `python tools/verify_release_consistency.py --archive /absolute/path/release.zip` with audit output outside the packaged source tree to avoid changing the archive after verification.
