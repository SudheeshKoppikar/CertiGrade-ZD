"""Approved, expiring selective FORMATIVE routing; official marks stay independent.

No route/check writes responses.final_mark, responses.status or released_at.
Every quick/audit evidence exposure disqualifies that account from subsequent
official blind assessment via guard_official_participant().
"""
import hashlib
import json
import math
import secrets
from datetime import datetime, timezone
from .service import AppError, _id, _json, _now, _text
from . import governance, workflow

ACTIONS={'selective_policy_create','selective_policy_approve','selective_policy_status',
         'selective_route','selective_assign','selective_inspect','selective_check'}
READ_ACTIONS=set()  # Inspection records evidence exposure, so it is a mutation.
ROLES={'owner','operator','reviewer','moderator','release','analyst','auditor'}
REPORT_ROLES={k:{'owner','operator','release','analyst','auditor'} for k in
              ('selective_policies','selective_routes','selective_checks')}
REPORT_KINDS=tuple(REPORT_ROLES)
FIELDS={'starts_at','expires_at','accept_probability','quick_probability','max_interval_width_fraction',
        'audit_rate','consequential_boundaries','authorization_reference'}
CAVEAT='FORMATIVE feedback only. Official summative marks require independent reviews, moderation and separate release. Policy approval does not establish model accuracy or VCET acceptance.'


def digest(value): return hashlib.sha256(_json(value).encode()).hexdigest()


def _stamp(value):
    if not isinstance(value,str) or len(value)>50:raise AppError('Use an ISO timestamp with timezone')
    try:
        dt=datetime.fromisoformat(value.replace('Z','+00:00'))
        if dt.tzinfo is None:raise ValueError()
        return dt.astimezone(timezone.utc)
    except (ValueError,OverflowError) as exc:raise AppError('Use an ISO timestamp with timezone') from exc


def _config(value):
    if not isinstance(value,dict) or set(value)!=FIELDS:raise AppError('Provide every selective policy field without unknown fields')
    out=dict(value);start=_stamp(out['starts_at']);end=_stamp(out['expires_at'])
    if not 0<(end-start).total_seconds()<=366*86400:raise AppError('Policy interval must be positive and at most 366 days')
    for key in ('accept_probability','quick_probability','max_interval_width_fraction','audit_rate'):
        v=out[key]
        if isinstance(v,bool) or not isinstance(v,(int,float)) or not math.isfinite(v) or not 0<=v<=1:raise AppError(key+' must lie in [0,1]')
    if out['quick_probability']>=out['accept_probability']:raise AppError('quick_probability must be below accept_probability')
    if out['audit_rate']<.01:raise AppError('audit_rate must be at least 0.01')
    boundaries=out['consequential_boundaries']
    if not isinstance(boundaries,list) or len(boundaries)>20 or any(isinstance(v,bool) or not isinstance(v,(int,float)) or not math.isfinite(v) or not 0<v<1 for v in boundaries):raise AppError('Provide at most 20 normalized boundaries strictly between 0 and 1')
    if len(set(boundaries))!=len(boundaries):raise AppError('Duplicate boundary')
    out['consequential_boundaries']=sorted(boundaries)
    out['authorization_reference']=_text(out,'authorization_reference',2000)
    out['starts_at']=start.isoformat();out['expires_at']=end.isoformat()
    return out


def _version(data):
    n=data.get('expected_version')
    if type(n) is not int or n<0:raise AppError('expected_version must be a nonnegative integer')
    return n


def _policy(svc,db,user,pid):
    row=db.execute('SELECT p.*,a.approved_by,a.approved_at FROM selective_policies p LEFT JOIN selective_policy_approvals a ON a.policy_id=p.id WHERE p.id=?',(_id(pid,'policy_id'),)).fetchone()
    if not row:raise AppError('Selective policy not found',404)
    if user is not None:svc._course(db,user,row['course_id'])
    p=dict(row);p['body']=json.loads(p['body'])
    if digest(p['body'])!=p['body_sha256']:raise AppError('Selective policy integrity failure',409)
    last=db.execute('SELECT status FROM selective_policy_events WHERE policy_id=? ORDER BY id DESC LIMIT 1',(p['id'],)).fetchone()
    p['status']=last['status'] if last else 'active' if p['approved_by'] else 'draft'
    return p


