"""Regression evidence for the synchronized dissertation/workflow review.

Fixtures are synthetic. No tests establish model accuracy or VCET acceptance.
"""
import json
import unittest
from unittest.mock import Mock
from certigrade import assurance, governance, selective
from certigrade.service import AppError, Service
from tests import test_service as core_fixture
from tests import test_governance as gov_fixture
from tests import test_selective as selective_fixture
from tests import test_curriculum_v14 as curriculum_fixture
from tests import test_v14_assurance as monitor_fixture
from tests import test_v14_study as study_fixture


class WorkerBoundaryTests(unittest.TestCase):
    setUpClass=classmethod(core_fixture.ServiceWorkflowTests.setUpClass.__func__)
    tearDownClass=classmethod(core_fixture.ServiceWorkflowTests.tearDownClass.__func__)
    setUp=core_fixture.ServiceWorkflowTests.setUp
    tearDown=core_fixture.ServiceWorkflowTests.tearDown
    action=core_fixture.ServiceWorkflowTests.action
    submit=core_fixture.ServiceWorkflowTests.submit

    def hold(self,kind,rid):
        if kind=='archive':self.action('package_archive','owner',package_id=self.pid)
        elif kind=='pause':self.action('policy','owner',course_id=self.cid,paused=True,reason='Synthetic operational stop')
        else:self.action('workflow_issue_open','operator',package_id=self.pid,response_id=rid,title='Source issue',reason='Synthetic issue hold')

    def test_archived_package_rejects_new_machine_queue(self):
        rid=self.submit();self.hold('archive',rid)
        with self.assertRaisesRegex(AppError,'approved package'):self.action('enqueue',response_id=rid)
        with self.svc.connect() as db:self.assertEqual(db.execute('SELECT count(*) FROM jobs').fetchone()[0],0)

    def test_archive_after_queue_prevents_provider_call(self):
        rid=self.submit();self.action('enqueue',response_id=rid);self.hold('archive',rid)
        engine=Mock(side_effect=core_fixture.fixture_engine);out=self.svc.work_one(engine)
        self.assertEqual(out['status'],'failed');engine.assert_not_called()

    def test_issue_after_queue_prevents_provider_call(self):
        rid=self.submit();self.action('enqueue',response_id=rid);self.hold('issue',rid)
        engine=Mock(side_effect=core_fixture.fixture_engine);out=self.svc.work_one(engine)
        self.assertFalse(out['worked']);engine.assert_not_called()

    def test_mid_evaluation_changes_discard_machine_publication(self):
        for kind in ('archive','pause','issue'):
            with self.subTest(kind=kind):
                # Each subcase uses the independently copied fixture database.
                if kind!='archive':self.tearDown();self.setUp()
                rid=self.submit();self.action('enqueue',response_id=rid)
                def engine(package,answer):
                    self.hold(kind,rid)
                    return core_fixture.fixture_engine(package,answer)
                out=self.svc.work_one(engine)
                if kind=='issue':self.assertTrue(out['stale'])
                else:self.assertEqual(out['status'],'failed')
                with self.svc.connect() as db:
                    row=db.execute('SELECT result_json,error FROM results WHERE response_id=?',(rid,)).fetchone()
                    if kind=='issue':self.assertIsNone(row)
                    else:
                        self.assertIsNone(row['result_json']);self.assertIn('changed during processing',row['error'])
                    self.assertEqual(db.execute('SELECT count(*) FROM selective_routes').fetchone()[0],0)


