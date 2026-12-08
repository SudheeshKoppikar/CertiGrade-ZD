"""Ed25519-signed scoped evidence archives and offline numeric replay.

Verification requires a separately trusted public key. Included public material
identifies the signer but is NEVER accepted as its own trust anchor. Archived
Python files are evidence only and are never executed automatically.
"""
from __future__ import annotations
import argparse
import base64
import hashlib
import io
import json
import math
import os
from pathlib import Path, PurePosixPath
import platform
import sqlite3
import stat
import sys
import zipfile
from datetime import datetime, timezone
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey, Ed25519PublicKey
from .service import AppError, _id, _json, _now, _text

FORMAT='certigrade-evidence-v1'
MAX_ARCHIVE=100*1024*1024
MAX_MEMBERS=2000
MAX_WEB_ARCHIVE=32*1024*1024

class _AssetInventory(dict):
 """Bound retained payload before ZIP compression or base64 expansion."""
 def __init__(self,limit):super().__init__();self.limit=limit;self.total=0
 def __setitem__(self,name,value):
  updated=self.total-len(self.get(name,b''))+len(value)
  if updated>self.limit or name not in self and len(self)>=MAX_MEMBERS:raise ValueError('Evidence archive exceeds the supported member or byte bound')
  super().__setitem__(name,value);self.total=updated
 def update(self,other):
  for name,value in other.items():self[name]=value

def _bytes(value):return _json(value).encode('utf-8')
def sha(value):return hashlib.sha256(value).hexdigest()
def _key(path,private=False):
 raw=Path(path).read_bytes()
 key=serialization.load_pem_private_key(raw,password=None) if private else serialization.load_pem_public_key(raw)
 if not isinstance(key,Ed25519PrivateKey if private else Ed25519PublicKey):raise ValueError('An Ed25519 PEM key is required')
 return key

def keygen(private_path,public_path):
 """Never overwrite a key. Protect the private path outside delivered archives."""
 private_path,public_path=Path(private_path),Path(public_path)
 if private_path.resolve()==public_path.resolve():raise ValueError('Private and public key paths must differ')
 if private_path.exists() or public_path.exists():raise ValueError('Choose two new key paths')
 k=Ed25519PrivateKey.generate();private_path.parent.mkdir(parents=True,exist_ok=True);public_path.parent.mkdir(parents=True,exist_ok=True)
 prv=k.private_bytes(serialization.Encoding.PEM,serialization.PrivateFormat.PKCS8,serialization.NoEncryption())
 pub=k.public_key().public_bytes(serialization.Encoding.PEM,serialization.PublicFormat.SubjectPublicKeyInfo)
 for path,value,mode in ((private_path,prv,0o600),(public_path,pub,0o644)):
  fd=os.open(path,os.O_CREAT|os.O_EXCL|os.O_WRONLY,mode)
  with os.fdopen(fd,'wb') as f:f.write(value)
 return {'public_key_sha256':sha(pub),'private_key_path':str(private_path),'public_key_path':str(public_path)}

def _code_assets():
 root=Path(__file__).parent;assets={}
 for p in sorted(root.iterdir()):
  if p.is_file() and p.suffix in {'.py','.sql'}:assets['software/certigrade/'+p.name]=p.read_bytes()
 for p in sorted((root/'static').glob('*.js')):assets['software/certigrade/static/'+p.name]=p.read_bytes()
 for name in ('requirements.txt','pyproject.toml'):
  p=root.parent/name
  if p.is_file():assets['software/'+name]=p.read_bytes()
 for p in sorted((root.parent/'experiments').glob('*.py')):assets['software/experiments/'+p.name]=p.read_bytes()
 return assets