def _active(svc,db,user,p,now=None):
    if not p['approved_by'] or p['status']!='active':raise AppError('Selective policy is unapproved or suspended',409)
    latest=db.execute('SELECT MAX(p.version) FROM selective_policies p JOIN selective_policy_approvals a ON a.policy_id=p.id WHERE p.package_id=? AND p.context=?',(p['package_id'],p['context'])).fetchone()[0]
    if p['version']!=latest:raise AppError('Selective policy has been superseded',409)
    now=now or datetime.now(timezone.utc)
    if not _stamp(p['body']['starts_at'])<=now<_stamp(p['body']['expires_at']):raise AppError('Selective policy has not started or has expired',409)
    author=svc._user(db,{'id':p['author_id']});svc._role(author,'owner');svc._course(db,author,p['course_id'],True)
    approver=svc._user(db,{'id':p['approved_by']});svc._role(approver,'moderator');svc._course(db,approver,p['course_id'])
    asset=governance._asset(svc,db,user or author,p['asset_id'],True)
    if asset['status']!='active' or asset['package_id']!=p['package_id']:raise AppError('Matching active calibration asset is required',409)
    from .curriculum import guard_active_package
    package=db.execute('SELECT * FROM packages WHERE id=?',(p['package_id'],)).fetchone()
    if not package or package['status']!='approved':raise AppError('Selective policy package is no longer approved',409)
    guard_active_package(svc,db,package)
    governance._validate_asset_labels(svc,db,user or author,asset)
    from . import assurance
    health=assurance.monitoring_health(db,asset['id'])
    if not health['available']:raise AppError('Selective monitoring unavailable: '+health['reason'],409)
    cfg=asset['body']['config'];b=p['body']
    if b['accept_probability']<cfg['accept_probability'] or b['quick_probability']<cfg['quick_probability'] or b['max_interval_width_fraction']>cfg['max_interval_width_fraction']:raise AppError('Selective thresholds cannot weaken the approved calibration contract',409)
    return asset,author


def guard_official_participant(db,response,user):
    """Root must call before official review, moderation and release."""
    if db.execute('SELECT 1 FROM selective_exposures WHERE response_id=? AND user_id=?',(response['id'],user['id'])).fetchone():
        raise AppError('Formative quick-check or audit exposure excludes you from official blind assessment of this response',409)


def _case(svc,db,user,rid):
    route=db.execute('SELECT * FROM selective_routes WHERE id=?',(_id(rid,'route_id'),)).fetchone()
    if not route:raise AppError('Selective route not found',404)
    svc._course(db,user,route['course_id']);r=dict(route);r['body']=json.loads(r['body'])
    if digest(r['body'])!=r['body_sha256']:raise AppError('Selective route integrity failure',409)
    response=svc._response(db,user,{'response_id':r['response_id']})
    return r,response


def _fresh(svc,db,user,r,response):
    if db.execute('SELECT MAX(version) FROM selective_routes WHERE response_id=? AND policy_id=?',(r['response_id'],r['policy_id'])).fetchone()[0]!=r['version']:raise AppError('A newer route supersedes this record',409)
    if r['cycle']!=response['cycle'] or response['status'] in {'withdrawn','appeal_open'}:raise AppError('Response cycle or status changed',409)
    workflow.guard_package(svc,db,response['package_id'],response['id'])
    p=_policy(svc,db,user,r['policy_id']);asset,author=_active(svc,db,user,p)
    latest=db.execute('SELECT id FROM results WHERE response_id=? ORDER BY id DESC LIMIT 1',(response['id'],)).fetchone()
    if not latest or latest['id']!=r['result_id']:raise AppError('A newer or missing machine result invalidates this route',409)
    advice=governance.assess(svc,db,user or author,asset,response)
    if not advice['available'] or digest(advice)!=r['body']['advice_sha256']:raise AppError('Calibrated advice changed or is no longer available',409)
    return p,advice


