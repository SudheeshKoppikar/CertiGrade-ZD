"""Generate v1.4 verification documentation from recorded artifacts only.

This command does not run tests, install dependencies or replace blocked probes.
It reports absent, stale and failed evidence instead of assuming a release pass.
Refresh the final test/export/wheel artifacts after all source edits, then run:
    python tools/write_test_report.py
"""
from __future__ import annotations

import argparse
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from certigrade import __version__
from certigrade.service import REPORT_KINDS, extension_modules

FORMATS = ('csv', 'json', 'xlsx', 'pdf')
GROUPS = (
    ('Core reports', 'export_readback.json', 'checks'),
    ('Earlier extension reports', 'extension_verification.json', 'exports'),
    ('Version 1.3 extension reports', 'v13_verification.json', 'checks'),
    ('Version 1.4 extension reports', 'v14_verification.json', 'exports'),
)


def cell(value):
    return str(value).replace('|', '\\|').replace('\n', ' ').replace('\r', ' ')


def load(name):
    path = ROOT / 'artifacts' / name
    if not path.is_file():
        return None
    value = json.loads(path.read_text(encoding='utf-8'))
    if not isinstance(value, dict):
        raise ValueError(f'{name}: expected a JSON object')
    return value


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def database_ok(value):
    return (isinstance(value, dict) and value.get('integrity') == 'ok'
            and value.get('audit_valid') is True and value.get('foreign_key_errors') == []
            and str(value.get('schema_version')) == '5'
            and value.get('schema_objects', {}).get('verified') is True)