def _json_rows(db,table,key,ids):
 exists=db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name=?",(table,)).fetchone()
 if not exists or not ids:return []
 rows=[];total=0
 for r in db.execute(f'SELECT * FROM {table} WHERE {key} IN ({",".join("?" for _ in ids)})',ids):
  total+=sum(len(v.encode('utf-8')) if isinstance(v,str) else len(v) if isinstance(v,bytes) else 32 for v in r)
  if total>MAX_ARCHIVE:raise ValueError('Source records exceed the supported archive bound')
  rows.append(dict(r))
 return rows

def build_archive(db,response_ids,private_key_path,*,purpose,permission_reference,redacted=False,actor='filesystem_custodian',max_bytes=MAX_ARCHIVE):
 """DB connection must have row_factory=sqlite3.Row and a caller-owned snapshot.

CLI caller has local filesystem custody. HTTP callers MUST use
export_authorized to enforce role/course/blindness and approved rights grants.
"""
 if Path(private_key_path).resolve().is_relative_to(Path(__file__).resolve().parent.parent):raise ValueError('Keep the private signing key outside the project and its archived source tree')
 if not isinstance(purpose,str) or not purpose.strip() or not isinstance(permission_reference,str) or not permission_reference.strip():raise ValueError('Purpose and permission reference are required')
 ids=sorted(set(_id(x,'response_id') for x in response_ids))
 if not 1<=len(ids)<=500:raise ValueError('Select 1–500 responses')
 if not isinstance(max_bytes,int) or not 1<=max_bytes<=MAX_ARCHIVE:raise ValueError('Unsupported archive size limit')
 cases=[];pids=set();courses=set();case_bytes=0
 for rid in ids:
  row=db.execute('SELECT * FROM responses WHERE id=?',(rid,)).fetchone()
  if not row:raise ValueError('Response not found')
  response=dict(row);pids.add(response['package_id']);courses.add(response['course_id'])
  estimated=db.execute('SELECT COALESCE(SUM(length(CAST(result_json AS BLOB))+COALESCE(length(error),0)),0) FROM results WHERE response_id=?',(rid,)).fetchone()[0]
  case_bytes+=estimated+len(response['answer'].encode()) if not redacted else 0
  if case_bytes>max_bytes:raise ValueError('Selected response data exceeds the supported archive bound')
  attempts=_json_rows(db,'results','response_id',[rid])
  if redacted:
   cases.append({'response_id':rid,'package_id':response['package_id'],'course_id':response['course_id'],'answer_hash':response['answer_hash'],
                 'cycle':response['cycle'],'status':response['status'],
                 'result_commitments':[{'id':r['id'],'sha256':sha((r['result_json'] or '').encode()),'has_error':bool(r['error'])} for r in attempts]})
  else:
   cases.append({'response':response,'results':attempts,'reviews':_json_rows(db,'reviews','response_id',[rid]),'decisions':_json_rows(db,'decisions','response_id',[rid])})
 assets=_AssetInventory(max_bytes);assets['records/cases.json']=_bytes(cases)
 packages=_json_rows(db,'packages','id',sorted(pids))
 if redacted:packages=[{'id':p['id'],'course_id':p['course_id'],'version_label':p['version_label'],'data_sha256':sha(p['data'].encode()),'status':p['status']} for p in packages]
 assets['records/packages.json']=_bytes(packages)
 if not redacted:
  assets.update(_code_assets())
  for table in ('governance_assets','governance_labels'):
   assets[f'assets/{table}.json']=_bytes(_json_rows(db,table,'package_id',sorted(pids)))
  asset_ids=[a['id'] for a in json.loads(assets['assets/governance_assets.json'])]
  label_ids=[a['id'] for a in json.loads(assets['assets/governance_labels.json'])]
  for table,key,refs in [('governance_asset_approvals','asset_id',asset_ids),('governance_asset_events','asset_id',asset_ids),('governance_label_approvals','label_id',label_ids),('governance_windows','asset_id',asset_ids),('governance_window_labels','asset_id',asset_ids)]:
   assets['assets/'+table+'.json']=_bytes(_json_rows(db,table,key,refs))
  quick=_json_rows(db,'governance_quick_assignments','response_id',ids)
  assets['records/governance_quick_assignments.json']=_bytes(quick)
  assets['records/governance_quick_decisions.json']=_bytes(_json_rows(db,'governance_quick_decisions','assignment_id',[q['id'] for q in quick]))
  review_ids=[review['id'] for case in cases for review in case['reviews']]
  for table,key,refs in [('assurance_review_seals','review_id',review_ids),('assurance_review_corrections','response_id',ids),('assurance_evidence_links','response_id',ids)]:
   assets['records/'+table+'.json']=_bytes(_json_rows(db,table,key,refs))
  schedules=_json_rows(db,'assurance_monitor_schedules','asset_id',asset_ids);schedule_ids=[r['id'] for r in schedules]
  assets['assets/assurance_monitor_schedules.json']=_bytes(schedules)
  for table in ('assurance_schedule_approvals','assurance_schedule_disables','assurance_monitor_runs'):
   assets['assets/'+table+'.json']=_bytes(_json_rows(db,table,'schedule_id',schedule_ids))
  # Exact approved package JSON contains embedded rubric/evidence/config. Include
  # each stored result's complete prompt/input/judge/retrieval observations.
  model_records=[]
  for case in cases:
   for r in case['results']:
    value=json.loads(r['result_json']) if r['result_json'] else {}
    model_records.append({'response_id':case['response']['id'],'result_id':r['id'],'manifest':value.get('manifest',{})})
  assets['assets/model_manifests.json']=_bytes(model_records)
  policies=_json_rows(db,'selective_policies','package_id',sorted(pids));policy_ids=[r['id'] for r in policies]
  routes=_json_rows(db,'selective_routes','response_id',ids);route_ids=[r['id'] for r in routes]
  assets['assets/selective_policies.json']=_bytes(policies)
  assets['records/selective_routes.json']=_bytes(routes)
  for table,key,refs in [('selective_policy_approvals','policy_id',policy_ids),('selective_policy_events','policy_id',policy_ids),('selective_checks','route_id',route_ids),('selective_assignments','route_id',route_ids)]:
   assets['records/'+table+'.json']=_bytes(_json_rows(db,table,key,refs))
  # Approved sources are exact versioned assets; activation state at export time
  # does not silently replace the version referenced by the evaluated package.
  source_ids=set()
  for package in packages:
   for ref in json.loads(package['data']).get('curriculum',{}).get('sources',[]):source_ids.add(ref['source_id'])
  source_records=[]
  for source in _json_rows(db,'curriculum_sources','id',sorted(source_ids)):
   original=source.pop('original');assets[f'assets/source_{source["id"]}.original']=bytes(original);source_records.append(source)
  assets['assets/curriculum_sources.json']=_bytes(source_records)
  assets['assets/curriculum_chunks.json']=_bytes(_json_rows(db,'curriculum_chunks','source_id',sorted(source_ids)))
  gold_sets=_json_rows(db,'curriculum_gold_sets','source_id',sorted(source_ids));gold_ids=[g['id'] for g in gold_sets]
  assets['assets/curriculum_gold_sets.json']=_bytes(gold_sets)
  assets['assets/curriculum_gold_approvals.json']=_bytes(_json_rows(db,'curriculum_gold_approvals','gold_id',gold_ids))
  for table in ('curriculum_source_approvals','curriculum_source_events','curriculum_gold_runs'):
   assets['assets/'+table+'.json']=_bytes(_json_rows(db,table,'source_id',sorted(source_ids)))
  package_gold=_json_rows(db,'curriculum_package_gold_sets','package_id',sorted(pids))
  assets['assets/curriculum_package_gold_sets.json']=_bytes(package_gold)
  assets['assets/curriculum_package_gold_approvals.json']=_bytes(_json_rows(db,'curriculum_package_gold_approvals','gold_id',[g['id'] for g in package_gold]))
  for table in ('curriculum_package_gold_runs','curriculum_package_activations'):
   assets['assets/'+table+'.json']=_bytes(_json_rows(db,table,'package_id',sorted(pids)))
  verification_rows=_json_rows(db,'ingestion_verifications','response_id',ids)
  documents=[]
  for document in _json_rows(db,'ingestion_documents','id',[r['document_id'] for r in verification_rows]):
   original=document.pop('original');assets[f'assets/answer_original_{document["id"]}.binary']=bytes(original);documents.append(document)
  assets['assets/answer_originals.json']=_bytes(documents)
  assets['assets/ingestion_verifications.json']=_bytes(verification_rows)

 audit=db.execute('SELECT seq,event_hash FROM audit ORDER BY seq DESC LIMIT 1').fetchone()
 checkpoint={'seq':audit['seq'] if audit else 0,'event_hash':audit['event_hash'] if audit else '0'*64,
             'scope':'Whole-database head commitment only; this scoped archive does not contain the full cross-course audit chain.'}
 assets['records/audit_checkpoint.json']=_bytes(checkpoint)
 schema=db.execute("SELECT value FROM metadata WHERE key='schema_version'").fetchone()
 metadata={'format':FORMAT,'created_at':_now(),'actor':actor,'purpose':purpose,'permission_reference':permission_reference,
           'course_ids':sorted(courses),'response_ids':ids,'redacted':redacted,'schema_version':schema[0] if schema else None,
           'environment':{'python':sys.version,'sqlite':sqlite3.sqlite_version,'platform':platform.platform()},
           'scope':'Commitment-only audit export; content and deterministic replay inputs withheld.' if redacted else 'Exact package/input/stored observations and archived source/config assets; model weight files are identified by manifest digest and are not bundled.',
           'replay_mode':'unavailable_redacted' if redacted else 'deterministic_stored_observations_only',
           'external_dependencies_not_bundled':['Original model weights or remote model service; install the exact recorded model digest for a separate full model experiment.','Archived code is not automatically executed; deterministic replay requires a compatible locally installed engine.'],'model_rerun_claimed':False,'private_key_included':False}
 metadata['files']={name:{'sha256':sha(content),'size':len(content)} for name,content in sorted(assets.items())}
 manifest=_bytes(metadata);key=_key(private_key_path,True);public=key.public_key().public_bytes(serialization.Encoding.PEM,serialization.PublicFormat.SubjectPublicKeyInfo)
 envelope={'algorithm':'Ed25519','signature':base64.b64encode(key.sign(manifest)).decode(),'public_key_sha256':sha(public)}
 assets.update({'manifest.json':manifest,'signature.json':_bytes(envelope),'signer_public_key.pem':public})
 if sum(map(len,assets.values()))>MAX_ARCHIVE:raise ValueError('Evidence archive exceeds the supported 100 MiB uncompressed bound')
 output=io.BytesIO()
 with zipfile.ZipFile(output,'w',zipfile.ZIP_DEFLATED) as z:
  for name,data in sorted(assets.items()):z.writestr(name,data)
 return output.getvalue()

