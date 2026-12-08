"""Approved offline experiments, persisted jobs and controlled report exports.

Dataset/model execution is isolated from production marks. Workers authenticate
stored authority again, heartbeat their lease and fence late completion.
"""
from __future__ import annotations
import hashlib
import json
import math
import os
import re
import secrets
import threading
import time
from datetime import datetime, timezone
from .service import AppError, _id, _json, _now, _text

ACTIONS={'research_dataset_detail','research_dataset_save','research_dataset_approve','research_run_queue','research_run_cancel','research_run_recover','research_run_detail'}
READ_ACTIONS={'research_run_detail','research_dataset_detail'}
REPORT_KINDS=['research_runs','research_predictions','research_metrics','operations_metrics','intervention_pairs','intervention_summary']
REPORT_ROLES={k:{'owner','moderator','analyst','auditor'} for k in REPORT_KINDS}
REPORT_ROLES['intervention_pairs']={'owner','moderator','analyst'}
MANAGERS={'owner','moderator','analyst'}
CAVEAT='Offline research evidence. Synthetic or fixture results do not establish model accuracy, fairness or VCET acceptance. These jobs never change official marks.'

def digest(v): return hashlib.sha256(_json(v).encode()).hexdigest()
def _dataset(svc,db,user,did):
    r=db.execute('SELECT d.*,a.approved_by,a.approved_at FROM research_datasets d LEFT JOIN research_dataset_approvals a ON a.dataset_id=d.id WHERE d.id=?',(_id(did,'dataset_id'),)).fetchone()
    if not r:raise AppError('Research dataset not found',404)
    svc._course(db,user,r['course_id']);r=dict(r);r['body']=json.loads(r['body'])
    if digest(r['body'])!=r['body_sha256']:raise AppError('Research dataset digest mismatch',409)
    return r

def _run(svc,db,user,rid):
    r=db.execute('SELECT * FROM research_runs WHERE id=?',(_id(rid,'run_id'),)).fetchone()
    if not r:raise AppError('Research run not found',404)
    svc._course(db,user,r['course_id']);r=dict(r);r['config']=json.loads(r['config'])
    if digest(r['config'])!=r['config_sha256']:raise AppError('Research configuration digest mismatch',409)
    return r

