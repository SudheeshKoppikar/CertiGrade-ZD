"""Versioned academic policies and released-only exam, course, semester and CO reports.

No institutional grading rule is assumed: an owner authors explicit policy and a
separate moderator approves it. Decimal arithmetic and stable question-ID tie
breaking make the calculations reproducible. No inferred zero marks are created.
"""
from __future__ import annotations
import csv
import io
import json
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP, ROUND_HALF_EVEN, ROUND_DOWN
from .service import AppError, _id, _json, _now, _text

ACTIONS = {'academic_plan_save', 'academic_plan_approve', 'academic_roster_set',
           'academic_roster_approve', 'academic_roster_import', 'academic_roster_approve_batch',
           'academic_question_set', 'academic_question_approve', 'academic_survey_set', 'academic_survey_approve'}
READ_ACTIONS = set()
REPORT_KINDS = ['academic_exam', 'academic_course', 'academic_semester', 'academic_co', 'academic_co_detail',
                'academic_outcomes', 'academic_survey', 'academic_cumulative']
GOVERNED_KINDS = {'outcomes', 'cumulative'}
ROLES = {'owner', 'operator', 'moderator', 'release', 'analyst', 'auditor'}
REPORT_ROLES = {kind: ROLES for kind in REPORT_KINDS}
MODES = {'half_up': ROUND_HALF_UP, 'half_even': ROUND_HALF_EVEN, 'down': ROUND_DOWN}


def D(value, name='number', low=0, high=100000):
    if isinstance(value, bool) or not isinstance(value, (int, float, Decimal)):
        raise AppError(f'{name} must be a finite number')
    try:
        number = Decimal(str(value))
        if not number.is_finite() or not Decimal(str(low)) <= number <= Decimal(str(high)):
            raise AppError(f'{name} is outside its permitted range')
        return number
    except InvalidOperation as exc:
        raise AppError(f'{name} must be finite') from exc


def _obj(value, name):
    if not isinstance(value, dict):
        raise AppError(f'{name} must be an object')
    return value


def _list(value, name, maximum=200):
    if not isinstance(value, list) or not 1 <= len(value) <= maximum:
        raise AppError(f'{name} must contain 1–{maximum} entries')
    return value


def _enum(value, choices, name):
    if not isinstance(value, str) or value not in choices:
        raise AppError(f'Invalid {name}')
    return value


def _integer(value, name, low=0, high=100):
    if isinstance(value, bool) or not isinstance(value, int) or not low <= value <= high:
        raise AppError(f'{name} must be an integer between {low} and {high}')
    return value


def _keys(obj, allowed, name):
    if set(obj) - set(allowed):
        raise AppError(f'Unknown {name} field: {sorted(set(obj)-set(allowed))[0]}')


def _round(number, policy):
    config = policy['rounding']
    return number.quantize(Decimal(1).scaleb(-config['digits']), rounding=MODES[config['mode']])


def _grade(raw, policy, force_fail=False):
    rounded = _round(raw, policy)
    compare = rounded if policy['pass_on'] == 'rounded' else raw
    passed = not force_fail and compare >= D(policy['pass_percent'])
    grade, points = policy['fail_grade'], D(policy['fail_points'])
    if passed:
        for band in policy['bands']:
            if compare >= D(band['min_percent']):
                grade, points = band['grade'], D(band['points'])
                break
    return {'percent': float(rounded), 'raw_percent': float(raw), 'passed': passed, 'grade': grade, 'points': float(points)}


def _plan(svc, db, user, pid, kind=None, approved=False):
    row = db.execute('SELECT p.*,a.approved_by,a.approved_at FROM academic_plans p LEFT JOIN academic_plan_approvals a ON a.plan_id=p.id WHERE p.id=?', (_id(pid, 'plan_id'),)).fetchone()
    if row is None:
        row = db.execute('SELECT p.*,a.approved_by,a.approved_at FROM academic_governed_plans p LEFT JOIN academic_governed_approvals a ON a.plan_id=p.id WHERE p.id=?', (pid,)).fetchone()
    if not row:
        raise AppError('Academic plan not found', 404)
    svc._course(db, user, row['course_id'])
    if kind and row['kind'] != kind:
        raise AppError(f'An academic {kind} plan is required')
    if approved and row['approved_by'] is None:
        raise AppError('Academic plan requires independent approval', 409)
    result = dict(row)
    result['config'] = json.loads(row['config'])
    result['status'] = 'approved' if row['approved_by'] else 'draft'
    return result


def _policy(svc, db, user, config):
    return _plan(svc, db, user, config['grading_policy_id'], 'grading', True)['config']


