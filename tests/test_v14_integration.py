"""v1.4 transport, frozen-version migration and production calibration contracts.

All model records are declared synthetic fixtures. WSGI transport checks are
not browser execution, live-model validation or institutional acceptance.
"""
import base64
import csv
import io
import json
from pathlib import Path
import sqlite3
import subprocess
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET
import zipfile
from unittest.mock import patch

from certigrade import assurance, curriculum, governance, research, selective, study
from certigrade.__main__ import check_database
from certigrade.service import AppError, Service
from certigrade.web import Application
from tests import test_extensions_http as http_fixture
from tests import test_extension_regressions as migration_fixture
from tests import test_governance as governance_fixture
from tests import test_research_ops as research_fixture
from tests import test_intervention_integration as intervention_fixture
from tests import test_selective as selective_fixture


class ReportReadback:
    """Read the actual container/flat export structure, not only its MIME type."""
    def assert_export(self, result, fmt, expected_rows=None):
        self.assertEqual(result['status'],200,result['body'][:200])
        self.assertIn('attachment;',result['headers']['Content-Disposition'])
        body=result['body']
        if fmt=='json':
            payload=json.loads(body);count=len(payload['rows'])
            self.assertTrue(payload['columns']);self.assertIsInstance(payload['metadata'],dict)
        elif fmt=='csv':
            rows=list(csv.reader(io.StringIO(body.decode('utf-8-sig'))));count=len(rows)-1
            self.assertTrue(rows[0]);self.assertTrue(all(len(row)==len(rows[0]) for row in rows))
        elif fmt=='xlsx':
            with zipfile.ZipFile(io.BytesIO(body)) as z:
                self.assertIsNone(z.testzip())
                sheet=ET.fromstring(z.read('xl/worksheets/sheet1.xml'))
                count=len(sheet.findall('.//{http://schemas.openxmlformats.org/spreadsheetml/2006/main}row'))-1
                self.assertIn('xl/worksheets/sheet2.xml',z.namelist())
        else:
            self.assertTrue(body.startswith(b'%PDF-'));self.assertTrue(body.rstrip().endswith(b'%%EOF'))
            count=None
        if expected_rows is not None and count is not None:self.assertEqual(count,expected_rows)