def configuration(data):
    allowed={'mode','methods','seed','ratios','near_threshold','holdout_question','holdout_course','ablations','package_ids','policy','calibration','bootstrap','method_options','experiment_kind','intervention_audit'}
    if not isinstance(data,dict) or set(data)-allowed:raise AppError('Unknown research configuration fields')
    kind=data.get('experiment_kind','baseline_comparison')
    if not isinstance(kind,str) or kind not in {'baseline_comparison','paired_intervention'}:raise AppError('Unknown experiment_kind')
    if kind!='paired_intervention' and 'intervention_audit' in data:raise AppError('intervention_audit requires experiment_kind paired_intervention')
    c={'mode':'lexical','methods':['B7'] if kind=='paired_intervention' else ['B0'],'seed':42,'ratios':[.4,.2,.2,.2],'near_threshold':.9,'ablations':[],**data}
    if not isinstance(c['mode'],str) or c['mode'] not in {'lexical','synthetic','local'}:raise AppError('mode must be lexical, synthetic or local')
    if not isinstance(c['methods'],list) or not c['methods'] or any(not isinstance(m,str) or m not in {f'B{i}' for i in range(8)} for m in c['methods']) or len(set(c['methods']))!=len(c['methods']):raise AppError('Choose distinct methods B0 through B7')
    if c['mode']=='lexical' and c['methods']!=['B0']:raise AppError('Lexical mode runs B0 only')
    if isinstance(c['seed'],bool) or not isinstance(c['seed'],int) or not 0<=c['seed']<2**31:raise AppError('seed must be an integer in [0, 2^31)')
    if not isinstance(c['ratios'],list) or len(c['ratios'])!=4 or any(isinstance(v,bool) or not isinstance(v,(int,float)) or not math.isfinite(v) or v<=0 for v in c['ratios']) or not math.isclose(sum(c['ratios']),1):raise AppError('Four positive split ratios must sum to one')
    v=c['near_threshold']
    if isinstance(v,bool) or not isinstance(v,(int,float)) or not math.isfinite(v) or not 0<v<=1:raise AppError('near_threshold must lie in (0,1]')
    if not isinstance(c['ablations'],list) or len(c['ablations'])>20 or any(not isinstance(a,dict) or not isinstance(a.get('name'),str) or not 1<=len(a['name'])<=100 or not isinstance(a.get('method'),str) or a.get('method') not in {f'B{i}' for i in range(8)} or not isinstance(a.get('options',{}),dict) for a in c['ablations']):raise AppError('ablations must contain at most 20 recipes with name, method and options')
    if c['mode']=='lexical' and any(a['method']!='B0' for a in c['ablations']):raise AppError('Lexical mode ablations run B0 only')
    if kind=='paired_intervention':
        if c['mode'] not in {'synthetic','local'} or c['methods']!=['B7']:raise AppError('Paired intervention audits require synthetic or local mode and method B7')
        if c['ablations'] or any(k in c for k in ('method_options','calibration','bootstrap')):raise AppError('Paired intervention audits do not accept baseline ablations, method_options, calibration or bootstrap')
        from experiments.interventions_v142 import validate_intervention_options
        try:c['intervention_audit']=validate_intervention_options(c.get('intervention_audit',{}))
        except (ValueError,TypeError,KeyError) as exc:raise AppError('Invalid intervention options: '+str(exc)) from exc
        if c['mode']!='synthetic' and any(i.startswith('fixture_') for i in c['intervention_audit']['interventions']):raise AppError('Fixture interventions require synthetic mode')
    options=c.get('method_options',{})
    if not isinstance(options,dict) or set(options)-{'B1'} or any(k not in c['methods'] for k in options):raise AppError('method_options currently accepts requested B1 options only')
    if options or any(a['method']=='B1' for a in c['ablations']):
        from experiments.pretrained_v14 import validate_b1_options
        try:
            if options:c['method_options']={'B1':validate_b1_options(options['B1'])}
            c['ablations']=[{**a,'options':validate_b1_options(a.get('options',{}))} if a['method']=='B1' else a for a in c['ablations']]
        except (ValueError,TypeError,KeyError) as exc:raise AppError('Invalid B1 options: '+str(exc)) from exc
        b1=[*c.get('method_options',{}).values(),*(a['options'] for a in c['ablations'] if a['method']=='B1')]
        if c['mode']!='local' and any(o.get('encoder')=='local_transformer' for o in b1):raise AppError('A registered pretrained encoder requires local research mode')
    for k in ('holdout_question','holdout_course'):
        if k in c and c[k] is not None:_text(c,k,200)
    if c.get('holdout_question') and c.get('holdout_course'):raise AppError('Choose one holdout dimension')
    if 'package_ids' in c:
        if not isinstance(c['package_ids'],dict) or not 1<=len(c['package_ids'])<=100:raise AppError('package_ids maps question IDs to approved package IDs')
        c['package_ids']={str(k):_id(v,'package_id') for k,v in c['package_ids'].items()}
    for key in ('policy','calibration'):
        if key in c and not isinstance(c[key],dict):raise AppError(key+' must be an object')
    if 'bootstrap' in c and (isinstance(c['bootstrap'],bool) or not isinstance(c['bootstrap'],int) or not 100<=c['bootstrap']<=2000):raise AppError('bootstrap must be 100–2000')
    from experiments.workflow import policy_check
    try:policy_check(c.get('policy'))
    except (ValueError,TypeError,KeyError) as exc:raise AppError('Declare the approved research scoring policy: '+str(exc)) from exc
    return c

