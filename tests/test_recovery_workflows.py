"""Negative and recovery flows added during the completeness re-audit."""
import io
import json
import sqlite3
import unittest
from unittest.mock import patch

import test_service as fixtures
from certigrade.service import AppError
from certigrade.__main__ import main, check_database


class RecoveryWorkflowTests(unittest.TestCase):
    setUpClass = classmethod(fixtures.ServiceWorkflowTests.setUpClass.__func__)
    tearDownClass = classmethod(fixtures.ServiceWorkflowTests.tearDownClass.__func__)
    setUp = fixtures.ServiceWorkflowTests.setUp
    tearDown = fixtures.ServiceWorkflowTests.tearDown
    action = fixtures.ServiceWorkflowTests.action
    submit = fixtures.ServiceWorkflowTests.submit
    review = fixtures.ServiceWorkflowTests.review
    decision = fixtures.ServiceWorkflowTests.decision
    released = fixtures.ServiceWorkflowTests.released

    def draft(self, version='rejected-draft'):
        return self.action('package_save','owner',**dict(fixtures.PACKAGE,course_id=self.cid,version_label=version))['id']

    def test_rejection_retains_immutable_version_reason_and_all_report_formats(self):
        from certigrade.reports import export
        pid=self.draft();reason='Essential criterion is absent from this draft.'
        self.action('package_reject','moderator1',package_id=pid,reason=reason)
        package=next(p for p in self.action('state','owner')['packages'] if p['id']==pid)
        self.assertEqual((package['status'],package['approval_outcome'],package['approval_reason']),('archived','rejected',reason))
        with self.assertRaises(AppError):self.action('package_approve','moderator2',package_id=pid)
        with self.assertRaises(AppError):self.submit(package_id=pid)
        with self.svc.connect() as db:
            for sql in ('DELETE FROM package_review_events WHERE package_id=?','UPDATE package_review_events SET reason=\'overwritten\' WHERE package_id=?'):
                with self.assertRaises(sqlite3.IntegrityError):db.execute(sql,(pid,))
        report=self.action('report','owner',kind='package',course_id=self.cid)
        row=next(r for r in report['rows'] if r['package_id']==pid)
        self.assertEqual(row['approval_reason'],reason)
        for fmt in ('csv','json','xlsx','pdf'):self.assertTrue(export(report,fmt)[0])
        new=self.draft('corrected-version');self.action('package_approve','moderator2',package_id=new)
        self.assertNotEqual(pid,new)

    def test_rejection_authorization_empty_reason_and_stale_outcome(self):
        pid=self.draft()
        for who,reason in (('owner','Invalid actor'),('outside','Wrong course'),('moderator1','')):
            with self.assertRaises(AppError):self.action('package_reject',who,package_id=pid,reason=reason)
        self.action('package_approve','moderator1',package_id=pid)
        with self.assertRaises(AppError):self.action('package_reject','moderator2',package_id=pid,reason='Already approved')

    def test_release_appeal_and_rerelease_create_candidate_notifications_without_marks(self):
        rid=self.released();self.action('appeal',response_id=rid,reason='Recheck the rubric')
        self.review(rid);self.review(rid,'reviewer2');self.decision(rid,'moderator2','resolve_appeal',mark=9)
        self.action('release','release',response_id=rid)
        with self.svc.connect() as db:
            notes=db.execute("SELECT kind,message FROM integration_notifications WHERE audience='candidate' AND entity_id=? ORDER BY id",(rid,)).fetchall()
        self.assertEqual([n['kind'] for n in notes],['result_released','assessment_withheld','result_released'])
        self.assertTrue(all('9' not in n['message'] and '8' not in n['message'] for n in notes))

    def reset(self, username, password, repeat=None):
        with patch('sys.argv',['certigrade','--db',str(self.path),'password-reset','--username',username,'--reason','Verified recovery drill']),patch('certigrade.__main__.getpass.getpass',side_effect=[password,repeat if repeat is not None else password]),patch('sys.stdout',new=io.StringIO()),patch('sys.stderr',new=io.StringIO()):
            main()

    def test_offline_password_recovery_revokes_sessions_unlocks_and_audits(self):
        login=self.svc.login('admin',fixtures.PASSWORD)
        with self.svc.connect() as db:
            from certigrade.service import _sha
            db.execute('INSERT INTO login_limits VALUES(?,5,9999999999)',(_sha('admin'),))
        secret='New test-only password 2026!';self.reset('admin',secret)
        with self.assertRaises(AppError):self.svc.authenticate(login['token'])
        self.assertEqual(self.svc.login('admin',secret)['user']['role'],'admin')
        report=self.action('report','admin',kind='audit')
        events=[r for r in report['rows'] if r['action']=='password_offline_recovery']
        self.assertEqual(len(events),1);self.assertNotIn(secret,json.dumps(events))
        self.assertTrue(check_database(self.path)['schema_objects']['verified'])

    def test_bad_recovery_confirmation_is_atomic(self):
        before=self.svc.login('admin',fixtures.PASSWORD)
        for password,repeat in (('short','short'),('Long enough password!','Different password!')):
            with self.assertRaises(SystemExit):self.reset('admin',password,repeat)
        self.assertEqual(self.svc.authenticate(before['token'])['username'],'admin')
        self.assertEqual(self.svc.login('admin',fixtures.PASSWORD)['user']['role'],'admin')

    def test_password_recovery_preserves_mfa_and_disabled_state(self):
        uid=self.users['reviewer1']['id']
        with self.svc.connect() as db:
            db.execute('UPDATE users SET active=0 WHERE id=?',(uid,))
            db.execute("INSERT INTO mfa_credentials(user_id,secret_ciphertext,enabled,expires_at,created_at) VALUES(?,'retained-ciphertext',1,0,'test')",(uid,))
        self.reset('reviewer1','New test-only password 2026!')
        with self.svc.connect() as db:
            self.assertEqual(db.execute('SELECT active FROM users WHERE id=?',(uid,)).fetchone()[0],0)
            self.assertEqual(db.execute('SELECT secret_ciphertext FROM mfa_credentials WHERE user_id=?',(uid,)).fetchone()[0],'retained-ciphertext')
        with self.assertRaises(AppError):self.svc.login('reviewer1','New test-only password 2026!')

    def test_empty_delivery_worker_does_not_send_or_require_credentials(self):
        out=io.StringIO()
        with patch('sys.argv',['certigrade','--db',str(self.path),'delivery-worker','--once']),patch('sys.stdout',new=out),patch('certigrade.delivery.ConfiguredTransport') as transport:
            main()
        transport.assert_not_called();self.assertEqual(json.loads(out.getvalue()),{'processed':False})


if __name__=='__main__':unittest.main()