class MonitoringFairnessTests(unittest.TestCase):
    setUpClass=classmethod(gov_fixture.GovernanceTests.setUpClass.__func__)
    tearDownClass=classmethod(gov_fixture.GovernanceTests.tearDownClass.__func__)
    setUp=gov_fixture.GovernanceTests.setUp
    tearDown=gov_fixture.GovernanceTests.tearDown
    act=gov_fixture.GovernanceTests.act
    labels=gov_fixture.GovernanceTests.labels
    asset=gov_fixture.GovernanceTests.asset
    schedule=monitor_fixture.MonitoringScheduleTests.schedule

    def second_asset(self,first):
        asset=self.act('governance_asset_register',package_id=self.pid,title='Second independently monitored asset',version_label='v1',target='analytic_mark',
            label_ids=first['body']['label_ids'],config=first['body']['config'],reason='Synthetic fair scheduling regression')
        self.act('governance_asset_approve','moderator2',asset_id=asset['id']);return asset

    def test_processed_old_schedule_cannot_starve_later_due_schedule(self):
        first=self.asset();second=self.second_asset(first)
        s1,t1=self.schedule(first);s2,t2=self.schedule(second);now=max(t1,t2)
        a=assurance.run_due(self.svc,now,limit=1);b=assurance.run_due(self.svc,now,limit=1)
        self.assertEqual([x['schedule_id'] for x in a],[s1['id']]);self.assertEqual([x['schedule_id'] for x in b],[s2['id']])
        self.assertEqual(assurance.run_due(self.svc,now,limit=1),[])

    def test_not_due_old_schedule_cannot_starve_later_due_schedule(self):
        first=self.asset();second=self.second_asset(first)
        old=self.svc.dispatch('assurance_schedule_create',self.users['owner'],{'asset_id':first['id'],'interval_minutes':60,'reason':'Synthetic slower monitor'})
        self.svc.dispatch('assurance_schedule_approve',self.users['moderator2'],{'schedule_id':old['id']})
        due,now=self.schedule(second)
        self.assertEqual([x['schedule_id'] for x in assurance.run_due(self.svc,now,limit=1)],[due['id']])


class SelectivePrivacyTests(unittest.TestCase):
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

    def test_confidence_tier_and_assignment_text_hidden_until_inspection(self):
        policy,_=self.policy();rid=self.response();route=self.route(policy,rid)
        self.sel('selective_assign','operator',route_id=route['id'],assigned_to=self.users['reviewer1']['id'],expected_version=0,reason='PRIVATE predicted 8 and confidence 0.9')
        for who in ('reviewer1','moderator2'):
            with self.subTest(who=who):
                state=self.svc.dispatch('state',self.users[who],{})['selective']
                self.assertTrue(all(r['route']=='WITHHELD' for r in state['routes']))
                self.assertNotIn('PRIVATE',json.dumps(state));self.assertNotIn('calibrated_probability',json.dumps(state))
        view=self.sel('selective_inspect','reviewer1',route_id=route['id'])
        self.assertEqual(view['route']['route'],'QUICK_VERIFY')
        state=self.svc.dispatch('state',self.users['reviewer1'],{})['selective']
        self.assertTrue(any(r['route']=='QUICK_VERIFY' for r in state['routes']))
        with self.assertRaises(AppError):self.svc.dispatch('review',self.users['reviewer1'],{'response_id':rid,'mark':8,'reason':'Excluded after formative exposure','criterion_marks':[{'id':'c1','mark':4},{'id':'c2','mark':4}]})


class BoundSourceRoutingTests(SelectivePrivacyTests):
    # Do not inherit the separate privacy test into another fixture suite.
    test_confidence_tier_and_assignment_text_hidden_until_inspection=None
    @classmethod
    def setUpClass(cls):
        gov_fixture.GovernanceTests.setUpClass.__func__(cls)
        svc=Service(cls.base_path)
        helper=curriculum_fixture.CurriculumTests();helper.svc=svc;helper.cid=cls.cid;helper.users=cls.users
        cls.source=helper.active_source();cls.pid=helper.saved_package(cls.source,version='bound-v1')
        helper.package_gate(cls.pid);helper.activate_package(cls.pid)
        cls.rids=[]
        for i in range(20):
            rid=svc.dispatch('submit',cls.users['operator'],{'package_id':cls.pid,'candidate_code':f'BOUND{i}','answer':f'Fixture:8.0:bound{i}','idempotency_key':f'bound{i}'})['id']
            svc.dispatch('enqueue',cls.users['operator'],{'response_id':rid});svc.work_one(gov_fixture.fake_engine)
            mark=7 if i<18 else 3
            for who in ('reviewer1','reviewer2'):
                svc.dispatch('review',cls.users[who],{'response_id':rid,'mark':mark,'reason':'Synthetic independent reference','criterion_marks':[{'id':'c1','mark':mark/2},{'id':'c2','mark':mark/2}]})
            svc.dispatch('adjudicate',cls.users['moderator'],{'response_id':rid,'mark':mark,'reason':'Synthetic reconciliation','feedback':'Fixture only'})
            cls.rids.append(rid)

    def test_suspended_source_revokes_existing_formative_feedback(self):
        policy,asset=self.policy();rid=self.response();route=self.route(policy,rid)
        self.sel('selective_assign','operator',route_id=route['id'],assigned_to=self.users['reviewer1']['id'],expected_version=0,reason='Synthetic source recheck')
        self.sel('selective_inspect','reviewer1',route_id=route['id'])
        self.sel('selective_check','reviewer1',route_id=route['id'],outcome='confirm',reason='Synthetic check completed',evidence='Exact source inspected',feedback='Formative fixture feedback')
        with self.svc.connect() as db:
            self.assertEqual(selective.candidate_outcomes(self.svc,db,self.cid,'SELECTIVE')[-1]['formative_mark'],8)
            event=db.execute('SELECT MAX(id) FROM curriculum_source_events WHERE source_id=?',(self.source,)).fetchone()[0]
        self.svc.dispatch('curriculum_source_status',self.users['owner'],{'source_id':self.source,'status':'suspended','reason':'Synthetic source withdrawal','expected_event_id':event})
        with self.svc.connect() as db:
            out=selective.candidate_outcomes(self.svc,db,self.cid,'SELECTIVE')[-1]
            self.assertEqual(out['status'],'withheld');self.assertIsNone(out['formative_mark'])
        advice=self.act('governance_assess','analyst',asset_id=asset['id'],response_id=rid)
        self.assertFalse(advice['available']);self.assertIn('source',advice['reason'].lower())
        self.assertEqual(self.route(policy,rid,key='after-source-suspension')['route'],'FULL_REVIEW')


