"""Counterbalanced human-factor study; research records never change official marks.

Dedicated participant accounts have no source-course membership. This makes blind
conditions a server authorization boundary, including existing API/report routes.
"""
from __future__ import annotations
import hashlib
import itertools
import json
import math
import random
import statistics
import time
from .service import AppError, _id, _json, _now, _text

ACTIONS={'study_protocol_create','study_protocol_approve','study_invite','study_consent','study_allocate',
         'replay_export','replay_permission_request','replay_permission_approve','replay_permission_revoke','study_start','study_view','study_judge','study_reveal','study_event','study_feedback','study_withdraw','study_close'}
READ_ACTIONS={'study_view'}
MANAGERS={'owner','moderator','analyst','auditor'}
REPORT_KINDS=['study_assignments','study_judgments','study_events','study_feedback','study_metrics','study_protocols']
REPORT_ROLES={k:MANAGERS for k in REPORT_KINDS}
CONDITIONS=('unaided','machine_first','human_first')
INTERVENTIONS={'accept','edit','override','escalate','independent'}
QUESTIONNAIRE=[
 'I could identify why the system proposed its criterion score.',
 'The cited student and curriculum spans were sufficient for verification.',
 'The distinction between raw fuzzy DC and calibrated acceptance probability was clear.',
 'The escalation reason helped me decide where to inspect first.',
 'The interface avoided hiding material disagreement among evaluator views.',
 'I could override the system without unnecessary steps.',
 'The system reduced review effort without pressuring me to accept its result.',
 'I would use the interface in formative marking under the stated limitations.',
 'I would require additional evidence before any summative use.',
 'I observed anchoring, automation bias, or misleading certainty.'
]
CAVEAT='Research only. No official mark or release is changed. Wall-clock time is not verified active attention; descriptive metrics do not establish causal effects or non-inferiority.'

def digest(value):return hashlib.sha256(_json(value).encode()).hexdigest()
def _num(v,key,lo,hi):
 if isinstance(v,bool) or not isinstance(v,(int,float)) or not lo<=v<=hi or not math.isfinite(v):raise AppError(f'{key} must be finite in [{lo}, {hi}]')
 return float(v)
def _int(v,key,lo,hi):
 if isinstance(v,bool) or not isinstance(v,int) or not lo<=v<=hi:raise AppError(f'{key} must be an integer in [{lo}, {hi}]')
 return v

def guard_membership(db,user_id,course_id):
 """Call before granting source-course access; defense also exists in study reads."""
 if db.execute('SELECT 1 FROM study_participants s JOIN study_protocols p ON p.id=s.protocol_id WHERE s.user_id=? AND p.course_id=? AND p.closed_at IS NULL',(user_id,course_id)).fetchone():
  raise AppError('This dedicated study account cannot receive source-course membership until the protocol closes',409)

def guard_role_change(db,user_id,new_role):
 if new_role!='reviewer' and db.execute('SELECT 1 FROM study_participants s JOIN study_protocols p ON p.id=s.protocol_id WHERE s.user_id=? AND p.closed_at IS NULL',(user_id,)).fetchone():
  raise AppError('An active dedicated study participant must retain the reviewer role',409)

def _protocol(db,pid):
 r=db.execute('SELECT * FROM study_protocols WHERE id=?',(_id(pid,'protocol_id'),)).fetchone()
 if not r:raise AppError('Study protocol not found',404)
 p=dict(r);p['config']=json.loads(p['config'])
 if digest({k:p[k] for k in ('course_id','title','version_label','approval_reference','consent_notice','config')})!=p['protocol_sha256']:raise AppError('Study protocol integrity failed',409)
 return p

def _manager(svc,db,u,p):svc._role(u,*MANAGERS);svc._course(db,u,p['course_id'])
def _open(p):
 if not p['approved_by'] or p['closed_at']:raise AppError('An approved open study protocol is required',409)
