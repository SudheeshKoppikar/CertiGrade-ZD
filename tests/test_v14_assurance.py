"""Persisted assurance gates: independent marking remains mandatory."""
import json
import sqlite3
import unittest
from datetime import datetime, timedelta, timezone
from unittest.mock import patch
from certigrade import assurance as a
from certigrade.service import AppError
from certigrade.reports import export
from tests import test_service as base
from tests import test_governance as gb


class AssuranceTests(unittest.TestCase):
    setUpClass=classmethod(base.ServiceWorkflowTests.setUpClass.__func__)
    tearDownClass=classmethod(base.ServiceWorkflowTests.tearDownClass.__func__)
    setUp=base.ServiceWorkflowTests.setUp
    tearDown=base.ServiceWorkflowTests.tearDown
    action=base.ServiceWorkflowTests.action
    submit=base.ServiceWorkflowTests.submit
    review=base.ServiceWorkflowTests.review
    row=base.ServiceWorkflowTests.row
    decision=base.ServiceWorkflowTests.decision
    assert_error=base.ServiceWorkflowTests.assert_error

    def correction(self,rid,who='reviewer1',version=0,mark=6,**changes):
        with self.svc.connect() as db:
            review=db.execute('SELECT id FROM reviews WHERE response_id=? AND reviewer_id=?',(rid,self.users['reviewer1']['id'])).fetchone()
        data={'response_id':rid,'revision':self.row(rid)['revision'],'review_id':review['id'],'expected_version':version,'mark':mark,
              'criterion_marks':[{'id':'c1','mark':mark/2},{'id':'c2','mark':mark/2}],'reason_code':'rubric_application','reason':'Rechecked the documented criterion descriptors','feedback':'Expand the isolation explanation.'}
        data.update(changes)
        return self.action('assurance_review_correct',who,**data)

    def link(self,rid,who='reviewer1',**changes):
        data={'response_id':rid,'revision':self.row(rid)['revision'],'criterion_id':'c1','source_id':'e1','expected_version':0,
              'answer_span':{'start':0,'end':9,'text':'Isolation'},'source_span':{'start':0,'end':9,'text':'Isolation'},
              'relation':'supports','reason_code':'mislinked_evidence','reason':'Exact source text supports this criterion'}
        data.update(changes)
        return self.action('assurance_evidence_link',who,**data)

    def test_original_retained_effective_projection_and_blind_window(self):
        rid=self.submit();self.action('enqueue',response_id=rid);self.svc.work_one(base.fixture_engine);self.review(rid)
        self.assertIsNone(self.row(rid,'reviewer1')['result'])
        first=self.correction(rid);second=self.correction(rid,version=1,mark=7)
        self.assertEqual((first['review_version'],second['review_version']),(1,2))
        with self.svc.connect() as db:
            original=db.execute('SELECT * FROM reviews WHERE response_id=?',(rid,)).fetchone()
            self.assertEqual(original['mark'],8);self.assertEqual(a.effective_review(db,original)['mark'],7)
            rows=db.execute('SELECT * FROM assurance_review_corrections WHERE review_id=? ORDER BY version',(original['id'],)).fetchall()
            self.assertEqual(rows[1]['prior_correction_id'],rows[0]['id'])
        own=self.action('state','reviewer1')['assurance']['own_reviews'][0]
        self.assertEqual(own['mark'],7);self.assertTrue(own['can_correct'])
        self.assertEqual(self.action('state','reviewer2')['assurance']['corrections'],[])
        self.review(rid,'reviewer2');self.decision(rid);self.action('release','release',response_id=rid)
        marks=self.action('state','analyst')['reviews'];self.assertEqual(marks[0]['mark'],7)
        self.assertTrue(self.action('audit_verify','admin')['valid'])

    def test_initial_reason_is_retained_and_unknown_category_rolls_back(self):
        rid=self.submit()
        with self.assertRaises(AppError):self.review(rid,reason_code='fabricated')
        with self.svc.connect() as db:self.assertEqual(db.execute('SELECT COUNT(*) FROM reviews').fetchone()[0],0)
        self.review(rid,reason_code='manual_assessment')
        with self.svc.connect() as db:
            seal=db.execute('SELECT * FROM assurance_review_seals').fetchone()
            self.assertEqual(seal['initial_action'],'independent_review');self.assertEqual(seal['reason_code'],'manual_assessment')
        self.correction(rid,reason_code='arithmetic')
        with self.svc.connect() as db:
            original=db.execute('SELECT * FROM reviews').fetchone();projected=a.effective_review(db,original)
            self.assertEqual(projected['reason_code'],'arithmetic')
            self.assertEqual(db.execute('SELECT reason_code FROM assurance_review_seals').fetchone()[0],'manual_assessment')

    def test_historical_own_corrections_and_links_hidden_during_appeal(self):
        rid=self.submit();self.review(rid);self.correction(rid);self.link(rid)
        self.review(rid,'reviewer2');self.decision(rid);self.action('release','release',response_id=rid)
        self.action('appeal',response_id=rid,reason='Independent appeal test')
        info=self.action('state','reviewer1')['assurance']
        self.assertEqual(info['corrections'],[]);self.assertEqual(info['evidence'],[]);self.assertEqual(info['own_reviews'],[])
        self.assertEqual(len(self.action('state','auditor')['assurance']['corrections']),1)

    def test_second_review_closes_correction_window(self):
        rid=self.submit();self.review(rid);self.review(rid,'reviewer2')
        with self.assertRaises(AppError) as err:self.correction(rid)
        self.assertEqual(err.exception.status,409)
        self.assertFalse(self.action('state','reviewer1')['assurance']['own_reviews'][0]['can_correct'])

    def test_legacy_unsealed_review_never_claimed_blind(self):
        rid=self.submit()
        with patch.object(a,'seal_review',return_value=None):self.review(rid)
        with self.assertRaises(AppError) as err:self.correction(rid)
        self.assertEqual(err.exception.status,409)

    def test_author_scope_stale_and_inconsistent_marks_rejected(self):
        rid=self.submit();self.review(rid)
        for who in ('reviewer2','outside','owner'):
            with self.subTest(who=who),self.assertRaises(AppError):self.correction(rid,who=who)
        old_revision=self.row(rid)['revision'];self.correction(rid)
        for extra in ({'version':0},{'version':1,'revision':old_revision},{'version':1,'revision':None},{'version':1,'mark':9,'criterion_marks':[{'id':'c1','mark':1},{'id':'c2','mark':1}]},{'version':1,'reason_code':'made_up'},{'version':True}):
            with self.subTest(extra=extra),self.assertRaises(AppError):self.correction(rid,**extra)

    def test_correction_and_seal_history_immutable(self):
        rid=self.submit();self.review(rid);self.correction(rid)
        with self.svc.connect() as db:
            for table in ('assurance_review_seals','assurance_review_corrections'):
                for sql in (f'DELETE FROM {table}',f'UPDATE {table} SET created_at=created_at'):
                    with self.subTest(sql=sql),self.assertRaises(sqlite3.IntegrityError):db.execute(sql)

    def test_exact_span_relinks_are_versioned_and_blinded(self):
        rid=self.submit();one=self.link(rid);two=self.link(rid,expected_version=1,relation='insufficient',reason_code='missing_evidence')
        self.assertEqual((one['version'],two['version']),(1,2))
        self.assertEqual(self.action('state','reviewer2')['assurance']['evidence'],[])
        links=self.action('state','reviewer1')['assurance']['evidence'];self.assertTrue(links[0]['body']['blinded']);self.assertEqual(links[1]['prior_link_id'],links[0]['id'])
        self.assertEqual(self.action('state','operator')['assurance']['evidence'],[])
        with self.svc.connect() as db:
            self.assertEqual(db.execute('SELECT COUNT(*) FROM reviews').fetchone()[0],0)
            with self.assertRaises(sqlite3.IntegrityError):db.execute('DELETE FROM assurance_evidence_links')

    def test_evidence_scope_offsets_stale_and_roles(self):
        rid=self.submit()
        for kwargs in ({'source_id':'outside'},{'criterion_id':'outside'},{'answer_span':{'start':0,'end':9,'text':'Invented!'}},{'source_span':{'start':-1,'end':1,'text':'I'}},{'relation':'trusted'},{'expected_version':True},{'who':'operator'},{'who':'outside'}):
            with self.subTest(kwargs=kwargs),self.assertRaises(AppError):self.link(rid,**kwargs)
        self.link(rid)
        with self.assertRaises(AppError):self.link(rid)
        self.review(rid);self.review(rid,'reviewer2');self.decision(rid)
        with self.assertRaises(AppError):self.link(rid,expected_version=1)

    def test_assignment_due_time_expires_authority(self):
        rid=self.submit();self.action('workflow_assignment_set',response_id=rid,cycle=0,slot='review1',user_id=self.users['reviewer1']['id'],expected_version=0,reason='Timed responsibility',due_at='2000-01-01T00:00:00Z')
        with self.assertRaises(AppError) as err:self.review(rid)
        self.assertEqual(err.exception.status,409);self.assertIn('expired',str(err.exception))
        self.action('workflow_assignment_set',response_id=rid,cycle=0,slot='review1',user_id=self.users['reviewer1']['id'],expected_version=1,reason='Authorized renewal',due_at='2099-01-01T00:00:00Z')
        self.review(rid)

    def test_correction_and_evidence_report_formats(self):
        rid=self.submit();self.review(rid);self.correction(rid);self.link(rid)
        for kind in ('assurance_corrections','assurance_evidence'):
            report=self.action('report','reviewer1',kind=kind)
            self.assertEqual(len(report['rows']),1)
            for fmt in ('json','csv','xlsx','pdf'):
                with self.subTest(kind=kind,fmt=fmt):
                    result=export(report,fmt);self.assertTrue(result)