def _route(svc,db,user,response,p,data):
    key=_text(data,'idempotency_key',200);actor=user['id'] if user else None;actor_key='user:'+str(actor) if actor else 'system'
    request_hash=digest({'response_id':response['id'],'policy_id':p['id'],'expected_version':_version(data)})
    prior=db.execute('SELECT * FROM selective_routes WHERE actor_key=? AND idempotency_key=?',(actor_key,key)).fetchone()
    if prior:
        if prior['request_hash']!=request_hash:raise AppError('Idempotency key has different routing parameters',409)
        return {'id':prior['id'],'version':prior['version'],'route':prior['route'],'replayed_request':True,'official_release':False}
    version=db.execute('SELECT COALESCE(MAX(version),0) FROM selective_routes WHERE response_id=? AND policy_id=?',(response['id'],p['id'])).fetchone()[0]
    if _version(data)!=version:raise AppError('Route changed; refresh before routing again',409)
    if response['package_id']!=p['package_id']:raise AppError('Policy and response package differ',409)
    latest=db.execute('SELECT * FROM results WHERE response_id=? ORDER BY id DESC LIMIT 1',(response['id'],)).fetchone()
    result_id=latest['id'] if latest else None
    frozen_asset=db.execute('SELECT body_sha256 FROM governance_assets WHERE id=?',(p['asset_id'],)).fetchone()
    evaluated_at=datetime.now(timezone.utc)
    replay_context={'evaluated_at':evaluated_at.isoformat(timespec='microseconds'),'eligibility_passed':False,'failure_reason':None,
                    'asset_sha256':frozen_asset['body_sha256'] if frozen_asset else None,
                    'policy_status_at_routing':p['status']}
    body={'context':p['context'],'policy_sha256':p['body_sha256'],'response_hash':response['answer_hash'],
          'cycle':response['cycle'],'result_id':result_id,'result_sha256':hashlib.sha256((latest['result_json'] or '').encode()).hexdigest() if latest else None,
          'advice':None,'advice_sha256':None,'route':'FULL_REVIEW','reason':'','sampled_for_audit':False,
          'formative_mark':None,'official_route':'FULL_REVIEW','official_release':False,'caveat':CAVEAT,
          'replay_context':replay_context}
    try:
        asset,author=_active(svc,db,user,p,now=evaluated_at)
        workflow.guard_package(svc,db,response['package_id'],response['id'])
        if response['status'] in {'withdrawn','appeal_open'}:raise AppError('Withdrawn or appealed responses require full review',409)
        replay_context['eligibility_passed']=True
        advice=governance.assess(svc,db,user or author,asset,response)
        body['advice']=advice;body['advice_sha256']=digest(advice)
        if not advice['available']:raise AppError(advice['reason'],409)
        if p['context']=='summative':raise AppError('Summative context always requires the official independent faculty workflow',409)
        maximum=asset['body']['binding']['max_mark'];cfg=p['body']
        low,high=advice['interval_low'],advice['interval_high']
        if any(low<=boundary*maximum<=high for boundary in cfg['consequential_boundaries']):raise AppError('Conformal interval crosses a configured consequential boundary',409)
        if (high-low)/maximum>cfg['max_interval_width_fraction']+1e-12:raise AppError('Conformal interval exceeds policy width',409)
        probability=advice['calibrated_probability']
        sample_key=digest({'seed':cfg['audit_seed'],'response_id':response['id'],'cycle':response['cycle'],'policy_id':p['id']})
        fraction=int(sample_key,16)/2**256
        body.update(audit_sample_sha256=sample_key,audit_fraction=fraction,audit_rate=cfg['audit_rate'])
        if probability>=cfg['accept_probability']:
            sampled=fraction<cfg['audit_rate'];body.update(route='AUDIT_REVIEW' if sampled else 'AUTO_ACCEPT',sampled_for_audit=sampled,
                formative_mark=None if sampled else advice['prediction'],reason='Selected for formative faculty audit before feedback' if sampled else 'Approved formative auto-accept policy satisfied')
        elif probability>=cfg['quick_probability']:body.update(route='QUICK_VERIFY',reason='Formative quick verification is required')
        else:body['reason']='Calibrated probability is below quick-verification threshold'
    except AppError as exc:
        body.update(route='FULL_REVIEW',reason=str(exc),formative_mark=None)
        if not replay_context['eligibility_passed']:replay_context['failure_reason']=str(exc)
    rid=db.execute('INSERT INTO selective_routes(course_id,response_id,result_id,policy_id,cycle,version,route,body,body_sha256,actor_id,actor_key,idempotency_key,request_hash,created_at) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?)',
        (response['course_id'],response['id'],result_id,p['id'],response['cycle'],version+1,body['route'],_json(body),digest(body),actor,actor_key,key,request_hash,_now())).lastrowid
    svc._audit(db,actor,'selective_route',rid,response['course_id'],{'route':body['route'],'context':p['context'],'body_sha256':digest(body),'official_release':False})
    return {'id':rid,'version':version+1,'route':body['route'],'body':body,'official_release':False}


