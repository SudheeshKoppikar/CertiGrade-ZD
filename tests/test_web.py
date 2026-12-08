import io,json,tempfile,unittest
from pathlib import Path
from certigrade.web import Application
class WebTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory(); self.app=Application(str(Path(self.temp.name)/'test.sqlite3'))
        self.app.service.initialize(); self.app.service.bootstrap_admin('rootadmin','Secure-Test-2026!')
    def tearDown(self): self.temp.cleanup()
    def call(self,path,method='GET',data=None,cookie='',csrf='',origin=None,raw=None,host='localhost',ctype='application/json',length=None,scheme='http'):
        body=raw if raw is not None else json.dumps(data or {}).encode(); captured={}
        env={'REQUEST_METHOD':method,'PATH_INFO':path.split('?')[0],'QUERY_STRING':path.split('?',1)[1] if '?' in path else '', 'HTTP_HOST':host,'CONTENT_TYPE':ctype,'CONTENT_LENGTH':str(len(body) if length is None else length),'wsgi.input':io.BytesIO(body),'HTTP_COOKIE':cookie,'HTTP_X_CSRF_TOKEN':csrf}
        env['wsgi.url_scheme']=scheme
        if origin: env['HTTP_ORIGIN']=origin
        def start(s,h): captured.update(status=int(s.split()[0]),headers=dict(h))
        captured['body']=b''.join(self.app(env,start)); return captured
    def login(self):
        r=self.call('/api/login','POST',{'username':'rootadmin','password':'Secure-Test-2026!'})
        self.assertEqual(r['status'],200,r['body']); j=json.loads(r['body']); return r['headers']['Set-Cookie'].split(';')[0],j['csrf']
    def test_unauthorized_state(self): self.assertEqual(self.call('/api/state')['status'],401)
    def test_login_state_and_logout(self):
        cookie,csrf=self.login(); r=self.call('/api/state',cookie=cookie)
        self.assertEqual(r['status'],200); self.assertEqual(json.loads(r['body'])['csrf'],csrf)
        self.assertEqual(self.call('/api/logout','POST',cookie=cookie,csrf=csrf)['status'],200)
        self.assertEqual(self.call('/api/state',cookie=cookie)['status'],401)
    def test_csrf_blocks_mutation(self):
        cookie,csrf=self.login(); self.assertEqual(self.call('/api/course_create','POST',{'code':'C1','title':'Course'},cookie=cookie)['status'],403)
        self.assertEqual(self.call('/api/course_create','POST',{'code':'C1','title':'Course'},cookie=cookie,csrf=csrf)['status'],200)
    def test_nonascii_csrf_rejected_without_server_error(self):
        cookie,_=self.login()
        self.assertEqual(self.call('/api/logout','POST',cookie=cookie,csrf='invalid-é-token')['status'],403)
    def test_cross_origin_login(self): self.assertEqual(self.call('/api/login','POST',origin='https://attacker.example')['status'],403)
    def test_cross_scheme_origin_rejected(self):
        self.assertEqual(self.call('/api/login','POST',origin='https://localhost')['status'],403)
    def test_secure_proxy_requires_https_origin(self):
        self.app.secure=True
        self.assertEqual(self.call('/api/login','POST',origin='http://localhost')['status'],403)
        result=self.call('/api/login','POST',{'username':'rootadmin','password':'Secure-Test-2026!'},origin='https://localhost')
        self.assertEqual(result['status'],200,result['body'])
        self.assertIn('; Secure',result['headers']['Set-Cookie'])
    def test_default_origin_port_normalized(self):
        result=self.call('/api/login','POST',{'username':'rootadmin','password':'Secure-Test-2026!'},origin='http://localhost:80')
        self.assertEqual(result['status'],200,result['body'])
    def test_different_origin_port_rejected(self):
        self.assertEqual(self.call('/api/login','POST',origin='http://localhost:8080')['status'],403)
    def test_malformed_origin_rejected_without_server_error(self):
        for origin in ['http://localhost:bad','http://[invalid','null','http://user@localhost','http://localhost/path']:
            with self.subTest(origin=origin):
                self.assertEqual(self.call('/api/login','POST',origin=origin)['status'],403)
    def test_malformed_host_rejected_without_server_error(self):
        for host in ['localhost:bad','[invalid','user@localhost','localhost/path']:
            with self.subTest(host=host):
                self.assertEqual(self.call('/',host=host)['status'],400)
    def test_ipv6_configured_host(self):
        self.app.allowed_hosts.add('::1')
        self.assertEqual(self.call('/',host='[::1]:8080',origin='http://[::1]:8080')['status'],200)
    def test_host_header(self): self.assertEqual(self.call('/','GET',host='evil.example')['status'],400)
    def test_malformed_json(self): self.assertEqual(self.call('/api/login','POST',raw=b'{oops')['status'],400)
    def test_nan_rejected(self): self.assertEqual(self.call('/api/login','POST',raw=b'{"password":NaN}')['status'],400)
    def test_duplicate_json_fields_rejected(self): self.assertEqual(self.call('/api/login','POST',raw=b'{"username":"one","username":"two"}')['status'],400)
    def test_deep_json_rejected_without_server_error(self):
        self.assertEqual(self.call('/api/login','POST',raw=b'{"x":'+b'['*1200+b'0'+b']'*1200+b'}')['status'],400)
    def test_unpaired_unicode_surrogate_rejected(self):
        for raw in (b'{"username":"\\ud800"}',b'{"\\udfff":"value"}'):
            self.assertEqual(self.call('/api/login','POST',raw=raw)['status'],400)
    def test_array_body_rejected(self): self.assertEqual(self.call('/api/login','POST',raw=b'[]')['status'],400)
    def test_large_body(self): self.assertEqual(self.call('/api/login','POST',length=2_000_001)['status'],413)
    def test_bad_media(self): self.assertEqual(self.call('/api/login','POST',ctype='text/plain')['status'],415)
    def test_get_mutation_rejected(self):
        cookie,_=self.login(); self.assertEqual(self.call('/api/course_create',cookie=cookie)['status'],405)
    def test_static_security_headers(self):
        r=self.call('/'); self.assertEqual(r['status'],200); self.assertIn("frame-ancestors 'none'",r['headers']['Content-Security-Policy']); self.assertEqual(r['headers']['X-Content-Type-Options'],'nosniff')
    def test_path_traversal(self): self.assertEqual(self.call('/../schema.sql')['status'],404)
    def test_static_aliases_have_correct_types(self):
        for path,media in [('/app.js','text/javascript'),('/static/app.js','text/javascript'),('/style.css','text/css'),('/static/style.css','text/css')]:
            with self.subTest(path=path):
                result=self.call(path)
                self.assertEqual(result['status'],200)
                self.assertTrue(result['headers']['Content-Type'].startswith(media))
    def test_report_query_ambiguity_rejected(self):
        cookie,_=self.login()
        for query in ['kind=audit&kind=marks','kind=audit&format=csv&format=json','kind=audit&course_id=1&course_id=2','kind=audit&'+'&'.join('f'+str(i)+'=x' for i in range(40))]:
            with self.subTest(query=query):
                self.assertEqual(self.call('/api/report?'+query,cookie=cookie)['status'],400)
    def test_report_exports_match_filename_and_mime(self):
        cookie,_=self.login()
        for fmt,media,prefix in [('csv','text/csv',b'\xef\xbb\xbf'),('json','application/json',b'{'),('xlsx','application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',b'PK'),('pdf','application/pdf',b'%PDF')]:
            with self.subTest(fmt=fmt):
                result=self.call('/api/report?kind=audit&format='+fmt,cookie=cookie)
                self.assertEqual(result['status'],200,result['body'][:150])
                self.assertIn('certigrade_audit.'+fmt,result['headers']['Content-Disposition'])
                self.assertTrue(result['headers']['Content-Type'].startswith(media))
                self.assertTrue(result['body'].startswith(prefix))
    def test_report_scope_and_role_denial(self):
        cookie,_=self.login()
        self.assertEqual(self.call('/api/report?kind=marks',cookie=cookie)['status'],403)
        self.assertEqual(self.call('/api/report?kind=audit&course_id=999',cookie=cookie)['status'],404)
    def test_logout_requires_csrf_and_revokes_session(self):
        cookie,csrf=self.login()
        self.assertEqual(self.call('/api/logout','POST',cookie=cookie)['status'],403)
        self.assertEqual(self.call('/api/state',cookie=cookie)['status'],200)
        self.assertEqual(self.call('/api/logout','POST',cookie=cookie,csrf=csrf)['status'],200)
        self.assertEqual(self.call('/api/report?kind=audit',cookie=cookie)['status'],401)
    def test_password_change_revokes_existing_session(self):
        cookie,csrf=self.login()
        result=self.call('/api/password_change','POST',{'old_password':'Secure-Test-2026!','new_password':'Changed-Test-2026!'},cookie=cookie,csrf=csrf)
        self.assertEqual(result['status'],200,result['body'])
        self.assertEqual(self.call('/api/state',cookie=cookie)['status'],401)
        self.assertEqual(self.call('/api/login','POST',{'username':'rootadmin','password':'Changed-Test-2026!'})['status'],200)
    def test_api_full_role_lifecycle_replacement_appeal_and_report_matrix(self):
        """Exercise browser-facing endpoints with distinct cookies and CSRF tokens."""
        from certigrade.demo import PACKAGE
        sessions={'admin':self.login()}
        def post(actor,action,data):
            cookie,csrf=sessions[actor]
            response=self.call('/api/'+action,'POST',data,cookie=cookie,csrf=csrf)
            self.assertEqual(response['status'],200,(actor,action,response['body']))
            return json.loads(response['body'])
        def get_state(actor):
            response=self.call('/api/state',cookie=sessions[actor][0])
            self.assertEqual(response['status'],200,response['body'])
            return json.loads(response['body'])
        cid=post('admin','course_create',{'code':'WEB-LIFE','title':'Web lifecycle acceptance'})['id']
        for username,role in [('owner','owner'),('operator','operator'),('reviewer1','reviewer'),('reviewer2','reviewer'),('moderator','moderator'),('moderator2','moderator'),('release','release'),('analyst','analyst'),('auditor','auditor')]:
            uid=post('admin','user_create',{'username':username,'password':'Lifecycle-Test-2026!','role':role})['id']
            post('admin','member_add',{'course_id':cid,'user_id':uid})
            response=self.call('/api/login','POST',{'username':username,'password':'Lifecycle-Test-2026!'})
            self.assertEqual(response['status'],200,response['body'])
            sessions[username]=(response['headers']['Set-Cookie'].split(';')[0],json.loads(response['body'])['csrf'])
        pid=post('owner','package_save',{**PACKAGE,'course_id':cid})['id']
        post('moderator','package_approve',{'package_id':pid})
        original=post('operator','submit',{'package_id':pid,'candidate_code':'WEB001','answer':'Wrong intake text','idempotency_key':'web-intake'})
        withdrawn=post('operator','withdraw',{'response_id':original['id'],'revision':original['revision'],'reason':'Intake correction required'})
        replacement=post('operator','response_replace',{'response_id':original['id'],'revision':withdrawn['revision'],'answer':'A stack follows last in first out. Push adds, pop removes. Undo is an application.','source_type':'typed','transcription_confirmed':False,'idempotency_key':'web-correction','reason':'Corrected the intake transcription'})
        rid=replacement['id']
        self.assertEqual(get_state('operator')['responses'][0]['replacement_of'],original['id'])
        def revise(actor,action,extra):
            response=next(r for r in get_state(actor)['responses'] if r['id']==rid)
            return post(actor,action,{'response_id':rid,'revision':response['revision'],**extra})
        def reviews():
            for actor in ('reviewer1','reviewer2'):
                response=next(r for r in get_state(actor)['responses'] if r['id']==rid)
                self.assertIsNone(response['result'])
                revise(actor,'review',{'mark':8,'criterion_marks':[{'id':'C1','mark':2},{'id':'C2','mark':3},{'id':'C3','mark':3}],'reason':'Independent rubric-based assessment','feedback':'Explain the mechanism more precisely'})
        reviews()
        revise('moderator','adjudicate',{'mark':9,'reason':'Moderation reconciles criterion awards','feedback':'Application explanation needs additional precision'})
        revise('release','release',{})
        self.assertEqual(next(r for r in get_state('operator')['responses'] if r['id']==rid)['final_mark'],9)
        revise('operator','appeal',{'reason':'Candidate requests criterion reconsideration'})
        reviews()
        revise('moderator2','resolve_appeal',{'mark':8,'reason':'New moderation agrees with fresh reviews','feedback':'Appeal resolved with revised award'})
        revise('release','release',{})
        final=next(r for r in get_state('release')['responses'] if r['id']==rid)
        self.assertEqual((final['final_mark'],final['cycle'],final['status']),(8,1,'released'))
        report_actors={}
        for actor in sessions:
            for kind in get_state(actor)['report_kinds']:
                report_actors.setdefault(kind,actor)
        self.assertTrue({'summary','criterion','release_history'}<=set(report_actors))
        for kind,actor in report_actors.items():
            if kind.startswith('academic_'): continue  # plan-specific matrix is covered separately
            for fmt in ('csv','xlsx','pdf','json'):
                response=self.call(f'/api/report?kind={kind}&format={fmt}&course_id={cid}',cookie=sessions[actor][0])
                self.assertEqual(response['status'],200,(kind,fmt,response['body'][:150]))
                self.assertTrue(response['body'])
        self.assertTrue(post('auditor','audit_verify',{})['valid'])
    def test_real_http_cookie_and_csrf_roundtrip(self):
        import threading,urllib.request,http.cookiejar
        from wsgiref.simple_server import make_server,WSGIRequestHandler
        class Quiet(WSGIRequestHandler):
            def log_message(self,*args): pass
        server=make_server('127.0.0.1',0,self.app,handler_class=Quiet)
        thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
        opener=urllib.request.build_opener(urllib.request.ProxyHandler({}),urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))
        base='http://127.0.0.1:'+str(server.server_port)
        try:
            request=urllib.request.Request(base+'/api/login',data=json.dumps({'username':'rootadmin','password':'Secure-Test-2026!'}).encode(),headers={'Content-Type':'application/json'})
            with opener.open(request,timeout=5) as response: logged=json.load(response)
            with opener.open(base+'/api/state',timeout=5) as response: state=json.load(response)
            self.assertEqual(state['user']['username'],'rootadmin')
            request=urllib.request.Request(base+'/api/course_create',data=b'{"code":"HTTP","title":"Real transport"}',headers={'Content-Type':'application/json','X-CSRF-Token':logged['csrf']})
            with opener.open(request,timeout=5) as response:self.assertIn('id',json.load(response))
        finally:server.shutdown();server.server_close();thread.join(timeout=2)
    def test_cookie_flags(self):
        r=self.call('/api/login','POST',{'username':'rootadmin','password':'Secure-Test-2026!'}); cookie=r['headers']['Set-Cookie']; self.assertIn('HttpOnly',cookie); self.assertIn('SameSite=Strict',cookie)
if __name__=='__main__': unittest.main()
