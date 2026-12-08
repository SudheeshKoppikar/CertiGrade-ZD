"""Workflow and failure-mode tests against real persisted SQLite transactions."""
import copy
import csv
import io
import json
import math
import re
import sqlite3
import tempfile
import threading
import time
import unittest
from pathlib import Path

from certigrade.service import AppError, REPORT_KINDS, Service


PASSWORD = 'test-passphrase-2026'
PACKAGE = {
    'title': 'Operating systems short response', 'question': 'Explain isolation and virtual memory.',
    'version_label': 'v1', 'max_mark': 10, 'exam_date': '2026-09-01', 'co': 'CO1', 'bloom': 'L2',
    'criteria': [
        {'id': 'c1', 'label': 'Isolation', 'max_mark': 5, 'concepts': ['isolation'], 'dimension': 'knowledge'},
        {'id': 'c2', 'label': 'Virtual memory', 'max_mark': 5, 'concepts': ['virtual memory'], 'dimension': 'application'}],
    'evidence': [{'id': 'e1', 'title': 'Approved teacher notes', 'text': 'Isolation separates processes. Virtual memory maps addresses.', 'effective_date': '2026-08-01'}]
}


def fixture_engine(package, answer):
    return {'analytic_mark': 7.5, 'fuzzy_mark': 6.25, 'raw_dc': .4, 'calibrated_probability': None,
            'route': 'full_review', 'flags': ['TEST_FIXTURE'], 'criteria': [], 'trace': [],
            'manifest': {'provider': {'name': 'TEST', 'model': 'fixture'}, 'approval': package.get('approval')}}


class ServiceWorkflowTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.base_dir = tempfile.TemporaryDirectory()
        cls.base_path = Path(cls.base_dir.name) / 'base.db'
        svc = Service(cls.base_path)
        svc.initialize()
        cls.users = {'admin': svc.bootstrap_admin('admin', PASSWORD)}
        cls.cid = svc.dispatch('course_create', cls.users['admin'], {'code': 'VCET-CSDS', 'title': 'CSE Data Science'})['id']
        cls.other_cid = svc.dispatch('course_create', cls.users['admin'], {'code': 'OTHER', 'title': 'Other course'})['id']
        for name, role in [('owner', 'owner'), ('operator', 'operator'), ('reviewer1', 'reviewer'), ('reviewer2', 'reviewer'),
                           ('reviewer3', 'reviewer'), ('moderator1', 'moderator'), ('moderator2', 'moderator'), ('moderator3', 'moderator'),
                           ('release', 'release'), ('analyst', 'analyst'), ('auditor', 'auditor'), ('outside', 'reviewer')]:
            uid = svc.dispatch('user_create', cls.users['admin'], {'username': name, 'password': PASSWORD, 'role': role})['id']
            cls.users[name] = {'id': uid, 'username': name, 'role': role}
            svc.dispatch('member_add', cls.users['admin'], {'course_id': cls.other_cid if name == 'outside' else cls.cid, 'user_id': uid})
        cls.pid = svc.dispatch('package_save', cls.users['owner'], {**PACKAGE, 'course_id': cls.cid})['id']
        svc.dispatch('package_approve', cls.users['moderator1'], {'package_id': cls.pid})

    @classmethod
    def tearDownClass(cls):
        cls.base_dir.cleanup()

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.path = Path(self.temp.name) / 'test.db'
        source = sqlite3.connect(self.base_path)
        target = sqlite3.connect(self.path)
        source.backup(target)
        source.close()
        target.close()
        self.svc = Service(self.path)

    def tearDown(self):
        self.temp.cleanup()

    def action(self, action, who='operator', **data):
        return self.svc.dispatch(action, self.users[who], data)

    def submit(self, candidate='C001', **overrides):
        data = {'package_id': self.pid, 'candidate_code': candidate, 'answer': 'Isolation and virtual memory.',
                'source_type': 'typed', 'transcription_confirmed': False, 'idempotency_key': 'submission-' + candidate}
        data.update(overrides)
        return self.action('submit', **data)['id']

    def review(self, rid, who='reviewer1', mark=8, **changes):
        data = {'response_id': rid, 'mark': mark, 'reason': 'Human rubric verification', 'feedback': 'Explain both concepts.',
                'criterion_marks': [{'id': 'c1', 'mark': mark / 2}, {'id': 'c2', 'mark': mark / 2}]}
        data.update(changes)
        return self.action('review', who, **data)

    def decision(self, rid, who='moderator1', action='adjudicate', mark=8):
        return self.action(action, who, response_id=rid, mark=mark, reason='Independent moderation rationale', feedback='Verified final feedback.')

    def released(self):
        rid = self.submit()
        self.review(rid)
        self.review(rid, 'reviewer2')
        self.decision(rid)
        self.action('release', 'release', response_id=rid)
        return rid

    def row(self, rid, who='analyst'):
        return next(r for r in self.action('state', who)['responses'] if r['id'] == rid)

    def assert_error(self, status, action, who='operator', **data):
        with self.assertRaises(AppError) as caught:
            self.action(action, who, **data)
        self.assertEqual(caught.exception.status, status)

    def test_persistent_session_csrf_logout(self):
        login = self.svc.login('OPERATOR', PASSWORD)
        self.assertEqual(self.svc.authenticate(login['token'])['csrf'], login['csrf'])
        self.assertEqual(Service(self.path).authenticate(login['token'])['id'], self.users['operator']['id'])
        self.svc.logout(login['token'])
        with self.assertRaises(AppError):
            self.svc.authenticate(login['token'])

    def test_failed_login_throttles_and_audits(self):
        for _ in range(5):
            with self.assertRaises(AppError) as caught:
                self.svc.login('operator', 'wrong')
            self.assertEqual(caught.exception.status, 401)
        with self.assertRaises(AppError) as caught:
            self.svc.login('operator', PASSWORD)
        self.assertEqual(caught.exception.status, 429)
        self.assertTrue(self.action('audit_verify', 'admin')['valid'])

    def test_password_change_revokes_all_sessions(self):
        first = self.svc.login('operator', PASSWORD)
        second = self.svc.login('operator', PASSWORD)
        self.action('password_change', old_password=PASSWORD, new_password='replacement-password-123')
        for token in [first['token'], second['token']]:
            with self.assertRaises(AppError):
                self.svc.authenticate(token)
        self.assertEqual(self.svc.login('operator', 'replacement-password-123')['user']['id'], self.users['operator']['id'])

    def test_admin_cannot_see_or_grade_content(self):
        rid = self.submit()
        state = self.action('state', 'admin')
        for field in ['responses', 'packages', 'reviews', 'jobs', 'decisions']:
            self.assertEqual(state[field], [])
        self.assert_error(403, 'review', 'admin', response_id=rid)
        self.assert_error(403, 'report', 'admin', kind='marks', course_id=self.cid)
        self.assert_error(400, 'member_add', 'admin', course_id=self.cid, user_id=self.users['admin']['id'])

    def test_admin_account_disable_revokes_session(self):
        token = self.svc.login('operator', PASSWORD)['token']
        self.action('user_update', 'admin', user_id=self.users['operator']['id'], active=False)
        with self.assertRaises(AppError):
            self.svc.authenticate(token)
        self.assert_error(409, 'user_update', 'admin', user_id=self.users['admin']['id'], active=False)

    def test_server_looks_up_role_preventing_forged_role(self):
        forged = {**self.users['operator'], 'role': 'admin'}
        with self.assertRaises(AppError) as caught:
            self.svc.dispatch('user_create', forged, {'username': 'hacker', 'password': PASSWORD, 'role': 'admin'})
        self.assertEqual(caught.exception.status, 403)

    def test_cross_course_response_and_report_denied(self):
        rid = self.submit()
        self.assertEqual(self.action('state', 'outside')['responses'], [])
        self.assert_error(403, 'review', 'outside', response_id=rid)
        self.assert_error(403, 'report', 'outside', kind='marks', course_id=self.cid)
        self.assert_error(403, 'package_save', 'owner', **{**PACKAGE, 'course_id': self.other_cid})

    def test_membership_revocation_takes_effect_immediately(self):
        self.submit()
        self.action('member_remove', 'admin', course_id=self.cid, user_id=self.users['operator']['id'])
        self.assertEqual(self.action('state')['responses'], [])
        self.assert_error(403, 'submit', package_id=self.pid)

    def test_strict_ids_and_unknown_actions(self):
        for bad in [True, 0, -1, 1.0, '1 OR 1=1', '01', None, 2**54]:
            self.assert_error(400, 'enqueue', response_id=bad)
        self.assert_error(404, 'not_an_action')

    def test_malformed_enums_return_validation_errors(self):
        self.assert_error(400, 'user_create', 'admin', username='badrole', password=PASSWORD, role=[])
        self.assert_error(400, 'report', 'analyst', kind={})
        with self.assertRaises(AppError):
            self.submit(source_type=[])
        with self.assertRaises(AppError):
            self.svc.dispatch([], self.users['operator'], {})
        self.assert_error(400, 'package_save', 'owner', **{**PACKAGE, 'course_id': self.cid, 'fuzzy': {'hierarchy': False}})

    def test_package_invalid_inputs_are_rejected_before_save(self):
        variants = []
        for field, value in [('max_mark', float('nan')), ('max_mark', 1001), ('question', 'x' * 10001), ('exam_date', '2026-99-99')]:
            variants.append({**copy.deepcopy(PACKAGE), field: value})
        wrong_sum = copy.deepcopy(PACKAGE)
        wrong_sum['criteria'][0]['max_mark'] = 4
        variants.append(wrong_sum)
        future = copy.deepcopy(PACKAGE)
        future['evidence'][0]['effective_date'] = '2027-01-01'
        variants.append(future)
        duplicate = copy.deepcopy(PACKAGE)
        duplicate['criteria'][1]['id'] = 'c1'
        variants.append(duplicate)
        for package in variants:
            with self.subTest(package=repr(package)[:100]):
                self.assert_error(400, 'package_save', 'owner', **{**package, 'course_id': self.cid})

    def test_fuzzy_assets_materialized_and_author_cannot_approve(self):
        package = self.action('state', 'owner')['packages'][0]
        self.assertEqual(len(package['data']['fuzzy']['rule_table']), 5)
        self.assertEqual(len(package['data']['fuzzy']['sets']), 5)
        self.assertFalse(package['data']['fuzzy']['teacher_approved'])
        self.assertEqual(package['data']['fuzzy']['hierarchy'], ['application', 'knowledge'])
        self.assert_error(403, 'package_approve', 'owner', package_id=self.pid)
        self.assert_error(409, 'package_approve', 'moderator1', package_id=self.pid)

    def test_invalid_custom_fuzzy_config_rejected(self):
        for cfg in [{'sets': None}, {'rule_table': [[0]]}, {'hierarchy': ['knowledge', 'knowledge']}, {'n_boot': 999}, {'unknown': 1}]:
            self.assert_error(400, 'package_save', 'owner', **{**PACKAGE, 'course_id': self.cid, 'fuzzy': cfg})

    def test_database_immutability_and_archival(self):
        db = self.svc.connect()
        with self.assertRaises(sqlite3.IntegrityError):
            db.execute('UPDATE packages SET data=? WHERE id=?', ('{}', self.pid))
        db.close()
        self.action('package_archive', 'owner', package_id=self.pid)
        self.assert_error(409, 'submit', package_id=self.pid)

    def test_submit_idempotency_and_conflict(self):
        first = self.submit()
        self.assertEqual(self.submit(), first)
        with self.assertRaises(AppError) as caught:
            self.submit(answer='Changed answer')
        self.assertEqual(caught.exception.status, 409)
        self.assertEqual(len(self.action('state')['responses']), 1)

    def test_duplicate_candidate_has_no_second_response(self):
        self.submit()
        with self.assertRaises(AppError) as caught:
            self.submit(idempotency_key='different-key')
        self.assertEqual(caught.exception.status, 409)

    def test_answer_exact_whitespace_preserved_and_blank_allowed(self):
        answer = '  line one\n    line two\n'
        rid = self.submit(answer=answer)
        self.assertEqual(self.row(rid)['answer'], answer)
        blank = self.submit('BLANK', answer='')
        self.review(blank, mark=0)
        self.assertEqual(self.row(blank)['review_count'], 1)

    def test_transcription_must_be_confirmed(self):
        with self.assertRaises(AppError):
            self.submit(source_type='verified_transcription', transcription_confirmed=False)
        self.assertIsInstance(self.submit(source_type='verified_transcription', transcription_confirmed=True), int)

    def test_csv_import_atomic_rollback(self):
        text = 'candidate_code,answer,source_type,transcription_confirmed,idempotency_key\nC1,valid,typed,false,k1\nC2,invalid,verified_transcription,false,k2\n'
        self.assert_error(400, 'import_csv', package_id=self.pid, csv_text=text)
        self.assertEqual(self.action('state')['responses'], [])
        db = self.svc.connect()
        self.assertEqual(db.execute("SELECT COUNT(*) FROM audit WHERE action='submit'").fetchone()[0], 0)
        db.close()

    def test_csv_import_multiline_and_idempotent(self):
        stream = io.StringIO()
        writer = csv.writer(stream)
        writer.writerow(['candidate_code', 'answer', 'source_type', 'transcription_confirmed', 'idempotency_key'])
        writer.writerow(['C1', 'First, part\nSecond part', 'typed', 'false', 'csv-one'])
        data = dict(package_id=self.pid, csv_text=stream.getvalue())
        first, second = self.action('import_csv', **data), self.action('import_csv', **data)
        self.assertEqual(first['ids'], second['ids'])
        self.assertEqual(second['new_count'], 0)
        self.assertEqual(self.row(first['ids'][0])['answer'], 'First, part\nSecond part')

    def test_csv_rejects_extra_columns_and_repeated_keys(self):
        for text in ['candidate_code,answer,extra\nC1,a,x', 'candidate_code,answer,source_type,transcription_confirmed,idempotency_key\nC1,a,typed,false,key\nC2,b,typed,false,key']:
            self.assert_error(400, 'import_csv', package_id=self.pid, csv_text=text)

    def test_machine_result_requires_two_humans_and_release(self):
        rid = self.submit()
        self.action('enqueue', response_id=rid)
        outcome = self.svc.work_one(fixture_engine)
        self.assertEqual(outcome['status'], 'awaiting_review')
        self.assertEqual(self.action('report', 'operator', kind='marks')['rows'], [])
        self.assert_error(409, 'release', 'release', response_id=rid)
        self.review(rid)
        self.assert_error(409, 'adjudicate', 'moderator1', response_id=rid)
        self.review(rid, 'reviewer2')
        self.decision(rid)
        self.action('release', 'release', response_id=rid)
        self.assertEqual(self.action('report', 'operator', kind='marks')['rows'][0]['mark'], 8)
        self.assertEqual(self.row(rid)['result']['manifest']['approval']['approved_by'], self.users['moderator1']['id'])

    def test_blind_independent_review_state_and_exports(self):
        rid = self.submit()
        self.action('enqueue', response_id=rid)
        self.svc.work_one(fixture_engine)
        self.review(rid)
        state = self.action('state', 'reviewer2')
        self.assertEqual(state['reviews'], [])
        self.assertIsNone(state['responses'][0]['result'])
        self.assert_error(403, 'report', 'reviewer2', kind='provisional')
        moderator = self.action('report', 'moderator2', kind='provisional')['rows'][0]
        self.assertIsNone(moderator['fuzzy_mark'])
        self.assertEqual(self.action('report', 'moderator2', kind='moderation')['rows'], [])
        self.assert_error(403, 'replay', 'moderator2', response_id=rid)
        self.review(rid, 'reviewer2')
        self.assertIsNotNone(self.row(rid, 'reviewer2')['result'])
        self.assertIsNotNone(self.row(rid, 'moderator2')['result'])
        with self.assertRaises(AppError):
            self.review(rid, 'moderator2')

    def test_moderator_cannot_adjudicate_own_review(self):
        rid = self.submit()
        self.review(rid, 'moderator1')
        self.review(rid, 'reviewer2')
        with self.assertRaises(AppError) as caught:
            self.decision(rid)
        self.assertEqual(caught.exception.status, 409)
        self.decision(rid, 'moderator2')

    def test_review_marks_validate_finite_bounds_sum_and_ids(self):
        rid = self.submit()
        for changes in [{'mark': float('nan')}, {'mark': float('inf')}, {'mark': 11}, {'mark': True},
                        {'criterion_marks': [{'id': 'c1', 'mark': 4}, {'id': 'c1', 'mark': 4}]},
                        {'criterion_marks': [{'id': 'c1', 'mark': 3}, {'id': 'c2', 'mark': 3}]}]:
            with self.assertRaises(AppError):
                self.review(rid, **changes)
        self.assertEqual(self.row(rid)['review_count'], 0)

    def test_review_revision_conflict_prevents_stale_write(self):
        rid = self.submit()
        self.review(rid, revision=1)
        with self.assertRaises(AppError) as caught:
            self.review(rid, 'reviewer2', revision=1)
        self.assertEqual(caught.exception.status, 409)

    def test_machine_cannot_rerun_after_human_marking_starts(self):
        rid = self.submit()
        self.review(rid)
        self.assert_error(409, 'enqueue', response_id=rid)

    def test_failed_provider_preserves_error_retry_and_manual_fallback(self):
        rid = self.submit()
        self.action('enqueue', response_id=rid)
        def broken(package, answer):
            raise RuntimeError('secret-provider-token-should-never-appear')
        self.assertEqual(self.svc.work_one(broken)['status'], 'failed')
        errors = self.action('report', 'operator', kind='errors')['rows']
        self.assertEqual(len(errors), 1)
        self.assertNotIn('secret-provider', errors[0]['error'])
        self.action('retry', response_id=rid)
        self.svc.work_one(fixture_engine)
        replay = self.action('replay', 'analyst', response_id=rid)
        self.assertEqual(len(replay['attempts']), 2)
        self.assertIsNotNone(replay['attempts'][0]['error'])
        self.review(rid)

    def test_diagnostic_abstention_retains_trace(self):
        rid = self.submit()
        self.action('enqueue', response_id=rid)
        def abstain(package, answer):
            return {**fixture_engine(package, answer), 'analytic_mark': None, 'fuzzy_mark': None, 'flags': ['PROMPT_INJECTION'], 'trace': {'diagnostic': 'held'}}
        self.assertEqual(self.svc.work_one(abstain)['status'], 'failed')
        self.assertEqual(self.row(rid)['result']['flags'], ['PROMPT_INJECTION'])
        self.review(rid)
        self.review(rid, 'reviewer2')
        self.decision(rid)

    def test_invalid_engine_result_never_publishes(self):
        for index, patch in enumerate([{'analytic_mark': float('nan')}, {'fuzzy_mark': 11}, {'route': 'auto_release'}, {'calibrated_probability': .99}]):
            rid = self.submit('C' + str(index))
            self.action('enqueue', response_id=rid)
            self.assertEqual(self.svc.work_one(lambda p, a: {**fixture_engine(p, a), **patch})['status'], 'failed')
            self.assertIsNone(self.row(rid)['final_mark'])

    def test_policy_pause_blocks_claims_and_marking(self):
        rid = self.submit()
        self.action('enqueue', response_id=rid)
        self.action('policy', 'owner', course_id=self.cid, paused=True, reason='Teacher hold')
        self.assertFalse(self.svc.work_one(fixture_engine)['worked'])
        self.assert_error(409, 'submit', package_id=self.pid)
        with self.assertRaises(AppError):
            self.review(rid)
        self.action('policy', 'moderator1', course_id=self.cid, paused=False, reason='Resume after check')
        self.assertTrue(self.svc.work_one(fixture_engine)['worked'])

    def test_two_workers_do_not_claim_same_job(self):
        rid = self.submit()
        self.action('enqueue', response_id=rid)
        entered, finish = threading.Event(), threading.Event()
        outcomes = []
        def blocking(p, a):
            entered.set()
            self.assertTrue(finish.wait(5))
            return fixture_engine(p, a)
        thread = threading.Thread(target=lambda: outcomes.append(self.svc.work_one(blocking)))
        thread.start()
        self.assertTrue(entered.wait(5))
        self.assertFalse(Service(self.path).work_one(fixture_engine)['worked'])
        finish.set()
        thread.join(5)
        self.assertFalse(thread.is_alive())
        self.assertEqual(len(outcomes), 1)

    def test_expired_lease_recovery_fences_stale_result(self):
        rid = self.submit()
        self.action('enqueue', response_id=rid)
        entered, finish = threading.Event(), threading.Event()
        outcomes = []
        def blocking(p, a):
            entered.set()
            finish.wait(5)
            return fixture_engine(p, a)
        thread = threading.Thread(target=lambda: outcomes.append(self.svc.work_one(blocking)))
        thread.start()
        self.assertTrue(entered.wait(5))
        self.assert_error(409, 'recover', response_id=rid)
        db = self.svc.connect()
        db.execute('UPDATE jobs SET lease_until=? WHERE response_id=?', (time.time() - 1, rid))
        db.close()
        self.action('recover', response_id=rid)
        self.action('retry', response_id=rid)
        self.svc.work_one(fixture_engine)
        finish.set()
        thread.join(5)
        self.assertTrue(outcomes[0]['stale'])
        self.assertEqual(len(self.action('replay', 'analyst', response_id=rid)['attempts']), 2)

    def test_withdraw_cancels_queue_and_retains_response(self):
        rid = self.submit()
        self.action('enqueue', response_id=rid)
        self.action('withdraw', response_id=rid, reason='Incorrect candidate allocation')
        self.assertFalse(self.svc.work_one(fixture_engine)['worked'])
        self.assertEqual(self.row(rid)['status'], 'withdrawn')
        self.assert_error(409, 'enqueue', response_id=rid)

    def test_appeal_requires_new_cycle_reviews_and_new_moderator(self):
        rid = self.released()
        self.action('appeal', response_id=rid, reason='Please review the alternative valid explanation')
        self.assertEqual(self.action('report', kind='marks')['rows'], [])
        self.assertIsNone(self.row(rid)['final_mark'])
        self.assertEqual(self.action('state', 'reviewer1')['reviews'], [])
        with self.assertRaises(AppError):
            self.decision(rid, 'moderator2', 'resolve_appeal')
        self.review(rid, mark=9)
        self.review(rid, 'reviewer2', mark=9)
        with self.assertRaises(AppError):
            self.decision(rid, 'moderator1', 'resolve_appeal', 9)
        self.decision(rid, 'moderator2', 'resolve_appeal', 9)
        self.action('release', 'release', response_id=rid)
        self.assertEqual(self.row(rid)['final_mark'], 9)
        self.assertEqual(self.row(rid)['cycle'], 1)
        self.assertEqual(len(self.action('state', 'analyst')['decisions']), 2)

    def test_released_result_cannot_be_withdrawn(self):
        rid = self.released()
        self.assert_error(409, 'withdraw', response_id=rid, reason='Remove it')

    def test_all_fourteen_reports_return_scalar_rows_and_metadata(self):
        self.released()
        users = {'marks': 'operator', 'feedback': 'operator', 'provisional': 'analyst', 'moderation': 'moderator1', 'appeals': 'operator',
                 'evidence': 'owner', 'workload': 'operator', 'audit': 'auditor', 'package': 'owner', 'research': 'analyst', 'errors': 'operator', 'summary': 'operator', 'criterion': 'analyst', 'release_history': 'operator'}
        self.assertEqual(len(REPORT_KINDS), 14)
        for kind in REPORT_KINDS:
            report = self.action('report', users[kind], kind=kind, course_id=self.cid)
            self.assertEqual(report['metadata']['course_ids'], [self.cid])
            self.assertEqual(report['metadata']['row_count'], len(report['rows']))
            for row in report['rows']:
                self.assertEqual(set(row), set(report['columns']))
                self.assertTrue(all(value is None or isinstance(value, (str, int, float, bool)) for value in row.values()))

    def test_audit_chain_valid_and_edit_rejected(self):
        self.released()
        check = self.action('audit_verify', 'auditor')
        self.assertTrue(check['valid'])
        self.assertEqual(len(check['head_hash']), 64)
        db = self.svc.connect()
        with self.assertRaises(sqlite3.IntegrityError):
            db.execute("UPDATE audit SET payload='{}' WHERE seq=1")
        with self.assertRaises(sqlite3.IntegrityError):
            db.execute('DELETE FROM audit WHERE seq=1')
        db.close()

    def test_audit_tampering_detected_after_admin_bypasses_trigger(self):
        db = self.svc.connect()
        db.execute('DROP TRIGGER audit_no_update')
        db.execute("UPDATE audit SET payload='{}' WHERE seq=2")
        db.close()
        check = self.action('audit_verify', 'admin')
        self.assertFalse(check['valid'])
        self.assertEqual(check['first_invalid_seq'], 2)

    def test_reviews_and_decisions_immutable(self):
        self.released()
        db = self.svc.connect()
        for table in ['reviews', 'decisions', 'responses']:
            with self.assertRaises(sqlite3.IntegrityError):
                db.execute('DELETE FROM ' + table)
        with self.assertRaises(sqlite3.IntegrityError):
            db.execute('UPDATE reviews SET mark=0')
        with self.assertRaises(sqlite3.IntegrityError):
            db.execute("UPDATE responses SET answer='changed'")
        db.close()

    def test_real_engine_replay_matches_approved_content(self):
        from certigrade.engine import evaluate
        rid = self.submit()
        self.action('enqueue', response_id=rid)
        self.assertEqual(self.svc.work_one(evaluate)['status'], 'awaiting_review')
        result = self.action('replay', 'analyst', response_id=rid)['attempts'][0]
        self.assertTrue(result['replay_check']['matches'])
        self.assertEqual(len(result['result']['manifest']['approved_content_sha256']), 64)

    def test_huge_integer_marks_are_validation_errors(self):
        rid = self.submit()
        with self.assertRaises(AppError) as caught:
            self.action('review', 'reviewer1', response_id=rid, mark=10 ** 1000, reason='Bad input', criterion_marks=[{'id': 'c1', 'mark': 4}, {'id': 'c2', 'mark': 4}])
        self.assertEqual(caught.exception.status, 400)
        self.assert_error(400, 'package_save', 'owner', **{**PACKAGE, 'course_id': self.cid, 'max_mark': 10 ** 1000})
        self.assertEqual(self.row(rid)['review_count'], 0)

    def test_unhashable_criterion_ids_are_validation_errors(self):
        rid = self.submit()
        for invalid in ([], {}, ['c1']):
            with self.subTest(invalid=invalid), self.assertRaises(AppError) as caught:
                self.review(rid, criterion_marks=[{'id': invalid, 'mark': 4}, {'id': 'c2', 'mark': 4}])
            self.assertEqual(caught.exception.status, 400)
        self.assertEqual(self.row(rid)['review_count'], 0)

    def test_lone_unicode_surrogates_are_rejected_atomically(self):
        with self.assertRaises(AppError) as caught:
            self.submit(answer='invalid \ud800'.replace('\\ud800', '\ud800'))
        self.assertEqual(caught.exception.status, 400)
        self.assertEqual(self.action('state')['responses'], [])

    def test_oversize_rejected_engine_payload_is_not_persisted(self):
        rid = self.submit()
        self.action('enqueue', response_id=rid)
        outcome = self.svc.work_one(lambda p, a: {**fixture_engine(p, a), 'oversize': 'x' * 4_000_001})
        self.assertEqual(outcome['status'], 'failed')
        with self.svc.connect() as db:
            record = db.execute('SELECT result_json,error FROM results WHERE response_id=?', (rid,)).fetchone()
            self.assertIsNone(record['result_json'])
            self.assertIsNotNone(record['error'])

    def test_retry_failure_does_not_display_previous_attempt_as_current(self):
        rid = self.submit()
        self.action('enqueue', response_id=rid)
        self.svc.work_one(lambda p, a: {**fixture_engine(p, a), 'analytic_mark': None})
        self.assertIsNotNone(self.row(rid)['result'])
        self.action('retry', response_id=rid)
        def unavailable(package, answer):
            raise RuntimeError('provider unavailable')
        self.svc.work_one(unavailable)
        self.assertIsNone(self.row(rid)['result'])
        attempts = self.action('replay', 'analyst', response_id=rid)['attempts']
        self.assertIsNotNone(attempts[0]['result'])
        self.assertIsNone(attempts[1]['result'])

    def replacement(self, original, **overrides):
        data = {'response_id': original, 'answer': 'Corrected transcription of isolation.', 'source_type': 'typed',
                'transcription_confirmed': False, 'idempotency_key': 'replacement-' + str(original), 'reason': 'Correct verified transcription error'}
        data.update(overrides)
        return self.action('response_replace', **data)

    def test_withdrawn_response_replacement_retains_history_and_is_idempotent(self):
        original = self.submit()
        old_answer = self.row(original)['answer']
        self.action('withdraw', response_id=original, reason='Incorrect transcription')
        revision = self.row(original)['revision']
        replacement = self.replacement(original, revision=revision)
        self.assertFalse(replacement['duplicate'])
        repeated = self.replacement(original, revision=revision)
        self.assertTrue(repeated['duplicate'])
        self.assertEqual(replacement['id'], repeated['id'])
        old, new = self.row(original), self.row(replacement['id'])
        self.assertEqual((old['status'], old['answer']), ('withdrawn', old_answer))
        self.assertEqual(old['replaced_by'], new['id'])
        self.assertEqual(new['replacement_of'], old['id'])
        self.assertEqual(new['candidate_code'], old['candidate_code'])
        self.assertEqual(new['package_id'], old['package_id'])
        self.review(new['id'])
        self.review(new['id'], 'reviewer2')
        self.decision(new['id'])
        self.action('release', 'release', response_id=new['id'])
        self.assertEqual(len(self.action('report', kind='marks')['rows']), 1)
        self.assertTrue(self.action('audit_verify', 'auditor')['valid'])

    def test_replacement_requires_withdrawal_reason_scope_and_preserved_identity(self):
        original = self.submit()
        with self.assertRaises(AppError):
            self.replacement(original)
        self.action('withdraw', response_id=original, reason='Correct response')
        for changes in ({'reason': ''}, {'candidate_code': 'OTHER'}, {'package_id': self.pid + 1}, {'transcription_confirmed': False, 'source_type': 'verified_transcription'}):
            with self.subTest(changes=changes), self.assertRaises(AppError):
                self.replacement(original, **changes)
        self.assert_error(403, 'response_replace', 'outside', response_id=original)
        with self.assertRaises(AppError):
            self.submit(idempotency_key='fresh-submit-key')
        self.assertEqual(len(self.action('state')['responses']), 1)

    def test_replacement_chain_and_conflicting_idempotency_are_safe(self):
        original = self.submit()
        self.action('withdraw', response_id=original, reason='First correction')
        first = self.replacement(original)['id']
        with self.assertRaises(AppError):
            self.replacement(original, answer='Different content')
        self.action('withdraw', response_id=first, reason='Second verified correction')
        second = self.replacement(first)['id']
        with self.assertRaises(AppError):
            self.replacement(original, idempotency_key='fork-chain')
        self.assertEqual(self.row(second)['replacement_of'], first)
        self.assertEqual(len(self.action('state')['replacements']), 2)

    def test_concurrent_replacement_has_one_active_response(self):
        original = self.submit()
        self.action('withdraw', response_id=original, reason='Correct response')
        barrier = threading.Barrier(2)
        successes, errors = [], []
        def create(number):
            barrier.wait(timeout=5)
            try:
                successes.append(self.replacement(original, idempotency_key='concurrent-' + str(number)))
            except AppError as exc:
                errors.append(exc.status)
        threads = [threading.Thread(target=create, args=(n,)) for n in range(2)]
        for thread in threads: thread.start()
        for thread in threads: thread.join(5)
        self.assertTrue(all(not t.is_alive() for t in threads))
        self.assertEqual(len(successes), 1)
        self.assertEqual(errors, [409])
        self.assertEqual(len(self.action('state')['responses']), 2)

    def test_sql_guards_reject_illegal_states_and_cross_response_results(self):
        first, second = self.submit(), self.submit('C002')
        job = self.action('enqueue', response_id=first)['job_id']
        db = self.svc.connect()
        try:
            for sql, values in [
                ("UPDATE responses SET status='released',revision=revision+1,final_mark=10,released_at='now' WHERE id=?", (second,)),
                ("UPDATE responses SET revision=revision+5 WHERE id=?", (second,)),
                ("UPDATE packages SET approved_by=NULL WHERE id=?", (self.pid,)),
                ("INSERT INTO results(response_id,job_id,error,created_at) VALUES(?,?,'wrong link','now')", (second, job))]:
                with self.subTest(sql=sql), self.assertRaises(sqlite3.IntegrityError):
                    db.execute(sql, values)
        finally:
            db.close()

    def test_replacement_links_are_immutable(self):
        original = self.submit()
        self.action('withdraw', response_id=original, reason='Correction')
        self.replacement(original)
        db = self.svc.connect()
        try:
            for sql in ("UPDATE response_replacements SET reason='changed'", 'DELETE FROM response_replacements'):
                with self.assertRaises(sqlite3.IntegrityError):
                    db.execute(sql)
        finally:
            db.close()

    def legacy_copy(self, legacy_path):
        schema = Path('tests/fixtures/schema_v2.sql').read_text().split('-- Additive integrity guards')[0]
        schema = schema.replace("VALUES('schema_version','2')", "VALUES('schema_version','1')")
        schema = re.sub(r"CREATE UNIQUE INDEX IF NOT EXISTS one_current_candidate.*?;\n", '', schema)
        schema = re.sub(r'CREATE TABLE IF NOT EXISTS response_replacements\(.*?;\n', '', schema, flags=re.S)
        schema = schema.replace(' UNIQUE(submitted_by,idempotency_key));', ' UNIQUE(package_id,candidate_code),UNIQUE(submitted_by,idempotency_key));')
        legacy = sqlite3.connect(legacy_path)
        legacy.executescript(schema)
        legacy.execute('ATTACH DATABASE ? AS source', (str(self.path),))
        tables = [r[0] for r in legacy.execute("SELECT name FROM sqlite_master WHERE type='table' AND name NOT IN('metadata','sqlite_sequence')")]
        for table in tables:
            legacy.execute(f'INSERT INTO {table} SELECT * FROM source.{table}')
        legacy.commit()
        legacy.close()

    def test_database_v1_upgrade_preserves_released_records_and_foreign_keys(self):
        rid = self.released()
        legacy_path = Path(self.temp.name) / 'legacy.db'
        self.legacy_copy(legacy_path)
        upgraded = Service(legacy_path)
        upgraded.initialize()
        upgraded.initialize()  # restart/repeated upgrade is harmless
        with upgraded.connect() as db:
            self.assertEqual(db.execute("SELECT value FROM metadata WHERE key='schema_version'").fetchone()[0], '5')
            self.assertEqual(db.execute('PRAGMA foreign_key_check').fetchall(), [])
            self.assertEqual(db.execute('SELECT final_mark FROM responses WHERE id=?', (rid,)).fetchone()[0], 8)
        self.assertTrue(upgraded.dispatch('audit_verify', self.users['auditor'], {})['valid'])
        state = upgraded.dispatch('state', self.users['operator'], {})
        self.assertEqual(state['responses'][0]['status'], 'released')

    def test_unknown_schema_version_rejected_without_mutating_it(self):
        with self.svc.connect() as db:
            db.execute("UPDATE metadata SET value='99' WHERE key='schema_version'")
        with self.assertRaises(AppError):
            self.svc.initialize()
        with self.svc.connect() as db:
            self.assertEqual(db.execute("SELECT value FROM metadata WHERE key='schema_version'").fetchone()[0], '99')

    def test_summary_statistics_include_only_current_released_marks(self):
        first = self.released()
        second = self.submit('C002')
        self.review(second, mark=4)
        self.review(second, 'reviewer2', mark=4)
        self.decision(second, mark=4)
        self.action('release', 'release', response_id=second)
        withdrawn = self.submit('C003')
        self.action('withdraw', response_id=withdrawn, reason='Incorrect candidate')
        self.submit('C004')
        row = self.action('report', kind='summary')['rows'][0]
        self.assertEqual((row['response_count'], row['released_count'], row['pending_count'], row['withdrawn_count']), (4, 2, 1, 1))
        self.assertEqual((row['minimum_mark'], row['maximum_mark'], row['mean_mark'], row['population_stddev_mark']), (4, 8, 6, 2))
        self.action('appeal', response_id=first, reason='Review alternative')
        row = self.action('report', kind='summary')['rows'][0]
        self.assertEqual((row['released_count'], row['mean_mark'], row['population_stddev_mark']), (1, 4, 0))
        self.assert_error(403, 'report', 'outside', kind='summary', course_id=self.cid)

    def test_criterion_report_respects_blind_review_and_scope(self):
        rid = self.submit()
        self.review(rid)
        self.assertEqual(self.action('report', 'reviewer2', kind='criterion')['rows'], [])
        self.assertEqual(self.action('report', 'moderator1', kind='criterion')['rows'], [])
        self.assertEqual(len(self.action('report', 'reviewer1', kind='criterion')['rows']), 2)
        self.review(rid, 'reviewer2')
        self.assertEqual(len(self.action('report', 'moderator1', kind='criterion')['rows']), 4)
        self.assert_error(403, 'report', 'operator', kind='criterion')
        self.assertEqual(self.action('report', 'outside', kind='criterion')['rows'], [])

    def test_release_history_preserves_old_marks_and_blinds_appeal_moderator(self):
        rid = self.released()
        self.assertEqual(self.action('report', kind='release_history')['rows'][0]['release_state'], 'current')
        self.action('appeal', response_id=rid, reason='Review alternative')
        self.assertEqual(self.action('report', kind='release_history')['rows'][0]['release_state'], 'under_appeal')
        self.assertEqual(self.action('report', 'moderator2', kind='release_history')['rows'], [])
        self.review(rid, mark=9)
        self.review(rid, 'reviewer2', mark=9)
        self.decision(rid, 'moderator2', 'resolve_appeal', 9)
        self.action('release', 'release', response_id=rid)
        rows = self.action('report', kind='release_history')['rows']
        self.assertEqual([r['mark'] for r in rows], [8, 9])
        self.assertEqual([r['release_state'] for r in rows], ['superseded', 'current'])
        self.assertEqual([r['cycle'] for r in rows], [0, 1])

    def test_auditor_replay_does_not_leak_model_answer_excerpts(self):
        from certigrade.engine import evaluate
        rid = self.submit(answer='Isolation and virtual memory.')
        self.action('enqueue', response_id=rid)
        self.svc.work_one(evaluate)
        replay = self.action('replay', 'auditor', response_id=rid)
        self.assertTrue(replay['redacted'])
        self.assertNotIn('package', replay)
        for attempt in replay['attempts']:
            self.assertNotIn('result', attempt)
            self.assertNotIn('result', attempt.get('replay_check', {}))
        self.assertNotIn('Isolation and virtual memory.', json.dumps(replay))

    def test_unfiltered_report_export_is_visible_in_course_audit(self):
        self.submit()
        self.action('report', kind='workload')
        audit = self.action('report', 'auditor', kind='audit', course_id=self.cid)
        self.assertTrue(any(r['action'] == 'report_requested' and r['entity'] == 'workload' for r in audit['rows']))

    def test_initialize_does_not_modify_an_unrelated_database(self):
        path = Path(self.temp.name) / 'unrelated.db'
        with sqlite3.connect(path) as db:
            db.execute('CREATE TABLE other_application(value TEXT)')
            db.execute("INSERT INTO other_application VALUES('retain')")
        with self.assertRaises(AppError):
            Service(path).initialize()
        with sqlite3.connect(path) as db:
            self.assertEqual(db.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall(), [('other_application',)])
            self.assertEqual(db.execute('SELECT value FROM other_application').fetchone()[0], 'retain')

    def test_state_read_does_not_wait_for_an_uncommitted_writer(self):
        self.submit()
        writer = self.svc.connect()
        writer.execute('BEGIN IMMEDIATE')
        writer.execute("UPDATE users SET active=1 WHERE id=?", (self.users['operator']['id'],))
        complete = threading.Event()
        outputs = []
        def read_state():
            try:
                outputs.append(self.action('state'))
            finally:
                complete.set()
        thread = threading.Thread(target=read_state)
        thread.start()
        try:
            self.assertTrue(complete.wait(3), 'A GUI read should not require a writer lock')
        finally:
            writer.rollback()
            writer.close()
            thread.join(5)
        self.assertEqual(len(outputs[0]['responses']), 1)

    def test_v1_upgrade_failure_rolls_back_schema_and_data(self):
        self.released()
        legacy_path = Path(self.temp.name) / 'broken-legacy.db'
        self.legacy_copy(legacy_path)
        with sqlite3.connect(legacy_path) as db:
            db.execute("INSERT INTO sessions VALUES('orphan-session',999999,'csrf',9999999999)")
        with self.assertRaises(AppError):
            Service(legacy_path).initialize()
        with sqlite3.connect(legacy_path) as db:
            self.assertEqual(db.execute("SELECT value FROM metadata WHERE key='schema_version'").fetchone()[0], '1')
            self.assertIsNone(db.execute("SELECT 1 FROM sqlite_master WHERE name='response_replacements'").fetchone())
            self.assertIsNone(db.execute("SELECT 1 FROM sqlite_master WHERE name='responses_v2'").fetchone())
            self.assertEqual(db.execute("SELECT COUNT(*) FROM responses WHERE status='released'").fetchone()[0], 1)
            db.execute("DELETE FROM sessions WHERE token_hash='orphan-session'")
        Service(legacy_path).initialize()
        self.assertTrue(Service(legacy_path).dispatch('audit_verify', self.users['auditor'], {})['valid'])

    def test_multicourse_report_audit_does_not_disclose_other_course_scope(self):
        self.submit()
        self.action('member_add', 'admin', course_id=self.other_cid, user_id=self.users['operator']['id'])
        self.action('report', kind='workload')
        events = self.action('report', 'auditor', kind='audit', course_id=self.cid)['rows']
        request = next(r for r in reversed(events) if r['action'] == 'report_requested' and r['entity'] == 'workload')
        self.assertEqual(json.loads(request['payload'])['course_ids'], [self.cid])
        self.assertEqual(json.loads(request['payload'])['row_count'], 1)


if __name__ == '__main__':
    unittest.main()
