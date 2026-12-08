import base64
import json
import os
from pathlib import Path
import sqlite3
import tempfile
import unittest
from unittest.mock import patch
from certigrade.security import totp
from certigrade.service import Service,AppError
from test_service import PACKAGE,PASSWORD


class SecurityPaginationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp=tempfile.TemporaryDirectory();cls.base=Path(cls.temp.name)/'base.db'
        svc=Service(cls.base);svc.initialize();cls.admin=svc.bootstrap_admin('admin',PASSWORD)
        cls.cid=svc.dispatch('course_create',cls.admin,{'code':'CORE','title':'Core'})['id'];cls.users={}
        for role in ('owner','moderator','operator','analyst'):
            uid=svc.dispatch('user_create',cls.admin,{'username':role,'role':role,'password':PASSWORD})['id']
            cls.users[role]={'id':uid,'username':role,'role':role}
            svc.dispatch('member_add',cls.admin,{'course_id':cls.cid,'user_id':uid})
        cls.pid=svc.dispatch('package_save',cls.users['owner'],{**PACKAGE,'course_id':cls.cid})['id']
        svc.dispatch('package_approve',cls.users['moderator'],{'package_id':cls.pid})
    @classmethod
    def tearDownClass(cls):cls.temp.cleanup()
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.path=Path(self.tmp.name)/'test.db'
        with sqlite3.connect(self.base) as a,sqlite3.connect(self.path) as b:a.backup(b)
        self.svc=Service(self.path);self.env=patch.dict(os.environ,{'CERTIGRADE_MFA_KEY':base64.urlsafe_b64encode(b'X'*32).decode()});self.env.start()
    def tearDown(self):self.env.stop();self.tmp.cleanup()
    def action(self,name,**data):return self.svc.dispatch(name,self.users['operator'],data)
    def enroll(self):return self.action('mfa_enroll',password=PASSWORD)['secret']

    def test_rfc6238_published_vectors(self):
        keys=[b'12345678901234567890',b'12345678901234567890123456789012',b'1234567890123456789012345678901234567890123456789012345678901234']
        vectors=[(59,['94287082','46119246','90693936']),(1111111109,['07081804','68084774','25091201']),(1111111111,['14050471','67062674','99943326']),(1234567890,['89005924','91819424','93441116']),(2000000000,['69279037','90698825','38618901']),(20000000000,['65353130','77737706','47863826'])]
        for timestamp,expected in vectors:
            for algorithm,key,value in zip(('sha1','sha256','sha512'),keys,expected):self.assertEqual(totp(base64.b32encode(key).decode(),timestamp,8,algorithm),value)

    def test_seed_encrypted_and_replay_rejected(self):
        token=self.svc.login('operator',PASSWORD)['token']
        with patch('certigrade.security.time.time',return_value=600):
            secret=self.enroll();self.action('mfa_enable',code=totp(secret,600))
            with self.assertRaises(AppError):self.svc.authenticate(token)
            with self.assertRaises(AppError):self.svc.login('operator',PASSWORD,totp(secret,600))
        with patch('certigrade.security.time.time',return_value=630):
            self.svc.login('operator',PASSWORD,totp(secret,630))
            with self.assertRaises(AppError):self.svc.login('operator',PASSWORD,totp(secret,630))
        with self.svc.connect() as db:self.assertNotIn(secret,'\n'.join(db.iterdump()))
        state=self.action('state');self.assertTrue(state['security']['mfa_enabled']);self.assertNotIn(secret,json.dumps(state))

    def test_expired_enrollment_and_wrong_master_key(self):
        with patch('certigrade.security.time.time',return_value=600):secret=self.enroll()
        with patch('certigrade.security.time.time',return_value=1201):
            with self.assertRaises(AppError):self.action('mfa_enable',code=totp(secret,1200))
        with patch('certigrade.security.time.time',return_value=610),patch.dict(os.environ,{'CERTIGRADE_MFA_KEY':base64.urlsafe_b64encode(b'Y'*32).decode()}):
            with self.assertRaises(AppError) as err:self.action('mfa_enable',code=totp(secret,600))
            self.assertEqual(err.exception.status,503)

    def test_failed_enable_attempts_persist_and_lock(self):
        self.enroll()
        for _ in range(5):
            with self.assertRaises(AppError):self.action('mfa_enable',code='bad')
        with self.assertRaises(AppError) as err:self.action('mfa_enable',code='000000')
        self.assertEqual(err.exception.status,429)
        with self.svc.connect() as db:self.assertEqual(db.execute('SELECT failures FROM mfa_credentials').fetchone()[0],5)

    def test_bad_enrollment_password_throttles(self):
        for _ in range(5):
            with self.assertRaises(AppError):self.action('mfa_enroll',password='bad')
        with self.assertRaises(AppError) as err:self.enroll()
        self.assertEqual(err.exception.status,429)

    def test_disable_requires_password_and_new_code(self):
        with patch('certigrade.security.time.time',return_value=600):secret=self.enroll();self.action('mfa_enable',code=totp(secret,600))
        with patch('certigrade.security.time.time',return_value=630):
            with self.assertRaises(AppError):self.action('mfa_disable',password='bad',code=totp(secret,630))
            self.action('mfa_disable',password=PASSWORD,code=totp(secret,630))
        self.assertFalse(self.action('state')['security']['mfa_enabled']);self.svc.login('operator',PASSWORD)

    def test_pagination_and_reports_have_independent_scopes(self):
        for i in range(7):self.action('submit',package_id=self.pid,candidate_code=f'C{i:03d}',answer='Answer',idempotency_key=f'page{i}')
        pages=[self.action('state',page=i,page_size=3) for i in (1,2,3)]
        self.assertEqual(len({r['id'] for p in pages for r in p['responses']}),7)
        self.assertEqual(pages[0]['pagination'],{'page':1,'page_size':3,'total':7,'pages':3,'summary':{'submitted':7}})
        report=self.svc.dispatch('report',self.users['analyst'],{'kind':'provisional','course_id':self.cid})
        self.assertEqual(len(report['rows']),7)
        search=self.action('state',candidate='C002');self.assertEqual(search['pagination']['total'],1)
        exact=self.action('state',response_id=search['responses'][0]['id']);self.assertEqual(exact['responses'][0]['candidate_code'],'C002')

    def test_invalid_page_filters_and_cross_course(self):
        cid=self.svc.dispatch('course_create',self.admin,{'code':'OTHER','title':'Other'})['id']
        for data in ({'page':0},{'page':True},{'page_size':201},{'page':1.5},{'status':[]},{'status':'bad'},{'candidate':[]},{'extra':'x'},{'course_id':cid}):
            with self.assertRaises(AppError):self.action('state',**data)

    def test_schema_files_cannot_end_upgrade_transaction(self):
        for sql in ('END;\n','-- comment\nCOMMIT;\n','ROLLBACK;\n','BEGIN;\n'):
            with self.assertRaises(AppError):list(Service._schema_statements(sql))
        trigger="CREATE TRIGGER x BEFORE UPDATE ON users BEGIN SELECT RAISE(ABORT,'stop'); END;\n"
        self.assertEqual(list(Service._schema_statements(trigger)),[trigger])

    def test_missing_key_enrollment_fails_without_seed(self):
        with patch.dict(os.environ,{'CERTIGRADE_MFA_KEY':''}):
            with self.assertRaises(AppError) as err:self.enroll()
            self.assertEqual(err.exception.status,503)
        with self.svc.connect() as db:self.assertEqual(db.execute('SELECT COUNT(*) FROM mfa_credentials').fetchone()[0],0)

    def test_admin_and_unassigned_user_get_same_filter_validation(self):
        empty_id=self.svc.dispatch('user_create',self.admin,{'username':'unassigned','role':'reviewer','password':PASSWORD})['id']
        empty={'id':empty_id,'username':'unassigned','role':'reviewer'}
        invalid=({'page':0},{'page':True},{'page_size':201},{'page':1.5},{'status':[]},{'status':'bad'},{'candidate':[]},{'extra':'x'},{'course_id':[]},{'response_id':False})
        for actor in (self.admin,empty):
            for data in invalid:
                with self.subTest(actor=actor['role'],data=data):
                    with self.assertRaises(AppError) as err:self.svc.dispatch('state',actor,data)
                    self.assertEqual(400,err.exception.status)
            page=self.svc.dispatch('state',actor,{'page':2,'page_size':3})['pagination']
            self.assertEqual({'page':2,'page_size':3,'total':0,'pages':1,'summary':{}},page)
        with self.assertRaises(AppError) as err:self.svc.dispatch('state',empty,{'course_id':self.cid})
        self.assertEqual(403,err.exception.status)

    def test_schema_comment_prefix_cannot_hide_transaction_or_incomplete_sql(self):
        for sql in ('/* explanation */ COMMIT;\n','/* one */ -- two\n /* three */ END;\n','-- heading\nCREATE TABLE incomplete(', '/* heading */ CREATE TABLE incomplete('):
            with self.subTest(sql=sql):
                with self.assertRaises(AppError):list(Service._schema_statements(sql))
        self.assertEqual([],list(Service._schema_statements('/* comment only */\n-- done')))

    def test_wrong_master_key_login_fails_without_consuming_replay_step(self):
        with patch('certigrade.security.time.time',return_value=600):secret=self.enroll();self.action('mfa_enable',code=totp(secret,600))
        with patch('certigrade.security.time.time',return_value=630):
            with patch.dict(os.environ,{'CERTIGRADE_MFA_KEY':base64.urlsafe_b64encode(b'Y'*32).decode()}):
                with self.assertRaises(AppError) as err:self.svc.login('operator',PASSWORD,totp(secret,630))
                self.assertEqual(503,err.exception.status)
            self.assertTrue(self.svc.login('operator',PASSWORD,totp(secret,630))['token'])

    def test_disabled_account_cannot_use_valid_mfa_code(self):
        with patch('certigrade.security.time.time',return_value=600):secret=self.enroll();self.action('mfa_enable',code=totp(secret,600))
        self.svc.dispatch('user_update',self.admin,{'user_id':self.users['operator']['id'],'active':False})
        with patch('certigrade.security.time.time',return_value=630):
            with self.assertRaises(AppError) as err:self.svc.login('operator',PASSWORD,totp(secret,630))
            self.assertEqual(401,err.exception.status)
        with self.svc.connect() as db:self.assertEqual(db.execute('SELECT last_step FROM mfa_credentials').fetchone()[0],20)

    def test_login_mfa_failures_throttle_and_recover_after_lock_expiry(self):
        with patch('certigrade.security.time.time',return_value=600):secret=self.enroll();self.action('mfa_enable',code=totp(secret,600))
        with patch('certigrade.security.time.time',return_value=630):
            for _ in range(5):
                with self.assertRaises(AppError) as err:self.svc.login('operator',PASSWORD,'wrong')
                self.assertEqual(401,err.exception.status)
            with self.assertRaises(AppError) as err:self.svc.login('operator',PASSWORD,totp(secret,630))
            self.assertEqual(429,err.exception.status)
        with patch('certigrade.security.time.time',return_value=1531):
            self.assertTrue(self.svc.login('operator',PASSWORD,totp(secret,1531))['token'])
