"""Independently reconcile current source, execution evidence and release bytes.

This reads results and cannot substitute for executing the frozen runner.
"""
from __future__ import annotations
import argparse
from collections import Counter
from datetime import datetime, timezone
import json
from pathlib import Path
import sys
import zipfile

from release_evidence import ROOT, manifest, manifest_hash, sha256, source_archive, wheel_record, wheel_source
sys.path.insert(0, str(ROOT))
from tools.verify_use_cases import executed_tests
from certigrade import __version__
from certigrade.service import REPORT_KINDS, extension_modules


def verify(archive=None):
    checks = []
    def add(name, passed, detail):
        checks.append({'check': name, 'passed': bool(passed), 'detail': detail})
    def read(name):
        path = ROOT / 'artifacts' / name
        return json.loads(path.read_text()) if path.exists() else {}
    suite = read('unittest_summary.json'); source = manifest()
    add('Executed source snapshot', suite.get('successful') is True and suite.get('source_unchanged_during_suite') is True
        and suite.get('source_sha256') == manifest_hash(source) and read('unittest_source_manifest.json') == source,
        {'current_source_sha256': manifest_hash(source), 'tests': suite.get('tests_run')})
    outcomes = executed_tests(ROOT / 'artifacts/unittest_output.txt'); counts = Counter(outcomes.values())
    add('Suite log/summary reconciliation', len(outcomes) == suite.get('tests_run') and counts.get('failed', 0) == suite.get('failures')
        and counts.get('error', 0) == suite.get('errors') and counts.get('skipped', 0) == suite.get('skipped')
        and sum(suite.get('tests_by_module', {}).values()) == suite.get('tests_run'), dict(counts))
    kinds = set(REPORT_KINDS)
    for module in extension_modules(): kinds.update(getattr(module, 'REPORT_KINDS', ()))
    pairs = []; groups = []
    for name, key in (('export_readback.json', 'checks'), ('extension_verification.json', 'exports'), ('v13_verification.json', 'checks'), ('v14_verification.json', 'exports')):
        value = read(name); rows = value.get(key, []); actual = {(r.get('kind'), r.get('format')) for r in rows}
        good = bool(rows) and all(r.get('read_back') == 'passed' and isinstance(r.get('row_count'), int) and r['row_count'] > 0 for r in rows)
        good = good and len(actual) == len(rows)
        if name == 'v14_verification.json': good = good and value.get('status') == 'passed' and value.get('export_count') == len(rows)
        else: good = good and value.get('failed') == 0 and value.get('passed') == len(rows) and value.get('every_report_populated') is True
        groups.append({'artifact': name, 'exports': len(rows), 'passed': good}); pairs.extend((r.get('kind'), r.get('format')) for r in rows)
    expected = {(kind, fmt) for kind in kinds for fmt in ('csv', 'json', 'xlsx', 'pdf')}
    add('Every registered populated report in four formats', all(g['passed'] for g in groups) and len(pairs) == len(set(pairs)) and set(pairs) == expected,
        {'report_kinds': len(kinds), 'exports': len(pairs), 'expected_exports': len(expected), 'groups': groups})
    frozen = read('sync_verification_run.json'); frozen_files = read('sync_frozen_source_manifest.json')
    required_steps = {'unittest', 'system', 'exports_core', 'exports_extension', 'exports_v13', 'exports_v14', 'load', 'catalogue', 'wheel_build', 'wheel_install', 'research_demo', 'benchmark_demo', 'javascript'}
    step_names = [s.get('name') for s in frozen.get('steps', [])]
    artifact_errors = []
    for step in frozen.get('steps', []):
        for name, digest in step.get('artifacts', {}).items():
            path = ROOT / 'artifacts' / name
            if not path.is_file() or sha256(path.read_bytes()) != digest: artifact_errors.append(name)
        if step.get('log'):
            path = ROOT / step['log']
            if not path.is_file() or sha256(path.read_bytes()) != step.get('log_sha256'): artifact_errors.append(step['log'])
    frozen_ok = (frozen.get('passed') is True and frozen.get('version') == __version__ and frozen.get('source_unchanged') is True
                 and frozen_files == manifest(include_tools=True) and frozen.get('source_sha256') == manifest_hash(frozen_files)
                 and set(step_names) == required_steps and len(step_names) == len(required_steps)
                 and all(s.get('passed') is True and s.get('source_unchanged') is True for s in frozen.get('steps', [])) and not artifact_errors)
    add('Every verification result bound to unchanged release source', frozen_ok,
        {'steps': step_names, 'artifact_hash_errors': artifact_errors, 'source_sha256': frozen.get('source_sha256')})
    catalogue = read('use_case_verification.json')
    refs = [r for case in catalogue.get('case_evidence', []) for r in case.get('referenced_tests', [])]
    add('Use-case interfaces and executed references', catalogue.get('passed') is True and catalogue.get('observed_suite_summary') == suite
        and catalogue.get('observed_test_count') == len(outcomes) and bool(refs)
        and all(r.get('observed_outcome') == 'passed' and outcomes.get(r.get('test_id')) == 'passed' for r in refs)
        and set(catalogue.get('report_kinds', {}).get('names', [])) == kinds
        and all(catalogue.get(key, {}).get('actual') == catalogue.get(key, {}).get('mapped') for key in ('api_actions', 'cli_commands', 'report_kinds')),
        {'cases': catalogue.get('cases'), 'reference_occurrences': len(refs), 'outcomes': dict(Counter(r.get('observed_outcome') for r in refs))})
    install = read('install_verification.json'); path = ROOT / 'dist' / str(install.get('wheel', 'missing'))
    try:
        with zipfile.ZipFile(path) as wheel: record = wheel_record(wheel); package = wheel_source(wheel)
        good = install.get('passed') is True and install.get('version') == __version__ and install.get('wheel_sha256') == sha256(path.read_bytes()) and install.get('source') == package and install.get('record') == record and install.get('all_imports_from_extracted_wheel') is True
        add('Current built wheel exact bytes and isolated installation', good, {'wheel': path.name, 'source': package, 'record': record})
    except (ValueError, OSError, zipfile.BadZipFile, KeyError) as exc:
        add('Current built wheel exact bytes and isolated installation', False, str(exc))
    js = read('javascript_syntax_v14.json'); rows = js.get('files', [])
    actual_js = {p.relative_to(ROOT).as_posix() for p in (ROOT / 'certigrade/static').glob('*.js')} | {p.relative_to(ROOT).as_posix() for p in (ROOT / 'tools').glob('browser*.mjs')}
    add('All current GUI/browser-script syntax files', js.get('passed') is True and {r.get('file') for r in rows} == actual_js and len(rows) == len(actual_js)
        and all(r.get('passed') is True and (ROOT / r['file']).is_file() and sha256((ROOT / r['file']).read_bytes()) == r.get('sha256') for r in rows), {'files': len(rows)})
    if archive:
        try: add('Final source ZIP complete and byte-identical', True, source_archive(archive))
        except (ValueError, OSError, zipfile.BadZipFile) as exc: add('Final source ZIP complete and byte-identical', False, str(exc))
    browser = read('browser_sync_status.json') or read('browser_v14_status.json')
    live = read('v14_live_model_probe.json'); dependency = read('dependency_install_status.json')
    return {'created_at': datetime.now(timezone.utc).isoformat(), 'version': __version__, 'passed': all(c['passed'] for c in checks), 'checks': checks,
            'tests': suite, 'frozen_run_started_at': frozen.get('started_at'), 'frozen_run_finished_at': frozen.get('finished_at'),
            'external_acceptance': {'browser': browser, 'live_model': live, 'production_dependency_install': dependency},
            'scope': 'Current local software/artifact consistency only. No proof of all inputs, live-model accuracy, production capacity or VCET acceptance.'}


