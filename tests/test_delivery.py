"""Outbound adapter tests use only injected transports and SMTP/HTTPS mocks."""
import csv
import io
import json
import os
import sqlite3
import ssl
import threading
import time
import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch

from certigrade import delivery, integrations
from certigrade.reports import export
from certigrade.service import AppError
import test_service as fixtures


class DeliveryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        fixtures.ServiceWorkflowTests.setUpClass.__func__(cls)
        db = sqlite3.connect(cls.base_path)
        db.executescript(Path(delivery.__file__).with_name('delivery_schema.sql').read_text())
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
        if name in delivery.ACTIONS:
            with self.svc._tx() as db:
                return delivery.action(self.svc, db, self.svc._user(db, self.users[who]), name, data)
        return self.svc.dispatch(name, self.users[who], data)

    def batch(self):
        return self.action('release_export_create', 'release', course_id=self.cid, format='json', destination='VCET ERP', idempotency_key='batch')

    def erp_job(self):
        self.rid = self.released()
        batch = self.batch()
        return self.action('delivery_queue', 'release', channel='erp', batch_id=batch['id'], idempotency_key='send-erp')

    def contact(self, **overrides):
        data = {'course_id': self.cid, 'candidate_code': 'C001', 'email': 'candidate@example.test', 'verified': True, 'reason': 'Checked signed college register', 'revision': 0}
        data.update(overrides)
        return self.action('delivery_contact_save', **data)

    def email_job(self):
        self.submit()
        self.contact()
        with self.svc._tx() as db:
            nid = integrations._notify(db, self.cid, 'C001', 'candidate', 'fixture', 1, 'PRIVATE MARK 99; SECRET TOKEN must never be emailed')
        return self.action('delivery_queue', channel='email', notification_id=nid, idempotency_key='send-email')

    def row(self, jid):
        with self.svc._tx(read_only=True) as db:
            return dict(db.execute('SELECT * FROM delivery_jobs WHERE id=?', (jid,)).fetchone())

    @staticmethod
    def accepted(payload):
        return {'accepted': True, 'idempotency_key': payload['idempotency_key'], 'content_sha256': payload['content_sha256'], 'receipt': 'fixture-receipt-1'}

    def test_erp_success_acks_existing_export_and_persists_attempt(self):
        job = self.erp_job()
        result = delivery.worker_once(self.svc, self.accepted)
        self.assertEqual('sent', result['status'])
        self.assertEqual(1, self.row(job['id'])['attempts'])
        with self.svc._tx(read_only=True) as db:
            self.assertEqual('acknowledged', db.execute('SELECT status FROM release_export_batches').fetchone()[0])
            self.assertEqual('erp_acknowledged', db.execute('SELECT outcome FROM delivery_attempts').fetchone()[0])
        self.assertEqual({'processed': False}, delivery.worker_once(self.svc, self.accepted))

    def test_email_fixed_minimal_body_and_smtp_outcome(self):
        job = self.email_job()
        payloads = []
        def transport(payload):
            payloads.append(payload)
            return self.accepted(payload)
        result = delivery.worker_once(self.svc, transport)
        self.assertEqual('smtp_accepted_delivery_unconfirmed', result['outcome'])
        self.assertEqual('candidate@example.test', payloads[0]['to'])
        self.assertNotIn('PRIVATE', json.dumps(payloads))
        self.assertNotIn('SECRET', json.dumps(payloads))
        self.assertNotIn('candidate_code', payloads[0])
        self.assertEqual('sent', self.row(job['id'])['status'])

    def test_queue_idempotency_and_different_parameters_conflict(self):
        job = self.erp_job()
        again = self.action('delivery_queue', 'release', channel='erp', batch_id=job['batch_id'], idempotency_key='send-erp')
        self.assertEqual(job, again)
        self.assert_error(409, 'delivery_queue', 'release', channel='erp', batch_id=99999, idempotency_key='send-erp')
        self.assert_error(409, 'delivery_queue', 'release', channel='erp', batch_id=job['batch_id'], idempotency_key='other-key')

    def test_queue_role_and_contact_scope(self):
        job = self.erp_job()
        self.assert_error(403, 'delivery_queue', channel='erp', batch_id=job['batch_id'], idempotency_key='wrong-role')
        self.assert_error(403, 'delivery_contact_save', 'reviewer1', course_id=self.cid, candidate_code='C001', email='x@example.test')
        self.assert_error(403, 'delivery_contact_save', course_id=self.other_cid, candidate_code='C001', email='x@example.test')
        self.assert_error(403, 'delivery_cancel', 'outside', job_id=job['id'], reason='Outside course')

    def test_contact_requires_verified_revision_and_plain_address(self):
        self.submit()
        for value in (False, 'true', 1, None):
            with self.assertRaises(AppError):
                self.contact(verified=value)
        for value in ('Display <candidate@example.test>', 'candidate@example.test\r\nBcc: x@y.test', '.a@example.test', 'a..b@example.test', 'a@-bad.example', 'a@localhost', None):
            with self.assertRaises(AppError):
                self.contact(email=value)
        contact = self.contact(email='Candidate@EXAMPLE.TEST')
        with self.assertRaises(AppError):
            self.contact(revision=0)
        updated = self.contact(revision=contact['revision'], email='next@example.test')
        self.assertEqual(2, updated['revision'])

    def test_contact_disabled_blocks_and_corrected_mapping_can_requeue(self):
        job = self.email_job()
        self.action('delivery_contact_disable', contact_id=job['contact_id'], revision=job['contact_revision'], reason='Address no longer valid')
        called = []
        result = delivery.worker_once(self.svc, lambda p: called.append(p))
        self.assertEqual('blocked', result['status'])
        self.assertFalse(called)
        self.contact(revision=2, email='replacement@example.test')
        new = self.action('delivery_queue', channel='email', notification_id=job['notification_id'], idempotency_key='corrected-map')
        self.assertNotEqual(job['id'], new['id'])
        self.assertEqual('sent', delivery.worker_once(self.svc, self.accepted)['status'])

    def test_contact_verifier_revocation_blocks_delivery(self):
        job = self.email_job()
        self.action('member_remove', 'admin', course_id=self.cid, user_id=self.users['operator']['id'])
        self.assertEqual('blocked', delivery.worker_once(self.svc, self.accepted)['status'])
        self.assertEqual(0, self.row(job['id'])['attempts'])

    def test_appeal_before_send_blocks_without_transport_call(self):
        job = self.erp_job()
        self.action('appeal', response_id=self.rid, reason='Candidate appeal')
        called = []
        result = delivery.worker_once(self.svc, lambda p: called.append(p))
        self.assertEqual('blocked', result['status'])
        self.assertFalse(called)
        self.assertEqual(0, self.row(job['id'])['attempts'])

    def test_appeal_during_send_withholds_local_ack_requires_reconcile(self):
        job = self.erp_job()
        def transport(payload):
            self.action('appeal', response_id=self.rid, reason='Concurrent appeal')
            return self.accepted(payload)
        result = delivery.worker_once(self.svc, transport)
        self.assertEqual('blocked', result['status'])
        self.assertEqual('source_changed_after_send_reconcile_destination', result['outcome'])
        with self.svc._tx(read_only=True) as db:
            self.assertEqual('pending', db.execute('SELECT status FROM release_export_batches').fetchone()[0])
        self.assertEqual('fixture-receipt-1', self.row(job['id'])['receipt'])

    def test_course_pause_blocks_send(self):
        self.erp_job()
        self.action('policy', 'owner', course_id=self.cid, paused=True, reason='Emergency hold')
        self.assertEqual('blocked', delivery.worker_once(self.svc, self.accepted)['status'])

    def test_revoked_creator_authority_during_send_blocks_ack(self):
        self.erp_job()
        def transport(payload):
            self.action('member_remove', 'admin', course_id=self.cid, user_id=self.users['release']['id'])
            return self.accepted(payload)
        self.assertEqual('blocked', delivery.worker_once(self.svc, transport)['status'])

    def test_failure_retry_preserves_remote_idempotency_key(self):
        job = self.erp_job()
        keys = []
        def failed(payload):
            keys.append(payload['idempotency_key'])
            raise OSError('SENSITIVE_CREDENTIAL_IN_EXCEPTION')
        self.assertEqual('retryable', delivery.worker_once(self.svc, failed)['status'])
        self.action('delivery_retry', 'release', job_id=job['id'], reason='Reconciled destination; retry same key')
        def success(payload):
            keys.append(payload['idempotency_key'])
            return self.accepted(payload)
        self.assertEqual('sent', delivery.worker_once(self.svc, success)['status'])
        self.assertEqual(keys[0], keys[1])
        with self.svc._tx(read_only=True) as db:
            self.assertNotIn('SENSITIVE_CREDENTIAL', json.dumps([dict(r) for r in db.execute('SELECT * FROM audit')]))
            self.assertEqual(2, db.execute('SELECT COUNT(*) FROM delivery_attempts').fetchone()[0])

    def test_destination_change_between_attempts_blocks_retry(self):
        job = self.erp_job()
        class Transport:
            target_hash = 'original-destination'
            def __call__(self, payload):
                raise OSError('fixture timeout')
        transport = Transport()
        self.assertEqual('retryable', delivery.worker_once(self.svc, transport)['status'])
        self.action('delivery_retry', 'release', job_id=job['id'], reason='Reconcile and retry')
        transport.target_hash = 'different-destination'
        self.assertEqual('blocked', delivery.worker_once(self.svc, transport)['status'])
        self.assertEqual(1, self.row(job['id'])['attempts'])

    def test_remote_receipt_cannot_echo_deployment_secret(self):
        self.erp_job()
        def echo(payload):
            return {**self.accepted(payload), 'receipt': 'contains-VERY_PRIVATE_CREDENTIAL'}
        with patch.dict(os.environ, {'CERTIGRADE_ERP_BEARER_TOKEN': 'VERY_PRIVATE_CREDENTIAL'}):
            self.assertEqual('retryable', delivery.worker_once(self.svc, echo)['status'])
        with self.svc._tx(read_only=True) as db:
            self.assertNotIn('VERY_PRIVATE_CREDENTIAL', json.dumps([dict(r) for r in db.execute('SELECT * FROM delivery_attempts')]))

    def test_receipt_mismatch_never_acks(self):
        self.erp_job()
        def mismatch(payload):
            result = self.accepted(payload)
            result['content_sha256'] = 'wrong'
            return result
        self.assertEqual('retryable', delivery.worker_once(self.svc, mismatch)['status'])
        with self.svc._tx(read_only=True) as db:
            self.assertEqual('pending', db.execute('SELECT status FROM release_export_batches').fetchone()[0])

    def test_invalid_receipt_variants(self):
        payload = {'idempotency_key': 'key', 'content_sha256': 'hash'}
        good = self.accepted(payload)
        for changed in (None, [], {**good, 'accepted': 1}, {**good, 'receipt': ''}, {**good, 'receipt': 'x\nunsafe'}, {**good, 'receipt': 'x'*201}, {**good, 'idempotency_key': 'wrong'}):
            with self.assertRaises(AppError):
                delivery._receipt(changed, payload)

    def test_lease_expiry_marks_ambiguous_and_requires_explicit_retry(self):
        job = self.erp_job()
        with self.svc._tx() as db:
            db.execute("UPDATE delivery_jobs SET status='sending',attempts=1,lease_token='crashed',lease_until=? WHERE id=?", (time.time()-1, job['id']))
            db.execute("INSERT INTO delivery_attempts(job_id,attempt,lease_token,started_at) VALUES(?,1,'crashed','fixture')", (job['id'],))
        self.assertEqual({'processed': False}, delivery.worker_once(self.svc, self.accepted))
        self.assertEqual('ambiguous', self.row(job['id'])['status'])
        self.action('delivery_retry', 'release', job_id=job['id'], reason='Destination reconciled')
        self.assertEqual('sent', delivery.worker_once(self.svc, self.accepted)['status'])

    def test_expired_lease_recovery_commits_even_when_next_job_delivery_disabled(self):
        expired = self.erp_job()
        batch = self.action('release_export_create', 'release', course_id=self.cid, format='json', destination='VCET ERP', idempotency_key='second-batch')
        queued = self.action('delivery_queue', 'release', channel='erp', batch_id=batch['id'], idempotency_key='second-delivery')
        with self.svc._tx() as db:
            db.execute("UPDATE delivery_jobs SET status='sending',attempts=1,lease_token='expired-claim',lease_until=? WHERE id=?", (time.time()-1, expired['id']))
            db.execute("INSERT INTO delivery_attempts(job_id,attempt,lease_token,started_at) VALUES(?,1,'expired-claim','fixture')", (expired['id'],))
        with patch.dict(os.environ, {}, clear=True), patch('certigrade.delivery.http.client.HTTPSConnection') as network, self.assertRaises(AppError) as caught:
            delivery.worker_once(self.svc)
        self.assertEqual(503, caught.exception.status)
        network.assert_not_called()
        self.assertEqual('ambiguous', self.row(expired['id'])['status'])
        self.assertIsNone(self.row(expired['id'])['lease_token'])
        self.assertEqual('queued', self.row(queued['id'])['status'])
        self.assertEqual(0, self.row(queued['id'])['attempts'])
        with self.svc._tx(read_only=True) as db:
            attempt = db.execute('SELECT finished_at,outcome FROM delivery_attempts WHERE job_id=?', (expired['id'],)).fetchone()
            self.assertIsNotNone(attempt['finished_at'])
            self.assertEqual('lease_expired_remote_outcome_unknown', attempt['outcome'])
            self.assertEqual(1, db.execute("SELECT COUNT(*) FROM delivery_events WHERE job_id=? AND action='ambiguous'", (expired['id'],)).fetchone()[0])
        # Reconciliation can now cancel the recovered job without enabling a sender.
        self.action('delivery_cancel', 'release', job_id=expired['id'], reason='Reconciled restored destination; do not resend')
        self.assertEqual('cancelled', self.row(expired['id'])['status'])

    def test_ack_after_expired_lease_is_ambiguous(self):
        job = self.erp_job()
        def expired(payload):
            with self.svc._tx() as db:
                db.execute('UPDATE delivery_jobs SET lease_until=? WHERE id=?', (time.time()-1, job['id']))
            return self.accepted(payload)
        self.assertEqual('ambiguous', delivery.worker_once(self.svc, expired)['status'])

    def test_two_workers_cannot_send_same_live_claim(self):
        self.erp_job()
        started, proceed = threading.Event(), threading.Event()
        first = []
        def slow(payload):
            started.set()
            self.assertTrue(proceed.wait(5))
            return self.accepted(payload)
        thread = threading.Thread(target=lambda: first.append(delivery.worker_once(self.svc, slow)))
        thread.start()
        try:
            self.assertTrue(started.wait(5))
            self.assertEqual({'processed': False}, delivery.worker_once(self.svc, self.accepted))
        finally:
            proceed.set()
            thread.join(5)
        self.assertEqual('sent', first[0]['status'])

    def test_cancel_queued_and_forbid_sent_cancel(self):
        job = self.erp_job()
        self.action('delivery_cancel', 'release', job_id=job['id'], reason='Operator cancelled')
        self.assertEqual({'processed': False}, delivery.worker_once(self.svc, self.accepted))
        new = self.action('delivery_queue', 'release', channel='erp', batch_id=job['batch_id'], idempotency_key='new-after-cancel')
        delivery.worker_once(self.svc, self.accepted)
        self.assert_error(409, 'delivery_cancel', 'release', job_id=new['id'], reason='Too late')

    def test_disabled_configuration_never_claims_or_sends(self):
        job = self.erp_job()
        with patch.dict(os.environ, {}, clear=True), self.assertRaises(AppError):
            delivery.worker_once(self.svc)
        self.assertEqual('queued', self.row(job['id'])['status'])
        self.assertEqual(0, self.row(job['id'])['attempts'])

    def test_reports_all_formats_and_scope(self):
        self.erp_job()
        delivery.worker_once(self.svc, self.accepted)
        for kind in delivery.REPORT_KINDS:
            with self.svc._tx() as db:
                report = delivery.report(self.svc, db, self.users['auditor'], {'kind': kind, 'course_id': self.cid})
            self.assertTrue(report['rows'])
            for fmt in ('json', 'csv', 'xlsx', 'pdf'):
                content, mime = export(report, fmt)
                self.assertTrue(content)
                if fmt == 'json':
                    self.assertEqual(len(report['rows']), len(json.loads(content)['rows']))
                elif fmt == 'csv':
                    self.assertEqual(len(report['rows'])+1, len(list(csv.reader(io.StringIO(content.decode('utf-8-sig'))))))
                elif fmt == 'xlsx':
                    import openpyxl
                    book = openpyxl.load_workbook(io.BytesIO(content), data_only=True)
                    self.assertGreaterEqual(book.active.max_row, len(report['rows'])+1)
                else:
                    from pypdf import PdfReader
                    self.assertTrue(PdfReader(io.BytesIO(content)).pages)
            with self.svc._tx() as db, self.assertRaises(AppError):
                delivery.report(self.svc, db, self.users['auditor'], {'kind': kind, 'course_id': self.other_cid})

    def test_state_has_notification_choices_and_masks_auditor_addresses(self):
        self.email_job()
        with self.svc._tx(read_only=True) as db:
            operator = delivery.state(self.svc, db, self.users['operator'])['delivery']
            auditor = delivery.state(self.svc, db, self.users['auditor'])['delivery']
            reviewer = delivery.state(self.svc, db, self.users['reviewer1'])['delivery']
        self.assertEqual(1, len(operator['notifications']))
        self.assertNotIn('message', operator['notifications'][0])
        self.assertNotIn('email', auditor['contacts'][0])
        self.assertFalse(reviewer['jobs'])
        self.assertNotIn('lease_token', json.dumps(operator))

    def test_finished_attempt_and_job_content_immutable(self):
        self.erp_job()
        delivery.worker_once(self.svc, self.accepted)
        with self.assertRaises(AppError), self.svc._tx() as db:
            db.execute("UPDATE delivery_attempts SET outcome='tampered'")
        with self.assertRaises(AppError), self.svc._tx() as db:
            db.execute("UPDATE delivery_jobs SET send_key='tampered'")

    def test_database_rejects_reopening_sent_job(self):
        job = self.erp_job()
        delivery.worker_once(self.svc, self.accepted)
        with self.assertRaises(AppError), self.svc._tx() as db:
            db.execute("UPDATE delivery_jobs SET status='queued' WHERE id=?", (job['id'],))

    def test_database_contact_update_requires_revision_increment(self):
        self.email_job()
        with self.assertRaises(AppError), self.svc._tx() as db:
            db.execute("UPDATE delivery_contacts SET email='changed@example.test'")


