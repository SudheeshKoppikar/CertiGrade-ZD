import base64
import copy
import io
import json
import os
import stat
from pathlib import Path
import sqlite3
import tempfile
import unittest
import zipfile
from unittest.mock import patch
from certigrade import replay,engine
from certigrade.service import AppError,Service
from tests import test_service as fixtures

class ReplayV14Tests(unittest.TestCase):
 action=fixtures.ServiceWorkflowTests.action
 @classmethod
 def setUpClass(cls):
  fixtures.ServiceWorkflowTests.setUpClass.__func__(cls);svc=Service(cls.base_path)
  package=copy.deepcopy(fixtures.PACKAGE);package.update(title='Licensed evidence',version_label='export-v1',course_id=cls.cid)
  package['evidence'][0]['citation_metadata']={'license':'CC-BY-4.0','author':'Synthetic fixture','uri':'https://example.invalid/test'}
  cls.licensed=svc.dispatch('package_save',cls.users['owner'],package)['id'];svc.dispatch('package_approve',cls.users['moderator1'],{'package_id':cls.licensed})
  cls.rids=[]
  for i,pid in enumerate([cls.licensed,cls.pid]):
   rid=svc.dispatch('submit',cls.users['operator'],{'package_id':pid,'candidate_code':'ARCHIVE'+str(i),'answer':'Isolation separates processes. Virtual memory maps addresses.','source_type':'typed','idempotency_key':'archive'+str(i)})['id'];svc.dispatch('enqueue',cls.users['operator'],{'response_id':rid});svc.work_one(engine=engine.evaluate)
   for who in ('reviewer1','reviewer2'):svc.dispatch('review',cls.users[who],{'response_id':rid,'mark':8,'criterion_marks':[{'id':'c1','mark':4},{'id':'c2','mark':4}],'reason':'Independent synthetic reference','feedback':'Synthetic only'})
   svc.dispatch('adjudicate',cls.users['moderator1'],{'response_id':rid,'mark':8,'reason':'Synthetic independent moderation','feedback':'Synthetic only'});svc.dispatch('release',cls.users['release'],{'response_id':rid});cls.rids.append(rid)
 @classmethod
 def tearDownClass(cls):cls.base_dir.cleanup()
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();self.path=Path(self.tmp.name)/'db.sqlite3'
  with sqlite3.connect(self.base_path) as a,sqlite3.connect(self.path) as b:a.backup(b)
  self.svc=Service(self.path);self.private=Path(self.tmp.name)/'private.pem';self.public=Path(self.tmp.name)/'public.pem';replay.keygen(self.private,self.public)
 def tearDown(self):self.tmp.cleanup()
 def archive(self,redacted=False):
  with self.svc._tx(read_only=True) as db:return replay.build_archive(db,[self.rids[0]],self.private,purpose='Synthetic reproduction',permission_reference='TEST-APPROVAL',redacted=redacted)
 def altered(self,raw,change):
  with zipfile.ZipFile(io.BytesIO(raw)) as z:items={n:z.read(n) for n in z.namelist()}
  change(items);out=io.BytesIO()
  with zipfile.ZipFile(out,'w') as z:
   for n,v in items.items():z.writestr(n,v)
  return out.getvalue()
 def permission(self,approve=True):
  result=self.action('replay_permission_request','owner',package_id=self.licensed,grantee_id=self.users['analyst']['id'],purpose='Synthetic reproduction',rights_reference='Fixture license and data permission',expires_at='2099-01-01T00:00:00Z')
  if approve:self.action('replay_permission_approve','moderator2',permission_id=result['id'])
  return result['id']
 def export(self,who='analyst',**data):
  with patch.dict(os.environ,{'CERTIGRADE_EXPORT_SIGNING_KEY':str(self.private)}):return self.action('replay_export',who,response_ids=data.pop('response_ids',[self.rids[0]]),purpose='Synthetic reproduction',permission_reference='TEST-APPROVAL',**data)
 def test_valid_signature_uses_external_trust_key(self):
  value=replay.verify_archive(self.archive(),self.public);self.assertTrue(value['verified']);self.assertEqual(value['signature_algorithm'],'Ed25519')
 def test_stored_observation_replay_calls_no_model(self):
  value=replay.replay_archive(self.archive(),self.public);self.assertFalse(value['model_called']);self.assertTrue(value['replayable'],value);self.assertTrue(value['matches'],value)
 def test_tampered_content_rejected(self):
  raw=self.altered(self.archive(),lambda x:x.__setitem__('records/cases.json',b'[]'))
  with self.assertRaises(ValueError):replay.verify_archive(raw,self.public)
 def test_tampered_manifest_rejected(self):
  def change(x):m=json.loads(x['manifest.json']);m['purpose']='forged';x['manifest.json']=json.dumps(m).encode()
  with self.assertRaises(ValueError):replay.verify_archive(self.altered(self.archive(),change),self.public)
 def test_missing_member_rejected(self):
  with self.assertRaises(ValueError):replay.verify_archive(self.altered(self.archive(),lambda x:x.pop('records/cases.json')),self.public)
 def test_extra_unsigned_member_rejected(self):
  with self.assertRaises(ValueError):replay.verify_archive(self.altered(self.archive(),lambda x:x.__setitem__('extra.txt',b'new')),self.public)
 def test_untrusted_key_rejected_even_with_archive_key(self):
  pub=Path(self.tmp.name)/'other.pub';replay.keygen(Path(self.tmp.name)/'other.key',pub)
  with self.assertRaises(ValueError):replay.verify_archive(self.archive(),pub)
 def test_path_traversal_rejected_without_extracting(self):
  with self.assertRaises(ValueError):replay.verify_archive(self.altered(self.archive(),lambda x:x.__setitem__('../escape',b'x')),self.public)
 def test_duplicate_member_rejected(self):
  raw=self.archive();out=io.BytesIO(raw)
  with zipfile.ZipFile(out,'a') as z:
   import warnings
   with warnings.catch_warnings():warnings.simplefilter('ignore');z.writestr('manifest.json',b'{}')
  with self.assertRaises(ValueError):replay.verify_archive(out.getvalue(),self.public)
 def test_keygen_will_not_overwrite(self):
  with self.assertRaises(ValueError):replay.keygen(self.private,self.public)
 def test_archive_contains_no_private_key_or_staff_password_hash(self):
  assets=replay._read_archive(self.archive());all_bytes=b''.join(assets.values());self.assertNotIn(self.private.read_bytes(),all_bytes)
  with self.svc.connect() as db:value=db.execute('SELECT password_hash FROM users LIMIT 1').fetchone()[0]
  self.assertNotIn(value.encode(),all_bytes)
 def test_redacted_archive_excludes_source_and_answer(self):
  assets=replay._read_archive(self.archive(True));raw=b''.join(assets.values());self.assertNotIn(b'Isolation separates processes.',raw);self.assertNotIn(b'criteria',assets['records/packages.json']);self.assertFalse(replay.replay_archive(self.archive(True),self.public)['replayable'])
 def test_gui_export_requires_independent_permission(self):
  with self.assertRaises(AppError):self.export(redacted=False)
  self.permission();v=self.export(redacted=False);self.assertFalse(v['redacted']);self.assertTrue(replay.verify_archive(base64.b64decode(v['content_base64']),self.public)['verified'])
 def test_requester_or_recipient_cannot_self_approve(self):
  ident=self.permission(False)
  with self.assertRaises(AppError):self.action('replay_permission_approve','owner',permission_id=ident)
  with self.svc.connect() as db:
   with self.assertRaises(sqlite3.IntegrityError):db.execute('UPDATE replay_export_permissions SET approved_by=? WHERE id=?',(self.users['analyst']['id'],ident))
 def test_revoked_permission_blocks_full_export(self):
  ident=self.permission();self.action('replay_permission_revoke','moderator2',permission_id=ident)
  with self.assertRaises(AppError):self.export(redacted=False)
 def test_approved_permission_does_not_authorize_a_different_purpose(self):
  self.permission()
  with patch.dict(os.environ,{'CERTIGRADE_EXPORT_SIGNING_KEY':str(self.private)}):
   with self.assertRaises(AppError):self.action('replay_export','analyst',response_ids=[self.rids[0]],purpose='Unapproved purpose',permission_reference='TEST',redacted=False)
 def test_legacy_sources_without_rights_fail_closed(self):
  with self.assertRaises(AppError):self.action('replay_permission_request','owner',package_id=self.pid,grantee_id=self.users['analyst']['id'],purpose='Fixture export',rights_reference='Unsupported assertion',expires_at='2099-01-01T00:00:00Z')
 def test_auditor_is_forcibly_redacted(self):
  self.assertTrue(self.export('auditor',redacted=False)['redacted'])
 def test_other_course_export_is_denied(self):
  with self.assertRaises(AppError):self.export('outside',redacted=True)
 def test_missing_key_is_explained(self):
  with patch.dict(os.environ,{'CERTIGRADE_EXPORT_SIGNING_KEY':''}):
   with self.assertRaises(AppError) as c:self.action('replay_export','auditor',response_ids=[self.rids[0]],purpose='Test',permission_reference='TEST')
   self.assertEqual(c.exception.status,503)
 def test_blinded_moderator_export_denied(self):
  rid=self.action('submit','operator',package_id=self.licensed,candidate_code='PENDING',answer='Isolation.',source_type='typed',idempotency_key='pending')['id']
  with self.assertRaises(AppError):self.export('moderator3',response_ids=[rid],redacted=True)
 def test_mismatched_engine_version_does_not_claim_reproduction(self):
  with patch('certigrade.engine._code_digest',return_value='changed-code'):
   value=replay.replay_archive(self.archive(),self.public);self.assertFalse(value['replayable']);self.assertFalse(value['matches']);self.assertIn('changed',value['attempts'][0]['reason'])

 def test_archive_payload_bound_applies_before_output(self):
  with self.svc._tx(read_only=True) as db:
   with self.assertRaises(ValueError):replay.build_archive(db,[self.rids[0]],self.private,purpose='Bounded test',permission_reference='TEST',max_bytes=100)
 def test_private_signing_key_must_be_outside_archived_project(self):
  with self.svc._tx(read_only=True) as db:
   with self.assertRaisesRegex(ValueError,'outside the project'):replay.build_archive(db,[self.rids[0]],Path(replay.__file__).parent/'private.py',purpose='Test',permission_reference='TEST')
 def test_web_response_selection_is_bounded(self):
  with self.assertRaises(AppError):self.export('auditor',response_ids=[self.rids[0]]*21,redacted=True)
 def test_symlink_member_rejected(self):
  raw=self.archive();out=io.BytesIO(raw)
  with zipfile.ZipFile(out,'a') as z:
   info=zipfile.ZipInfo('symlink');info.create_system=3;info.external_attr=(stat.S_IFLNK|0o777)<<16;z.writestr(info,b'/etc/passwd')
  with self.assertRaisesRegex(ValueError,'Links'):replay.verify_archive(out.getvalue(),self.public)
 def test_nonobject_manifest_is_a_validation_error(self):
  with self.assertRaises(ValueError):replay.verify_archive(self.altered(self.archive(),lambda x:x.__setitem__('manifest.json',b'[]')),self.public)
 def test_full_archive_preserves_assurance_and_source_provenance_members(self):
  assets=replay._read_archive(self.archive())
  for name in ('records/assurance_review_seals.json','records/assurance_review_corrections.json','records/assurance_evidence_links.json','assets/assurance_monitor_runs.json','assets/governance_asset_approvals.json','assets/curriculum_package_gold_runs.json'):
   self.assertIn(name,assets)
  self.assertEqual(len(json.loads(assets['records/assurance_review_seals.json'])),2)

