"""Governed faculty allocation, prospective recusal, and accountable issue holds."""
from datetime import datetime, timezone
from .service import AppError, _bool, _id, _now, _text

ACTIONS = {'workflow_assignment_set','workflow_policy_set','workflow_policy_approve','workflow_conflict_declare','workflow_issue_open','workflow_issue_inspect','workflow_issue_resolve'}
READ_ACTIONS = set()
REPORT_ROLES = {'workflow_assignments':{'owner','operator','moderator','release','auditor'},
                'workflow_conflicts':{'owner','operator','auditor'},
                'workflow_issues':{'owner','operator','moderator','release','auditor'}}
REPORT_KINDS = tuple(REPORT_ROLES)
MARKERS = {'reviewer','moderator','release'}
STAFF = {'owner','operator','reviewer','moderator','release','analyst','auditor'}
SLOTS = {'review1':{'reviewer','moderator'},'review2':{'reviewer','moderator'},'moderator':{'moderator'},'release':{'release'}}


def _version(data):
    value=data.get('expected_version')
    if type(value) is not int or value<0: raise AppError('expected_version must be a nonnegative integer')
    return value


def _cycle(data):
    value=data.get('cycle')
    if type(value) is not int or value<0: raise AppError('cycle must be a nonnegative integer')
    return value


def _due(value):
    if value in (None,''): return None
    if not isinstance(value,str) or len(value)>50: raise AppError('due_at must be a timestamp with a timezone')
    try:
        stamp=datetime.fromisoformat(value.replace('Z','+00:00'))
        if stamp.tzinfo is None: raise ValueError()
        return stamp.astimezone(timezone.utc).isoformat(timespec='seconds')
    except (ValueError, OverflowError) as exc: raise AppError('due_at must be an ISO timestamp with a timezone') from exc


def _latest(db,rid,cycle):
    return [dict(r) for r in db.execute('SELECT a.* FROM workflow_assignment_events a WHERE a.response_id=? AND a.cycle=? AND NOT EXISTS(SELECT 1 FROM workflow_assignment_events n WHERE n.response_id=a.response_id AND n.cycle=a.cycle AND n.slot=a.slot AND n.version>a.version) ORDER BY a.slot',(rid,cycle))]


def _policy(db,cid):
    row=db.execute('SELECT p.*,a.approved_by,a.approved_at FROM workflow_policy_events p JOIN workflow_policy_approvals a ON a.policy_id=p.id WHERE p.course_id=? ORDER BY p.version DESC LIMIT 1',(cid,)).fetchone()
    return dict(row) if row else None


def _participated(db,rid,uid):
    return bool(db.execute('SELECT 1 FROM reviews WHERE response_id=? AND reviewer_id=?',(rid,uid)).fetchone() or
                db.execute('SELECT 1 FROM decisions WHERE response_id=? AND actor_id=?',(rid,uid)).fetchone() or
                db.execute("SELECT 1 FROM audit WHERE action='release' AND entity=? AND actor_id=?",(str(rid),uid)).fetchone())


def _completed(db,a):
    if a['user_id'] is None: return False
    if a['slot'].startswith('review'):
        return bool(db.execute('SELECT 1 FROM reviews WHERE response_id=? AND cycle=? AND reviewer_id=?',(a['response_id'],a['cycle'],a['user_id'])).fetchone())
    if a['slot']=='moderator':
        return bool(db.execute('SELECT 1 FROM decisions WHERE response_id=? AND cycle=? AND actor_id=?',(a['response_id'],a['cycle'],a['user_id'])).fetchone())
    return bool(db.execute("SELECT 1 FROM audit WHERE action='release' AND entity=? AND actor_id=? AND json_extract(payload,'$.cycle')=?",(str(a['response_id']),a['user_id'],a['cycle'])).fetchone())


def _blocked(db,pid,rid=None):
    if rid is None:
        return db.execute("SELECT id FROM workflow_issues WHERE package_id=? AND response_id IS NULL AND status IN('open','corrected') LIMIT 1",(pid,)).fetchone()
    return db.execute("SELECT id FROM workflow_issues WHERE package_id=? AND (response_id IS NULL OR response_id=?) AND status IN('open','corrected') LIMIT 1",(pid,rid)).fetchone()