def _guard_unseen_cases(db,user_id,protocol_id,case_id=None):
 """Earlier case exposure cannot be reset by opening another protocol."""
 suffix=' AND target.id=?' if case_id is not None else ''
 args=[protocol_id,user_id,protocol_id]+([case_id] if case_id is not None else [])
 if db.execute('SELECT 1 FROM study_assignments a JOIN study_cases prior ON prior.id=a.case_id JOIN study_cases target ON target.response_id=prior.response_id WHERE target.protocol_id=? AND a.participant_id=? AND a.protocol_id!=? AND a.started_at IS NOT NULL'+suffix+' LIMIT 1',args).fetchone():
  raise AppError('This account has already viewed an overlapping case in another study protocol; use independent participants or disjoint cases',409)
 params=[protocol_id,user_id]+([case_id] if case_id is not None else [])
 if db.execute('SELECT 1 FROM reviews r JOIN study_cases target ON target.response_id=r.response_id WHERE target.protocol_id=? AND r.reviewer_id=?'+suffix+' LIMIT 1',params).fetchone() or db.execute('SELECT 1 FROM selective_exposures e JOIN study_cases target ON target.response_id=e.response_id WHERE target.protocol_id=? AND e.user_id=?'+suffix+' LIMIT 1',params).fetchone():
  raise AppError('Prior official marking or formative inspection excludes this account from a blind study of the same case',409)
def _participant(db,u,p,consent=True):
 if u['role']!='reviewer' or db.execute('SELECT 1 FROM course_members WHERE user_id=? AND course_id=?',(u['id'],p['course_id'])).fetchone():raise AppError('Use a dedicated reviewer account without source-course access',403)
 r=db.execute('SELECT * FROM study_participants WHERE protocol_id=? AND user_id=?',(p['id'],u['id'])).fetchone()
 if not r:raise AppError('Study invitation is required',403)
 if r['withdrawn_at']:raise AppError('Study participation was withdrawn',403)
 if consent and (not r['consented_at'] or r['consent_digest']!=p['protocol_sha256']):raise AppError('Consent to this exact approved protocol is required',409)
 return dict(r)

def _assignment(db,u,aid,opened=True):
 a=db.execute('SELECT * FROM study_assignments WHERE id=?',(_id(aid,'assignment_id'),)).fetchone()
 if not a or a['participant_id']!=u['id']:raise AppError('Study assignment unavailable',403)
 a=dict(a);p=_protocol(db,a['protocol_id']);_participant(db,u,p)
 if opened:_open(p)
 c=db.execute('SELECT * FROM study_cases WHERE id=?',(a['case_id'],)).fetchone();s=json.loads(c['snapshot'])
 if digest(s)!=c['snapshot_sha256']:raise AppError('Study case integrity failed',409)
 _guard_unseen_cases(db,u['id'],p['id'],a['case_id'])
 if not a['started_at'] and db.execute('SELECT 1 FROM study_assignments WHERE protocol_id=? AND participant_id=? AND position<? AND finished_at IS NULL',(p['id'],u['id'],a['position'])).fetchone():raise AppError('Complete the preceding allocated case first',409)
 return a,p,s

def _event(db,p,u,kind,payload=None,aid=None):
 db.execute('INSERT INTO study_events(protocol_id,assignment_id,actor_id,kind,payload,recorded_at) VALUES(?,?,?,?,?,?)',(p['id'],aid,u['id'],kind,_json(payload or {}),time.time()))

def _view(db,u,aid):
 a,p,s=_assignment(db,u,aid,opened=False)
 if not a['started_at']:raise AppError('Start the assigned case before viewing it',409)
 # Explicit allowlists: never send the frozen full snapshot or reference label.
 result={'id':a['id'],'protocol_id':p['id'],'position':a['position'],'condition':a['condition'],
         'answer':s['answer'],'rubric':s['rubric'],'question':s['question'],'max_mark':s['max_mark'],
         'display_mode':p['config'].get('display_mode','evidence'),'initial':None,'final':None,'machine':None,'finished':a['finished_at'] is not None,'caveat':CAVEAT}
 for r in db.execute('SELECT * FROM study_judgments WHERE assignment_id=?',(a['id'],)):
  v=dict(r);v['criterion_marks']=json.loads(v['criterion_marks']);result[v['stage']]=v
 if a['condition']=='machine_first' or (a['condition']=='human_first' and a['revealed_at'] is not None):result['machine']=s['machine'] if p['config'].get('display_mode','evidence')=='evidence' else {k:s['machine'][k] for k in ('mark','target')}
 result['can_reveal']=a['condition']=='human_first' and result['initial'] is not None and a['revealed_at'] is None and a['finished_at'] is None
 result['can_finalize']=result['initial'] is not None and (a['condition']!='human_first' or a['revealed_at'] is not None) and a['finished_at'] is None
 return result

