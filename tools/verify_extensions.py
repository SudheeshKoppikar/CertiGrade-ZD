"""Run synthetic OCR/academic/portal/ERP integration and independent export checks.

Run from the extracted project root after installing requirements.txt and
requirements-test.txt plus local Tesseract and Poppler:
    python tools/verify_extensions.py
No real VCET record, model endpoint, student or external ERP is contacted.
"""
from pathlib import Path
import argparse
import base64
import csv
import hashlib
import io
import json
import platform
import sys
import tempfile
import time

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from certigrade.service import AppError, Service
from certigrade.demo import seed_demo
from certigrade.reports import export, scalar
from certigrade.__main__ import backup_database, check_database


def read_back(report, fmt):
    import openpyxl
    import pypdf
    data, _ = export(report, fmt)
    if fmt == 'json':
        assert json.loads(data) == report
    elif fmt == 'csv':
        rows = list(csv.reader(io.StringIO(data.decode('utf-8-sig'), newline='')))
        assert rows[0] == report['columns']
        assert len(rows) == len(report['rows']) + 1
        for actual, row in zip(rows[1:], report['rows']):
            for cell, key in zip(actual, report['columns']):
                expected = scalar(row[key])
                assert cell in (expected, "'" + expected), (key, cell, expected)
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
                assert cell.value in (expected, scalar(expected)), (key, cell.value, expected)
    else:
        document = pypdf.PdfReader(io.BytesIO(data))
        content = '\n'.join(page.extract_text() for page in document.pages)
        assert report['title'] in content
        if len(report['columns']) > 6:
            assert content.count('Record ') == len(report['rows'])
        for row in report['rows']:
            if row.get('candidate_code'):
                assert row['candidate_code'] in content
    return {'kind': report.get('kind', report['title']), 'format': fmt,
            'row_count': len(report['rows']), 'bytes': len(data),
            'sha256': hashlib.sha256(data).hexdigest(), 'read_back': 'passed'}


def synthetic_scan():
    from PIL import Image, ImageDraw, ImageFont
    image = Image.new('RGB', (1800, 700), 'white')
    draw = ImageDraw.Draw(image)
    # Pillow ships a scalable default font on supported pinned versions, avoiding
    # a platform-specific external font installation for this OCR test.
    font = ImageFont.load_default(size=48)
    for i, line in enumerate(('SYNTHETIC ANSWER TEST', 'A stack is last in first out.',
                              'Push adds an item. Pop removes the top.',
                              'Undo is a practical application.')):
        draw.text((70, 70 + 120 * i), line, fill='black', font=font)
    output = io.BytesIO(); image.save(output, format='PNG')
    pdf = io.BytesIO(); image.save(pdf, format='PDF', resolution=150)
    return output.getvalue(), pdf.getvalue()


def assert_denied(service, actor, action, data, statuses=(400, 403, 404, 409)):
    try:
        service.dispatch(action, actor, data)
    except AppError as exc:
        assert exc.status in statuses, (action, exc.status, str(exc))
    else:
        raise AssertionError(f'{action}: prohibited operation succeeded')