def _validate(svc, db, user, cid, kind, config):
    c = json.loads(_json(_obj(config, 'config')))
    if kind == 'grading':
        _keys(c, {'pass_percent','max_grade_points','fail_grade','fail_points','rounding','pass_on','bands','co'}, 'grading')
        p = D(c.get('pass_percent'), 'pass_percent', 0, 100)
        max_points = D(c.get('max_grade_points'), 'max_grade_points', .001, 100)
        D(c.get('fail_points'), 'fail_points', 0, max_points)
        c['fail_grade'] = _text(c, 'fail_grade', 30)
        r = _obj(c.get('rounding'), 'rounding')
        _keys(r, {'digits','mode'}, 'rounding')
        _integer(r.get('digits'), 'rounding digits', 0, 4)
        _enum(r.get('mode'), MODES, 'rounding mode')
        _enum(c.get('pass_on'), {'raw','rounded'}, 'pass_on')
        bands = _list(c.get('bands'), 'bands', 30)
        seen, last = set(), Decimal('101')
        for band in bands:
            _obj(band, 'grade band'); _keys(band, {'min_percent','grade','points'}, 'grade band')
            n = D(band.get('min_percent'), 'band min_percent', p, 100)
            if n >= last:
                raise AppError('Grade bands must have distinct descending thresholds')
            last = n
            band['grade'] = _text(band, 'grade', 30)
            if band['grade'] in seen or band['grade'] == c['fail_grade']:
                raise AppError('Grade labels must be unique and distinct from fail_grade')
            seen.add(band['grade'])
            D(band.get('points'), 'grade points', 0, max_points)
        if last != p:
            raise AppError('The lowest grade band must start exactly at pass_percent')
        if D(c['fail_points']) > D(bands[-1]['points']):
            raise AppError('Failure grade points cannot exceed the lowest passing grade points')
        if any(D(a['points']) < D(b['points']) for a,b in zip(bands, bands[1:])):
            raise AppError('Higher grades cannot have lower grade points')
        co = _obj(c.get('co'), 'co')
        _keys(co, {'student_threshold_percent','cohort_target_percent','denominator','levels'}, 'co')
        D(co.get('student_threshold_percent'), 'student_threshold_percent', 0, 100)
        D(co.get('cohort_target_percent'), 'cohort_target_percent', 0, 100)
        _enum(co.get('denominator'), {'present','enrolled'}, 'CO denominator')
        last = Decimal('101')
        for level in _list(co.get('levels'), 'CO levels', 20):
            _obj(level, 'CO level'); _keys(level, {'min_percent','level'}, 'CO level')
            threshold = D(level.get('min_percent'), 'CO level threshold', 0, 100)
            if threshold >= last:
                raise AppError('CO levels must have distinct descending thresholds')
            last = threshold
            _integer(level.get('level'), 'CO level', 0, 100)
        if last != 0:
            raise AppError('The lowest CO level must start at zero')
        return c
    policy = _plan(svc, db, user, c.get('grading_policy_id'), 'grading', True)
    if policy['course_id'] != cid:
        raise AppError('The grading policy must belong to the plan course')
    c['grading_policy_id'] = policy['id']
    if kind == 'exam':
        _keys(c, {'grading_policy_id','groups'}, 'exam')
        groups = _list(c.get('groups'), 'groups', 30)
        gids, qids, pids = set(), set(), set()
        total = Decimal(0)
        for group in groups:
            _obj(group,'group'); _keys(group, {'id','label','rule','take','weight','questions'}, 'group')
            gid = _text(group, 'id', 50)
            if gid in gids: raise AppError('Duplicate group id')
            gids.add(gid); group['id'] = gid; group['label'] = _text(group, 'label', 100)
            total += D(group.get('weight'), 'group weight', .000001, 100)
            rule = _enum(group.get('rule'), {'all','best'}, 'group rule')
            questions = _list(group.get('questions'), 'questions', 200)
            take = _integer(group.get('take'), 'take', 1, len(questions))
            if rule == 'all' and take != len(questions):
                raise AppError('An all group must take every question')
            for q in questions:
                _obj(q, 'question'); _keys(q, {'id','package_id','co_weights'}, 'question')
                qid = _text(q, 'id', 50)
                if qid in qids: raise AppError('Question ids must be unique across groups')
                qids.add(qid); q['id'] = qid
                package = svc._package(db, user, q.get('package_id'))
                if package['course_id'] != cid or package['status'] != 'approved':
                    raise AppError('Exam questions require approved packages in the same course')
                if package['id'] in pids: raise AppError('One package cannot represent two exam questions')
                pids.add(package['id']); q['package_id'] = package['id']
                weights = _obj(q.get('co_weights'), 'co_weights')
                if not 1 <= len(weights) <= 20: raise AppError('Map each question to 1–20 COs')
                if any(not isinstance(k,str) or not k.strip() or len(k)>50 or k!=k.strip() for k in weights):
                    raise AppError('CO identifiers must be nonempty trimmed text')
                if sum((D(v,'CO weight',.000001,1) for v in weights.values()), Decimal(0)) != 1:
                    raise AppError('Each question CO weights must sum exactly to 1')
        if total != 100: raise AppError('Exam group weights must sum exactly to 100')
    elif kind == 'course':
        _keys(c, {'grading_policy_id','credits','exempt_components','components'}, 'course')
        D(c.get('credits'), 'credits', .001, 100)
        _enum(c.get('exempt_components'), {'exclude_and_renormalize','incomplete'}, 'exempt_components')
        ids, refs, assessed_packages, total = set(),set(),set(),Decimal(0)
        for comp in _list(c.get('components'), 'components', 30):
            _obj(comp,'component'); _keys(comp, {'id','exam_plan_id','weight','required_pass_percent'}, 'component')
            comp['id'] = _text(comp, 'id', 50)
            if comp['id'] in ids: raise AppError('Duplicate component id')
            ids.add(comp['id'])
            ref = _plan(svc,db,user,comp.get('exam_plan_id'),'exam',True)
            if ref['course_id'] != cid: raise AppError('A course component must belong to the same course')
            if ref['id'] in refs: raise AppError('Duplicate exam component')
            refs.add(ref['id']);comp['exam_plan_id'] = ref['id']
            packages = {q['package_id'] for group in ref['config']['groups'] for q in group['questions']}
            if packages & assessed_packages:
                raise AppError('Course components cannot reuse a question package; create a distinct package version for each assessment attempt')
            assessed_packages.update(packages)
            total += D(comp.get('weight'), 'component weight', .000001,100)
            if comp.get('required_pass_percent') is not None:
                D(comp['required_pass_percent'], 'required_pass_percent',0,100)
            comp.setdefault('required_pass_percent',None)
        if total != 100: raise AppError('Course component weights must sum exactly to 100')
    elif kind == 'semester':
        _keys(c, {'grading_policy_id','courses'}, 'semester')
        ids = set(); course_ids = set()
        for item in _list(c.get('courses'), 'semester courses', 50):
            _obj(item,'semester course');_keys(item,{'course_plan_id'},'semester course')
            ref = _plan(svc,db,user,item.get('course_plan_id'),'course',True)
            if ref['id'] in ids or ref['course_id'] in course_ids: raise AppError('A semester must include each course only once')
            ids.add(ref['id']);course_ids.add(ref['course_id']);item['course_plan_id'] = ref['id']
            cp = _policy(svc,db,user,ref['config'])
            if D(cp['max_grade_points']) != D(policy['config']['max_grade_points']):
                raise AppError('Semester courses must use the same grade-point scale')
    elif kind == 'outcomes':
        _keys(c, {'grading_policy_id','direct_weight','indirect_weight','survey_denominator','survey_min_responses','outcomes'}, 'outcomes')
        if D(c.get('direct_weight'),'direct_weight',.000001,100)+D(c.get('indirect_weight'),'indirect_weight',0,100)!=100:
            raise AppError('Direct and indirect weights must sum exactly to 100')
        _enum(c.get('survey_denominator'), {'respondents','population'}, 'survey denominator')
        _integer(c.get('survey_min_responses'),'survey_min_responses',1,1000000)
        ids=set()
        for outcome in _list(c.get('outcomes'),'outcomes',100):
            _obj(outcome,'outcome');_keys(outcome,{'id','kind','label','target_percent','sources'},'outcome')
            outcome['id']=_text(outcome,'id',50);outcome['label']=_text(outcome,'label',200)
            if outcome['id'] in ids: raise AppError('Duplicate outcome id')
            ids.add(outcome['id']);_enum(outcome.get('kind'),{'PO','PSO'},'outcome kind')
            D(outcome.get('target_percent'),'target_percent',0,100)
            refs=set();source_packages={}
            for source in _list(outcome.get('sources'),'outcome sources',200):
                _obj(source,'source');_keys(source,{'exam_plan_id','co','weight'},'outcome source')
                exam=_plan(svc,db,user,source.get('exam_plan_id'),'exam',True)
                source['exam_plan_id']=exam['id'];source['co']=_text(source,'co',50)
                key=(exam['id'],source['co'])
                if key in refs: raise AppError('An exam CO may be mapped only once to an outcome')
                refs.add(key)
                if source['co'] not in {co for group in exam['config']['groups'] for q in group['questions'] for co in q['co_weights']}:
                    raise AppError('Outcome source CO is not mapped in its exam')
                packages={q['package_id'] for group in exam['config']['groups'] for q in group['questions']}
                if any(other_id!=exam['id'] and packages & other_packages for other_id,other_packages in source_packages.items()):
                    raise AppError('Distinct outcome source exams cannot reuse assessment packages')
                source_packages[exam['id']]=packages
                D(source.get('weight'),'outcome mapping weight',.000001,1000)
    elif kind == 'cumulative':
        _keys(c, {'grading_policy_id','repeat_policy','semesters','course_keys'}, 'cumulative')
        _enum(c.get('repeat_policy'),{'latest','highest','all_attempts'},'repeat policy')
        semester_ids=set();orders=set();courses={}
        for entry in _list(c.get('semesters'),'cumulative semesters',100):
            _obj(entry,'semester reference');_keys(entry,{'semester_plan_id','order'},'semester reference')
            semester=_plan(svc,db,user,entry.get('semester_plan_id'),'semester',True)
            order=_integer(entry.get('order'),'semester order',1,100000)
            if semester['id'] in semester_ids or order in orders: raise AppError('Semester references and orders must be unique')
            semester_ids.add(semester['id']);orders.add(order);entry['semester_plan_id']=semester['id']
            for item in semester['config']['courses']:
                cp=_plan(svc,db,user,item['course_plan_id'],'course',True)
                if cp['id'] in courses: raise AppError('The same course plan cannot count in two semesters; create distinct assessment attempts')
                courses[cp['id']]=cp
                if D(_policy(svc,db,user,cp['config'])['max_grade_points'])!=D(policy['config']['max_grade_points']):
                    raise AppError('Cumulative courses must use the same grade-point scale')
        keys={};identity={};credits={};assessments=set()
        for entry in _list(c.get('course_keys'),'course equivalence keys',1000):
            _obj(entry,'course key');_keys(entry,{'course_plan_id','course_key'},'course key')
            pid=_id(entry.get('course_plan_id'),'course_plan_id');key=_text(entry,'course_key',100)
            if pid not in courses or pid in keys: raise AppError('Map every cumulative course plan exactly once')
            cp=courses[pid];keys[pid]=key;entry['course_key']=key;entry['course_plan_id']=pid
            if cp['course_id'] in identity and identity[cp['course_id']]!=key:
                raise AppError('Attempts of one underlying course must share one equivalence key')
            identity[cp['course_id']]=key
            if key in credits and credits[key]!=D(cp['config']['credits']):
                raise AppError('Equivalent course attempts must use identical credits')
            credits[key]=D(cp['config']['credits'])
            packages=set()
            for comp in cp['config']['components']:
                exam=_plan(svc,db,user,comp['exam_plan_id'],'exam',True)
                packages.update(q['package_id'] for group in exam['config']['groups'] for q in group['questions'])
            if packages & assessments: raise AppError('Cumulative attempts cannot reuse assessment packages')
            assessments.update(packages)
        if set(keys)!=set(courses): raise AppError('Map every cumulative course plan exactly once')
    return c