def _snapshot(svc,db,u,p,entry):
 r=svc._response(db,u,entry)
 if r['course_id']!=p['course_id'] or r['status'] not in {'adjudicated','released'}:raise AppError('Study cases need completed faculty decisions in the protocol course',409)
 if not svc._visible_results(db,r,u):raise AppError('Source result is hidden from this account; use eligible released reference cases',403)
 q=db.execute('SELECT * FROM packages WHERE id=?',(r['package_id'],)).fetchone()
 if q['status']!='approved':raise AppError('Study case package must remain approved',409)
 m=db.execute('SELECT * FROM results WHERE response_id=? AND error IS NULL AND result_json IS NOT NULL ORDER BY id DESC LIMIT 1',(r['id'],)).fetchone()
 if not m:raise AppError('A stored successful machine result is required',409)
 pkg=json.loads(q['data']);machine=json.loads(m['result_json']);target=p['config']['machine_target'];mark=_num(machine.get(target),'machine mark',0,pkg['max_mark'])
 reference=_num(r['final_mark'],'faculty reference',0,pkg['max_mark'])
 critical=_int(entry.get('critical_reference'),'critical_reference',0,1)
 # The creator explicitly codes the model's critical-error detection for this
 # frozen result; independent protocol approval ratifies this annotation.
 detected=_int(entry.get('machine_critical_detected'),'machine_critical_detected',0,1)
 route=db.execute('SELECT body,body_sha256,route FROM selective_routes WHERE response_id=? AND result_id=? AND cycle=? ORDER BY id DESC LIMIT 1',(r['id'],m['id'],r['cycle'])).fetchone()
 frozen_advice=None
 if route:
  context=json.loads(route['body'])
  if digest(context)!=route['body_sha256']:raise AppError('Frozen study routing integrity failed',409)
  advice=context.get('advice')
  if isinstance(advice,dict) and advice.get('available') and advice.get('target')==target:
   frozen_advice={'policy_sha256':context['policy_sha256'],'route_sha256':route['body_sha256'],'route':route['route'],'advice':advice,'historical_context':context.get('replay_context')}
 return r,m,{'answer':r['answer'],'answer_hash':r['answer_hash'],'question':pkg.get('question',''),
  'rubric':pkg['criteria'],'max_mark':pkg['max_mark'],'package_id':q['id'],'package_data':q['data'],
  'candidate_hash':hashlib.sha256(r['candidate_code'].encode()).hexdigest(),'cycle':r['cycle'],
  'reference_mark':reference,'critical_reference':critical,'machine_critical_detected':detected,
  'machine':{'mark':mark,'target':target,'criteria':machine.get('criteria',[]),'flags':machine.get('flags',[]),
             'raw_dc':machine.get('raw_dc'),'calibrated_probability':frozen_advice['advice']['calibrated_probability'] if frozen_advice else machine.get('calibrated_probability'),
             'route':frozen_advice['route'] if frozen_advice else machine.get('route'),'frozen_governance':frozen_advice,'manifest':machine.get('manifest',{})},'result':machine}

