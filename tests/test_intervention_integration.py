"""Persisted paired stress-audit tests; synthetic fixtures are not accuracy evidence."""
import copy
import json
import os
import sqlite3
import time
import unittest
from unittest.mock import patch
from certigrade import research
from certigrade.service import AppError
from tests import test_service as fixtures
from tools.verify_extensions import read_back


class InterventionIntegrationTests(unittest.TestCase):
    setUpClass=classmethod(fixtures.ServiceWorkflowTests.setUpClass.__func__)
    tearDownClass=classmethod(fixtures.ServiceWorkflowTests.tearDownClass.__func__)
    setUp=fixtures.ServiceWorkflowTests.setUp
    tearDown=fixtures.ServiceWorkflowTests.tearDown

    def act(self,name,who='owner',**data):
        return self.svc.dispatch(name,self.users[who],data)

    def rows(self):
        return [{'student_id':f'SYNTHETIC_AUDIT{i}','question_id':'Q1','course_id':'COURSE','exam_id':f'AUDIT{i}',
                 'answer':f'Unique audit token{i} describes construct{i} isolation memory mechanism{i}.',
                 'max_mark':10,'human1':7,'human2':8,'adjudicated':7.5,'critical_errors':{'B7':0},
                 'split':('train','development','calibration','test')[i//2]} for i in range(8)]

    def dataset(self,rows=None,approve=True):
        item=self.act('research_dataset_save',course_id=self.cid,title='Paired synthetic stress fixture',
                      source_reference='Explicitly artificial answers',ethics_reference='No participants',rows=rows or self.rows())
        if approve:self.act('research_dataset_approve','moderator2',dataset_id=item['id'],reason='Independent fixture approval')
        return item

    def config(self,**changes):
        return {'experiment_kind':'paired_intervention','mode':'synthetic','methods':['B7'],'seed':42,
                'policy':{'pass_percent':40,'grade_thresholds':[40,60,80],'tolerance':1},
                'package_ids':{'Q1':self.pid},'intervention_audit':{},**changes}

    def queue(self,dataset=None,key='paired-stress-fixture',**changes):
        item=dataset or self.dataset()
        return self.act('research_run_queue',dataset_id=item['id'],config=self.config(**changes),idempotency_key=key)

    def finish(self,**changes):
        job=self.queue(**changes);outcome=research.worker_once(self.svc)
        self.assertEqual(outcome['status'],'done',outcome)
        return job,self.act('research_run_detail','analyst',run_id=job['id'])['attempts'][0]['body']

    def test_actual_queue_executes_heldout_pairs_and_never_writes_marks(self):
        with self.svc.connect() as db:before={t:db.execute('SELECT COUNT(*) FROM '+t).fetchone()[0] for t in ('responses','results','reviews','decisions')}
        job,body=self.finish()
        self.assertEqual(body['manifest']['kind'],'paired_intervention_audit')
        self.assertEqual(body['manifest']['research_run_id'],job['id'])
        self.assertTrue(body['artifacts']['split_audit']['valid'])
        self.assertTrue(body['artifacts']['intervention_pairs'])
        self.assertEqual({p['split'] for p in body['predictions']},{'test'})
        self.assertEqual({p['student_id'] for p in body['predictions']},{'SYNTHETIC_AUDIT6','SYNTHETIC_AUDIT7'})
        with self.svc.connect() as db:after={t:db.execute('SELECT COUNT(*) FROM '+t).fetchone()[0] for t in before}
        self.assertEqual(before,after)
        self.assertFalse(research.worker_once(self.svc)['worked'])

    def test_configuration_is_explicit_and_rejects_ignored_options(self):
        invalid=[{'experiment_kind':'unknown'}, {'experiment_kind':[]}, {'experiment_kind':'baseline_comparison'},
                 {'mode':'lexical'}, {'methods':['B0']}, {'methods':['B7','B0']},
                 {'ablations':[{'name':'wrong','method':'B7'}]}, {'calibration':{}}, {'bootstrap':100},
                 {'method_options':{}}, {'intervention_audit':{'unknown':1}}, {'intervention_audit':{'max_cases':True}}]
        for change in invalid:
            with self.subTest(change=change),self.assertRaises(AppError):research.configuration(self.config(**change))
        omitted=self.config();omitted.pop('experiment_kind')
        with self.assertRaises(AppError):research.configuration(omitted)

    def test_approved_dataset_and_exact_package_map_are_required(self):
        dataset=self.dataset(approve=False)
        with self.assertRaises(AppError):self.queue(dataset)
        self.act('research_dataset_approve','moderator2',dataset_id=dataset['id'],reason='Independent approval')
        for packages in ({},{'Q2':self.pid},{'Q1':self.pid,'Q2':self.pid},{'Q1':999999}):
            with self.subTest(packages=packages),self.assertRaises(AppError):self.queue(dataset,package_ids=packages)
        self.act('package_archive',package_id=self.pid,reason='Package archived for fixture')
        with self.assertRaises(AppError):self.queue(dataset)

    def test_foreign_course_package_is_refused(self):
        with self.svc._tx() as db:
            db.execute('INSERT INTO course_members(course_id,user_id) VALUES(?,?)',(self.other_cid,self.users['owner']['id']))
            db.execute('INSERT INTO course_members(course_id,user_id) VALUES(?,?)',(self.other_cid,self.users['moderator1']['id']))
        package=self.act('package_save',**fixtures.PACKAGE,course_id=self.other_cid)
        self.act('package_approve','moderator1',package_id=package['id'])
        with self.assertRaises(AppError):self.queue(package_ids={'Q1':package['id']})

    def test_queue_permissions_and_course_scope(self):
        dataset=self.dataset()
        for who in ('reviewer1','operator','release','moderator2','auditor','admin','outside'):
            with self.subTest(who=who),self.assertRaises(AppError):self.act('research_run_queue',who,dataset_id=dataset['id'],config=self.config(),idempotency_key='denied-'+who)
        for kind in ('intervention_pairs','intervention_summary'):
            with self.subTest(kind=kind),self.assertRaises(AppError):self.act('report','analyst',kind=kind,course_id=self.other_cid)

    def test_idempotent_retries_reject_changed_intervention(self):
        dataset=self.dataset();first=self.queue(dataset);duplicate=self.queue(dataset)
        self.assertEqual(first['id'],duplicate['id']);self.assertTrue(duplicate['duplicate'])
        with self.assertRaises(AppError):self.queue(dataset,intervention_audit={'interventions':['none']})
        with self.svc.connect() as db:self.assertEqual(db.execute('SELECT COUNT(*) FROM research_runs').fetchone()[0],1)

    def test_local_provider_pin_required_and_fixture_interventions_refused(self):
        dataset=self.dataset()
        with patch.dict(os.environ,{'CERTIGRADE_OLLAMA_MODEL':'','CERTIGRADE_OLLAMA_EXPECTED_DIGEST':''}):
            with self.assertRaises(AppError):self.queue(dataset,mode='local')
        with patch.dict(os.environ,{'CERTIGRADE_OLLAMA_MODEL':'SYNTHETIC-CONTRACT-ONLY','CERTIGRADE_OLLAMA_EXPECTED_DIGEST':'a'*64}):
            for item in ('fixture_view_disagreement','fixture_verifier_unknown'):
                with self.subTest(item=item),self.assertRaises(AppError):self.queue(dataset,mode='local',intervention_audit={'interventions':[item]})
            job=self.queue(dataset,mode='local')
        frozen=self.act('research_run_detail',run_id=job['id'])['run']['config']
        self.assertEqual(frozen['_provider_config']['expected_digest'],'a'*64)

    def test_non_synthetic_rows_cannot_use_fixture_provider(self):
        rows=self.rows();rows[0]['student_id']='PSEUDONYM_REAL'
        with self.assertRaises(AppError):self.queue(self.dataset(rows))

    def test_frozen_split_leakage_fails_without_result(self):
        rows=self.rows();rows[-1]['student_id']=rows[0]['student_id']
        job=self.queue(self.dataset(rows));result=research.worker_once(self.svc)
        self.assertEqual(result['status'],'failed')
        attempt=self.act('research_run_detail',run_id=job['id'])['attempts'][0]
        self.assertIsNone(attempt['body']);self.assertNotIn(rows[-1]['answer'],attempt['error'])

    def test_mixed_split_assignments_fail_before_audit_execution(self):
        rows=self.rows();rows[0].pop('split')
        self.queue(self.dataset(rows))
        with patch('experiments.interventions_v142.run_intervention_audit') as core:
            self.assertEqual(research.worker_once(self.svc)['status'],'failed');core.assert_not_called()

    def test_missing_splits_are_frozen_and_audited_before_core(self):
        rows=self.rows()
        for row in rows:row.pop('split')
        self.queue(self.dataset(rows))
        from experiments.interventions_v142 import run_intervention_audit
        observed=[]
        def inspect(rows,config):
            observed.extend(copy.deepcopy(rows));return run_intervention_audit(rows,config)
        with patch('experiments.interventions_v142.run_intervention_audit',side_effect=inspect):
            self.assertEqual(research.worker_once(self.svc)['status'],'done')
        self.assertEqual({r['split'] for r in observed},{'train','development','calibration','test'})

    def test_archive_after_queue_fails_without_model_execution(self):
        self.queue();self.act('package_archive',package_id=self.pid,reason='Archived after queue')
        with patch('experiments.interventions_v142.run_intervention_audit') as core:
            self.assertEqual(research.worker_once(self.svc)['status'],'failed');core.assert_not_called()


    def test_archive_during_execution_discards_uncommitted_result(self):
        job=self.queue()
        def archive(rows,config,packages):
            result=research._execute(rows,config,packages)
            self.act('package_archive',package_id=self.pid,reason='Archive before audit result commits')
            return result
        outcome=research.worker_once(self.svc,runner=archive)
        self.assertEqual(outcome['status'],'failed')
        attempt=self.act('research_run_detail','analyst',run_id=job['id'])['attempts'][0]
        self.assertIsNone(attempt['body'])
        self.assertIn('approval revoked',attempt['error'])

    def test_auditor_receives_aggregate_only_and_can_export_summary(self):
        job,_=self.finish();result=self.act('research_run_detail','auditor',run_id=job['id'])
        self.assertEqual(set(result['attempts'][0]['body']),{'metrics','manifest'})
        self.assertNotIn('SYNTHETIC_AUDIT6',json.dumps(result))
        with self.assertRaises(AppError):self.act('report','auditor',kind='intervention_pairs')
        self.assertTrue(self.act('report','auditor',kind='intervention_summary')['rows'])

    def test_populated_pair_and_summary_exports_independently_read_back(self):
        self.finish()
        for kind in ('intervention_pairs','intervention_summary'):
            report=self.act('report','analyst',kind=kind,course_id=self.cid)
            self.assertTrue(report['rows']);self.assertNotIn('answer',report['columns'])
            for fmt in ('json','csv','xlsx','pdf'):
                with self.subTest(kind=kind,fmt=fmt):self.assertEqual(read_back(report,fmt)['read_back'],'passed')

    def test_pair_report_and_result_history_cannot_cross_course(self):
        job,_=self.finish()
        with self.assertRaises(AppError):self.act('research_run_detail','outside',run_id=job['id'])
        for kind in ('intervention_pairs','intervention_summary'):
            with self.subTest(kind=kind),self.assertRaises(AppError):self.act('report','analyst',kind=kind,course_id=self.other_cid)
        with self.svc._tx() as db:
            with self.assertRaises(sqlite3.IntegrityError):db.execute('DELETE FROM research_run_attempts WHERE run_id=?',(job['id'],))

    def test_late_completion_is_fenced_and_authority_revocation_discards_body(self):
        job=self.queue()
        def late(rows,config,packages):
            with self.svc._tx() as db:db.execute('UPDATE research_runs SET lease_until=? WHERE id=?',(time.time()-1,job['id']))
            return {'manifest':{'kind':'paired_intervention_audit'},'metrics':{},'predictions':[],'artifacts':{}}
        self.assertTrue(research.worker_once(self.svc,runner=late)['stale'])
        self.assertEqual(self.act('research_run_detail',run_id=job['id'])['attempts'],[])
        self.act('research_run_recover',run_id=job['id'],reason='Recover expired synthetic worker')
        def revoked(rows,config,packages):
            with self.svc._tx() as db:db.execute('DELETE FROM course_members WHERE user_id=? AND course_id=?',(self.users['owner']['id'],self.cid))
            return {'manifest':{'kind':'paired_intervention_audit'},'metrics':{},'predictions':[],'artifacts':{}}
        self.assertEqual(research.worker_once(self.svc,runner=revoked)['status'],'failed')
        result=self.act('research_run_detail','analyst',run_id=job['id'])
        self.assertIsNone(result['attempts'][-1]['body'])

    def test_report_menu_exposes_allowed_new_kinds(self):
        for who in ('owner','moderator2','analyst','auditor'):
            kinds=self.act('state',who)['report_kinds']
            self.assertIn('intervention_summary',kinds)
            self.assertEqual('intervention_pairs' in kinds,who!='auditor')
