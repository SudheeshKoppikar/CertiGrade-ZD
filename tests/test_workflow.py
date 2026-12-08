"""Allocation, issue quarantine and blinding tests against persisted transactions."""
import csv
import io
import json
import sqlite3
import threading
import unittest
from concurrent.futures import ThreadPoolExecutor
from unittest.mock import patch
from tests import test_service as base
from tests.test_service import PACKAGE, fixture_engine
from certigrade.service import AppError
from certigrade.reports import export


class WorkflowTests(unittest.TestCase):
    setUpClass=classmethod(base.ServiceWorkflowTests.setUpClass.__func__)
    tearDownClass=classmethod(base.ServiceWorkflowTests.tearDownClass.__func__)
    setUp=base.ServiceWorkflowTests.setUp
    tearDown=base.ServiceWorkflowTests.tearDown
    action=base.ServiceWorkflowTests.action
    submit=base.ServiceWorkflowTests.submit
    review=base.ServiceWorkflowTests.review
    decision=base.ServiceWorkflowTests.decision
    released=base.ServiceWorkflowTests.released
    row=base.ServiceWorkflowTests.row
    assert_error=base.ServiceWorkflowTests.assert_error

    def assign(self,rid,slot='review1',person='reviewer1',version=0,cycle=0,**extra):
        return self.action('workflow_assignment_set','operator',response_id=rid,cycle=cycle,slot=slot,user_id=self.users[person]['id'] if person else None,expected_version=version,reason='Faculty allocation',**extra)

    def require(self,required=True,version=0):
        p=self.action('workflow_policy_set','owner',course_id=self.cid,required=required,expected_version=version,reason='Governed allocation')
        self.action('workflow_policy_approve','moderator1',policy_id=p['id'])
        return p

    def issue(self,who='operator',rid=None,**extra):
        return self.action('workflow_issue_open',who,package_id=self.pid,response_id=rid,title='Evidence issue',reason='Verify the approved evidence',**extra)

    def resolve(self,iid,who='moderator2',**extra):
        self.action('workflow_issue_inspect',who,issue_id=iid)
        return self.action('workflow_issue_resolve',who,issue_id=iid,expected_version=1,disposition='dismissed',reason='Independently checked; original package remains valid',**extra)

    def test_default_preserves_unassigned_complete_workflow(self):
        rid=self.released();self.assertEqual(self.row(rid)['status'],'released')

    def test_policy_proposal_not_effective_until_independent_approval(self):
        p=self.action('workflow_policy_set','owner',course_id=self.cid,required=True,expected_version=0,reason='Allocation required')
        rid=self.submit();self.review(rid)
        self.action('workflow_policy_approve','moderator1',policy_id=p['id'])
        self.assert_error(409,'review','reviewer2',response_id=rid,mark=8,reason='test')
        self.assign(rid,'review2','reviewer2');self.review(rid,'reviewer2')
        self.assert_error(409,'adjudicate','moderator1',response_id=rid,mark=8,reason='test')
        self.assign(rid,'moderator','moderator1');self.decision(rid)
        self.assert_error(409,'release','release',response_id=rid)
        self.assign(rid,'release','release');self.action('release','release',response_id=rid)

    def test_policy_stale_proposal_cannot_approve_and_disable_needs_approval(self):
        self.require();p=self.action('workflow_policy_set','owner',course_id=self.cid,required=False,expected_version=1,reason='Review exception')
        state=self.action('state','owner')['workflow']['policies'][0]
        self.assertTrue(state['active_required']);self.assertFalse(state['required']);self.assertEqual(state['status'],'pending')
        newer=self.action('workflow_policy_set','owner',course_id=self.cid,required=True,expected_version=2,reason='Revised proposal')
        self.assert_error(409,'workflow_policy_approve','moderator1',policy_id=p['id'])
        self.action('workflow_policy_approve','moderator2',policy_id=newer['id'])
        self.assert_error(409,'workflow_policy_set','owner',course_id=self.cid,required=False,expected_version=2,reason='Stale')

    def test_explicit_optional_assignment_enforces_stage_and_separation(self):
        rid=self.submit();self.assign(rid)
        self.assert_error(409,'review','reviewer2',response_id=rid,mark=8,reason='test')
        self.assert_error(409,'workflow_assignment_set',response_id=rid,cycle=0,slot='review2',user_id=self.users['reviewer1']['id'],expected_version=0,reason='duplicate')
        self.review(rid);self.assign(rid,'review2','reviewer2');self.review(rid,'reviewer2');self.decision(rid)
        self.action('release','release',response_id=rid)

    def test_completed_assignment_cannot_be_reassigned(self):
        rid=self.submit();self.assign(rid);self.review(rid)
        with self.assertRaises(AppError):self.assign(rid,person='reviewer3',version=1)
        with self.assertRaises(AppError):self.assign(rid,person=None,version=1)
        self.assertEqual(len(self.action('state','auditor')['reviews']),1)

    def test_cannot_backdate_allocation_or_assign_completed_stages(self):
        rid=self.submit();self.review(rid)
        with self.assertRaises(AppError):self.assign(rid)
        self.review(rid,'reviewer2')
        with self.assertRaises(AppError):self.assign(rid,person='reviewer3')
        self.decision(rid)
        with self.assertRaises(AppError):self.assign(rid,'moderator','moderator2')

    def test_assignment_due_dates_reassignment_and_overdue(self):
        rid=self.submit();self.assign(rid,due_at='2000-01-01T05:30:00+05:30')
        row=self.action('state','operator')['workflow']['assignments'][0]
        self.assertEqual(row['due_at'],'2000-01-01T00:00:00+00:00');self.assertTrue(row['overdue'])
        self.assign(rid,person='reviewer2',version=1,due_at='2099-01-01T00:00:00Z')
        self.assertFalse(self.action('state','operator')['workflow']['assignments'][0]['overdue'])
        self.assign(rid,person=None,version=2)
        self.review(rid,'reviewer3')

    def test_invalid_assignment_inputs_are_rejected(self):
        rid=self.submit()
        for due in ('2026-10-01','2026-10-01T12:00:00',False,42,'not a date','0001-01-01T00:00:00+23:59','9999-12-31T23:59:59-23:59'):
            with self.subTest(due=due),self.assertRaises(AppError):self.assign(rid,due_at=due)
        for person in ('outside','owner','analyst'):
            with self.subTest(person=person),self.assertRaises(AppError):self.assign(rid,person=person)
        self.assert_error(400,'workflow_assignment_set',response_id=rid,cycle=True,slot='review1',user_id=None,expected_version=0,reason='invalid')
        self.assert_error(400,'workflow_policy_set','owner',course_id=self.cid,required=True,expected_version=True,reason='invalid')

    def test_reassignment_concurrent_version_writes_one_winner(self):
        rid=self.submit()
        def attempt(person):
            try:self.assign(rid,person=person);return 'ok'
            except AppError as exc:return exc.status
        with ThreadPoolExecutor(max_workers=2) as executor:
            results=list(executor.map(attempt,['reviewer1','reviewer2']))
        self.assertCountEqual(results,['ok',409])

    def test_disabled_assignee_rejected(self):
        rid=self.submit();self.action('user_update','admin',user_id=self.users['reviewer1']['id'],active=False)
        with self.assertRaises(AppError):self.assign(rid)

    def test_assignment_not_reused_across_appeal_cycles(self):
        self.require();rid=self.submit()
        for slot,person in [('review1','reviewer1'),('review2','reviewer2'),('moderator','moderator1'),('release','release')]:self.assign(rid,slot,person)
        self.review(rid);self.review(rid,'reviewer2');self.decision(rid);self.action('release','release',response_id=rid);self.action('appeal',response_id=rid,reason='Recheck')
        self.assert_error(409,'review','reviewer1',response_id=rid,mark=8,reason='test')
        with self.assertRaises(AppError):self.assign(rid,'moderator','moderator1',cycle=1)
        self.assign(rid,'review1','reviewer1',cycle=1);self.review(rid)
        self.assertTrue(any(not a['current_cycle'] for a in self.action('state','operator')['workflow']['assignments']))

    def test_self_recusal_blocks_review_and_reassignment(self):
        rid=self.submit();self.assign(rid)
        c=self.action('workflow_conflict_declare','reviewer1',response_id=rid,reason='Personal relationship')
        self.assertEqual(c,self.action('workflow_conflict_declare','reviewer1',response_id=rid,reason='Personal relationship'))
        with self.assertRaises(AppError):self.review(rid)
        with self.assertRaises(AppError):self.assign(rid,version=1)
        self.assign(rid,person='reviewer2',version=1);self.review(rid,'reviewer2')

    def test_recusal_blocks_moderation_and_release(self):
        rid=self.submit();self.review(rid);self.review(rid,'reviewer2')
        self.action('workflow_conflict_declare','moderator1',response_id=rid,reason='Conflict')
        with self.assertRaises(AppError):self.decision(rid)
        self.decision(rid,'moderator2')
        self.action('workflow_conflict_declare','release',response_id=rid,reason='Conflict')
        self.assert_error(409,'release','release',response_id=rid)

    def test_late_recusal_requires_issue_hold(self):
        rid=self.released()
        self.assert_error(409,'workflow_conflict_declare','reviewer1',response_id=rid,reason='Late conflict')
        issue=self.issue('reviewer1',rid)
        row=self.row(rid);self.assertEqual(row['status'],'appeal_open');self.assertIsNone(row['final_mark']);self.assertEqual(row['cycle'],1)
        self.assertEqual(issue['impact'][0]['response_id'],rid)

    def test_issue_package_scope_withholds_all_releases_and_stales_export(self):
        rid=self.released();second=self.submit('C002');self.review(second);self.review(second,'reviewer2');self.decision(second);self.action('release','release',response_id=second)
        batch=self.action('release_export_create','release',course_id=self.cid,format='csv',destination='Campus ERP',idempotency_key='batch')
        issue=self.issue();self.assertEqual(len(issue['impact']),2)
        self.assert_error(409,'release_export_fetch','release',batch_id=batch['id'])
        self.assertEqual(self.action('report','release',kind='marks',course_id=self.cid)['rows'],[])
        with self.assertRaises(AppError):self.submit('C003')
        with self.assertRaises(AppError):self.review(rid,'reviewer3')

    def test_response_issue_scope_does_not_hold_other_candidates(self):
        first=self.submit('C001');second=self.submit('C002');self.issue(rid=first)
        with self.assertRaises(AppError):self.review(first)
        self.review(second);self.submit('C003')

    def test_issue_resolution_requires_unaffected_independent_moderator(self):
        rid=self.released();issue=self.issue('moderator2',rid)
        with self.assertRaises(AppError):self.resolve(issue['id'],'moderator2')
        with self.assertRaises(AppError):self.resolve(issue['id'],'moderator1')
        self.resolve(issue['id'],'moderator3')
        self.assertEqual(self.row(rid)['status'],'appeal_open')
        new=self.action('user_create','admin',username='moderator4',password='testing-password-2026',role='moderator')['id'];self.action('member_add','admin',course_id=self.cid,user_id=new)
        self.review(rid);self.review(rid,'reviewer2');self.svc.dispatch('resolve_appeal',{'id':new}, {'response_id':rid,'mark':8,'reason':'Fresh decision','feedback':'Fresh feedback'});self.action('release','release',response_id=rid)
        self.assertEqual(self.row(rid)['status'],'released')

    def test_corrected_issue_retires_package_permanently(self):
        rid=self.submit();self.review(rid);self.review(rid,'reviewer2');self.decision(rid)
        issue=self.issue();newpid=self.action('package_save','owner',**{**PACKAGE,'course_id':self.cid,'version_label':'fixed-v2'})['id'];self.action('package_approve','moderator2',package_id=newpid)
        self.action('workflow_issue_inspect','moderator2',issue_id=issue['id'])
        self.action('workflow_issue_resolve','moderator2',issue_id=issue['id'],expected_version=1,disposition='corrected',reason='Approved replacement corrects source',replacement_package_id=newpid)
        self.assert_error(409,'release','release',response_id=rid)
        with self.assertRaises(AppError):self.submit('C002')
        self.submit('C001',package_id=newpid,idempotency_key='replacement-package-C001')
        packages=self.action('state','owner')['packages'];self.assertEqual(next(p for p in packages if p['id']==self.pid)['status'],'archived')

    def test_issue_cancels_queued_evaluation_and_allows_retry_after_dismissal(self):
        rid=self.submit();self.action('enqueue',response_id=rid);issue=self.issue(rid=rid)
        self.assertEqual(self.row(rid)['status'],'failed');self.assertFalse(self.svc.work_one(fixture_engine)['worked'])
        self.resolve(issue['id']);self.action('retry',response_id=rid);self.svc.work_one(fixture_engine)
        self.assertEqual(self.row(rid)['status'],'awaiting_review')

    def test_issue_cancels_inflight_worker_and_fences_result(self):
        rid=self.submit();self.action('enqueue',response_id=rid);started=threading.Event();finish=threading.Event();out=[]
        def engine(p,a):started.set();finish.wait(5);return fixture_engine(p,a)
        worker=threading.Thread(target=lambda:out.append(self.svc.work_one(engine)));worker.start();self.assertTrue(started.wait(5))
        try:self.issue(rid=rid)
        finally:finish.set();worker.join(5)
        self.assertTrue(out[0]['stale']);self.assertEqual(self.row(rid)['status'],'failed')
        with sqlite3.connect(self.path) as db:self.assertEqual(db.execute('SELECT COUNT(*) FROM results').fetchone()[0],0)

    def test_assignment_and_issue_free_text_remain_blind_in_state_and_reports(self):
        rid=self.submit();self.action('workflow_assignment_set',response_id=rid,cycle=0,slot='moderator',user_id=self.users['moderator1']['id'],expected_version=0,reason='SECRET_MARK_8')
        self.action('workflow_issue_open',package_id=self.pid,title='SECRET_MARK_8',reason='SECRET_MARK_8')
        for role in ('reviewer1','moderator1'):
            self.assertNotIn('SECRET_MARK_8',json.dumps(self.action('state',role)['workflow']))
        for kind in ('workflow_assignments','workflow_issues'):
            self.assertNotIn('SECRET_MARK_8',json.dumps(self.action('report','moderator1',kind=kind,course_id=self.cid)))
        self.assertIn('SECRET_MARK_8',json.dumps(self.action('state','operator')['workflow']))

    def test_explicit_investigation_unblinds_notes_and_excludes_future_marking(self):
        rid=self.submit();issue=self.issue()
        hidden=self.action('state','moderator2')['workflow']['issues'][0]
        self.assertTrue(hidden['can_inspect']);self.assertFalse(hidden['can_resolve'])
        self.assert_error(409,'workflow_issue_resolve','moderator2',issue_id=issue['id'],expected_version=1,disposition='dismissed',reason='Cannot resolve unseen')
        inspected=self.action('workflow_issue_inspect','moderator2',issue_id=issue['id'])
        self.assertEqual(inspected['issue']['reason'],'Verify the approved evidence')
        self.resolve(issue['id'])
        with self.assertRaises(AppError):self.review(rid,'moderator2')
        with self.assertRaises(AppError):self.assign(rid,'moderator','moderator2')
        self.review(rid);self.review(rid,'reviewer2')
        with self.assertRaises(AppError):self.decision(rid,'moderator2')
        self.decision(rid,'moderator1');self.action('release','release',response_id=rid)

    def test_issue_reporter_cannot_mark_after_dismissal(self):
        rid=self.submit();issue=self.issue('reviewer3',rid);self.resolve(issue['id'])
        with self.assertRaises(AppError):self.review(rid,'reviewer3')
        self.review(rid)

    def test_issue_with_no_initial_responses_never_unblinds_future_reviewers(self):
        issue=self.action('workflow_issue_open',package_id=self.pid,title='FUTURE_MARK_8',reason='FUTURE_MARK_8')
        self.assertNotIn('FUTURE_MARK_8',json.dumps(self.action('state','reviewer1')['workflow']))
        self.resolve(issue['id'])
        rid=self.submit()
        for who in ('reviewer1','moderator1'):
            self.assertNotIn('FUTURE_MARK_8',json.dumps(self.action('state',who)['workflow']))
        self.review(rid)
        self.assertNotIn('FUTURE_MARK_8',json.dumps(self.action('state','reviewer1')['workflow']))
        self.assertNotIn('FUTURE_MARK_8',json.dumps(self.action('report','moderator1',kind='workflow_issues',course_id=self.cid)))

    def test_conflict_reasons_only_visible_to_self_or_authorized_governors(self):
        rid=self.submit();self.action('workflow_conflict_declare','reviewer1',response_id=rid,reason='PRIVATE_RELATION')
        self.assertIn('PRIVATE_RELATION',json.dumps(self.action('state','reviewer1')['workflow']))
        for who in ('reviewer2','moderator1','release','analyst','admin'):
            self.assertNotIn('PRIVATE_RELATION',json.dumps(self.action('state',who)['workflow']))

    def test_roles_and_cross_course_denied(self):
        rid=self.submit()
        self.assert_error(403,'workflow_assignment_set','reviewer1',response_id=rid,cycle=0,slot='review1',user_id=None,expected_version=0,reason='test')
        self.assert_error(403,'workflow_policy_set','operator',course_id=self.cid,required=True,expected_version=0,reason='test')
        self.assert_error(403,'workflow_conflict_declare','outside',response_id=rid,reason='test')
        self.assert_error(403,'workflow_issue_open','outside',package_id=self.pid,title='test',reason='test')
        for kind in ('workflow_assignments','workflow_conflicts','workflow_issues'):
            self.assert_error(403,'report','admin',kind=kind,course_id=self.cid)
            self.assert_error(403,'report','auditor',kind=kind,course_id=self.other_cid)
        self.assertEqual(self.action('state','outside')['workflow']['assignments'],[])

    def test_append_only_history_and_resolution_final(self):
        rid=self.submit();self.assign(rid);self.action('workflow_conflict_declare','reviewer2',response_id=rid,reason='Conflict');self.require();issue=self.issue(rid=rid);self.resolve(issue['id'])
        with sqlite3.connect(self.path) as db:
            for table in ('workflow_assignment_events','workflow_policy_events','workflow_policy_approvals','workflow_conflicts','workflow_issues','workflow_issue_impacts','workflow_issue_inspections'):
                with self.subTest(table=table),self.assertRaises(sqlite3.IntegrityError):db.execute('DELETE FROM '+table)
        with self.assertRaises(AppError):self.resolve(issue['id'])
        self.assertTrue(self.action('audit_verify','admin')['valid'])

    def test_all_three_report_kinds_four_formats_independent_readback(self):
        from openpyxl import load_workbook
        from pypdf import PdfReader
        rid=self.submit();self.assign(rid);self.action('workflow_conflict_declare','reviewer2',response_id=rid,reason='Conflict');self.issue(rid=rid)
        for kind in ('workflow_assignments','workflow_conflicts','workflow_issues'):
            report=self.action('report','auditor',kind=kind,course_id=self.cid);self.assertGreater(len(report['rows']),0)
            for fmt in ('json','csv','xlsx','pdf'):
                with self.subTest(kind=kind,format=fmt):
                    content,mime=export(report,fmt)
                    if fmt=='json':self.assertEqual(json.loads(content)['metadata']['row_count'],1)
                    elif fmt=='csv':self.assertEqual(len(list(csv.reader(io.StringIO(content.decode('utf-8-sig'))))),2)
                    elif fmt=='xlsx':self.assertEqual(load_workbook(io.BytesIO(content)).worksheets[0].max_row,2)
                    else:self.assertIn('CertiGrade',PdfReader(io.BytesIO(content)).pages[0].extract_text())