def _read_archive(source):
 if not isinstance(source,bytes) and Path(source).stat().st_size>MAX_ARCHIVE:raise ValueError('Archive exceeds size bound')
 raw=source if isinstance(source,bytes) else Path(source).read_bytes()
 if len(raw)>MAX_ARCHIVE:raise ValueError('Archive exceeds size bound')
 with zipfile.ZipFile(io.BytesIO(raw)) as z:
  info=z.infolist();names=[x.filename for x in info]
  if len(info)>MAX_MEMBERS or len(names)!=len(set(names)):raise ValueError('Duplicate or excessive archive members')
  if any(PurePosixPath(n).is_absolute() or '..' in PurePosixPath(n).parts or '\\' in n for n in names):raise ValueError('Unsafe archive path')
  if any(stat.S_ISLNK(x.external_attr>>16) or x.is_dir() or x.flag_bits&1 for x in info):raise ValueError('Links, directories and encrypted archive members are unsupported')
  if sum(x.file_size for x in info)>MAX_ARCHIVE:raise ValueError('Expanded archive exceeds size bound')
  return {x.filename:z.read(x) for x in info}

def verify_archive(source,trusted_public_key_path):
 assets=_read_archive(source)
 for k in ('manifest.json','signature.json','signer_public_key.pem'):
  if k not in assets:raise ValueError('Archive signature structure is incomplete')
 metadata=json.loads(assets['manifest.json']);signature=json.loads(assets['signature.json'])
 if not isinstance(metadata,dict) or not isinstance(signature,dict):raise ValueError('Archive manifest and signature must be JSON objects')
 if metadata.get('format')!=FORMAT or signature.get('algorithm')!='Ed25519':raise ValueError('Unsupported archive/signature version')
 key=_key(trusted_public_key_path);trusted=key.public_bytes(serialization.Encoding.PEM,serialization.PublicFormat.SubjectPublicKeyInfo)
 if sha(trusted)!=signature.get('public_key_sha256') or trusted!=assets['signer_public_key.pem']:raise ValueError('Archive signer is not the externally trusted key')
 try:key.verify(base64.b64decode(signature['signature'],validate=True),assets['manifest.json'])
 except Exception as exc:raise ValueError('Invalid archive Ed25519 signature') from exc
 files=metadata.get('files')
 if not isinstance(files,dict) or set(assets)!=set(files)|{'manifest.json','signature.json','signer_public_key.pem'}:raise ValueError('Archive member inventory does not match the signed manifest')
 for name,commit in files.items():
  if not isinstance(commit,dict) or commit.get('size')!=len(assets[name]) or commit.get('sha256')!=sha(assets[name]):raise ValueError('Archive content hash mismatch: '+name)
 return {'verified':True,'signature_algorithm':'Ed25519','trusted_public_key_sha256':sha(trusted),'manifest_sha256':sha(assets['manifest.json']),'files':len(files),'manifest':metadata}