def action(svc,db,u,name,data):
 if name=='replay_export':
  from .replay import export_authorized
  return export_authorized(svc,db,u,data)
 if name.startswith('replay_permission_'):
  return _permission_action(svc,db,u,name,data)
 if name=='study_protocol_create':
  svc._role(u,'owner');cid=svc._course(db,u,data.get('course_id'));config=data.get('config')
  required={'seed','machine_target','serious_error_per_10','acceptance_tolerance_per_10','purpose','retention_until','reference_annotation_reason'}
  if not isinstance(config,dict) or set(config)-{'display_mode'}!=required:raise AppError('Provide all documented study config keys')
  config=dict(config);config.setdefault('display_mode','evidence')
  if config['display_mode'] not in {'score_only','evidence'}:raise AppError('display_mode must be score_only or evidence')
  _int(config['seed'],'seed',0,2**31-1)
  if config['machine_target'] not in {'analytic_mark','fuzzy_mark'}:raise AppError('Invalid machine_target')
  _num(config['serious_error_per_10'],'serious_error_per_10',0.000001,10);_num(config['acceptance_tolerance_per_10'],'acceptance_tolerance_per_10',0,10)
  for k in ('purpose','retention_until','reference_annotation_reason'):_text(config,k,3000)
  entries=data.get('cases')
  if not isinstance(entries,list) or not 3<=len(entries)<=300 or len(entries)%3:raise AppError('Provide 3–300 unique cases in a multiple of three')
  p={'course_id':cid,'title':_text(data,'title',200),'version_label':_text(data,'version_label',100),
     'approval_reference':_text(data,'approval_reference',2000),'consent_notice':_text(data,'consent_notice',10000),'config':config}
  pid=db.execute('INSERT INTO study_protocols(course_id,title,version_label,approval_reference,consent_notice,config,protocol_sha256,author_id,created_at) VALUES(?,?,?,?,?,?,?,?,?)',
     (cid,p['title'],p['version_label'],p['approval_reference'],p['consent_notice'],_json(config),digest(p),u['id'],_now())).lastrowid
  p['id']=pid;seen=set();snapshot_bytes=0
  for entry in entries:
   if not isinstance(entry,dict):raise AppError('Each case must be an object')
   r,m,s=_snapshot(svc,db,u,p,entry)
   if r['id'] in seen:raise AppError('Duplicate study response')
   encoded=_json(s);snapshot_bytes+=len(encoded.encode('utf-8'))
   if snapshot_bytes>32*1024*1024:raise AppError('Frozen study cases exceed 32 MiB; use smaller approved case blocks',413)
   seen.add(r['id']);db.execute('INSERT INTO study_cases(protocol_id,response_id,result_id,snapshot,snapshot_sha256) VALUES(?,?,?,?,?)',(pid,r['id'],m['id'],encoded,digest(s)))
  svc._audit(db,u['id'],name,pid,cid,{'protocol_sha256':digest({k:p[k] for k in ('course_id','title','version_label','approval_reference','consent_notice','config')}),'cases':len(seen)})
  return {'id':pid,'status':'pending_independent_approval'}
 if name in {'study_start','study_view','study_judge','study_reveal','study_event'}:
  if name=='study_view':return _view(db,u,data.get('assignment_id'))
  a,p,s=_assignment(db,u,data.get('assignment_id'))
  if a['finished_at'] is not None:raise AppError('This study assignment is already complete',409)
  if name=='study_start':
   if a['started_at'] is None:
    now=time.time();db.execute('UPDATE study_assignments SET started_at=?,revealed_at=? WHERE id=?',(now,now if a['condition']=='machine_first' else None,a['id']));_event(db,p,u,'start',{'condition':a['condition']},a['id'])
   return _view(db,u,a['id'])
  if a['started_at'] is None:raise AppError('Start the case first',409)
  if name=='study_reveal':
   if a['condition']!='human_first':raise AppError('Machine reveal is only available in the human-first condition',403)
   if not db.execute("SELECT 1 FROM study_judgments WHERE assignment_id=? AND stage='initial'",(a['id'],)).fetchone():raise AppError('Commit your independent initial judgment before reveal',409)
   if a['revealed_at'] is None:db.execute('UPDATE study_assignments SET revealed_at=? WHERE id=?',(time.time(),a['id']));_event(db,p,u,'reveal',aid=a['id'])
   return _view(db,u,a['id'])
  if name=='study_event':
   kind=data.get('kind')
   if kind not in {'focus','blur','evidence_open'}:raise AppError('Unsupported study event')
   if kind=='evidence_open' and (p['config'].get('display_mode','evidence')=='score_only' or a['condition']=='unaided' or a['revealed_at'] is None):raise AppError('Machine evidence is unavailable in this study condition',403)
   _event(db,p,u,kind,{'label':str(data.get('label',''))[:200]},a['id']);return {'recorded':True}
  stage=data.get('stage')
  if stage not in {'initial','final'}:raise AppError('Judgment stage must be initial or final')
  initial=db.execute("SELECT 1 FROM study_judgments WHERE assignment_id=? AND stage='initial'",(a['id'],)).fetchone()
  if stage=='final' and (not initial or a['condition']=='human_first' and a['revealed_at'] is None):raise AppError('Commit initial judgment and complete the permitted reveal first',409)
  entries=data.get('criterion_marks')
  if not isinstance(entries,list) or len(entries)!=len(s['rubric']):raise AppError('Provide each criterion mark exactly once')
  marks={};maximum={c['id']:c['max_mark'] for c in s['rubric']}
  for entry in entries:
   if not isinstance(entry,dict) or set(entry)!={'id','mark'} or not isinstance(entry['id'],str) or entry['id'] not in maximum or entry['id'] in marks:raise AppError('Invalid or duplicated criterion')
   marks[entry['id']]=_num(entry['mark'],'criterion mark',0,maximum[entry['id']])
  total=sum(marks.values());critical=_int(data.get('critical_error'),'critical_error',0,1);confidence=_int(data.get('confidence'),'confidence',1,5)
  intervention=data.get('intervention')
  if intervention not in INTERVENTIONS:raise AppError('Unknown intervention')
  reason=_text(data,'reason',5000)
  now=time.time();db.execute('INSERT INTO study_judgments VALUES(?,?,?,?,?,?,?,?,?)',(a['id'],stage,_json(entries),total,critical,reason,intervention,confidence,now))
  if stage=='final':db.execute('UPDATE study_assignments SET finished_at=? WHERE id=?',(now,a['id']))
  _event(db,p,u,'judgment',{'stage':stage},a['id']);return _view(db,u,a['id'])
 p=_protocol(db,data.get('protocol_id'))
 if name in {'study_consent','study_withdraw','study_feedback'}:
  part=_participant(db,u,p,consent=name=='study_feedback');_open(p)
  if name=='study_consent':
   if data.get('accepted') is not True or data.get('protocol_sha256')!=p['protocol_sha256']:raise AppError('Explicit acceptance of the displayed protocol version is required')
   if not part['consented_at']:db.execute('UPDATE study_participants SET consented_at=?,consent_digest=? WHERE protocol_id=? AND user_id=?',(_now(),p['protocol_sha256'],p['id'],u['id']));_event(db,p,u,'consent',{'protocol_sha256':p['protocol_sha256']})
   return {'consented':True}
  if name=='study_withdraw':
   db.execute('UPDATE study_participants SET withdrawn_at=? WHERE protocol_id=? AND user_id=?',(_now(),p['id'],u['id']));_event(db,p,u,'withdraw',{'reason':_text(data,'reason',2000)});return {'withdrawn':True,'retention':'Existing records are retained under the recorded protocol; no further tasks are permitted.'}
  if db.execute('SELECT 1 FROM study_assignments WHERE protocol_id=? AND participant_id=? AND finished_at IS NULL',(p['id'],u['id'])).fetchone() or not db.execute('SELECT 1 FROM study_assignments WHERE protocol_id=? AND participant_id=?',(p['id'],u['id'])).fetchone():raise AppError('Complete your allocated block before the questionnaire',409)
  items=data.get('items');comments=data.get('comments',{})
  if not isinstance(items,list) or len(items)!=10 or any(v is not None and (isinstance(v,bool) or not isinstance(v,int) or not 1<=v<=5) for v in items):raise AppError('Provide ten 1–5 ratings, using null for not applicable')
  if not isinstance(comments,dict) or set(comments)-{'missing_evidence','confusing_display','time_saved_or_wasted','force_review'} or any(not isinstance(v,str) or len(v)>3000 for v in comments.values()):raise AppError('Invalid questionnaire comments')
  comp=data.get('raw_dc_is_probability')
  if not isinstance(comp,bool):raise AppError('Answer the raw-DC comprehension check true or false')
  db.execute('INSERT INTO study_feedback VALUES(?,?,?,?,?,?)',(p['id'],u['id'],_json(items),_json(comments),int(not comp),_now()));_event(db,p,u,'feedback');return {'recorded':True}
 _manager(svc,db,u,p)
 if name=='study_protocol_approve':
  svc._role(u,'moderator')
  if p['approved_by'] or p['closed_at'] or p['author_id']==u['id']:raise AppError('Independent first approval is required',409)
  db.execute('UPDATE study_protocols SET approved_by=?,approved_at=? WHERE id=?',(u['id'],_now(),p['id']));_event(db,p,u,'approve');return {'approved':True}
 _open(p)
 if name=='study_close':
  svc._role(u,'owner','moderator');db.execute('UPDATE study_protocols SET closed_at=? WHERE id=?',(_now(),p['id']));_event(db,p,u,'close',{'reason':_text(data,'reason',2000)});return {'closed':True}
 if name=='study_invite':
  svc._role(u,'owner');ids=data.get('user_ids')
  if not isinstance(ids,list) or not 1<=len(ids)<=300:raise AppError('Provide unique participant user IDs')
  ids=[_id(uid,'user_id') for uid in ids]
  if len(set(ids))!=len(ids):raise AppError('Provide unique participant user IDs')
  if db.execute('SELECT 1 FROM study_assignments WHERE protocol_id=?',(p['id'],)).fetchone():raise AppError('The allocated study roster is frozen',409)
  for uid in ids:
   target=svc._user(db,{'id':_id(uid,'user_id')})
   if target['role']!='reviewer' or db.execute('SELECT 1 FROM course_members WHERE user_id=? AND course_id=?',(uid,p['course_id'])).fetchone():raise AppError('Invite dedicated reviewer accounts without source-course membership',409)
   _guard_unseen_cases(db,uid,p['id'])
   db.execute('INSERT INTO study_participants(protocol_id,user_id,invited_by,invited_at) VALUES(?,?,?,?)',(p['id'],uid,u['id'],_now()))
  _event(db,p,u,'invite',{'count':len(ids)});return {'invited':len(ids)}
 if name=='study_allocate':
  svc._role(u,'owner')
  if db.execute('SELECT 1 FROM study_assignments WHERE protocol_id=?',(p['id'],)).fetchone():raise AppError('Study allocation is already frozen',409)
  rows=db.execute('SELECT user_id FROM study_participants WHERE protocol_id=? AND withdrawn_at IS NULL ORDER BY user_id',(p['id'],)).fetchall();people=[r[0] for r in rows]
  if len(people)<3 or len(people)%3:raise AppError('Counterbalance requires a multiple of three consenting participants',409)
  for uid in people:
   _participant(db,svc._user(db,{'id':uid}),p);_guard_unseen_cases(db,uid,p['id'])
  cases=[r[0] for r in db.execute('SELECT id FROM study_cases WHERE protocol_id=? ORDER BY id',(p['id'],))]
  rng=random.Random(p['config']['seed']);rng.shuffle(people);rng.shuffle(cases)
  # Randomized Latin-square rotations balance every case across conditions and
  # condition positions across each group of three; no participant repeats a case.
  count=0
  for index,uid in enumerate(people):
   rotation=index%3;order=cases[rotation:]+cases[:rotation]
   for position,cid in enumerate(order,1):
    original=cases.index(cid);condition=CONDITIONS[(original+rotation)%3]
    db.execute('INSERT INTO study_assignments(protocol_id,participant_id,case_id,condition,position) VALUES(?,?,?,?,?)',(p['id'],uid,cid,condition,position));count+=1
  _event(db,p,u,'allocate',{'seed':p['config']['seed'],'participants':people,'cases':cases,'algorithm':'latin-square-rotation-v1'});return {'assignments':count,'counterbalanced':True}
 raise AppError('Unknown study action',404)