def action(svc,db,user,name,data):
    if name=='research_dataset_detail':
        svc._role(user,*MANAGERS);d=_dataset(svc,db,user,data.get('dataset_id'))
        page=_id(data.get('page',1),'page')
        rows=d.pop('body')['rows'];d.update(rows=rows[(page-1)*50:page*50],page=page,pages=math.ceil(len(rows)/50),row_count=len(rows))
        return d
    if name=='research_dataset_save':
        svc._role(user,'owner','analyst');cid=svc._course(db,user,data.get('course_id'))
        from experiments.datasets import validate_raw
        rows=data.get('rows')
        if not isinstance(rows,list) or not 8<=len(rows)<=2000:raise AppError('Provide 8–2000 pseudonymous annotated rows')
        try:rows=validate_raw(rows)
        except (ValueError,TypeError,KeyError) as e:raise AppError(str(e)) from e
        from .engine import IDENTITY_RE
        if any(IDENTITY_RE.search(r['answer']) for r in rows):raise AppError('Remove detected personal identifiers from research answers')
        body={'schema_version':1,'rows':rows}
        if len(_json(body).encode())>1_800_000:raise AppError('Research dataset exceeds 1.8 MB; use the offline CLI for larger approved studies')
        did=db.execute('INSERT INTO research_datasets(course_id,title,source_reference,ethics_reference,body,body_sha256,author_id,created_at) VALUES(?,?,?,?,?,?,?,?)',(cid,_text(data,'title',200),_text(data,'source_reference',2000),_text(data,'ethics_reference',2000),_json(body),digest(body),user['id'],_now())).lastrowid
        svc._audit(db,user['id'],name,did,cid,{'dataset_sha256':digest(body),'rows':len(rows)})
        return {'id':did,'status':'draft','rows':len(rows)}
    if name=='research_dataset_approve':
        svc._role(user,'moderator');d=_dataset(svc,db,user,data.get('dataset_id'))
        if d['author_id']==user['id'] or d['approved_by']:raise AppError('A separate moderator must approve an unapproved dataset',409)
        db.execute('INSERT INTO research_dataset_approvals VALUES(?,?,?,?)',(d['id'],user['id'],_text(data,'reason',5000),_now()))
        svc._audit(db,user['id'],name,d['id'],d['course_id'],{'dataset_sha256':d['body_sha256']});return {'id':d['id'],'status':'approved'}
    if name=='research_run_queue':
        svc._role(user,'owner','analyst');d=_dataset(svc,db,user,data.get('dataset_id'))
        if not d['approved_by']:raise AppError('Independent dataset approval is required',409)
        c=configuration(data.get('config',{}))
        if c.get('experiment_kind')=='paired_intervention':
            questions={row['question_id'] for row in d['body']['rows']}
            if set(c.get('package_ids',{}))!=questions:raise AppError('Paired intervention audits require exactly one approved package for every dataset question')
            if c['mode']=='synthetic' and any(not row['student_id'].startswith('SYNTHETIC_') for row in d['body']['rows']):raise AppError('Synthetic intervention audits require explicitly synthetic student identifiers')
        requested_methods=c['methods']+[a['method'] for a in c['ablations']]
        b1=[*c.get('method_options',{}).values(),*(a['options'] for a in c['ablations'] if a['method']=='B1')]
        encoder_ids={o['asset_id'] for o in b1 if o.get('encoder')=='local_transformer'}
        if encoder_ids:
            if not os.getenv('CERTIGRADE_RESEARCH_ENCODER_ARTIFACTS'):raise AppError('Configure the server encoder artifact directory before queueing',409)
            from experiments.pretrained_v14 import resolve_encoder_asset
            try:c['_encoder_bindings']={asset_id:resolve_encoder_asset(asset_id) for asset_id in sorted(encoder_ids)}
            except (ValueError,TypeError,KeyError,OSError) as exc:raise AppError('Registered encoder asset is unavailable or invalid',409) from exc
        if c['mode']=='local' and any(m not in ('B0','B1') for m in requested_methods):
            model=os.getenv('CERTIGRADE_OLLAMA_MODEL','');pin=os.getenv('CERTIGRADE_OLLAMA_EXPECTED_DIGEST','')
            if not model or not re.fullmatch('[0-9a-f]{64}',pin):raise AppError('Local research requires a server model name and exact SHA256 digest before queueing',409)
            c['_provider_config']={'model':model,'expected_digest':pin,'base_url':os.getenv('CERTIGRADE_OLLAMA_URL','http://127.0.0.1:11434')}
        for q,pid in c.get('package_ids',{}).items():
            p=svc._package(db,user,pid)
            if p['status']!='approved' or p['course_id']!=d['course_id']:raise AppError('Use approved packages from this research course',409)
        key=_text(data,'idempotency_key',200);hashed=digest({'dataset_id':d['id'],'config':c})
        old=db.execute('SELECT * FROM research_runs WHERE requested_by=? AND idempotency_key=?',(user['id'],key)).fetchone()
        if old:
            if old['request_sha256']!=hashed:raise AppError('Idempotency key already belongs to a different run',409)
            return {'id':old['id'],'status':old['status'],'duplicate':True}
        rid=db.execute("INSERT INTO research_runs(dataset_id,course_id,config,config_sha256,requested_by,idempotency_key,request_sha256,status,created_at,updated_at) VALUES(?,?,?,?,?,?,?,'queued',?,?)",(d['id'],d['course_id'],_json(c),digest(c),user['id'],key,hashed,_now(),_now())).lastrowid
        svc._audit(db,user['id'],name,rid,d['course_id'],{'dataset_sha256':d['body_sha256'],'config_sha256':digest(c)});return {'id':rid,'status':'queued'}
    svc._role(user,*MANAGERS,'auditor');r=_run(svc,db,user,data.get('run_id'))
    if name=='research_run_detail':
        attempts=[dict(a) for a in db.execute('SELECT * FROM research_run_attempts WHERE run_id=? ORDER BY attempt',(r['id'],))]
        for a in attempts:
            if a['body']:
                a['body']=json.loads(a['body'])
                if digest(a['body'])!=a['body_sha256']:raise AppError('Research result digest mismatch',409)
                if user['role']=='auditor':a['body']={k:v for k,v in a['body'].items() if k in {'manifest','metrics'}}
        r.pop('lease_token',None);return {'run':r,'attempts':attempts,'caveat':CAVEAT}
    svc._role(user,'owner','analyst');reason=_text(data,'reason',5000)
    if name=='research_run_cancel':
        if r['status']!='queued':raise AppError('Only a queued research run can be cancelled',409)
        db.execute("UPDATE research_runs SET status='cancelled',updated_at=? WHERE id=?",(_now(),r['id']))
    elif name=='research_run_recover':
        if r['status']!='running' or (r['lease_until'] or 0)>time.time():raise AppError('Only an expired worker lease can be recovered',409)
        db.execute('INSERT INTO research_run_attempts(run_id,attempt,outcome,error,started_at,finished_at) VALUES(?,?,?,?,?,?)',(r['id'],r['attempt'],'recovered','Expired worker lease recovered',r['updated_at'],_now()))
        db.execute("UPDATE research_runs SET status='queued',lease_token=NULL,lease_until=NULL,updated_at=? WHERE id=?",(_now(),r['id']))
    else:raise AppError('Unknown research action',404)
    svc._audit(db,user['id'],name,r['id'],r['course_id'],{'reason':reason});return {'id':r['id']}

