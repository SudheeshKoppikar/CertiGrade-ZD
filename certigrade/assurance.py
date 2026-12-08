"""Append-only faculty corrections, span relinking and scheduled monitoring.

A sealed review may be corrected only while model outputs and other reviews are
still withheld. Historical unsealed reviews are never retroactively declared
blind. Corrections change no deployed model and never release a result.
"""
from __future__ import annotations
from datetime import datetime, timezone
import hashlib
import json
from .service import AppError, _id, _json, _now, _text

REASONS = {
    'manual_assessment': 'Independent manual assessment',
    'arithmetic': 'Arithmetic correction', 'rubric_application': 'Rubric application',
    'misread_response': 'Response read incorrectly', 'alternative_valid': 'Alternative valid answer',
    'missing_evidence': 'Missing supporting evidence', 'mislinked_evidence': 'Incorrect evidence link',
    'span_boundary': 'Evidence span boundary', 'contradiction': 'Contradictory evidence',
}
ACTIONS = {'assurance_review_correct', 'assurance_evidence_link', 'assurance_schedule_create',
           'assurance_schedule_approve', 'assurance_schedule_disable'}
READ_ACTIONS = set()
REPORT_KINDS = ['assurance_corrections', 'assurance_evidence', 'assurance_monitoring']
STAFF = {'owner', 'operator', 'reviewer', 'moderator', 'release', 'analyst', 'auditor'}
REPORT_ROLES = {kind: STAFF for kind in REPORT_KINDS}


def _version(data, key='expected_version'):
    v = data.get(key)
    if isinstance(v, bool) or not isinstance(v, int) or v < 0:
        raise AppError(key + ' must be a nonnegative integer')
    return v


def _reason(data):
    code = data.get('reason_code')
    if not isinstance(code, str) or code not in REASONS:
        raise AppError('Choose a documented correction reason code')
    return code, _text(data, 'reason', 10000)


def seal_review(db, review_id, data=None):
    """Call only at initial review insertion, in the same write transaction."""
    code=(data or {}).get('reason_code','manual_assessment')
    if not isinstance(code,str) or code not in REASONS:raise AppError('Choose a documented review reason code')
    db.execute('INSERT INTO assurance_review_seals(review_id,reason_code,created_at) VALUES(?,?,?)', (review_id, code, _now()))


def effective_review(db, review):
    """Project current values while keeping original review ID and participant.

    criterion_marks remains serialized JSON, matching the original SQL row.
    Every historical correction remains independently retrievable.
    """
    out = dict(review)
    seal=db.execute('SELECT initial_action,reason_code FROM assurance_review_seals WHERE review_id=?',(out['id'],)).fetchone()
    out['reason_code']=seal['reason_code'] if seal else 'historical_unspecified'
    out['initial_action']=seal['initial_action'] if seal else 'historical_unspecified'
    correction = db.execute('SELECT * FROM assurance_review_corrections WHERE review_id=? ORDER BY version DESC LIMIT 1', (out['id'],)).fetchone()
    out.update(review_version=correction['version'] if correction else 0, correction_id=correction['id'] if correction else None)
    if correction:
        for k in ('mark', 'reason', 'criterion_marks', 'feedback'):
            out[k] = correction[k]
        out.update(reason_code=correction['reason_code'], corrected_at=correction['created_at'])
    return out


def effective_reviews(db, response_id=None, cycle=None):
    query = 'SELECT * FROM reviews WHERE 1=1'; args = []
    if response_id is not None: query += ' AND response_id=?'; args.append(response_id)
    if cycle is not None: query += ' AND cycle=?'; args.append(cycle)
    return [effective_review(db, r) for r in db.execute(query+' ORDER BY id', args)]