def guard_package(svc,db,package_id,response_id=None):
    """Call before new submission/evaluation; row-scoped holds need response_id."""
    issue=_blocked(db,package_id,response_id)
    if issue: raise AppError(f'Issue {issue[0]} holds this assessment; review Workflow issues',409)


def _informed(db,row,uid):
    return bool(db.execute('SELECT 1 FROM workflow_issues i LEFT JOIN workflow_issue_inspections s ON s.issue_id=i.id AND s.user_id=? WHERE i.package_id=? AND (i.response_id IS NULL OR i.response_id=?) AND (i.opened_by=? OR s.user_id IS NOT NULL) LIMIT 1',(uid,row['package_id'],row['id'],uid)).fetchone())


def guard(svc,db,user,row,stage):
    """Called within the marking transaction after course access validation."""
    guard_package(svc,db,row['package_id'],row['id'])
    if _informed(db,row,user['id']): raise AppError('An issue reporter or investigator cannot independently mark or release affected responses',409)
    if db.execute('SELECT 1 FROM workflow_conflicts WHERE response_id=? AND user_id=?',(row['id'],user['id'])).fetchone():
        raise AppError('Your declared recusal prevents participation in this response',409)
    policy=_policy(db,row['course_id'])
    assignments=_latest(db,row['id'],row['cycle'])
    slots=('review1','review2') if stage=='review' else (stage,)
    relevant=[a for a in assignments if a['slot'] in slots and a['user_id'] is not None]
    # Explicit allocation constrains its stage even when course-wide allocation is optional.
    if relevant or (policy and policy['required']):
        if not any(a['user_id']==user['id'] for a in relevant): raise AppError('A current-cycle assignment to you is required for this action',409)
    from .assurance import guard_assignment_expiry
    guard_assignment_expiry(db,user,row,stage)


def _independent(db,row,uid,slot):
    if _informed(db,row,uid): raise AppError('An issue reporter or investigator cannot be assigned to affected responses',409)
    if slot=='moderator' and db.execute('SELECT 1 FROM reviews WHERE response_id=? AND reviewer_id=?',(row['id'],uid)).fetchone():
        raise AppError('A prior reviewer cannot be assigned to moderate this response',409)
    if row['cycle'] and slot!='release' and db.execute('SELECT 1 FROM decisions WHERE response_id=? AND actor_id=?',(row['id'],uid)).fetchone():
        raise AppError('A previous adjudicator cannot be assigned to this appeal',409)
    if slot=='release' and _participated(db,row['id'],uid):
        # A prior release alone does not prevent the same independent release officer re-releasing.
        if db.execute('SELECT 1 FROM reviews WHERE response_id=? AND reviewer_id=?',(row['id'],uid)).fetchone() or db.execute('SELECT 1 FROM decisions WHERE response_id=? AND actor_id=?',(row['id'],uid)).fetchone():
            raise AppError('A prior marker cannot release this response',409)