class MonitoringScheduleTests(unittest.TestCase):
    setUpClass=classmethod(gb.GovernanceTests.setUpClass.__func__)
    tearDownClass=classmethod(gb.GovernanceTests.tearDownClass.__func__)
    setUp=gb.GovernanceTests.setUp
    tearDown=gb.GovernanceTests.tearDown
    act=gb.GovernanceTests.act
    labels=gb.GovernanceTests.labels
    asset=gb.GovernanceTests.asset

    def schedule(self,asset,approve=True):
        s=self.svc.dispatch('assurance_schedule_create',self.users['owner'],{'asset_id':asset['id'],'interval_minutes':5,'reason':'Approved five-minute test monitor'})
        if approve:self.svc.dispatch('assurance_schedule_approve',self.users['moderator2'],{'schedule_id':s['id']})
        with self.svc.connect() as db:
            t=db.execute('SELECT approved_at FROM assurance_schedule_approvals WHERE schedule_id=?',(s['id'],)).fetchone()
        return s,datetime.fromisoformat(t[0])+timedelta(minutes=5,seconds=1) if t else datetime.now(timezone.utc)+timedelta(minutes=6)

    def test_valid_real_governance_window_idempotency_and_freshness(self):
        asset=self.asset();self.labels(range(20,40),'monitoring');schedule,now=self.schedule(asset)
        first=a.run_due(self.svc,now);second=a.run_due(self.svc,now)
        self.assertEqual(len(first),1);self.assertEqual(first[0]['status'],'completed');self.assertEqual(second,[])
        with self.svc.connect() as db:
            self.assertTrue(a.monitoring_health(db,asset['id'],now)['available'])
            self.assertFalse(a.monitoring_health(db,asset['id'],now+timedelta(minutes=5))['available'])
            window=db.execute('SELECT body FROM governance_windows WHERE id=?',(first[0]['window_id'],)).fetchone()
            self.assertEqual(json.loads(window[0])['eligible_students'],20)
        report=self.svc.dispatch('report',self.users['analyst'],{'kind':'assurance_monitoring'})
        for fmt in ('json','csv','xlsx','pdf'):self.assertTrue(export(report,fmt))

    def test_real_monitor_to_selective_feedback_and_stale_revocation(self):
        from certigrade import selective
        asset=self.asset();self.labels(range(20,40),'monitoring')
        # Move only the scheduling clock to avoid waiting five real minutes.
        # Actual governance calculation and freshness checks remain unmocked.
        earlier=(datetime.now(timezone.utc)-timedelta(minutes=6)).isoformat()
        with patch.object(a,'_now',return_value=earlier):self.schedule(asset)
        now=datetime.now(timezone.utc);runs=a.run_due(self.svc,now)
        self.assertEqual(runs[0]['status'],'completed')
        config={'starts_at':(now-timedelta(hours=1)).isoformat(),'expires_at':(now+timedelta(days=1)).isoformat(),
                'accept_probability':.95,'quick_probability':.8,'max_interval_width_fraction':.2,'audit_rate':.1,
                'consequential_boundaries':[],'authorization_reference':'Synthetic integration authorization; not VCET acceptance'}
        p=self.svc.dispatch('selective_policy_create',self.users['owner'],{'package_id':self.pid,'asset_id':asset['id'],'context':'formative','title':'Integrated schedule test','config':config,'expected_version':0,'reason':'Verify real monitoring gate'})
        self.svc.dispatch('selective_policy_approve',self.users['moderator2'],{'policy_id':p['id']})
        rid=self.svc.dispatch('submit',self.users['operator'],{'package_id':self.pid,'candidate_code':'FRESH','answer':'Fixture:8.0:fresh-monitor','source_type':'typed','idempotency_key':'fresh-monitor'})['id']
        self.svc.dispatch('enqueue',self.users['operator'],{'response_id':rid});self.svc.work_one(engine=gb.fake_engine)
        with self.svc.connect() as db:route=dict(db.execute('SELECT * FROM selective_routes WHERE response_id=? ORDER BY id DESC LIMIT 1',(rid,)).fetchone())
        self.assertEqual(route['route'],'QUICK_VERIFY')
        self.svc.dispatch('selective_assign',self.users['operator'],{'route_id':route['id'],'assigned_to':self.users['reviewer1']['id'],'expected_version':0,'reason':'Verify calibrated advice against original evidence'})
        self.svc.dispatch('selective_inspect',self.users['reviewer1'],{'route_id':route['id']})
        self.svc.dispatch('selective_check',self.users['reviewer1'],{'route_id':route['id'],'outcome':'confirm','reason':'Both criteria independently inspected','evidence':'Isolation and virtual memory supported by the approved excerpt','feedback':'Formative guidance only'})
        with self.svc.connect() as db:
            self.assertEqual(selective.candidate_outcomes(self.svc,db,self.cid,'FRESH')[0]['status'],'formative_faculty_verified')
            response=db.execute('SELECT * FROM responses WHERE id=?',(rid,)).fetchone()
            self.assertIsNone(response['final_mark']);self.assertIsNone(response['released_at'])
        future=now+timedelta(minutes=6)
        class LaterClock(datetime):
            @classmethod
            def now(cls,tz=None):return future if tz else future.replace(tzinfo=None)
        with patch.object(a,'datetime',LaterClock),self.svc.connect() as db:
            outcome=selective.candidate_outcomes(self.svc,db,self.cid,'FRESH')[0]
            self.assertIsNone(outcome.get('formative_mark'))
            self.assertIn('withheld',outcome['status'])
        failed=a.run_due(self.svc,future);self.assertEqual(failed[0]['status'],'no_labels')
        with self.svc.connect() as db:
            self.assertEqual(db.execute('SELECT status FROM governance_asset_events WHERE asset_id=? ORDER BY id DESC LIMIT 1',(asset['id'],)).fetchone()[0],'suspended')

    def test_pending_and_disabled_schedule_never_runs(self):
        asset=self.asset();s,now=self.schedule(asset,approve=False);self.assertEqual(a.run_due(self.svc,now),[])
        self.svc.dispatch('assurance_schedule_approve',self.users['moderator2'],{'schedule_id':s['id']})
        self.svc.dispatch('assurance_schedule_disable',self.users['owner'],{'schedule_id':s['id'],'reason':'Operator is stopping scheduled operation'})
        self.assertEqual(a.run_due(self.svc,now),[])
        with self.svc.connect() as db:self.assertFalse(a.monitoring_health(db,asset['id'],now)['available'])

    def test_missing_labels_suspends_without_fabricating_statistics(self):
        asset=self.asset();s,now=self.schedule(asset);result=a.run_due(self.svc,now)
        self.assertEqual(result[0]['status'],'no_labels');self.assertIsNone(result[0]['window_id'])
        with self.svc.connect() as db:
            self.assertEqual(db.execute('SELECT status FROM governance_asset_events WHERE asset_id=? ORDER BY id DESC LIMIT 1',(asset['id'],)).fetchone()[0],'suspended')
            self.assertEqual(db.execute('SELECT COUNT(*) FROM governance_windows').fetchone()[0],0)
            self.assertFalse(a.monitoring_health(db,asset['id'],now)['available'])

    def test_lost_authority_blocks_and_suspends(self):
        asset=self.asset();s,now=self.schedule(asset)
        self.svc.dispatch('user_update',self.users['admin'],{'user_id':self.users['owner']['id'],'active':False})
        result=a.run_due(self.svc,now);self.assertEqual(result[0]['status'],'blocked')
        with self.svc.connect() as db:self.assertFalse(a.monitoring_health(db,asset['id'],now)['available'])

    def test_failed_monitor_rolls_back_partial_window_and_records_failure(self):
        asset=self.asset();self.labels(range(20,40),'monitoring');s,now=self.schedule(asset)
        with patch.object(gb.g,'action',side_effect=RuntimeError('Private diagnostic content')):result=a.run_due(self.svc,now)
        self.assertEqual(result[0]['status'],'failed')
        with self.svc.connect() as db:
            body=json.loads(db.execute('SELECT body FROM assurance_monitor_runs').fetchone()[0]);self.assertNotIn('Private',json.dumps(body))
            self.assertEqual(db.execute('SELECT COUNT(*) FROM governance_windows').fetchone()[0],0)

    def test_schedule_role_interval_duplicate_and_history(self):
        asset=self.asset()
        for who,interval in [('operator',5),('outside',5),('owner',True),('owner',4)]:
            with self.subTest(who=who,interval=interval),self.assertRaises(AppError):self.svc.dispatch('assurance_schedule_create',self.users[who],{'asset_id':asset['id'],'interval_minutes':interval,'reason':'test'})
        s,now=self.schedule(asset)
        with self.assertRaises(AppError):self.schedule(asset)
        with self.svc.connect() as db:
            for table in ('assurance_monitor_schedules','assurance_schedule_approvals'):
                with self.assertRaises(sqlite3.IntegrityError):db.execute(f'DELETE FROM {table}')