def _latest(db, table, pid, candidate, qid=None):
    sql = f'SELECT * FROM {table} WHERE plan_id=? AND candidate_code=?'
    args = [pid,candidate]
    if qid is not None: sql += ' AND question_id=?';args.append(qid)
    return db.execute(sql+' ORDER BY revision DESC LIMIT 1',args).fetchone()


def _set_entry(svc,db,user,data,question=False):
    svc._role(user,'operator')
    plan = _plan(svc,db,user,data.get('plan_id'),'exam',True)
    svc._course(db,user,plan['course_id'],True)
    candidate = _text(data,'candidate_code',100)
    reason = _text(data,'reason',2000)
    table = 'academic_questions' if question else 'academic_roster'
    qid = _text(data,'question_id',50) if question else None
    if question:
        if qid not in {q['id'] for g in plan['config']['groups'] for q in g['questions']}:
            raise AppError('Unknown question id')
        if not _latest(db,'academic_roster',plan['id'],candidate):
            raise AppError('Candidate must first be added to the exam roster')
    status = _enum(data.get('status'), {'not_attempted','clear'} if question else {'present','absent','exempt'},'status')
    old = _latest(db,table,plan['id'],candidate,qid)
    expected = _integer(data.get('revision',0),'revision',0,1000000)
    if expected != (old['revision'] if old else 0):
        raise AppError('Stale academic record; refresh before making a correction',409)
    revision = expected+1
    columns = 'plan_id,candidate_code,status,reason,revision,author_id,created_at'
    values = [plan['id'],candidate,status,reason,revision,user['id'],_now()]
    if question: columns += ',question_id';values.append(qid)
    eid = db.execute(f'INSERT INTO {table}({columns}) VALUES({",".join("?" for _ in values)})',values).lastrowid
    svc._audit(db,user['id'],'academic_question_set' if question else 'academic_roster_set',eid,plan['course_id'],{'plan_id':plan['id'],'candidate_code':candidate,'revision':revision,'status':status,'question_id':qid})
    return {'id':eid,'revision':revision}


def _approve_entry(svc,db,user,data,question=False):
    svc._role(user,'moderator')
    table = 'academic_questions' if question else 'academic_roster'
    key = 'entry_id' if question else 'roster_id'
    eid = _id(data.get(key),key)
    entry = db.execute(f'SELECT * FROM {table} WHERE id=?',(eid,)).fetchone()
    if not entry: raise AppError('Academic record not found',404)
    plan = _plan(svc,db,user,entry['plan_id'],'exam',True)
    svc._course(db,user,plan['course_id'],True)
    latest = _latest(db,table,entry['plan_id'],entry['candidate_code'],entry['question_id'] if question else None)
    if latest['id'] != eid or _id(data.get('revision'),'revision') != entry['revision']:
        raise AppError('Stale academic record; approve the newest revision',409)
    if entry['author_id'] == user['id']: raise AppError('An independent moderator must approve this record',403)
    approvals = 'academic_question_approvals' if question else 'academic_roster_approvals'
    if db.execute(f'SELECT 1 FROM {approvals} WHERE {key}=?',(eid,)).fetchone():
        raise AppError('This academic record is already approved',409)
    db.execute(f'INSERT INTO {approvals}({key},approved_by,approved_at) VALUES(?,?,?)',(eid,user['id'],_now()))
    svc._audit(db,user['id'],'academic_question_approve' if question else 'academic_roster_approve',eid,plan['course_id'],{'revision':entry['revision']})
    return {'id':eid,'revision':entry['revision'],'approved':True}