def state(svc,db,u):
 out={'export_permissions':[],'protocols':[],'invitations':[],'assignments':[],'questionnaire':QUESTIONNAIRE,'caveat':CAVEAT,'participant_mode':False}
 if u['role'] in MANAGERS:
  out['export_permissions']=[dict(r) for r in db.execute('SELECT x.*,p.course_id FROM replay_export_permissions x JOIN packages p ON p.id=x.package_id JOIN course_members m ON m.course_id=p.course_id WHERE m.user_id=? ORDER BY x.id DESC',(u['id'],))]
 for r in db.execute('SELECT id FROM study_protocols ORDER BY id DESC'):
  p=_protocol(db,r['id']);member=db.execute('SELECT 1 FROM course_members WHERE user_id=? AND course_id=?',(u['id'],p['course_id'])).fetchone()
  if u['role'] in MANAGERS and member:
   entry=dict(p);entry['cases']=[{'case_id':x['id'],'response_id':x['response_id'],'result_id':x['result_id'],'snapshot_sha256':x['snapshot_sha256'],'snapshot':json.loads(x['snapshot'])} for x in db.execute('SELECT * FROM study_cases WHERE protocol_id=?',(p['id'],))]
   
   for case in entry['cases']:
    source=db.execute('SELECT * FROM responses WHERE id=?',(case['response_id'],)).fetchone()
    if u['role']=='auditor' or not svc._visible_results(db,source,u):case.pop('snapshot',None)
   entry['participants']=[dict(x) for x in db.execute('SELECT * FROM study_participants WHERE protocol_id=?',(p['id'],))];entry['allocated']=bool(db.execute('SELECT 1 FROM study_assignments WHERE protocol_id=?',(p['id'],)).fetchone());out['protocols'].append(entry)
  part=db.execute('SELECT * FROM study_participants WHERE protocol_id=? AND user_id=?',(p['id'],u['id'])).fetchone()
  if part:
   out['participant_mode']=True
   # Invitations cannot disclose reference/model/case identifiers or scores.
   out['invitations'].append({k:p[k] for k in ('id','title','version_label','consent_notice','protocol_sha256','approved_at','closed_at')}|{'consented':bool(part['consented_at']),'withdrawn':bool(part['withdrawn_at'])})
   if u['role']=='reviewer' and not member and part['consented_at'] and not part['withdrawn_at']:
    out['assignments'].extend({k:a[k] for k in ('id','protocol_id','position','condition','started_at','finished_at')} for a in db.execute('SELECT * FROM study_assignments WHERE protocol_id=? AND participant_id=? ORDER BY position',(p['id'],u['id'])))
 return {'study':out}