def run():
    from certigrade.demo import PACKAGE
    from certigrade.integrations import public_action
    import openpyxl
    import pypdf
    started = time.perf_counter()
    checks, exports = [], []
    with tempfile.TemporaryDirectory() as td:
        service = Service(Path(td) / 'extension-test.db')
        service.initialize()
        credentials = seed_demo(service)
        users = {name: service.login(name, item['password'])['user']
                 for name, item in credentials['accounts'].items()}
        cid, pid = credentials['course_id'], credentials['package_id']
        def call(name, actor='operator', **data):
            return service.dispatch(name, users[actor], data)
        def release(rid, total, appeal=False):
            # Independent hand-selected criterion allocation reconciles exactly.
            parts = [min(total, 3), min(max(total - 3, 0), 4), max(total - 7, 0)]
            for actor in ('reviewer1', 'reviewer2'):
                call('review', actor, response_id=rid, mark=total,
                     reason='Synthetic independent faculty test review.',
                     feedback='Synthetic feedback; no real candidate.',
                     criterion_marks=[{'id': f'C{i+1}', 'mark': value} for i, value in enumerate(parts)])
            call('resolve_appeal' if appeal else 'adjudicate', 'moderator2' if appeal else 'moderator',
                 response_id=rid, mark=total, reason='Synthetic independent moderation.',
                 feedback='Synthetic released feedback.')
            call('release', 'release', response_id=rid)
        def plan(kind, config):
            created = call('academic_plan_save', 'owner', course_id=cid, kind=kind,
                           title='Synthetic ' + kind, version_label='verification-v1', config=config)
            call('academic_plan_approve', 'moderator', plan_id=created['id'], revision=1)
            return created['id']
        def report(kind, plan_id=None, actor='release'):
            data = {'kind': kind, 'course_id': cid}
            if plan_id is not None: data['plan_id'] = plan_id
            return call('report', actor, **data)

        # Keep this assessment separate from seed_demo's queued teaching examples.
        pid = call('package_save', 'owner', **dict(PACKAGE, course_id=cid,
                   title='Synthetic required question', version_label='verification-v1'))['id']
        call('package_approve', 'moderator', package_id=pid)
        png, pdf = synthetic_scan()
        originals, response_ids = [], {}
        for candidate, payload, name, kind, mark in (
            ('VERIFY001', png, 'synthetic.png', 'text', 8),
            ('VERIFY002', pdf, 'synthetic-scanned.pdf', 'text', 6),
            ('VERIFY003', png, 'synthetic-diagram.png', 'diagram', 7),
        ):
            uploaded = call('ingestion_upload', package_id=pid, candidate_code=candidate,
                            filename=name, content_base64=base64.b64encode(payload).decode(),
                            kind=kind, idempotency_key='upload-' + candidate)
            did, revision = uploaded['id'], uploaded['revision']
            downloaded = call('document_download', document_id=did)
            assert base64.b64decode(downloaded['content_base64']) == payload
            assert downloaded['sha256'] == hashlib.sha256(payload).hexdigest()
            if kind == 'text':
                ocr = call('ingestion_ocr', document_id=did, revision=revision, language='eng')
                assert ocr['ok'], ocr
                assert 'stack' in ocr['text'].lower(), ocr['text']
                assert ocr['word_count'] > 10, ocr
                revision = ocr['revision']
                checks.append({'check': 'actual synthetic ' + name + ' OCR', 'passed': True,
                               'word_count': ocr['word_count'], 'mean_confidence': ocr['mean_confidence']})
            draft = call('ingestion_draft', document_id=did, revision=revision,
                         text='A stack is last in first out. Push adds; pop removes the top. Undo is an example.')
            verified = call('ingestion_verify', document_id=did, revision=draft['revision'],
                            confirmed=True, idempotency_key='verify-' + candidate)
            rid = verified['response_id']; response_ids[candidate] = rid; originals.append(did)
            if kind == 'diagram':
                assert_denied(service, users['operator'], 'enqueue', {'response_id': rid})
                checks.append({'check': 'diagram retained for faculty; text worker blocked', 'passed': True})
            release(rid, mark)

        packages = [pid]
        for index in (2, 3):
            p = call('package_save', 'owner', **dict(PACKAGE, course_id=cid,
                     title=f'Synthetic optional question {index}', version_label='verification-v1'))['id']
            call('package_approve', 'moderator', package_id=p)
            packages.append(p)
        optional_marks = {'VERIFY001': (5, 9), 'VERIFY002': (8, 4), 'VERIFY003': (None, 7)}
        for candidate, marks in optional_marks.items():
            for index, mark in enumerate(marks, 1):
                if mark is None: continue
                rid = call('submit', package_id=packages[index], candidate_code=candidate,
                           answer='Synthetic independently reviewed answer.', source_type='typed',
                           idempotency_key=f'{candidate}-q{index+1}')['id']
                release(rid, mark)
        policy = plan('grading', {
            'pass_percent': 40, 'max_grade_points': 10, 'fail_grade': 'F', 'fail_points': 0,
            'rounding': {'digits': 2, 'mode': 'half_up'}, 'pass_on': 'raw',
            'bands': [{'min_percent': 90, 'grade': 'A', 'points': 10},
                      {'min_percent': 70, 'grade': 'B', 'points': 8},
                      {'min_percent': 50, 'grade': 'C', 'points': 6},
                      {'min_percent': 40, 'grade': 'D', 'points': 4}],
            'co': {'student_threshold_percent': 50, 'cohort_target_percent': 70,
                   'denominator': 'enrolled', 'levels': [{'min_percent': 70, 'level': 3},
                                                        {'min_percent': 50, 'level': 2},
                                                        {'min_percent': 0, 'level': 0}]},
        })
        exam = plan('exam', {'grading_policy_id': policy, 'groups': [
            {'id': 'required', 'label': 'Required question', 'rule': 'all', 'take': 1, 'weight': 40,
             'questions': [{'id': 'Q1', 'package_id': packages[0], 'co_weights': {'CO1': 1}}]},
            {'id': 'optional', 'label': 'Best of two', 'rule': 'best', 'take': 1, 'weight': 60,
             'questions': [{'id': f'Q{i+1}', 'package_id': packages[i], 'co_weights': {'CO2': 1}} for i in (1, 2)]},
        ]})
        for candidate, status in [('VERIFY001', 'present'), ('VERIFY002', 'present'),
                                  ('VERIFY003', 'present'), ('VERIFYABS', 'absent'), ('VERIFYEXM', 'exempt')]:
            item = call('academic_roster_set', plan_id=exam, candidate_code=candidate,
                        status=status, reason='Synthetic attendance declaration.', revision=0)
            call('academic_roster_approve', 'moderator', roster_id=item['id'], revision=item['revision'])
        question = call('academic_question_set', plan_id=exam, candidate_code='VERIFY003', question_id='Q2',
                        status='not_attempted', reason='Synthetic explicit not-attempted declaration.', revision=0)
        call('academic_question_approve', 'moderator', entry_id=question['id'], revision=question['revision'])
        course = plan('course', {'grading_policy_id': policy, 'credits': 3,
            'exempt_components': 'exclude_and_renormalize', 'components': [
                {'id': 'EXAM', 'exam_plan_id': exam, 'weight': 100, 'required_pass_percent': 40}]})
        semester = plan('semester', {'grading_policy_id': policy, 'courses': [{'course_plan_id': course}]})
        exam_rows = {r['candidate_code']: r for r in report('academic_exam', exam)['rows']}
        # Expected values are hand calculations, not calls to implementation math.
        expected = {'VERIFY001': 86.0, 'VERIFY002': 72.0, 'VERIFY003': 70.0, 'VERIFYABS': 0.0}
        for candidate, value in expected.items():
            assert exam_rows[candidate]['percent'] == value, exam_rows[candidate]
        assert exam_rows['VERIFYEXM']['percent'] is None
        assert exam_rows['VERIFYEXM']['status'] == 'exempt'
        for row in report('academic_semester', semester)['rows']:
            if row['candidate_code'] in ('VERIFY001', 'VERIFY002', 'VERIFY003'):
                assert (row['sgpa'], row['registered_credits'], row['earned_credits']) == (8, 3, 3), row
        for row in report('academic_co', exam)['rows']:
            assert (row['eligible'], row['attained'], row['attainment_percent']) == (4, 3, 75), row
            assert row['target_met'] is True
        checks.append({'check': 'hand-reconciled all/best-of exam, absent/exempt, semester and CO denominator',
                       'expected_exam_percent': expected, 'co_attainment_percent': 75, 'passed': True})

        token = call('candidate_token_issue', course_id=cid, candidate_code='VERIFY001', expires_hours=1)['token']
        access = public_action(service, 'candidate_access', {'token': token})
        assert len(access['results']) == 3
        old_batch = call('release_export_create', 'release', course_id=cid, format='csv',
                         destination='SYNTHETIC LOCAL ERP EXERCISE', idempotency_key='old-batch')['id']
        old_content = call('release_export_fetch', 'release', batch_id=old_batch)
        assert len(old_content['manifest']['source_releases']) == 8
        request = public_action(service, 'candidate_appeal_request', {
            'token': token, 'response_id': response_ids['VERIFY001'],
            'reason': 'Synthetic candidate request for reassessment.', 'idempotency_key': 'candidate-appeal-test'})
        call('candidate_appeal_decide', request_id=request['id'], decision='accepted',
             reason='Synthetic identity and request verified.', identity_confirmed=True)
        assert len(public_action(service, 'candidate_access', {'token': token})['results']) == 2
        affected = next(r for r in report('academic_exam', exam)['rows'] if r['candidate_code'] == 'VERIFY001')
        assert affected['status'] == 'withheld' and affected['percent'] is None
        assert_denied(service, users['release'], 'release_export_fetch', {'batch_id': old_batch})
        ack = {'batch_id': old_batch, 'status': 'acknowledged', 'reason': 'Synthetic receipt.',
               'receipt': 'TEST-NO-EXTERNAL-TRANSMISSION', 'idempotency_key': 'stale-ack'}
        assert_denied(service, users['release'], 'release_export_status', ack)
        release(response_ids['VERIFY001'], 9, appeal=True)
        assert_denied(service, users['release'], 'release_export_fetch', {'batch_id': old_batch})
        updated = next(r for r in report('academic_exam', exam)['rows'] if r['candidate_code'] == 'VERIFY001')
        assert updated['percent'] == 90
        new_batch = call('release_export_create', 'release', course_id=cid, format='json',
                         destination='SYNTHETIC LOCAL ERP EXERCISE', idempotency_key='new-batch')['id']
        fetched = call('release_export_fetch', 'release', batch_id=new_batch)
        assert json.loads(fetched['content'])['rows']
        call('release_export_status', 'release', batch_id=new_batch, status='acknowledged',
             reason='Synthetic local fixture receipt; no external ERP contacted.',
             receipt='TEST-NO-EXTERNAL-TRANSMISSION', idempotency_key='current-ack')
        checks.append({'check': 'candidate appeal, withheld aggregate, fresh review/rerelease and stale ERP protection', 'passed': True})

        # Another valid staff account in another course must not use guessed IDs.
        other = call('course_create', 'admin', code='OTHER-VERIFY', title='Unrelated synthetic course')['id']
        oid = call('user_create', 'admin', username='outsideverify', password='Unique-synthetic-passphrase-2026', role='operator')['id']
        call('member_add', 'admin', course_id=other, user_id=oid)
        outside = {'id': oid}
        assert_denied(service, outside, 'document_download', {'document_id': originals[0]})
        assert_denied(service, outside, 'report', {'kind': 'academic_exam', 'plan_id': exam, 'course_id': cid})
        assert_denied(service, outside, 'candidate_token_issue', {'course_id': cid, 'candidate_code': 'VERIFY001', 'expires_hours': 1})
        checks.append({'check': 'cross-course original, academic report and candidate token access blocked', 'passed': True})

        catalogue = [('academic_exam', exam, 'release'), ('academic_course', course, 'release'),
                     ('academic_semester', semester, 'release'), ('academic_co', exam, 'release'),
                     ('academic_co_detail', exam, 'release'), ('ingestion_register', None, 'operator'),
                     ('transcription_audit', None, 'operator'), ('integration_outbox', None, 'release'),
                     ('candidate_requests', None, 'release')]
        for kind, plan_id, actor in catalogue:
            current = report(kind, plan_id, actor)
            assert current['rows'], (kind, 'Every extension report must have real fixture rows')
            for fmt in ('json', 'csv', 'xlsx', 'pdf'):
                item = read_back(current, fmt); item['kind'] = kind; exports.append(item)
        before = report('academic_exam', exam)['rows']
        backup = backup_database(service.db_path, Path(td) / 'verified-backup.db')
        restored = Service(backup)
        assert restored.dispatch('report', users['release'], {'kind': 'academic_exam', 'plan_id': exam, 'course_id': cid})['rows'] == before
        assert restored.dispatch('document_download', users['operator'], {'document_id': originals[0]})['sha256'] == hashlib.sha256(png).hexdigest()
        assert check_database(backup)['schema_version'] == '5'
        assert call('audit_verify', 'auditor')['valid']
        checks.append({'check': 'backup retains original bytes, academic reports and valid audit chain', 'passed': True})
    return {'data_status': 'SYNTHETIC SOFTWARE TEST ONLY; no real VCET marks or external ERP transmission',
            'elapsed_seconds': round(time.perf_counter() - started, 3), 'report_kinds': len(catalogue),
            'format_combinations': len(exports), 'passed': len(exports), 'failed': 0,
            'every_report_populated': True, 'checks': checks, 'exports': exports,
            'readers': {'python': platform.python_version(), 'openpyxl': openpyxl.__version__, 'pypdf': pypdf.__version__},
            'limits': 'OCR uses clean generated English print, not handwriting. PDF read-back checks text and record count, not every visual property. No live model, browser interaction, real ERP or VCET policy acceptance is asserted.'}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, default=ROOT / 'artifacts' / 'extension_verification.json')
    args = parser.parse_args()
    if not __debug__:
        raise SystemExit('Run without -O/PYTHONOPTIMIZE; independent verification uses assertions.')
    result = run()
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(result, indent=2), encoding='utf-8')
    print(f"{result['passed']}/{result['format_combinations']} extension report read-back checks passed.")
    print(f'Evidence: {args.out.resolve()}')


if __name__ == '__main__':
    main()