def action(svc,db,user,name,data):
    if name=='workflow_policy_set':
        svc._role(user,'owner');cid=svc._course(db,user,data.get('course_id'));old=db.execute('SELECT * FROM workflow_policy_events WHERE course_id=? ORDER BY version DESC LIMIT 1',(cid,)).fetchone();version=old['version'] if old else 0
        if _version(data)!=version: raise AppError('Workflow policy changed; refresh',409)
        required=_bool(data,'required');reason=_text(data,'reason',4000)
        pid=db.execute('INSERT INTO workflow_policy_events(course_id,version,required,reason,actor_id,created_at) VALUES(?,?,?,?,?,?)',(cid,version+1,int(required),reason,user['id'],_now())).lastrowid
        svc._audit(db,user['id'],name,cid,cid,{'version':version+1,'required':required,'reason':reason})
        return {'id':pid,'course_id':cid,'version':version+1,'required':required,'status':'pending'}
    if name=='workflow_policy_approve':
        svc._role(user,'moderator');row=db.execute('SELECT * FROM workflow_policy_events WHERE id=?',(_id(data.get('policy_id'),'policy_id'),)).fetchone()
        if not row: raise AppError('Workflow policy proposal not found',404)
        svc._course(db,user,row['course_id'])
        if row['actor_id']==user['id']: raise AppError('A separate moderator must approve the policy',409)
        if db.execute('SELECT MAX(version) FROM workflow_policy_events WHERE course_id=?',(row['course_id'],)).fetchone()[0]!=row['version']: raise AppError('Only the latest workflow policy proposal can be approved',409)
        if db.execute('SELECT 1 FROM workflow_policy_approvals WHERE policy_id=?',(row['id'],)).fetchone(): raise AppError('Workflow policy is already approved',409)
        db.execute('INSERT INTO workflow_policy_approvals VALUES(?,?,?)',(row['id'],user['id'],_now()))
        svc._audit(db,user['id'],name,row['id'],row['course_id'],{'version':row['version'],'required':bool(row['required'])})
        return {'id':row['id'],'version':row['version'],'status':'approved'}
    if name=='workflow_assignment_set':
        svc._role(user,'owner','operator');row=svc._response(db,user,data)
        if _cycle(data)!=row['cycle']: raise AppError('Response cycle changed; refresh',409)
        if row['status'] in {'released','withdrawn'}: raise AppError('Closed responses cannot be assigned',409)
        slot=data.get('slot')
        if not isinstance(slot,str) or slot not in SLOTS: raise AppError('Unknown assignment slot')
        existing=_latest(db,row['id'],row['cycle']);old=next((a for a in existing if a['slot']==slot),None);version=old['version'] if old else 0
        if _version(data)!=version: raise AppError('Assignment changed; refresh',409)
        if old and _completed(db,old): raise AppError('Completed assignments are retained; use a fresh appeal cycle',409)
        if slot.startswith('review') and db.execute('SELECT COUNT(*) FROM reviews WHERE response_id=? AND cycle=?',(row['id'],row['cycle'])).fetchone()[0]>=2: raise AppError('Both reviews are already complete; no new review allocation is allowed',409)
        if slot=='moderator' and db.execute('SELECT 1 FROM decisions WHERE response_id=? AND cycle=?',(row['id'],row['cycle'])).fetchone(): raise AppError('This cycle has already been adjudicated',409)
        uid=_id(data['user_id'],'user_id') if data.get('user_id') not in (None,'') else None
        if uid is not None:
            staff=db.execute('SELECT u.* FROM users u JOIN course_members m ON m.user_id=u.id WHERE u.id=? AND m.course_id=? AND u.active=1',(uid,row['course_id'])).fetchone()
            if not staff or staff['role'] not in SLOTS[slot]: raise AppError('Assignee must be an active course member with the appropriate role')
            if any(a['slot']!=slot and a['user_id']==uid for a in existing): raise AppError('Each assignment slot requires a distinct person',409)
            if db.execute('SELECT 1 FROM workflow_conflicts WHERE response_id=? AND user_id=?',(row['id'],uid)).fetchone(): raise AppError('A recused person cannot be assigned',409)
            if slot.startswith('review') and db.execute('SELECT 1 FROM reviews WHERE response_id=? AND cycle=? AND reviewer_id=?',(row['id'],row['cycle'],uid)).fetchone(): raise AppError('This person already submitted a review; do not backdate an allocation',409)
            _independent(db,row,uid,slot)
        due=_due(data.get('due_at'));reason=_text(data,'reason',4000)
        aid=db.execute('INSERT INTO workflow_assignment_events(response_id,course_id,cycle,slot,user_id,due_at,version,reason,assigned_by,created_at) VALUES(?,?,?,?,?,?,?,?,?,?)',(row['id'],row['course_id'],row['cycle'],slot,uid,due,version+1,reason,user['id'],_now())).lastrowid
        svc._audit(db,user['id'],name,aid,row['course_id'],{'response_id':row['id'],'cycle':row['cycle'],'slot':slot,'user_id':uid,'version':version+1})
        return {'id':aid,'response_id':row['id'],'cycle':row['cycle'],'slot':slot,'version':version+1}
    if name=='workflow_conflict_declare':
        svc._role(user,*MARKERS);row=svc._response(db,user,data);reason=_text(data,'reason',4000)
        old=db.execute('SELECT * FROM workflow_conflicts WHERE response_id=? AND user_id=?',(row['id'],user['id'])).fetchone()
        if old:
            if old['reason']!=reason: raise AppError('Recusal is immutable; record further concerns as an issue',409)
            return {'id':old['id'],'response_id':row['id'],'recused':True}
        if _participated(db,row['id'],user['id']): raise AppError('Late conflict discovery requires an issue hold; prior marking cannot be silently invalidated',409)
        if row['status']=='withdrawn': raise AppError('Response is withdrawn',409)
        eid=db.execute('INSERT INTO workflow_conflicts(response_id,course_id,user_id,reason,created_at) VALUES(?,?,?,?,?)',(row['id'],row['course_id'],user['id'],reason,_now())).lastrowid
        svc._audit(db,user['id'],name,eid,row['course_id'],{'response_id':row['id']})
        return {'id':eid,'response_id':row['id'],'recused':True}
    if name=='workflow_issue_open':
        svc._role(user,'owner','operator','reviewer','moderator','release');package=svc._package(db,user,data.get('package_id'))
        rid=_id(data['response_id'],'response_id') if data.get('response_id') not in (None,'') else None
        if rid is not None:
            row=svc._response(db,user,{'response_id':rid})
            if row['package_id']!=package['id']: raise AppError('Response belongs to another package')
            if row['status']=='withdrawn': raise AppError('Use an active response for a response issue',409)
        title=_text(data,'title',200);reason=_text(data,'reason',10000)
        if db.execute("SELECT 1 FROM workflow_issues WHERE package_id=? AND response_id IS ? AND status='open'",(package['id'],rid)).fetchone(): raise AppError('This scope already has an open issue',409)
        iid=db.execute('INSERT INTO workflow_issues(package_id,response_id,course_id,title,reason,opened_by,created_at) VALUES(?,?,?,?,?,?,?)',(package['id'],rid,package['course_id'],title,reason,user['id'],_now())).lastrowid
        impacts=[]
        for row in db.execute("SELECT * FROM responses WHERE package_id=? AND (? IS NULL OR id=?) AND status!='withdrawn' ORDER BY id",(package['id'],rid,rid)).fetchall():
            aid=None
            if row['status'] in {'queued','running'}:
                db.execute("UPDATE jobs SET status='cancelled',finished_at=?,error=? WHERE response_id=? AND status IN('queued','running')",(_now(),f'Assessment issue {iid} holds evaluation',row['id']))
                svc._change_response(db,row,'failed')
            if row['status']=='released':
                # Explicit issue action authorizes withholding only, never a mark change or release.
                aid=db.execute("INSERT INTO appeals(response_id,cycle,opened_by,reason,status,created_at) VALUES(?,?,?,?, 'open',?)",(row['id'],row['cycle']+1,user['id'],f'Assessment issue {iid}: independent re-review required',_now())).lastrowid
                svc._change_response(db,row,'appeal_open',cycle=row['cycle']+1,final_mark=None,feedback='',released_at=None)
                svc._audit(db,user['id'],'workflow_issue_withheld',row['id'],row['course_id'],{'issue_id':iid,'appeal_id':aid,'cycle':row['cycle']+1})
                from .integrations import _notify
                _notify(db,row['course_id'],row['candidate_code'],'candidate','assessment_withheld',row['id'],'This result is withheld pending an independent assessment review.')
            db.execute('INSERT INTO workflow_issue_impacts(issue_id,response_id,source_cycle,source_status,appeal_id) VALUES(?,?,?,?,?)',(iid,row['id'],row['cycle'],row['status'],aid))
            impacts.append({'response_id':row['id'],'appeal_id':aid})
        svc._audit(db,user['id'],name,iid,package['course_id'],{'package_id':package['id'],'response_id':rid,'affected':len(impacts)})
        return {'id':iid,'version':1,'status':'open','impact':impacts}
    if name=='workflow_issue_inspect':
        svc._role(user,'moderator');issue=db.execute('SELECT * FROM workflow_issues WHERE id=?',(_id(data.get('issue_id'),'issue_id'),)).fetchone()
        if not issue: raise AppError('Issue not found',404)
        svc._course(db,user,issue['course_id'])
        if issue['status']!='open': raise AppError('Only open issues can be investigated',409)
        if issue['opened_by']==user['id']: raise AppError('A separate moderator must investigate this issue',409)
        if any(_participated(db,r[0],user['id']) for r in db.execute('SELECT response_id FROM workflow_issue_impacts WHERE issue_id=?',(issue['id'],))): raise AppError('An affected marker cannot independently investigate their own work',409)
        db.execute('INSERT OR IGNORE INTO workflow_issue_inspections VALUES(?,?,?)',(issue['id'],user['id'],_now()))
        svc._audit(db,user['id'],name,issue['id'],issue['course_id'])
        return {'issue':dict(issue),'investigator_excluded_from_marking':True}
    if name=='workflow_issue_resolve':
        svc._role(user,'moderator');issue=db.execute('SELECT * FROM workflow_issues WHERE id=?',(_id(data.get('issue_id'),'issue_id'),)).fetchone()
        if not issue: raise AppError('Issue not found',404)
        svc._course(db,user,issue['course_id'])
        if issue['status']!='open' or _version(data)!=issue['version']: raise AppError('Issue changed or was already resolved',409)
        if issue['opened_by']==user['id']: raise AppError('A different moderator must resolve this issue',409)
        if not db.execute('SELECT 1 FROM workflow_issue_inspections WHERE issue_id=? AND user_id=?',(issue['id'],user['id'])).fetchone(): raise AppError('Inspect the issue as an independent investigator before resolving it',409)
        # An affected marker must not decide whether their own work survives this concern.
        impacted=[r[0] for r in db.execute('SELECT response_id FROM workflow_issue_impacts WHERE issue_id=?',(issue['id'],))]
        if any(_participated(db,rid,user['id']) for rid in impacted): raise AppError('An affected marker or release officer cannot resolve this issue',409)
        disposition=data.get('disposition');reason=_text(data,'reason',10000);replacement=None
        if disposition not in ('dismissed','corrected'): raise AppError('disposition must be dismissed or corrected')
        if disposition=='corrected':
            replacement=svc._package(db,user,data.get('replacement_package_id'))
            if replacement['id']==issue['package_id'] or replacement['course_id']!=issue['course_id'] or replacement['status']!='approved': raise AppError('Correction needs a different approved package in the same course')
            guard_package(svc,db,replacement['id'])
            replacement=replacement['id']
            if issue['response_id'] is None: db.execute("UPDATE packages SET status='archived' WHERE id=? AND status!='archived'",(issue['package_id'],))
        elif data.get('replacement_package_id') not in (None,''): raise AppError('A dismissed issue must not name a replacement package')
        db.execute('UPDATE workflow_issues SET status=?,version=2,resolution_reason=?,replacement_package_id=?,resolved_by=?,resolved_at=? WHERE id=?',(disposition,reason,replacement,user['id'],_now(),issue['id']))
        svc._audit(db,user['id'],name,issue['id'],issue['course_id'],{'disposition':disposition,'replacement_package_id':replacement,'reason':reason})
        return {'id':issue['id'],'version':2,'status':disposition}
    raise AppError('Unknown workflow action',404)