def action(svc,db,user,name,data):
    if name == 'academic_plan_save':
        svc._role(user,'owner')
        cid = svc._course(db,user,data.get('course_id'),True)
        kind = _enum(data.get('kind'), {'grading','exam','course','semester'} | GOVERNED_KINDS,'plan kind')
        config = _validate(svc,db,user,cid,kind,data.get('config'))
        # Service dispatch holds BEGIN IMMEDIATE: allocation covers both tables atomically.
        pid=db.execute('SELECT COALESCE(MAX(id),0)+1 FROM (SELECT id FROM academic_plans UNION ALL SELECT id FROM academic_governed_plans)').fetchone()[0]
        table='academic_governed_plans' if kind in GOVERNED_KINDS else 'academic_plans'
        db.execute(f'INSERT INTO {table}(id,course_id,kind,title,version_label,config,author_id,created_at) VALUES(?,?,?,?,?,?,?,?)',
                         (pid,cid,kind,_text(data,'title',200),_text(data,'version_label',50),_json(config),user['id'],_now()))
        svc._audit(db,user['id'],name,pid,cid,{'kind':kind,'config':config})
        return {'id':pid,'revision':1}
    if name == 'academic_plan_approve':
        svc._role(user,'moderator')
        p = _plan(svc,db,user,data.get('plan_id'))
        svc._course(db,user,p['course_id'],True)
        if _id(data.get('revision'),'revision') != p['revision']: raise AppError('Stale plan revision',409)
        if p['author_id'] == user['id']: raise AppError('An independent moderator must approve the plan',403)
        if p['approved_by']: raise AppError('Plan is already approved',409)
        _validate(svc,db,user,p['course_id'],p['kind'],p['config'])
        table='academic_governed_approvals' if p['kind'] in GOVERNED_KINDS else 'academic_plan_approvals'
        db.execute(f'INSERT INTO {table}(plan_id,approved_by,approved_at) VALUES(?,?,?)',(p['id'],user['id'],_now()))
        svc._audit(db,user['id'],name,p['id'],p['course_id'],{'revision':p['revision']})
        return {'id':p['id'],'approved':True,'revision':p['revision']}
    if name=='academic_survey_set':
        svc._role(user,'operator')
        p=_plan(svc,db,user,data.get('plan_id'),'outcomes',True);svc._course(db,user,p['course_id'],True)
        outcome=_text(data,'outcome_id',50)
        if outcome not in {o['id'] for o in p['config']['outcomes']}: raise AppError('Unknown outcome id')
        population=_integer(data.get('population_count'),'population_count',0,1000000)
        respondents=_integer(data.get('respondent_count'),'respondent_count',0,population)
        attained=_integer(data.get('attained_count'),'attained_count',0,respondents)
        expected=_integer(data.get('revision',0),'revision',0,1000000)
        old=db.execute('SELECT * FROM academic_surveys WHERE plan_id=? AND outcome_id=? ORDER BY revision DESC LIMIT 1',(p['id'],outcome)).fetchone()
        if expected!=(old['revision'] if old else 0): raise AppError('Stale survey revision; refresh before correction',409)
        sid=db.execute('INSERT INTO academic_surveys(plan_id,outcome_id,population_count,respondent_count,attained_count,reason,evidence_reference,revision,author_id,created_at) VALUES(?,?,?,?,?,?,?,?,?,?)',
                       (p['id'],outcome,population,respondents,attained,_text(data,'reason',2000),_text(data,'evidence_reference',1000),expected+1,user['id'],_now())).lastrowid
        svc._audit(db,user['id'],name,sid,p['course_id'],{'plan_id':p['id'],'outcome_id':outcome,'revision':expected+1})
        return {'id':sid,'revision':expected+1}
    if name=='academic_survey_approve':
        svc._role(user,'moderator')
        row=db.execute('SELECT * FROM academic_surveys WHERE id=?',(_id(data.get('survey_id'),'survey_id'),)).fetchone()
        if row is None: raise AppError('Survey aggregate not found',404)
        p=_plan(svc,db,user,row['plan_id'],'outcomes',True);svc._course(db,user,p['course_id'],True)
        if row['author_id']==user['id']: raise AppError('Independent survey approval is required',403)
        latest=db.execute('SELECT MAX(revision) FROM academic_surveys WHERE plan_id=? AND outcome_id=?',(p['id'],row['outcome_id'])).fetchone()[0]
        if latest!=row['revision'] or _id(data.get('revision'),'revision')!=row['revision']: raise AppError('Approve the latest survey revision',409)
        if db.execute('SELECT 1 FROM academic_survey_approvals WHERE survey_id=?',(row['id'],)).fetchone(): raise AppError('Survey is already approved',409)
        db.execute('INSERT INTO academic_survey_approvals VALUES(?,?,?)',(row['id'],user['id'],_now()))
        svc._audit(db,user['id'],name,row['id'],p['course_id'],{'revision':row['revision']})
        return {'id':row['id'],'revision':row['revision'],'approved':True}
    if name in {'academic_roster_set','academic_question_set'}:
        return _set_entry(svc,db,user,data,name == 'academic_question_set')
    if name in {'academic_roster_approve','academic_question_approve'}:
        return _approve_entry(svc,db,user,data,name == 'academic_question_approve')
    if name == 'academic_roster_import':
        svc._role(user,'operator')
        import_plan = _plan(svc,db,user,data.get('plan_id'),'exam',True)
        svc._course(db,user,import_plan['course_id'],True)
        text = _text(data,'csv',500000)
        reader = csv.DictReader(io.StringIO(text))
        if reader.fieldnames != ['candidate_code','status','reason']:
            raise AppError('CSV columns must be candidate_code,status,reason')
        rows, seen = [],set()
        for row in reader:
            if len(rows) >= 1000 or None in row or any(v is None for v in row.values()):
                raise AppError('CSV must contain at most 1000 complete rows')
            candidate = _text(row,'candidate_code',100)
            if candidate in seen: raise AppError('Duplicate candidate in CSV')
            seen.add(candidate)
            if _latest(db,'academic_roster',_id(data.get('plan_id')),candidate):
                raise AppError('CSV import only adds new candidates; use individual correction for existing rows',409)
            rows.append(row)
        if not rows: raise AppError('CSV has no candidate rows')
        return {'rows':[_set_entry(svc,db,user,{**r,'plan_id':data.get('plan_id'),'revision':0}) for r in rows]}
    if name == 'academic_roster_approve_batch':
        svc._role(user,'moderator')
        ids = [_id(x,'roster_id') for x in _list(data.get('roster_ids'),'roster_ids',1000)]
        if len(ids)!=len(set(ids)): raise AppError('Duplicate roster id')
        output=[]
        for eid in ids:
            row=db.execute('SELECT revision FROM academic_roster WHERE id=?',(eid,)).fetchone()
            if not row: raise AppError('Roster row not found',404)
            output.append(_approve_entry(svc,db,user,{'roster_id':eid,'revision':row['revision']}))
        return {'rows':output}
    raise AppError('Unknown academic action',404)