def _execute(rows,config,packages):
    from experiments.workflow import run_workflow
    from experiments.datasets import grouped_split, audit_partitions
    from .engine import OllamaProvider
    if any(r.get('split') for r in rows) and not all(r.get('split') for r in rows):raise ValueError('Supply all dataset splits or omit all splits')
    if not all(r.get('split') for r in rows):
        split=grouped_split(rows,ratios=config['ratios'],seed=config['seed'],near_threshold=config['near_threshold'],holdout_question=config.get('holdout_question'),holdout_course=config.get('holdout_course'))
        rows=split[0] if isinstance(split,tuple) else split['rows']
    audit=audit_partitions(rows,near_threshold=config['near_threshold'],holdout_question=config.get('holdout_question'),holdout_course=config.get('holdout_course'))
    if not audit['valid']:raise ValueError('Dataset fails leakage audit')
    cfg={k:config[k] for k in ('methods','seed','policy','calibration','bootstrap','near_threshold','holdout_question','holdout_course','method_options','_encoder_bindings') if k in config}
    cfg['provider']='synthetic' if config['mode']=='synthetic' else 'ollama'
    cfg['packages']=packages
    if config.get('_provider_config'):cfg['provider_config']=config['_provider_config']
    if config.get('ablations'):cfg['ablations']=config['ablations']
    if config.get('experiment_kind')=='paired_intervention':
        from experiments.interventions_v142 import run_intervention_audit
        cfg['intervention_audit']=config['intervention_audit']
        result=run_intervention_audit(rows,cfg)
    else:result=run_workflow(rows,cfg)
    result.setdefault('artifacts',{})['split_audit']=audit
    return result