class StudyIsolationTests(unittest.TestCase):
    setUpClass=classmethod(study_fixture.StudyV14Tests.setUpClass.__func__)
    tearDownClass=classmethod(study_fixture.StudyV14Tests.tearDownClass.__func__)
    setUp=study_fixture.StudyV14Tests.setUp
    tearDown=study_fixture.StudyV14Tests.tearDown
    action=study_fixture.StudyV14Tests.action
    consent=study_fixture.StudyV14Tests.consent
    allocate=study_fixture.StudyV14Tests.allocate
    assignments=study_fixture.StudyV14Tests.assignments

    def another_protocol(self):
        p=self.action('study_protocol_create','owner',course_id=self.cid,title='Second synthetic protocol',version_label='v2',approval_reference='SYNTHETIC ONLY',consent_notice='Synthetic research consent',config=self.config,
            cases=[{'response_id':rid,'critical_reference':0,'machine_critical_detected':0} for rid in self.rids])
        self.action('study_protocol_approve','moderator2',protocol_id=p['id']);return p['id']

    def test_prior_view_blocks_reuse_after_protocol_closure(self):
        self.allocate();first=self.assignments('subject0')[0]
        self.action('study_start','subject0',assignment_id=first['id'])
        self.action('study_close','owner',protocol_id=self.pidstudy,reason='Synthetic closed block')
        other=self.another_protocol()
        with self.assertRaisesRegex(AppError,'already viewed'):self.action('study_invite','owner',protocol_id=other,user_ids=[self.users['subject0']['id']])

    def test_concurrent_protocols_cannot_reveal_same_case_twice(self):
        self.allocate();old=self.assignments('subject0')[0];other=self.another_protocol()
        self.action('study_invite','owner',protocol_id=other,user_ids=[self.users['subject'+str(i)]['id'] for i in range(3)])
        for i in range(3):
            who='subject'+str(i);inv=next(x for x in self.action('state',who)['study']['invitations'] if x['id']==other)
            self.action('study_consent',who,protocol_id=other,accepted=True,protocol_sha256=inv['protocol_sha256'])
        self.action('study_allocate','owner',protocol_id=other)
        fresh=next(x for x in self.assignments('subject0') if x['protocol_id']==other and x['position']==1)
        self.action('study_start','subject0',assignment_id=old['id'])
        with self.assertRaisesRegex(AppError,'already viewed'):self.action('study_start','subject0',assignment_id=fresh['id'])

    def test_removing_membership_does_not_erase_previous_official_marking(self):
        self.action('member_remove','admin',course_id=self.cid,user_id=self.users['reviewer1']['id'])
        with self.assertRaisesRegex(AppError,'Prior official marking'):self.action('study_invite','owner',protocol_id=self.pidstudy,user_ids=[self.users['reviewer1']['id']])


if __name__=='__main__':unittest.main()