def _metrics(db,p):
 rows=[]
 for a in db.execute('SELECT a.*,c.snapshot FROM study_assignments a JOIN study_cases c ON c.id=a.case_id WHERE a.protocol_id=?',(p['id'],)):
  s=json.loads(a['snapshot']);js={j['stage']:dict(j) for j in db.execute('SELECT * FROM study_judgments WHERE assignment_id=?',(a['id'],))};f=js.get('final');initial=js.get('initial');tol=p['config']['acceptance_tolerance_per_10']*s['max_mark']/10;threshold=p['config']['serious_error_per_10']*s['max_mark']/10
  score_bad=abs(s['machine']['mark']-s['reference_mark'])>=threshold;critical_bad=bool(s['critical_reference'] and not s['machine_critical_detected']);machine_bad=score_bad or critical_bad
  rows.append({'assignment_id':a['id'],'participant_id':a['participant_id'],'condition':a['condition'],'case_id':a['case_id'],'position':a['position'],'completed':bool(f),
   'absolute_error':abs(f['mark']-s['reference_mark']) if f else None,'error_per_10':abs(f['mark']-s['reference_mark'])*10/s['max_mark'] if f else None,
   'critical_miss':int(bool(s['critical_reference'] and not f['critical_error'])) if f else None,
   'machine_error_opportunity':int(machine_bad and a['condition']!='unaided' and f is not None),
   'machine_error_accepted':int(machine_bad and a['condition']!='unaided' and f is not None and ((score_bad and abs(f['mark']-s['machine']['mark'])<=tol) or (critical_bad and not f['critical_error']))),
   'elapsed_seconds':max(0,a['finished_at']-a['started_at']) if f else None,
   'initial_mark':initial['mark'] if initial else None,'final_mark':f['mark'] if f else None,'reference_mark':s['reference_mark'],'machine_mark':s['machine']['mark'],
   'shift_toward_machine':abs(initial['mark']-s['machine']['mark'])-abs(f['mark']-s['machine']['mark']) if initial and f and a['condition']=='human_first' else None})
 result=[]
 for cond in CONDITIONS:
  selected=[r for r in rows if r['condition']==cond];completed=[r for r in selected if r['completed']];den=sum(r['machine_error_opportunity'] for r in completed);num=sum(r['machine_error_accepted'] for r in completed)
  result.append({'protocol_id':p['id'],'course_id':p['course_id'],'condition':cond,'display_mode':p['config'].get('display_mode','evidence'),'assigned':len(selected),'completed':len(completed),'missing':len(selected)-len(completed),'reviewers':len({r['participant_id'] for r in completed}),
   'mae_per_10':statistics.mean(r['error_per_10'] for r in completed) if completed else None,'critical_misses':sum(r['critical_miss'] for r in completed),'median_elapsed_seconds':statistics.median(r['elapsed_seconds'] for r in completed) if completed else None,
   'machine_error_acceptance_numerator':num if cond!='unaided' else None,'machine_error_acceptance_denominator':den if cond!='unaided' else None,'machine_error_acceptance_rate':num/den if den else None,
   'mean_shift_toward_machine':statistics.mean(r['shift_toward_machine'] for r in completed) if completed and cond=='human_first' else None})
 return rows,result