def guard_assignment_expiry(db, user, response, stage, now=None):
    """A due date expires authority; a new assignment event can renew it."""
    from .workflow import _latest
    slots = ('review1', 'review2') if stage == 'review' else (stage,)
    now = now or datetime.now(timezone.utc)
    for item in _latest(db, response['id'], response['cycle']):
        if item['slot'] in slots and item['user_id'] == user['id'] and item['due_at']:
            if datetime.fromisoformat(item['due_at']) <= now:
                raise AppError('Your assignment has expired; an authorized operator must renew or reassign it', 409)


def _correctable(db, response, review):
    return bool(response['cycle'] == review['cycle'] and response['status'] in {'awaiting_review','failed','submitted','appeal_open'}
        and db.execute('SELECT 1 FROM assurance_review_seals WHERE review_id=?', (review['id'],)).fetchone()
        and db.execute('SELECT COUNT(*) FROM reviews WHERE response_id=? AND cycle=?', (response['id'],response['cycle'])).fetchone()[0] == 1
        and not db.execute('SELECT 1 FROM decisions WHERE response_id=? AND cycle=?', (response['id'],response['cycle'])).fetchone())


def _review_correct(svc, db, user, data):
    svc._role(user, 'reviewer', 'moderator')
    response = svc._response(db, user, data, True)
    if data.get('revision') is None: raise AppError('Current response revision is required')
    from .workflow import guard
    guard(svc, db, user, response, 'review')
    svc._guard_blind_participant(db, user, response)
    review = db.execute('SELECT * FROM reviews WHERE id=?', (_id(data.get('review_id'),'review_id'),)).fetchone()
    if not review or review['response_id'] != response['id'] or review['reviewer_id'] != user['id']:
        raise AppError('Only your own review can be corrected', 403)
    if not _correctable(db, response, review):
        raise AppError('Blind correction is closed: a second review, adjudication, changed cycle, or unsealed historical review requires formal independent adjudication/appeal', 409)
    current = effective_review(db, review)
    if _version(data) != current['review_version']: raise AppError('The review has a newer correction; reload before editing', 409)
    package = json.loads(db.execute('SELECT data FROM packages WHERE id=?', (response['package_id'],)).fetchone()[0])
    mark, criteria = svc._review_marks(package, data)
    code, reason = _reason(data)
    feedback = _text(data, 'feedback', 20000, False)
    now = _now(); version = current['review_version']+1
    payload = dict(review_id=review['id'],response_id=response['id'],cycle=response['cycle'],version=version,
                   prior_correction_id=current['correction_id'],mark=mark,criterion_marks=criteria,reason_code=code,reason=reason,feedback=feedback,actor_id=user['id'],created_at=now)
    digest = hashlib.sha256(_json(payload).encode()).hexdigest()
    cid = db.execute('INSERT INTO assurance_review_corrections(review_id,response_id,course_id,cycle,version,prior_correction_id,mark,criterion_marks,reason_code,reason,feedback,actor_id,created_at,payload_sha256) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?)',
        (review['id'],response['id'],response['course_id'],response['cycle'],version,current['correction_id'],mark,_json(criteria),code,reason,feedback,user['id'],now,digest)).lastrowid
    svc._change_response(db, response, response['status'])
    svc._audit(db,user['id'],'assurance_review_correct',response['id'],response['course_id'],{'review_id':review['id'],'correction_id':cid,'version':version,'reason_code':code,'payload_sha256':digest})
    return {'id':cid,'review_id':review['id'],'review_version':version,'revision':response['revision']+1,'auto_release':False}


def _span(value, text, name):
    if not isinstance(value, dict) or set(value) != {'start','end','text'}: raise AppError(name+' must provide start, end and exact text')
    start, end = value['start'], value['end']
    if any(isinstance(v,bool) or not isinstance(v,int) for v in (start,end)) or not 0 <= start < end <= len(text): raise AppError(name+' offsets are outside the exact stored text')
    if text[start:end] != value['text'] or len(value['text']) > 2000: raise AppError(name+' must match the exact stored Unicode substring (maximum 2000 characters)')
    return dict(value)


