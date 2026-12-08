"""Approved, provenance-bound calibration and explicit labeled monitoring.

Research recommendations never replace the independent faculty release workflow.
No third-party fitted object or pickle is loaded. Fits use the already tested
isotonic and conformal implementation from experiments.run.
"""
from __future__ import annotations
import hashlib
import json
import math
import re
from collections import defaultdict
from experiments.run import pava_fit, pava_predict, conformal_quantile
from .service import AppError, _id, _json, _now, _text

ACTIONS={'governance_reference_import','governance_reference_approve','governance_asset_register',
         'governance_asset_approve','governance_asset_status','governance_assess','governance_monitor','governance_quick_assign','governance_quick_check'}
READ_ACTIONS={'governance_assess'}
ROLES={'owner','operator','moderator','release','analyst','auditor'}
ASSESS_ROLES=ROLES-{'moderator'}
REPORT_KINDS=['governance_assets','governance_labels','governance_monitoring','governance_quickchecks']
REPORT_ROLES={k:ROLES for k in REPORT_KINDS}
CAVEAT=('Advisory research output; two independent faculty reviews, moderation and separate release remain mandatory. '
        'Institutional approval records do not establish exchangeability, representative labels, calibration accuracy or VCET acceptance.')
DEFAULT_CONFIG={'alpha':0.1,'tolerance_per_10_marks':1.0,'accept_probability':0.95,'quick_probability':0.8,
                'max_interval_width_fraction':0.2,'min_calibration_students':20,'min_monitoring_students':20,
                'max_error_rate':0.1,'min_coverage':0.9,'pause_on_breach':False}
BINDING_KEYS=('engine_version','code_sha256','configuration_sha256','system_policy_sha256','output_schema_sha256','dm_definition_id')


def digest(value):
    return hashlib.sha256(_json(value).encode()).hexdigest()


def _num(value,name,lo,hi):
    if isinstance(value,bool) or not isinstance(value,(int,float)) or not math.isfinite(value) or not lo<=value<=hi:
        raise AppError(f'{name} must be a finite number in [{lo}, {hi}]')
    return value


def _result_diagnostics(result):
    trace=result.get('trace')
    diagnostics=trace.get('diagnostics') if isinstance(trace,dict) else None
    return diagnostics if isinstance(diagnostics,dict) else {}


def observable_features(result, maximum):
    """Inference-time measurements only; unavailable signals stay unavailable."""
    from experiments.calibration_v14 import OBSERVABLE_FEATURES
    diagnostics=_result_diagnostics(result)
    values={k:diagnostics.get(k) for k in OBSERVABLE_FEATURES}
    values['raw_dc']=result.get('raw_dc')
    values['raw_confidence']=result.get('raw_dc')
    a,b=result.get('analytic_mark'),result.get('fuzzy_mark')
    values['analytic_fuzzy_gap_normalized']=abs(a-b)/maximum if a is not None and b is not None else None
    return values


def calibrated_prediction(body, result):
    if 'calibrator' not in body:
        return pava_predict(body['isotonic'],result['raw_dc'])
    from experiments.calibration_v14 import predict_observable_calibrator
    return predict_observable_calibrator(body['calibrator'],observable_features(result,body['binding']['max_mark']))


def _ids(value,name='label_ids'):
    if not isinstance(value,list) or not 1<=len(value)<=5000:
        raise AppError(f'{name} must contain 1–5000 IDs')
    result=[_id(v,name) for v in value]
    if len(set(result))!=len(result):raise AppError(f'{name} contains duplicates')
    return sorted(result)


def _config(value):
    if not isinstance(value,dict) or set(value)!=set(DEFAULT_CONFIG):raise AppError('Provide every documented config field and no unknown fields')
    c=dict(value)
    _num(c['alpha'],'alpha',0.000001,0.999999)
    _num(c['tolerance_per_10_marks'],'tolerance_per_10_marks',0,10)
    for k in ('accept_probability','quick_probability','max_interval_width_fraction','max_error_rate','min_coverage'):_num(c[k],k,0,1)
    if c['quick_probability']>=c['accept_probability']:raise AppError('quick_probability must be below accept_probability')
    for k in ('min_calibration_students','min_monitoring_students'):
        if isinstance(c[k],bool) or not isinstance(c[k],int) or not 20<=c[k]<=5000:raise AppError(k+' must be an integer from 20 to 5000')
    if not isinstance(c['pause_on_breach'],bool):raise AppError('pause_on_breach must be boolean')
    return c


def _stored_result(db,response,result_id=None):
    sql='SELECT * FROM results WHERE response_id=?';args=[response['id']]
    if result_id is not None:sql+=' AND id=?';args.append(_id(result_id,'result_id'))
    row=db.execute(sql+' ORDER BY id DESC LIMIT 1',args).fetchone()
    if not row or row['error'] or not row['result_json']:raise AppError('A successful stored machine result is required',409)
    value=json.loads(row['result_json'])
    return row,value