class V14HTTPTests(ReportReadback,unittest.TestCase):
    tearDown=http_fixture.ExtensionHTTPTests.tearDown
    call=http_fixture.ExtensionHTTPTests.call
    signin=http_fixture.ExtensionHTTPTests.signin
    post=http_fixture.ExtensionHTTPTests.post
    def setUp(self):
        http_fixture.ExtensionHTTPTests.setUp(self)
        uid=self.post('admin','user_create',{'username':'analyst','password':'Secure-Test-2026!','role':'analyst'})['id']
        self.post('admin','member_add',{'course_id':self.cid,'user_id':uid});self.signin('analyst','analyst')

    def test_all_new_gui_scripts_are_served_and_linked(self):
        shell=self.call('/')
        self.assertEqual(shell['status'],200)
        for name in ('curriculum','selective','study','assurance','research'):
            with self.subTest(name=name):
                path=f'/static/{name}_ui.js';self.assertIn(path.encode(),shell['body'])
                script=self.call(path);self.assertEqual(script['status'],200)
                self.assertIn('javascript',script['headers']['Content-Type']);self.assertGreater(len(script['body']),500)

    def test_new_actions_require_login_and_csrf_before_domain_validation(self):
        actions=('curriculum_upload','selective_policy_create','study_protocol_create','assurance_evidence_link','research_dataset_save')
        for action in actions:
            with self.subTest(action=action):
                self.assertEqual(self.call('/api/'+action,'POST',{})['status'],401)
                saved=self.sessions['owner'];self.sessions['owner']=(saved[0],'invalid-csrf')
                try:self.assertEqual(self.call('/api/'+action,'POST',{},actor='owner')['status'],403)
                finally:self.sessions['owner']=saved
                self.assertEqual(self.call('/api/'+action,'GET',actor='owner')['status'],405)

    def test_all_new_report_routes_support_four_export_formats(self):
        kinds=[k for m in (curriculum,selective,study,assurance,research) for k in m.REPORT_KINDS]
        self.assertEqual(len(kinds),20)
        for kind in kinds:
            for fmt in ('json','csv','xlsx','pdf'):
                with self.subTest(kind=kind,fmt=fmt):
                    self.assert_export(self.call(f'/api/report?kind={kind}&course_id={self.cid}&format={fmt}',actor='analyst'),fmt)
        for kind in ('selective_routes','research_predictions','study_assignments','curriculum_retrieval_tests'):
            with self.subTest(denied=kind):self.assertEqual(self.call(f'/api/report?kind={kind}&format=json',actor='reviewer1')['status'],403)

    def test_curriculum_upload_approval_gold_gate_and_populated_exports(self):
        content=b'Atomicity means all or nothing. Isolation hides intermediate changes.'
        sid=self.post('owner','curriculum_upload',{'course_id':self.cid,'source_key':'NOTES','title':'Synthetic notes','version_label':'v1',
            'filename':'notes.txt','content_base64':base64.b64encode(content).decode(),'rights_basis':'institution_owned',
            'rights_reference':'Synthetic test authored text','rights_confirmed':True,'access_class':'course',
            'effective_from':'2026-01-01','effective_until':'2026-12-31'})['id']
        self.post('moderator','curriculum_source_approve',{'source_id':sid,'rights_checked':True,'original_and_chunks_checked':True,'reason':'Synthetic source examined'})
        cfg={'queries':[{'id':'G1','query':'Atomicity all or nothing','relevance':{'C0001':3}}],
             'retrieval':{'mode':'bm25','top_k':5},'thresholds':{'min_recall':.8,'min_mrr':.8,'min_ndcg':.8,'min_queries':1},'judgments_complete':True}
        gid=self.post('owner','curriculum_gold_save',{'source_id':sid,'version_label':'g1','config':cfg})['id']
        self.post('moderator','curriculum_gold_approve',{'source_id':sid,'gold_id':gid,'reason':'Exact source judged'})
        run=self.post('owner','curriculum_gold_run',{'source_id':sid});self.assertTrue(run['passed'])
        self.post('owner','curriculum_source_status',{'source_id':sid,'status':'active','reason':'Synthetic gold gate passed','expected_event_id':0})
        original=self.post('owner','curriculum_download',{'source_id':sid});self.assertEqual(base64.b64decode(original['content_base64']),content)
        for kind in curriculum.REPORT_KINDS:
            for fmt in ('json','csv','xlsx','pdf'):
                with self.subTest(kind=kind,fmt=fmt):self.assert_export(self.call(f'/api/report?kind={kind}&format={fmt}',actor='analyst'),fmt,1)

    def test_research_queue_worker_detail_and_populated_exports(self):
        rows=research_fixture.ResearchOperationsTests.rows(self)
        did=self.post('owner','research_dataset_save',{'course_id':self.cid,'title':'Synthetic HTTP data','source_reference':'Fixture only','ethics_reference':'No real participants','rows':rows})['id']
        self.post('moderator','research_dataset_approve',{'dataset_id':did,'reason':'Independent synthetic fixture check'})
        payload={'dataset_id':did,'config':{'mode':'lexical','methods':['B0'],'policy':{'pass_percent':40,'grade_thresholds':[40,60,80],'tolerance':1}},'idempotency_key':'http-research'}
        job=self.post('analyst','research_run_queue',payload);self.assertEqual(self.post('analyst','research_run_queue',payload)['id'],job['id'])
        self.assertEqual(research.worker_once(self.app.service,runner=research_fixture.ResearchOperationsTests.runner)['status'],'done')
        detail=self.post('analyst','research_run_detail',{'run_id':job['id']});self.assertEqual(detail['run']['status'],'done')
        self.assertNotIn('lease_token',detail['run'])
        self.assertEqual(self.call('/api/research_dataset_detail','POST',{'dataset_id':did},actor='auditor')['status'],403)
        for kind in (k for k in research.REPORT_KINDS if k not in {'intervention_pairs','intervention_summary'}):
            canonical=self.call(f'/api/report?kind={kind}&format=json',actor='analyst')
            count=len(json.loads(canonical['body'])['rows']);self.assertGreater(count,0)
            for fmt in ('json','csv','xlsx','pdf'):
                with self.subTest(kind=kind,fmt=fmt):self.assert_export(self.call(f'/api/report?kind={kind}&format={fmt}',actor='analyst'),fmt,count)


    def test_actual_paired_intervention_queue_and_populated_http_reports(self):
        rows=intervention_fixture.InterventionIntegrationTests.rows(self)
        # This HTTP fixture's approved package has a 5-mark maximum.
        with self.app.service.connect() as db:
            package=json.loads(db.execute('SELECT data FROM packages WHERE id=?',(self.pid,)).fetchone()[0])
        for row in rows:
            row.update(max_mark=package['max_mark'],human1=.7*package['max_mark'],human2=.8*package['max_mark'],adjudicated=.75*package['max_mark'])
        did=self.post('owner','research_dataset_save',{'course_id':self.cid,'title':'Synthetic paired HTTP data','source_reference':'Fixture only','ethics_reference':'No participants','rows':rows})['id']
        self.post('moderator','research_dataset_approve',{'dataset_id':did,'reason':'Independent synthetic fixture check'})
        payload={'dataset_id':did,'config':{'experiment_kind':'paired_intervention','mode':'synthetic','methods':['B7'],
                 'policy':{'pass_percent':40,'grade_thresholds':[40,60,80],'tolerance':1},'package_ids':{'Q1':self.pid},
                 'intervention_audit':{}},'idempotency_key':'http-paired-intervention'}
        job=self.post('analyst','research_run_queue',payload)
        self.assertEqual(self.post('analyst','research_run_queue',payload)['id'],job['id'])
        self.assertEqual(research.worker_once(self.app.service)['status'],'done')
        detail=self.post('analyst','research_run_detail',{'run_id':job['id']})
        self.assertEqual(detail['attempts'][0]['body']['manifest']['kind'],'paired_intervention_audit')
        for kind in ('intervention_pairs','intervention_summary'):
            canonical=self.call(f'/api/report?kind={kind}&format=json',actor='analyst')
            count=len(json.loads(canonical['body'])['rows']);self.assertGreater(count,0)
            for fmt in ('json','csv','xlsx','pdf'):
                with self.subTest(kind=kind,fmt=fmt):self.assert_export(self.call(f'/api/report?kind={kind}&format={fmt}',actor='analyst'),fmt,count)
        self.assertEqual(self.call('/api/report?kind=intervention_pairs&format=json',actor='auditor')['status'],403)
        self.assertEqual(self.call('/api/report?kind=intervention_summary&format=json',actor='auditor')['status'],200)