def state(svc,db,user):
    result={'plans':[],'roster':[],'questions':[],'surveys':[]}
    if user['role'] not in ROLES: return {'academic':result}
    for row in db.execute('SELECT p.*,a.approved_by,a.approved_at FROM academic_plans p JOIN course_members m ON m.course_id=p.course_id LEFT JOIN academic_plan_approvals a ON a.plan_id=p.id WHERE m.user_id=? ORDER BY p.id DESC',(user['id'],)):
        p=dict(row);p['config']=json.loads(p['config']);p['status']='approved' if p['approved_by'] else 'draft';result['plans'].append(p)
    for row in db.execute('SELECT p.*,a.approved_by,a.approved_at FROM academic_governed_plans p JOIN course_members m ON m.course_id=p.course_id LEFT JOIN academic_governed_approvals a ON a.plan_id=p.id WHERE m.user_id=? ORDER BY p.id DESC',(user['id'],)):
        p=dict(row);p['config']=json.loads(p['config']);p['status']='approved' if p['approved_by'] else 'draft';result['plans'].append(p)
    result['plans'].sort(key=lambda p:p['id'],reverse=True)
    pids=[p['id'] for p in result['plans']]
    if pids:
        placeholders=','.join('?' for _ in pids)
        for table,key,out in [('academic_roster','roster_id','roster'),('academic_questions','entry_id','questions')]:
            approvals='academic_roster_approvals' if key=='roster_id' else 'academic_question_approvals'
            extra=' AND newer.question_id=t.question_id' if out=='questions' else ''
            result[out]=[dict(r) for r in db.execute(f'SELECT t.*,a.approved_by,a.approved_at FROM {table} t LEFT JOIN {approvals} a ON a.{key}=t.id WHERE t.plan_id IN({placeholders}) AND NOT EXISTS(SELECT 1 FROM {table} newer WHERE newer.plan_id=t.plan_id AND newer.candidate_code=t.candidate_code{extra} AND newer.revision>t.revision) ORDER BY t.plan_id,t.candidate_code,t.id',pids)]
        result['surveys']=[dict(r) for r in db.execute(f'SELECT s.*,a.approved_by,a.approved_at FROM academic_surveys s LEFT JOIN academic_survey_approvals a ON a.survey_id=s.id WHERE s.plan_id IN({placeholders}) AND NOT EXISTS(SELECT 1 FROM academic_surveys n WHERE n.plan_id=s.plan_id AND n.outcome_id=s.outcome_id AND n.revision>s.revision) ORDER BY s.plan_id,s.outcome_id',pids)]
    return {'academic':result}


def _roster(db,pid):
    return {r['candidate_code']:dict(r) for r in db.execute('SELECT r.*,a.approved_by FROM academic_roster r LEFT JOIN academic_roster_approvals a ON a.roster_id=r.id WHERE r.plan_id=? AND NOT EXISTS(SELECT 1 FROM academic_roster n WHERE n.plan_id=r.plan_id AND n.candidate_code=r.candidate_code AND n.revision>r.revision)',(pid,))}


def _blank(candidate,status,reason=''):
    return {'candidate_code':candidate,'status':status,'raw_percent':None,'percent':None,'passed':None,'grade':None,'points':None,'reason':reason,'co':{},'details':[]}


def _exam(svc,db,user,plan):
    config=plan['config'];policy=_policy(svc,db,user,config);output={}
    packages={}
    for group in config['groups']:
        for q in group['questions']:
            p=svc._package(db,user,q['package_id'])
            packages[q['package_id']]=json.loads(p['data'])
    for candidate,attendance in _roster(db,plan['id']).items():
        if attendance['approved_by'] is None:
            output[candidate]=_blank(candidate,'withheld','Roster revision awaits approval');continue
        if attendance['status']=='exempt':
            output[candidate]=_blank(candidate,'exempt','Approved exemption');continue
        absent=attendance['status']=='absent'
        raw=Decimal(0);co={};details=[];pending=[]
        for group in config['groups']:
            group_rows=[]
            for q in group['questions']:
                maximum=D(packages[q['package_id']]['max_mark'])
                response=db.execute("SELECT id,status,final_mark FROM responses WHERE package_id=? AND candidate_code=? AND status!='withdrawn'",(q['package_id'],candidate)).fetchone()
                declaration=_latest(db,'academic_questions',plan['id'],candidate,q['id'])
                approved=bool(declaration and db.execute('SELECT 1 FROM academic_question_approvals WHERE entry_id=?',(declaration['id'],)).fetchone())
                if absent:
                    mark=Decimal(0);source='absent'
                    if declaration and not approved: pending.append(q['id']+': question declaration awaits approval')
                    if response is not None:
                        pending.append(q['id']+': attendance conflicts with active response')
                elif declaration and not approved:
                    pending.append(q['id']+': question declaration awaits approval');mark=None;source='pending'
                elif declaration and declaration['status']=='not_attempted':
                    if response:
                        pending.append(q['id']+': not-attempted declaration conflicts with active response');mark=None;source='conflict'
                    else: mark=Decimal(0);source='not_attempted'
                elif response and response['status']=='released':
                    mark=D(response['final_mark'],'released mark',0,maximum);source='released'
                else:
                    pending.append(q['id']+': '+(response['status'] if response else 'missing submission'));mark=None;source='pending'
                group_rows.append({'q':q,'max':maximum,'mark':mark,'source':source,'response_id':response['id'] if response else None})
            if any(r['mark'] is None for r in group_rows): continue
            selected=sorted(group_rows,key=lambda r:(-(r['mark']/r['max']),r['q']['id']))[:group['take']] if group['rule']=='best' else group_rows
            maximum=sum((r['max'] for r in selected),Decimal(0));weight=D(group['weight'])
            raw+=sum((r['mark'] for r in selected),Decimal(0))/maximum*weight
            # An absent candidate had the opportunity to attempt every mapped CO.
            # Use all questions for absent CO exposure so best-of ties cannot drop a CO.
            exposure=group_rows if absent else selected
            exposure_max=sum((r['max'] for r in exposure),Decimal(0))
            for r in group_rows:
                details.append({'question_id':r['q']['id'],'package_id':r['q']['package_id'],'response_id':r['response_id'],'mark':float(r['mark']),'max_mark':float(r['max']),'selected':r in selected,'source':r['source']})
            for r in exposure:
                for code,fraction in r['q']['co_weights'].items():
                    slot=co.setdefault(code,{'earned':Decimal(0),'possible':Decimal(0)})
                    slot['earned']+=r['mark']/exposure_max*weight*D(fraction)
                    slot['possible']+=r['max']/exposure_max*weight*D(fraction)
        if pending:
            output[candidate]=_blank(candidate,'withheld','; '.join(pending));continue
        output[candidate]={'candidate_code':candidate,'status':'absent' if absent else 'complete',**_grade(raw,policy,absent),'_raw':raw,'reason':'','co':co,'details':details}
    return output