def _binding(db,response,result):
    package=db.execute('SELECT * FROM packages WHERE id=?',(response['package_id'],)).fetchone()
    if package['status']!='approved':raise AppError('The exact question package must remain approved',409)
    p=json.loads(package['data']);m=result.get('manifest',{});provider=m.get('provider')
    if not isinstance(provider,dict) or provider.get('mode')!='live' or not isinstance(provider.get('model_digest'),str) or not re.fullmatch(r'(?:sha256:)?[0-9a-fA-F]{64}',provider['model_digest']):
        raise AppError('Calibration requires a live provider with an exact SHA-256 model digest; demo results are ineligible',409)
    if any(not isinstance(m.get(k),str) or not m[k] for k in BINDING_KEYS):raise AppError('Machine result lacks a complete engine/configuration provenance manifest',409)
    content_hash=hashlib.sha256(package['data'].encode()).hexdigest()
    if m.get('approved_content_sha256')!=content_hash:raise AppError('Result package provenance does not match the approved database package',409)
    if 'configuration' not in m or digest(m['configuration'])!=m['configuration_sha256']:raise AppError('Machine configuration integrity failed',409)
    if 'automated_scoring_stopped' in result.get('flags',[]) or result.get('route')!='full_review':raise AppError('Unsafe or unsupported machine result cannot be calibrated',409)
    for k in ('analytic_mark','fuzzy_mark'):_num(result.get(k),k,0,p['max_mark'])
    _num(result.get('raw_dc'),'raw_dc',0,1)
    binding={k:m[k] for k in BINDING_KEYS}
    # Entire provider/retrieval/semantic contracts are already committed through
    # provider metadata and the exact approved package content hash.
    binding.update(package_id=package['id'],approved_content_sha256=content_hash,
                   provider_sha256=digest(provider),model_digest=provider['model_digest'],max_mark=p['max_mark'])
    return binding


def _reference_snapshot(svc,db,user,entry):
    response=svc._response(db,user,entry)
    if response['status'] not in {'adjudicated','released'}:raise AppError('A reference requires completed independent faculty adjudication',409)
    result_row,result=_stored_result(db,response,entry.get('result_id'))
    from .assurance import effective_review
    reviews=[{k: v for k,v in effective_review(db,r).items() if k in ('id','reviewer_id','mark')} for r in db.execute('SELECT * FROM reviews WHERE response_id=? AND cycle=? ORDER BY id',(response['id'],response['cycle']))]
    decision=db.execute('SELECT id,actor_id,mark FROM decisions WHERE response_id=? AND cycle=?',(response['id'],response['cycle'])).fetchone()
    if len(reviews)!=2 or not decision or decision['actor_id'] in {r['reviewer_id'] for r in reviews}:raise AppError('Reference requires two distinct reviewers and a separate adjudicator',409)
    critical=entry.get('critical_errors')
    if critical is None and entry.get('critical_error_scope')=='both_targets':
        critical={k:entry.get('critical_error') for k in ('analytic_mark','fuzzy_mark')}
    if not isinstance(critical,dict) or set(critical)!={'analytic_mark','fuzzy_mark'} or any(isinstance(v,bool) or not isinstance(v,int) or v not in (0,1) for v in critical.values()):
        raise AppError('critical_errors must explicitly provide integer 0/1 for analytic_mark and fuzzy_mark')
    binding=_binding(db,response,result)
    snapshot={'candidate_code':response['candidate_code'],'answer_hash':response['answer_hash'],
              'response_id':response['id'],'cycle':response['cycle'],'result_id':result_row['id'],
              'result_sha256':hashlib.sha256(result_row['result_json'].encode()).hexdigest(),'binding':binding,
              'analytic_mark':result['analytic_mark'],'fuzzy_mark':result['fuzzy_mark'],'raw_dc':result['raw_dc'],
              'reviews':reviews,'decision':dict(decision),'critical_errors':critical}
    if _result_diagnostics(result):
        snapshot['observable_features']=observable_features(result,binding['max_mark'])
    return response,snapshot


def _label(svc,db,user,lid,approved=True,current=True):
    row=db.execute('SELECT l.*,a.approved_by,a.approved_at FROM governance_labels l LEFT JOIN governance_label_approvals a ON a.label_id=l.id WHERE l.id=?',(_id(lid,'label_id'),)).fetchone()
    if not row:raise AppError('Reference label not found',404)
    svc._course(db,user,row['course_id'])
    result=dict(row);result['snapshot']=json.loads(result['snapshot'])
    if digest(result['snapshot'])!=result['snapshot_sha256']:raise AppError('Reference label integrity check failed',409)
    if approved and not result['approved_by']:raise AppError('Reference label requires independent approval',409)
    if current:
        if db.execute('SELECT 1 FROM governance_labels WHERE response_id=? AND cycle=? AND revision>?',(row['response_id'],row['cycle'],row['revision'])).fetchone():raise AppError('Reference label has a newer correction awaiting or holding approval',409)
        response,snap=_reference_snapshot(svc,db,user,dict(response_id=row['response_id'],result_id=row['result_id'],critical_errors=result['snapshot']['critical_errors']))
        if snap!=result['snapshot']:raise AppError('Reference label is stale after a changed faculty cycle or result',409)
    return result


