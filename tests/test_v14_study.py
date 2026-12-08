import copy
import json
import sqlite3
import tempfile
import unittest
from pathlib import Path
from certigrade import study
from certigrade import reports
from certigrade.service import AppError,Service
from tests import test_service as fixtures
PASSWORD=fixtures.PASSWORD

class StudyV14Tests(unittest.TestCase):
 action=fixtures.ServiceWorkflowTests.action
 submit=fixtures.ServiceWorkflowTests.submit
 review=fixtures.ServiceWorkflowTests.review
 decision=fixtures.ServiceWorkflowTests.decision
 @classmethod
 def setUpClass(cls):
  fixtures.ServiceWorkflowTests.setUpClass.__func__(cls)
  svc=Service(cls.base_path);cls.rids=[]
  def engine(p,a):return {**fixtures.fixture_engine(p,a),'analytic_mark':2,'fuzzy_mark':2}
  for i in range(3):
   rid=svc.dispatch('submit',cls.users['operator'],{'package_id':cls.pid,'candidate_code':'STUDY'+str(i),'answer':'UNIQUE_RESEARCH_ANSWER '+str(i),'source_type':'typed','idempotency_key':'study'+str(i)})['id']
   svc.dispatch('enqueue',cls.users['operator'],{'response_id':rid});svc.work_one(engine=engine)
   for name in ('reviewer1','reviewer2'):svc.dispatch('review',cls.users[name],{'response_id':rid,'mark':8,'reason':'Independent synthetic reference','feedback':'Test only','criterion_marks':[{'id':'c1','mark':4},{'id':'c2','mark':4}]})
   svc.dispatch('adjudicate',cls.users['moderator1'],{'response_id':rid,'mark':8,'reason':'Independent synthetic adjudication','feedback':'Test only'})
   svc.dispatch('release',cls.users['release'],{'response_id':rid});cls.rids.append(rid)
  for i in range(3):
   name='subject'+str(i);uid=svc.dispatch('user_create',cls.users['admin'],{'username':name,'password':PASSWORD,'role':'reviewer'})['id'];cls.users[name]={'id':uid,'username':name,'role':'reviewer'}
 @classmethod
 def tearDownClass(cls):cls.base_dir.cleanup()
 def setUp(self):
  self.temp=tempfile.TemporaryDirectory();self.path=Path(self.temp.name)/'test.db'
  with sqlite3.connect(self.base_path) as a,sqlite3.connect(self.path) as b:a.backup(b)
  self.svc=Service(self.path)
  self.config={'seed':27,'machine_target':'analytic_mark','serious_error_per_10':2,'acceptance_tolerance_per_10':.25,'purpose':'Approved synthetic study','retention_until':'2027-01-01','reference_annotation_reason':'Synthetic expert fixture'}
  self.pidstudy=self.action('study_protocol_create','owner',course_id=self.cid,title='Human factors',version_label='test-v1',approval_reference='SYNTHETIC-PROTOCOL-ONLY',consent_notice='Synthetic test participation is voluntary; test records retained.',config=self.config,cases=[{'response_id':r,'critical_reference':0,'machine_critical_detected':0} for r in self.rids])['id']
  self.action('study_protocol_approve','moderator2',protocol_id=self.pidstudy)
  self.action('study_invite','owner',protocol_id=self.pidstudy,user_ids=[self.users['subject'+str(i)]['id'] for i in range(3)])
 def tearDown(self):self.temp.cleanup()
 def consent(self,name):
  state=self.action('state',name)['study'];p=state['invitations'][0]
  return self.action('study_consent',name,protocol_id=self.pidstudy,accepted=True,protocol_sha256=p['protocol_sha256'])
 def allocate(self):
  for i in range(3):self.consent('subject'+str(i))
  return self.action('study_allocate','owner',protocol_id=self.pidstudy)
 def assignments(self,name):return self.action('state',name)['study']['assignments']
 def judge(self,name,a,stage='initial',mark=8):
  return self.action('study_judge',name,assignment_id=a['id'],stage=stage,criterion_marks=[{'id':'c1','mark':mark/2},{'id':'c2','mark':mark/2}],critical_error=0,reason='Synthetic independent rationale',intervention='independent',confidence=3)
 def finish(self,name,a):
  self.action('study_start',name,assignment_id=a['id']);self.judge(name,a)
  if a['condition']=='human_first':self.action('study_reveal',name,assignment_id=a['id'])
  return self.judge(name,a,'final')
 def test_counterbalance_every_case_condition_position_and_unique_exposure(self):
  self.assertEqual(self.allocate()['assignments'],9)
  with self.svc.connect() as db:
   for sql in ("SELECT case_id,count(DISTINCT condition) FROM study_assignments GROUP BY case_id","SELECT position,count(DISTINCT condition) FROM study_assignments GROUP BY position","SELECT participant_id,count(DISTINCT condition) FROM study_assignments GROUP BY participant_id"):
    self.assertTrue(all(r[1]==3 for r in db.execute(sql)))
 def test_allocate_requires_all_consent(self):
  self.consent('subject0')
  with self.assertRaises(AppError):self.action('study_allocate','owner',protocol_id=self.pidstudy)
 def test_consent_requires_exact_hash_and_true(self):
  with self.assertRaises(AppError):self.action('study_consent','subject0',protocol_id=self.pidstudy,accepted=True,protocol_sha256='wrong')
 def test_inviting_course_member_fails(self):
  with self.assertRaises(AppError):self.action('study_invite','owner',protocol_id=self.pidstudy,user_ids=[self.users['reviewer1']['id']])
 def test_active_study_blocks_membership(self):
  with self.assertRaises(AppError):self.action('member_add','admin',course_id=self.cid,user_id=self.users['subject0']['id'])
 def test_participant_cannot_use_core_state_reports_or_replay_to_unblind(self):
  self.allocate();state=self.action('state','subject0')
  self.assertEqual(state['responses'],[]);self.assertEqual(state['packages'],[])
  for action,data in [('replay',{'response_id':self.rids[0]}),('report',{'kind':'study_assignments'}),('report',{'kind':'research'})]:
   with self.assertRaises(AppError):self.action(action,'subject0',**data)
 def test_other_participant_assignment_is_denied(self):
  self.allocate();a=self.assignments('subject0')[0]
  with self.assertRaises(AppError):self.action('study_start','subject1',assignment_id=a['id'])
 def test_case_order_cannot_be_skipped(self):
  self.allocate();a=self.assignments('subject0')[1]
  with self.assertRaises(AppError):self.action('study_start','subject0',assignment_id=a['id'])
 def test_all_condition_machine_visibility_enforced_on_server(self):
  self.allocate()
  for i in range(3):
   who='subject'+str(i)
   for a in self.assignments(who):
    v=self.action('study_start',who,assignment_id=a['id'])
    self.assertEqual(v['machine'] is not None,a['condition']=='machine_first')
    if a['condition']!='machine_first':self.assertNotIn('model_digest',json.dumps(v))
    if a['condition']=='human_first':
     with self.assertRaises(AppError):self.action('study_reveal',who,assignment_id=a['id'])
    self.judge(who,a)
    if a['condition']=='human_first':
     v=self.action('study_reveal',who,assignment_id=a['id']);self.assertEqual(v['machine']['mark'],2)
    if a['condition']=='unaided':
     with self.assertRaises(AppError):self.action('study_reveal',who,assignment_id=a['id'])
    v=self.judge(who,a,'final');self.assertEqual(v['machine'] is not None,a['condition']!='unaided')
 def test_repeat_initial_judgment_is_rejected(self):
  self.allocate();a=self.assignments('subject0')[0];self.action('study_start','subject0',assignment_id=a['id']);self.judge('subject0',a)
  with self.assertRaises(AppError):self.judge('subject0',a)
 def test_nonfinite_and_out_of_bounds_judgment_rejected(self):
  self.allocate();a=self.assignments('subject0')[0];self.action('study_start','subject0',assignment_id=a['id'])
  for mark in (float('nan'),-1,11):
   with self.assertRaises((AppError,ValueError)):self.judge('subject0',a,mark=mark)
 def test_withdrawal_stops_tasks(self):
  self.allocate();a=self.assignments('subject0')[0];self.action('study_withdraw','subject0',protocol_id=self.pidstudy,reason='Voluntary synthetic withdrawal')
  with self.assertRaises(AppError):self.action('study_start','subject0',assignment_id=a['id'])
 def test_direct_membership_misconfiguration_fails_closed(self):
  self.allocate();a=self.assignments('subject0')[0]
  with self.svc.connect() as db:db.execute('INSERT INTO course_members VALUES(?,?)',(self.cid,self.users['subject0']['id']))
  with self.assertRaises(AppError):self.action('study_start','subject0',assignment_id=a['id'])
 def test_research_does_not_change_official_marks(self):
  self.allocate()
  for a in self.assignments('subject0'):self.finish('subject0',a)
  with self.svc.connect() as db:self.assertEqual([(r['status'],r['final_mark']) for r in db.execute('SELECT status,final_mark FROM responses')],[('released',8)]*3)
 def test_questionnaire_individual_items_and_comprehension_recorded(self):
  self.allocate()
  for a in self.assignments('subject0'):self.finish('subject0',a)
  self.action('study_feedback','subject0',protocol_id=self.pidstudy,items=[3]*9+[None],comments={'force_review':'Critical contradiction'},raw_dc_is_probability=False)
  rows=self.action('report','analyst',kind='study_feedback')['rows'];self.assertEqual(rows[0]['comprehension'],1);self.assertEqual(json.loads(rows[0]['items'])[-1],None)
 def test_auditor_never_receives_frozen_answer_content(self):
  raw=json.dumps(self.action('state','auditor')['study']);self.assertNotIn('UNIQUE_RESEARCH_ANSWER',raw)
  raw=json.dumps(self.action('report','auditor',kind='study_protocols'));self.assertNotIn('UNIQUE_RESEARCH_ANSWER',raw)
 def test_metrics_account_for_missing_and_zero_denominators(self):
  self.allocate();rows=self.action('report','analyst',kind='study_metrics')['rows']
  self.assertTrue(all(r['assigned']==3 and r['missing']==3 and r['machine_error_acceptance_rate'] is None for r in rows))
 def test_protocol_and_case_mutation_is_rejected(self):
  with self.svc.connect() as db:
   with self.assertRaises(sqlite3.IntegrityError):db.execute("UPDATE study_cases SET snapshot='{}'")
   with self.assertRaises(sqlite3.IntegrityError):db.execute("UPDATE study_protocols SET config='{}'")
 def test_second_allocation_is_rejected(self):
  self.allocate()
  with self.assertRaises(AppError):self.action('study_allocate','owner',protocol_id=self.pidstudy)

 def test_score_only_server_projection_excludes_evidence_and_uncertainty(self):
  cfg={**self.config,'display_mode':'score_only'}
  self.pidstudy=self.action('study_protocol_create','owner',course_id=self.cid,title='Score only',version_label='score-v1',approval_reference='SYNTHETIC',consent_notice='Synthetic score-only research.',config=cfg,cases=[{'response_id':r,'critical_reference':0,'machine_critical_detected':0} for r in self.rids])['id']
  self.action('study_protocol_approve','moderator2',protocol_id=self.pidstudy)
  self.action('study_invite','owner',protocol_id=self.pidstudy,user_ids=[self.users['subject'+str(i)]['id'] for i in range(3)])
  for i in range(3):
   name='subject'+str(i);p=next(p for p in self.action('state',name)['study']['invitations'] if p['id']==self.pidstudy)
   self.action('study_consent',name,protocol_id=self.pidstudy,accepted=True,protocol_sha256=p['protocol_sha256'])
  self.action('study_allocate','owner',protocol_id=self.pidstudy)
  for i in range(3):
   who='subject'+str(i)
   for a in self.assignments(who):
    v=self.action('study_start',who,assignment_id=a['id']);self.judge(who,a)
    if a['condition']=='human_first':v=self.action('study_reveal',who,assignment_id=a['id'])
    if a['condition']!='unaided':self.assertEqual(set(v['machine']),{'mark','target'})
    with self.assertRaises(AppError):self.action('study_event',who,assignment_id=a['id'],kind='evidence_open')
    self.judge(who,a,'final')
 def test_blind_condition_cannot_log_nonexistent_evidence_exposure(self):
  self.allocate()
  for i in range(3):
   who='subject'+str(i);a=self.assignments(who)[0]
   if a['condition']=='machine_first':continue
   self.action('study_start',who,assignment_id=a['id'])
   with self.assertRaises(AppError):self.action('study_event',who,assignment_id=a['id'],kind='evidence_open')
 def test_unhashable_participant_and_criterion_ids_are_validation_errors(self):
  with self.assertRaises(AppError):self.action('study_invite','owner',protocol_id=self.pidstudy,user_ids=[{}])
  self.allocate();a=self.assignments('subject0')[0];self.action('study_start','subject0',assignment_id=a['id'])
  with self.assertRaises(AppError):self.action('study_judge','subject0',assignment_id=a['id'],stage='initial',criterion_marks=[{'id':[],'mark':4},{'id':'c2','mark':4}])
 def test_huge_integer_is_a_validation_error(self):
  with self.assertRaises(AppError):study._num(10**1000,'mark',0,10)
 def test_all_six_populated_reports_export_in_all_four_formats(self):
  self.allocate()
  for i in range(3):
   who='subject'+str(i)
   for a in self.assignments(who):self.finish(who,a)
   self.action('study_feedback',who,protocol_id=self.pidstudy,items=[3]*10,comments={'force_review':'Synthetic critical contradiction'},raw_dc_is_probability=False)
  for kind in study.REPORT_KINDS:
   report=self.action('report','analyst',kind=kind);self.assertTrue(report['rows'],kind)
   for fmt in ('json','csv','xlsx','pdf'):
    with self.subTest(kind=kind,fmt=fmt):
     raw,mime=reports.export(report,fmt);self.assertGreater(len(raw),50);self.assertTrue(mime)
     if fmt=='json':self.assertEqual(len(json.loads(raw)['rows']),len(report['rows']))
     elif fmt=='pdf':self.assertTrue(raw.startswith(b'%PDF'))
     elif fmt=='xlsx':self.assertTrue(raw.startswith(b'PK'))

if __name__=='__main__':unittest.main()