def _renew_lease(svc,run_id,token):
    """A paused worker cannot revive an already expired lease."""
    now=time.time()
    with svc._tx() as db:
        changed=db.execute("UPDATE research_runs SET lease_until=? WHERE id=? AND lease_token=? AND status='running' AND lease_until>?",(now+120,run_id,token,now))
        return bool(changed.rowcount)

def worker_once(svc,runner=None):
    with svc._tx() as db:
        row=db.execute("SELECT * FROM research_runs WHERE status='queued' ORDER BY id LIMIT 1").fetchone()
        if not row:return {'worked':False}
        token=secrets.token_urlsafe(32);attempt=row['attempt']+1;started=_now()
        db.execute("UPDATE research_runs SET status='running',lease_token=?,lease_until=?,attempt=?,updated_at=? WHERE id=?",(token,time.time()+120,attempt,started,row['id']))
        request=dict(row)
        svc._audit(db,None,'research_started',row['id'],row['course_id'],{'attempt':attempt})
    stopped=threading.Event()
    def beat():
        while not stopped.wait(20):
            try:
                if not _renew_lease(svc,row['id'],token):return
            except Exception:return
    heartbeat=threading.Thread(target=beat,daemon=True);heartbeat.start();body=None;error=None
    try:
        with svc._tx(read_only=True) as db:
            user=svc._user(db,{'id':row['requested_by']});svc._role(user,'owner','analyst')
            d=_dataset(svc,db,user,row['dataset_id']);r=_run(svc,db,user,row['id'])
            if not d['approved_by']:raise AppError('Dataset approval unavailable',409)
            packages={}
            for q,pid in r['config'].get('package_ids',{}).items():
                p=svc._package(db,user,pid)
                if p['status']!='approved' or p['course_id']!=d['course_id']:raise AppError('Research package is no longer approved',409)
                packages[q]=json.loads(p['data'])
        body=(runner or _execute)(d['body']['rows'],r['config'],packages)
        if not isinstance(body,dict) or not isinstance(body.get('manifest'),dict):raise ValueError('Research runner requires a manifest')
        body['manifest'].update(dataset_sha256=d['body_sha256'],config_sha256=r['config_sha256'],research_run_id=r['id'],attempt=attempt)
        if len(_json(body).encode())>20_000_000:raise ValueError('Research result exceeds 20 MB')
    except Exception as exc:
        body=None;error=type(exc).__name__+': research execution failed; check the approved dataset, registered methods and configured model dependencies'
    finally:stopped.set();heartbeat.join(timeout=2)
    with svc._tx() as db:
        current=db.execute('SELECT * FROM research_runs WHERE id=?',(row['id'],)).fetchone()
        if current['status']!='running' or (current['lease_until'] or 0)<=time.time() or not secrets.compare_digest(current['lease_token'] or '',token):return {'worked':True,'run_id':row['id'],'stale':True}
        # A revoked operator may not retain new results via a long-running job.
        try:
            user=svc._user(db,{'id':current['requested_by']});svc._role(user,'owner','analyst');svc._course(db,user,current['course_id'])
            committed=_run(svc,db,user,current['id'])
            for pid in committed['config'].get('package_ids',{}).values():
                package=svc._package(db,user,pid)
                if package['status']!='approved' or package['course_id']!=current['course_id']:raise AppError('Research package approval revoked',409)
        except AppError:body=None;error='Research authority or package approval revoked during execution'
        status='failed' if error else 'done'
        db.execute('INSERT INTO research_run_attempts(run_id,attempt,outcome,body,body_sha256,error,started_at,finished_at) VALUES(?,?,?,?,?,?,?,?)',(row['id'],attempt,status,_json(body) if body else None,digest(body) if body else None,error,started,_now()))
        db.execute('UPDATE research_runs SET status=?,lease_token=NULL,lease_until=NULL,updated_at=? WHERE id=?',(status,_now(),row['id']))
        svc._audit(db,None,'research_finished',row['id'],row['course_id'],{'attempt':attempt,'status':status,'result_sha256':digest(body) if body else None})
        return {'worked':True,'run_id':row['id'],'status':status,'error':error}