def _asset(svc,db,user,aid,approved=False):
    row=db.execute('SELECT a.*,p.approved_by,p.approved_at FROM governance_assets a LEFT JOIN governance_asset_approvals p ON p.asset_id=a.id WHERE a.id=?',(_id(aid,'asset_id'),)).fetchone()
    if not row:raise AppError('Calibration asset not found',404)
    svc._course(db,user,row['course_id'])
    result=dict(row);result['body']=json.loads(result['body'])
    if result['body'].get('target')!=result['target'] or result['body'].get('binding',{}).get('package_id')!=result['package_id']:raise AppError('Calibration asset identity integrity failed',409)
    if digest(result['body'])!=result['body_sha256']:raise AppError('Calibration asset integrity check failed',409)
    event=db.execute('SELECT status FROM governance_asset_events WHERE asset_id=? ORDER BY id DESC LIMIT 1',(row['id'],)).fetchone()
    result['status']=event['status'] if event else ('active' if result['approved_by'] else 'draft')
    if approved and not result['approved_by']:raise AppError('Calibration asset requires independent approval',409)
    return result


def _validate_asset_labels(svc,db,user,asset):
    for lid in asset['body']['label_ids']:
        label=_label(svc,db,user,lid)
        if label['snapshot']['binding']!=asset['body']['binding']:raise AppError('Calibration label provenance differs from asset',409)


def assess(svc,db,user,asset,response):
    out={'asset_id':asset['id'],'response_id':response['id'],'available':False,'advisory_route':'FULL_REVIEW',
         'official_route':'FULL_REVIEW','auto_release':False,'calibrated_probability':None,'interval_low':None,'interval_high':None,'reason':'','caveat':CAVEAT}
    try:
        if not asset['approved_by'] or asset['status']!='active':raise AppError('Asset is unapproved or suspended',409)
        if response['status'] in {'withdrawn','appeal_open'}:raise AppError('Response is withdrawn or under appeal',409)
        policy=db.execute('SELECT paused FROM policies WHERE course_id=?',(response['course_id'],)).fetchone()
        if policy and policy['paused']:raise AppError('Course is paused',409)
        from .curriculum import guard_active_package
        guard_active_package(svc,db,db.execute('SELECT * FROM packages WHERE id=?',(response['package_id'],)).fetchone())
        _validate_asset_labels(svc,db,user,asset)
        from .ingestion import requires_human_review
        if requires_human_review(db,response['id']):raise AppError('Diagram or mixed originals require full faculty review',409)
        row,result=_stored_result(db,response)
        allowed_flags={'mandatory_two_marker_review','calibration_not_validated','live_model_not_academically_validated','semantic_model_advisory_not_academic_validation','identical_view_scores_do_not_establish_independent_evidence','semantic_entailment_not_independently_verified','adaptive_retrieval_expanded','adaptive_view_added','adaptive_verifier_retried','schema_repair_used'}
        if set(result.get('flags',[]))-allowed_flags:raise AppError('Machine safety or uncertainty flags require full review',409)
        if _binding(db,response,result)!=asset['body']['binding']:raise AppError('Exact package, provider or engine configuration differs from this asset',409)
        body=asset['body'];maximum=body['binding']['max_mark'];prediction=result[asset['target']]
        # Do not present in-sample calibration estimates as held-out assessment.
        reference_snaps=[_label(svc,db,user,lid)['snapshot'] for lid in body['label_ids']]
        if any(s['candidate_code']==response['candidate_code'] for s in reference_snaps):raise AppError('Calibration students cannot receive held-out advice from the same asset',409)
        if any(s['answer_hash']==response['answer_hash'] for s in reference_snaps):raise AppError('Calibration answer content cannot receive held-out advice from the same asset',409)
        p=calibrated_prediction(body,result)
        if p is None:raise AppError('A required frozen calibration diagnostic is unavailable',409)
        q=body['conformal']['q'];lo=max(0,prediction-q*maximum);hi=min(maximum,prediction+q*maximum)
        cfg=body['config'];width=(hi-lo)/maximum
        route='FULL_REVIEW'
        if width<=cfg['max_interval_width_fraction']+1e-12:
            if p>=cfg['accept_probability']:route='ACCEPT'
            elif p>=cfg['quick_probability']:route='QUICK_VERIFY'
        out.update(available=True,advisory_route=route,calibrated_probability=p,interval_low=lo,interval_high=hi,
                   prediction=prediction,target=asset['target'],result_id=row['id'],nominal_coverage=1-cfg['alpha'],
                   reason='Approved provenance-bound research recommendation; faculty release policy still applies')
    except (AppError,KeyError,TypeError,ValueError) as exc:
        out['reason']=str(exc)
    return out