def route_result(svc,db,response,result=None):
    """Hook after persisted result + response transition. No policy is a no-op."""
    response=dict(response);outputs=[]
    latest=db.execute('SELECT id FROM results WHERE response_id=? ORDER BY id DESC LIMIT 1',(response['id'],)).fetchone()
    if not latest:return outputs
    for row in db.execute('SELECT p.id FROM selective_policies p JOIN selective_policy_approvals a ON a.policy_id=p.id WHERE p.package_id=? AND NOT EXISTS(SELECT 1 FROM selective_policies newer JOIN selective_policy_approvals na ON na.policy_id=newer.id WHERE newer.package_id=p.package_id AND newer.context=p.context AND newer.version>p.version)',(response['package_id'],)):
        p=_policy(svc,db,None,row['id']);key=f'system:{response["id"]}:{response["cycle"]}:{latest["id"]}:{p["id"]}'
        prior=db.execute("SELECT version,request_hash FROM selective_routes WHERE actor_key='system' AND idempotency_key=?",(key,)).fetchone()
        version=prior['version']-1 if prior else db.execute('SELECT COALESCE(MAX(version),0) FROM selective_routes WHERE response_id=? AND policy_id=?',(response['id'],p['id'])).fetchone()[0]
        outputs.append(_route(svc,db,None,response,p,{'expected_version':version,'idempotency_key':key}))
    return outputs


def _eligible_checker(svc,db,user,response):
    svc._role(user,'reviewer','moderator');svc._course(db,user,response['course_id'],True)
    workflow.guard_package(svc,db,response['package_id'],response['id'])
    if workflow._participated(db,response['id'],user['id']):raise AppError('An official participant cannot perform an independent formative check of this response',409)
    if workflow._informed(db,response,user['id']):raise AppError('Issue reporters or investigators cannot perform affected formative checks',409)
    if db.execute('SELECT 1 FROM workflow_conflicts WHERE response_id=? AND user_id=?',(response['id'],user['id'])).fetchone():raise AppError('A recused person cannot perform the formative check',409)
    package=db.execute('SELECT author_id,approved_by FROM packages WHERE id=?',(response['package_id'],)).fetchone()
    if user['id'] in {package['author_id'],package['approved_by']}:raise AppError('Package author/approver cannot independently perform this formative check',409)