class V14MigrationTests(unittest.TestCase):
    def legacy(self,path):
        frozen=Path(governance.__file__).parent/'schema_history'/'v4.sql'
        # Existing legacy builder is version-independent; replace its frozen SQL
        # with the published v4 artifact, never with generated current DDL.
        with patch.object(migration_fixture,'SCHEMA_V3',frozen.read_text()):return migration_fixture.legacy_database(path,'3')

    def test_cli_upgrade_four_to_five_preserves_release_audit_and_backup(self):
        with tempfile.TemporaryDirectory() as td:
            path=Path(td)/'v4.db';backup=Path(td)/'before-upgrade.db';svc,rid=self.legacy(path)
            self.assertEqual(check_database(path)['schema_version'],'4');before=migration_fixture.snapshot(path)
            run=subprocess.run([sys.executable,'-m','certigrade','--db',str(path),'upgrade','--backup',str(backup)],capture_output=True,text=True,timeout=30)
            self.assertEqual(run.returncode,0,run.stderr);self.assertEqual(json.loads(run.stdout)['verification']['schema_version'],'5')
            self.assertEqual(check_database(backup)['schema_version'],'4')
            self.assertEqual(migration_fixture.snapshot(path),before);self.assertEqual(migration_fixture.snapshot(backup),before)
            svc.initialize();self.assertEqual(migration_fixture.snapshot(path),before)
            with svc.connect() as db:
                self.assertEqual(tuple(db.execute('SELECT final_mark,status FROM responses WHERE id=?',(rid,)).fetchone()),(7.,'released'))
                self.assertEqual(db.execute('PRAGMA foreign_key_check').fetchall(),[])
                for table in ('curriculum_sources','selective_policies','study_protocols','assurance_review_seals','research_runs'):
                    self.assertEqual(db.execute(f'SELECT count(*) FROM {table}').fetchone()[0],0)

    def test_failed_four_to_five_upgrade_rolls_back_extensions_and_metadata(self):
        with tempfile.TemporaryDirectory() as td:
            path=Path(td)/'invalid-v4.db';svc,_=self.legacy(path);before=migration_fixture.snapshot(path)
            with sqlite3.connect(path) as db:
                db.execute("INSERT INTO sessions VALUES('invalid',99999,'csrf',9999999999)")
                tables={r[0] for r in db.execute("SELECT name FROM sqlite_master WHERE type='table'")}
            with self.assertRaises(AppError):svc.initialize()
            with sqlite3.connect(path) as db:
                self.assertEqual(db.execute("SELECT value FROM metadata WHERE key='schema_version'").fetchone()[0],'4')
                self.assertEqual({r[0] for r in db.execute("SELECT name FROM sqlite_master WHERE type='table'")},tables)
                db.execute("DELETE FROM sessions WHERE token_hash='invalid'")
            self.assertEqual(migration_fixture.snapshot(path),before);self.assertEqual(check_database(path)['schema_version'],'4')


