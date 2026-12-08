"""Raw-answer hashing and leakage-connected experimental partitions.

The supplied raw text is checked, not trusted through a caller-supplied hash.
Near-duplicate grouping is an explicitly declared lexical heuristic, not proof
that no semantic paraphrase crosses partitions.
"""
from __future__ import annotations
import hashlib,json,math,random,re,unicodedata
from pathlib import Path

SPLITS=('train','development','calibration','test')
# Inputs are raw answers and expert annotations. Runtime measurements must be
# produced by the runner, never imported as convenient calibration covariates.
PREDICTION_FIELDS=frozenset({'method','predicted','analytic_mark','fuzzy_mark','raw_confidence','raw_dc',
    'calibrated_probability','class_probabilities','engine','provider','aggregation','prediction_status',
    'failure','latency_seconds','selection_score','selection_score_kind','acceptable_event','research_route',
    'interval_low','interval_high','critical_error','critical_label_key','package_sha256','token_counts',
    'judge_output','context_control','execution_origin','dataset_origin','origin','neighbors','confidence_meaning',
    'encoder_mode','trained_model_sha256','predictor_config_sha256','cross_view_stability','retrieval_lexical_coverage','retrieval_sufficiency','semantic_grounding',
    'ood_risk','raw_c0','analytic_fuzzy_gap_normalized','mean_view_entropy','view_dispersion',
    'mean_normalized_predictive_entropy','max_criterion_view_dispersion','fuzzy_margin',
    'exact_citation_presence_weighted','contradiction_free_observation_fraction','semantic_advisory_entailed_fraction',
    'raw_diagnostic_c0','analytic_fuzzy_gap','human_reference_uncertainty'})

def canonical(value):
    return json.dumps(value,sort_keys=True,separators=(',',':'),ensure_ascii=False,allow_nan=False)

def sha(value):
    return hashlib.sha256(canonical(value).encode()).hexdigest()

def normalise(text):
    if not isinstance(text,str) or '\x00' in text or len(text)>20000:
        raise ValueError('answer must be text of at most 20000 characters without NUL')
    return re.sub(r'\s+',' ',unicodedata.normalize('NFC',text)).strip()

def answer_hash(text):
    return hashlib.sha256(normalise(text).encode('utf-8')).hexdigest()

def load_records(path):
    p=Path(path)
    if p.suffix=='.jsonl':
        rows=[json.loads(line) for line in p.read_text(encoding='utf-8').splitlines() if line.strip()]
    else:
        rows=json.loads(p.read_text(encoding='utf-8'))
        if isinstance(rows,dict) and set(rows)=={'rows','manifest'}:rows=rows['rows']
    return validate_raw(rows)

def validate_raw(rows):
    if not isinstance(rows,list) or not rows:raise ValueError('nonempty record array required')
    clean=[];seen=set()
    for raw in rows:
        if not isinstance(raw,dict):raise ValueError('record must be an object')
        if PREDICTION_FIELDS & set(raw):raise ValueError('Raw dataset contains runner-owned prediction/diagnostic fields: '+', '.join(sorted(PREDICTION_FIELDS & set(raw))))
        r=dict(raw)
        for field in ('student_id','question_id','course_id','exam_id'):
            if not isinstance(r.get(field),str) or not r[field].strip() or r[field]!=r[field].strip() or len(r[field])>200 or any(ord(c)<32 for c in r[field]):
                raise ValueError(f'{field} must be a nonempty pseudonymous identifier <=200 characters')
        key=(r['student_id'],r['question_id'],r['exam_id'])
        if key in seen:raise ValueError('duplicate student/question/examination response')
        seen.add(key)
        if not isinstance(r.get('answer'),str):raise ValueError('raw answer text is required to verify its hash')
        hashed=answer_hash(r['answer'])
        if r.get('answer_hash') not in (None,hashed):raise ValueError('answer_hash does not match normalized raw text')
        r['answer_hash']=hashed
        maximum=r.get('max_mark')
        if isinstance(maximum,bool) or not isinstance(maximum,(int,float)) or not math.isfinite(maximum) or maximum<=0:
            raise ValueError('max_mark must be positive and finite')
        for f in ('human1','human2','adjudicated'):
            if r.get(f) is not None and (isinstance(r[f],bool) or not isinstance(r[f],(int,float)) or not math.isfinite(r[f]) or not 0<=r[f]<=maximum):
                raise ValueError(f'{f} must be null or a finite mark in range')
        if r.get('split') is not None and r['split'] not in SPLITS:raise ValueError('invalid split')
        labels=r.get('critical_errors',{})
        if not isinstance(labels,dict) or any(not isinstance(k,str) or not k or len(k)>200 for k in labels) or any(v not in (0,1,None) or isinstance(v,bool) for v in labels.values()):
            raise ValueError('critical_errors must map method IDs to 0, 1, or null expert labels')
        clean.append(r)
    return clean

def shingles(answer):
    words=re.findall(r'\w+',normalise(answer).casefold())
    return set(zip(words,words[1:])) if len(words)>=2 else set(words)