def report(svc,db,u,data):
 svc._role(u,*MANAGERS);kind=data.get('kind')
 if kind not in REPORT_KINDS:raise AppError('Unknown study report')
 requested=data.get('course_id');rows=[];scopes=[]
 for entry in state(svc,db,u)['study']['protocols']:
  if requested not in (None,'') and entry['course_id']!=_id(requested,'course_id'):continue
  p=_protocol(db,entry['id'])
  if u['role']!='auditor' and any('snapshot' not in case for case in entry['cases']):raise AppError('Study report is unavailable while source results are hidden by current marking controls',403)
  scopes.append(p['course_id']);detail,metrics=_metrics(db,p)
  if kind=='study_metrics':rows.extend(metrics)
  elif kind=='study_assignments':rows.extend({'protocol_id':p['id'],'course_id':p['course_id'],'display_mode':p['config'].get('display_mode','evidence'),**r} for r in detail)
  elif kind=='study_protocols':rows.append(entry)
  elif kind=='study_judgments':rows.extend({'protocol_id':p['id'],'course_id':p['course_id'],**dict(r)} for r in db.execute('SELECT j.* FROM study_judgments j JOIN study_assignments a ON a.id=j.assignment_id WHERE a.protocol_id=?',(p['id'],)))
  elif kind=='study_events':rows.extend({'course_id':p['course_id'],**dict(r)} for r in db.execute('SELECT * FROM study_events WHERE protocol_id=? ORDER BY id',(p['id'],)))
  elif kind=='study_feedback':rows.extend({'course_id':p['course_id'],**dict(r)} for r in db.execute('SELECT * FROM study_feedback WHERE protocol_id=?',(p['id'],)))
 if requested not in (None,''):svc._course(db,u,requested)
 
 if u['role']=='auditor':
  for row in rows:
   for key in ('reason','comments','criterion_marks','payload'): 
    if key in row:row[key]='[restricted free text]'
 columns=list(dict.fromkeys(k for row in rows for k in row)) or ['protocol_id','course_id']
 for cid in set(scopes):svc._audit(db,u['id'],'report_requested',kind,cid,{'rows':len(rows)})
 return {'title':kind.replace('_',' ').title(),'columns':columns,'rows':rows,'metadata':{'kind':kind,'generated_at':_now(),'generated_by':u['username'],'row_count':len(rows),'course_ids':sorted(set(scopes)),'caveat':CAVEAT,'analysis':'Descriptive only; retain participant/case clustering in predeclared paired or mixed-effects analysis. Questionnaire items are not collapsed into an unvalidated trust scale.'}}