def _event(svc,db,user,asset,status,reason):
    eid=db.execute('INSERT INTO governance_asset_events(asset_id,status,reason,actor_id,created_at) VALUES(?,?,?,?,?)',(asset['id'],status,reason,user['id'],_now())).lastrowid
    svc._audit(db,user['id'],'governance_asset_status',asset['id'],asset['course_id'],{'status':status,'reason':reason,'event_id':eid})
    return eid


def action(svc,db,user,name,data):
    if name=='governance_reference_import':
        svc._role(user,'operator')
        entries=data.get('entries')
        if not isinstance(entries,list) or not 1<=len(entries)<=500:raise AppError('entries must contain 1–500 records')
        ids=[]
        for entry in entries:
            if not isinstance(entry,dict):raise AppError('Each entry must be an object')
            partition=entry.get('partition')
            if partition not in {'calibration','monitoring','test'}:raise AppError('Unknown reference partition')
            response,snap=_reference_snapshot(svc,db,user,entry)
            # Keep every occurrence of the same course student or answer in one
            # partition, including labels that have not yet received approval.
            for old in db.execute('SELECT partition,snapshot FROM governance_labels WHERE course_id=?',(response['course_id'],)):
                s=json.loads(old['snapshot'])
                if old['partition']!=partition and (s['candidate_code']==snap['candidate_code'] or s['answer_hash']==snap['answer_hash']):raise AppError('Cross-partition student or answer leakage is prohibited',409)
            prior=db.execute('SELECT * FROM governance_labels WHERE response_id=? AND cycle=? ORDER BY revision DESC LIMIT 1',(response['id'],response['cycle'])).fetchone()
            replacing=entry.get('replaces_label_id');revision=1
            if prior:
                if replacing is None or _id(replacing,'replaces_label_id')!=prior['id']:raise AppError('Provide the latest replaces_label_id to correct an existing reference',409)
                if prior['partition']!=partition or prior['result_id']!=snap['result_id']:raise AppError('A correction must retain the existing reference partition and machine result',409)
                revision=prior['revision']+1
            elif replacing is not None:raise AppError('No existing reference is available for replacement',409)
            lid=db.execute('INSERT INTO governance_labels(course_id,package_id,response_id,result_id,cycle,partition,snapshot,snapshot_sha256,author_id,reason,created_at,revision,replaces_label_id) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?)',
                           (response['course_id'],response['package_id'],response['id'],snap['result_id'],response['cycle'],partition,_json(snap),digest(snap),user['id'],_text(entry,'reason',5000),_now(),revision,prior['id'] if prior else None)).lastrowid
            ids.append(lid);svc._audit(db,user['id'],'governance_reference_import',lid,response['course_id'],{'partition':partition,'response_id':response['id'],'snapshot_sha256':digest(snap)})
        return {'label_ids':ids,'approved':False}
    if name=='governance_reference_approve':
        svc._role(user,'moderator');ids=_ids(data.get('label_ids'))
        for lid in ids:
            label=_label(svc,db,user,lid,False)
            if label['author_id']==user['id']:raise AppError('Independent reference approval is required',403)
            if label['approved_by']:raise AppError('Reference is already approved',409)
            db.execute('INSERT INTO governance_label_approvals VALUES(?,?,?)',(lid,user['id'],_now()))
            svc._audit(db,user['id'],'governance_reference_approve',lid,label['course_id'])
        return {'label_ids':ids,'approved':True}
    if name=='governance_asset_register':
        svc._role(user,'owner');package=svc._package(db,user,data.get('package_id'));ids=_ids(data.get('label_ids'));cfg=_config(data.get('config'))
        target=data.get('target')
        if target not in {'analytic_mark','fuzzy_mark'}:raise AppError('Unknown calibration target')
        labels=[_label(svc,db,user,i) for i in ids];snaps=[l['snapshot'] for l in labels]
        if any(l['package_id']!=package['id'] or l['partition']!='calibration' for l in labels):raise AppError('Only approved calibration labels from this exact package are eligible')
        binding=snaps[0]['binding']
        if any(s['binding']!=binding for s in snaps):raise AppError('Calibration provenance is heterogeneous')
        census=[r['id'] for r in db.execute("SELECT l.* FROM governance_labels l WHERE l.package_id=? AND l.partition='calibration' AND NOT EXISTS(SELECT 1 FROM governance_labels newer WHERE newer.response_id=l.response_id AND newer.id>l.id AND newer.partition=l.partition AND json_extract(newer.snapshot,'$.binding')=json_extract(l.snapshot,'$.binding')) ORDER BY l.id",(package['id'],)) if json.loads(r['snapshot'])['binding']==binding]
        if ids!=census:raise AppError('Fit must include every current registered calibration label for the exact provenance',409)
        students={s['candidate_code'] for s in snaps}
        if len(students)<cfg['min_calibration_students']:raise AppError('Too few distinct calibration students',409)
        if len({s['answer_hash'] for s in snaps})!=len(snaps):raise AppError('Duplicate calibration answer hashes require independent data review',409)
        maximum=binding['max_mark'];residuals=defaultdict(list);events=[]
        for s in snaps:
            err=abs(s[target]-s['decision']['mark'])/maximum;residuals[s['candidate_code']].append(err)
            events.append(int(err*10<=cfg['tolerance_per_10_marks']+1e-12 and not s['critical_errors'][target]))
        body={'contract_version':1,'target':target,'binding':binding,'config':cfg,'label_ids':ids,'calibration_rows':len(snaps),'calibration_students':len(students),
              'isotonic':pava_fit([s['raw_dc'] for s in snaps],events),
              'conformal':conformal_quantile([max(v) for v in residuals.values()],cfg['alpha']),
              'event':'absolute error / maximum * 10 <= tolerance_per_10_marks AND critical_errors[selected_target] == 0',
              'interval_unit':'simultaneous student-cluster maximum normalized residual','auto_release':False,'caveat':CAVEAT}
        if 'calibration' in data:
            spec=data['calibration']
            if not isinstance(spec,dict) or set(spec)-{'method','features','regularization'}:
                raise AppError('calibration accepts method, features and regularization only')
            from experiments.calibration_v14 import fit_observable_calibrator
            features=[s.get('observable_features',{'raw_dc':s['raw_dc'],'raw_confidence':s['raw_dc']}) for s in snaps]
            try:
                body['calibrator']=fit_observable_calibrator(features,events,method=spec.get('method','isotonic'),features=spec.get('features',['raw_dc']),regularization=spec.get('regularization',.01))
            except (ValueError,TypeError,KeyError,ImportError) as exc:
                raise AppError('Probability calibration unavailable: '+str(exc),409) from exc
            body['contract_version']=2
            body['calibration_spec']=spec
            body['validation_status']='Fitted only on approved calibration references; independent monitoring/test evidence is required'
        aid=db.execute('INSERT INTO governance_assets(course_id,package_id,title,version_label,target,body,body_sha256,author_id,reason,created_at) VALUES(?,?,?,?,?,?,?,?,?,?)',
                       (package['course_id'],package['id'],_text(data,'title',150),_text(data,'version_label',50),target,_json(body),digest(body),user['id'],_text(data,'reason',5000),_now())).lastrowid
        svc._audit(db,user['id'],'governance_asset_register',aid,package['course_id'],{'body_sha256':digest(body),'target':target,'calibration_students':len(students)})
        return {'id':aid,'status':'draft','body_sha256':digest(body),'body':body}
    if name=='governance_asset_approve':
        svc._role(user,'moderator');asset=_asset(svc,db,user,data.get('asset_id'))
        if asset['author_id']==user['id']:raise AppError('Independent asset approval is required',403)
        if asset['approved_by']:raise AppError('Asset is already approved',409)
        _validate_asset_labels(svc,db,user,asset)
        db.execute('INSERT INTO governance_asset_approvals VALUES(?,?,?)',(asset['id'],user['id'],_now()))
        svc._audit(db,user['id'],'governance_asset_approve',asset['id'],asset['course_id'])
        return {'id':asset['id'],'status':'active','auto_release':False}
    if name=='governance_asset_status':
        svc._role(user,'owner','moderator');asset=_asset(svc,db,user,data.get('asset_id'),True);status=data.get('status');reason=_text(data,'reason',5000)
        if status not in {'active','suspended'}:raise AppError('Status must be active or suspended')
        if status=='active':_validate_asset_labels(svc,db,user,asset)
        return {'id':asset['id'],'status':status,'event_id':_event(svc,db,user,asset,status,reason),'course_unpaused':False}
    if name=='governance_assess':
        svc._role(user,*ASSESS_ROLES);response=svc._response(db,user,data)
        try:asset=_asset(svc,db,user,data.get('asset_id'))
        except AppError as exc:
            if exc.status==403:raise
            return {'response_id':response['id'],'available':False,'advisory_route':'FULL_REVIEW','official_route':'FULL_REVIEW','auto_release':False,'calibrated_probability':None,'interval_low':None,'interval_high':None,'reason':str(exc),'caveat':CAVEAT}
        return assess(svc,db,user,asset,response)
    if name in {'governance_quick_assign','governance_quick_check'}:
        return _quick(svc,db,user,name,data)
    if name=='governance_monitor':
        svc._role(user,'owner','moderator');return _monitor(svc,db,user,data)
    raise AppError('Unknown governance action',404)