def action(svc,db,user,name,data):
    if name=='selective_policy_create':
        svc._role(user,'owner');package=svc._package(db,user,data.get('package_id'));asset=governance._asset(svc,db,user,data.get('asset_id'),True)
        if package['status']!='approved' or asset['package_id']!=package['id']:raise AppError('Select an approved package and matching calibration asset',409)
        context=data.get('context')
        if context not in {'formative','summative'}:raise AppError('context must be formative or summative')
        body=_config(data.get('config'));body['audit_seed']=secrets.token_hex(32)
        old=db.execute('SELECT COALESCE(MAX(version),0) FROM selective_policies WHERE package_id=? AND context=?',(package['id'],context)).fetchone()[0]
        if _version(data)!=old:raise AppError('Policy version changed; refresh',409)
        pid=db.execute('INSERT INTO selective_policies(course_id,package_id,asset_id,context,title,version,body,body_sha256,author_id,reason,created_at) VALUES(?,?,?,?,?,?,?,?,?,?,?)',
            (package['course_id'],package['id'],asset['id'],context,_text(data,'title',150),old+1,_json(body),digest(body),user['id'],_text(data,'reason',5000),_now())).lastrowid
        svc._audit(db,user['id'],name,pid,package['course_id'],{'context':context,'version':old+1,'body_sha256':digest(body)})
        return {'id':pid,'version':old+1,'status':'draft'}
    if name=='selective_policy_approve':
        svc._role(user,'moderator');p=_policy(svc,db,user,data.get('policy_id'))
        if p['author_id']==user['id']:raise AppError('Independent selective policy approval is required',403)
        if p['approved_by']:raise AppError('Policy is already approved',409)
        latest=db.execute('SELECT MAX(version) FROM selective_policies WHERE package_id=? AND context=?',(p['package_id'],p['context'])).fetchone()[0]
        if p['version']!=latest:raise AppError('Only the latest policy proposal can be approved',409)
        # Validate as if approved before making any approval durable.
        proposed={**p,'approved_by':user['id'],'status':'active'}
        asset=governance._asset(svc,db,user,p['asset_id'],True);governance._validate_asset_labels(svc,db,user,asset)
        if asset['status']!='active':raise AppError('Calibration asset is suspended',409)
        cfg=asset['body']['config'];b=p['body']
        if b['accept_probability']<cfg['accept_probability'] or b['quick_probability']<cfg['quick_probability'] or b['max_interval_width_fraction']>cfg['max_interval_width_fraction']:raise AppError('Selective thresholds cannot weaken the approved calibration contract',409)
        if _stamp(b['expires_at'])<=datetime.now(timezone.utc):raise AppError('Policy already expired',409)
        db.execute('INSERT INTO selective_policy_approvals VALUES(?,?,?)',(p['id'],user['id'],_now()))
        svc._audit(db,user['id'],name,p['id'],p['course_id'],{'authorization_reference':b['authorization_reference']})
        return {'id':p['id'],'status':'active','official_release':False}
    if name=='selective_policy_status':
        svc._role(user,'owner','moderator','release');p=_policy(svc,db,user,data.get('policy_id'));status=data.get('status')
        if not p['approved_by'] or status not in {'active','suspended'}:raise AppError('Use active or suspended on an approved policy')
        if user['role']=='release' and status!='suspended':raise AppError('Release authority may immediately suspend, but cannot activate selective policies',403)
        if status=='active':_active(svc,db,user,{**p,'status':'active'})
        eid=db.execute('INSERT INTO selective_policy_events(policy_id,status,actor_id,reason,created_at) VALUES(?,?,?,?,?)',(p['id'],status,user['id'],_text(data,'reason',5000),_now())).lastrowid
        svc._audit(db,user['id'],name,p['id'],p['course_id'],{'status':status,'event_id':eid})
        return {'id':p['id'],'status':status}
    if name=='selective_route':
        svc._role(user,'owner','operator');response=svc._response(db,user,data);p=_policy(svc,db,user,data.get('policy_id'))
        return _route(svc,db,user,response,p,data)
    if name=='selective_assign':
        svc._role(user,'owner','operator');r,response=_case(svc,db,user,data.get('route_id'));_fresh(svc,db,user,r,response)
        if r['route'] not in {'QUICK_VERIFY','AUDIT_REVIEW'}:raise AppError('Only quick-verification or audit routes need a formative assignment',409)
        if db.execute('SELECT 1 FROM selective_checks WHERE route_id=?',(r['id'],)).fetchone():raise AppError('Formative decision is already final',409)
        assignee=svc._user(db,{'id':_id(data.get('assigned_to'),'assigned_to')});_eligible_checker(svc,db,assignee,response)
        old=db.execute('SELECT COALESCE(MAX(version),0) FROM selective_assignments WHERE route_id=?',(r['id'],)).fetchone()[0]
        if _version(data)!=old:raise AppError('Assignment changed; refresh',409)
        aid=db.execute('INSERT INTO selective_assignments(route_id,version,assigned_to,assigned_by,reason,created_at) VALUES(?,?,?,?,?,?)',(r['id'],old+1,assignee['id'],user['id'],_text(data,'reason',5000),_now())).lastrowid
        svc._audit(db,user['id'],name,aid,r['course_id'],{'route_id':r['id'],'assigned_to':assignee['id']})
        return {'id':aid,'version':old+1}
    if name in {'selective_inspect','selective_check'}:
        r,response=_case(svc,db,user,data.get('route_id'));_eligible_checker(svc,db,user,response);p,advice=_fresh(svc,db,user,r,response)
        assigned=db.execute('SELECT * FROM selective_assignments WHERE route_id=? ORDER BY version DESC LIMIT 1',(r['id'],)).fetchone()
        if not assigned or assigned['assigned_to']!=user['id']:raise AppError('Only the currently assigned faculty member may inspect or check',403)
        if name=='selective_inspect':
            db.execute('INSERT OR IGNORE INTO selective_exposures VALUES(?,?,?,?)',(response['id'],user['id'],r['id'],_now()))
            svc._audit(db,user['id'],name,r['id'],r['course_id'],{'official_assessment_exclusion':True})
            package=svc._package(db,user,response['package_id']);result=db.execute('SELECT result_json FROM results WHERE id=?',(r['result_id'],)).fetchone()
            machine=json.loads(result['result_json'])
            def uncertainty(c):
                observations=c.get('observations',[]);risk=any(x.get('critical_error') or x.get('contradiction') or not x.get('evidence') for x in observations)
                values=c.get('view_values',[]);spread=max(values)-min(values) if values else 0
                return (not risk,-spread,str(c.get('id','')))
            criteria=sorted(machine.get('criteria',[]),key=uncertainty)
            return {'route':r,'response':dict(response),'package':dict(package),'machine_result':machine,
                    'criteria_uncertain_first':criteria,'official_assessment_exclusion':True}
        if not db.execute('SELECT 1 FROM selective_exposures WHERE response_id=? AND user_id=?',(response['id'],user['id'])).fetchone():raise AppError('Inspect the formative evidence before recording a decision',409)
        if db.execute('SELECT 1 FROM selective_checks WHERE route_id=?',(r['id'],)).fetchone():raise AppError('Formative check is immutable and already complete',409)
        outcome=data.get('outcome')
        if outcome not in {'confirm','override','escalate'}:raise AppError('Outcome must be confirm, override or escalate')
        package=json.loads(db.execute('SELECT data FROM packages WHERE id=?',(response['package_id'],)).fetchone()[0]);maximum=package['max_mark']
        critical=data.get('critical_error_missed',False)
        if type(critical) is not bool:raise AppError('critical_error_missed must be boolean')
        if critical and outcome=='confirm':raise AppError('A missed critical error requires correction or escalation',409)
        criterion_marks=[]
        mark=advice['prediction'] if outcome=='confirm' else None
        if outcome=='override':mark,criterion_marks=svc._review_marks(package,data)
        if mark is not None and (isinstance(mark,bool) or not isinstance(mark,(float,int)) or not math.isfinite(mark) or not 0<=mark<=maximum):raise AppError('Formative mark is outside the question range')
        asset=governance._asset(svc,db,user,p['asset_id'],True)
        audit_error=critical or outcome=='escalate' or (mark is not None and abs(mark-advice['prediction'])/maximum*10>asset['body']['config']['tolerance_per_10_marks']+1e-12)
        db.execute('INSERT INTO selective_checks VALUES(?,?,?,?,?,?,?,?,?,?,?,?)',(r['id'],assigned['id'],outcome,mark,_json(criterion_marks),int(critical),int(audit_error),_text(data,'feedback',20000),_text(data,'evidence',10000),_text(data,'reason',5000),user['id'],_now()))
        svc._audit(db,user['id'],name,r['id'],r['course_id'],{'outcome':outcome,'mark':mark,'audit_error':audit_error,'official_release':False})
        return {'route_id':r['id'],'outcome':outcome,'formative_mark':mark,'official_release':False}
    raise AppError('Unknown selective action',404)