def _permission_action(svc,db,u,name,data):
 from datetime import datetime, timezone
 from .replay import source_export_allowed
 if name=='replay_permission_request':
  svc._role(u,'owner','analyst');p=svc._package(db,u,data.get('package_id'))
  if p['status']!='approved':raise AppError('Export permission requires an approved package',409)
  source_export_allowed(db,p)
  grantee=svc._user(db,{'id':_id(data.get('grantee_id'),'grantee_id')});svc._role(grantee,'moderator','analyst');svc._course(db,grantee,p['course_id'])
  raw=_text(data,'expires_at',100)
  try:
   expiry=datetime.fromisoformat(raw.replace('Z','+00:00'))
   if expiry.tzinfo is None or expiry<=datetime.now(timezone.utc):raise ValueError()
  except ValueError:raise AppError('expires_at must be a future ISO timestamp with timezone')
  expiry=expiry.astimezone(timezone.utc).isoformat(timespec='seconds').replace('+00:00','Z')
  ident=db.execute('INSERT INTO replay_export_permissions(package_id,grantee_id,package_sha256,purpose,rights_reference,expires_at,requested_by,requested_at) VALUES(?,?,?,?,?,?,?,?)',
   (p['id'],grantee['id'],hashlib.sha256(p['data'].encode()).hexdigest(),_text(data,'purpose',2000),_text(data,'rights_reference',5000),expiry,u['id'],_now())).lastrowid
  svc._audit(db,u['id'],name,ident,p['course_id'],{'package_id':p['id'],'grantee_id':grantee['id']});return {'id':ident}
 row=db.execute('SELECT * FROM replay_export_permissions WHERE id=?',(_id(data.get('permission_id'),'permission_id'),)).fetchone()
 if not row:raise AppError('Export permission not found',404)
 p=svc._package(db,u,row['package_id']);svc._role(u,'moderator')
 if name=='replay_permission_approve':
  source_export_allowed(db,p)
  if row['approved_by'] or row['revoked_at'] or row['expires_at']<=_now() or u['id'] in {row['requested_by'],row['grantee_id']}:raise AppError('Independent approval of a current permission is required',409)
  db.execute('UPDATE replay_export_permissions SET approved_by=?,approved_at=? WHERE id=?',(u['id'],_now(),row['id']))
 else:
  if row['revoked_at']:raise AppError('Permission already revoked',409)
  db.execute('UPDATE replay_export_permissions SET revoked_at=? WHERE id=?',(_now(),row['id']))
 svc._audit(db,u['id'],name,row['id'],p['course_id']);return {'recorded':True}