def _evidence_link(svc, db, user, data):
    svc._role(user,'reviewer','moderator');response=svc._response(db,user,data,True)
    if data.get('revision') is None: raise AppError('Current response revision is required')
    if response['status'] not in {'submitted','awaiting_review','failed','reviewed','appeal_open'}: raise AppError('Evidence relinking is closed after adjudication; use a formal appeal',409)
    from .workflow import guard
    # A moderator who supplied a review remains a reviewer for this response.
    own = db.execute('SELECT 1 FROM reviews WHERE response_id=? AND cycle=? AND reviewer_id=?',(response['id'],response['cycle'],user['id'])).fetchone()
    stage = 'review' if user['role']=='reviewer' or own else 'moderator'
    guard(svc,db,user,response,stage);svc._guard_blind_participant(db,user,response)
    package=json.loads(db.execute('SELECT data FROM packages WHERE id=?',(response['package_id'],)).fetchone()[0])
    criterion_id=_text(data,'criterion_id',100)
    if criterion_id not in {c['id'] for c in package['criteria']}:raise AppError('Unknown rubric criterion')
    source_id=_text(data,'source_id',100);source=next((e for e in package['evidence'] if e['id']==source_id),None)
    if not source:raise AppError('Evidence must belong to the exact approved package')
    if source['effective_date']>package['exam_date']:raise AppError('Future-effective evidence is not authorized',409)
    if source.get('effective_until') and package['exam_date']>source['effective_until']:raise AppError('Expired evidence is not authorized for this examination date',409)
    answer_span=_span(data.get('answer_span'),response['answer'],'Answer span');source_span=_span(data.get('source_span'),source['text'],'Evidence span')
    code, reason=_reason(data)
    relation=data.get('relation')
    if relation not in {'supports','contradicts','insufficient'}:raise AppError('Relation must be supports, contradicts or insufficient')
    prior=db.execute('SELECT * FROM assurance_evidence_links WHERE response_id=? AND cycle=? AND criterion_id=? AND actor_id=? ORDER BY version DESC LIMIT 1',(response['id'],response['cycle'],criterion_id,user['id'])).fetchone()
    version=prior['version'] if prior else 0
    if _version(data)!=version:raise AppError('Evidence link has a newer version; reload',409)
    now=_now();payload={'answer_span':answer_span,'source_span':source_span,'source_id':source_id,'relation':relation,
        'answer_sha256':response['answer_hash'],'source_sha256':hashlib.sha256(source['text'].encode()).hexdigest(),
        'package_sha256':hashlib.sha256(_json(package).encode()).hexdigest(),'indexing':'Python Unicode code points; start inclusive, end exclusive',
        'blinded':not svc._visible_results(db,response,user)}
    lid=db.execute('INSERT INTO assurance_evidence_links(response_id,course_id,cycle,criterion_id,version,prior_link_id,body,reason_code,reason,actor_id,created_at) VALUES(?,?,?,?,?,?,?,?,?,?,?)',
        (response['id'],response['course_id'],response['cycle'],criterion_id,version+1,prior['id'] if prior else None,_json(payload),code,reason,user['id'],now)).lastrowid
    # Evidence annotations carry their own optimistic version; they do not
    # transition or revise the official marking state. The response revision
    # supplied above still rejects edits based on a changed grading cycle.
    svc._audit(db,user['id'],'assurance_evidence_link',response['id'],response['course_id'],{'link_id':lid,'criterion_id':criterion_id,'reason_code':code,'version':version+1})
    return {'id':lid,'version':version+1,'revision':response['revision'],'machine_trace_modified':False}