def _outcome(svc,db,user,r,response):
    out={'status':'withheld','formative_mark':None,'feedback':'','reason':'','official_release':False}
    try:
        p,advice=_fresh(svc,db,user,r,response)
        if p['context']!='formative':raise AppError('Summative route has no formative feedback',409)
        check=db.execute('SELECT * FROM selective_checks WHERE route_id=?',(r['id'],)).fetchone()
        if r['route']=='AUTO_ACCEPT':out.update(status='formative_auto_accepted',formative_mark=r['body']['formative_mark'],feedback='Formative machine feedback accepted under the approved selective policy; not an official mark.')
        elif check and check['outcome']!='escalate':out.update(status='formative_faculty_verified',formative_mark=check['mark'],feedback=check['feedback'])
        else:out['reason']='Awaiting independent formative check or full official review'
    except AppError as exc:out['reason']=str(exc)
    return out


def candidate_outcomes(svc,db,course_id,candidate_code):
    """Call only after the root verifies candidate-token scope."""
    rows=[]
    for raw in db.execute('SELECT s.* FROM selective_routes s JOIN responses r ON r.id=s.response_id JOIN selective_policies p ON p.id=s.policy_id WHERE r.course_id=? AND r.candidate_code=? AND p.context=\'formative\' AND NOT EXISTS(SELECT 1 FROM selective_routes newer WHERE newer.response_id=s.response_id AND newer.policy_id=s.policy_id AND newer.version>s.version)',(course_id,candidate_code)):
        r=dict(raw);r['body']=json.loads(r['body']);response=dict(db.execute('SELECT * FROM responses WHERE id=?',(r['response_id'],)).fetchone())
        if digest(r['body'])!=r['body_sha256']:continue
        outcome=_outcome(svc,db,None,r,response)
        rows.append({'response_id':response['id'],'route_id':r['id'],'context':'formative',**outcome})
    return rows


