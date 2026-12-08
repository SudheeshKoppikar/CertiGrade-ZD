"""Check the use-case ledger against actual public code, schemas and test evidence.

Catalogue coverage is not runtime correctness or proof of exhaustive real-world use.
No application action or external request is performed by this verifier.
"""
from __future__ import annotations
import argparse
import ast
from collections import Counter
import hashlib
import json
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))


def test_registry():
    result = {}
    for path in sorted((ROOT / 'tests').glob('test_*.py')):
        tree = ast.parse(path.read_text(encoding='utf-8'))
        for cls in tree.body:
            if isinstance(cls, ast.ClassDef):
                for node in cls.body:
                    if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and node.name.startswith('test_'):
                        result[(str(path.relative_to(ROOT)), cls.name + '.' + node.name)] = path.stem + '.' + cls.name + '.' + node.name
    return result


def executed_tests(path):
    if not path.exists():
        return {}
    result = {}
    # unittest emits a test's first docstring line on a separate line before
    # its outcome. Associate only that explicit outcome with the pending ID.
    pattern = re.compile(r'^test_\S+ \(([^)]+)\)(?: \.\.\. (ok|FAIL|ERROR|skipped.*))?$')
    continuation = re.compile(r'^.* \.\.\. (ok|FAIL|ERROR|skipped.*)$')
    pending = None
    for line in path.read_text(encoding='utf-8').splitlines():
        match = pattern.match(line)
        if match:
            pending = match[1].removeprefix('tests.')
            outcome = match[2]
        elif pending and (match := continuation.match(line)):
            outcome = match[1]
        else:
            continue
        if outcome:
            result[pending] = 'passed' if outcome == 'ok' else 'failed' if outcome == 'FAIL' else 'error' if outcome == 'ERROR' else 'skipped'
            pending = None
    return result


