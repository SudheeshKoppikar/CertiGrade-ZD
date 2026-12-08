"""Numerical, authorization and fail-closed calibration governance tests.

The provider below is deliberately a synthetic test double, never a live-model
acceptance result. It exercises stored provenance and operational workflows.
"""
import copy
import hashlib
import json
import sqlite3
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from certigrade import governance as g
from certigrade.service import AppError, Service, _json
from tests.test_service import PACKAGE, PASSWORD


def fake_engine(package,answer):
    cfg={'fixture':'synthetic tests only'}
    value=float(answer.split(':')[1])
    return {'analytic_mark':value,'fuzzy_mark':value,'raw_dc':0.8,'route':'full_review','calibrated_probability':None,
            'criteria':[],'flags':['mandatory_two_marker_review','calibration_not_validated','live_model_not_academically_validated'],
            'manifest':{'engine_version':'TEST_ONLY','code_sha256':'1'*64,'configuration_sha256':g.digest(cfg),'configuration':cfg,
                        'system_policy_sha256':'2'*64,'output_schema_sha256':'3'*64,'dm_definition_id':'TEST',
                        'approved_content_sha256':package['approval']['content_sha256'],
                        'provider':{'mode':'live','name':'SYNTHETIC_TEST_DOUBLE','model_digest':'a'*64}}}


class GovernanceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.base=tempfile.TemporaryDirectory();cls.base_path=Path(cls.base.name)/'base.db';svc=Service(cls.base_path);svc.initialize()
        with svc.connect() as db:
            for statement in svc._schema_statements(Path(g.__file__).with_name('governance_schema.sql').read_text()):db.execute(statement)
        cls.users={'admin':svc.bootstrap_admin('admin',PASSWORD)}
        cls.cid=svc.dispatch('course_create',cls.users['admin'],{'code':'GOV','title':'Governance fixtures'})['id']
        cls.other=svc.dispatch('course_create',cls.users['admin'],{'code':'OUT','title':'Outside'})['id']
        for name,role in [('owner','owner'),('owner2','owner'),('operator','operator'),('reviewer1','reviewer'),('reviewer2','reviewer'),('moderator','moderator'),('moderator2','moderator'),('release','release'),('analyst','analyst'),('auditor','auditor'),('outside','owner')]:
            uid=svc.dispatch('user_create',cls.users['admin'],{'username':name,'password':PASSWORD,'role':role})['id'];cls.users[name]={'id':uid,'username':name,'role':role}
            svc.dispatch('member_add',cls.users['admin'],{'course_id':cls.other if name=='outside' else cls.cid,'user_id':uid})
        cls.pid=svc.dispatch('package_save',cls.users['owner'],dict(PACKAGE,course_id=cls.cid))['id'];svc.dispatch('package_approve',cls.users['moderator'],{'package_id':cls.pid})
        cls.rids=[]
        for i in range(45):
            rid=svc.dispatch('submit',cls.users['operator'],{'package_id':cls.pid,'candidate_code':f'STUDENT{i:03d}',
                'answer':f'Fixture:8.0:{i}','source_type':'typed','idempotency_key':'g'+str(i)})['id']
            svc.dispatch('enqueue',cls.users['operator'],{'response_id':rid});svc.work_one(engine=fake_engine)
            # 20 calibration examples: 18 acceptable and two large errors; all
            # raw supports tied. PAVA probability=.9, q=.1 at alpha=.2.
            mark=7 if i<18 else (3 if i<20 else 7)
            for who in ('reviewer1','reviewer2'):
                svc.dispatch('review',cls.users[who],{'response_id':rid,'mark':mark,'reason':'Synthetic faculty fixture','feedback':'Test only',
                    'criterion_marks':[{'id':'c1','mark':mark/2},{'id':'c2','mark':mark/2}]})
            svc.dispatch('adjudicate',cls.users['moderator'],{'response_id':rid,'mark':mark,'reason':'Synthetic adjudication','feedback':'Test only'})
            cls.rids.append(rid)
    @classmethod
    def tearDownClass(cls):cls.base.cleanup()
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.path=Path(self.tmp.name)/'test.db'
        with sqlite3.connect(self.base_path) as a,sqlite3.connect(self.path) as b:a.backup(b)
        self.svc=Service(self.path)
    def tearDown(self):self.tmp.cleanup()
    def act(self,name,who='owner',**data):
        with self.svc._tx() as db:return g.action(self.svc,db,self.svc._user(db,self.users[who]),name,data)
    def labels(self,indices=range(20),partition='calibration',approve=True,critical=0):
        ids=self.act('governance_reference_import','operator',entries=[{'response_id':self.rids[i],'partition':partition,'critical_errors':{'analytic_mark':critical,'fuzzy_mark':critical},'reason':'Verified double faculty labels'} for i in indices])['label_ids']
        if approve:self.act('governance_reference_approve','moderator2',label_ids=ids)
        return ids
    def asset(self,approve=True,config=None):
        ids=self.labels();cfg={**g.DEFAULT_CONFIG,'alpha':0.2};cfg.update(config or {})
        asset=self.act('governance_asset_register',package_id=self.pid,title='Pinned asset',version_label='v1',target='analytic_mark',label_ids=ids,config=cfg,reason='Reference cohort approved')
        if approve:self.act('governance_asset_approve','moderator2',asset_id=asset['id'])
        return asset
    def advise(self,asset,index=44,who='analyst'):
        return self.act('governance_assess',who,asset_id=asset['id'],response_id=self.rids[index])
    def test_isotonic_and_conformal_exact_numerics(self):
        a=self.asset();self.assertEqual(a['body']['isotonic'],[{'lo':0.8,'hi':0.8,'n':20,'p':0.9}]);self.assertEqual(a['body']['conformal'],{'n':20,'k':17,'alpha':0.2,'q':0.1,'full_support':False})
        r=self.advise(a);self.assertTrue(r['available']);self.assertEqual((r['advisory_route'],r['official_route'],r['calibrated_probability'],r['interval_low'],r['interval_high']),('QUICK_VERIFY','FULL_REVIEW',0.9,7,9));self.assertFalse(r['auto_release'])
    def test_accept_is_only_advisory(self):
        a=self.asset(config={'accept_probability':0.9,'quick_probability':0.7});r=self.advise(a);self.assertEqual(r['advisory_route'],'ACCEPT')
        with self.svc.connect() as db:self.assertEqual(db.execute('SELECT status,final_mark FROM responses WHERE id=?',(self.rids[44],)).fetchone()['status'],'adjudicated')
    def test_wide_interval_retains_full_review(self):
        a=self.asset(config={'alpha':0.01});self.assertTrue(a['body']['conformal']['full_support']);self.assertEqual(self.advise(a)['advisory_route'],'FULL_REVIEW')
    def test_calibration_student_reuse_fails_closed(self):
        a=self.asset();r=self.advise(a,0);self.assertFalse(r['available']);self.assertIn('Calibration students',r['reason'])
    def test_draft_suspended_missing_assets_fail_closed(self):
        a=self.asset(approve=False);self.assertFalse(self.advise(a)['available']);self.act('governance_asset_approve','moderator2',asset_id=a['id']);self.act('governance_asset_status',asset_id=a['id'],status='suspended',reason='Investigation');self.assertFalse(self.advise(a)['available']);self.assertFalse(self.advise({'id':999})['available'])
    def test_independent_approval_even_after_role_change(self):
        a=self.asset(approve=False)
        with self.svc.connect() as db:db.execute("UPDATE users SET role='moderator' WHERE id=?",(self.users['owner']['id'],))
        with self.assertRaises(AppError):self.act('governance_asset_approve',asset_id=a['id'])
    def test_permissions_and_cross_course(self):
        a=self.asset()
        for who in ('reviewer1','moderator','admin','outside'):
            with self.subTest(who=who),self.assertRaises(AppError):self.advise(a,who=who)
        with self.assertRaises(AppError):self.act('governance_reference_import','owner',entries=[])
    def test_demo_results_cannot_be_registered(self):
        original=fake_engine
        def demo(p,a):
            r=original(p,a);r['manifest']['provider']['mode']='demo';return r
        # Make a separate ungraded response, preserving immutable history.
        rid=self.svc.dispatch('submit',self.users['operator'],{'package_id':self.pid,'candidate_code':'DEMO','answer':'Fixture:8.0:DEMO','source_type':'typed','idempotency_key':'demo'})['id']
        self.svc.dispatch('enqueue',self.users['operator'],{'response_id':rid});self.svc.work_one(engine=demo)
        for who in ('reviewer1','reviewer2'):self.svc.dispatch('review',self.users[who],{'response_id':rid,'mark':8,'reason':'Test','criterion_marks':[{'id':'c1','mark':4},{'id':'c2','mark':4}]})
        self.svc.dispatch('adjudicate',self.users['moderator'],{'response_id':rid,'mark':8,'reason':'Test','feedback':'Test only'})
        with self.assertRaisesRegex(AppError,'live provider'):self.act('governance_reference_import','operator',entries=[{'response_id':rid,'partition':'calibration','critical_errors':{'analytic_mark':0,'fuzzy_mark':0},'reason':'Test'}])
    def test_label_import_batch_atomicity(self):
        with self.assertRaises(AppError):self.act('governance_reference_import','operator',entries=[{'response_id':self.rids[0],'partition':'calibration','critical_errors':{'analytic_mark':0,'fuzzy_mark':0},'reason':'Valid'},{'response_id':9999,'partition':'calibration','critical_errors':{'analytic_mark':0,'fuzzy_mark':0},'reason':'Invalid'}])
        with self.svc.connect() as db:self.assertEqual(db.execute('SELECT COUNT(*) FROM governance_labels').fetchone()[0],0)
    def test_student_partition_lock_and_duplicate_label(self):
        self.labels(range(1))
        with self.assertRaises(AppError):self.labels(range(1),partition='monitoring')
        with self.assertRaises(AppError):self.labels(range(1))
    def test_unapproved_label_prevents_fit(self):
        ids=self.labels(approve=False)
        with self.assertRaises(AppError):self.act('governance_asset_register',package_id=self.pid,title='Bad',version_label='1',target='analytic_mark',label_ids=ids,config=g.DEFAULT_CONFIG,reason='Test')
    def test_sample_floor_and_config_input_validation(self):
        ids=self.labels(range(19))
        for cfg in ({**g.DEFAULT_CONFIG,'min_calibration_students':19},{**g.DEFAULT_CONFIG,'alpha':float('nan')},{**g.DEFAULT_CONFIG,'pause_on_breach':1},{**g.DEFAULT_CONFIG,'quick_probability':1},g.DEFAULT_CONFIG):
            with self.subTest(config=cfg),self.assertRaises(AppError):self.act('governance_asset_register',package_id=self.pid,title='Bad',version_label='1',target='analytic_mark',label_ids=ids,config=cfg,reason='Test')
    def test_asset_immutable_sql_guards(self):
        a=self.asset()
        with self.svc.connect() as db:
            for sql in ('UPDATE governance_assets SET body=body','DELETE FROM governance_assets','UPDATE governance_label_approvals SET approved_at=approved_at','DELETE FROM governance_labels'):
                with self.subTest(sql=sql),self.assertRaises(sqlite3.IntegrityError):db.execute(sql)
    def test_asset_tampering_detected_and_full_review(self):
        a=self.asset()
        with self.svc.connect() as db:db.execute('DROP TRIGGER governance_assets_no_update');db.execute("UPDATE governance_assets SET body=json_set(body,'$.isotonic[0].p',1) WHERE id=?",(a['id'],))
        r=self.advise(a);self.assertFalse(r['available']);self.assertIn('integrity',r['reason'])
    def test_reference_tampering_detected(self):
        a=self.asset()
        with self.svc.connect() as db:db.execute('DROP TRIGGER governance_labels_no_update');db.execute("UPDATE governance_labels SET snapshot=json_set(snapshot,'$.critical_error',1) WHERE id=1")
        r=self.advise(a);self.assertFalse(r['available']);self.assertIn('integrity',r['reason'])
    def test_changed_binding_fails_closed(self):
        a=self.asset()
        with self.svc.connect() as db:db.execute('DROP TRIGGER results_no_update');db.execute("UPDATE results SET result_json=json_set(result_json,'$.manifest.provider.model_digest',?) WHERE response_id=?",('b'*64,self.rids[44]))
        self.assertFalse(self.advise(a)['available'])
    def test_critical_safety_flags_fail_closed(self):
        a=self.asset()
        for flag in ('suspected_critical_error_no_automatic_cap','source_or_answer_contradiction','unknown_new_flag'):
            with self.svc.connect() as db:
                db.execute('DROP TRIGGER IF EXISTS results_no_update');db.execute("UPDATE results SET result_json=json_set(result_json,'$.flags',json(?)) WHERE response_id=?",(json.dumps([flag]),self.rids[44]))
            self.assertFalse(self.advise(a)['available'])
    def test_diagram_fails_closed(self):
        a=self.asset()
        with patch('certigrade.ingestion.requires_human_review',return_value=True):self.assertFalse(self.advise(a)['available'])
    def test_stale_calibration_after_appeal_fails_closed(self):
        a=self.asset();rid=self.rids[0];self.svc.dispatch('release',self.users['release'],{'response_id':rid});self.svc.dispatch('appeal',self.users['operator'],{'response_id':rid,'reason':'New evidence'})
        self.assertFalse(self.advise(a)['available'])
    def test_monitoring_denominators_and_valid_window(self):
        a=self.asset();ids=self.labels(range(20,40),'monitoring');r=self.act('governance_monitor',asset_id=a['id'],label_ids=ids)
        self.assertEqual((r['status'],r['error_numerator'],r['error_denominator'],r['error_rate'],r['coverage_numerator'],r['coverage_denominator'],r['coverage']),('valid',0,20,0,20,20,1));self.assertFalse(r['threshold_breached'])
        with self.assertRaises(AppError):self.act('governance_monitor',asset_id=a['id'],label_ids=ids)
    def test_small_window_invalid_no_pause_then_grows(self):
        a=self.asset(config={'pause_on_breach':True});ids=self.labels(range(20,30),'monitoring',critical=1);r=self.act('governance_monitor',asset_id=a['id'],label_ids=ids)
        self.assertEqual(r['status'],'invalid');self.assertIsNone(r['error_rate']);self.assertIsNone(r['coverage']);self.assertFalse(r['asset_suspended']);self.assertFalse(r['course_paused'])
        ids+=self.labels(range(30,40),'monitoring',critical=1);r=self.act('governance_monitor',asset_id=a['id'],label_ids=ids);self.assertTrue(r['course_paused']);self.assertTrue(r['asset_suspended']);self.assertEqual(r['error_rate'],1)
    def test_pending_monitoring_labels_are_counted_and_block_rate(self):
        a=self.asset();ids=self.labels(range(20,40),'monitoring',approve=False);r=self.act('governance_monitor',asset_id=a['id'],label_ids=ids)
        self.assertEqual((r['registered_rows'],r['eligible_rows'],r['status']),(20,0,'invalid'));self.assertIsNone(r['error_rate']);self.assertEqual(len(r['issues']),20)
    def test_monitoring_cherry_pick_rejected(self):
        a=self.asset();ids=self.labels(range(20,41),'monitoring')
        with self.assertRaisesRegex(AppError,'every currently registered'):self.act('governance_monitor',asset_id=a['id'],label_ids=ids[:20])
    def test_breach_without_pause_suspends_only_asset(self):
        a=self.asset();ids=self.labels(range(20,40),'monitoring',critical=1);r=self.act('governance_monitor',asset_id=a['id'],label_ids=ids)
        self.assertTrue(r['threshold_breached']);self.assertTrue(r['asset_suspended']);self.assertFalse(r['course_paused']);self.assertFalse(self.advise(a)['available'])
    def test_quick_check_assignment_confirmation_and_no_release(self):
        a=self.asset();qid=self.act('governance_quick_assign','moderator2',asset_id=a['id'],response_id=self.rids[44],assigned_to=self.users['owner']['id'],reason='Review advice')['id']
        with self.assertRaises(AppError):self.act('governance_quick_check','owner2',assignment_id=qid,outcome='confirm',reason='Checked',evidence='Rubric c1')
        result=self.act('governance_quick_check',assignment_id=qid,outcome='confirm',reason='Owner verified citation',evidence='Criterion c1 and authorised source paragraph 2')
        self.assertEqual(result['official_route'],'FULL_REVIEW');self.assertFalse(result['auto_release'])
        with self.assertRaises(AppError):self.act('governance_quick_check',assignment_id=qid,outcome='escalate',reason='Again',evidence='Again')
    def test_quick_check_suspension_blocks_old_assignment(self):
        a=self.asset();qid=self.act('governance_quick_assign','moderator2',asset_id=a['id'],response_id=self.rids[44],assigned_to=self.users['owner']['id'],reason='Review advice')['id']
        self.act('governance_asset_status',asset_id=a['id'],status='suspended',reason='Manual investigation')
        with self.assertRaises(AppError):self.act('governance_quick_check',assignment_id=qid,outcome='confirm',reason='Checked',evidence='Evidence')
    def test_all_four_reports_and_role_scope(self):
        a=self.asset();ids=self.labels(range(20,40),'monitoring');self.act('governance_monitor',asset_id=a['id'],label_ids=ids)
        self.act('governance_quick_assign','moderator2',asset_id=a['id'],response_id=self.rids[44],assigned_to=self.users['owner']['id'],reason='Review advice')
        for kind in g.REPORT_KINDS:
            with self.svc._tx() as db:
                result=g.report(self.svc,db,self.svc._user(db,self.users['analyst']),{'kind':kind,'course_id':self.cid})
                self.assertTrue(result['rows']);self.assertTrue(result['columns']);self.assertFalse(result['metadata']['auto_release'])
                with self.assertRaises(AppError):g.report(self.svc,db,self.svc._user(db,self.users['outside']),{'kind':kind,'course_id':self.cid})
    def test_matching_calibration_answer_hash_fails_closed_without_label_import(self):
        a=self.asset();rid=self.svc.dispatch('submit',self.users['operator'],{'package_id':self.pid,'candidate_code':'NEW_CANDIDATE','answer':'Fixture:8.0:0','source_type':'typed','idempotency_key':'duplicate-content'})['id']
        self.svc.dispatch('enqueue',self.users['operator'],{'response_id':rid});self.svc.work_one(engine=fake_engine)
        r=self.act('governance_assess','analyst',asset_id=a['id'],response_id=rid)
        self.assertFalse(r['available']);self.assertIn('answer content',r['reason'])
    def test_appealed_monitoring_label_cannot_disappear_from_denominator(self):
        a=self.asset();ids=self.labels(range(20,41),'monitoring');rid=self.rids[40]
        self.svc.dispatch('release',self.users['release'],{'response_id':rid});self.svc.dispatch('appeal',self.users['operator'],{'response_id':rid,'reason':'New evidence'})
        with self.assertRaises(AppError):self.act('governance_monitor',asset_id=a['id'],label_ids=ids[:20])
        r=self.act('governance_monitor',asset_id=a['id'],label_ids=ids)
        self.assertEqual((r['status'],r['registered_rows'],r['eligible_rows']),('invalid',21,20));self.assertIsNone(r['coverage']);self.assertEqual(len(r['issues']),1)
    def test_quickcheck_and_label_prior_reason_blinded_on_appeal(self):
        a=self.asset();qid=self.act('governance_quick_assign','moderator2',asset_id=a['id'],response_id=self.rids[44],assigned_to=self.users['owner']['id'],reason='Prior machine details')['id']
        self.act('governance_quick_check',assignment_id=qid,outcome='escalate',reason='Prior score',evidence='Prior evidence')
        rid=self.rids[44];self.svc.dispatch('release',self.users['release'],{'response_id':rid});self.svc.dispatch('appeal',self.users['operator'],{'response_id':rid,'reason':'New evidence'})
        with self.svc.connect() as db:
            state=g.state(self.svc,db,self.users['moderator2'])['governance'];row=state['quickchecks'][0]
            for key in ('assessment','outcome','check_reason','reason','evidence'):self.assertIsNone(row.get(key))
    def test_active_asset_current_availability_shows_stale_reference(self):
        a=self.asset();rid=self.rids[0];self.svc.dispatch('release',self.users['release'],{'response_id':rid});self.svc.dispatch('appeal',self.users['operator'],{'response_id':rid,'reason':'New evidence'})
        with self.svc.connect() as db:
            state=g.state(self.svc,db,self.users['moderator2'])['governance'];self.assertEqual(state['assets'][0]['status'],'active');self.assertFalse(state['assets'][0]['available'])
            row=next(l for l in state['labels'] if l['response_id']==rid)
            for key in ('reference_mark','critical_error_analytic','critical_error_fuzzy','reason'):self.assertIsNone(row[key])
    def test_all_course_report_audit_keeps_course_scope_and_metadata(self):
        self.asset()
        with self.svc._tx() as db:
            r=g.report(self.svc,db,self.svc._user(db,self.users['auditor']),{'kind':'governance_assets'})
            self.assertEqual(r['metadata']['course_ids'],[self.cid]);self.assertEqual(r['metadata']['row_count'],1)
            audit=db.execute("SELECT course_id FROM audit WHERE action='report_requested' ORDER BY seq DESC LIMIT 1").fetchone();self.assertEqual(audit['course_id'],self.cid)
    def test_target_specific_critical_errors_are_not_silently_shared(self):
        ids=self.act('governance_reference_import','operator',entries=[{'response_id':self.rids[i],'partition':'calibration','critical_errors':{'analytic_mark':0,'fuzzy_mark':1},'reason':'Different target failures'} for i in range(20)])['label_ids']
        self.act('governance_reference_approve','moderator2',label_ids=ids)
        values={}
        for target in ('analytic_mark','fuzzy_mark'):
            values[target]=self.act('governance_asset_register',package_id=self.pid,title=target,version_label='1',target=target,label_ids=ids,config={**g.DEFAULT_CONFIG,'alpha':0.2},reason='Separate target validation')['body']['isotonic'][0]['p']
        self.assertEqual(values,{'analytic_mark':0.9,'fuzzy_mark':0.0})
    def test_ambiguous_scalar_critical_label_rejected(self):
        entry={'response_id':self.rids[0],'partition':'calibration','critical_error':0,'reason':'No target scope'}
        with self.assertRaisesRegex(AppError,'critical_errors'):self.act('governance_reference_import','operator',entries=[entry])
        entry['critical_error_scope']='both_targets';self.assertEqual(len(self.act('governance_reference_import','operator',entries=[entry])['label_ids']),1)
    def test_reference_correction_is_versioned_and_suspends_old_asset_availability(self):
        a=self.asset();old=a['body']['label_ids'][0]
        new=self.act('governance_reference_import','operator',entries=[{'response_id':self.rids[0],'partition':'calibration','critical_errors':{'analytic_mark':1,'fuzzy_mark':0},'reason':'Correct target annotation','replaces_label_id':old}])['label_ids'][0]
        self.assertFalse(self.advise(a)['available'])
        with self.assertRaises(AppError):self.act('governance_reference_approve','moderator2',label_ids=[old])
        self.act('governance_reference_approve','moderator2',label_ids=[new])
        with self.svc.connect() as db:
            rows=db.execute('SELECT id,revision,replaces_label_id FROM governance_labels WHERE response_id=? ORDER BY revision',(self.rids[0],)).fetchall()
            self.assertEqual([(r['revision'],r['replaces_label_id']) for r in rows],[(1,None),(2,old)])
        ids=[new]+a['body']['label_ids'][1:]
        b=self.act('governance_asset_register',package_id=self.pid,title='Corrected',version_label='2',target='analytic_mark',label_ids=ids,config={**g.DEFAULT_CONFIG,'alpha':0.2},reason='Refit after corrected target annotation')
        self.assertEqual(b['body']['isotonic'][0]['p'],0.85)
    def test_reference_correction_requires_latest_id_and_same_partition(self):
        old=self.labels(range(1))[0]
        base={'response_id':self.rids[0],'partition':'calibration','critical_errors':{'analytic_mark':1,'fuzzy_mark':0},'reason':'Correction','replaces_label_id':old}
        newer=self.act('governance_reference_import','operator',entries=[base])['label_ids'][0]
        with self.assertRaises(AppError):self.act('governance_reference_import','operator',entries=[base])
        with self.assertRaises(AppError):self.act('governance_reference_import','operator',entries=[{**base,'replaces_label_id':newer,'partition':'monitoring'}])
    def test_historical_monitoring_rate_retained_but_corrected_reference_flagged(self):
        a=self.asset();ids=self.labels(range(20,40),'monitoring');self.act('governance_monitor',asset_id=a['id'],label_ids=ids)
        self.act('governance_reference_import','operator',entries=[{'response_id':self.rids[20],'partition':'monitoring','critical_errors':{'analytic_mark':1,'fuzzy_mark':0},'reason':'Later correction','replaces_label_id':ids[0]}])
        with self.svc.connect() as db:
            row=g.state(self.svc,db,self.users['analyst'])['governance']['windows'][0]
            self.assertEqual((row['status'],row['error_rate']),('valid',0));self.assertFalse(row['references_current']);self.assertEqual(len(row['current_reference_issues']),1)
    def test_state_omits_governance_from_blind_reviewer(self):
        self.asset()
        with self.svc.connect() as db:self.assertEqual(g.state(self.svc,db,self.users['reviewer1'])['governance']['labels'],[])


if __name__=='__main__':unittest.main()