def _monitor(svc,db,user,data):
    asset=_asset(svc,db,user,data.get('asset_id'),True);_validate_asset_labels(svc,db,user,asset)
    ids=_ids(data.get('label_ids'));body=asset['body'];cfg=body['config'];eligible=[];issues=[]
    # A window is the complete currently registered, unused monitoring batch for
    # this exact asset contract. Pending approvals cannot silently disappear.
    census=[]
    for row in db.execute("SELECT l.* FROM governance_labels l WHERE l.package_id=? AND l.partition='monitoring' AND NOT EXISTS(SELECT 1 FROM governance_window_labels w WHERE w.asset_id=? AND w.label_id=l.id) AND NOT EXISTS(SELECT 1 FROM governance_labels newer WHERE newer.response_id=l.response_id AND newer.id>l.id AND newer.partition=l.partition AND json_extract(newer.snapshot,'$.binding')=json_extract(l.snapshot,'$.binding')) ORDER BY l.id",(asset['package_id'],asset['id'])):
        if json.loads(row['snapshot'])['binding']==body['binding']:census.append(row['id'])
    if ids!=census:raise AppError('A monitoring window must include every currently registered, unused monitoring label for the exact asset, including pending approvals',409)
    for lid in ids:
        try:
            label=_label(svc,db,user,lid);snap=label['snapshot']
            if label['partition']!='monitoring' or snap['binding']!=body['binding']:raise AppError('Monitoring partition or provenance mismatch',409)
            eligible.append((lid,snap))
        except AppError as exc:
            if exc.status==403:raise
            issues.append({'label_id':lid,'reason':str(exc)})
    maximum=body['binding']['max_mark'];target=asset['target'];covered=defaultdict(list);errors=0;accepted=0
    for lid,snap in eligible:
        pred=snap[target];truth=snap['decision']['mark'];q=body['conformal']['q']
        is_error=abs(pred-truth)/maximum*10>cfg['tolerance_per_10_marks']+1e-12 or snap['critical_errors'][target]==1
        errors+=int(is_error);accepted+=int(not is_error)
        covered[snap['candidate_code']].append(max(0,pred-q*maximum)-1e-12<=truth<=min(maximum,pred+q*maximum)+1e-12)
    n=len(eligible);students=len(covered);valid=not issues and students>=cfg['min_monitoring_students']
    errors_rate=errors/n if valid else None;covered_count=sum(all(v) for v in covered.values());coverage=covered_count/students if valid else None
    breached=bool(valid and (errors_rate>cfg['max_error_rate']+1e-12 or coverage+1e-12<cfg['min_coverage']))
    result={'asset_id':asset['id'],'label_ids':ids,'status':'valid' if valid else 'invalid','registered_rows':len(ids),
            'eligible_rows':n,'eligible_students':students,'error_numerator':errors,'error_denominator':n,
            'acceptable_numerator':accepted,'coverage_numerator':covered_count,'coverage_denominator':students,
            'error_rate':errors_rate,'coverage':coverage,'threshold_breached':breached,'min_monitoring_students':cfg['min_monitoring_students'],
            'max_error_rate':cfg['max_error_rate'],'min_coverage':cfg['min_coverage'],'issues':issues,
            'reason':('Complete labeled window' if valid else 'Window is invalid: pending/stale labels or fewer than the required distinct students'),
            'auto_release':False,'course_paused':False,'asset_suspended':False,
            'scope':'All registered unused monitoring labels for this exact contract; unregistered population outcomes are unknown',
            'coverage_unit':'Simultaneous coverage of all eligible responses per student; not per-answer coverage','caveat':CAVEAT}
    if breached:
        _event(svc,db,user,asset,'suspended','Labeled monitoring threshold breach: error_rate='+str(errors_rate)+', coverage='+str(coverage))
        result['asset_suspended']=True
        if cfg['pause_on_breach']:
            svc._action_policy(db,user,{'course_id':asset['course_id'],'paused':True,'reason':'Calibration monitoring breach for asset '+str(asset['id'])})
            result['course_paused']=True
    wid=db.execute('INSERT INTO governance_windows(asset_id,course_id,body,body_sha256,actor_id,created_at) VALUES(?,?,?,?,?,?)',(asset['id'],asset['course_id'],_json(result),digest(result),user['id'],_now())).lastrowid
    if valid:db.executemany('INSERT INTO governance_window_labels VALUES(?,?,?)',[(wid,asset['id'],i) for i in ids])
    svc._audit(db,user['id'],'governance_monitor',wid,asset['course_id'],{'asset_id':asset['id'],'status':result['status'],'threshold_breached':breached,'body_sha256':digest(result)})
    return {'id':wid,**result}


