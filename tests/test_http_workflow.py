"""Exercise real HTTP roles, cookies, CSRF, release/appeal and downloads.

This is transport/API integration evidence, not browser rendering evidence.
"""
import http.cookiejar
import json
from pathlib import Path
import tempfile
import threading
import unittest
import urllib.error
import urllib.request
from wsgiref.simple_server import make_server,WSGIRequestHandler
from certigrade.demo import seed_demo
from certigrade.engine import evaluate
from certigrade.service import REPORT_KINDS,REPORT_ROLES
from certigrade.web import Application

class Quiet(WSGIRequestHandler):
    def log_message(self,*args): pass

class HTTPWorkflowTests(unittest.TestCase):
    def test_release_appeal_reports_and_role_matrix_over_http(self):
        with tempfile.TemporaryDirectory() as td:
            app=Application(str(Path(td)/'http.sqlite3'))
            app.service.initialize();credentials=seed_demo(app.service)
            server=make_server('127.0.0.1',0,app,handler_class=Quiet)
            thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
            base='http://127.0.0.1:'+str(server.server_port)
            clients={}; tokens={}
            def request(name,path,payload=None):
                headers={'Content-Type':'application/json','X-CSRF-Token':tokens.get(name,'')}
                req=urllib.request.Request(base+path,headers=headers,
                    data=None if payload is None else json.dumps(payload).encode())
                try:
                    with clients[name].open(req,timeout=10) as r:return r.status,dict(r.headers),r.read()
                except urllib.error.HTTPError as e:return e.code,dict(e.headers),e.read()
            def post(name,action,data):
                status,headers,body=request(name,'/api/'+action,data)
                self.assertEqual(status,200,(name,action,body))
                return json.loads(body)
            try:
                for name,account in credentials['accounts'].items():
                    clients[name]=urllib.request.build_opener(urllib.request.ProxyHandler({}),urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))
                    tokens[name]=post(name,'login',{'username':name,'password':account['password']})['csrf']
                for _ in range(5):app.service.work_one(evaluate)
                rid=json.loads(request('operator','/api/state')[2])['responses'][0]['id']
                review={'response_id':rid,'mark':7,'reason':'Independent HTTP fixture review',
                    'feedback':'Synthetic feedback','criterion_marks':[{'id':'C1','mark':2},{'id':'C2','mark':3},{'id':'C3','mark':2}]}
                self.assertEqual(request('reviewer1','/api/release',{'response_id':rid})[0],403)
                for name in ('reviewer1','reviewer2'):post(name,'review',review)
                post('moderator','adjudicate',{'response_id':rid,'mark':7,'reason':'Resolved independent HTTP reviews','feedback':'Synthetic final feedback'})
                post('release','release',{'response_id':rid})
                post('operator','appeal',{'response_id':rid,'reason':'Synthetic HTTP appeal'})
                pending=json.loads(request('release','/api/report?kind=marks&format=json')[2])
                self.assertEqual(pending['rows'],[])
                for name in ('reviewer1','reviewer2'):post(name,'review',review)
                post('moderator2','resolve_appeal',{'response_id':rid,'mark':8,'reason':'Independent second-cycle adjudication','feedback':'Revised feedback'})
                post('release','release',{'response_id':rid})
                for kind in REPORT_KINDS:
                    for name in ('admin','owner','operator','reviewer1','moderator','release','analyst','auditor'):
                        role=credentials['accounts'][name]['role']
                        with self.subTest(report=kind,role=role):
                            status,_,body=request(name,f'/api/report?kind={kind}&format=json')
                            self.assertEqual(status,200 if role in REPORT_ROLES[kind] else 403,body)
                    authorized=next(name for name,a in credentials['accounts'].items() if a['role'] in REPORT_ROLES[kind])
                    for fmt in ('csv','xlsx','pdf','json'):
                        with self.subTest(report=kind,format=fmt):
                            status,headers,body=request(authorized,f'/api/report?kind={kind}&format={fmt}&course_id={credentials["course_id"]}')
                            self.assertEqual(status,200,body[:300]);self.assertTrue(body)
                            self.assertIn('attachment',headers['Content-Disposition'])
                post('admin','member_remove',{'course_id':credentials['course_id'],
                    'user_id':json.loads(request('operator','/api/state')[2])['user']['id']})
                self.assertEqual(request('operator',f'/api/report?kind=marks&format=json&course_id={credentials["course_id"]}')[0],403)
            finally:
                server.shutdown();server.server_close();thread.join(timeout=3)

if __name__=='__main__':unittest.main()
