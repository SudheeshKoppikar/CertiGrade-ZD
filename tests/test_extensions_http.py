"""Browser-facing transport checks for governed ingestion, academic reports and portal."""
import base64,io,json,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from certigrade.web import Application
from certigrade.demo import PACKAGE

POLICY={'pass_percent':40,'max_grade_points':10,'fail_grade':'F','fail_points':0,'rounding':{'digits':2,'mode':'half_up'},'pass_on':'raw','bands':[{'min_percent':80,'grade':'A','points':10},{'min_percent':40,'grade':'P','points':5}],'co':{'student_threshold_percent':40,'cohort_target_percent':60,'denominator':'present','levels':[{'min_percent':60,'level':3},{'min_percent':40,'level':2},{'min_percent':0,'level':1}]}}

class ExtensionHTTPTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory(); self.app=Application(str(Path(self.temp.name)/'test.sqlite3'))
        svc=self.app.service;svc.initialize();svc.bootstrap_admin('rootadmin','Secure-Test-2026!')
        self.sessions={};self.signin('admin','rootadmin')
        self.cid=self.post('admin','course_create',{'code':'EXT','title':'Extension tests'})['id']
        for username,role in [('owner','owner'),('operator','operator'),('reviewer1','reviewer'),('reviewer2','reviewer'),('moderator','moderator'),('release','release'),('auditor','auditor')]:
            uid=self.post('admin','user_create',{'username':username,'password':'Secure-Test-2026!','role':role})['id']
            self.post('admin','member_add',{'course_id':self.cid,'user_id':uid});self.signin(username,username)
        self.pid=self.post('owner','package_save',{**PACKAGE,'course_id':self.cid})['id']
        self.post('moderator','package_approve',{'package_id':self.pid})
    def tearDown(self):self.temp.cleanup()
    def call(self,path,method='GET',data=None,actor=None,origin=None,length=None,raw=None):
        body=raw if raw is not None else json.dumps(data or {}).encode();result={}
        env={'REQUEST_METHOD':method,'PATH_INFO':path.split('?')[0],'QUERY_STRING':path.split('?',1)[1] if '?' in path else '', 'HTTP_HOST':'localhost','CONTENT_TYPE':'application/json','CONTENT_LENGTH':str(len(body) if length is None else length),'wsgi.input':io.BytesIO(body),'wsgi.url_scheme':'http'}
        if actor:
            cookie,csrf=self.sessions[actor];env.update(HTTP_COOKIE=cookie,HTTP_X_CSRF_TOKEN=csrf)
        if origin:env['HTTP_ORIGIN']=origin
        def start(s,h):result.update(status=int(s.split()[0]),headers=dict(h))
        result['body']=b''.join(self.app(env,start));return result
    def signin(self,actor,username):
        r=self.call('/api/login','POST',{'username':username,'password':'Secure-Test-2026!'})
        self.assertEqual(r['status'],200,r['body']);self.sessions[actor]=(r['headers']['Set-Cookie'].split(';')[0],json.loads(r['body'])['csrf'])
    def post(self,actor,action,data):
        r=self.call('/api/'+action,'POST',data,actor=actor)
        self.assertEqual(r['status'],200,(action,r['body']));return json.loads(r['body'])
    def release(self,rid):
        for reviewer in ('reviewer1','reviewer2'):
            self.post(reviewer,'review',{'response_id':rid,'mark':8,'criterion_marks':[{'id':'C1','mark':2},{'id':'C2','mark':3},{'id':'C3','mark':3}],'reason':'Independent rubric assessment','feedback':'Explain mechanism more fully'})
        self.post('moderator','adjudicate',{'response_id':rid,'mark':8,'reason':'Independent awards reconciled','feedback':'Approved feedback for candidate'})
        self.post('release','release',{'response_id':rid})
    def test_public_candidate_lifecycle_and_erp_transport(self):
        rid=self.post('operator','submit',{'package_id':self.pid,'candidate_code':'HTTP-CAND','answer':'A stack','idempotency_key':'portal-answer'})['id']
        issue=self.post('operator','candidate_token_issue',{'course_id':self.cid,'candidate_code':'HTTP-CAND','expires_hours':1})
        token=issue['token'];public=lambda action,data:self.post(None,action,{'token':token,**data})
        self.assertEqual(public('candidate_access',{})['results'],[])
        self.release(rid)
        self.assertEqual(public('candidate_access',{})['results'][0]['mark'],8)
        batch=self.post('release','release_export_create',{'course_id':self.cid,'format':'json','destination':'VCET import test','idempotency_key':'batch1'})
        fetched=self.post('release','release_export_fetch',{'batch_id':batch['id']});self.assertIn('HTTP-CAND',fetched['content'])
        self.post('release','release_export_status',{'batch_id':batch['id'],'status':'acknowledged','reason':'Imported into test destination','receipt':'TEST-RECEIPT-1','idempotency_key':'ack1'})
        req=public('candidate_appeal_request',{'response_id':rid,'reason':'Please reconsider criterion C2','idempotency_key':'appeal1'})
        self.post('operator','candidate_appeal_decide',{'request_id':req['id'],'decision':'accepted','reason':'Identity and authority verified','identity_confirmed':True})
        self.assertEqual(public('candidate_access',{})['results'],[])
        self.post('operator','candidate_token_revoke',{'token_id':issue['id'],'reason':'Candidate access closed'})
        self.assertEqual(self.call('/api/candidate_access','POST',{'token':token})['status'],401)
    def test_public_endpoints_refuse_url_tokens_cross_origin_and_duplicate_json(self):
        for endpoint in ('candidate_access','candidate_appeal_request','candidate_notification_read'):
            self.assertEqual(self.call('/api/'+endpoint+'?token=secret')['status'],405)
            self.assertEqual(self.call('/api/'+endpoint+'?token=secret','POST',{'token':'x'*43})['status'],400)
            self.assertEqual(self.call('/api/'+endpoint,'POST',{'token':'x'*43},origin='https://attacker.example')['status'],403)
        self.assertEqual(self.call('/api/candidate_access','POST',raw=b'{"token":"one","token":"two"}')['status'],400)
    def test_academic_reports_four_formats_with_approved_plan(self):
        def plan(kind,config):
            p=self.post('owner','academic_plan_save',{'course_id':self.cid,'kind':kind,'title':'HTTP '+kind,'version_label':'v1','config':config})
            self.post('moderator','academic_plan_approve',{'plan_id':p['id'],'revision':1});return p['id']
        policy=plan('grading',POLICY)
        exam=plan('exam',{'grading_policy_id':policy,'groups':[{'id':'G1','label':'All questions','rule':'all','take':1,'weight':100,'questions':[{'id':'Q1','package_id':self.pid,'co_weights':{'CO1':1}}]}]})
        course=plan('course',{'grading_policy_id':policy,'credits':3,'exempt_components':'incomplete','components':[{'id':'IA1','exam_plan_id':exam,'weight':100,'required_pass_percent':None}]})
        semester=plan('semester',{'grading_policy_id':policy,'courses':[{'course_plan_id':course}]})
        row=self.post('operator','academic_roster_set',{'plan_id':exam,'candidate_code':'A001','status':'present','reason':'Attendance verified','revision':0})
        self.post('moderator','academic_roster_approve',{'roster_id':row['id'],'revision':row['revision']})
        rid=self.post('operator','submit',{'package_id':self.pid,'candidate_code':'A001','answer':'Stack follows last in first out','idempotency_key':'academic-answer'})['id'];self.release(rid)
        for kind,pid in [('academic_exam',exam),('academic_course',course),('academic_semester',semester),('academic_co',exam),('academic_co_detail',exam)]:
            for fmt in ('csv','xlsx','pdf','json'):
                with self.subTest(kind=kind,fmt=fmt):
                    r=self.call(f'/api/report?kind={kind}&plan_id={pid}&format={fmt}',actor='release')
                    self.assertEqual(r['status'],200,r['body'][:160]);self.assertIn('certigrade_'+kind+'.'+fmt,r['headers']['Content-Disposition'])
                    self.assertGreater(len(r['body']),50)
    def test_original_upload_draft_verify_diagram_and_page_download(self):
        from PIL import Image
        image=io.BytesIO();Image.new('RGB',(120,120),'white').save(image,'PNG')
        payload={'package_id':self.pid,'candidate_code':'DIAGRAM1','filename':'answer.png','kind':'diagram','content_base64':base64.b64encode(image.getvalue()).decode(),'idempotency_key':'original1'}
        # Owners can prepare originals, but only operators can verify intake.
        d=self.post('owner','ingestion_upload',payload)
        downloaded=self.post('owner','document_download',{'document_id':d['id'],'page':1});self.assertTrue(base64.b64decode(downloaded['content_base64']).startswith(b'\x89PNG'))
        draft=self.post('owner','ingestion_draft',{'document_id':d['id'],'revision':1,'text':'Candidate diagram: nodes A and B joined by an arrow.'})
        self.assertEqual(self.call('/api/ingestion_verify','POST',{'document_id':d['id'],'revision':draft['revision'],'confirmed':True,'idempotency_key':'owner-must-not-verify'},actor='owner')['status'],403)
        verified=self.post('operator','ingestion_verify',{'document_id':d['id'],'revision':draft['revision'],'confirmed':True,'idempotency_key':'verify-original1'})
        self.assertTrue(verified['requires_human_review'])
        self.assertEqual(self.call('/api/enqueue','POST',{'response_id':verified['response_id']},actor='operator')['status'],409)
        self.assertEqual(self.call('/api/document_download','POST',{'document_id':d['id']},actor='admin')['status'],403)
        self.release(verified['response_id'])
    def test_state_pagination_exact_lookup_and_ambiguous_filters(self):
        ids=[]
        for n in range(3):ids.append(self.post('operator','submit',{'package_id':self.pid,'candidate_code':'PAGE'+str(n),'answer':'x','idempotency_key':'page'+str(n)})['id'])
        r=self.call('/api/state?page=2&page_size=1',actor='operator');self.assertEqual(r['status'],200);s=json.loads(r['body']);self.assertEqual((s['pagination']['total'],len(s['responses'])),(3,1))
        r=self.call('/api/state?response_id='+str(ids[0]),actor='operator');self.assertEqual(json.loads(r['body'])['responses'][0]['id'],ids[0])
        self.assertEqual(self.call('/api/state?page=1&page=2',actor='operator')['status'],400)
        self.assertEqual(self.call('/api/state?page_size=201',actor='operator')['status'],400)
    def test_authenticator_code_forwarded_and_upload_limit_is_route_specific(self):
        with patch.object(self.app.service,'login',wraps=self.app.service.login) as login:
            self.call('/api/login','POST',{'username':'rootadmin','password':'Secure-Test-2026!','otp':'123456'})
            login.assert_called_once_with('rootadmin','Secure-Test-2026!','123456')
        self.assertEqual(self.call('/api/ingestion_upload','POST',{},actor='operator',length=12_000_001)['status'],413)
        self.assertEqual(self.call('/api/ingestion_draft','POST',{},actor='operator',length=2_000_001)['status'],413)
        # A body above the ordinary cap reaches ingestion validation on the upload route.
        r=self.call('/api/ingestion_upload','POST',raw=json.dumps({'padding':'x'*2_000_010}).encode(),actor='operator')
        self.assertEqual(r['status'],400,r['body'])
    def test_extension_asset_and_blob_image_policy(self):
        for path in ('/extension_ui.js','/static/extension_ui.js'):
            response=self.call(path);self.assertEqual(response['status'],200);self.assertIn(b'CertigradeExtensions',response['body'])
            self.assertIn("img-src 'self' data: blob:",response['headers']['Content-Security-Policy'])
        self.assertEqual(self.call('/static/../service.py')['status'],404)

if __name__=='__main__':unittest.main()