def state(svc,db,user):
    result={'assets':[],'labels':[],'windows':[],'events':[],'quickchecks':[],'quickcheck_assignees':[],'caveat':CAVEAT,'default_config':DEFAULT_CONFIG}
    if user['role'] not in ROLES:return {'governance':result}
    courses=[r[0] for r in db.execute('SELECT course_id FROM course_members WHERE user_id=?',(user['id'],))]
    for cid in courses:
        if user['role']=='moderator':
            result['quickcheck_assignees'].extend(dict(r) for r in db.execute("SELECT u.id,u.username,m.course_id FROM users u JOIN course_members m ON m.user_id=u.id WHERE m.course_id=? AND u.role='owner' AND u.active=1 ORDER BY u.username",(cid,)))
        for row in db.execute('SELECT a.*,p.approved_by,p.approved_at FROM governance_assets a LEFT JOIN governance_asset_approvals p ON p.asset_id=a.id WHERE a.course_id=? ORDER BY a.id DESC',(cid,)):
            item=dict(row);item['body']=json.loads(item['body']);item['integrity_valid']=digest(item['body'])==item['body_sha256']
            event=db.execute('SELECT status FROM governance_asset_events WHERE asset_id=? ORDER BY id DESC LIMIT 1',(row['id'],)).fetchone()
            item['status']=event['status'] if event else ('active' if item['approved_by'] else 'draft')
            item['available']=False
            try:
                asset=_asset(svc,db,user,row['id'],True)
                if asset['status']!='active':raise AppError('Asset is suspended',409)
                _validate_asset_labels(svc,db,user,asset)
                svc._course(db,user,cid,True)
                item['available']=True;item['availability_reason']='Active approved asset; each response still requires exact applicability checks'
            except AppError as exc:item['availability_reason']=str(exc)
            item['integrity_valid']=item['integrity_valid'] and item['body'].get('target')==item['target'] and item['body'].get('binding',{}).get('package_id')==item['package_id']
            result['assets'].append(item)
        for row in db.execute('SELECT l.*,a.approved_by,a.approved_at FROM governance_labels l LEFT JOIN governance_label_approvals a ON a.label_id=l.id WHERE l.course_id=? ORDER BY l.id DESC',(cid,)):
            item=dict(row);snap=json.loads(item.pop('snapshot'));item['integrity_valid']=digest(snap)==item['snapshot_sha256'];item['status']='superseded' if db.execute('SELECT 1 FROM governance_labels WHERE response_id=? AND cycle=? AND revision>?',(row['response_id'],row['cycle'],row['revision'])).fetchone() else ('approved' if item['approved_by'] else 'draft')
            item.update(candidate_code=snap['candidate_code'],model_digest=snap['binding']['model_digest'],reference_mark=snap['decision']['mark'],critical_error_analytic=snap['critical_errors']['analytic_mark'],critical_error_fuzzy=snap['critical_errors']['fuzzy_mark'])
            current_response=db.execute('SELECT status FROM responses WHERE id=?',(row['response_id'],)).fetchone()
            if user['role']=='moderator' and current_response['status'] not in {'adjudicated','released','withdrawn'}:
                for field in ('reference_mark','critical_error_analytic','critical_error_fuzzy','reason'):item[field]=None
                item['decision_blinded']=True
            result['labels'].append(item)
        for row in db.execute('SELECT * FROM governance_windows WHERE course_id=? ORDER BY id DESC',(cid,)):
            item=dict(row);body=json.loads(item.pop('body'));item['integrity_valid']=digest(body)==item['body_sha256'];item.update(body)
            item['current_reference_issues']=[]
            for lid in body['label_ids']:
                try:_label(svc,db,user,lid)
                except AppError as exc:item['current_reference_issues'].append({'label_id':lid,'reason':str(exc)})
            item['references_current']=not item['current_reference_issues'];result['windows'].append(item)
        result['events'].extend(dict(r) for r in db.execute('SELECT e.*,a.course_id FROM governance_asset_events e JOIN governance_assets a ON a.id=e.asset_id WHERE a.course_id=? ORDER BY e.id DESC',(cid,)))
        for row in db.execute('SELECT q.*,c.outcome,c.reason AS check_reason,c.evidence,c.checked_by,c.checked_at FROM governance_quick_assignments q LEFT JOIN governance_quick_decisions c ON c.assignment_id=q.id WHERE q.course_id=? ORDER BY q.id DESC',(cid,)):
            item=dict(row);item.pop('assessment',None)
            response=db.execute('SELECT status FROM responses WHERE id=?',(row['response_id'],)).fetchone()
            if user['role']=='moderator' and response['status'] not in {'adjudicated','released','withdrawn'}:
                for field in ('reason','outcome','check_reason','evidence'):item[field]=None
                item['decision_blinded']=True
            result['quickchecks'].append(item)
    return {'governance':result}


