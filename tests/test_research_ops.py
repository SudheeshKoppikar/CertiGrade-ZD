"""Research queue/security tests with injected runners, not model-accuracy tests."""
import copy
import json
import os
from pathlib import Path
import sqlite3
import tempfile
import time
import unittest
from unittest.mock import patch
from certigrade import research as r
from certigrade.service import AppError
from certigrade.reports import export
from tests import test_service as fixtures


class ResearchOperationsTests(unittest.TestCase):
    setUpClass=classmethod(fixtures.ServiceWorkflowTests.setUpClass.__func__)
    tearDownClass=classmethod(fixtures.ServiceWorkflowTests.tearDownClass.__func__)
    setUp=fixtures.ServiceWorkflowTests.setUp
    tearDown=fixtures.ServiceWorkflowTests.tearDown

    def act(self,name,who='owner',**data):
        with self.svc._tx() as db:return r.action(self.svc,db,self.svc._user(db,self.users[who]),name,data)

    def rows(self):
        return [{'student_id':f'SYNTHETIC_P{i}','question_id':'Q1','course_id':'COURSE','exam_id':f'EX{i}',
                 'answer':f'Unique pseudonymous answer token{i} describes construct{i}.','max_mark':10,
                 'human1':7,'human2':8,'adjudicated':7.5,'critical_errors':{'B0':0}} for i in range(8)]

    def dataset(self,approve=True,who='owner'):
        d=self.act('research_dataset_save',who,course_id=self.cid,title='Synthetic research fixture',
                   source_reference='Declared synthetic rows only',ethics_reference='No real participants',rows=self.rows())
        if approve:self.act('research_dataset_approve','moderator2',dataset_id=d['id'],reason='Independent synthetic data review')
        return d

    def queue(self,d=None,key='research',**config):
        d=d or self.dataset()
        return self.act('research_run_queue',dataset_id=d['id'],config={'mode':'lexical','methods':['B0'],'policy':{'pass_percent':40,'grade_thresholds':[40,60,80],'tolerance':1},**config},idempotency_key=key)

    @staticmethod
    def runner(rows,config,packages):
        return {'manifest':{'data_origin':'synthetic_test_fixture'},'metrics':{'B0':{'mae':.25,'n':len(rows)}},
                'predictions':[{'student_id':row['student_id'],'question_id':row['question_id'],'method':'B0','predicted':7.5,
                                'answer':row['answer'],'rationale':'PRIVATE_RATIONALE','unknown_private':{'answer':'PRIVATE_NESTED_TEXT'}} for row in rows],
                'artifacts':{'private_training_data':'PRIVATE_ARTIFACT'}}

    def test_dataset_scope_and_authorization(self):
        for who in ('operator','reviewer1','release','auditor','admin','outside'):
            with self.subTest(who=who),self.assertRaises(AppError):self.act('research_dataset_save',who,course_id=self.cid,title='Denied',source_reference='Synthetic',ethics_reference='None',rows=self.rows())
        with self.assertRaises(AppError):self.act('research_dataset_save',course_id=self.other_cid,title='Outside',source_reference='Synthetic',ethics_reference='None',rows=self.rows())

    def test_dataset_approval_and_pi_detection(self):
        d=self.dataset(False)
        with self.assertRaises(AppError):self.queue(d)
        with self.assertRaises(AppError):self.act('research_dataset_approve','owner',dataset_id=d['id'],reason='Self approval denied')
        self.act('research_dataset_approve','moderator2',dataset_id=d['id'],reason='Independent review')
        with self.assertRaises(AppError):self.act('research_dataset_approve','moderator2',dataset_id=d['id'],reason='Duplicate approval denied')
        rows=self.rows();rows[0]['answer']='Contact person@example.org about this answer.'
        with self.assertRaises(AppError):self.act('research_dataset_save',course_id=self.cid,title='PII',source_reference='Synthetic',ethics_reference='None',rows=rows)

    def test_dataset_hash_and_annotation_validation(self):
        for change in ({'answer_hash':'0'*64},{'human1':11},{'max_mark':float('nan')}):
            rows=self.rows();rows[0].update(change)
            with self.subTest(change=change),self.assertRaises(AppError):self.act('research_dataset_save',course_id=self.cid,title='Invalid',source_reference='Synthetic',ethics_reference='None',rows=rows)

    def test_dataset_detail_is_authorized_course_scoped_and_paginated(self):
        rows=[dict(self.rows()[i%8],student_id=f'PAGE{i}',answer=f'Synthetic pagination construct token{i}') for i in range(55)]
        d=self.act('research_dataset_save',course_id=self.cid,title='Pagination fixture',source_reference='Synthetic',ethics_reference='No participants',rows=rows)
        first=self.act('research_dataset_detail','analyst',dataset_id=d['id'])
        second=self.act('research_dataset_detail','moderator2',dataset_id=d['id'],page=2)
        self.assertEqual((len(first['rows']),len(second['rows']),first['pages'],first['row_count']),(50,5,2,55))
        self.assertFalse(set(x['student_id'] for x in first['rows'])&set(x['student_id'] for x in second['rows']))
        for who in ('auditor','operator','reviewer1','release','outside'):
            with self.subTest(who=who),self.assertRaises(AppError):self.act('research_dataset_detail',who,dataset_id=d['id'])
        for page in (0,True,'two'):
            with self.subTest(page=page),self.assertRaises(AppError):self.act('research_dataset_detail',dataset_id=d['id'],page=page)

    def test_queue_idempotency_and_parameter_mismatch(self):
        d=self.dataset();first=self.queue(d);second=self.queue(d)
        self.assertEqual(first['id'],second['id']);self.assertTrue(second['duplicate'])
        with self.assertRaises(AppError):self.queue(d,seed=17)

    def test_configuration_rejects_malformed_method_types(self):
        for methods in ([['B0']],[{'B0':True}],[1],['B0','B0']):
            with self.subTest(methods=methods),self.assertRaises(AppError):r.configuration({'methods':methods})

    def test_mode_and_lexical_ablation_contracts_reject_before_queue(self):
        for config in ({'mode':[]},{'mode':{}},{'ablations':[{'name':'hidden_model','method':'B2','options':{}}]}):
            with self.subTest(config=config),self.assertRaises(AppError):self.queue(**config)

    def test_b1_configuration_bounds_and_request_paths_are_refused(self):
        invalid=[{'encoder':'learned','epochs':9},{'encoder':'learned','dimension':129},
                 {'encoder':'learned','learning_rate':True},{'encoder':'local_transformer','asset_id':'../model'},
                 {'encoder':'local_transformer','asset_id':'safe','directory':'/tmp/untrusted'},
                 {'encoder':'local_transformer','asset_id':'safe','_binding':{}},
                 {'encoder':'local_transformer','asset_id':'safe','epochs':6},
                 {'encoder':'local_transformer','asset_id':'safe','batch_size':17},
                 {'encoder':'local_transformer','asset_id':'safe','max_tokens':513},
                 {'encoder':'local_transformer','asset_id':'safe','max_steps':1001},
                 {'encoder':'local_transformer','asset_id':'safe','learning_rate':.01}]
        d=self.dataset()
        for options in invalid:
            with self.subTest(options=options),self.assertRaises(AppError):self.queue(d,mode='local',methods=['B1'],method_options={'B1':options})
        for extra in ({'_encoder_bindings':{}},{'_provider_config':{}},{'method_options':{'B0':{}}}):
            with self.subTest(extra=extra),self.assertRaises(AppError):self.queue(d,**extra)

    def test_local_b1_learned_runs_without_ollama_configuration(self):
        with patch.dict(os.environ,{'CERTIGRADE_OLLAMA_MODEL':'','CERTIGRADE_OLLAMA_EXPECTED_DIGEST':''}):
            job=self.queue(mode='local',methods=['B1'],method_options={'B1':{'encoder':'learned','epochs':10,'dimension':4}},bootstrap=100)
            result=r.worker_once(self.svc)
        self.assertEqual(result['status'],'done',result)
        detail=self.act('research_run_detail',run_id=job['id'])
        self.assertNotIn('_provider_config',detail['run']['config'])
        self.assertTrue(all(x['method']=='B1' and x['predicted'] is not None for x in detail['attempts'][0]['body']['predictions']))

    def encoder_registry(self,directory):
        from experiments.pretrained_v14 import encoder_directory_digest
        root=Path(directory);asset=root/'asset';asset.mkdir()
        (asset/'config.json').write_text('{}');(asset/'tokenizer.json').write_text('{}')
        (asset/'model.safetensors').write_bytes(b'QUEUE-ONLY SYNTHETIC BYTES: never loaded as model weights')
        registry=root/'registry.json';registry.write_text(json.dumps({'test_encoder':{'directory':str(asset),'sha256':encoder_directory_digest(asset)}}))
        return asset,registry

    def test_pretrained_binding_frozen_before_worker_and_environment_change(self):
        from experiments.pretrained_v14 import verify_binding
        with tempfile.TemporaryDirectory() as directory:
            asset,registry=self.encoder_registry(directory)
            env={'CERTIGRADE_RESEARCH_ENCODER_REGISTRY':str(registry),'CERTIGRADE_RESEARCH_ENCODER_ARTIFACTS':str(Path(directory)/'artifacts')}
            with patch.dict(os.environ,env):
                job=self.queue(mode='local',methods=['B1'],method_options={'B1':{'encoder':'local_transformer','asset_id':'test_encoder'}})
                original=self.act('research_run_detail',run_id=job['id'])['run']['config']['_encoder_bindings']['test_encoder']
                registry.write_text('{}')
                def check_binding(rows,config,packages):
                    self.assertEqual(config['_encoder_bindings']['test_encoder'],original)
                    self.assertEqual(verify_binding(original,'test_encoder')['directory'],str(asset))
                    return self.runner(rows,config,packages)
                self.assertEqual(r.worker_once(self.svc,runner=check_binding)['status'],'done')
                # New queueing now observes the changed server allowlist.
                with self.assertRaises(AppError):self.queue(key='changed-registry',mode='local',methods=['B1'],method_options={'B1':{'encoder':'local_transformer','asset_id':'test_encoder'}})

    def test_pretrained_changed_bytes_and_missing_registry_fail_closed(self):
        from experiments.pretrained_v14 import verify_binding
        d=self.dataset()
        with patch.dict(os.environ,{'CERTIGRADE_RESEARCH_ENCODER_REGISTRY':'','CERTIGRADE_RESEARCH_ENCODER_ARTIFACTS':''}):
            with self.assertRaises(AppError):self.queue(d,mode='local',methods=['B1'],method_options={'B1':{'encoder':'local_transformer','asset_id':'test_encoder'}})
        with tempfile.TemporaryDirectory() as directory:
            asset,registry=self.encoder_registry(directory)
            with patch.dict(os.environ,{'CERTIGRADE_RESEARCH_ENCODER_REGISTRY':str(registry),'CERTIGRADE_RESEARCH_ENCODER_ARTIFACTS':str(Path(directory)/'artifacts')}):
                self.queue(d,mode='local',methods=['B1'],method_options={'B1':{'encoder':'local_transformer','asset_id':'test_encoder'}})
                (asset/'model.safetensors').write_bytes(b'Changed after queue')
                def verify(rows,config,packages):
                    verify_binding(config['_encoder_bindings']['test_encoder'],'test_encoder')
                    return self.runner(rows,config,packages)
                self.assertEqual(r.worker_once(self.svc,runner=verify)['status'],'failed')

    def test_execute_forwards_internal_bindings_and_public_b1_options(self):
        cfg=r.configuration({'mode':'local','methods':['B1'],'method_options':{'B1':{'epochs':10}},'policy':{'pass_percent':40,'grade_thresholds':[40,60,80],'tolerance':1}})
        cfg['_encoder_bindings']={'test_encoder':{'frozen':'synthetic contract sentinel'}}
        with patch('experiments.workflow.run_workflow',return_value={'manifest':{},'predictions':[],'metrics':{}}) as workflow:
            r._execute(self.rows(),cfg,{})
        forwarded=workflow.call_args.args[1]
        self.assertEqual(forwarded['_encoder_bindings'],cfg['_encoder_bindings']);self.assertEqual(forwarded['method_options'],cfg['method_options'])

    def test_local_llm_provider_configuration_is_server_pinned(self):
        d=self.dataset()
        with patch.dict(os.environ,{'CERTIGRADE_OLLAMA_MODEL':'','CERTIGRADE_OLLAMA_EXPECTED_DIGEST':''}):
            with self.assertRaises(AppError):self.queue(d,mode='local',methods=['B2'])
        with patch.dict(os.environ,{'CERTIGRADE_OLLAMA_MODEL':'synthetic-pin:test','CERTIGRADE_OLLAMA_EXPECTED_DIGEST':'a'*64,'CERTIGRADE_OLLAMA_URL':'http://127.0.0.1:11434'}):
            job=self.queue(d,mode='local',methods=['B2'])
        with patch.dict(os.environ,{'CERTIGRADE_OLLAMA_MODEL':'changed-after-queue','CERTIGRADE_OLLAMA_EXPECTED_DIGEST':'b'*64}):
            def inspect(rows,config,packages):
                self.assertEqual(config['_provider_config']['model'],'synthetic-pin:test');self.assertEqual(config['_provider_config']['expected_digest'],'a'*64)
                return self.runner(rows,config,packages)
            self.assertEqual(r.worker_once(self.svc,runner=inspect)['status'],'done')

    def test_configured_packages_must_be_authorized_and_approved(self):
        d=self.dataset()
        with self.assertRaises(AppError):self.queue(d,package_ids={'Q1':999999})
        self.svc.dispatch('package_archive',self.users['owner'],{'package_id':self.pid,'reason':'Archive synthetic package'})
        with self.assertRaises(AppError):self.queue(d,package_ids={'Q1':self.pid})

    def test_worker_stores_bound_manifest_and_no_official_changes(self):
        job=self.queue();out=r.worker_once(self.svc,runner=self.runner)
        self.assertEqual(out['status'],'done')
        detail=self.act('research_run_detail','analyst',run_id=job['id']);body=detail['attempts'][0]['body']
        self.assertEqual(body['manifest']['research_run_id'],job['id']);self.assertIn('dataset_sha256',body['manifest']);self.assertIn('config_sha256',body['manifest'])
        self.assertNotIn('lease_token',detail['run'])
        with self.svc.connect() as db:self.assertEqual(db.execute('SELECT COUNT(*) FROM responses').fetchone()[0],0)
        self.assertFalse(r.worker_once(self.svc,runner=self.runner)['worked'])

    def test_runner_failure_redacts_exception_secrets(self):
        job=self.queue()
        def failed(*args):raise RuntimeError('DO_NOT_STORE_PRIVATE_SECRET')
        out=r.worker_once(self.svc,runner=failed);self.assertEqual(out['status'],'failed')
        detail=self.act('research_run_detail',run_id=job['id'])
        self.assertNotIn('DO_NOT_STORE',json.dumps(detail));self.assertIsNone(detail['attempts'][0]['body'])

    def test_revoked_authority_during_execution_discards_results(self):
        job=self.queue()
        def revoke(*args):
            self.svc.dispatch('user_update',self.users['admin'],{'user_id':self.users['owner']['id'],'active':False})
            return self.runner(*args)
        out=r.worker_once(self.svc,runner=revoke);self.assertEqual(out['status'],'failed')
        detail=self.act('research_run_detail','auditor',run_id=job['id']);self.assertIsNone(detail['attempts'][0]['body'])

    def test_only_queued_run_can_cancel_and_mutation_roles(self):
        job=self.queue()
        with self.assertRaises(AppError):self.act('research_run_cancel','auditor',run_id=job['id'],reason='Not authorized')
        self.act('research_run_cancel',run_id=job['id'],reason='Cancelled before execution')
        self.assertFalse(r.worker_once(self.svc,runner=self.runner)['worked'])
        with self.assertRaises(AppError):self.act('research_run_cancel',run_id=job['id'],reason='Already cancelled')

    def test_expired_lease_recovery_fences_old_completion(self):
        job=self.queue()
        def recover(*args):
            with self.svc._tx() as db:db.execute('UPDATE research_runs SET lease_until=? WHERE id=?',(time.time()-1,job['id']))
            self.act('research_run_recover',run_id=job['id'],reason='Expired lease recovery fixture')
            return self.runner(*args)
        stale=r.worker_once(self.svc,runner=recover);self.assertTrue(stale['stale'])
        done=r.worker_once(self.svc,runner=self.runner);self.assertEqual(done['status'],'done')
        detail=self.act('research_run_detail',run_id=job['id']);self.assertEqual([x['outcome'] for x in detail['attempts']],['recovered','done'])
        self.assertEqual(detail['run']['attempt'],2)

    def test_expired_unrecovered_lease_cannot_publish_result(self):
        job=self.queue()
        def expire(*args):
            with self.svc._tx() as db:db.execute('UPDATE research_runs SET lease_until=? WHERE id=?',(time.time()-1,job['id']))
            return self.runner(*args)
        out=r.worker_once(self.svc,runner=expire)
        detail=self.act('research_run_detail',run_id=job['id'])
        self.assertNotEqual(detail['run']['status'],'done')
        self.assertFalse(any(a['outcome']=='done' for a in detail['attempts']))

    def test_heartbeat_cannot_revive_expired_lease(self):
        job=self.queue()
        def expire_and_heartbeat(*args):
            with self.svc._tx() as db:
                token=db.execute('SELECT lease_token FROM research_runs WHERE id=?',(job['id'],)).fetchone()[0]
            self.assertTrue(r._renew_lease(self.svc,job['id'],token))
            self.assertFalse(r._renew_lease(self.svc,job['id'],'stale-token'))
            with self.svc._tx() as db:db.execute('UPDATE research_runs SET lease_until=? WHERE id=?',(time.time()-1,job['id']))
            self.assertFalse(r._renew_lease(self.svc,job['id'],token))
            return self.runner(*args)
        self.assertTrue(r.worker_once(self.svc,runner=expire_and_heartbeat)['stale'])
        self.assertFalse(self.act('research_run_detail',run_id=job['id'])['attempts'])

    def test_cannot_recover_live_or_nonrunning_lease(self):
        job=self.queue()
        with self.assertRaises(AppError):self.act('research_run_recover',run_id=job['id'],reason='Not running')
        def attempt(*args):
            with self.assertRaises(AppError):self.act('research_run_recover',run_id=job['id'],reason='Lease still live')
            return self.runner(*args)
        self.assertEqual(r.worker_once(self.svc,runner=attempt)['status'],'done')

    def test_auditor_detail_and_prediction_exports_redact_raw_answers(self):
        job=self.queue();r.worker_once(self.svc,runner=self.runner)
        auditor=self.act('research_run_detail','auditor',run_id=job['id'])
        self.assertEqual(set(auditor['attempts'][0]['body']),{'manifest','metrics'})
        self.assertNotIn('PRIVATE_',json.dumps(auditor))
        with self.svc._tx() as db:
            with self.assertRaises(AppError):r.report(self.svc,db,self.users['auditor'],{'kind':'research_predictions'})
            report=r.report(self.svc,db,self.users['analyst'],{'kind':'research_predictions'})
            self.assertEqual(len(report['rows']),8);self.assertNotIn('PRIVATE_',json.dumps(report));self.assertNotIn('answer',report['columns'])

    def test_prediction_exports_normalize_mixed_method_fields_and_retain_ablation(self):
        self.queue()
        def mixed(*args):
            body=self.runner(*args)
            body['predictions'][0].update(method='B7',fuzzy_mark=7.25,analytic_mark=7.5,ablation='fuzzy_variant',prediction_status='predicted')
            body['predictions'][1].update(ablation='lexical_variant')
            return body
        self.assertEqual(r.worker_once(self.svc,runner=mixed)['status'],'done')
        report=self.svc.dispatch('report',self.users['analyst'],{'kind':'research_predictions'})
        self.assertEqual(report['rows'][0]['ablation'],'fuzzy_variant');self.assertIsNone(report['rows'][1]['fuzzy_mark'])
        self.assertNotIn('PRIVATE_',json.dumps(report))
        for fmt in ('json','csv','xlsx','pdf'):
            with self.subTest(fmt=fmt):self.assertTrue(export(report,fmt)[0])

    def test_auditor_prediction_report_denied_even_before_first_run(self):
        with self.assertRaises(AppError):self.svc.dispatch('report',self.users['auditor'],{'kind':'research_predictions'})

    def test_reports_and_details_cannot_cross_course(self):
        job=self.queue();r.worker_once(self.svc,runner=self.runner)
        with self.assertRaises(AppError):self.act('research_run_detail','outside',run_id=job['id'])
        with self.svc._tx() as db:
            for kind in r.REPORT_KINDS:
                with self.subTest(kind=kind),self.assertRaises(AppError):r.report(self.svc,db,self.users['analyst'],{'kind':kind,'course_id':self.other_cid})
            metrics=r.report(self.svc,db,self.users['auditor'],{'kind':'research_metrics','course_id':self.cid})
            self.assertTrue(metrics['rows'])

    def test_empty_operations_denominators_are_not_fabricated(self):
        with self.svc._tx() as db:
            report=r.report(self.svc,db,self.users['auditor'],{'kind':'operations_metrics','course_id':self.cid})
            row=report['rows'][0];self.assertEqual(row['jobs'],0);self.assertIsNone(row['failure_rate']);self.assertIsNone(row['median_seconds'])

    def test_operations_support_legacy_trace_and_count_only_released_pairs(self):
        rid=self.svc.dispatch('submit',self.users['operator'],{'package_id':self.pid,'candidate_code':'OPS','answer':'Isolation uses virtual memory','idempotency_key':'ops'})['id']
        self.svc.dispatch('enqueue',self.users['operator'],{'response_id':rid});self.svc.work_one(fixtures.fixture_engine)
        for who in ('reviewer1','reviewer2'):
            self.svc.dispatch('review',self.users[who],{'response_id':rid,'mark':8,'reason':'Synthetic independent rubric decision','criterion_marks':[{'id':'c1','mark':4},{'id':'c2','mark':4}]})
        self.svc.dispatch('adjudicate',self.users['moderator1'],{'response_id':rid,'mark':8,'reason':'Synthetic adjudication','feedback':'Synthetic feedback'})
        def metrics():return self.svc.dispatch('report',self.users['analyst'],{'kind':'operations_metrics'})['rows'][0]
        before=metrics();self.assertEqual(before['successful_latest_results'],1);self.assertEqual(before['paired_released_marks'],0)
        self.assertIsNone(before['retrieval_lexical_coverage_mean'])
        self.svc.dispatch('release',self.users['release'],{'response_id':rid})
        after=metrics();self.assertEqual(after['paired_released_marks'],1);self.assertAlmostEqual(after['mean_absolute_faculty_machine_difference_fraction'],.175)

    def test_database_preserves_dataset_and_attempt_history(self):
        job=self.queue();r.worker_once(self.svc,runner=self.runner)
        with self.svc.connect() as db:
            with self.assertRaises(sqlite3.IntegrityError):db.execute('UPDATE research_datasets SET title=?',('Changed',))
            with self.assertRaises(sqlite3.IntegrityError):db.execute('DELETE FROM research_run_attempts WHERE run_id=?',(job['id'],))


if __name__=='__main__':unittest.main()
