"""Candidate isolation, appeal intake, immutable export and recovery regression tests."""
import csv
import io
import json
import sqlite3
import threading
import time
import unittest
from pathlib import Path
from unittest.mock import patch

from certigrade import integrations
from certigrade.reports import export
from certigrade.service import AppError, _sha
import test_service as fixtures


class IntegrationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        fixtures.ServiceWorkflowTests.setUpClass.__func__(cls)
        db = sqlite3.connect(cls.base_path)
        db.executescript((Path(integrations.__file__).with_name('integrations_schema.sql')).read_text())
        db.close()

    tearDownClass = fixtures.ServiceWorkflowTests.__dict__['tearDownClass']
    setUp = fixtures.ServiceWorkflowTests.setUp
    tearDown = fixtures.ServiceWorkflowTests.tearDown
    submit = fixtures.ServiceWorkflowTests.submit
    review = fixtures.ServiceWorkflowTests.review
    decision = fixtures.ServiceWorkflowTests.decision
    released = fixtures.ServiceWorkflowTests.released
    assert_error = fixtures.ServiceWorkflowTests.assert_error

    def action(self, name, who='operator', **data):
        if name in integrations.ACTIONS:
            with self.svc._tx() as db:
                actor = self.svc._user(db, self.users[who])
                return integrations.action(self.svc, db, actor, name, data)
        return self.svc.dispatch(name, self.users[who], data)

    def portal(self, name='candidate_access', token=None, **data):
        return integrations.public_action(self.svc, name, {'token': token if token is not None else self.token, **data})

    def token_for(self, candidate='C001', **changes):
        data = {'course_id': self.cid, 'candidate_code': candidate, 'expires_hours': 24}
        data.update(changes)
        result = self.action('candidate_token_issue', **data)
        self.token = result['token']
        return result

    def request(self, rid, **changes):
        data = {'response_id': rid, 'reason': 'Please review the awarded mark.', 'idempotency_key': 'request-1'}
        data.update(changes)
        return self.portal('candidate_appeal_request', **data)

    def decide(self, request_id, **changes):
        data = {'request_id': request_id, 'decision': 'accepted', 'reason': 'Candidate identity verified against register.', 'identity_confirmed': True}
        data.update(changes)
        return self.action('candidate_appeal_decide', **data)

    def batch(self, **changes):
        data = {'course_id': self.cid, 'format': 'csv', 'destination': 'VCET ERP manual import', 'idempotency_key': 'batch-1'}
        data.update(changes)
        return self.action('release_export_create', 'release', **data)

    def status(self, bid, status='acknowledged', **changes):
        data = {'batch_id': bid, 'status': status, 'reason': 'Manual destination verification.', 'receipt': 'ERP-import-001', 'idempotency_key': 'event-' + status}
        data.update(changes)
        return self.action('release_export_status', 'release', **data)

    def integration_state(self, who='operator'):
        with self.svc._tx(read_only=True) as db:
            return integrations.state(self.svc, db, self.users[who])['integrations']

    def expect_public_error(self, code, name='candidate_access', **data):
        with self.assertRaises(AppError) as caught:
            self.portal(name, **data)
        self.assertEqual(code, caught.exception.status)

    def test_token_secret_only_returned_once_and_hash_persisted(self):
        self.submit()
        result = self.token_for()
        with self.svc._tx(read_only=True) as db:
            stored = dict(db.execute('SELECT * FROM candidate_tokens').fetchone())
            audit = [dict(r) for r in db.execute('SELECT * FROM audit')]
        self.assertEqual(stored['token_hash'], _sha(result['token']))
        self.assertNotIn(result['token'], json.dumps([stored, audit, self.integration_state()]))
        self.assertNotIn('token_hash', self.integration_state()['tokens'][0])

    def test_token_issuance_requires_course_candidate_and_role(self):
        self.submit()
        for who in ('admin', 'owner', 'reviewer1', 'moderator1', 'analyst', 'auditor'):
            self.assert_error(403, 'candidate_token_issue', who, course_id=self.cid, candidate_code='C001')
        self.assert_error(404, 'candidate_token_issue', course_id=self.cid, candidate_code='missing')
        self.assert_error(403, 'candidate_token_issue', course_id=self.other_cid, candidate_code='C001')
        for hours in (0, 721, True, '24', float('nan')):
            self.assert_error(400, 'candidate_token_issue', course_id=self.cid, candidate_code='C001', expires_hours=hours)

    def test_invalid_expired_and_unknown_tokens_rejected(self):
        self.submit()
        issued = self.token_for()
        for token in ('', None, 'x' * 43, [], 2):
            with self.assertRaises(AppError) as caught:
                integrations.public_action(self.svc, 'candidate_access', {'token': token})
            self.assertEqual(401, caught.exception.status)
        with patch('certigrade.integrations.time.time', return_value=issued['expires_at'] + 1):
            self.expect_public_error(401)

    def test_token_revocation_is_effective_and_idempotent(self):
        self.submit()
        issued = self.token_for()
        first = self.action('candidate_token_revoke', token_id=issued['id'], reason='Access concluded')
        self.assertEqual(first, self.action('candidate_token_revoke', token_id=issued['id'], reason='Access concluded'))
        self.expect_public_error(401)

    def test_inactive_issuer_invalidates_token(self):
        self.submit()
        self.token_for()
        self.action('user_update', 'admin', user_id=self.users['operator']['id'], active=False)
        self.expect_public_error(401)

    def test_revoked_issuer_membership_invalidates_token(self):
        self.submit()
        self.token_for()
        self.action('member_remove', 'admin', user_id=self.users['operator']['id'], course_id=self.cid)
        self.expect_public_error(401)

    def test_candidate_reads_only_own_current_released_results(self):
        rid = self.released()
        pending = self.submit('C002')
        self.token_for()
        data = self.portal()
        self.assertEqual([rid], [r['response_id'] for r in data['results']])
        for forbidden in ('answer', 'reason', 'reviewer_id', 'trace', 'analytic_mark'):
            self.assertNotIn(forbidden, data['results'][0])
        self.token_for('C002')
        self.assertEqual([], self.portal()['results'])
        self.expect_public_error(404, 'candidate_appeal_request', response_id=rid, reason='Cross candidate', idempotency_key='cross')
        self.expect_public_error(409, 'candidate_appeal_request', response_id=pending, reason='Not released', idempotency_key='pending')

    def test_public_action_validation(self):
        self.token = 'x' * 43
        self.expect_public_error(404, 'unknown')
        with self.assertRaises(AppError):
            integrations.public_action(self.svc, 'candidate_access', [])

    def test_request_idempotency_and_one_request_per_cycle(self):
        rid = self.released()
        self.token_for()
        first = self.request(rid)
        self.assertEqual(first, self.request(rid))
        self.expect_public_error(409, 'candidate_appeal_request', response_id=rid, reason='Changed', idempotency_key='request-1')
        self.expect_public_error(409, 'candidate_appeal_request', response_id=rid, reason='Please review the awarded mark.', idempotency_key='different-key')
        self.assertEqual(1, len(self.portal()['requests']))

    def test_accept_requires_explicit_identity_verification(self):
        rid = self.released()
        self.token_for()
        request = self.request(rid)
        self.assert_error(400, 'candidate_appeal_decide', request_id=request['id'], decision='accepted', reason='Verified')
        with self.assertRaises(AppError):
            self.decide(request['id'], identity_confirmed=False)
        self.assertEqual('pending', self.portal()['requests'][0]['status'])

    def test_accept_opens_core_appeal_and_hides_old_release(self):
        rid = self.released()
        self.token_for()
        request = self.request(rid)
        result = self.decide(request['id'])
        self.assertTrue(result['appeal_id'])
        self.assertEqual([], self.portal()['results'])
        with self.svc._tx(read_only=True) as db:
            row = db.execute('SELECT status,cycle,final_mark FROM responses WHERE id=?', (rid,)).fetchone()
            self.assertEqual(('appeal_open', 1, None), tuple(row))
        self.assertEqual('accepted', self.portal()['requests'][0]['status'])

    def test_accept_decision_is_idempotent_but_not_reversible(self):
        rid = self.released()
        self.token_for()
        request = self.request(rid)
        first = self.decide(request['id'])
        self.assertEqual(first, self.decide(request['id']))
        with self.assertRaises(AppError):
            self.decide(request['id'], decision='rejected')

    def test_rejection_preserves_release(self):
        rid = self.released()
        self.token_for()
        request = self.request(rid)
        self.decide(request['id'], decision='rejected', identity_confirmed=False)
        self.assertEqual(rid, self.portal()['results'][0]['response_id'])
        self.assertEqual('rejected', self.portal()['requests'][0]['status'])

    def test_stale_request_cannot_open_a_new_appeal(self):
        rid = self.released()
        self.token_for()
        request = self.request(rid)
        self.action('appeal', response_id=rid, reason='Offline request opened first')
        with self.assertRaises(AppError) as caught:
            self.decide(request['id'])
        self.assertEqual(409, caught.exception.status)
        self.assertEqual('pending', self.portal()['requests'][0]['status'])
        self.decide(request['id'], decision='rejected', reason='Earlier appeal already active.')

    def test_request_decision_is_operator_only(self):
        rid = self.released()
        self.token_for()
        request = self.request(rid)
        for who in ('release', 'moderator1', 'reviewer1', 'auditor', 'admin'):
            self.assert_error(403, 'candidate_appeal_decide', who, request_id=request['id'], decision='accepted', reason='No', identity_confirmed=True)

    def test_intake_cannot_leak_old_marks_to_blind_reviewers(self):
        rid = self.released()
        self.token_for()
        self.request(rid, reason='I expected 10 instead of 8')
        for who in ('reviewer1', 'moderator1', 'owner', 'analyst', 'admin', 'outside'):
            self.assertEqual({'tokens': [], 'requests': [], 'batches': [], 'notifications': []}, self.integration_state(who))

    def test_candidate_notification_receipt_and_scope(self):
        rid = self.released()
        self.token_for()
        self.request(rid)
        note = self.portal()['notifications'][0]
        first = self.portal('candidate_notification_read', notification_id=note['id'])
        self.assertEqual(first, self.portal('candidate_notification_read', notification_id=note['id']))
        self.assertEqual(first['read_at'], self.portal()['notifications'][0]['read_at'])
        self.submit('C002')
        self.token_for('C002')
        self.expect_public_error(404, 'candidate_notification_read', notification_id=note['id'])

    def test_staff_notification_receipts_are_per_user(self):
        rid = self.released()
        self.token_for()
        self.request(rid)
        nid = self.integration_state()['notifications'][0]['id']
        first = self.action('notification_read', notification_id=nid)
        self.assertEqual(first, self.action('notification_read', notification_id=nid))
        self.assertIsNotNone(self.integration_state()['notifications'][0]['read_at'])
        self.assertIsNone(self.integration_state('release')['notifications'][0]['read_at'])
        self.assert_error(403, 'notification_read', 'moderator1', notification_id=nid)

    def test_export_csv_and_json_snapshot_manifest(self):
        rid = self.released()
        for fmt in ('csv', 'json'):
            batch = self.batch(format=fmt, idempotency_key='batch-' + fmt)
            fetched = self.action('release_export_fetch', 'release', batch_id=batch['id'])
            self.assertEqual(rid, fetched['manifest']['source_releases'][0]['response_id'])
            self.assertEqual(_sha(fetched['content']), fetched['manifest']['content_sha256'])
            if fmt == 'csv':
                rows = list(csv.DictReader(io.StringIO(fetched['content'].lstrip('\ufeff'))))
            else:
                rows = json.loads(fetched['content'])['rows']
            self.assertEqual(1, len(rows))
            self.assertEqual('C001', rows[0]['candidate_code'])
            self.assertEqual(8, float(rows[0]['mark']))

    def test_export_empty_scope_and_unsupported_format_rejected(self):
        self.assert_error(409, 'release_export_create', 'release', course_id=self.cid, destination='ERP', idempotency_key='empty')
        self.released()
        self.assert_error(400, 'release_export_create', 'release', course_id=self.cid, destination='ERP', format='xml', idempotency_key='wrong')

    def test_export_creation_idempotency(self):
        self.released()
        first = self.batch()
        self.assertEqual(first, self.batch())
        with self.assertRaises(AppError):
            self.batch(destination='Other destination')
        self.assertEqual(1, len(self.integration_state('release')['batches']))

    def test_export_role_and_cross_course_enforced(self):
        self.released()
        bid = self.batch()['id']
        for who in ('admin', 'operator', 'moderator1', 'analyst', 'auditor'):
            self.assert_error(403, 'release_export_fetch', who, batch_id=bid)
        self.action('member_remove', 'admin', user_id=self.users['release']['id'], course_id=self.cid)
        self.assert_error(403, 'release_export_fetch', 'release', batch_id=bid)

    def test_export_failed_retry_acknowledge_durable_events(self):
        self.released()
        bid = self.batch()['id']
        self.assertEqual('failed', self.status(bid, 'failed')['status'])
        self.assertEqual('pending', self.status(bid, 'retry')['status'])
        acknowledged = self.status(bid)
        self.assertEqual('acknowledged', acknowledged['status'])
        self.assertEqual(['created', 'failed', 'retry', 'acknowledged'], [e['action'] for e in acknowledged['events']])
        self.assertEqual(acknowledged, self.status(bid))
        with self.assertRaises(AppError):
            self.status(bid, receipt='changed')

    def test_export_status_guards(self):
        self.released()
        bid = self.batch()['id']
        for kwargs in ({'status': 'retry'}, {'receipt': ''}, {'status': 'posted'}, {'idempotency_key': '__created__'}):
            with self.assertRaises(AppError):
                self.status(bid, **kwargs)
        self.assertEqual('pending', self.integration_state('release')['batches'][0]['status'])

    def test_export_fetch_and_ack_reject_appealed_snapshot(self):
        rid = self.released()
        bid = self.batch()['id']
        self.action('appeal', response_id=rid, reason='Appeal opened')
        self.assert_error(409, 'release_export_fetch', 'release', batch_id=bid)
        with self.assertRaises(AppError) as caught:
            self.status(bid)
        self.assertEqual(409, caught.exception.status)
        self.assertFalse(self.integration_state('release')['batches'][0]['current'])

    def test_idempotent_ack_cannot_revalidate_stale_release(self):
        rid = self.released()
        bid = self.batch()['id']
        self.status(bid)
        self.action('appeal', response_id=rid, reason='Appeal after acknowledged import')
        with self.assertRaises(AppError):
            self.status(bid)
        self.assertEqual('acknowledged', self.integration_state('release')['batches'][0]['status'])

    def test_released_again_same_mark_still_invalidates_old_export(self):
        rid = self.released()
        bid = self.batch()['id']
        self.action('appeal', response_id=rid, reason='Appeal opened')
        self.review(rid)
        self.review(rid, 'reviewer2')
        self.decision(rid, 'moderator2', action='resolve_appeal')
        self.action('release', 'release', response_id=rid)
        self.assert_error(409, 'release_export_fetch', 'release', batch_id=bid)
        fresh = self.batch(idempotency_key='new-cycle')
        self.assertTrue(fresh['current'])

    def test_export_immutable_database_guards(self):
        self.released()
        bid = self.batch()['id']
        with self.svc.connect() as db:
            for sql in ('UPDATE release_export_batches SET content=\'changed\' WHERE id=?', 'DELETE FROM release_export_batches WHERE id=?', 'UPDATE release_export_events SET reason=\'changed\' WHERE batch_id=?'):
                with self.assertRaises(sqlite3.IntegrityError):
                    db.execute(sql, (bid,))

    def test_report_rows_and_all_export_formats(self):
        rid = self.released()
        self.token_for()
        self.request(rid)
        self.batch()
        for kind in integrations.REPORT_ROLES:
            with self.svc._tx() as db:
                report = integrations.report(self.svc, db, self.users['release'], {'kind': kind, 'course_id': self.cid})
            self.assertEqual(1, len(report['rows']))
            for fmt in ('csv', 'json', 'xlsx', 'pdf'):
                payload, mime = export(report, fmt)
                self.assertGreater(len(payload), 20)
        with self.svc._tx() as db:
            with self.assertRaises(AppError):
                integrations.report(self.svc, db, self.users['moderator1'], {'kind': 'candidate_requests', 'course_id': self.cid})

    def test_candidate_request_concurrent_retries_create_one_row(self):
        rid = self.released()
        self.token_for()
        results, errors = [], []
        def run():
            try:
                results.append(self.request(rid))
            except Exception as exc:
                errors.append(exc)
        threads = [threading.Thread(target=run) for _ in range(4)]
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join()
        self.assertEqual([], errors)
        self.assertEqual(1, len({r['id'] for r in results}))
        self.assertEqual(1, len(self.portal()['requests']))

    def test_audit_chain_stays_valid_after_integration_workflow(self):
        rid = self.released()
        self.token_for()
        req = self.request(rid)
        self.batch()
        self.decide(req['id'])
        self.assertTrue(self.action('audit_verify', 'admin')['valid'])


    def test_registered_integration_reports_visible_and_dispatched(self):
        self.released()
        self.batch()
        state=self.svc.dispatch('state',self.users['release'],{})
        self.assertIn('integration_outbox',state['report_kinds'])
        self.assertIn('candidate_requests',state['report_kinds'])
        report=self.svc.dispatch('report',self.users['release'],{'kind':'integration_outbox','course_id':self.cid})
        self.assertEqual(1,len(report['rows']))

    def test_formal_appeal_reason_does_not_disclose_prior_mark_to_blind_reviewers(self):
        rid=self.released()
        reason='The earlier mark was 8; please reconsider.'
        self.action('appeal',response_id=rid,reason=reason)
        for who in ('reviewer1','moderator2'):
            state=self.action('state',who)
            self.assertEqual('',state['appeals'][0]['reason'])
            self.assertTrue(state['appeals'][0]['reason_blinded'])
        report=self.action('report','moderator2',kind='appeals',course_id=self.cid)
        self.assertEqual('',report['rows'][0]['reason'])
        self.assertEqual(reason,self.action('state')['appeals'][0]['reason'])
        self.review(rid)
        # v1.4 keeps correction-capable first reviews blind until the second review.
        self.assertEqual('',self.action('state','reviewer1')['appeals'][0]['reason'])
        self.review(rid,'reviewer2')
        self.assertEqual(reason,self.action('state','reviewer1')['appeals'][0]['reason'])
        self.assertEqual(reason,self.action('report','moderator2',kind='appeals',course_id=self.cid)['rows'][0]['reason'])



    def test_all_course_reports_respect_membership_and_allow_empty_scope(self):
        rid=self.released()
        self.token_for()
        self.request(rid)
        self.batch()
        for kind in integrations.REPORT_KINDS:
            report=self.action('report','release',kind=kind)
            self.assertEqual([self.cid],report['metadata']['course_ids'])
            self.assertEqual(1,len(report['rows']))
            self.assertEqual({self.cid},{r['course_id'] for r in report['rows']})
            self.assert_error(403,'report','release',kind=kind,course_id=self.other_cid)
        self.action('member_add','admin',course_id=self.other_cid,user_id=self.users['release']['id'])
        for kind in integrations.REPORT_KINDS:
            empty=self.action('report','release',kind=kind,course_id=self.other_cid)
            self.assertEqual([],empty['rows'])
            self.assertEqual([self.other_cid],empty['metadata']['course_ids'])
            report=self.action('report','release',kind=kind)
            self.assertEqual([self.cid,self.other_cid],report['metadata']['course_ids'])
            self.assertEqual(1,len(report['rows']))
        self.action('member_remove','admin',course_id=self.cid,user_id=self.users['release']['id'])
        self.action('member_remove','admin',course_id=self.other_cid,user_id=self.users['release']['id'])
        for kind in integrations.REPORT_KINDS:
            empty=self.action('report','release',kind=kind)
            self.assertEqual([],empty['rows'])
            self.assertEqual([],empty['metadata']['course_ids'])


if __name__ == '__main__':
    unittest.main()