def state(svc,db,user,*,course_id=None,full_history=False):
    out={'policies':[],'routes':[],'assignments':[],'checks':[],'staff':[],'caveat':CAVEAT}
    if user['role'] not in ROLES:return {'selective':out}
    for cidrow in db.execute('SELECT course_id FROM course_members WHERE user_id=?',(user['id'],)):
        cid=cidrow[0]
        if course_id is not None and cid!=course_id:continue
        for row in db.execute('SELECT id FROM selective_policies WHERE course_id=? ORDER BY id DESC',(cid,)):
            p=_policy(svc,db,user,row['id']);p['body'].pop('audit_seed',None);out['policies'].append(p)
        if user['role'] in {'owner','operator'}:out['staff'].extend(dict(r) for r in db.execute("SELECT u.id,u.username,u.role,m.course_id FROM users u JOIN course_members m ON m.user_id=u.id WHERE m.course_id=? AND u.active=1 AND u.role IN('reviewer','moderator')",(cid,)))
        # Reports need every retained row, whereas ordinary GUI history has a
        # bounded recent window. Never hide an active verification backlog or
        # the viewer's older assignments behind unrelated newer routes.
        query='SELECT r.* FROM selective_routes r WHERE r.course_id=?'
        params=[cid]
        if not full_history:
            query+=''' AND (r.id IN (SELECT id FROM selective_routes WHERE course_id=? ORDER BY id DESC LIMIT 500)
                OR (r.route IN('QUICK_VERIFY','AUDIT_REVIEW')
                    AND NOT EXISTS(SELECT 1 FROM selective_checks c WHERE c.route_id=r.id)
                    AND NOT EXISTS(SELECT 1 FROM selective_routes n WHERE n.response_id=r.response_id AND n.policy_id=r.policy_id AND n.version>r.version))
                OR EXISTS(SELECT 1 FROM selective_assignments a WHERE a.route_id=r.id AND a.assigned_to=?
                    AND NOT EXISTS(SELECT 1 FROM selective_assignments newer WHERE newer.route_id=a.route_id AND newer.version>a.version)))'''
            params.extend((cid,user['id']))
        for raw in db.execute(query+' ORDER BY r.id DESC',params):
            r=dict(raw);r['body']=json.loads(r['body']);response=dict(db.execute('SELECT * FROM responses WHERE id=?',(r['response_id'],)).fetchone())
            assignment=db.execute('SELECT * FROM selective_assignments WHERE route_id=? ORDER BY version DESC LIMIT 1',(r['id'],)).fetchone()
            exposed=bool(db.execute('SELECT 1 FROM selective_exposures WHERE response_id=? AND user_id=?',(response['id'],user['id'])).fetchone())
            if user['role']=='reviewer' and (not assignment or assignment['assigned_to']!=user['id']):continue
            blind=user['role'] in {'reviewer','moderator'} and not exposed
            r['decision_blinded']=blind
            if blind:
                r['route']='WITHHELD'
                r['body']={'context':r['body']['context'],'official_release':False,'reason':'Inspecting an assigned formative case excludes you from official blind assessment.'}
            else:r['current_outcome']=_outcome(svc,db,user,r,response)
            if assignment:
                item=dict(assignment)
                if blind:item['reason']='[withheld until assigned inspection]'
                out['assignments'].append(item)
            check=db.execute('SELECT * FROM selective_checks WHERE route_id=?',(r['id'],)).fetchone()
            if check and not blind:out['checks'].append(dict(check))
            out['routes'].append(r)
    return {'selective':out}


