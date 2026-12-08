import base64
import copy
import io
import json
import math
from pathlib import Path
import sqlite3
import tempfile
import unittest
import zipfile
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from unittest.mock import patch
from certigrade import curriculum as c, retrieval as r, engine
from certigrade.service import Service, AppError
from tests.test_service import PASSWORD, PACKAGE
from tests.test_engine import package
from tests.test_retrieval import PIN, Embeddings, hybrid_package


class CurriculumTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.base=tempfile.TemporaryDirectory();cls.base_path=Path(cls.base.name)/'base.db';svc=Service(cls.base_path);svc.initialize()
        with svc.connect() as db:
            for sql in svc._schema_statements(Path(c.__file__).with_name('curriculum_schema.sql').read_text()):db.execute(sql)
        admin=svc.bootstrap_admin('admin',PASSWORD);cls.cid=svc.dispatch('course_create',admin,{'code':'CU','title':'Curriculum test'})['id'];other=svc.dispatch('course_create',admin,{'code':'OTHER','title':'Other'})['id']
        cls.users={}
        for name,role in [('owner','owner'),('moderator','moderator'),('operator','operator'),('reviewer','reviewer'),('release','release'),('analyst','analyst'),('auditor','auditor'),('outsider','moderator')]:
            uid=svc.dispatch('user_create',admin,{'username':name,'password':PASSWORD,'role':role})['id'];cls.users[name]={'id':uid,'username':name,'role':role}
            svc.dispatch('member_add',admin,{'course_id':other if name=='outsider' else cls.cid,'user_id':uid})
    @classmethod
    def tearDownClass(cls):cls.base.cleanup()
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.path=Path(self.temp.name)/'test.db'
        with sqlite3.connect(self.base_path) as source,sqlite3.connect(self.path) as target:source.backup(target)
        self.svc=Service(self.path)
    def tearDown(self):self.temp.cleanup()
    def act(self,name,who='owner',**data):
        if name in c.LONG_ACTIONS:return c.execute(self.svc,self.users[who],name,data)
        with self.svc._tx() as db:return c.action(self.svc,db,self.svc._user(db,self.users[who]),name,data)
    def upload(self,**overrides):
        data={'course_id':self.cid,'source_key':'NOTES','title':'Transactions','version_label':'v1','filename':'notes.txt',
              'content_base64':base64.b64encode(b'Atomicity means all or nothing. Isolation hides intermediate changes. Durability retains committed changes.').decode(),
              'rights_basis':'institution_owned','rights_reference':'Faculty authored for this laboratory','rights_confirmed':True,
              'access_class':'course','effective_from':'2026-01-01','effective_until':'2026-12-31'}
        data.update(overrides);return self.act('curriculum_upload',**data)['id']
    def state(self,who='owner'):
        with self.svc._tx(read_only=True) as db:return c.state(self.svc,db,self.users[who])['curriculum']
    def approve(self,sid):return self.act('curriculum_source_approve','moderator',source_id=sid,rights_checked=True,original_and_chunks_checked=True,reason='All original pages and rights verified')
    def gold_config(self,sid,**overrides):
        source=next(s for s in self.state()['sources'] if s['id']==sid)
        result={'queries':[{'id':'G1','query':'Atomicity all or nothing','relevance':{x['chunk_key']:3 for x in source['chunks']}}],
                'retrieval':{'mode':'bm25','top_k':5},'thresholds':{'min_recall':.8,'min_mrr':.8,'min_ndcg':.8,'min_queries':1},'judgments_complete':True}
        result.update(overrides);return result
    def gate(self,sid,config=None):
        gid=self.act('curriculum_gold_save',source_id=sid,version_label='gold1',config=config or self.gold_config(sid))['id']
        self.act('curriculum_gold_approve','moderator',source_id=sid,gold_id=gid,reason='Expert relevance judged across complete source')
        return self.act('curriculum_gold_run',source_id=sid)
    def active_source(self,**overrides):
        sid=self.upload(**overrides);self.approve(sid);self.assertTrue(self.gate(sid)['passed']);self.act('curriculum_source_status',source_id=sid,status='active',reason='Gate passed',expected_event_id=0);return sid
    def binding(self,sid,**overrides):
        data={'exam_date':'2026-09-01','curriculum':{'assessment_key':'IA1-Q1','sources':[{'source_id':sid,'chunk_keys':['C0001']}]}};data.update(overrides)
        with self.svc._tx() as db:return c.prepare_bound_package(self.svc,db,self.users['owner'],data,self.cid)
    def test_upload_anchors_and_hashes(self):
        sid=self.upload();row=self.state()['sources'][0];self.assertEqual(row['status'],'draft');self.assertEqual(row['chunks'][0]['anchor'],'text:1')
        with self.svc._tx() as db:c._check_source(c._source(self.svc,db,self.users['owner'],sid),c._chunks(db,sid))
    def test_upload_rights_must_be_explicit(self):
        with self.assertRaisesRegex(AppError,'authority'):self.upload(rights_confirmed=False)
    def test_upload_wrong_role_and_course(self):
        data={'source_id':1}
        with self.assertRaises(AppError):self.act('curriculum_upload','operator',**data)
        sid=self.upload()
        with self.assertRaises(AppError):self.act('curriculum_source_approve','outsider',source_id=sid)
    def test_filename_path_and_invalid_base64_rejected(self):
        for v in ({'filename':'../n.txt'},{'filename':'C:\\n.txt'},{'content_base64':'!invalid'},{'content_base64':''}):
            with self.subTest(v=v),self.assertRaises(AppError):self.upload(**v)
    def test_source_interval_validation(self):
        for value in ['2025-12-31','not-date']:
            with self.assertRaises(AppError):self.upload(effective_until=value)
    def test_source_version_is_unique(self):
        self.upload()
        with self.assertRaises(AppError):self.upload()
    def test_source_original_and_chunks_immutable(self):
        sid=self.upload()
        for sql in ('UPDATE curriculum_sources SET title="changed" WHERE id=?','DELETE FROM curriculum_sources WHERE id=?','UPDATE curriculum_chunks SET text="wrong" WHERE source_id=?'):
            with self.subTest(sql=sql),self.assertRaises(AppError),self.svc._tx() as db:db.execute(sql,(sid,))
    def test_approval_requires_two_confirmations(self):
        sid=self.upload()
        with self.assertRaises(AppError):self.act('curriculum_source_approve','moderator',source_id=sid,rights_checked=True,original_and_chunks_checked=False,reason='Bad')
        self.approve(sid);self.assertEqual(self.state()['sources'][0]['status'],'approved')
    def test_cannot_activate_without_gate(self):
        sid=self.upload();self.approve(sid)
        with self.assertRaisesRegex(AppError,'gold'):self.act('curriculum_source_status',source_id=sid,status='active',reason='Missing test',expected_event_id=0)
    def test_approved_gate_and_activation(self):
        sid=self.active_source();self.assertEqual(self.state()['sources'][0]['status'],'active');self.assertEqual(self.binding(sid)['evidence'][0]['id'],f'S{sid}_C0001')
    def test_gold_needs_every_chunk_label(self):
        sid=self.upload();cfg=self.gold_config(sid);cfg['queries'][0]['relevance']={}
        with self.assertRaises(AppError):self.act('curriculum_gold_save',source_id=sid,version_label='g',config=cfg)
    def test_gold_no_positive_labels_rejected(self):
        sid=self.upload();cfg=self.gold_config(sid);cfg['queries'][0]['relevance']['C0001']=0
        with self.assertRaises(AppError):self.act('curriculum_gold_save',source_id=sid,version_label='g',config=cfg)
    def test_gold_boolean_relevance_rejected(self):
        sid=self.upload();cfg=self.gold_config(sid);cfg['queries'][0]['relevance']['C0001']=True
        with self.assertRaises(AppError):self.act('curriculum_gold_save',source_id=sid,version_label='g',config=cfg)
    def test_gold_completion_confirmation_required(self):
        sid=self.upload();cfg=self.gold_config(sid,judgments_complete=False)
        with self.assertRaises(AppError):self.act('curriculum_gold_save',source_id=sid,version_label='g',config=cfg)
    def test_new_gold_invalidates_active_gate(self):
        sid=self.active_source();self.act('curriculum_gold_save',source_id=sid,version_label='gold2',config=self.gold_config(sid))
        self.assertEqual(self.state()['sources'][0]['status'],'gate_pending')
        with self.assertRaises(AppError):self.binding(sid)
    def test_new_passed_source_gate_needs_explicit_reactivation(self):
        sid=self.active_source();first=next(s for s in self.state()['sources'] if s['id']==sid);self.assertTrue(self.act('curriculum_gold_run',source_id=sid)['passed'])
        self.assertEqual(next(s for s in self.state()['sources'] if s['id']==sid)['status'],'gate_pending')
        with self.assertRaises(AppError):self.binding(sid)
        self.act('curriculum_source_status',source_id=sid,status='active',reason='Reactivation binds latest passed run',expected_event_id=first['event_id'])
        self.assertEqual(next(s for s in self.state()['sources'] if s['id']==sid)['status'],'active')
    def test_late_pass_cannot_auto_reactivate_overlapping_source_version(self):
        first=self.active_source();gid=self.act('curriculum_gold_save',source_id=first,version_label='gold2',config=self.gold_config(first))['id']
        second=self.active_source(version_label='v2');self.act('curriculum_gold_approve','moderator',source_id=first,gold_id=gid,reason='New complete pool independently approved')
        self.assertTrue(self.act('curriculum_gold_run',source_id=first)['passed']);by_id={row['id']:row for row in self.state()['sources']}
        self.assertEqual(by_id[first]['status'],'gate_pending');self.assertEqual(by_id[second]['status'],'active')
        with self.assertRaisesRegex(AppError,'overlapping'):self.act('curriculum_source_status',source_id=first,status='active',reason='Must not bypass overlapping active version',expected_event_id=by_id[first]['event_id'])
    def test_failed_gold_not_activated(self):
        sid=self.upload();self.approve(sid);cfg=self.gold_config(sid);cfg['queries'][0]['query']='unrelated geology glacier';result=self.gate(sid,cfg)
        self.assertFalse(result['passed']);self.assertEqual(result['metrics']['ndcg'],0)
    def test_failed_model_dependency_retained_without_metrics(self):
        sid=self.upload();self.approve(sid)
        with patch.object(engine,'retrieve',side_effect=ValueError('Model unavailable')):result=self.gate(sid)
        self.assertFalse(result['passed']);self.assertIsNone(result['metrics']['ndcg']);self.assertEqual(len(self.state()['sources'][0]['runs']),1)
    def test_effective_interval_and_suspension_binding(self):
        sid=self.active_source()
        with self.assertRaises(AppError):self.binding(sid,exam_date='2027-01-01')
        event=self.state()['sources'][0]['event_id'];self.act('curriculum_source_status',source_id=sid,status='suspended',reason='Rights investigation',expected_event_id=event)
        with self.assertRaises(AppError):self.binding(sid)
    def test_overlapping_active_versions_rejected(self):
        self.active_source();sid=self.upload(version_label='v2');self.approve(sid);self.gate(sid)
        with self.assertRaisesRegex(AppError,'overlapping'):self.act('curriculum_source_status',source_id=sid,status='active',reason='Conflicting interval',expected_event_id=0)
    def test_nonoverlapping_versions_can_both_be_active(self):
        self.active_source(effective_until='2026-06-30');sid=self.upload(version_label='v2',effective_from='2026-07-01');self.approve(sid);self.gate(sid)
        self.act('curriculum_source_status',source_id=sid,status='active',reason='Next valid interval',expected_event_id=0)
        self.assertEqual([s['status'] for s in self.state()['sources']],['active','active'])
    def test_stale_lifecycle_event_rejected(self):
        sid=self.active_source()
        with self.assertRaises(AppError):self.act('curriculum_source_status',source_id=sid,status='suspended',reason='Stale form',expected_event_id=0)
    def test_restricted_source_redacts_content(self):
        sid=self.upload(access_class='faculty_restricted');analyst=self.state('analyst')['sources'][0]
        self.assertNotIn('text',analyst['chunks'][0]);self.assertFalse(analyst['can_download'])
        with self.assertRaises(AppError):self.act('curriculum_download','analyst',source_id=sid)
    def test_restricted_source_cannot_enter_general_package(self):
        sid=self.active_source(access_class='faculty_restricted')
        with self.assertRaisesRegex(AppError,'Restricted'):self.binding(sid)
    def test_download_returns_exact_original(self):
        sid=self.upload();r=self.act('curriculum_download',source_id=sid);self.assertIn(b'Atomicity',base64.b64decode(r['content_base64']))
    def test_binding_tamper_and_duplicate_chunks_rejected(self):
        sid=self.active_source();p=self.binding(sid);p['evidence'][0]['text']='forged'
        with self.assertRaises(AppError),self.svc._tx() as db:c.validate_package_sources(self.svc,db,self.users['owner'],p,self.cid)
        with self.assertRaises(AppError):self.binding(sid,curriculum={'assessment_key':'Q1','sources':[{'source_id':sid,'chunk_keys':['C0001','C0001']}]})
    def test_gold_metrics_hand_calculation(self):
        m=c.retrieval_metrics(['B','A'],{'A':3,'B':0,'C':1},2);self.assertEqual(m['recall'],.5);self.assertEqual(m['mrr'],.5)
        self.assertAlmostEqual(m['ndcg'],(7/math.log2(3))/(7+1/math.log2(3)))
    def test_gold_unknown_or_unlabelled_metric_refused(self):
        for ranking,gold in [(['A'],{}),(['B'],{'A':1}),(['A','A'],{'A':1})]:
            with self.assertRaises(ValueError):c.retrieval_metrics(ranking,gold,2)
    def test_docx_extraction_real_paragraph_anchors(self):
        b=io.BytesIO()
        with zipfile.ZipFile(b,'w') as z:z.writestr('word/document.xml','<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"><w:body><w:p><w:r><w:t>Atomicity evidence.</w:t></w:r></w:p></w:body></w:document>')
        fmt,segments,meta=c._parse_document(b.getvalue(),'source.docx');self.assertEqual(fmt,'docx');self.assertEqual(segments,[('paragraph:1','Atomicity evidence.')]);self.assertFalse(meta['ocr_used'])
    def test_docx_entity_and_bad_archive_rejected(self):
        b=io.BytesIO()
        with zipfile.ZipFile(b,'w') as z:z.writestr('word/document.xml','<!DOCTYPE test><document/>')
        for raw in (b.getvalue(),b'not a zip'):
            with self.assertRaises(AppError):c._parse_document(raw,'source.docx')
    def test_chunks_preserve_exact_character_offsets(self):
        text='word '*1200;rows=c.chunk_segments([('page:1',text)])
        for row in rows:self.assertEqual(row['text'],text[row['start_offset']:row['end_offset']])
    def test_curriculum_reports_permissions_and_audit(self):
        self.active_source()
        with self.svc._tx() as db:
            before=db.execute('SELECT count(*) FROM audit').fetchone()[0]
            report=c.report(self.svc,db,self.users['auditor'],{'kind':'curriculum_retrieval_tests','course_id':self.cid})
            self.assertEqual(report['rows'][0]['ndcg'],1);self.assertEqual(db.execute('SELECT count(*) FROM audit').fetchone()[0],before+1)
        with self.assertRaises(AppError),self.svc._tx() as db:c.report(self.svc,db,self.users['operator'],{'kind':'curriculum_retrieval_tests'})
    def saved_package(self,sid,version='v1',sources=None):
        body={**copy.deepcopy(PACKAGE),'course_id':self.cid,'version_label':version,'curriculum':{'assessment_key':'IA1-Q1','sources':sources or [{'source_id':sid,'chunk_keys':['C0001']}]}}
        pid=self.svc.dispatch('package_save',self.users['owner'],body)['id']
        self.svc.dispatch('package_approve',self.users['moderator'],{'package_id':pid})
        return pid
    def package_gate(self,pid,config=None,version='pg1'):
        with self.svc._tx() as db:content=json.loads(db.execute('SELECT data FROM packages WHERE id=?',(pid,)).fetchone()[0])
        config=config or {'queries':[{'id':'PG1','query':'Atomicity all or nothing','relevance':{e['id']:3 for e in content['evidence']}}],'retrieval':content['retrieval'],'thresholds':{'min_recall':.8,'min_mrr':.8,'min_ndcg':.8,'min_queries':1},'judgments_complete':True}
        gid=self.act('curriculum_package_gold_save',package_id=pid,version_label=version,config=config)['id']
        self.act('curriculum_package_gold_approve','moderator',package_id=pid,gold_id=gid,reason='Complete combined pool independently judged')
        return self.act('curriculum_package_gold_run',package_id=pid)
    def activate_package(self,pid,expected=0):
        return self.act('curriculum_package_activate','moderator',package_id=pid,status='active',reason='Passed independent source and combined package gates',expected_activation_id=expected)
    def test_service_package_save_preserves_anchored_whitespace(self):
        sid=self.active_source(content_base64=base64.b64encode(b' Atomicity all or nothing.  ').decode());pid=self.saved_package(sid)
        with self.svc._tx() as db:
            content=json.loads(db.execute('SELECT data FROM packages WHERE id=?',(pid,)).fetchone()[0]);self.assertEqual(content['evidence'][0]['text'],' Atomicity all or nothing.  ')
    def test_package_retrieval_must_match_gold_configuration(self):
        sid=self.active_source()
        with self.assertRaisesRegex(AppError,'configuration'):self.binding(sid,retrieval={'mode':'bm25','top_k':2})
        self.assertEqual(self.binding(sid)['retrieval'],{'mode':'bm25','top_k':5})
    def test_package_activation_needs_combined_gold(self):
        sid=self.active_source();pid=self.saved_package(sid)
        with self.assertRaisesRegex(AppError,'combined-package'):self.activate_package(pid)
    def test_package_combined_gold_and_active_submit(self):
        sid=self.active_source();pid=self.saved_package(sid);self.assertTrue(self.package_gate(pid)['passed']);self.activate_package(pid)
        result=self.svc.dispatch('submit',self.users['operator'],{'package_id':pid,'candidate_code':'C001','answer':'Atomicity means all or nothing','source_type':'typed','idempotency_key':'curriculum-student-C001'})
        self.assertGreater(result['id'],0)
    def test_only_one_active_package_per_assessment_key(self):
        sid=self.active_source();p1=self.saved_package(sid);p2=self.saved_package(sid,'v2');self.package_gate(p1);self.package_gate(p2);a1=self.activate_package(p1);self.activate_package(p2,a1['id'])
        with self.svc._tx() as db:
            with self.assertRaises(AppError):c.guard_active_package(self.svc,db,db.execute('SELECT * FROM packages WHERE id=?',(p1,)).fetchone())
            c.guard_active_package(self.svc,db,db.execute('SELECT * FROM packages WHERE id=?',(p2,)).fetchone())
            self.assertEqual(db.execute('SELECT status FROM packages WHERE id=?',(p1,)).fetchone()[0],'approved')
    def test_package_gold_new_version_blocks_existing_activation(self):
        sid=self.active_source();pid=self.saved_package(sid);self.package_gate(pid);self.activate_package(pid)
        with self.svc._tx() as db:config=json.loads(c._latest_package_gold(db,pid)['config_json'])
        self.act('curriculum_package_gold_save',package_id=pid,version_label='pg2',config=config)
        with self.assertRaises(AppError),self.svc._tx() as db:c.guard_active_package(self.svc,db,db.execute('SELECT * FROM packages WHERE id=?',(pid,)).fetchone())
    def test_state_flags_stale_package_activation_and_reactivation_restores_work(self):
        sid=self.active_source();pid=self.saved_package(sid);self.package_gate(pid);activation=self.activate_package(pid)
        row=next(g for g in self.state()['package_gates'] if g['package_id']==pid);self.assertTrue(row['active_for_new_work'])
        self.assertTrue(self.act('curriculum_package_gold_run',package_id=pid)['passed']);row=next(g for g in self.state()['package_gates'] if g['package_id']==pid)
        self.assertFalse(row['active_for_new_work']);self.assertIn('reactivate',row['execution_block_reason'])
        self.activate_package(pid,activation['id']);self.assertTrue(next(g for g in self.state()['package_gates'] if g['package_id']==pid)['active_for_new_work'])
    def test_archived_governed_package_never_remains_executable(self):
        sid=self.active_source();pid=self.saved_package(sid);self.package_gate(pid);self.activate_package(pid)
        self.svc.dispatch('package_archive',self.users['owner'],{'package_id':pid})
        row=next(g for g in self.state()['package_gates'] if g['package_id']==pid);self.assertFalse(row['active_for_new_work']);self.assertIn('not approved',row['execution_block_reason'])
    def test_package_gold_labels_all_combined_pool_ids(self):
        s1=self.active_source();s2=self.active_source(source_key='OTHER-NOTES');pid=self.saved_package(s1,sources=[{'source_id':s1,'chunk_keys':['C0001']},{'source_id':s2,'chunk_keys':['C0001']}])
        cfg=self.gold_config(s1);cfg['queries'][0]['relevance']={f'S{s1}_C0001':3}
        with self.assertRaisesRegex(AppError,'every'):self.act('curriculum_package_gold_save',package_id=pid,version_label='pg1',config=cfg)
        self.assertTrue(self.package_gate(pid)['passed'])
    def test_package_gold_failed_query_prevents_activation(self):
        sid=self.active_source();pid=self.saved_package(sid);cfg=self.gold_config(sid);cfg['queries'][0]={'id':'PG1','query':'unrelated glacier','relevance':{f'S{sid}_C0001':3}}
        self.assertFalse(self.package_gate(pid,cfg)['passed'])
        with self.assertRaises(AppError):self.activate_package(pid)
    def test_package_gold_model_failure_retained_without_metric(self):
        sid=self.active_source();pid=self.saved_package(sid)
        with patch.object(engine,'retrieve',side_effect=ValueError('Offline model')):result=self.package_gate(pid)
        self.assertIsNone(result['metrics']['ndcg']);self.assertFalse(result['passed'])
    def test_package_gate_report_contains_all_types(self):
        sid=self.active_source();pid=self.saved_package(sid);self.package_gate(pid)
        with self.svc._tx() as db:report=c.report(self.svc,db,self.users['auditor'],{'kind':'curriculum_retrieval_tests','course_id':self.cid})
        self.assertEqual({r['entity_type'] for r in report['rows']},{'source','package'})
    def test_real_pdf_text_extraction(self):
        from reportlab.pdfgen.canvas import Canvas
        b=io.BytesIO();canvas=Canvas(b);canvas.drawString(50,800,'Atomicity means all or nothing.');canvas.save()
        fmt,segments,parser=c._parse_document(b.getvalue(),'source.pdf');self.assertEqual(fmt,'pdf');self.assertEqual(segments[0][0],'page:1');self.assertIn('Atomicity',segments[0][1]);self.assertFalse(parser['ocr_used'])
    def test_real_http_curriculum_binding_gates_role_denials_and_all_export_formats(self):
        from certigrade.web import Application
        from wsgiref.simple_server import make_server,WSGIRequestHandler
        import urllib.request,urllib.error,http.cookiejar
        class Quiet(WSGIRequestHandler):
            def log_message(self,*args):pass
        app=Application(str(self.path));server=make_server('127.0.0.1',0,app,handler_class=Quiet);thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
        origin='http://127.0.0.1:'+str(server.server_port);sessions={}
        def call(who,action,data=None,expect=200,csrf=True):
            opener,token=sessions[who];headers={'Content-Type':'application/json'}
            if csrf:headers['X-CSRF-Token']=token
            request=urllib.request.Request(origin+'/api/'+action,data=json.dumps(data).encode() if data is not None else None,headers=headers)
            try:
                with opener.open(request,timeout=10) as response:code,body=response.status,response.read()
            except urllib.error.HTTPError as exc:code,body=exc.code,exc.read()
            self.assertEqual(code,expect,(action,body[:200]));return json.loads(body) if body[:1] in (b'{',b'[') else body
        try:
            for who in ('owner','moderator','operator','auditor','outsider'):
                opener=urllib.request.build_opener(urllib.request.ProxyHandler({}),urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()));sessions[who]=(opener,'')
                logged=call(who,'login',{'username':who,'password':PASSWORD});sessions[who]=(opener,logged['csrf'])
            payload={'course_id':self.cid,'source_key':'HTTP-SOURCE','title':'Atomicity HTTP fixture','version_label':'v1','filename':'source.txt','content_base64':base64.b64encode(b' Atomicity means all or nothing. ').decode(),'rights_basis':'institution_owned','rights_reference':'Synthetic local HTTP fixture','rights_confirmed':True,'access_class':'course','effective_from':'2026-01-01','effective_until':'2026-12-31'}
            call('owner','curriculum_upload',payload,expect=403,csrf=False);sid=call('owner','curriculum_upload',payload)['id']
            call('outsider','curriculum_download',{'source_id':sid},expect=403)
            call('moderator','curriculum_source_approve',{'source_id':sid,'rights_checked':True,'original_and_chunks_checked':True,'reason':'Synthetic original and chunks checked'})
            cfg=self.gold_config(sid);gid=call('owner','curriculum_gold_save',{'source_id':sid,'version_label':'g1','config':cfg})['id']
            call('moderator','curriculum_gold_approve',{'source_id':sid,'gold_id':gid,'reason':'Synthetic complete judgments checked'});self.assertTrue(call('owner','curriculum_gold_run',{'source_id':sid})['passed'])
            call('owner','curriculum_source_status',{'source_id':sid,'status':'active','expected_event_id':0,'reason':'Passed exact gold run'})
            preview=call('owner','curriculum_bind_preview',{'course_id':self.cid,'exam_date':'2026-09-01','curriculum':{'assessment_key':'HTTP-Q1','sources':[{'source_id':sid,'chunk_keys':['C0001']}]}})
            body={**copy.deepcopy(PACKAGE),'course_id':self.cid,'evidence':[],'curriculum':preview['curriculum'],'retrieval':preview['retrieval']};pid=call('owner','package_save',body)['id']
            saved=next(p for p in call('owner','state')['packages'] if p['id']==pid);self.assertEqual(saved['data']['evidence'],preview['evidence'])
            call('moderator','package_approve',{'package_id':pid});cfg['queries'][0]['relevance']={f'S{sid}_C0001':3}
            gid=call('owner','curriculum_package_gold_save',{'package_id':pid,'version_label':'pg1','config':cfg})['id'];call('moderator','curriculum_package_gold_approve',{'package_id':pid,'gold_id':gid,'reason':'Actual combined pool independently checked'})
            self.assertTrue(call('owner','curriculum_package_gold_run',{'package_id':pid})['passed']);call('moderator','curriculum_package_activate',{'package_id':pid,'status':'active','expected_activation_id':0,'reason':'Activate passed exact package'})
            self.assertGreater(call('operator','submit',{'package_id':pid,'candidate_code':'HTTP-C1','answer':'Atomicity all or nothing','source_type':'typed','idempotency_key':'http-c1'})['id'],0)
            for kind in ('curriculum_register','curriculum_retrieval_tests'):
                for fmt in ('json','csv','xlsx','pdf'):
                    result=call('auditor',f'report?kind={kind}&course_id={self.cid}&format={fmt}');self.assertTrue(result)
            call('operator','report?kind=curriculum_retrieval_tests&format=json',expect=403)
            call('owner','curriculum_gold_run',{'source_id':sid});call('operator','submit',{'package_id':pid,'candidate_code':'HTTP-C2','answer':'Atomicity all or nothing','source_type':'typed','idempotency_key':'http-c2'},expect=409)
        finally:server.shutdown();server.server_close();thread.join(timeout=2)
    def test_legacy_package_guard_does_not_require_activation(self):
        with self.svc._tx() as db:c.guard_active_package(self.svc,db,{'id':1,'course_id':self.cid,'data':json.dumps(PACKAGE)})