def replay_routing_records(assets):
 """Recompute frozen numeric advice and route; never consult current wall clock."""
 from .governance import calibrated_prediction
 policies={p['id']:p for p in json.loads(assets.get('assets/selective_policies.json',b'[]'))}
 calibrators={a['id']:a for a in json.loads(assets.get('assets/governance_assets.json',b'[]'))}
 routes=json.loads(assets.get('records/selective_routes.json',b'[]'))
 results={r['id']:r for case in json.loads(assets['records/cases.json']) for r in case.get('results',[])}
 output=[]
 for route in routes:
  check={'route_id':route['id'],'replayable':False,'matches':False}
  try:
   body=json.loads(route['body']);policy=policies[route['policy_id']];cfg=json.loads(policy['body']);context=body.get('replay_context')
   if sha(_bytes(body))!=route['body_sha256'] or sha(_bytes(cfg))!=policy['body_sha256'] or body['policy_sha256']!=policy['body_sha256']:raise ValueError('Frozen route/policy hash mismatch')
   if not isinstance(context,dict) or not {'evaluated_at','eligibility_passed','failure_reason','asset_sha256','policy_status_at_routing'}<=set(context):raise ValueError('Historical route lacks a complete frozen eligibility context')
   timestamp=datetime.fromisoformat(context['evaluated_at'].replace('Z','+00:00'))
   start=datetime.fromisoformat(cfg['starts_at'].replace('Z','+00:00'));end=datetime.fromisoformat(cfg['expires_at'].replace('Z','+00:00'))
   eligible=bool(context['eligibility_passed']) and context['policy_status_at_routing']=='active' and start<=timestamp<end
   expected='FULL_REVIEW';numeric_match=True;prediction=None;probability=None;lo=None;hi=None;fraction=None
   advice=body.get('advice')
   if isinstance(advice,dict) and body.get('advice_sha256')!=sha(_bytes(advice)):raise ValueError('Frozen advice hash mismatch')
   if eligible and isinstance(advice,dict) and advice.get('available'):
    asset=calibrators[policy['asset_id']];frozen=json.loads(asset['body'])
    if sha(_bytes(frozen))!=asset['body_sha256'] or context['asset_sha256']!=asset['body_sha256']:raise ValueError('Frozen calibration asset mismatch')
    stored=results[route['result_id']]
    if sha((stored['result_json'] or '').encode())!=body['result_sha256']:raise ValueError('Frozen route result mismatch')
    result=json.loads(stored['result_json']);probability=calibrated_prediction(frozen,result)
    maximum=frozen['binding']['max_mark'];prediction=result[asset['target']];q=frozen['conformal']['q'];lo=max(0,prediction-q*maximum);hi=min(maximum,prediction+q*maximum)
    expected_numbers={'calibrated_probability':probability,'prediction':prediction,'interval_low':lo,'interval_high':hi}
    numeric_match=all(v is not None and isinstance(advice.get(k),(int,float)) and math.isclose(v,advice[k],rel_tol=1e-10,abs_tol=1e-10) for k,v in expected_numbers.items())
    width=(hi-lo)/maximum
    reference_cfg=frozen['config'];reference_route='FULL_REVIEW'
    if width<=reference_cfg['max_interval_width_fraction']+1e-12 and probability is not None:
     if probability>=reference_cfg['accept_probability']:reference_route='ACCEPT'
     elif probability>=reference_cfg['quick_probability']:reference_route='QUICK_VERIFY'
    numeric_match=numeric_match and advice['advisory_route']==reference_route
    if policy['context']=='formative' and probability is not None and not any(lo<=b*maximum<=hi for b in cfg['consequential_boundaries']) and width<=cfg['max_interval_width_fraction']+1e-12:
     sample=sha(_bytes({'seed':cfg['audit_seed'],'response_id':route['response_id'],'cycle':route['cycle'],'policy_id':policy['id']}));fraction=int(sample,16)/2**256
     if body.get('audit_sample_sha256')!=sample or body.get('audit_fraction')!=fraction:numeric_match=False
     if probability>=cfg['accept_probability']:expected='AUDIT_REVIEW' if fraction<cfg['audit_rate'] else 'AUTO_ACCEPT'
     elif probability>=cfg['quick_probability']:expected='QUICK_VERIFY'
   check.update(replayable=True,matches=numeric_match and expected==route['route']==body['route'],recomputed_route=expected,calibrated_probability=probability,interval_low=lo,interval_high=hi,
                historical_evaluation_time=context['evaluated_at'],current_clock_consulted=False,eligibility_basis='Frozen authorization/health observations, signed with the original route; current operational eligibility is not inferred.')
  except (ValueError,KeyError,TypeError,ZeroDivisionError) as exc:check['reason']=str(exc)
  output.append(check)
 return output