def state(svc,db,user):
    out={'datasets':[],'runs':[],'caveat':CAVEAT}
    if user['role'] not in MANAGERS|{'auditor'}:return {'research':out}
    for cid, in db.execute('SELECT course_id FROM course_members WHERE user_id=?',(user['id'],)):
        out['datasets'].extend(dict(r) for r in db.execute('SELECT d.id,d.course_id,d.title,d.source_reference,d.ethics_reference,d.body_sha256,d.author_id,d.created_at,a.approved_by,a.approved_at,json_array_length(d.body,\'$.rows\') AS row_count FROM research_datasets d LEFT JOIN research_dataset_approvals a ON a.dataset_id=d.id WHERE d.course_id=? ORDER BY d.id DESC',(cid,)))
        out['runs'].extend(dict(r) for r in db.execute('SELECT id,dataset_id,course_id,config,config_sha256,requested_by,status,attempt,created_at,updated_at FROM research_runs WHERE course_id=? ORDER BY id DESC LIMIT 100',(cid,)))
    return {'research':out}

def _flatten(value,prefix=''):
    if isinstance(value,dict):
        for k,v in value.items():yield from _flatten(v,f'{prefix}.{k}' if prefix else k)
    elif isinstance(value,(list,tuple)):yield prefix,_json(value)
    else:yield prefix,value