def verify(catalogue, test_log, summary_path):
    from certigrade import integrations
    from certigrade.service import Service, REPORT_KINDS, extension_modules
    modules = list(extension_modules())
    actual_actions = {name.removeprefix('_action_') for name in dir(Service) if name.startswith('_action_')}
    actual_actions.update({'login', 'logout'})
    actual_actions.update(integrations.PUBLIC_ACTIONS)
    actual_reports = set(REPORT_KINDS)
    for module in modules:
        actual_actions.update(module.ACTIONS)
        actual_reports.update(getattr(module, 'REPORT_KINDS', ()))
    cli_tree = ast.parse((ROOT / 'certigrade/__main__.py').read_text())
    actual_cli = {n.args[0].value for n in ast.walk(cli_tree) if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute) and n.func.attr == 'add_parser' and n.args and isinstance(n.args[0], ast.Constant) and isinstance(n.args[0].value, str)}
    actual_tables = set()
    for path in (ROOT / 'certigrade').glob('*.sql'):
        actual_tables.update(re.findall(r'CREATE TABLE IF NOT EXISTS\s+(\w+)', path.read_text(), re.I))
    actual_tables.add('sqlite_schema')
    registry, observed = test_registry(), executed_tests(test_log)
    errors, ids, mapped_actions, mapped_reports, mapped_cli = [], [], set(), set(), set()
    evidence = []
    required = {'id', 'title', 'actors', 'preconditions', 'main_flow', 'alternate_and_error_flows', 'state_effects', 'interfaces', 'database_tables', 'reports', 'automated_evidence', 'implementation_status', 'limitations'}
    statuses = {'implemented_with_local_acceptance', 'partial_with_explicit_limits', 'not_implemented', 'local_validation_required'}
    for case in catalogue.get('cases', []):
        missing = required - case.keys()
        if missing:
            errors.append(f"{case.get('id')}: missing fields {sorted(missing)}")
            continue
        cid = case['id']; ids.append(cid)
        if not re.fullmatch(r'OP-\d{2,3}', cid): errors.append(f'{cid}: malformed ID')
        if case['implementation_status'] not in statuses: errors.append(f'{cid}: unknown scope status')
        for key in ('title', 'state_effects'):
            if not isinstance(case[key], str) or not case[key].strip(): errors.append(f'{cid}: empty {key}')
        for key in ('actors', 'preconditions', 'main_flow', 'alternate_and_error_flows'):
            if not isinstance(case[key], list) or not case[key] or any(not isinstance(v, str) or not v.strip() for v in case[key]): errors.append(f'{cid}: invalid {key}')
        interface = case['interfaces']
        if set(interface) != {'gui', 'api_actions', 'cli'}: errors.append(f'{cid}: invalid interface keys')
        actions, reports, commands = set(interface.get('api_actions', [])), set(case['reports']), set(interface.get('cli', []))
        for label, unknown in [('API', actions - actual_actions), ('report', reports - actual_reports), ('CLI', commands - actual_cli), ('table', set(case['database_tables']) - actual_tables)]:
            if unknown: errors.append(f'{cid}: unknown {label} {sorted(unknown)}')
        mapped_actions.update(actions); mapped_reports.update(reports); mapped_cli.update(commands)
        refs = []
        for ref in case['automated_evidence']:
            key = (ref.get('file'), ref.get('test'))
            if key not in registry:
                errors.append(f'{cid}: unknown test reference {key}')
                continue
            name = registry[key]
            refs.append({'test_id': name, 'observed_outcome': observed.get(name, 'not_observed')})
        evidence.append({'id': cid, 'implementation_status': case['implementation_status'], 'referenced_tests': refs,
                         'execution_summary': dict(Counter(r['observed_outcome'] for r in refs)),
                         'claim': 'Named regression outcomes cover tested inputs only; they do not by themselves close institutional acceptance.'})
    if len(set(ids)) != len(ids): errors.append('Duplicate operational IDs')
    for prefix, values in [('API actions', actual_actions - mapped_actions), ('CLI commands', actual_cli - mapped_cli), ('reports', actual_reports - mapped_reports)]:
        if values: errors.append(f'Unmapped {prefix}: {sorted(values)}')
    source_files = sorted(p for folder in ('certigrade', 'tests') for p in (ROOT / folder).rglob('*') if p.suffix in {'.py', '.sql', '.js', '.css', '.html'})
    digest = hashlib.sha256()
    for path in source_files:
        digest.update(str(path.relative_to(ROOT)).encode()); digest.update(b'\0'); digest.update(path.read_bytes()); digest.update(b'\0')
    summary = json.loads(summary_path.read_text()) if summary_path.exists() else None
    return {'catalogue_version': catalogue.get('catalogue_version'), 'passed': not errors, 'errors': errors,
            'scope': 'Static ledger completeness against implemented public interfaces, report registries, SQL tables and named test methods; not a defect-free or institutional certification.',
            'cases': len(ids), 'case_statuses': dict(Counter(c['implementation_status'] for c in catalogue.get('cases', []))),
            'api_actions': {'actual': len(actual_actions), 'mapped': len(actual_actions & mapped_actions), 'names': sorted(actual_actions)},
            'cli_commands': {'actual': len(actual_cli), 'mapped': len(actual_cli & mapped_cli), 'names': sorted(actual_cli)},
            'report_kinds': {'actual': len(actual_reports), 'mapped': len(actual_reports & mapped_reports), 'names': sorted(actual_reports)},
            'catalogue_sha256': hashlib.sha256(json.dumps(catalogue, sort_keys=True).encode()).hexdigest(),
            'source_and_test_sha256': digest.hexdigest(), 'observed_test_log': str(test_log.relative_to(ROOT)) if test_log.is_relative_to(ROOT) else str(test_log),
            'observed_log_sha256': hashlib.sha256(test_log.read_bytes()).hexdigest() if test_log.exists() else None,
            'observed_test_count': len(observed), 'observed_suite_summary': summary,
            'evidence_caveat': 'Outcomes are read from the supplied latest test log, not generated by this command. Rerun the suite after code changes and then rerun this verifier.',
            'case_evidence': evidence}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, default=ROOT / 'artifacts/use_case_verification.json')
    parser.add_argument('--test-log', type=Path, default=ROOT / 'artifacts/unittest_output.txt')
    parser.add_argument('--test-summary', type=Path, default=ROOT / 'artifacts/unittest_summary.json')
    args = parser.parse_args()
    data = verify(json.loads((ROOT / 'docs/use_cases.json').read_text()), args.test_log, args.test_summary)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(data, indent=2) + '\n')
    print(json.dumps({k: data[k] for k in ('passed', 'cases', 'case_statuses', 'api_actions', 'cli_commands', 'report_kinds', 'errors')}, indent=2))
    return 0 if data['passed'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