def replay_archive(source,trusted_public_key_path):
 verified=verify_archive(source,trusted_public_key_path);meta=verified['manifest']
 if meta['redacted']:return {'verified':True,'replayable':False,'reason':'Redacted archive has no answer or model observations','model_called':False}
 assets=_read_archive(source);cases=json.loads(assets['records/cases.json']);packages={p['id']:p for p in json.loads(assets['records/packages.json'])};rows=[]
 from .engine import replay as numerical_replay
 for case in cases:
  r=case['response'];p=packages[r['package_id']]
  if sha(r['answer'].encode())!=r['answer_hash']:raise ValueError('Archived answer hash mismatch')
  for attempt in case['results']:
   item={'response_id':r['id'],'result_id':attempt['id'],'replayable':False,'matches':None}
   if not attempt['result_json']:item['reason']='No stored successful output';rows.append(item);continue
   result=json.loads(attempt['result_json'])
   # Check the external source record and engine-recorded input agree, not merely
   # that each self-contained trace can reproduce itself.
   recorded=result.get('trace',{}).get('input',{})
   if recorded.get('answer')!=r['answer']:item['reason']='Stored engine input does not match archived answer';rows.append(item);continue
   approval=result.get('manifest',{}).get('approved_content_sha256')
   if approval and approval!=sha(p['data'].encode()):item['reason']='Stored engine package commitment differs from archived package';rows.append(item);continue
   try:
    check=numerical_replay(result);item.update({k:v for k,v in check.items() if k!='result'})
   except (ValueError,KeyError,TypeError) as exc:item['reason']=str(exc)
   rows.append(item)
 routing=replay_routing_records(assets)
 return {'verified':True,'routing':routing,'routing_replay_complete':all(r['replayable'] and r['matches'] for r in routing),'replayable':bool(rows) and all(r['replayable'] for r in rows) and all(r['replayable'] for r in routing),'matches':bool(rows) and all(r.get('matches') is True for r in rows) and all(r['replayable'] and r['matches'] for r in routing),'attempts':rows,'model_called':False,
         'scope':'Installed compatible engine replays archived structured outputs; archived Python is never executed. No claim of a new LLM run, original-token reproducibility, or academic correctness.'}