def state(svc,db,user):
    result={'policies':[],'staff':[],'assignments':[],'conflicts':[],'issues':[]}
    if user['role'] not in STAFF: return {'workflow':result}
    courses=[r[0] for r in db.execute('SELECT course_id FROM course_members WHERE user_id=?',(user['id'],))]
    for cid in courses:
        active=_policy(db,cid)
        p=db.execute('SELECT p.*,a.approved_by,a.approved_at FROM workflow_policy_events p LEFT JOIN workflow_policy_approvals a ON a.policy_id=p.id WHERE p.course_id=? ORDER BY p.version DESC LIMIT 1',(cid,)).fetchone()
        result['policies'].append({'id':p['id'] if p else None,'course_id':cid,'required':bool(p and p['required']),'active_required':bool(active and active['required']),'version':p['version'] if p else 0,'reason':p['reason'] if p else '', 'updated_by':p['actor_id'] if p else None,'updated_at':p['created_at'] if p else None,'status':'approved' if p and p['approved_by'] else 'pending' if p else 'default','approved_by':p['approved_by'] if p else None,'approved_at':p['approved_at'] if p else None})
        if user['role'] in {'owner','operator'}:
            result['staff'].extend(dict(r) for r in db.execute("SELECT u.id,u.username,u.role,m.course_id FROM users u JOIN course_members m ON m.user_id=u.id WHERE m.course_id=? AND u.active=1 AND u.role IN('reviewer','moderator','release') ORDER BY u.id",(cid,)))
        for r in db.execute('SELECT * FROM responses WHERE course_id=? ORDER BY id',(cid,)).fetchall():
            for a in db.execute('SELECT a.*,u.username FROM workflow_assignment_events a LEFT JOIN users u ON u.id=a.user_id WHERE a.response_id=? AND NOT EXISTS(SELECT 1 FROM workflow_assignment_events n WHERE n.response_id=a.response_id AND n.cycle=a.cycle AND n.slot=a.slot AND n.version>a.version) ORDER BY a.cycle,a.slot',(r['id'],)):
                a=dict(a)
                if user['role'] in {'reviewer','analyst'} and a['user_id']!=user['id']: continue
                a['completed']=_completed(db,a);a['current_cycle']=a['cycle']==r['cycle'];a['overdue']=bool(a['user_id'] is not None and a['current_cycle'] and not a['completed'] and a['due_at'] and datetime.fromisoformat(a['due_at'])<datetime.now(timezone.utc) and r['status']!='withdrawn')
                if user['role'] in {'reviewer','moderator'} and not svc._visible_results(db,r,user): a['reason']='[Hidden during independent review]'
                result['assignments'].append(a)
            for c in db.execute('SELECT * FROM workflow_conflicts WHERE response_id=? ORDER BY id',(r['id'],)):
                c=dict(c)
                if user['role'] not in {'owner','operator','auditor'} and c['user_id']!=user['id']: continue
                result['conflicts'].append(c)
        for issue in db.execute('SELECT * FROM workflow_issues WHERE course_id=? ORDER BY id DESC',(cid,)):
            issue=dict(issue)
            impact=[dict(r) for r in db.execute('SELECT i.response_id,i.source_cycle,i.source_status,i.appeal_id,r.cycle,r.status FROM workflow_issue_impacts i JOIN responses r ON r.id=i.response_id WHERE i.issue_id=? ORDER BY i.response_id',(issue['id'],))]
            inspected=bool(db.execute('SELECT 1 FROM workflow_issue_inspections WHERE issue_id=? AND user_id=?',(issue['id'],user['id'])).fetchone())
            # Free-text issue material may contain marks/candidate names: never show it to blind faculty.
            if user['role'] in {'reviewer','moderator'} and not inspected and issue['opened_by']!=user['id']:
                for key in ('title','reason','resolution_reason'): issue[key]='[Hidden during independent review]'
            issue['impact']=impact
            issue['inspected_by_me']=inspected
            issue['can_inspect']=bool(user['role']=='moderator' and issue['status']=='open' and issue['opened_by']!=user['id'] and not any(_participated(db,r['response_id'],user['id']) for r in impact))
            issue['can_resolve']=issue['can_inspect'] and inspected
            result['issues'].append(issue)
    return {'workflow':result}