def _course_result(svc,db,user,plan):
    config=plan['config'];policy=_policy(svc,db,user,config)
    exams=[(comp,_exam(svc,db,user,_plan(svc,db,user,comp['exam_plan_id'],'exam',True))) for comp in config['components']]
    candidates=sorted(set().union(*(set(rows) for _,rows in exams)));output={}
    for candidate in candidates:
        parts=[];pending=[];force_fail=False;exempt=0;all_absent=True
        for comp,rows in exams:
            row=rows.get(candidate)
            if not row or row['status']=='withheld': pending.append(comp['id']+': '+(row['reason'] if row else 'missing roster'));continue
            if row['status']=='exempt':
                exempt+=1
                if config['exempt_components']=='incomplete':pending.append(comp['id']+': exempt component requires policy resolution')
                continue
            weight=D(comp['weight']);parts.append((row['_raw'],weight))
            all_absent = all_absent and row['status']=='absent'
            compare=_round(row['_raw'],policy) if policy['pass_on']=='rounded' else row['_raw']
            if comp['required_pass_percent'] is not None and compare<D(comp['required_pass_percent']):force_fail=True
            if row['status']=='absent' and comp['required_pass_percent'] is not None:force_fail=True
        if pending:output[candidate]=_blank(candidate,'withheld','; '.join(pending))
        elif not parts:output[candidate]=_blank(candidate,'exempt','All course components exempt')
        else:
            raw=sum((v*w for v,w in parts),Decimal(0))/sum((w for _,w in parts),Decimal(0))
            output[candidate]={'candidate_code':candidate,'status':'complete',**_grade(raw,policy,force_fail or all_absent),'_raw':raw,'reason':'Required component failed' if force_fail else '', 'co':{},'details':[]}
    return output


def _semester(svc,db,user,plan):
    policy=_policy(svc,db,user,plan['config']);courses=[]
    for ref in plan['config']['courses']:
        p=_plan(svc,db,user,ref['course_plan_id'],'course',True)
        courses.append((p,_course_result(svc,db,user,p)))
    output={}
    for candidate in sorted(set().union(*(set(rows) for _,rows in courses))):
        points=Decimal(0);credits=Decimal(0);earned=Decimal(0);pending=[];failed=[]
        for p,rows in courses:
            row=rows.get(candidate)
            if not row or row['status']=='withheld':pending.append(p['title']+': '+(row['reason'] if row else 'missing course roster'));continue
            if row['status']=='exempt':continue
            credit=D(p['config']['credits']);credits+=credit;points+=credit*D(row['points'])
            if row['passed']:earned+=credit
            else:failed.append(str(p['id']))
        status='withheld' if pending else ('complete' if credits else 'exempt')
        output[candidate]={'candidate_code':candidate,'status':status,'sgpa':None if status!='complete' else float(_round(points/credits,policy)), 'registered_credits':float(credits) if not pending else None,'earned_credits':float(earned) if not pending else None,'passed':not failed if status=='complete' else None,'failed_course_ids':','.join(failed) if status=='complete' else '', 'reason':'; '.join(pending)}
    return output


def _survey_rows(db,plan):
    latest={r['outcome_id']:dict(r) for r in db.execute('SELECT s.*,a.approved_by,a.approved_at FROM academic_surveys s LEFT JOIN academic_survey_approvals a ON a.survey_id=s.id WHERE s.plan_id=? AND NOT EXISTS(SELECT 1 FROM academic_surveys n WHERE n.plan_id=s.plan_id AND n.outcome_id=s.outcome_id AND n.revision>s.revision)',(plan['id'],))}
    rows=[]
    for outcome in plan['config']['outcomes']:
        row=latest.get(outcome['id']);required=D(plan['config']['indirect_weight'])>0
        reason='';value=None;denominator=None
        if not required: status='not_required'
        elif row is None: status='withheld';reason='Survey aggregate is missing'
        elif row['approved_by'] is None: status='withheld';reason='Latest survey revision awaits independent approval'
        elif row['respondent_count']<plan['config']['survey_min_responses']: status='withheld';reason='Survey response count is below the configured minimum'
        else:
            denominator=row['respondent_count'] if plan['config']['survey_denominator']=='respondents' else row['population_count']
            if not denominator: status='withheld';reason='Survey denominator is zero'
            else: status='complete';value=Decimal(row['attained_count'])/Decimal(denominator)*100
        rows.append({'outcome_id':outcome['id'],'outcome_kind':outcome['kind'],'status':status,'revision':row['revision'] if row else None,
                     'population_count':row['population_count'] if row else None,'respondent_count':row['respondent_count'] if row else None,
                     'attained_count':row['attained_count'] if row else None,'denominator_policy':plan['config']['survey_denominator'],
                     'denominator':denominator,'indirect_percent':float(value) if value is not None else None,'_value':value,
                     'evidence_reference':row['evidence_reference'] if row else '', 'approved_by':row['approved_by'] if row else None,'reason':reason})
    return rows