def source_export_allowed(db,package):
 """A source licence declaration is necessary, never sufficient without a grant."""
 data=json.loads(package['data']);binding=data.get('curriculum')
 if binding:
  if not isinstance(binding,dict) or not isinstance(binding.get('sources'),list) or not binding['sources']:raise AppError('Unverifiable curriculum binding; use a redacted archive',403)
  for ref in binding['sources']:
   source=db.execute('SELECT * FROM curriculum_sources WHERE id=?',(_id(ref.get('source_id'),'source_id'),)).fetchone()
   if not source or source['course_id']!=package['course_id'] or source['content_sha256']!=ref.get('content_sha256'):raise AppError('Source export provenance mismatch',403)
   if source['access_class']=='faculty_restricted':raise AppError('Restricted source content cannot be included; request a redacted archive',403)
   if source['rights_basis'] not in {'institution_owned','permission','open_license','public_domain'} or not source['rights_reference'].strip():raise AppError('Source rights declaration is incomplete',403)
 else:
  allowed={'cc0','cc0-1.0','cc-by-4.0','cc-by-sa-4.0','public_domain','public domain','institution_owned','institution owned','permission'}
  for evidence in data.get('evidence',[]):
   licence=evidence.get('citation_metadata',{}).get('license','')
   if not isinstance(licence,str) or licence.strip().lower() not in allowed:raise AppError('Legacy evidence has no recognized export-rights declaration; use a redacted archive or create an approved licensed package version',403)
 return True