class FrozenRouteReplayV14Tests(unittest.TestCase):
 def fixture(self,*,route='AUTO_ACCEPT',p=.97,audit_rate=0,context='formative',boundaries=None,eligible=True):
  result={'analytic_mark':8,'fuzzy_mark':7.8,'raw_dc':.3};result_json=replay._bytes(result).decode()
  frozen={'binding':{'package_id':7,'max_mark':10},'target':'analytic_mark','isotonic':[{'lo':0,'hi':1,'n':100,'p':p}],
          'conformal':{'q':.05},'config':{'accept_probability':.9,'quick_probability':.7,'max_interval_width_fraction':.3,'alpha':.1}}
  asset={'id':3,'target':'analytic_mark','body':replay._bytes(frozen).decode(),'body_sha256':replay.sha(replay._bytes(frozen))}
  cfg={'starts_at':'2019-01-01T00:00:00Z','expires_at':'2021-01-01T00:00:00Z','accept_probability':.9,'quick_probability':.7,
       'max_interval_width_fraction':.3,'consequential_boundaries':boundaries or [],'audit_seed':19,'audit_rate':audit_rate}
  policy={'id':2,'asset_id':3,'context':context,'body':replay._bytes(cfg).decode(),'body_sha256':replay.sha(replay._bytes(cfg))}
  advice={'available':True,'calibrated_probability':p,'prediction':8,'interval_low':7.5,'interval_high':8.5,'advisory_route':'ACCEPT' if p>=.9 else 'QUICK_VERIFY' if p>=.7 else 'FULL_REVIEW'} if eligible else None
  body={'policy_sha256':policy['body_sha256'],'result_sha256':replay.sha(result_json.encode()),'route':route,'advice':advice,'advice_sha256':replay.sha(replay._bytes(advice)) if advice else None,
        'replay_context':{'evaluated_at':'2020-01-01T00:00:00Z','eligibility_passed':eligible,'failure_reason':None if eligible else 'Frozen monitoring failure','asset_sha256':asset['body_sha256'],'policy_status_at_routing':'active'}}
  if eligible and context=='formative' and not boundaries:
   sample=replay.sha(replay._bytes({'seed':19,'response_id':10,'cycle':1,'policy_id':2}));body.update(audit_sample_sha256=sample,audit_fraction=int(sample,16)/2**256)
  routing={'id':1,'policy_id':2,'response_id':10,'cycle':1,'result_id':20,'route':route,'body':replay._bytes(body).decode(),'body_sha256':replay.sha(replay._bytes(body))}
  return {'assets/selective_policies.json':replay._bytes([policy]),'assets/governance_assets.json':replay._bytes([asset]),'records/selective_routes.json':replay._bytes([routing]),'records/cases.json':replay._bytes([{'results':[{'id':20,'result_json':result_json}]}])}
 def alter_route(self,assets,change):
  routes=json.loads(assets['records/selective_routes.json']);body=json.loads(routes[0]['body']);change(body);routes[0]['body']=replay._bytes(body).decode();routes[0]['body_sha256']=replay.sha(replay._bytes(body));assets['records/selective_routes.json']=replay._bytes(routes)
 def test_historical_policy_replay_recalculates_probability_and_interval_without_current_clock(self):
  with patch('certigrade.replay._now',side_effect=AssertionError('Current clock must not be read')):
   row=replay.replay_routing_records(self.fixture())[0]
  self.assertTrue(row['matches'],row);self.assertEqual(row['calibrated_probability'],.97);self.assertEqual((row['interval_low'],row['interval_high']),(7.5,8.5));self.assertFalse(row['current_clock_consulted'])
 def test_audit_sampling_quick_verify_summative_and_boundary_branches(self):
  for options in ({'route':'AUDIT_REVIEW','audit_rate':1},{'route':'QUICK_VERIFY','p':.8},{'route':'FULL_REVIEW','context':'summative'},{'route':'FULL_REVIEW','boundaries':[.8]},{'route':'FULL_REVIEW','p':.5},{'route':'FULL_REVIEW','eligible':False}):
   with self.subTest(options=options):
    row=replay.replay_routing_records(self.fixture(**options))[0];self.assertTrue(row['matches'],row)
 def test_wrong_stored_numeric_advice_is_detected_even_after_hashes_are_recomputed(self):
  assets=self.fixture()
  def wrong(body):body['advice']['calibrated_probability']=.3;body['advice_sha256']=replay.sha(replay._bytes(body['advice']))
  self.alter_route(assets,wrong);row=replay.replay_routing_records(assets)[0];self.assertTrue(row['replayable']);self.assertFalse(row['matches'])
 def test_missing_historical_context_does_not_claim_route_reproduction(self):
  assets=self.fixture();self.alter_route(assets,lambda b:b.pop('replay_context'));row=replay.replay_routing_records(assets)[0];self.assertFalse(row['replayable']);self.assertIn('Historical',row['reason'])
 def test_tampered_asset_digest_is_rejected(self):
  assets=self.fixture();self.alter_route(assets,lambda b:b['replay_context'].__setitem__('asset_sha256','0'*64));row=replay.replay_routing_records(assets)[0];self.assertFalse(row['replayable']);self.assertIn('asset',row['reason'])
 def test_wrong_audit_sample_is_detected(self):
  assets=self.fixture();self.alter_route(assets,lambda b:b.__setitem__('audit_fraction',.123));row=replay.replay_routing_records(assets)[0];self.assertFalse(row['matches'])
 def test_historical_expired_policy_cannot_claim_auto_accept(self):
  assets=self.fixture();self.alter_route(assets,lambda b:b['replay_context'].__setitem__('evaluated_at','2022-01-01T00:00:00Z'));row=replay.replay_routing_records(assets)[0];self.assertEqual(row['recomputed_route'],'FULL_REVIEW');self.assertFalse(row['matches'])

if __name__=='__main__':unittest.main()