class RerankingTests(unittest.TestCase):
    def pool(self):
        p=package();p['retrieval']={'mode':'bm25','top_k':2,'candidate_k':100,'mmr':{'enabled':True,'lambda':.3},'reranker':{'mode':'lexical'}}
        p['evidence']=[{'id':str(i),'text':text,'title':'Synthetic','effective_date':'2026-01-01'} for i,text in enumerate(['atomicity transactions all or nothing','atomicity transactions all or nothing','atomicity isolation durability'])]
        return p
    def test_dense_mode_genuine_and_pinned(self):
        p=hybrid_package();p['retrieval']['mode']='dense';result=engine.retrieve(p,embedding_provider=Embeddings());self.assertEqual(result['method'],'dense-cosine-only-v1')
    def test_mmr_diversity_and_deterministic_tie(self):
        sources=[{'id':'A','text':'same identical'},{'id':'B','text':'same identical'},{'id':'C','text':'other different'}]
        selected,_=r.mmr_select(sources,{'A':1.,'B':1.,'C':.9},2,.3);self.assertEqual(selected,['A','C'])
    def test_postprocessing_replay_without_network(self):
        p=self.pool();first=engine.retrieve(p)
        with patch.object(r,'OllamaReranker',side_effect=AssertionError('No network')):again=engine.retrieve(p,saved_postprocessing=first['postprocessing'])
        self.assertEqual(first,again)
    def test_postprocessing_trace_tamper_detected(self):
        p=self.pool();first=engine.retrieve(p);trace=copy.deepcopy(first['postprocessing']);trace['mode']='ollama'
        with self.assertRaises(ValueError):engine.retrieve(p,saved_postprocessing=trace)
    def test_config_rejects_bad_mmr_and_reranker(self):
        for entry in [{'mmr':{'enabled':True,'lambda':float('nan')}},{'mmr':{'enabled':'yes'}},{'reranker':{'mode':'ollama','model':'m','expected_digest':'bad'}},{'candidate_k':0}]:
            p=package();p['retrieval']=entry
            with self.assertRaises(ValueError):r.validate_options(p)
    def test_pinned_ollama_reranker_adapter_called(self):
        p=self.pool();p['retrieval']['reranker']={'mode':'ollama','model':'rank:test','expected_digest':PIN}
        class Rank:
            metadata={'model':'rank:test','model_digest':PIN}
            def rank(self,query,docs):return {'scores':[{'id':d['id'],'score':.9,'reason':'Synthetic controlled provider'} for d in docs]}
        result=engine.retrieve(p,reranker_provider=Rank());self.assertEqual(result['postprocessing']['model_digest'],PIN)
    def test_reranker_bad_ids_and_scores_rejected(self):
        sources=[{'id':'A','text':'text'}]
        for row in [{'id':{},'score':1,'reason':'x'},{'id':'A','score':math.nan,'reason':'x'},{'id':'B','score':1,'reason':'x'}]:
            with self.assertRaises(ValueError):r._validate_reranks({'scores':[row]},sources)
    def test_effective_end_filters_bm25_and_dense(self):
        p=hybrid_package();p['evidence'][0]['effective_until']='2026-01-01';eligible,excluded=r.eligible_evidence(p);self.assertFalse(eligible);self.assertEqual(excluded[0]['reason'],'effective_before_exam')