def export_authorized(svc,db,user,data):
 svc._role(user,'moderator','analyst','auditor');purpose=_text(data,'purpose',2000);permission=_text(data,'permission_reference',2000)
 ids=data.get('response_ids')
 if not isinstance(ids,list) or not 1<=len(ids)<=20:raise AppError('Select 1–20 authorized response IDs')
 redacted=user['role']=='auditor' or data.get('redacted') is True
 now=_now();scopes=set()
 for rid in ids:
  response=svc._response(db,user,{'response_id':rid});scopes.add(response['course_id'])
  if user['role']=='moderator' and not svc._visible_results(db,response,user):raise AppError('Archive unavailable during independent blinded marking',403)
  if not redacted:
   package=db.execute('SELECT * FROM packages WHERE id=?',(response['package_id'],)).fetchone()
   source_export_allowed(db,package)
   grant=db.execute('SELECT * FROM replay_export_permissions WHERE package_id=? AND grantee_id=? AND purpose=? AND approved_by IS NOT NULL AND expires_at>? AND revoked_at IS NULL',(response['package_id'],user['id'],purpose,now)).fetchone()
   if not grant or grant['package_sha256']!=sha(package['data'].encode()):raise AppError('Full-content export needs an independently approved unexpired source-rights grant with the same purpose for each package',403)
   if user['role']=='moderator':
    for related in db.execute('SELECT DISTINCT r.* FROM responses r JOIN governance_labels l ON l.response_id=r.id WHERE l.package_id=?',(response['package_id'],)):
     if not svc._visible_results(db,related,user):raise AppError('An included calibration reference is currently blinded; use a redacted archive',403)
 private=os.getenv('CERTIGRADE_EXPORT_SIGNING_KEY','')
 if not private:raise AppError('The administrator must configure an external Ed25519 export signing key',503)
 try:_key(private,True)
 except (OSError,ValueError) as exc:raise AppError('The configured Ed25519 export signing key is unavailable or invalid',503) from exc
 try:raw=build_archive(db,ids,private,purpose=purpose,permission_reference=permission,redacted=redacted,actor=f'user:{user["id"]}',max_bytes=MAX_WEB_ARCHIVE)
 except ValueError as exc:raise AppError(str(exc),413) from exc
 except OSError as exc:raise AppError('The export signing key is unavailable; contact the administrator',503) from exc
 for cid in scopes:svc._audit(db,user['id'],'signed_evidence_export','archive',cid,{'response_ids':ids,'redacted':redacted,'purpose':purpose,'permission_reference':permission,'archive_sha256':sha(raw)})
 return {'filename':'CertiGrade_Signed_Evidence.zip','mime_type':'application/zip','content_base64':base64.b64encode(raw).decode(),'sha256':sha(raw),'redacted':redacted,'verification':'Verify against a separately retained trusted public key; the archive key is not its own trust anchor.'}