def report(svc,db,user,data):
    kind=data.get('kind')
    if not isinstance(kind,str) or kind not in REPORT_ROLES: raise AppError('Unknown workflow report')
    svc._role(user,*REPORT_ROLES[kind]);cid=svc._course(db,user,data['course_id']) if data.get('course_id') not in (None,'') else None
    info=state(svc,db,user)['workflow'];key=kind.removeprefix('workflow_');items=[r for r in info[key] if cid is None or r['course_id']==cid]
    if key=='assignments': columns=['id','course_id','response_id','cycle','slot','user_id','username','due_at','version','completed','overdue','current_cycle','reason','assigned_by','created_at']
    elif key=='conflicts': columns=['id','course_id','response_id','user_id','reason','created_at']
    else: columns=['id','course_id','package_id','response_id','title','reason','status','version','opened_by','created_at','resolution_reason','replacement_package_id','resolved_by','resolved_at','impact']
    rows=[{k:r[k] for k in columns} for r in items];scopes=[cid] if cid is not None else [r[0] for r in db.execute('SELECT course_id FROM course_members WHERE user_id=? ORDER BY course_id',(user['id'],))]
    for course in scopes: svc._audit(db,user['id'],'report_requested',kind,course,{'kind':kind,'row_count':sum(r['course_id']==course for r in rows)})
    return {'title':'CertiGrade '+kind.replace('_',' ').title(),'columns':columns,'rows':rows,'metadata':{'kind':kind,'course_ids':scopes,'generated_by':user['id'],'generated_at':_now(),'row_count':len(rows),'status':'Operational governance records; due dates are advisory, holds and recusals are enforced'}}