class TransportTests(unittest.TestCase):
    ERP_ENV = {'CERTIGRADE_DELIVERY_ENABLED': 'true', 'CERTIGRADE_ERP_URL': 'https://erp.example.test/import', 'CERTIGRADE_ERP_BEARER_TOKEN': 'DEPLOYMENT_SECRET'}
    SMTP_ENV = {'CERTIGRADE_DELIVERY_ENABLED': 'true', 'CERTIGRADE_SMTP_HOST': 'mail.example.test', 'CERTIGRADE_SMTP_USER': 'mailer', 'CERTIGRADE_SMTP_PASSWORD': 'SMTP_SECRET', 'CERTIGRADE_SMTP_FROM': 'certigrade@example.test'}

    def test_erp_configuration_rejects_insecure_and_userinfo_urls(self):
        for endpoint in ('http://erp.example.test', 'https://u:p@erp.example.test', 'https://erp.example.test?a=b', 'https://erp.example.test/#frag', 'https://erp.example.test:0', 'https://erp.example.test:999999', 'https://erp.example.test/\n'):
            with self.subTest(endpoint=endpoint), patch.dict(os.environ, {**self.ERP_ENV, 'CERTIGRADE_ERP_URL': endpoint}, clear=True), self.assertRaises(AppError):
                delivery.ConfiguredTransport('erp')

    def fake_connection(self, raw, status=200, mime='application/json'):
        connection = MagicMock()
        response = connection.getresponse.return_value
        response.status = status
        response.getheader.return_value = mime
        response.read1.side_effect = [raw, b'']
        return connection

    def test_https_verifies_tls_and_sends_stable_key(self):
        payload = {'channel': 'erp', 'idempotency_key': 'job-1', 'content_sha256': 'hash'}
        response = {**DeliveryTests.accepted(payload)}
        connection = self.fake_connection(json.dumps(response).encode())
        with patch.dict(os.environ, self.ERP_ENV, clear=True), patch('certigrade.delivery.http.client.HTTPSConnection', return_value=connection) as constructor:
            result = delivery.ConfiguredTransport('erp')(payload)
        self.assertEqual(response, result)
        context = constructor.call_args.kwargs['context']
        self.assertEqual(ssl.CERT_REQUIRED, context.verify_mode)
        self.assertTrue(context.check_hostname)
        self.assertEqual('job-1', connection.request.call_args.kwargs['headers']['Idempotency-Key'])
        self.assertTrue(connection.close.called)

    def test_https_redirect_is_not_followed(self):
        connection = self.fake_connection(b'', status=302)
        with patch.dict(os.environ, self.ERP_ENV, clear=True), patch('certigrade.delivery.http.client.HTTPSConnection', return_value=connection) as constructor, self.assertRaises(AppError):
            delivery.ConfiguredTransport('erp')({'channel': 'erp', 'idempotency_key': 'x'})
        self.assertEqual(1, constructor.call_count)
        self.assertTrue(connection.close.called)

    def test_receipt_duplicate_keys_and_nonfinite_numbers_rejected(self):
        for raw in (b'{"accepted":false,"accepted":true}', b'{"accepted":NaN}', b'{"accepted":true,"unexpected":1e10000}'):
            connection = self.fake_connection(raw)
            with patch.dict(os.environ, self.ERP_ENV, clear=True), patch('certigrade.delivery.http.client.HTTPSConnection', return_value=connection), self.assertRaises(ValueError):
                delivery.ConfiguredTransport('erp')({'channel': 'erp', 'idempotency_key': 'x'})

    def test_receipt_and_request_caps(self):
        connection = self.fake_connection(b'x' * (delivery.MAX_RECEIPT+1))
        with patch.dict(os.environ, self.ERP_ENV, clear=True), patch('certigrade.delivery.http.client.HTTPSConnection', return_value=connection), self.assertRaises(AppError):
            delivery.ConfiguredTransport('erp')({'channel': 'erp', 'idempotency_key': 'x'})
        with patch.dict(os.environ, self.ERP_ENV, clear=True), patch('certigrade.delivery.http.client.HTTPSConnection') as constructor, self.assertRaises(AppError):
            delivery.ConfiguredTransport('erp')({'channel': 'erp', 'content': 'x' * delivery.MAX_REQUEST})
        constructor.assert_not_called()

    def test_smtp_ssl_auth_and_fixed_content(self):
        smtp = MagicMock()
        smtp.send_message.return_value = {}
        payload = {'channel': 'email', 'idempotency_key': 'certigrade-fixture', 'content_sha256': 'hash', 'to': 'candidate@example.test', 'body': 'ATTACKER_CONTENT'}
        with patch.dict(os.environ, self.SMTP_ENV, clear=True), patch('certigrade.delivery.smtplib.SMTP_SSL', return_value=smtp) as constructor:
            result = delivery.ConfiguredTransport('email')(payload)
        self.assertTrue(result['accepted'])
        context = constructor.call_args.kwargs['context']
        self.assertEqual(ssl.CERT_REQUIRED, context.verify_mode)
        self.assertTrue(context.check_hostname)
        smtp.login.assert_called_once_with('mailer', 'SMTP_SECRET')
        message = smtp.send_message.call_args.args[0]
        self.assertNotIn('ATTACKER_CONTENT', message.as_string())
        self.assertIn('approved access procedure', message.get_content())
        self.assertTrue(smtp.close.called)

    def test_starttls_is_required_before_login(self):
        smtp = MagicMock()
        smtp.send_message.return_value = {}
        payload = {'channel': 'email', 'idempotency_key': 'certigrade-fixture', 'content_sha256': 'hash', 'to': 'candidate@example.test'}
        with patch.dict(os.environ, {**self.SMTP_ENV, 'CERTIGRADE_SMTP_MODE': 'starttls'}, clear=True), patch('certigrade.delivery.smtplib.SMTP', return_value=smtp):
            delivery.ConfiguredTransport('email')(payload)
        calls = [call[0] for call in smtp.mock_calls]
        self.assertLess(calls.index('starttls'), calls.index('login'))
        self.assertLess(calls.index('login'), calls.index('send_message'))

    def test_starttls_failure_never_authenticates(self):
        smtp = MagicMock()
        smtp.starttls.side_effect = ssl.SSLError('fixture failure')
        with patch.dict(os.environ, {**self.SMTP_ENV, 'CERTIGRADE_SMTP_MODE': 'starttls'}, clear=True), patch('certigrade.delivery.smtplib.SMTP', return_value=smtp), self.assertRaises(ssl.SSLError):
            delivery.ConfiguredTransport('email')({'channel': 'email', 'to': 'candidate@example.test', 'idempotency_key': 'fixture'})
        smtp.login.assert_not_called()
        smtp.send_message.assert_not_called()


if __name__ == '__main__':
    unittest.main()