class ProductionObservableCalibrationTests(unittest.TestCase):
    setUpClass=classmethod(governance_fixture.GovernanceTests.setUpClass.__func__)
    tearDownClass=classmethod(governance_fixture.GovernanceTests.tearDownClass.__func__)
    setUp=governance_fixture.GovernanceTests.setUp
    tearDown=governance_fixture.GovernanceTests.tearDown
    act=governance_fixture.GovernanceTests.act
    labels=governance_fixture.GovernanceTests.labels
    advise=governance_fixture.GovernanceTests.advise

    def fit(self,ids=None,spec=None,who='owner',target='analytic_mark'):
        return self.act('governance_asset_register',who,package_id=self.pid,title='Observable synthetic '+target,version_label='v2',target=target,
            label_ids=ids if ids is not None else self.labels(),config={**governance.DEFAULT_CONFIG,'alpha':.2},
            calibration=spec or {'method':'logistic','features':['raw_dc'],'regularization':.01},reason='Declared synthetic production integration exercise')

    def test_legacy_trace_shapes_leave_missing_signals_unavailable(self):
        for trace in (None, [], "legacy", {"diagnostics": []}, {"diagnostics": "legacy"}):
            with self.subTest(trace=trace):
                result={"raw_dc":.8,"analytic_mark":8.,"fuzzy_mark":7.,"trace":trace}
                features=governance.observable_features(result,10.)
                self.assertEqual(features['raw_dc'],.8)
                self.assertEqual(features['analytic_fuzzy_gap_normalized'],.1)
                self.assertIsNone(features.get('ood_risk'))
        # Historical providers accepted a list trace. Its absence of optional
        # diagnostics must not crash a faculty reference-label transaction.
        with self.svc.connect() as db:
            db.execute('DROP TRIGGER results_no_update')
            db.execute("UPDATE results SET result_json=json_set(result_json,'$.trace',json('[]')) WHERE response_id=?",(self.rids[0],))
        self.assertEqual(len(self.labels(range(1))),1)

    def test_logistic_raw_dc_freezes_model_and_applies_only_after_approval(self):
        asset=self.fit();self.assertEqual(asset['body']['contract_version'],2)
        self.assertEqual(asset['body']['calibrator']['method'],'logistic');self.assertFalse(self.advise(asset)['available'])
        self.act('governance_asset_approve','moderator2',asset_id=asset['id'])
        result=self.advise(asset);self.assertTrue(result['available'],result)
        self.assertAlmostEqual(result['calibrated_probability'],.9,places=3)
        self.assertNotEqual(result['calibrated_probability'],.8)
        self.assertEqual((result['official_route'],result['auto_release']),('FULL_REVIEW',False))
        self.assertFalse(self.advise(asset,0)['available'])
        with self.svc.connect() as db:
            row=db.execute('SELECT status,released_at FROM responses WHERE id=?',(self.rids[44],)).fetchone()
            self.assertEqual(row['status'],'adjudicated');self.assertIsNone(row['released_at'])

    def test_each_target_has_its_own_fitted_probability(self):
        ids=self.labels();a=self.fit(ids,target='analytic_mark');f=self.fit(ids,target='fuzzy_mark')
        self.assertEqual(a['body']['target'],'analytic_mark');self.assertEqual(f['body']['target'],'fuzzy_mark')
        self.assertNotEqual(a['body_sha256'],f['body_sha256'])

    def test_missing_observable_and_invalid_composite_are_rejected_atomically(self):
        ids=self.labels()
        for spec in ({'method':'composite','features':['raw_dc']},
                     {'method':'composite','features':['raw_dc','ood_risk']},
                     {'method':'logistic','features':['adjudicated']},
                     {'method':'isotonic','features':['raw_dc','raw_confidence']},
                     {'method':'unknown','features':['raw_dc']},
                     {'method':'logistic','features':['raw_dc'],'hidden':True}):
            with self.subTest(spec=spec),self.assertRaises(AppError):self.fit(ids,spec)
        with self.svc.connect() as db:self.assertEqual(db.execute('SELECT count(*) FROM governance_assets').fetchone()[0],0)

    def test_single_class_probability_fit_is_unavailable(self):
        with self.assertRaisesRegex(AppError,'both|outcomes|classes'):self.fit(self.labels(range(20,40)))

    def test_fit_role_and_course_permissions_apply_before_fitting(self):
        ids=self.labels()
        for who in ('analyst','operator','reviewer1','moderator2','release','auditor','outside'):
            with self.subTest(who=who),self.assertRaises(AppError):self.fit(ids,who=who)