def _outcomes(svc,db,user,plan):
    config=plan['config'];policy=_policy(svc,db,user,config);cache={};surveys={r['outcome_id']:r for r in _survey_rows(db,plan)};output=[]
    for outcome in config['outcomes']:
        numerator=Decimal(0);denominator=Decimal(0);reasons=[];sources=[]
        for source in outcome['sources']:
            pid=source['exam_plan_id']
            if pid not in cache:
                exam=_plan(svc,db,user,pid,'exam',True);cache[pid]=(_exam(svc,db,user,exam),_policy(svc,db,user,exam['config'])['co'])
            results,co_policy=cache[pid];eligible=attained=pending=0
            for row in results.values():
                if row['status']=='withheld':pending+=1;continue
                slot=row['co'].get(source['co'])
                if row['status']=='exempt' or (row['status']=='absent' and co_policy['denominator']=='present') or not slot or slot['possible']<=0:continue
                eligible+=1
                if row['status']!='absent' and slot['earned']/slot['possible']*100>=D(co_policy['student_threshold_percent']):attained+=1
            value=Decimal(attained)/Decimal(eligible)*100 if eligible and not pending else None
            tag=f"Exam {pid}/{source['co']}"
            if pending:reasons.append(tag+': pending or appealed marks/roster')
            elif not eligible:reasons.append(tag+': no eligible candidates')
            else:numerator+=value*D(source['weight']);denominator+=D(source['weight'])
            sources.append({'exam_plan_id':pid,'co':source['co'],'weight':source['weight'],'eligible':eligible,'attained':attained,'pending':pending,'co_percent':float(value) if value is not None else None,'denominator':co_policy['denominator']})
        direct=numerator/denominator if denominator and not reasons else None
        survey=surveys[outcome['id']];indirect=survey['_value']
        if D(config['indirect_weight']) and survey['status']!='complete': reasons.append(survey['reason'])
        combined=(direct*D(config['direct_weight'])+(indirect or Decimal(0))*D(config['indirect_weight']))/100 if direct is not None and not reasons else None
        output.append({'outcome_id':outcome['id'],'outcome_kind':outcome['kind'],'label':outcome['label'],'status':'complete' if combined is not None else 'withheld',
                       'direct_percent':float(_round(direct,policy)) if direct is not None else None,'direct_weight':config['direct_weight'],
                       'indirect_percent':float(_round(indirect,policy)) if indirect is not None else None,'indirect_weight':config['indirect_weight'],
                       'combined_percent':float(_round(combined,policy)) if combined is not None else None,'target_percent':outcome['target_percent'],
                       'target_met':combined>=D(outcome['target_percent']) if combined is not None else None,
                       'source_details':_json(sources),'survey_revision':survey['revision'],'reason':'; '.join(reasons)})
    return output


def _cumulative(svc,db,user,plan):
    config=plan['config'];policy=_policy(svc,db,user,config);keys={r['course_plan_id']:r['course_key'] for r in config['course_keys']};groups={}
    for semester_ref in sorted(config['semesters'],key=lambda x:x['order']):
        semester=_plan(svc,db,user,semester_ref['semester_plan_id'],'semester',True)
        for ref in semester['config']['courses']:
            course=_plan(svc,db,user,ref['course_plan_id'],'course',True)
            groups.setdefault(keys[course['id']],[]).append((semester_ref['order'],course,_course_result(svc,db,user,course)))
    candidates=sorted(set().union(*(set(rows) for attempts in groups.values() for _,_,rows in attempts)));output=[]
    for candidate in candidates:
        included=[];excluded=[];reasons=[];attempted=Decimal(0);earned=Decimal(0);failed=[]
        for key,attempts in sorted(groups.items()):
            available=[(order,p,rows[candidate]) for order,p,rows in attempts if candidate in rows]
            if not available:reasons.append(key+': missing course roster');continue
            if any(row['status']=='withheld' for _,_,row in available):
                reasons.extend(key+': '+row['reason'] for _,_,row in available if row['status']=='withheld');continue
            complete=[item for item in available if item[2]['status']!='exempt']
            if not complete: continue
            attempted+=sum((D(p['config']['credits']) for _,p,_ in complete),Decimal(0))
            if config['repeat_policy']=='latest': selected=[max(complete,key=lambda x:x[0])]
            elif config['repeat_policy']=='highest': selected=[max(complete,key=lambda x:(D(x[2]['points']),bool(x[2]['passed']),x[2]['_raw'],x[0]))]
            else:selected=complete
            included.extend(selected);excluded.extend(p['id'] for _,p,_ in complete if p['id'] not in {i[1]['id'] for i in selected})
            # A repeated course earns its curriculum credits only once, including all-attempts policy.
            if any(row['passed'] for _,_,row in selected):earned+=D(selected[0][1]['config']['credits'])
            else:failed.append(key)
        credits=sum((D(p['config']['credits']) for _,p,_ in included),Decimal(0))
        points=sum((D(p['config']['credits'])*D(row['points']) for _,p,row in included),Decimal(0))
        status='withheld' if reasons else ('complete' if credits else 'exempt')
        output.append({'candidate_code':candidate,'status':status,'cgpa':float(_round(points/credits,policy)) if status=='complete' else None,
                       'included_credits':float(credits) if not reasons else None,'attempted_credits':float(attempted) if not reasons else None,
                       'earned_credits':float(earned) if not reasons else None,'passed':not failed if status=='complete' else None,
                       'repeat_policy':config['repeat_policy'],'included_course_plan_ids':','.join(str(p['id']) for _,p,_ in included) if not reasons else '',
                       'excluded_course_plan_ids':','.join(map(str,excluded)) if not reasons else '', 'failed_course_keys':','.join(failed) if not reasons else '',
                       'reason':'; '.join(reasons)})
    return output


def _cohort_diagnostics(svc,db,user,plan):
    """Expose submissions outside the explicit roster without silently enrolling them."""
    if plan['kind']=='exam':
        pids=[q['package_id'] for group in plan['config']['groups'] for q in group['questions']]
        roster=set(_roster(db,plan['id']))
        placeholders=','.join('?' for _ in pids)
        outside=[dict(r) for r in db.execute(f"SELECT id,candidate_code FROM responses WHERE package_id IN({placeholders}) AND status!='withdrawn' ORDER BY candidate_code,id",pids) if r['candidate_code'] not in roster]
        return [{'exam_plan_id':plan['id'],'roster_candidate_count':len(roster),'outside_roster_candidate_count':len({r['candidate_code'] for r in outside}),'outside_roster_candidates':sorted({r['candidate_code'] for r in outside}),'outside_roster_response_ids':[r['id'] for r in outside]}]
    if plan['kind']=='outcomes':
        ids=sorted({s['exam_plan_id'] for o in plan['config']['outcomes'] for s in o['sources']})
        return [item for pid in ids for item in _cohort_diagnostics(svc,db,user,_plan(svc,db,user,pid,'exam',True))]
    if plan['kind']=='cumulative':
        return [item for ref in plan['config']['semesters'] for item in _cohort_diagnostics(svc,db,user,_plan(svc,db,user,ref['semester_plan_id'],'semester',True))]
    key,kind=('components','exam') if plan['kind']=='course' else ('courses','course')
    refkey='exam_plan_id' if kind=='exam' else 'course_plan_id'
    return [item for ref in plan['config'][key] for item in _cohort_diagnostics(svc,db,user,_plan(svc,db,user,ref[refkey],kind,True))]