def report(svc,db,user,data):
    kind=data.get('kind')
    if kind not in REPORT_ROLES:raise AppError('Unknown selective report')
    svc._role(user,*REPORT_ROLES[kind]);cid=data.get('course_id')
    if cid not in (None,''):cid=svc._course(db,user,cid)
    info=state(svc,db,user,course_id=cid if cid not in (None,'') else None,full_history=True)['selective'];key=kind.removeprefix('selective_')
    if key=='checks':
        byid={r['id']:r for r in info['routes']};rows=[{**x,'course_id':byid[x['route_id']]['course_id'],'response_id':byid[x['route_id']]['response_id']} for x in info[key] if x['route_id'] in byid]
        columns=['route_id','course_id','response_id','assignment_id','outcome','mark','criterion_marks','critical_error_missed','audit_error','reason','evidence','feedback','checked_by','created_at']
    elif key=='policies':rows=info[key];columns=['id','course_id','package_id','asset_id','context','title','version','status','approved_by','body','body_sha256','created_at']
    else:rows=info[key];columns=['id','course_id','response_id','result_id','policy_id','cycle','version','route','body','current_outcome','body_sha256','created_at']
    rows=[{k:r.get(k) for k in columns} for r in rows if cid in (None,'') or r['course_id']==cid]
    scopes=[cid] if cid not in (None,'') else [r[0] for r in db.execute('SELECT course_id FROM course_members WHERE user_id=?',(user['id'],))]
    for scope in scopes:svc._audit(db,user['id'],'report_requested',kind,scope,{'rows':sum(r['course_id']==scope for r in rows)})
    return {'title':kind.replace('_',' ').title(),'columns':columns,'rows':rows,'metadata':{'kind':kind,'generated_at':_now(),'row_count':len(rows),'course_ids':scopes,'official_release':False,'caveat':CAVEAT}}