def action(svc, db, user, name, data):
    if name=='assurance_review_correct':return _review_correct(svc,db,user,data)
    if name=='assurance_evidence_link':return _evidence_link(svc,db,user,data)
    from . import governance
    if name=='assurance_schedule_create':
        svc._role(user,'owner');asset=governance._asset(svc,db,user,data.get('asset_id'),True)
        if asset['status']!='active':raise AppError('Only active approved assets can be monitored on schedule',409)
        minutes=data.get('interval_minutes')
        if isinstance(minutes,bool) or not isinstance(minutes,int) or not 5<=minutes<=43200:raise AppError('interval_minutes must be an integer from 5 to 43200')
        active=db.execute('SELECT s.id FROM assurance_monitor_schedules s WHERE s.asset_id=? AND NOT EXISTS(SELECT 1 FROM assurance_schedule_disables d WHERE d.schedule_id=s.id)',(asset['id'],)).fetchone()
        if active:raise AppError('Disable the previous schedule before creating a replacement',409)
        sid=db.execute('INSERT INTO assurance_monitor_schedules(asset_id,course_id,interval_minutes,author_id,reason,created_at) VALUES(?,?,?,?,?,?)',(asset['id'],asset['course_id'],minutes,user['id'],_text(data,'reason',4000),_now())).lastrowid
        svc._audit(db,user['id'],name,sid,asset['course_id'],{'asset_id':asset['id'],'interval_minutes':minutes})
        return {'id':sid,'approved':False}
    if name in {'assurance_schedule_approve','assurance_schedule_disable'}:
        svc._role(user,*(['moderator'] if name.endswith('approve') else ['owner','moderator']))
        sid=_id(data.get('schedule_id'),'schedule_id');row=db.execute('SELECT * FROM assurance_monitor_schedules WHERE id=?',(sid,)).fetchone()
        if not row:raise AppError('Monitoring schedule not found',404)
        svc._course(db,user,row['course_id'])
        if db.execute('SELECT 1 FROM assurance_schedule_disables WHERE schedule_id=?',(sid,)).fetchone():raise AppError('Schedule is disabled; create a new version',409)
        if name.endswith('approve'):
            if row['author_id']==user['id']:raise AppError('Independent schedule approval is required',403)
            governance._asset(svc,db,user,row['asset_id'],True)
            db.execute('INSERT INTO assurance_schedule_approvals(schedule_id,approved_by,approved_at) VALUES(?,?,?)',(sid,user['id'],_now()))
        else:
            db.execute('INSERT INTO assurance_schedule_disables(schedule_id,actor_id,reason,created_at) VALUES(?,?,?,?)',(sid,user['id'],_text(data,'reason',4000),_now()))
        svc._audit(db,user['id'],name,sid,row['course_id'])
        return {'id':sid,'status':'approved' if name.endswith('approve') else 'disabled'}
    raise AppError('Unknown assurance action',404)


