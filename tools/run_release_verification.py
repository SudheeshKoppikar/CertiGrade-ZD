"""Run sequential local release checks and bind every artifact to frozen bytes.

Run only after the source freeze. This command does not perform browser/model
acceptance, publish a release, or change application source files.
"""
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import secrets
import subprocess
import sys
import tempfile
import time
import tomllib

if __package__:
    from .release_evidence import ROOT, manifest, manifest_hash, sha256
else:
    from release_evidence import ROOT, manifest, manifest_hash, sha256


def now():
    return datetime.now(timezone.utc).isoformat()


def publish_benchmark_snapshot(artifacts,raw_output):
    """Update the named latest snapshot while preserving every prior result.

    The benchmark itself writes a unique immutable raw file. This explicitly
    mutable convenience snapshot is a byte-for-byte copy, not the evidence
    archive. Before replacing it, preserve any existing snapshot by content hash.
    """
    artifacts=Path(artifacts);raw_output=Path(raw_output)
    if raw_output.is_symlink():raise ValueError('Benchmark raw evidence must not be a symlink')
    raw=raw_output.read_bytes();json.loads(raw)
    latest=artifacts/'v14_benchmark_demo.json';history=artifacts/'benchmark_history';history.mkdir(exist_ok=True)
    paths=[raw_output,latest]
    if latest.is_symlink():raise ValueError('Benchmark latest snapshot must not be a symlink')
    if latest.exists():
        previous=latest.read_bytes();retained=history/('previous_'+sha256(previous)+'.json')
        try:os.link(latest,retained)
        except FileExistsError:
            if retained.is_symlink() or retained.read_bytes()!=previous:
                raise ValueError('Archived benchmark snapshot hash/name mismatch')
        paths.append(retained)
    descriptor,temporary=tempfile.mkstemp(prefix='.benchmark-snapshot-',suffix='.tmp',dir=artifacts)
    try:
        with os.fdopen(descriptor,'wb') as stream:
            stream.write(raw);stream.flush();os.fsync(stream.fileno())
        os.replace(temporary,latest)
    finally:Path(temporary).unlink(missing_ok=True)
    return {p.relative_to(artifacts).as_posix():sha256(p.read_bytes()) for p in paths}