def markdown(result):
    lines = ['# Independent synchronized-release assurance audit', '', f"Application **{result['version']}**. Generated {result['created_at']}.", '',
             f"Local frozen-source verification consistency: **{'PASS' if result['passed'] else 'NOT ESTABLISHED'}**. " + result['scope'], '',
             '| Check | Result | Evidence |', '|---|---|---|']
    for row in result['checks']:
        detail = json.dumps(row['detail'], ensure_ascii=False).replace('|', '\\|')
        lines.append(f"| {row['check']} | {'PASS' if row['passed'] else 'FAIL/PENDING'} | {detail} |")
    suite = result['tests']
    lines += ['', f"Recorded suite: {suite.get('tests_run')} tests, {suite.get('failures')} failures, {suite.get('errors')} errors, {suite.get('skipped')} skips; {suite.get('seconds')} seconds. These are executed cases, not a line/branch coverage percentage.", '',
              '## Limits and external acceptance', '',
              '- Source and tool hashes cover the same unchanged execution interval; generated documents are separately rendered and reviewed. Archive validation, when requested, checks every final distributable file and does not execute arbitrary archive code.',
              '- The 200-response/eight-worker concurrency exercise uses synthetic results. Engine benchmarks and research demos are explicitly synthetic; they do not establish model grading accuracy or the dissertation\'s real-hardware targets.',
              '- Report readback checks all registered CSV/JSON/XLSX/PDF combinations with populated records. XLSX is parsed with openpyxl; PDF text/record extraction is checked. This is not universal Excel interoperability or exhaustive PDF visual inspection.',
              '- Signed replay tests verify signatures, rights, tamper rejection and deterministic retained calculations; model judgments and genuine assessor labels still need independent academic validation.',
              '- Actual pinned Ollama/pretrained models, genuine human study participants, handwriting/diagram performance, external ERP destination receipt, campus TLS/service deployment and institutional acceptance require their real approved environment and data.', '']
    for name, body in result['external_acceptance'].items():
        lines += [f'### {name.replace("_", " ")}', '', '```json', json.dumps(body, indent=2, ensure_ascii=False), '```', '']
    lines += ['## Reproduction', '', '```bash', 'python tools/run_release_verification.py', 'python tools/verify_release_consistency.py', 'python tools/write_test_report.py', '```', '',
              'Run after a declared code/tool/example/catalogue freeze. Build and installation are included. Keep unavailable external probes recorded as failures or pending; do not relabel them as passed. After final document packaging, run `python tools/verify_release_consistency.py --archive /absolute/path/release.zip` with audit output outside the packaged source tree to avoid changing the archive after verification.', '']
    return '\n'.join(lines)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--archive', type=Path)
    parser.add_argument('--out', type=Path, default=ROOT / 'artifacts/sync_assurance_audit.json')
    parser.add_argument('--markdown', type=Path, default=ROOT / 'docs/SYNC_ASSURANCE_AUDIT.md')
    args = parser.parse_args(); result = verify(args.archive)
    for path, content in ((args.out, json.dumps(result, indent=2) + '\n'), (args.markdown, markdown(result))):
        path.parent.mkdir(parents=True, exist_ok=True); path.write_text(content, encoding='utf-8')
    print(json.dumps({'passed': result['passed'], 'checks': [{'check': c['check'], 'passed': c['passed']} for c in result['checks']]}, indent=2))
    raise SystemExit(0 if result['passed'] else 1)