def connected_components(rows,near_threshold=.9,near_limit=2500):
    if isinstance(near_threshold,bool) or not isinstance(near_threshold,(int,float)) or not math.isfinite(near_threshold) or not 0<near_threshold<=1:raise ValueError('near threshold must be finite in (0,1]')
    if len(rows)>near_limit:
        raise ValueError(f'near-duplicate audit limit {near_limit} exceeded; use a reviewed scalable audit instead of silently skipping')
    parent=list(range(len(rows)))
    def find(i):
        while parent[i]!=i:parent[i]=parent[parent[i]];i=parent[i]
        return i
    def union(a,b):
        a,b=find(a),find(b)
        if a!=b:parent[b]=a
    owners={name:{} for name in ('student_id','exam_id','answer_hash')}
    for i,r in enumerate(rows):
        for f,lookup in owners.items():
            if r[f] in lookup:union(i,lookup[r[f]])
            else:lookup[r[f]]=i
    sets=[shingles(r['answer']) for r in rows];near=[]
    for i,a in enumerate(sets):
        for j in range(i):
            b=sets[j]
            if not a and not b:sim=1.
            elif not a or not b:continue
            elif min(len(a),len(b))/max(len(a),len(b))<near_threshold:continue
            else:sim=len(a&b)/len(a|b)
            if sim>=near_threshold:
                union(i,j)
                if rows[i]['answer_hash']!=rows[j]['answer_hash']:
                    near.append({'left':i,'right':j,'jaccard':sim})
    groups={}
    for i in range(len(rows)):groups.setdefault(find(i),[]).append(i)
    return list(groups.values()),near

def audit_partitions(rows,near_threshold=.9,holdout_question=None,holdout_course=None):
    rows=validate_raw(rows)
    if holdout_question is not None and holdout_course is not None:raise ValueError('choose one holdout dimension')
    if holdout_question is not None and not any(r['question_id']==holdout_question for r in rows):raise ValueError('holdout question absent')
    if holdout_course is not None and not any(r['course_id']==holdout_course for r in rows):raise ValueError('holdout course absent')
    if any(r.get('split') not in SPLITS for r in rows):raise ValueError('every record must have a split')
    groups,near=connected_components(rows,near_threshold)
    crossings=[g for g in groups if len({rows[i]['split'] for i in g})>1]
    holdout_errors=[]
    for i,r in enumerate(rows):
        if ((holdout_question is not None and r['question_id']==holdout_question) or
            (holdout_course is not None and r['course_id']==holdout_course)) and r['split']!='test':holdout_errors.append(i)
    result={'valid':not crossings and not holdout_errors,'rows':len(rows),'components':len(groups),
        'split_counts':{s:sum(r['split']==s for r in rows) for s in SPLITS},'connected_crossings':crossings,
        'holdout_errors':holdout_errors,'near_pairs':near,'near_threshold':near_threshold,
        'normalization':'NFC, collapse Unicode whitespace, preserve case/punctuation for exact hash',
        'near_method':'casefolded word-bigram Jaccard; semantic paraphrases may remain undetected',
        'dataset_sha256':sha(rows),'holdout_question':holdout_question,'holdout_course':holdout_course}
    return result

def grouped_split(rows,ratios=(.4,.2,.2,.2),seed=42,near_threshold=.9,holdout_question=None,holdout_course=None):
    rows=validate_raw(rows)
    if len(ratios)!=4 or any(not isinstance(v,(int,float)) or isinstance(v,bool) or not math.isfinite(v) or v<=0 for v in ratios) or not math.isclose(sum(ratios),1):
        raise ValueError('four positive split ratios must sum to one')
    if holdout_question is not None and holdout_course is not None:raise ValueError('choose one holdout dimension')
    if holdout_question is not None and not any(r['question_id']==holdout_question for r in rows):raise ValueError('holdout question absent')
    if holdout_course is not None and not any(r['course_id']==holdout_course for r in rows):raise ValueError('holdout course absent')
    groups,near=connected_components(rows,near_threshold)
    rng=random.Random(seed);rng.shuffle(groups);groups.sort(key=len,reverse=True)
    counts={s:0 for s in SPLITS};targets=dict(zip(SPLITS,[len(rows)*v for v in ratios]))
    forced=[];ordinary=[]
    for g in groups:
        if any((holdout_question is not None and rows[i]['question_id']==holdout_question) or (holdout_course is not None and rows[i]['course_id']==holdout_course) for i in g):forced.append(g)
        else:ordinary.append(g)
    for g in forced:
        for i in g:rows[i]['split']='test'
        counts['test']+=len(g)
    choices=SPLITS[:-1] if forced else SPLITS
    if len(ordinary)<len(choices):raise ValueError('insufficient independent connected components for nonempty splits; obtain independent cohorts rather than relax leakage checks')
    for n,g in enumerate(ordinary):
        empty=[s for s in choices if counts[s]==0]
        if len(ordinary)-n<=len(empty):chosen=max(empty,key=lambda s:targets[s])
        else:chosen=max(choices,key=lambda s:(targets[s]-counts[s])/targets[s])
        for i in g:rows[i]['split']=chosen
        counts[chosen]+=len(g)
    audit=audit_partitions(rows,near_threshold,holdout_question,holdout_course)
    if not audit['valid'] or any(v==0 for v in audit['split_counts'].values()):raise ValueError('grouped partition could not satisfy all required nonempty splits')
    audit.update(seed=seed,requested_ratios=dict(zip(SPLITS,ratios)),actual_counts=counts,
        holdout_policy='All student/exam/duplicate-connected records follow a held-out question/course into test; additional non-held-out test rows are labelled transfer_context')
    for r in rows:
        r['transfer_target']=bool((holdout_question is not None and r['question_id']==holdout_question) or (holdout_course is not None and r['course_id']==holdout_course)) if forced else None
    audit['dataset_sha256']=sha(rows)
    return rows,audit

def write_new(path,value):
    p=Path(path);p.parent.mkdir(parents=True,exist_ok=True)
    with p.open('x',encoding='utf-8') as f:f.write(json.dumps(value,indent=2,ensure_ascii=False,allow_nan=False)+'\n')