if __name__=='__main__':unittest.main()


class RerankerHTTPTests(unittest.TestCase):
    def setUp(self):
        self.calls=[];self.drift=False;outer=self
        class Handler(BaseHTTPRequestHandler):
            def log_message(self,*args): pass
            def reply(self,value):
                raw=json.dumps(value).encode();self.send_response(200);self.send_header('Content-Type','application/json');self.send_header('Content-Length',str(len(raw)));self.end_headers();self.wfile.write(raw)
            def do_GET(self):
                outer.calls.append(('GET',self.path,None));self.reply({'models':[{'name':'rerank:test','digest':'b'*64 if outer.drift and any(c[0]=='POST' for c in outer.calls) else PIN}]})
            def do_POST(self):
                payload=json.loads(self.rfile.read(int(self.headers['Content-Length'])));outer.calls.append(('POST',self.path,payload));request=json.loads(payload['messages'][1]['content'])
                result={'scores':[{'id':d['id'],'score':.75,'reason':'Synthetic HTTP protocol fixture relevance'} for d in request['documents']]}
                self.reply({'model':'rerank:test','done':True,'message':{'role':'assistant','content':json.dumps(result)}})
        self.server=ThreadingHTTPServer(('127.0.0.1',0),Handler);self.thread=threading.Thread(target=self.server.serve_forever,daemon=True);self.thread.start();self.url='http://127.0.0.1:'+str(self.server.server_port)
    def tearDown(self):self.server.shutdown();self.server.server_close();self.thread.join()
    def test_real_reranker_http_batches_pins_and_schema(self):
        client=r.OllamaReranker('rerank:test',PIN,self.url,1);result=client.rank('Atomicity',[{'id':str(n),'text':'All or nothing'} for n in range(9)])
        self.assertEqual(len(result['scores']),9);posts=[c[2] for c in self.calls if c[0]=='POST'];self.assertEqual([len(json.loads(p['messages'][1]['content'])['documents']) for p in posts],[8,1])
        self.assertTrue(all(p['format']==r.RERANK_SCHEMA for p in posts));self.assertEqual(self.calls[-1][:2],('GET','/api/tags'))
    def test_exact_batch_count_matches_actual_requests_for_long_and_escaped_text(self):
        for text in ('x'*20000,'"'*20000):
            with self.subTest(text_kind='escaped' if text.startswith('"') else 'plain'):
                p=package();p['criteria']=p['criteria'][:1];p['retrieval']={'mode':'bm25','reranker':{'mode':'ollama','model':'rerank:test','expected_digest':PIN}}
                cid=p['criteria'][0]['id'];docs=[{'id':str(n),'text':text} for n in range(5)];retrieved={'criteria':{cid:{'sources':docs}}}
                expected=r.reranker_call_count(p,retrieved);query=' '.join([p['question'],p['criteria'][0]['label']]+p['criteria'][0]['concepts'])
                self.calls.clear();client=r.OllamaReranker('rerank:test',PIN,self.url,1);client.rank(query,docs)
                posts=[call[2] for call in self.calls if call[0]=='POST'];self.assertEqual(expected,len(posts));self.assertGreater(expected,1)
                for post in posts:self.assertLessEqual(len(post['messages'][1]['content']),48000)
    def test_empty_pool_counts_no_reranker_generation(self):
        p=package();p['retrieval']={'reranker':{'mode':'ollama','model':'rerank:test','expected_digest':PIN}}
        self.assertEqual(r.reranker_call_count(p,{'criteria':{c['id']:{'sources':[]} for c in p['criteria']}}),0)
    def test_actual_adapter_rejects_pin_drift(self):
        client=r.OllamaReranker('rerank:test',PIN,self.url,1);self.drift=True
        with self.assertRaisesRegex(ValueError,'digest'):client.rank('Atomicity',[{'id':'A','text':'All or nothing'}])