def main():
    if not __debug__ or os.environ.get('PYTHONOPTIMIZE'):
        raise SystemExit('Run with assertions enabled and PYTHONOPTIMIZE unset.')
    root = ROOT
    artifacts = root / 'artifacts'; artifacts.mkdir(exist_ok=True)
    logs = artifacts / 'sync_verification_logs'; logs.mkdir(exist_ok=True)
    snapshot = manifest(root, include_tools=True)
    (artifacts / 'sync_frozen_source_manifest.json').write_text(json.dumps(snapshot, indent=2, sort_keys=True) + '\n')
    project = tomllib.loads((root / 'pyproject.toml').read_text())['project']
    wheel = f"dist/certigrade_zd-{project['version']}-py3-none-any.whl"
    py = sys.executable
    run_id = datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%f')+'_'+secrets.token_hex(4)
    demo_output = artifacts / ('sync_experiments_' + run_id)
    benchmark_output = artifacts / 'benchmark_history' / ('demo_' + run_id + '.json')
    steps = [
        ('unittest', [py, 'tools/run_tests.py'], ['unittest_summary.json', 'unittest_source_manifest.json', 'unittest_output.txt'], 600),
        ('system', [py, 'tools/verify_system.py'], ['system_verification.json'], 180),
        ('exports_core', [py, 'tools/verify_exports.py'], ['export_readback.json'], 180),
        ('exports_extension', [py, 'tools/verify_extensions.py'], ['extension_verification.json'], 180),
        ('exports_v13', [py, 'tools/verify_v13.py'], ['v13_verification.json'], 180),
        ('exports_v14', [py, 'tools/verify_v14.py'], ['v14_verification.json'], 240),
        ('load', [py, 'tools/verify_load.py', '--responses', '200', '--workers', '8'], ['load_verification.json'], 240),
        ('catalogue', [py, 'tools/verify_use_cases.py'], ['use_case_verification.json'], 90),
        ('wheel_build', [py, '-m', 'pip', 'wheel', '--no-deps', '--no-build-isolation', '--no-cache-dir', '--wheel-dir', 'dist', '.'], [], 180),
        ('wheel_install', [py, 'tools/verify_install.py', wheel], ['install_verification.json'], 180),
        ('research_demo', [py, '-m', 'experiments.workflow', 'demo', '--out', str(demo_output), '--n', '40'], [], 240),
        ('benchmark_demo', [py, 'tools/v14_benchmark.py', '--package', 'examples/dissertation_package_v14.json', '--cases', 'examples/v14_benchmark_cases.json', '--mode', 'demo', '--output', str(benchmark_output)], [benchmark_output.relative_to(artifacts).as_posix(), 'v14_benchmark_demo.json'], 180),
    ]
    result = {'schema': 'certigrade-frozen-verification-v1', 'version': project['version'], 'started_at': now(),
              'source_sha256': manifest_hash(snapshot), 'source_scope': 'Application, experiments, tests, tools and build/dependency metadata; documents/artifacts are generated outputs.',
              'steps': [], 'scope': 'Local software, package and synthetic fixture verification; external acceptance is recorded separately.'}
    environment = {**os.environ, 'CERTIGRADE_PROVIDER': 'demo', 'PYTHONUNBUFFERED': '1', 'PIP_DISABLE_PIP_VERSION_CHECK': '1'}
    def save():
        result['finished_at'] = now()
        result['source_unchanged'] = manifest(root, include_tools=True) == snapshot
        result['passed'] = result['source_unchanged'] and len(result['steps']) == len(steps) + 1 and all(s['passed'] for s in result['steps'])
        (artifacts / 'sync_verification_run.json').write_text(json.dumps(result, indent=2) + '\n')
    for name, command, outputs, timeout in steps:
        if manifest(root, include_tools=True) != snapshot:
            save(); raise SystemExit('Frozen source changed before step: ' + name)
        print('Running ' + name, flush=True)
        begin = time.perf_counter(); started = now()
        log = logs / (name + '.txt')
        try:
            # Publish once after the child exits. A directly redirected file
            # can expose partial output to a concurrently synchronized workspace.
            process = subprocess.run(command, cwd=root, env=environment, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=timeout)
            captured = process.stdout
            code = process.returncode; error = None
        except (subprocess.TimeoutExpired, OSError) as exc:
            code = None; error = str(exc)
            captured = getattr(exc, 'stdout', None) or b''
        temporary_log = log.with_suffix('.txt.tmp')
        temporary_log.write_bytes(captured)
        temporary_log.replace(log)
        unchanged = manifest(root, include_tools=True) == snapshot
        benchmark_hashes = {}
        if name == 'benchmark_demo' and code == 0:
            try:benchmark_hashes = publish_benchmark_snapshot(artifacts,benchmark_output)
            except (OSError,ValueError) as exc:
                code = 1; error = 'Benchmark snapshot publication failed: '+str(exc)
        output_hashes = {name: sha256((artifacts / name).read_bytes()) for name in outputs if (artifacts / name).is_file()}
        output_hashes.update(benchmark_hashes)
        if name == 'wheel_build' and (root / wheel).is_file():
            output_hashes['../' + wheel] = sha256((root / wheel).read_bytes())
        if name == 'research_demo' and demo_output.is_dir():
            output_hashes.update({p.relative_to(artifacts).as_posix(): sha256(p.read_bytes()) for p in demo_output.rglob('*') if p.is_file()})
        step = {'name': name, 'command': command, 'started_at': started, 'finished_at': now(), 'seconds': round(time.perf_counter() - begin, 3),
                'return_code': code, 'error': error, 'source_unchanged': unchanged, 'artifacts': output_hashes,
                'log': log.relative_to(root).as_posix(), 'log_sha256': sha256(log.read_bytes()) if log.exists() else None,
                'passed': code == 0 and unchanged and len(output_hashes) >= len(outputs)}
        result['steps'].append(step); save()
        print(name + ': ' + ('passed' if step['passed'] else 'FAILED'), flush=True)
        if not step['passed']:
            raise SystemExit('Inspect ' + str(log))
    js_files = sorted((root / 'certigrade/static').glob('*.js')) + sorted((root / 'tools').glob('browser*.mjs'))
    javascript = {'recorded_at': now(), 'scope': 'Node syntax only; no rendered GUI interaction.', 'files': []}
    for path in js_files:
        process = subprocess.run(['node', '--check', str(path)], capture_output=True, text=True, timeout=30)
        javascript['files'].append({'file': path.relative_to(root).as_posix(), 'sha256': sha256(path.read_bytes()), 'passed': process.returncode == 0, 'error': process.stderr})
    javascript['passed'] = bool(js_files) and all(row['passed'] for row in javascript['files'])
    js_path = artifacts / 'javascript_syntax_v14.json'; js_path.write_text(json.dumps(javascript, indent=2) + '\n')
    result['steps'].append({'name': 'javascript', 'command': ['node', '--check', '<each recorded file>'], 'passed': javascript['passed'],
                            'source_unchanged': manifest(root, include_tools=True) == snapshot, 'artifacts': {js_path.name: sha256(js_path.read_bytes())}})
    save()
    print(json.dumps({'passed': result['passed'], 'steps': len(result['steps']), 'source_unchanged': result['source_unchanged'], 'source_sha256': result['source_sha256']}, indent=2))
    return 0 if result['passed'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