def report(svc,db,user,data):
    svc._role(user,*ROLES);kind=data.get('kind')
    if kind not in REPORT_KINDS:raise AppError('Unknown governance report')
    cid=data.get('course_id')
    if cid not in (None,''):cid=svc._course(db,user,cid)
    current=state(svc,db,user)['governance'];key={'governance_assets':'assets','governance_labels':'labels','governance_monitoring':'windows','governance_quickchecks':'quickchecks'}[kind]
    rows=[dict(r) for r in current[key] if cid in (None,'') or r['course_id']==cid]
    if key=='assets':
        columns=['id','course_id','package_id','title','version_label','target','status','available','availability_reason','integrity_valid','author_id','approved_by','calibration_students','model_digest','reason','body_sha256']
        for row in rows:row.update(calibration_students=row['body']['calibration_students'],model_digest=row['body']['binding']['model_digest'])
    elif key=='labels':columns=['id','course_id','package_id','response_id','result_id','cycle','partition','candidate_code','reference_mark','critical_error_analytic','critical_error_fuzzy','revision','replaces_label_id','status','integrity_valid','approved_by','reason','snapshot_sha256']
    elif key=='windows':columns=['id','asset_id','course_id','status','integrity_valid','references_current','registered_rows','eligible_rows','eligible_students','error_numerator','error_denominator','error_rate','coverage_numerator','coverage_denominator','coverage','threshold_breached','asset_suspended','course_paused','reason','body_sha256']
    else:columns=['id','course_id','asset_id','response_id','result_id','assigned_to','assigned_by','outcome','check_reason','evidence','checked_by','checked_at']
    course_ids=[cid] if cid not in (None,'') else [r[0] for r in db.execute('SELECT course_id FROM course_members WHERE user_id=? ORDER BY course_id',(user['id'],))]
    for scope in course_ids:
        svc._audit(db,user['id'],'report_requested',kind,scope,{'rows':sum(r['course_id']==scope for r in rows)})
    return {'title':kind.replace('_',' ').title(),'columns':columns,'rows':[{k:r.get(k) for k in columns} for r in rows],
            'metadata':{'auto_release':False,'caveat':CAVEAT,'kind':kind,'generated_at':_now(),'generated_by':user['username'],'row_count':len(rows),'course_ids':course_ids,
                        'format_scope':'Registered governance records; empty rows mean no records, not a validated system'}}


