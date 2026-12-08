"""Version 1.3 HTTP transport and permission checks; these are not browser tests."""
import json
import unittest
import test_extensions_http as fixture

class V13HTTPTests(unittest.TestCase):
    setUp=fixture.ExtensionHTTPTests.setUp
    tearDown=fixture.ExtensionHTTPTests.tearDown
    call=fixture.ExtensionHTTPTests.call
    signin=fixture.ExtensionHTTPTests.signin
    post=fixture.ExtensionHTTPTests.post
    release=fixture.ExtensionHTTPTests.release
    def submit(self,candidate='HTTP13'):
        return self.post('operator','submit',{'package_id':self.pid,'candidate_code':candidate,'answer':'Stack follows last in first out.','idempotency_key':'answer-'+candidate})['id']
    def state(self,actor):
        result=self.call('/api/state',actor=actor);self.assertEqual(result['status'],200,result['body']);return json.loads(result['body'])
    def plan(self,kind,config):
        p=self.post('owner','academic_plan_save',{'course_id':self.cid,'kind':kind,'title':'Transport '+kind,'version_label':'v1','config':config})
        self.post('moderator','academic_plan_approve',{'plan_id':p['id'],'revision':p['revision']});return p['id']
    def assert_report(self,kind,actor='release',plan=None):
        for fmt in ('csv','xlsx','pdf','json'):
            result=self.call(f'/api/report?kind={kind}&format={fmt}'+(f'&plan_id={plan}' if plan else ''),actor=actor)
            self.assertEqual(result['status'],200,(kind,fmt,result['body'][:300]));self.assertIn('attachment;',result['headers']['Content-Disposition']);self.assertGreater(len(result['body']),30)
    def test_assignment_policy_approval_and_complete_transport(self):
        rid=self.submit();w=self.state('operator')['workflow'];staff={s['username']:s['id'] for s in w['staff']}
        policy=self.post('owner','workflow_policy_set',{'course_id':self.cid,'required':True,'expected_version':0,'reason':'Independent workload allocation required'})
        self.assertEqual(self.state('owner')['workflow']['policies'][0]['status'],'pending')
        self.post('moderator','workflow_policy_approve',{'policy_id':policy['id']})
        for slot,username in [('review1','reviewer1'),('review2','reviewer2'),('moderator','moderator'),('release','release')]:
            self.post('operator','workflow_assignment_set',{'response_id':rid,'cycle':0,'slot':slot,'user_id':staff[username],'expected_version':0,'due_at':'2030-01-01T12:00:00+05:30','reason':'Allocated according to staff register'})
        self.release(rid)
        self.assertTrue(all(a['completed'] for a in self.state('operator')['workflow']['assignments']))
        for kind in ('workflow_assignments','workflow_issues'):
            self.assert_report(kind)
        self.assertEqual(self.call('/api/workflow_policy_set','POST',{'course_id':self.cid},actor='reviewer1')['status'],403)
    def test_recusal_and_issue_released_result_withholding_transport(self):
        rid=self.submit('HOLD13');self.post('release','workflow_conflict_declare',{'response_id':rid,'reason':'Personal relationship requires recusal'})
        self.assertEqual(len(self.state('release')['workflow']['conflicts']),1)
        self.assert_report('workflow_conflicts','operator')
        other=self.submit('ISSUE13');self.release(other)
        issue=self.post('operator','workflow_issue_open',{'package_id':self.pid,'response_id':other,'title':'Reference inconsistency','reason':'Approved source contains a disputed example'})
        response=next(r for r in self.state('operator')['responses'] if r['id']==other);self.assertEqual(response['status'],'appeal_open')
        self.assertEqual(self.call('/api/workflow_issue_resolve','POST',{'issue_id':issue['id'],'expected_version':1,'disposition':'dismissed','reason':'Independent source review found no error'},actor='moderator')['status'],409)
        independent=self.post('admin','user_create',{'username':'issue_moderator','password':'Secure-Test-2026!','role':'moderator'})['id']
        self.post('admin','member_add',{'course_id':self.cid,'user_id':independent});self.signin('issue_moderator','issue_moderator')
        self.post('issue_moderator','workflow_issue_inspect',{'issue_id':issue['id']})
        self.post('issue_moderator','workflow_issue_resolve',{'issue_id':issue['id'],'expected_version':1,'disposition':'dismissed','reason':'Independent source review found no error'})
        self.assertEqual(self.state('operator')['workflow']['issues'][0]['status'],'dismissed')
        self.assertEqual(next(r for r in self.state('operator')['responses'] if r['id']==other)['status'],'appeal_open')
    def test_verified_contact_delivery_queue_cancel_and_privacy_transport(self):
        rid=self.submit();self.release(rid)
        contact=self.post('operator','delivery_contact_save',{'course_id':self.cid,'candidate_code':'HTTP13','email':'student@example.edu','verified':True,'revision':0,'reason':'Checked institutional contact record'})
        note=self.state('operator')['delivery']['notifications'][0]
        job=self.post('operator','delivery_queue',{'channel':'email','notification_id':note['id'],'idempotency_key':'http-email'})
        self.assertEqual(job['status'],'queued')
        self.post('operator','delivery_cancel',{'job_id':job['id'],'reason':'Training delivery cancelled without external send'})
        self.assertEqual(self.state('operator')['delivery']['jobs'][0]['status'],'cancelled')
        self.assertNotIn('email',self.state('auditor')['delivery']['contacts'][0])
        self.post('operator','delivery_contact_disable',{'contact_id':contact['id'],'revision':1,'reason':'Training contact disabled'})
        batch=self.post('release','release_export_create',{'course_id':self.cid,'format':'json','destination':'Transport test','idempotency_key':'http-erp'})
        self.assertEqual(self.call('/api/delivery_queue','POST',{'channel':'erp','batch_id':batch['id'],'idempotency_key':'deny'},actor='operator')['status'],403)
        self.post('release','delivery_queue',{'channel':'erp','batch_id':batch['id'],'idempotency_key':'http-erp-job'})
        for kind in ('delivery_outbox','delivery_attempts'):self.assert_report(kind)
    def test_outcome_survey_cumulative_and_all_export_transports(self):
        grading=self.plan('grading',fixture.POLICY)
        exam=self.plan('exam',{'grading_policy_id':grading,'groups':[{'id':'G1','label':'Questions','rule':'all','take':1,'weight':100,'questions':[{'id':'Q1','package_id':self.pid,'co_weights':{'CO1':1}}]}]})
        course=self.plan('course',{'grading_policy_id':grading,'credits':3,'exempt_components':'incomplete','components':[{'id':'IA1','exam_plan_id':exam,'weight':100,'required_pass_percent':None}]})
        semester=self.plan('semester',{'grading_policy_id':grading,'courses':[{'course_plan_id':course}]})
        outcomes=self.plan('outcomes',{'grading_policy_id':grading,'direct_weight':80,'indirect_weight':20,'survey_denominator':'respondents','survey_min_responses':1,'outcomes':[{'id':'PO1','kind':'PO','label':'Engineering knowledge','target_percent':60,'sources':[{'exam_plan_id':exam,'co':'CO1','weight':3}]}]})
        cumulative=self.plan('cumulative',{'grading_policy_id':grading,'repeat_policy':'latest','semesters':[{'semester_plan_id':semester,'order':1}],'course_keys':[{'course_plan_id':course,'course_key':'CS101'}]})
        row=self.post('operator','academic_roster_set',{'plan_id':exam,'candidate_code':'HTTP13','status':'present','reason':'Attendance verified','revision':0})
        self.post('moderator','academic_roster_approve',{'roster_id':row['id'],'revision':row['revision']})
        self.release(self.submit())
        survey=self.post('operator','academic_survey_set',{'plan_id':outcomes,'outcome_id':'PO1','population_count':10,'respondent_count':8,'attained_count':6,'reason':'Institutional survey threshold applied','evidence_reference':'SURVEY-HTTP-13','revision':0})
        self.post('moderator','academic_survey_approve',{'survey_id':survey['id'],'revision':survey['revision']})
        self.assertTrue(self.state('operator')['academic']['surveys'][0]['approved_by'])
        for kind,plan in [('academic_outcomes',outcomes),('academic_survey',outcomes),('academic_cumulative',cumulative)]:self.assert_report(kind,plan=plan)
    def test_governance_reference_asset_advisory_and_quick_check_transport(self):
        # Explicit synthetic engine exercises transport contracts only; it is
        # never recorded as real-model academic acceptance.
        import test_governance as govfixture
        from certigrade import governance
        responses=[]
        for n in range(21):
            rid=self.post('operator','submit',{'package_id':self.pid,'candidate_code':f'GHTTP{n}','answer':f'Fixture:{9 if n==0 else 8}.0:{n}','idempotency_key':f'ghttp-{n}'})['id']
            self.post('operator','enqueue',{'response_id':rid})
            self.app.service.work_one(engine=govfixture.fake_engine)
            self.release(rid);responses.append(rid)
        imported=self.post('operator','governance_reference_import',{'entries':[{'response_id':r,'partition':'calibration','critical_errors':{'analytic_mark':0,'fuzzy_mark':0},'reason':'Synthetic HTTP test reference'} for r in responses[:20]]})
        self.post('moderator','governance_reference_approve',{'label_ids':imported['label_ids']})
        asset=self.post('owner','governance_asset_register',{'package_id':self.pid,'title':'HTTP synthetic calibration','version_label':'v1','target':'analytic_mark','label_ids':imported['label_ids'],'config':{**governance.DEFAULT_CONFIG,'alpha':0.2,'tolerance_per_10_marks':0.5,'accept_probability':0.99},'reason':'Synthetic transport test only'})
        self.post('moderator','governance_asset_approve',{'asset_id':asset['id']})
        advice=self.post('owner','governance_assess',{'asset_id':asset['id'],'response_id':responses[-1]})
        self.assertTrue(advice['available']);self.assertEqual(advice['official_route'],'FULL_REVIEW');self.assertEqual(advice['advisory_route'],'QUICK_VERIFY')
        owners=self.state('moderator')['governance']['quickcheck_assignees']
        quick=self.post('moderator','governance_quick_assign',{'asset_id':asset['id'],'response_id':responses[-1],'assigned_to':owners[0]['id'],'reason':'Separate research verification assignment'})
        self.post('owner','governance_quick_check',{'assignment_id':quick['id'],'outcome':'confirm','reason':'Rubric and reference checked independently','evidence':'Synthetic package approved evidence'})
        self.assertEqual(self.state('owner')['governance']['quickchecks'][0]['outcome'],'confirm')
        self.assertEqual(self.call('/api/governance_assess','POST',{'asset_id':asset['id'],'response_id':responses[-1]},actor='moderator')['status'],403)
        for kind in ('governance_assets','governance_labels','governance_monitoring','governance_quickchecks'):self.assert_report(kind)
        self.post('owner','governance_asset_status',{'asset_id':asset['id'],'status':'suspended','reason':'Training asset retired'})
        self.assertFalse(self.post('owner','governance_assess',{'asset_id':asset['id'],'response_id':responses[-1]})['available'])
    def test_rejected_package_has_visible_reason_and_new_version_path(self):
        draft=self.post('owner','package_save',{**fixture.PACKAGE,'course_id':self.cid,'version_label':'needs-correction'})
        self.post('moderator','package_reject',{'package_id':draft['id'],'reason':'Reference does not support rubric criterion C2'})
        saved=next(p for p in self.state('owner')['packages'] if p['id']==draft['id'])
        self.assertEqual(saved['status'],'archived');self.assertEqual(saved['approval_outcome'],'rejected');self.assertIn('criterion C2',saved['approval_reason'])
        revised=self.post('owner','package_save',{**fixture.PACKAGE,'course_id':self.cid,'version_label':'corrected-new-version'})
        self.assertNotEqual(revised['id'],draft['id'])
        self.post('moderator','package_approve',{'package_id':revised['id']})
    def test_v13_frontend_asset_and_navigation_are_served(self):
        page=self.call('/');self.assertIn(b'/static/v13_ui.js',page['body'])
        for route in ('/v13_ui.js','/static/v13_ui.js'):
            response=self.call(route);self.assertEqual(response['status'],200,response['body']);self.assertIn(b'CertigradeV13',response['body'])
        app=self.call('/static/app.js')['body']
        for label in (b'Assignments & issues',b'Calibration & monitoring',b'Outbound delivery'):self.assertIn(label,app)
        self.assertEqual(self.call('/api/workflow_assignment_set','POST',{},actor=None)['status'],401)

if __name__=='__main__':unittest.main()