def build_report():
    warnings = []
    artifacts = {}

    def evidence(name):
        value = load(name)
        if value is not None:
            artifacts[name] = value
        return value

    suite = evidence('unittest_summary.json')
    if suite is None:
        raise ValueError('unittest_summary.json is required; do not infer test outcomes from source files')
    counts = suite.get('tests_by_module', {})
    if not isinstance(counts, dict) or sum(counts.values()) != suite.get('tests_run'):
        raise ValueError('Recorded per-module test counts do not reconcile with tests_run')
    suite_pass = (suite.get('successful') is True and suite.get('failures') == 0
                  and suite.get('errors') == 0)
    if not suite_pass:
        warnings.append('The recorded automated suite contains a failure/error or is not marked successful.')
    missing_modules = sorted(p.stem for p in (ROOT / 'tests').glob('test_*.py') if p.stem not in counts)
    if missing_modules:
        warnings.append('Current test modules absent from the recorded suite: ' + ', '.join(missing_modules) + '.')
    suite_path = ROOT / 'artifacts/unittest_summary.json'
    newer = [p.relative_to(ROOT).as_posix() for directory in ('certigrade', 'experiments', 'tests')
             for p in (ROOT / directory).rglob('*')
             if p.is_file() and p.suffix in {'.py', '.sql', '.js', '.html', '.css'}
             and p.stat().st_mtime_ns > suite_path.stat().st_mtime_ns]
    if newer:
        warnings.append(f'{len(newer)} source/test files have modification times after the recorded suite summary. '
                        'Rerun the final suite after freezing changes; timestamps are only a freshness warning, not code attestation.')

    kinds = set(REPORT_KINDS)
    for module in extension_modules():
        kinds.update(getattr(module, 'REPORT_KINDS', ()))
    expected = {(kind, fmt) for kind in kinds for fmt in FORMATS}
    observed = []
    export_rows = []
    groups_ok = True
    for title, filename, rows_key in GROUPS:
        body = evidence(filename)
        if body is None:
            export_rows.append(f'| {title} | Not recorded | — | — |')
            warnings.append(filename + ' is missing.')
            groups_ok = False
            continue
        rows = body.get(rows_key, [])
        pairs = [(r.get('kind'), r.get('format')) for r in rows]
        actual_kinds = {k for k, _ in pairs}
        accepted = [r for r in rows if r.get('read_back') == 'passed' and isinstance(r.get('row_count'), int) and r['row_count'] > 0]
        passed = (len(accepted) == len(rows) and bool(rows) and len(pairs) == len(set(pairs))
                  and set(pairs) == {(k, f) for k in actual_kinds for f in FORMATS})
        if filename == 'v14_verification.json':
            passed = passed and body.get('status') == 'passed' and body.get('export_count') == len(rows)
        else:
            passed = passed and body.get('failed') == 0 and body.get('passed') == len(rows) and body.get('every_report_populated') is True
        passed = passed and body.get('report_kind_count', body.get('report_kinds')) == len(actual_kinds)
        if not passed:
            warnings.append(filename + ' does not establish a complete consistent populated four-format readback pass.')
        groups_ok = groups_ok and passed
        observed.extend(pairs)
        export_rows.append(f"| {title} | {'Recorded pass' if passed else 'Incomplete/failed evidence'} | {len(actual_kinds)} | {len(accepted)}/{len(rows)} |")
    exports_complete = groups_ok and len(observed) == len(set(observed)) and set(observed) == expected
    if not exports_complete:
        warnings.append('Recorded populated exports do not reconcile exactly once with every current registered report/format.')

    inventory = evidence('schema_v14_inventory.json') or {}
    install = evidence('install_verification.json')
    wheel_path = ROOT / 'dist' / str((install or {}).get('wheel', 'missing'))
    installed = bool(install and install.get('version') == __version__ and install.get('passed') is True and database_ok(install.get('schema'))
                     and install.get('source', {}).get('all_source_bytes_match') is True
                     and install.get('record', {}).get('all_hashes_verified') is True
                     and install.get('all_imports_from_extracted_wheel') is True
                     and wheel_path.is_file() and install.get('wheel_sha256') == digest(wheel_path))
    if installed:
        install_text = (f"Recorded **pass** for `{cell(install['wheel'])}`, application {__version__}, schema 5. "
                        f"Its integrity, foreign-key, audit and exact schema checks passed; "
                        f"{install['schema']['schema_objects'].get('objects', 'unrecorded')} schema objects were checked.")
    elif install:
        install_text = (f"**Current wheel acceptance pending.** The retained record is version {cell(install.get('version'))}, "
                        f"wheel `{cell(install.get('wheel'))}`, passed={cell(install.get('passed'))}, "
                        f"schema {cell(install.get('schema', {}).get('schema_version'))}. "
                        f"It does not establish successful installation of application {__version__}/schema 5.")
        warnings.append(f'Refresh installation verification using the final version {__version__} wheel.')
    else:
        install_text = '**Not recorded.** Build and verify the final wheel.'
        warnings.append('install_verification.json is missing.')

    dependency = evidence('dependency_install_status.json') or {}
    if dependency:
        dependency_text = (f"Recorded dependency attempt for `{cell(dependency.get('package'))}`: "
                           f"attempted={cell(dependency.get('attempted'))}, installed={cell(dependency.get('installed'))}. "
                           f"Command: `{cell(dependency.get('command'))}`. "
                           f"Outcome: {cell(dependency.get('error', 'See artifact'))}. "
                           f"{cell(dependency.get('scope', ''))}")
        if dependency.get('installed') is not True:
            warnings.append('The recorded dependency-install attempt did not complete; production serving remains unverified.')
    else:
        dependency_text = 'No separate dependency-install attempt record is present.'
    missing_runtime = [k for k, v in (install or {}).get('runtime_dependency_versions', {}).items() if v is None]
    if missing_runtime:
        dependency_text += ' The wheel-check environment recorded missing runtime packages: ' + ', '.join(missing_runtime) + '. Package asset checks are distinct from exercising those runtime services.'

    load_case = evidence('load_verification.json') or {}
    load_ok = load_case.get('passed') is True and database_ok(load_case.get('integrity'))
    load_text = (f"Recorded schema-5 synthetic concurrency **{'pass' if load_ok else 'not established'}**: "
                 f"{load_case.get('responses', 'unrecorded')} responses, {load_case.get('concurrent_workers', 'unrecorded')} workers, "
                 f"{load_case.get('idempotent_retries', 'unrecorded')} duplicate retries and "
                 f"{load_case.get('unique_results', 'unrecorded')} persisted results. "
                 f"Intake {load_case.get('intake_seconds', 'unrecorded')} s; fixture processing "
                 f"{load_case.get('worker_seconds', 'unrecorded')} s; a 50-response page "
                 f"{load_case.get('page_50_seconds', 'unrecorded')} s.")
    if not load_ok:
        warnings.append('A passing current schema-5 load/integrity record is absent.')

    javascript = evidence('javascript_syntax_v14.json') or {}
    js_rows = javascript.get('files', [])
    syntax_current = bool(js_rows) and javascript.get('passed') is True and all(
        row.get('passed') is True and (ROOT / row.get('file', '')).is_file()
        and digest(ROOT / row['file']) == row.get('sha256') for row in js_rows)
    syntax_text = (f"JavaScript syntax evidence covers {len(js_rows)} files; all current file hashes reconcile: "
                   f"{str(syntax_current).lower()}. This is syntax validation only.")
    if not syntax_current:
        warnings.append('A complete current JavaScript syntax/hash record is not established.')
    browser = evidence('browser_sync_status.json') or evidence('browser_v14_status.json') or {}
    live = evidence('v14_live_model_probe.json') or {}
    browser_status = cell(browser.get('status', 'not recorded'))
    browser_pass = browser.get('passed') is True and browser.get('status') in {'passed', 'completed'}
    live_pass = live.get('passed') is True
    if not browser_pass:
        warnings.append('Rendered browser acceptance remains pending: ' + cell(browser.get('reason', 'No current successful run recorded.')))
    if not live_pass:
        warnings.append('Actual pinned local-model acceptance remains pending; the probe is missing or failed.')
    live_rows = '\n'.join(f"| {cell(r.get('name'))} | {'Passed' if r.get('passed') is True else 'Failed/blocked'} | {cell(r.get('error', r.get('blocked_by', 'See probe')))} |" for r in live.get('checks', []))
    if not live_rows:
        live_rows = '| No current probe | Not recorded | Run the actual configured service probe. |'
    additions = artifacts.get('v14_verification.json') or {}
    integration_rows = '\n'.join(f"| {cell(r.get('check'))} | {'Recorded pass' if r.get('passed') is True else 'Not passed'} |" for r in additions.get('checks', []))
    if not integration_rows:
        integration_rows = '| Current 1.4 integration artifact | Not recorded |'
    candidates = [x for x in (evidence('use_case_verification.json'), evidence('use_case_verification_v14_static.json')) if x]
    catalogue = max(candidates, key=lambda x: (x.get('catalogue_version') == '1.4',
                    x.get('observed_suite_summary') == suite,
                    x.get('observed_test_count') == suite.get('tests_run'))) if candidates else None
    ledger_text = 'No use-case ledger artifact is present.'
    if catalogue:
        current_interfaces = (catalogue.get('catalogue_version') == '1.4' and catalogue.get('passed') is True
            and all(catalogue.get(k, {}).get('actual') == catalogue.get(k, {}).get('mapped') for k in ('api_actions','cli_commands','report_kinds'))
            and set(catalogue.get('report_kinds', {}).get('names', [])) == kinds)
        current_execution = (catalogue.get('observed_suite_summary') == suite
                             and catalogue.get('observed_test_count') == suite.get('tests_run'))
        ledger_text = (f"The selected interface ledger records catalogue {cell(catalogue.get('catalogue_version'))}, "
                       f"{catalogue.get('cases', 'unrecorded')} defined use cases, "
                       f"{catalogue.get('api_actions', {}).get('actual', 'unrecorded')} API actions, "
                       f"{catalogue.get('cli_commands', {}).get('actual', 'unrecorded')} CLI commands and "
                       f"{catalogue.get('report_kinds', {}).get('actual', 'unrecorded')} report kinds. "
                       f"Current interface reconciliation: {str(current_interfaces).lower()}. "
                       f"Its {catalogue.get('observed_test_count', 'unrecorded')} observed test outcomes "
                       + ('reconcile with this recorded suite.' if current_execution else
                          'do not reconcile with this suite; its execution references must be refreshed after the final test run.')
                       + ' An interface mapping is not proof of every conceivable scenario or authentic institutional acceptance.')
    benchmark = evidence('v14_benchmark_demo.json') or {}
    current_manifest = {p.relative_to(ROOT).as_posix(): digest(p)
                        for directory in ('certigrade', 'experiments', 'tests')
                        for p in sorted((ROOT / directory).rglob('*'))
                        if p.is_file() and p.suffix in {'.py', '.sql', '.js', '.html', '.css'}}
    source_hash = hashlib.sha256(json.dumps(current_manifest, sort_keys=True).encode())
    tested_manifest = evidence('unittest_source_manifest.json')
    source_attested = (tested_manifest == current_manifest and suite.get('source_unchanged_during_suite') is True
                       and suite.get('source_sha256') == source_hash.hexdigest())
    source_text = ('The suite recorded identical source/test bytes before and after execution, and its retained per-file manifest exactly matches the current files.'
                   if source_attested else 'Exact source/test-byte reconciliation with the executed suite is not established; current-file hashes alone cannot retroactively attest an earlier execution.')
    if tested_manifest is not None and not source_attested:
        warnings.append('Recorded executed source/test manifest does not reconcile with current files or the suite hash.')
    frozen = evidence('sync_verification_run.json') or {}
    frozen_manifest = evidence('sync_frozen_source_manifest.json')
    from tools.release_evidence import manifest, manifest_hash
    frozen_ok = (frozen.get('passed') is True and frozen.get('version') == __version__
                 and frozen.get('source_unchanged') is True and frozen_manifest == manifest(include_tools=True)
                 and frozen.get('source_sha256') == manifest_hash(frozen_manifest))
    if frozen_ok:
        for step in frozen.get('steps', []):
            for name, expected_hash in step.get('artifacts', {}).items():
                artifact_path = ROOT / 'artifacts' / name
                if not artifact_path.is_file() or digest(artifact_path) != expected_hash:
                    frozen_ok = False
    if not frozen_ok:
        warnings.append('The sequential source-bound release verification record is absent, stale or inconsistent; retained export results alone are not current-source attestation.')
    evidence_rows = '\n'.join(f'| `{name}` | `{digest(ROOT / "artifacts" / name)}` |' for name in sorted(artifacts))
    modules = '\n'.join(f'| `{cell(name)}` | {count} |' for name, count in sorted(counts.items()))
    outstanding = '\n'.join('- ' + item for item in warnings) or '- No recorded release-evidence inconsistency was detected by this generator. External acceptance still requires the checks below.'
    generated = datetime.now(timezone.utc).isoformat(timespec='seconds')
    text = f'''# Recorded verification: CertiGrade-ZD {__version__}

Generated {generated} from the retained artifacts. Database target: **schema 5**. This report records what ran and what remains unavailable; it is not proof of all possible use cases, academic validity or a defect-free system. Generation does not execute any tests or turn absent/blocked evidence into a pass.

## Automated suite

The recorded suite ran **{suite['tests_run']} tests**, with **{suite.get('failures')} failures, {suite.get('errors')} errors and {suite.get('skipped')} skips** in {suite.get('seconds')} seconds. Recorded outcome: **{'successful' if suite_pass else 'not successful'}**. Runtime: Python {suite.get('python')}, SQLite {suite.get('sqlite')}, {cell(suite.get('platform'))}.

These counts describe `artifacts/unittest_summary.json` and its associated `unittest_output.txt`; they must be refreshed after the final source freeze. Counts by module are execution inventory, not a line/branch-coverage percentage. New modules or later source edits are explicitly flagged below.

Sequential source-bound local release checks reconcile with the current source, tools, examples, catalogue and artifact hashes: **{str(frozen_ok).lower()}**. See `docs/SYNC_ASSURANCE_AUDIT.md` for the independent report/installation/log reconciliation and retained external limitations.

| Test module | Recorded tests |
|---|---:|
{modules}

## Current release-evidence gaps

{outstanding}

No actual VCET grading accuracy, handwriting accuracy, live destination receipt or institutional acceptance is inferred from these checks. Failures listed here are retained rather than omitted from the release record.

## Version 1.4 integrated workflows

The retained integration artifact has status **{cell(additions.get('status', 'not recorded'))}**. Its sources are synthetic and its faculty accounts are test accounts.

| Integration check | Recorded outcome |
|---|---|
{integration_rows}

The monitoring/verification scenario uses actual application monitoring and policy functions over stored synthetic reference labels. The clock is moved only to make a due schedule immediately executable; no health/probability success is substituted. Faculty verification and later stale withholding remain separate from official final marks. The B0 research case executes the algorithm locally on synthetic annotations; it is not a live LLM accuracy result. The three synthetic study participants establish software sequence/condition behavior, not a human usability or automation-bias finding.

Numerical tests exercise declared fuzzy node rules, CNFN/matching variants, diagnostics, calibration, finite-sample conformal boundaries and bounded retries. Signed-archive tests exercise signatures, external trust, rights grants, retained histories, tamper rejection and deterministic replay boundaries. These are tested contracts, not proof that authentic source labels or model judgments are correct.

## Populated reports and independent readback

The current application registry contains **{len(kinds)} report kinds**, each with CSV, JSON, XLSX and PDF, for **{len(expected)} expected combinations**. Reconciliation with recorded populated readers: **{'complete' if exports_complete else 'incomplete'}**.

| Report group | Evidence status | Distinct kinds | Successful populated readbacks / recorded |
|---|---|---:|---:|
{chr(10).join(export_rows)}

Readers reopen real generated bytes using csv/json, openpyxl and pypdf. Each counted successful record has positive row count and a passed read-back result; every current kind/format must appear exactly once across the four groups to establish completeness. Data are synthetic, including model provenance fixtures and injected outbound transport receipts. PDF text extraction is not every page's visual QA; openpyxl readback is not every spreadsheet application's interoperability. ERP-specific batch contracts may expose fewer formats than general reports.

The supplied OCR scenarios use clean generated English print and require actual installed OCR/PDF executables when exercised. They do not establish handwriting/Marathi recognition or automatic diagram interpretation. Diagram/mixed originals retain a faculty route. Academic report fixtures use explicit artificial policy/roster/marks, not inferred VCET grading regulations.

## Database, installation and local load

The schema inventory records {inventory.get('tables', 'unrecorded')} tables, {inventory.get('columns', 'unrecorded')} columns, {inventory.get('foreign_key_columns', 'unrecorded')} foreign-key columns, {inventory.get('triggers', 'unrecorded')} triggers and {inventory.get('schema_objects', 'unrecorded')} schema objects. This is an introspection inventory; a deployed database still needs its own `check` result.

{install_text}

Wheel verification checks packaged assets, isolated imports and a newly initialized database. It does not claim a clean dependency download or a deployed Waitress/TLS service. Current installed runtime-dependency versions, when measured, are recorded in the wheel artifact.

{dependency_text}

{load_text}

These are local synthetic application timings, not LLM throughput, sustained OCR capacity, campus network performance or multi-host failover. The separate `v14_benchmark_demo.json` is explicitly a synthetic engine benchmark and cannot substantiate model latency. No real GPU/model accuracy measurement is inferred from a synthetic benchmark. Successful database hashes/constraints do not detect replacement of an entire database and keys without an independently retained checkpoint.

## Browser and actual-model status

Current browser artifact: **{browser_status}**, passed={cell(browser.get('passed', False))}. Reason: {cell(browser.get('reason', 'No current successful rendered run is recorded.'))}

{syntax_text}

JavaScript syntax and HTTP transport checks are useful but do not establish rendered layout, focus/keyboard behavior, accessible controls, clicks or browser downloads. Only a successful actual browser run can close that gate.

Current live probe: passed={str(live_pass).lower()}, endpoint `{cell(live.get('endpoint', 'not recorded'))}`, academic_acceptance={cell(live.get('academic_acceptance', False))}.

| Actual service probe | Outcome | Recorded cause |
|---|---|---|
{live_rows}

A live connectivity/structured-output pass would still not establish academic acceptance. Authentic held-out faculty data, selected pinned model/embedding/verifier assets, hardware measurements and institutional sign-off remain required. Local synthetic providers are never substituted for failed real service probes. Any optional pretrained B1 run requires its actual pinned local weights and tokenizer; small fixture or tanh-encoder runs do not establish pretrained-model accuracy. Optional crossed mixed-effects analysis requires pandas/statsmodels, suitable measured rows, successful convergence and retained results; absence of an executed fit is not a pass.

## Traceability and evidence custody

{ledger_text}

Use `docs/DISSERTATION_TRACEABILITY_V14.md` for the current 22 functional requirements, six use cases, B0–B7 and 14 ablation families. This matrix maps implementation and procedures; authentic experiments, consented faculty study, numerical performance targets and VCET deployment acceptance remain distinct deliverables.

Source/test manifest digest at report generation: `{source_hash.hexdigest()}`. **Executed-source reconciliation: {str(source_attested).lower()}.** {source_text} The following hashes identify the exact evidence consumed:

| Artifact under `artifacts/` | SHA-256 |
|---|---|
{evidence_rows}

## Reproduce and update

Install the documented dependencies/native tools, freeze the source, and run the supplied harnesses. Use a disposable database for fixtures and retain actual failures:

```console
python tools/run_tests.py
python tools/verify_exports.py --out artifacts/export_readback.json
python tools/verify_extensions.py
python tools/verify_v13.py
python tools/verify_v14.py --output artifacts/v14_verification.json
python tools/verify_load.py
python -m pip wheel --no-deps --no-build-isolation --wheel-dir dist .
python tools/verify_install.py dist/certigrade_zd-{__version__}-py3-none-any.whl --out artifacts/install_verification.json
python tools/write_test_report.py
```

Build the wheel before its verification command; the student/module guides explain the environment, GUI/native tools and actual-model setup. Run browser and actual-model probes only with their real prerequisites, preserve failed attempts, and regenerate this report after updating artifacts. The report writer itself does not rerun or repair evidence. Institutional evaluation additionally covers approved grading/attainment policies, source and participant rights, candidate identity/ERP mappings, actual delivery receipt, TLS/service operations and a restore drill.
'''
    return text, {'recorded_tests': suite['tests_run'], 'suite_recorded_successful': suite_pass,
                  'source_or_test_changes_after_suite': len(newer), 'executed_source_manifest_matches': source_attested, 'missing_recorded_test_modules': missing_modules,
                  'report_kinds': len(kinds), 'expected_export_combinations': len(expected),
                  'populated_exports_complete': exports_complete, 'current_wheel_verified': installed,
                  'browser_passed': browser_pass, 'live_probe_passed': live_pass, 'warnings': len(warnings)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, default=ROOT / 'docs/TEST_RESULTS_V14.md')
    args = parser.parse_args()
    text, status = build_report()
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(text, encoding='utf-8')
    print(json.dumps({'output': str(args.out), **status}, indent=2))


if __name__ == '__main__':
    main()