def report(svc,db,user,data):
    svc._role(user,*ROLES)
    kind=_enum(data.get('kind'),REPORT_KINDS,'academic report kind')
    target={'academic_exam':'exam','academic_course':'course','academic_semester':'semester','academic_co':'exam','academic_co_detail':'exam',
            'academic_outcomes':'outcomes','academic_survey':'outcomes','academic_cumulative':'cumulative'}[kind]
    plan=_plan(svc,db,user,data.get('plan_id'),target,True)
    if data.get('course_id') not in (None,'') and _id(data['course_id'])!=plan['course_id']:
        raise AppError('Report course and plan do not agree')
    policy=_policy(svc,db,user,plan['config'])
    columns=[];rows=[]
    if kind=='academic_outcomes':
        columns=['outcome_id','outcome_kind','label','status','direct_percent','direct_weight','indirect_percent','indirect_weight','combined_percent','target_percent','target_met','source_details','survey_revision','reason']
        rows=_outcomes(svc,db,user,plan)
    elif kind=='academic_survey':
        columns=['outcome_id','outcome_kind','status','revision','population_count','respondent_count','attained_count','denominator_policy','denominator','indirect_percent','evidence_reference','approved_by','reason']
        for r in _survey_rows(db,plan):
            row={k:r[k] for k in columns}
            row['indirect_percent']=float(_round(r['_value'],policy)) if r['_value'] is not None else None
            rows.append(row)
    elif kind=='academic_cumulative':
        columns=['candidate_code','status','cgpa','included_credits','attempted_credits','earned_credits','passed','repeat_policy','included_course_plan_ids','excluded_course_plan_ids','failed_course_keys','reason']
        rows=_cumulative(svc,db,user,plan)
    elif kind=='academic_semester':
        columns=['candidate_code','status','sgpa','registered_credits','earned_credits','passed','failed_course_ids','reason']
        rows=list(_semester(svc,db,user,plan).values())
    elif kind in {'academic_exam','academic_course'}:
        results=_exam(svc,db,user,plan) if kind=='academic_exam' else _course_result(svc,db,user,plan)
        columns=['candidate_code','status','raw_percent','percent','passed','grade','points','reason']
        rows=[{k:r[k] for k in columns} for _,r in sorted(results.items())]
    else:
        results=_exam(svc,db,user,plan);co_policy=policy['co'];detail=[]
        codes=sorted({code for group in plan['config']['groups'] for q in group['questions'] for code in q['co_weights']})
        for candidate,row in sorted(results.items()):
            for code in codes:
                slot=row['co'].get(code)
                eligible=row['status'] not in {'exempt','withheld'} and (row['status']!='absent' or co_policy['denominator']=='enrolled') and bool(slot and slot['possible']>0)
                percent=slot['earned']/slot['possible']*100 if eligible else None
                detail.append({'candidate_code':candidate,'co':code,'status':row['status'],'eligible':eligible,'earned':float(slot['earned']) if eligible else None,'possible':float(slot['possible']) if eligible else None,'percent':float(_round(percent,policy)) if percent is not None else None,'attained':row['status']!='absent' and percent>=D(co_policy['student_threshold_percent']) if percent is not None else None,'reason':row['reason']})
        if kind=='academic_co_detail':
            columns=['candidate_code','co','status','eligible','earned','possible','percent','attained','reason'];rows=detail
        else:
            columns=['co','status','enrolled','eligible','attained','pending','exempt','absent','attainment_percent','target_percent','target_met','level','denominator']
            for code in codes:
                entries=[r for r in detail if r['co']==code];eligible=sum(r['eligible'] for r in entries);attained=sum(r['attained'] is True for r in entries);pending=sum(r['status']=='withheld' for r in entries)
                value=Decimal(attained)/Decimal(eligible)*100 if eligible and not pending else None
                level=next((v['level'] for v in co_policy['levels'] if value>=D(v['min_percent'])),None) if value is not None else None
                rows.append({'co':code,'status':'withheld' if pending else ('complete' if eligible else 'no_eligible_candidates'),'enrolled':len(entries),'eligible':eligible,'attained':attained,'pending':pending,'exempt':sum(r['status']=='exempt' for r in entries),'absent':sum(r['status']=='absent' for r in entries),'attainment_percent':float(_round(value,policy)) if value is not None else None,'target_percent':co_policy['cohort_target_percent'],'target_met':value>=D(co_policy['cohort_target_percent']) if value is not None else None,'level':level,'denominator':co_policy['denominator']})
    metadata={'plan_id':plan['id'],'plan_title':plan['title'],'plan_version':plan['version_label'],'plan_kind':plan['kind'],'course_id':plan['course_id'],'grading_policy_id':plan['config']['grading_policy_id'],'approved_by':plan['approved_by'],'generated_at':_now(),'scope':'Released marks and independently approved roster/declarations only','co_method':'Question-level fixed CO-weight allocation; not criterion-level attainment','rounding':policy['rounding'],'pass_on':policy['pass_on']}
    if plan['kind']=='outcomes':
        metadata.update({'outcome_method':'Direct: weighted mean of mapped exam CO cohort attainment percentages; indirect: independently approved aggregate attained count divided by configured denominator; combine unrounded percentages using explicit weights',
                         'survey_denominator':plan['config']['survey_denominator'],'survey_min_responses':plan['config']['survey_min_responses'],
                         'survey_limit':'Aggregates require independently checked underlying survey evidence; individual survey response collection is not implemented',
                         'scope':'Released question marks, approved academic roster/declarations and latest approved survey aggregates'})
    if plan['kind']=='cumulative':
        metadata.update({'repeat_policy':plan['config']['repeat_policy'],'cumulative_method':'Credit-weighted unrounded course grade points, never an average of rounded semester GPA values',
                         'repeat_rule':'latest: greatest configured semester order; highest: highest grade points, then passing status, then raw percentage, then latest order; all_attempts: every completed nonexempt attempt contributes to GPA. Earned curriculum credits count each equivalence key at most once.',
                         'pending_rule':'Any pending or appealed enrolled attempt withholds the candidate aggregate; missing repeat enrollment is not invented; each curriculum equivalence key requires at least one roster entry.'})
    diagnostics = _cohort_diagnostics(svc,db,user,plan)
    metadata['cohort_scope'] = 'Only explicit latest exam roster candidates; outside-roster submissions are excluded and listed separately'
    metadata['cohort_diagnostics'] = diagnostics
    outside = [x for x in diagnostics if x['outside_roster_candidate_count']]
    warning = 'Unrostered submissions excluded: reconcile the listed candidates before certifying cohort completeness' if outside else ''
    metadata['warnings'] = [warning] if warning else []
    if warning and (not rows or not any(x['roster_candidate_count'] for x in diagnostics)):
        raise AppError('No exam roster candidates are available, but active submissions exist; establish the intended roster before exporting this report',409)
    columns += ['scope_warning','outside_roster_candidates']
    excluded = '; '.join('Exam '+str(x['exam_plan_id'])+': '+', '.join(x['outside_roster_candidates']) for x in outside)
    for row in rows:
        row['scope_warning'] = warning
        row['outside_roster_candidates'] = excluded
    svc._audit(db,user['id'],'report_requested',kind,plan['course_id'],{'plan_id':plan['id'],'rows':len(rows)})
    return {'title':plan['title']+' — '+kind.replace('academic_','').replace('_',' ').title(),'columns':columns,'rows':rows,'metadata':metadata}