def run_due(svc, now=None, limit=100):
    """Run each due slot once; the OS scheduler may safely invoke repeatedly.

    Uses the stored active course owner's authority after independent approval.
    A disabled/ineligible account records a blocked run, never a substitute user.
    Each monitor call runs under a savepoint; failure cannot retain partial work.
    """
    from . import governance
    now=now or datetime.now(timezone.utc)
    if now.tzinfo is None:raise ValueError('now must carry an explicit timezone')
    if isinstance(limit,bool) or not isinstance(limit,int) or not 1<=limit<=1000:raise ValueError('limit must be 1..1000')
    with svc._tx(read_only=True) as db:
        # Limit completed due work, not the first active schedule IDs: an old
        # not-yet-due/already-processed schedule must not starve later courses.
        ids=[r[0] for r in db.execute('SELECT s.id FROM assurance_monitor_schedules s JOIN assurance_schedule_approvals a ON a.schedule_id=s.id WHERE NOT EXISTS(SELECT 1 FROM assurance_schedule_disables d WHERE d.schedule_id=s.id) ORDER BY s.id')]
    outcomes=[]
    for sid in ids:
        if len(outcomes)>=limit:break
        with svc._tx() as db:
            row=db.execute('SELECT s.*,a.approved_at FROM assurance_monitor_schedules s JOIN assurance_schedule_approvals a ON a.schedule_id=s.id WHERE s.id=? AND NOT EXISTS(SELECT 1 FROM assurance_schedule_disables d WHERE d.schedule_id=s.id)',(sid,)).fetchone()
            if not row:continue
            elapsed=(now-datetime.fromisoformat(row['approved_at'])).total_seconds()
            if elapsed<row['interval_minutes']*60:continue
            slot=int(elapsed//(row['interval_minutes']*60))
            if db.execute('SELECT 1 FROM assurance_monitor_runs WHERE schedule_id=? AND due_slot=?',(sid,slot)).fetchone():continue
            result={};status='failed';window_id=None
            db.execute('SAVEPOINT scheduled_monitor')
            try:
                user=svc._user(db,{'id':row['author_id']});svc._role(user,'owner');svc._course(db,user,row['course_id'])
                asset=governance._asset(svc,db,user,row['asset_id'],True)
                if asset['status']!='active':raise AppError('Asset is suspended; schedule did not run',409)
                census=[]
                for label in db.execute("SELECT l.* FROM governance_labels l WHERE l.package_id=? AND l.partition='monitoring' AND NOT EXISTS(SELECT 1 FROM governance_window_labels w WHERE w.asset_id=? AND w.label_id=l.id) AND NOT EXISTS(SELECT 1 FROM governance_labels newer WHERE newer.response_id=l.response_id AND newer.id>l.id AND newer.partition=l.partition AND json_extract(newer.snapshot,'$.binding')=json_extract(l.snapshot,'$.binding')) ORDER BY l.id",(asset['package_id'],asset['id'])):
                    if json.loads(label['snapshot'])['binding']==asset['body']['binding']:census.append(label['id'])
                if not census:status='no_labels';result={'reason':'No unused monitoring labels; no coverage or error estimate was invented'}
                else:
                    result=governance.action(svc,db,user,'governance_monitor',{'asset_id':asset['id'],'label_ids':census})
                    status='completed' if result['status']=='valid' else 'invalid';window_id=result['id']
                db.execute('RELEASE scheduled_monitor')
            except Exception as exc:
                db.execute('ROLLBACK TO scheduled_monitor');db.execute('RELEASE scheduled_monitor')
                status='blocked' if isinstance(exc,AppError) else 'failed'
                result={'reason':str(exc) if isinstance(exc,AppError) else 'Unexpected monitoring failure; inspect server diagnostics','error_type':type(exc).__name__}
            if status != 'completed':
                # A scheduled monitor is a safety gate. Missing labels, invalid
                # windows or lost authority cannot leave auto-accept enabled.
                latest=db.execute('SELECT status FROM governance_asset_events WHERE asset_id=? ORDER BY id DESC LIMIT 1',(row['asset_id'],)).fetchone()
                if not latest or latest['status']!='suspended':
                    db.execute('INSERT INTO governance_asset_events(asset_id,status,reason,actor_id,created_at) VALUES(?,?,?,?,?)',
                        (row['asset_id'],'suspended','Scheduled monitoring '+status+'; independent recovery and fresh valid monitoring are required',row['author_id'],now.isoformat()))
                result['asset_suspended']=True
            rid=db.execute('INSERT INTO assurance_monitor_runs(schedule_id,course_id,due_slot,status,window_id,body,created_at) VALUES(?,?,?,?,?,?,?)',(sid,row['course_id'],slot,status,window_id,_json(result),now.isoformat())).lastrowid
            svc._audit(db,row['author_id'],'assurance_monitor_run',rid,row['course_id'],{'schedule_id':sid,'due_slot':slot,'status':status,'window_id':window_id})
            outcomes.append({'id':rid,'schedule_id':sid,'due_slot':slot,'status':status,'window_id':window_id})
    return outcomes



def monitoring_health(db, asset_id, now=None):
    """Fail closed on absent, disabled, failed or stale approved monitoring.

    Selective routing calls this at decision *and* publication time; no worker
    invocation is required to detect a stopped/stale worker.
    """
    from datetime import timedelta
    now=now or datetime.now(timezone.utc)
    schedule=db.execute('SELECT s.*,a.approved_at FROM assurance_monitor_schedules s JOIN assurance_schedule_approvals a ON a.schedule_id=s.id WHERE s.asset_id=? AND NOT EXISTS(SELECT 1 FROM assurance_schedule_disables d WHERE d.schedule_id=s.id) ORDER BY s.id DESC LIMIT 1',(asset_id,)).fetchone()
    out={'available':False,'reason':'No active independently approved monitoring schedule','schedule_id':None,'last_run_id':None,'next_due_at':None}
    if not schedule:return out
    out['schedule_id']=schedule['id']
    actor=db.execute('SELECT role,active FROM users WHERE id=?',(schedule['author_id'],)).fetchone()
    if not actor or not actor['active'] or actor['role']!='owner' or not db.execute('SELECT 1 FROM course_members WHERE user_id=? AND course_id=?',(schedule['author_id'],schedule['course_id'])).fetchone():
        out['reason']='Scheduled monitoring author is no longer authorized';return out
    latest=db.execute('SELECT * FROM assurance_monitor_runs WHERE schedule_id=? ORDER BY due_slot DESC LIMIT 1',(schedule['id'],)).fetchone()
    if not latest:out['reason']='An initial valid scheduled monitoring window is required';return out
    out['last_run_id']=latest['id']
    recorded=datetime.fromisoformat(latest['created_at'])
    if now<recorded:out['reason']='Monitoring timestamp is in the future; check the server clock';return out
    deadline=recorded+timedelta(minutes=schedule['interval_minutes'])
    out['next_due_at']=deadline.isoformat()
    if latest['status']!='completed':out['reason']='Latest scheduled monitoring did not produce a valid completed window';return out
    if now>=deadline:out['reason']='Scheduled monitoring is stale; auto-accept remains disabled';return out
    window=db.execute('SELECT * FROM governance_windows WHERE id=? AND asset_id=? AND course_id=?',(latest['window_id'],asset_id,schedule['course_id'])).fetchone()
    if not window:out['reason']='Monitoring evidence is unavailable';return out
    body=json.loads(window['body'])
    if hashlib.sha256(_json(body).encode()).hexdigest()!=window['body_sha256']:
        out['reason']='Monitoring evidence digest mismatch';return out
    for lid in body.get('label_ids',[]):
        label=db.execute('SELECT l.* FROM governance_labels l JOIN governance_label_approvals p ON p.label_id=l.id WHERE l.id=?',(lid,)).fetchone()
        if not label or db.execute('SELECT 1 FROM governance_labels WHERE response_id=? AND cycle=? AND revision>?',(label['response_id'],label['cycle'],label['revision'])).fetchone():
            out['reason']='Monitoring reference has been corrected or is unavailable';return out
        snapshot=json.loads(label['snapshot'])
        if hashlib.sha256(_json(snapshot).encode()).hexdigest()!=label['snapshot_sha256']:
            out['reason']='Monitoring reference digest mismatch';return out
        response=db.execute('SELECT cycle,status FROM responses WHERE id=?',(label['response_id'],)).fetchone()
        if not response or response['cycle']!=label['cycle'] or response['status'] not in {'adjudicated','released'}:
            out['reason']='Monitoring reference is stale after a changed faculty cycle';return out
    if body.get('status')!='valid' or body.get('threshold_breached'):out['reason']='Monitoring thresholds failed';return out
    out.update(available=True,reason='A current valid approved scheduled monitoring window is available')
    return out


def state(svc, db, user):
    result={'reasons':REASONS,'own_reviews':[],'corrections':[],'evidence':[],'schedules':[],'runs':[]}
    if user['role'] not in STAFF:return {'assurance':result}
    courses=[r[0] for r in db.execute('SELECT course_id FROM course_members WHERE user_id=?',(user['id'],))]
    for cid in courses:
        for response in db.execute('SELECT * FROM responses WHERE course_id=?',(cid,)):
            visible=svc._visible_results(db,response,user)
            for review in db.execute('SELECT * FROM reviews WHERE response_id=?',(response['id'],)):
                own=review['reviewer_id']==user['id']
                if own and review['cycle']==response['cycle']:
                    item=effective_review(db,review);item['criterion_marks']=json.loads(item['criterion_marks']);item.update(course_id=cid,response_revision=response['revision'],can_correct=_correctable(db,response,review))
                    result['own_reviews'].append(item)
                if ((visible or user['role']=='auditor') and user['role'] not in {'owner','operator'}) or (own and review['cycle']==response['cycle']):
                    for correction in db.execute('SELECT * FROM assurance_review_corrections WHERE review_id=? ORDER BY version',(review['id'],)):
                        item=dict(correction);item['criterion_marks']=json.loads(item['criterion_marks']);result['corrections'].append(item)
            for link in db.execute('SELECT * FROM assurance_evidence_links WHERE response_id=? ORDER BY id',(response['id'],)):
                own_current=link['actor_id']==user['id'] and link['cycle']==response['cycle']
                if not own_current and ((not visible and user['role']!='auditor') or user['role'] in {'owner','operator'}):continue
                item=dict(link);item['body']=json.loads(item['body']);result['evidence'].append(item)
        if user['role'] in {'owner','operator','moderator','release','analyst','auditor'}:
            for schedule in db.execute('SELECT s.*,a.approved_by,a.approved_at,d.created_at AS disabled_at FROM assurance_monitor_schedules s LEFT JOIN assurance_schedule_approvals a ON a.schedule_id=s.id LEFT JOIN assurance_schedule_disables d ON d.schedule_id=s.id WHERE s.course_id=? ORDER BY s.id',(cid,)):
                item=dict(schedule);item['status']='disabled' if item['disabled_at'] else 'approved' if item['approved_by'] else 'pending';result['schedules'].append(item)
            for run in db.execute('SELECT * FROM assurance_monitor_runs WHERE course_id=? ORDER BY id',(cid,)):
                item=dict(run);item['body']=json.loads(item['body']) if user['role']!='moderator' else {'note':'Detailed monitoring outcomes withheld from marking roles; use authorized analysis account'}
                result['runs'].append(item)
    return {'assurance':result}


def report(svc, db, user, data):
    kind=data.get('kind')
    if kind not in REPORT_KINDS:raise AppError('Unknown assurance report')
    svc._role(user,*REPORT_ROLES[kind]);cid=svc._course(db,user,data['course_id']) if data.get('course_id') not in (None,'') else None
    info=state(svc,db,user)['assurance']
    key={'assurance_corrections':'corrections','assurance_evidence':'evidence','assurance_monitoring':'runs'}[kind]
    columns={'corrections':['id','course_id','response_id','cycle','review_id','version','prior_correction_id','mark','criterion_marks','reason_code','reason','feedback','actor_id','created_at','payload_sha256'],
             'evidence':['id','course_id','response_id','cycle','criterion_id','version','prior_link_id','body','reason_code','reason','actor_id','created_at'],
             'runs':['id','course_id','schedule_id','due_slot','status','window_id','body','created_at']}[key]
    rows=[{k:r.get(k) for k in columns} for r in info[key] if cid is None or r['course_id']==cid]
    courses=[cid] if cid is not None else [r[0] for r in db.execute('SELECT course_id FROM course_members WHERE user_id=?',(user['id'],))]
    for scope in courses:svc._audit(db,user['id'],'report_requested',kind,scope,{'rows':sum(r['course_id']==scope for r in rows)})
    return {'title':'CertiGrade '+kind.replace('_',' ').title(),'columns':columns,'rows':rows,'metadata':{'kind':kind,'course_ids':courses,'generated_by':user['id'],'generated_at':_now(),'row_count':len(rows),'auto_release':False,'status':'Append-only records; scheduled metrics require approved real faculty reference labels'}}