class SelectiveHTTPExportTests(ReportReadback,unittest.TestCase):
    setUpClass=classmethod(selective_fixture.SelectiveTests.setUpClass.__func__)
    tearDownClass=classmethod(selective_fixture.SelectiveTests.tearDownClass.__func__)
    setUp=selective_fixture.SelectiveTests.setUp
    tearDown=selective_fixture.SelectiveTests.tearDown
    act=selective_fixture.SelectiveTests.act
    labels=selective_fixture.SelectiveTests.labels
    asset=selective_fixture.SelectiveTests.asset
    sel=selective_fixture.SelectiveTests.sel
    config=selective_fixture.SelectiveTests.config
    policy=selective_fixture.SelectiveTests.policy
    response=selective_fixture.SelectiveTests.response
    route=selective_fixture.SelectiveTests.route
    assign=selective_fixture.SelectiveTests.assign
    call=http_fixture.ExtensionHTTPTests.call

    def test_populated_policy_route_and_check_exports_over_wsgi(self):
        policy,_=self.policy();rid=self.response();route=self.route(policy,rid)
        self.assign(route);self.sel('selective_inspect','reviewer1',route_id=route['id'])
        self.sel('selective_check','reviewer1',route_id=route['id'],outcome='confirm',reason='Synthetic evidence checked',evidence='All criteria verified',feedback='Formative test feedback')
        self.app=Application(str(self.path));self.sessions={}
        signed=self.call('/api/login','POST',{'username':'analyst','password':governance_fixture.PASSWORD})
        self.assertEqual(signed['status'],200)
        self.sessions['analyst']=(signed['headers']['Set-Cookie'].split(';')[0],json.loads(signed['body'])['csrf'])
        for kind in selective.REPORT_KINDS:
            report=self.call(f'/api/report?kind={kind}&format=json',actor='analyst')
            count=len(json.loads(report['body'])['rows']);self.assertGreater(count,0)
            for fmt in ('json','csv','xlsx','pdf'):
                with self.subTest(kind=kind,fmt=fmt):self.assert_export(self.call(f'/api/report?kind={kind}&format={fmt}',actor='analyst'),fmt,count)


if __name__=='__main__':unittest.main()
