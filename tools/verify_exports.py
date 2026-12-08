"""Reproduce the 56 independent report-export read-back checks.

From the extracted project directory:
    python -m pip install -r requirements.txt -r requirements-test.txt
    python tools/verify_exports.py

Creates only a temporary synthetic database and writes
artifacts/export_readback.json. No live application/database is contacted.
Use --out PATH to choose another evidence file. Optional reader dependencies
are unnecessary for normal application operation or the core unit tests.
"""
from pathlib import Path
import argparse
import csv
import io
import json
import platform
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

try:
    import openpyxl
    import pypdf
except ImportError as exc:
    raise SystemExit(
        'Install the optional readers first: '
        'python -m pip install -r requirements-test.txt'
    ) from exc

from certigrade.service import Service
from certigrade.demo import seed_demo
from certigrade.engine import evaluate
from certigrade.reports import export, scalar


def run():
    results = []
    with tempfile.TemporaryDirectory() as td:
        service = Service(str(Path(td) / 'reports.sqlite3'))
        service.initialize()
        credentials = seed_demo(service)
        users = {
            name: service.login(name, account['password'])['user']
            for name, account in credentials['accounts'].items()
        }
        for _ in range(5):
            service.work_one(evaluate)
        state = service.dispatch('state', users['moderator'], {})
        response_id = state['responses'][0]['id']

        def review(name, total):
            service.dispatch('review', users[name], {
                'response_id': response_id,
                'mark': total,
                'reason': 'Synthetic report read-back test.',
                'feedback': 'Test feedback.',
                'criterion_marks': [
                    {'id': 'C1', 'mark': total * .3},
                    {'id': 'C2', 'mark': total * .4},
                    {'id': 'C3', 'mark': total * .3},
                ],
            })

        review('reviewer1', 6)
        review('reviewer2', 8)
        service.dispatch('adjudicate', users['moderator'], {
            'response_id': response_id, 'mark': 7,
            'reason': 'Synthetic report read-back decision.',
            'feedback': 'Final test feedback.',
        })
        service.dispatch('release', users['release'], {'response_id': response_id})
        service.dispatch('appeal', users['operator'], {
            'response_id': response_id,
            'reason': 'Synthetic appeal report population.',
        })
        review('reviewer1', 8)
        review('reviewer2', 8)
        service.dispatch('resolve_appeal', users['moderator2'], {
            'response_id': response_id, 'mark': 8,
            'reason': 'Synthetic appeal resolved by independent moderator.',
            'feedback': 'Revised test feedback.',
        })
        service.dispatch('release', users['release'], {'response_id': response_id})

        actors = {
            'marks': 'release', 'provisional': 'moderator', 'feedback': 'release',
            'moderation': 'moderator', 'appeals': 'operator', 'evidence': 'owner',
            'workload': 'operator', 'audit': 'auditor', 'package': 'owner',
            'research': 'analyst', 'errors': 'operator', 'summary': 'operator',
            'criterion': 'analyst', 'release_history': 'operator',
        }
        for kind, actor in actors.items():
            report = service.dispatch('report', users[actor], {
                'kind': kind, 'course_id': credentials['course_id'],
            })
            assert report['rows'], (kind, 'Fixture must populate every report')
            for fmt in ['json', 'csv', 'xlsx', 'pdf']:
                data, _ = export(report, fmt)
                if fmt == 'json':
                    assert json.loads(data) == report
                elif fmt == 'csv':
                    cells = list(csv.reader(io.StringIO(
                        data.decode('utf-8-sig'), newline='')))
                    assert cells[0] == report['columns']
                    assert len(cells) - 1 == len(report['rows'])
                    for actual, row in zip(cells[1:], report['rows']):
                        expected = [scalar(row[c]) for c in report['columns']]
                        assert all(a == e or a == "'" + e
                                   for a, e in zip(actual, expected))
                elif fmt == 'xlsx':
                    workbook = openpyxl.load_workbook(io.BytesIO(data))
                    assert workbook.sheetnames == ['Records', 'Metadata']
                    assert len(list(workbook['Records'].rows)) == len(report['rows']) + 1
                    for i, row in enumerate(report['rows'], 2):
                        for j, key in enumerate(report['columns'], 1):
                            cell = workbook['Records'].cell(i, j)
                            assert cell.data_type != 'f'
                            value = row[key]
                            expected = scalar(value) if isinstance(value, (dict, list)) else value
                            if expected == '':
                                expected = None
                            assert cell.value in (expected, scalar(expected)), (
                                kind, key, cell.value, expected)
                    assert len(list(workbook['Metadata'].rows)) == len(report['metadata']) + 1
                else:
                    document = pypdf.PdfReader(io.BytesIO(data))
                    text = '\n'.join(page.extract_text() for page in document.pages)
                    assert report['title'] in text
                    if len(report['columns']) > 6:
                        assert text.count('Record ') == len(report['rows'])
                    for row in report['rows']:
                        for key in ('candidate_code', 'content_hash'):
                            if key in row:
                                assert row[key] in text
                results.append({
                    'kind': kind, 'format': fmt, 'row_count': len(report['rows']),
                    'bytes': len(data), 'read_back': 'passed',
                })

    return {
        'data_status': 'SYNTHETIC SOFTWARE TEST ONLY; no real VCET marks',
        'report_kinds': len(actors), 'format_combinations': len(results),
        'passed': len(results), 'failed': 0, 'every_report_populated': True,
        'workflow': 'two reviews, adjudication/release, appeal, two fresh reviews, independent moderator, rerelease',
        'readers': {
            'python': platform.python_version(), 'openpyxl': openpyxl.__version__,
            'pypdf': pypdf.__version__, 'csv': 'Python standard library',
            'json': 'Python standard library',
        },
        'checks': results,
        'limits': 'PDF verifies extracted title, record count and pseudonymous keys; visual QA covers representative narrow/wide/empty outputs separately. Excel application interoperability beyond openpyxl was not executed.',
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, default=ROOT / 'artifacts' / 'export_readback.json')
    args = parser.parse_args()
    if not __debug__:
        raise SystemExit('Run without -O or PYTHONOPTIMIZE; assertions must remain enabled.')
    result = run()
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(result, indent=2), encoding='utf-8')
    print(f"{result['passed']}/{result['format_combinations']} independent read-back checks passed.")
    print(f'Evidence: {args.out.resolve()}')


if __name__ == '__main__':
    main()