def _quick(svc,db,user,name,data):
    if name=='governance_quick_assign':
        svc._role(user,'moderator');response=svc._response(db,user,data);asset=_asset(svc,db,user,data.get('asset_id'),True)
        # Assignment is an administrative action and does not reveal the model
        # score to the blinded moderator. The owner can never become a reviewer
        # for this already-authored rubric through this action.
        advice=assess(svc,db,user,asset,response)
        if not advice['available'] or advice['advisory_route']!='QUICK_VERIFY':raise AppError('A current QUICK_VERIFY recommendation is required',409)
        target=svc._user(db,{'id':_id(data.get('assigned_to'),'assigned_to')});svc._role(target,'owner');svc._course(db,target,response['course_id'])
        if db.execute('SELECT 1 FROM governance_quick_assignments WHERE asset_id=? AND response_id=? AND result_id=? AND cycle=?',(asset['id'],response['id'],advice['result_id'],response['cycle'])).fetchone():raise AppError('This recommendation already has an assignment',409)
        qid=db.execute('INSERT INTO governance_quick_assignments(course_id,asset_id,response_id,result_id,cycle,assigned_to,assigned_by,reason,assessment,created_at) VALUES(?,?,?,?,?,?,?,?,?,?)',
                       (response['course_id'],asset['id'],response['id'],advice['result_id'],response['cycle'],target['id'],user['id'],_text(data,'reason',5000),_json(advice),_now())).lastrowid
        svc._audit(db,user['id'],'governance_quick_assign',qid,response['course_id'],{'assigned_to':target['id'],'response_id':response['id']})
        return {'id':qid,'assigned_to':target['id'],'official_route':'FULL_REVIEW','auto_release':False}
    svc._role(user,'owner');qid=_id(data.get('assignment_id'),'assignment_id')
    row=db.execute('SELECT * FROM governance_quick_assignments WHERE id=?',(qid,)).fetchone()
    if not row:raise AppError('Quick-check assignment not found',404)
    svc._course(db,user,row['course_id'])
    if row['assigned_to']!=user['id']:raise AppError('Only the assigned owner may perform the quick check',403)
    if db.execute('SELECT 1 FROM governance_quick_decisions WHERE assignment_id=?',(qid,)).fetchone():raise AppError('Quick check already has an immutable decision',409)
    response=svc._response(db,user,{'response_id':row['response_id']});asset=_asset(svc,db,user,row['asset_id'],True);advice=assess(svc,db,user,asset,response)
    if not advice['available'] or response['cycle']!=row['cycle'] or advice!=json.loads(row['assessment']):raise AppError('Recommendation changed or was suspended; create a fresh review',409)
    outcome=data.get('outcome')
    if outcome not in {'confirm','escalate'}:raise AppError('Quick check outcome must be confirm or escalate')
    reason=_text(data,'reason',5000);evidence=_text(data,'evidence',10000)
    db.execute('INSERT INTO governance_quick_decisions VALUES(?,?,?,?,?,?)',(qid,outcome,reason,evidence,user['id'],_now()))
    svc._audit(db,user['id'],'governance_quick_check',qid,row['course_id'],{'outcome':outcome,'response_id':row['response_id']})
    return {'id':qid,'outcome':outcome,'official_route':'FULL_REVIEW','auto_release':False,'faculty_workflow_unchanged':True}
