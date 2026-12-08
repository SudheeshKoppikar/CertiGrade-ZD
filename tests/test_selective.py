"""Selective formative workflow tests use declared synthetic stored model fixtures."""
import json
import csv
import io
from datetime import datetime,timedelta,timezone
from pathlib import Path
import unittest
from unittest.mock import patch
from certigrade import selective as s
from certigrade.service import AppError,Service
from tests import test_governance as fixtures
fake_engine=fixtures.fake_engine


class SelectiveTests(unittest.TestCase):
    tearDown=fixtures.GovernanceTests.tearDown
    tearDownClass=classmethod(fixtures.GovernanceTests.tearDownClass.__func__)
    act=fixtures.GovernanceTests.act
    labels=fixtures.GovernanceTests.labels
    asset=fixtures.GovernanceTests.asset
    def setUp(self):
        fixtures.GovernanceTests.setUp(self)
        self.health=patch('certigrade.assurance.monitoring_health',return_value={'available':True,'reason':'Synthetic focused-test monitoring fixture'},create=True)
        self.health.start();self.addCleanup(self.health.stop)
    @classmethod
    def setUpClass(cls):
        fixtures.GovernanceTests.setUpClass.__func__(cls)
        svc=Service(cls.base_path)
        with svc.connect() as db:
            for statement in svc._schema_statements(Path(s.__file__).with_name('selective_schema.sql').read_text()):db.execute(statement)

    def sel(self,name,who='owner',**data):
        with self.svc._tx() as db:return s.action(self.svc,db,self.svc._user(db,self.users[who]),name,data)

    def config(self,**override):
        now=datetime.now(timezone.utc)
        return {'starts_at':(now-timedelta(hours=1)).isoformat(),'expires_at':(now+timedelta(days=1)).isoformat(),
                'accept_probability':.95,'quick_probability':.8,'max_interval_width_fraction':.2,
                'audit_rate':.1,'consequential_boundaries':[],'authorization_reference':'Synthetic faculty authorization fixture only',**override}

    def policy(self,context='formative',approve=True,config=None,asset_config=None):
        a=self.asset(config=asset_config)
        p=self.sel('selective_policy_create',package_id=self.pid,asset_id=a['id'],context=context,title='Selective test policy',
                   config=self.config(**(config or {})),expected_version=0,reason='Synthetic test proposal')
        if approve:self.sel('selective_policy_approve','moderator2',policy_id=p['id'])
        return p,a

    def response(self,text='Fixture:8.0:Selective',candidate='SELECTIVE'):
        rid=self.svc.dispatch('submit',self.users['operator'],{'package_id':self.pid,'candidate_code':candidate,'answer':text,'source_type':'typed','idempotency_key':candidate})['id']
        self.svc.dispatch('enqueue',self.users['operator'],{'response_id':rid});self.svc.work_one(engine=fake_engine)
        return rid

    def route(self,p,rid,key='route',version=None):
        if version is None:
            with self.svc.connect() as db:version=db.execute('SELECT COALESCE(MAX(version),0) FROM selective_routes WHERE response_id=? AND policy_id=?',(rid,p['id'])).fetchone()[0]
        return self.sel('selective_route','operator',policy_id=p['id'],response_id=rid,expected_version=version,idempotency_key=key)

    def assign(self,r,who='reviewer1'):
        return self.sel('selective_assign','operator',route_id=r['id'],assigned_to=self.users[who]['id'],expected_version=0,reason='Independent synthetic assignment')

    def test_quick_route_keeps_official_response_untouched(self):
        p,asset=self.policy();rid=self.response();r=self.route(p,rid)
        self.assertEqual(r['route'],'QUICK_VERIFY');self.assertFalse(r['official_release'])
        context=r['body']['replay_context'];self.assertTrue(context['eligibility_passed']);self.assertIsNone(context['failure_reason'])
        self.assertEqual(context['asset_sha256'],s.digest(asset['body']));self.assertEqual(context['policy_status_at_routing'],'active')
        self.assertIsNotNone(datetime.fromisoformat(context['evaluated_at']))
        with self.svc.connect() as db:
            row=db.execute('SELECT status,final_mark,released_at FROM responses WHERE id=?',(rid,)).fetchone()
            self.assertEqual(row['status'],'awaiting_review');self.assertIsNone(row['final_mark']);self.assertIsNone(row['released_at'])

    def test_operational_autoaccept_and_deterministic_audit(self):
        p,_=self.policy(config={'accept_probability':.9,'quick_probability':.7,'audit_rate':.01},asset_config={'accept_probability':.9,'quick_probability':.7})
        # Choose an unsampled synthetic candidate deterministically, without mutating policy or production sampling.
        found=None
        for i in range(10):
            rid=self.response(text=f'Fixture:8.0:auto{i}',candidate=f'AUTO{i}');r=self.route(p,rid,key=f'a{i}')
            if r['route']=='AUTO_ACCEPT':found=(rid,r);break
        self.assertIsNotNone(found)
        rid,r=found
        with self.svc.connect() as db:
            out=s.candidate_outcomes(self.svc,db,self.cid,f'AUTO{i}')
            self.assertTrue(any(x['status']=='formative_auto_accepted' and x['formative_mark']==8 for x in out))
            row=dict(db.execute('SELECT * FROM responses WHERE id=?',(rid,)).fetchone());first=s.route_result(self.svc,db,row)
            second=s.route_result(self.svc,db,row);self.assertEqual(first[0]['id'],second[0]['id'])

    def test_all_audit_sample_holds_until_check(self):
        p,_=self.policy(config={'accept_probability':.9,'quick_probability':.7,'audit_rate':1},asset_config={'accept_probability':.9,'quick_probability':.7})
        rid=self.response();r=self.route(p,rid);self.assertEqual(r['route'],'AUDIT_REVIEW')
        self.assign(r);self.sel('selective_inspect','reviewer1',route_id=r['id'])
        out=self.sel('selective_check','reviewer1',route_id=r['id'],outcome='confirm',reason='Verified evidence',evidence='Both criteria checked',feedback='Formative feedback only')
        self.assertEqual(out['formative_mark'],8)
        with self.svc.connect() as db:
            self.assertEqual(s.candidate_outcomes(self.svc,db,self.cid,'SELECTIVE')[-1]['status'],'formative_faculty_verified')
            row=dict(db.execute('SELECT * FROM responses WHERE id=?',(rid,)).fetchone())
            with self.assertRaises(AppError):s.guard_official_participant(db,row,self.users['reviewer1'])

    def test_criterion_override_exact_total_and_audit_error(self):
        p,_=self.policy();rid=self.response();r=self.route(p,rid);self.assign(r);self.sel('selective_inspect','reviewer1',route_id=r['id'])
        data={'route_id':r['id'],'outcome':'override','criterion_marks':[{'id':'c1','mark':2},{'id':'c2','mark':3}],
              'mark':6,'reason':'Critical evidence error','evidence':'Exact source comparison','feedback':'Correct the stated mechanism','critical_error_missed':True}
        with self.assertRaises(AppError):self.sel('selective_check','reviewer1',**data)
        data['mark']=5;self.assertEqual(self.sel('selective_check','reviewer1',**data)['formative_mark'],5)
        with self.svc.connect() as db:
            row=db.execute('SELECT * FROM selective_checks WHERE route_id=?',(r['id'],)).fetchone()
            self.assertEqual(row['audit_error'],1);self.assertEqual(json.loads(row['criterion_marks']),data['criterion_marks'])
        with self.assertRaises(AppError):self.sel('selective_check','reviewer1',**data)

    def test_critical_miss_cannot_be_confirmed(self):
        p,_=self.policy();r=self.route(p,self.response());self.assign(r);self.sel('selective_inspect','reviewer1',route_id=r['id'])
        with self.assertRaises(AppError):self.sel('selective_check','reviewer1',route_id=r['id'],outcome='confirm',critical_error_missed=True,reason='Critical miss',evidence='Evidence checked',feedback='Inspect')

    def test_summative_never_autoaccepts(self):
        p,_=self.policy(context='summative',config={'accept_probability':.9,'quick_probability':.7},asset_config={'accept_probability':.9,'quick_probability':.7})
        self.assertEqual(self.route(p,self.response())['route'],'FULL_REVIEW')

    def test_draft_policy_cannot_accept(self):
        p,_=self.policy(approve=False);self.assertEqual(self.route(p,self.response())['route'],'FULL_REVIEW')

    def test_stale_routing_version_and_idempotency(self):
        p,_=self.policy();rid=self.response();r=self.route(p,rid);version=r['version']-1
        self.assertEqual(self.route(p,rid,version=version)['id'],r['id'])
        with self.assertRaises(AppError):self.route(p,rid,key='other',version=version)

    def test_consequential_interval_boundary_forces_full(self):
        p,_=self.policy(config={'consequential_boundaries':[.8]});self.assertEqual(self.route(p,self.response())['route'],'FULL_REVIEW')

    def test_course_and_role_authorization(self):
        p,_=self.policy();rid=self.response()
        for who in ('reviewer1','release','admin','outside'):
            with self.subTest(who=who),self.assertRaises(AppError):self.sel('selective_route',who,policy_id=p['id'],response_id=rid,expected_version=0,idempotency_key=who)

    def test_expired_policy_and_monitor_suspension_withhold(self):
        p,a=self.policy();rid=self.response();r=self.route(p,rid);self.assign(r)
        with patch('certigrade.selective.datetime') as dt:
            dt.fromisoformat=datetime.fromisoformat;dt.now.return_value=datetime.now(timezone.utc)+timedelta(days=2)
            out=self.route(p,rid,key='expired');self.assertEqual(out['route'],'FULL_REVIEW');self.assertIn('expired',out['body']['reason'])
            context=out['body']['replay_context'];self.assertFalse(context['eligibility_passed']);self.assertIn('expired',context['failure_reason'])
            self.assertEqual(datetime.fromisoformat(context['evaluated_at']),dt.now.return_value)
        self.act('governance_asset_status','moderator2',asset_id=a['id'],status='suspended',reason='Monitoring unavailable; safe suspension')
        self.assertEqual(self.route(p,rid,key='suspended')['route'],'FULL_REVIEW')
        with self.assertRaises(AppError):self.sel('selective_inspect','reviewer1',route_id=r['id'])

    def test_release_authority_can_stop_but_not_activate(self):
        p,_=self.policy();self.sel('selective_policy_status','release',policy_id=p['id'],status='suspended',reason='Immediate academic safety stop')
        self.assertEqual(self.route(p,self.response())['route'],'FULL_REVIEW')
        with self.assertRaises(AppError):self.sel('selective_policy_status','release',policy_id=p['id'],status='active',reason='Attempt unauthorized resume')

    def test_recused_assignee_and_unassigned_inspection_rejected(self):
        p,_=self.policy();rid=self.response();r=self.route(p,rid)
        self.svc.dispatch('workflow_conflict_declare',self.users['reviewer1'],{'response_id':rid,'reason':'Declared conflict before participation'})
        with self.assertRaises(AppError):self.assign(r)
        with self.assertRaises(AppError):self.sel('selective_inspect','reviewer2',route_id=r['id'])

    def test_issue_hold_forces_full_and_blocks_check(self):
        p,_=self.policy();rid=self.response();r=self.route(p,rid);self.assign(r)
        self.svc.dispatch('workflow_issue_open',self.users['operator'],{'package_id':self.pid,'response_id':rid,'title':'Question evidence problem','reason':'Investigate corrected source'})
        self.assertEqual(self.route(p,rid,key='held')['route'],'FULL_REVIEW')
        with self.assertRaises(AppError):self.sel('selective_inspect','reviewer1',route_id=r['id'])

    def test_no_machine_result_or_no_calibration_fails_closed(self):
        p,_=self.policy();rid=self.svc.dispatch('submit',self.users['operator'],{'package_id':self.pid,'candidate_code':'NORESULT','answer':'Not evaluated','source_type':'typed','idempotency_key':'none'})['id']
        self.assertEqual(self.route(p,rid)['route'],'FULL_REVIEW')
        with self.assertRaises(AppError):self.sel('selective_policy_create',package_id=self.pid,asset_id=999999,context='formative',title='No calibration',config=self.config(),expected_version=1,reason='Test nonexistent asset')

    def test_blind_state_hides_advice_and_reports_scope(self):
        p,_=self.policy();r=self.route(p,self.response());self.assign(r)
        with self.svc._tx() as db:
            out=s.state(self.svc,db,self.users['reviewer1'])['selective'];self.assertNotIn('advice',out['routes'][0]['body'])
            with self.assertRaises(AppError):s.report(self.svc,db,self.users['reviewer1'],{'kind':'selective_routes'})
            report=s.report(self.svc,db,self.users['auditor'],{'kind':'selective_routes','course_id':self.cid});self.assertGreaterEqual(len(report['rows']),1)

    def test_policy_validation_and_threshold_weakening(self):
        for cfg in ({'audit_rate':0},{'quick_probability':.95},{'consequential_boundaries':[1]}):
            with self.subTest(cfg=cfg),self.assertRaises(AppError):s._config(self.config(**cfg))
        p,_=self.policy(approve=False,config={'accept_probability':.8,'quick_probability':.7})
        with self.assertRaises(AppError):self.sel('selective_policy_approve','moderator2',policy_id=p['id'])

    def test_retained_routes_checks_and_assigned_case_survive_500_newer_routes(self):
        """Report completeness is independent of recent GUI history size."""
        from certigrade.reports import export
        p,_=self.policy()
        checked_response=self.response(candidate='HISTORICAL_CHECK')
        checked_route=self.route(p,checked_response,key='historical-check')
        self.assign(checked_route)
        self.sel('selective_inspect','reviewer1',route_id=checked_route['id'])
        self.sel('selective_check','reviewer1',route_id=checked_route['id'],outcome='confirm',
                 reason='Synthetic complete-history regression',evidence='Approved source examined',
                 feedback='Synthetic historical formative feedback')
        pending_response=self.response(candidate='OLDER_PENDING_ASSIGNMENT')
        pending_route=self.route(p,pending_response,key='older-pending')
        self.assign(pending_route,'reviewer2')
        busy_response=self.response(candidate='NEWER_ROUTE_HISTORY')
        for number in range(501):
            self.route(p,busy_response,key=f'newer-history-{number}')
        with self.svc.connect() as db:
            expected={r[0] for r in db.execute('SELECT id FROM selective_routes WHERE course_id=?',(self.cid,))}
        self.assertGreater(len(expected),500)
        routes=self.svc.dispatch('report',self.users['analyst'],{'kind':'selective_routes','course_id':self.cid})
        checks=self.svc.dispatch('report',self.users['analyst'],{'kind':'selective_checks','course_id':str(self.cid)})
        self.assertEqual({r['id'] for r in routes['rows']},expected)
        self.assertEqual(routes['metadata']['row_count'],len(expected))
        self.assertEqual([r['route_id'] for r in checks['rows']],[checked_route['id']])
        ordinary=self.svc.dispatch('state',self.users['operator'],{})['selective']
        self.assertNotIn(checked_route['id'],{r['id'] for r in ordinary['routes']})
        self.assertIn(pending_route['id'],{r['id'] for r in ordinary['routes']})
        self.assertLess(len(ordinary['routes']),len(expected))
        for report in (routes,checks):
            with self.subTest(kind=report['metadata']['kind']):
                restored=json.loads(export(report,'json')[0])
                self.assertEqual(restored,report)
                rows=list(csv.reader(io.StringIO(export(report,'csv')[0].decode('utf-8-sig'))))
                self.assertEqual(len(rows)-1,report['metadata']['row_count'])
        reviewer=self.svc.dispatch('state',self.users['reviewer2'],{})['selective']
        self.assertEqual([r['id'] for r in reviewer['routes']],[pending_route['id']])
        self.assertTrue(reviewer['routes'][0]['decision_blinded'])
        self.assertNotIn('advice',reviewer['routes'][0]['body'])
        # The older assignment is still usable through the guarded API, not
        # merely present as a stale row from another response's history.
        inspected=self.sel('selective_inspect','reviewer2',route_id=pending_route['id'])
        self.assertEqual(inspected['response']['id'],pending_response)
        with self.assertRaises(AppError):
            self.svc.dispatch('report',self.users['analyst'],{'kind':'selective_routes','course_id':self.other})
        outside=self.svc.dispatch('report',self.users['outside'],{'kind':'selective_routes'})
        self.assertEqual(outside['rows'],[])
        with self.assertRaises(AppError):
            self.svc.dispatch('report',self.users['reviewer2'],{'kind':'selective_routes','course_id':self.cid})

    def test_missing_or_stale_monitor_blocks_route(self):
        p,_=self.policy();rid=self.response()
        with patch('certigrade.assurance.monitoring_health',return_value={'available':False,'reason':'No valid monitoring run'}):
            r=self.route(p,rid);self.assertEqual(r['route'],'FULL_REVIEW');self.assertIn('monitoring',r['body']['reason'])


if __name__=='__main__':unittest.main()