def report(svc,db,user,data):
    kind=data.get('kind');svc._role(user,*REPORT_ROLES.get(kind,set()))
    if kind in {'research_predictions','intervention_pairs'} and user['role']=='auditor':raise AppError('Auditors receive aggregate research metrics only',403)
    cid=data.get('course_id');scope=[r[0] for r in db.execute('SELECT course_id FROM course_members WHERE user_id=?',(user['id'],))]
    if cid not in (None,''):scope=[svc._course(db,user,cid)]
    rows=[]
    if kind=='operations_metrics':
        for c in scope:
            records=[dict(r) for r in db.execute('SELECT j.*,r.package_id FROM jobs j JOIN responses r ON r.id=j.response_id WHERE r.course_id=?',(c,))]
            durations=[]
            for r in records:
                if r['started_at'] and r['finished_at']:
                    durations.append(max(0,(datetime.fromisoformat(r['finished_at'])-datetime.fromisoformat(r['started_at'])).total_seconds()))
            finished=sum(r['status'] in ('done','failed','recovered') for r in records)
            def percentile(q):
                if not durations:return None
                v=sorted(durations);return v[min(len(v)-1,math.ceil(q*len(v))-1)]
            measures={'course_id':c,'jobs':len(records),'finished_jobs':finished,'failed_jobs':sum(r['status']=='failed' for r in records),'failure_rate':sum(r['status']=='failed' for r in records)/finished if finished else None,'timed_jobs':len(durations),'median_seconds':percentile(.5),'p95_seconds':percentile(.95)}
            diagnostics=[];differences=[];calls=[];scope_flags=0
            for entry in db.execute("SELECT x.result_json,r.final_mark,r.status,p.data FROM responses r JOIN packages p ON p.id=r.package_id JOIN results x ON x.id=(SELECT MAX(z.id) FROM results z WHERE z.response_id=r.id AND z.error IS NULL) WHERE r.course_id=? AND x.result_json IS NOT NULL",(c,)):
                value=json.loads(entry['result_json']);trace=value.get('trace')
                trace=trace if isinstance(trace,dict) else {};diag=trace.get('diagnostics')
                diag=diag if isinstance(diag,dict) else {}
                diagnostics.append(diag)
                if entry['status']=='released' and entry['final_mark'] is not None and value.get('fuzzy_mark') is not None:
                    differences.append(abs(entry['final_mark']-value['fuzzy_mark'])/json.loads(entry['data'])['max_mark'])
                adaptive=trace.get('adaptive');budget=adaptive.get('costs') if isinstance(adaptive,dict) else {}
                if isinstance(budget,dict) and isinstance(budget.get('model_calls_reserved'),(int,float)):calls.append(budget['model_calls_reserved'])
                scope_flags+=int(any('scope' in f or 'unauthorized' in f or 'version' in f for f in value.get('flags',[])))
            def average(values):return sum(values)/len(values) if values else None
            for key in ('retrieval_lexical_coverage','max_criterion_view_dispersion','mean_normalized_predictive_entropy','ood_risk'):
                values=[d[key] for d in diagnostics if isinstance(d.get(key),(int,float))]
                measures[key+'_n']=len(values);measures[key+'_mean']=average(values)
            measures.update(successful_latest_results=len(diagnostics),scope_related_flag_count=scope_flags,
                paired_released_marks=len(differences),faculty_machine_difference_fraction=average([float(d>1e-8) for d in differences]),
                mean_absolute_faculty_machine_difference_fraction=average(differences),reserved_model_calls_n=len(calls),mean_reserved_model_calls=average(calls))
            routes=list(db.execute('SELECT s.route,s.id FROM selective_routes s WHERE s.course_id=? AND NOT EXISTS(SELECT 1 FROM selective_routes newer WHERE newer.response_id=s.response_id AND newer.id>s.id)',(c,)))
            for route in ('AUTO_ACCEPT','QUICK_VERIFY','AUDIT_REVIEW','FULL_REVIEW'):
                measures[route.lower()+'_count']=sum(r['route']==route for r in routes)
            audits=[dict(a) for a in db.execute("SELECT x.* FROM selective_checks x JOIN selective_routes s ON s.id=x.route_id WHERE s.course_id=? AND s.route='AUDIT_REVIEW'",(c,))]
            measures.update(completed_random_audits=len(audits),random_audit_error_rate=average([float(a['audit_error']) for a in audits]),
                            random_audit_missed_critical_rate=average([float(a['critical_error_missed']) for a in audits]))
            rows.append(measures)
    else:
        for c in scope:
            for run in db.execute('SELECT * FROM research_runs WHERE course_id=? ORDER BY id',(c,)):
                if kind=='research_runs':rows.append({k:run[k] for k in ('id','course_id','dataset_id','status','attempt','config_sha256','created_at','updated_at')});continue
                a=db.execute("SELECT * FROM research_run_attempts WHERE run_id=? AND outcome='done' ORDER BY attempt DESC LIMIT 1",(run['id'],)).fetchone()
                if not a:continue
                body=json.loads(a['body'])
                if digest(body)!=a['body_sha256']:raise AppError('Research result digest mismatch',409)
                if kind=='research_metrics':rows.extend({'course_id':c,'run_id':run['id'],'metric':k,'value':v} for k,v in _flatten(body.get('metrics',{})))
                elif kind in {'intervention_pairs','intervention_summary'} and body.get('manifest',{}).get('kind')=='paired_intervention_audit':
                    manifest=body['manifest']
                    provenance={'course_id':c,'run_id':run['id'],'origin':manifest.get('origin'),
                                'dataset_sha256':manifest.get('dataset_sha256'),'config_sha256':run['config_sha256'],
                                'protocol_sha256':manifest.get('protocol_sha256'),'run_result_sha256':a['body_sha256']}
                    if kind=='intervention_summary':
                        rows.extend({**provenance,'metric':k,'value':v} for k,v in _flatten(body.get('metrics',{})))
                    else:
                        # Closed scalar projection: no answer text, engine rationale or
                        # arbitrary future nested result fields enter an export.
                        allowed={'pair_id','student_id','question_id','exam_id','intervention','split','dataset_origin','execution_origin','max_mark','adjudicated',
                                 'both_expert_labels_available','fixed_mark','cause_aware_mark','fixed_model_calls_reserved',
                                 'cause_aware_model_calls_reserved','added_model_calls_reserved','fixed_output_tokens_reserved',
                                 'cause_aware_output_tokens_reserved','fixed_latency_seconds','cause_aware_latency_seconds',
                                 'fixed_deficiency_present','cause_aware_deficiency_present','diagnostic_resolved','expected_block',
                                 'provenance_escape_count','fixed_source_gate_block','cause_aware_source_gate_block','fixed_result_sha256','cause_aware_result_sha256','common_input_sha256',
                                 'source_snapshot_sha256','original_package_sha256','operational_authorization'}
                        for pair in body.get('artifacts',{}).get('intervention_pairs',[]):
                            rows.append({**provenance,'split':'test',**{k:v for k,v in pair.items() if k in allowed and (v is None or isinstance(v,(str,int,float,bool)))}})
                elif kind=='research_predictions':
                    for pred in body.get('predictions',[]):
                        allowed={'method','method_id','baseline','ablation','prediction_status','dataset_origin','execution_origin','student_id','question_id','exam_id','split','answer_hash','max_mark','predicted','analytic_mark','fuzzy_mark','human1','human2','adjudicated','critical_error','raw_confidence','calibrated_probability','probability','interval_low','interval_high','route','group','dataset_sha256','split_sha256','configuration_sha256','intervention','pair_id','source_snapshot_sha256','common_input_sha256','arm_package_sha256','result_sha256','operational_authorization'}
                        rows.append({'course_id':c,'run_id':run['id'],**{k:v for k,v in pred.items() if k in allowed and (v is None or isinstance(v,(str,int,float,bool)))}})
    columns=list(dict.fromkeys(k for r in rows for k in r)) or ['course_id','run_id']
    rows=[{key:row.get(key) for key in columns} for row in rows]
    for c in scope:svc._audit(db,user['id'],'report',kind,c,{'rows':len(rows)})
    caveat=CAVEAT
    if kind in {'intervention_pairs','intervention_summary'}:
        from experiments.interventions_v142 import CAVEAT as intervention_caveat
        caveat=intervention_caveat
    return {'title':kind.replace('_',' ').title(),'columns':columns,'rows':rows,'metadata':{'generated_at':_now(),'kind':kind,'course_ids':scope,'row_count':len(rows),'caveat':caveat}}