def main(argv=None):
 ap=argparse.ArgumentParser(description='Signed evidence archives. CLI export requires authorized local database custody.')
 sub=ap.add_subparsers(dest='command',required=True)
 k=sub.add_parser('keygen');k.add_argument('--private-key',required=True);k.add_argument('--public-key',required=True)
 x=sub.add_parser('export');x.add_argument('--db',required=True);x.add_argument('--response-ids',required=True);x.add_argument('--private-key',required=True);x.add_argument('--output',required=True);x.add_argument('--purpose',required=True);x.add_argument('--permission-reference',required=True);x.add_argument('--redacted',action='store_true')
 for name in ('verify','replay','checkpoint'):
  p=sub.add_parser(name);p.add_argument('archive');p.add_argument('--trusted-public-key',required=True)
 args=ap.parse_args(argv)
 try:
  if args.command=='keygen':result=keygen(args.private_key,args.public_key)
  elif args.command=='export':
   path=Path(args.db).resolve()
   if not path.is_file():raise ValueError('Existing source database required')
   db=sqlite3.connect(path.as_uri()+'?mode=ro',uri=True);db.row_factory=sqlite3.Row
   try:db.execute('BEGIN');raw=build_archive(db,[int(x) for x in args.response_ids.split(',')],args.private_key,purpose=args.purpose,permission_reference=args.permission_reference,redacted=args.redacted)
   finally:db.close()
   fd=os.open(args.output,os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600)
   with os.fdopen(fd,'wb') as f:f.write(raw)
   result={'archive':args.output,'sha256':sha(raw),'redacted':args.redacted}
  elif args.command=='replay':result=replay_archive(args.archive,args.trusted_public_key)
  else:
   result=verify_archive(args.archive,args.trusted_public_key)
   if args.command=='checkpoint':result={'manifest_sha256':result['manifest_sha256'],'trusted_public_key_sha256':result['trusted_public_key_sha256'],'audit_checkpoint':json.loads(_read_archive(args.archive)['records/audit_checkpoint.json'])}
  print(json.dumps(result,indent=2,allow_nan=False));return 3 if args.command=='replay' and result.get('matches') is not True else 0
 except (ValueError,OSError,KeyError,sqlite3.Error,zipfile.BadZipFile,AppError) as exc:print('Evidence archive error: '+str(exc),file=sys.stderr);return 2

if __name__=='__main__':raise SystemExit(main())
