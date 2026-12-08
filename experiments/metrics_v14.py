"""Explicit research metrics and cluster-aware comparisons.

SciPy is optional until distributional inference or logistic diagnostics are used.
Undefined quantities remain None and never become successful zero-error results.
"""
from __future__ import annotations
import itertools,math,random,statistics
from collections import Counter,defaultdict
from .run import qwk,category,probability_metrics,percentile

def mean(xs):return statistics.mean(xs) if xs else None

def finite_values(xs):
    values=list(xs)
    if any(isinstance(x,bool) or not isinstance(x,(float,int)) or not math.isfinite(x) for x in values):raise ValueError('finite numeric values required')
    return values

def paired_values(a,b):
    a,b=finite_values(a),finite_values(b)
    if len(a)!=len(b):raise ValueError('paired arrays have different lengths')
    return a,b

def icc(a,b,model='ICC2_1'):
    """Two-rater absolute-agreement ICC(2,1), or consistency ICC(3,1)."""
    a,b=paired_values(a,b);n=len(a)
    if model not in ('ICC2_1','ICC3_1'):raise ValueError('choose ICC2_1 or ICC3_1')
    if n<2:return None
    grand=mean(a+b);rows=[(x+y)/2 for x,y in zip(a,b)];cols=[mean(a),mean(b)]
    msr=2*sum((x-grand)**2 for x in rows)/(n-1)
    msc=n*sum((x-grand)**2 for x in cols)
    mse=sum((x-rows[i]-cols[j]+grand)**2 for i,pair in enumerate(zip(a,b)) for j,x in enumerate(pair))/(n-1)
    den=msr+mse+(2*(msc-mse)/n if model=='ICC2_1' else 0)
    return (msr-mse)/den if abs(den)>1e-15 else None

def classification_metrics(observed,predicted,labels=None):
    observed,predicted=list(observed),list(predicted)
    if len(observed)!=len(predicted):raise ValueError('classification array mismatch')
    classes=sorted(set(observed)|set(predicted)) if labels is None else list(labels)
    if len(classes)!=len(set(classes)) or any(x not in classes for x in observed+predicted):raise ValueError('invalid class vocabulary')
    per=[]
    for c in classes:
        tp=sum(x==c and y==c for x,y in zip(observed,predicted));fp=sum(x!=c and y==c for x,y in zip(observed,predicted));fn=sum(x==c and y!=c for x,y in zip(observed,predicted))
        precision=tp/(tp+fp) if tp+fp else 0.;recall=tp/(tp+fn) if tp+fn else None
        f1=2*tp/(2*tp+fp+fn) if 2*tp+fp+fn else None
        per.append({'label':c,'support':tp+fn,'precision':precision,'recall':recall,'f1':f1})
    return {'n':len(observed),'macro_f1':mean([v['f1'] for v in per if v['f1'] is not None]),
            'balanced_accuracy':mean([v['recall'] for v in per if v['recall'] is not None]),'classes':per,
            'class_convention':'Macro F1 over classes present in truth or prediction; balanced accuracy over classes present in truth.'}

def bland_altman(a,b):
    a,b=paired_values(a,b);d=[x-y for x,y in zip(a,b)]
    bias=mean(d);sd=statistics.stdev(d) if len(d)>1 else None
    return {'n':len(d),'bias':bias,'sample_sd_difference':sd,'lower_limit':bias-1.96*sd if sd is not None else None,
            'upper_limit':bias+1.96*sd if sd is not None else None,'direction':'prediction minus reference',
            'assumption':'Descriptive normal-approximation agreement limits; repeated-subject uncertainty requires clustered bootstrap.'}

def bands(values,thresholds):
    thresholds=finite_values(thresholds)
    if thresholds!=sorted(set(thresholds)) or any(not 0<v<100 for v in thresholds):raise ValueError('grade thresholds must be unique increasing percentages in (0,100)')
    return [sum(x>=t for t in thresholds) for x in values]

def extended_scores(rows,target='predicted',grade_thresholds=(40,60,80),pass_percent=40,tolerance=1.):
    if not 0<=pass_percent<=100 or not 0<=tolerance<=10:raise ValueError('invalid pass or tolerance threshold')
    usable=[r for r in rows if r.get(target) is not None and r.get('adjudicated') is not None]
    a=[10*r[target]/r['max_mark'] for r in usable];b=[10*r['adjudicated']/r['max_mark'] for r in usable]
    a,b=paired_values(a,b)
    if any(not 0<=x<=10 for x in a+b):raise ValueError('marks out of range')
    pclass=bands([x*10 for x in a],grade_thresholds);hclass=bands([x*10 for x in b],grade_thresholds)
    error=[x-y for x,y in zip(a,b)];pass_flip=[(x*10>=pass_percent)!=(y*10>=pass_percent) for x,y in zip(a,b)]
    band_flip=[x!=y for x,y in zip(pclass,hclass)]
    composite=[];critical=[]
    for i,r in enumerate(usable):
        label=r.get('critical_error')
        if label not in (0,1,None) or isinstance(label,bool):raise ValueError('critical labels must be 0,1 or null')
        if label is not None:
            critical.append(label);composite.append(int(abs(error[i])>=2-1e-12 or pass_flip[i] or band_flip[i] or label==1))
    return {'n':len(a),'missing':len(rows)-len(a),'mae':mean([abs(x) for x in error]),'rmse':math.sqrt(mean([x*x for x in error])) if error else None,
        'exact':mean([int(abs(x)<1e-9) for x in error]),'within_tolerance':mean([int(abs(x)<=tolerance+1e-12) for x in error]),
        'qwk_0_to_10':qwk([category(x) for x in b],[category(x) for x in a]),
        'icc_2_1_absolute_agreement':icc(a,b),'icc_3_1_consistency':icc(a,b,'ICC3_1'),
        'bland_altman':bland_altman(a,b),'grades':classification_metrics(hclass,pclass),
        'pass_reversal_rate':mean([int(v) for v in pass_flip]),'band_reversal_rate':mean([int(v) for v in band_flip]),
        'large_error_ge_2':mean([int(abs(e)>=2-1e-12) for e in error]),'critical_miss_rate':mean(critical),
        'critical_label_n':len(critical),'serious_error_composite_rate':mean(composite),'serious_error_composite_n':len(composite),
        'serious_definition':'Absolute error >=2/10 OR declared pass reversal OR declared grade-band reversal OR expert-annotated critical miss; composite uses complete critical labels.',
        'scale':'All numeric score metrics and agreement limits use normalized 0..10 marks',
        'policy':{'grade_thresholds_percent':list(grade_thresholds),'pass_percent':pass_percent,'tolerance_per_10':tolerance}}

def adaptive_reliability(probabilities,outcomes,bins=10):
    probabilities,outcomes=paired_values(probabilities,outcomes)
    if not isinstance(bins,int) or isinstance(bins,bool) or not 2<=bins<=100:raise ValueError('bins must be 2..100')
    if any(not 0<=p<=1 for p in probabilities) or any(y not in (0,1) for y in outcomes):raise ValueError('invalid probability/outcome')
    groups=defaultdict(list)
    for p,y in zip(probabilities,outcomes):groups[p].append(y)
    cells=[];cell=[];size=max(1,len(probabilities)/bins)
    for p in sorted(groups):
        if cell and len(cell)>=size and len(cells)<bins-1:cells.append(cell);cell=[]
        cell.extend((p,y) for y in groups[p])
    if cell:cells.append(cell)
    records=[{'n':len(c),'mean_probability':mean([p for p,y in c]),'observed_rate':mean([y for p,y in c]),'low':min(p for p,y in c),'high':max(p for p,y in c)} for c in cells]
    return {'ece_equal_mass_ties_preserved':sum(r['n']*abs(r['mean_probability']-r['observed_rate']) for r in records)/len(probabilities) if probabilities else None,
        'maximum_calibration_error':max((abs(r['mean_probability']-r['observed_rate']) for r in records),default=None),'bins':records,
        'definition':'Approximate equal-mass bins; equal-probability ties never split.'}

def calibration_diagnostic(probabilities,outcomes):
    probabilities,outcomes=paired_values(probabilities,outcomes)
    if any(not 0<=p<=1 for p in probabilities) or any(y not in (0,1) for y in outcomes):raise ValueError('invalid probability/outcome')
    if len(set(outcomes))<2 or len(set(probabilities))<2:return {'intercept':None,'slope':None,'reason':'Both outcome classes and variable probabilities are required.'}
    negatives=[p for p,y in zip(probabilities,outcomes) if y==0];positives=[p for p,y in zip(probabilities,outcomes) if y==1]
    if max(negatives)<=min(positives) or max(positives)<=min(negatives):return {'intercept':None,'slope':None,'n':len(outcomes),'reason':'Complete or quasi separation: a finite unpenalized logistic calibration diagnostic does not exist.'}
    import numpy as np
    from scipy.optimize import minimize
    z=np.array([math.log(max(1e-8,min(1-1e-8,p))/(1-max(1e-8,min(1-1e-8,p)))) for p in probabilities]);y=np.array(outcomes)
    X=np.column_stack((np.ones(len(z)),z))
    def objective(b):
        score=X@b;p=1/(1+np.exp(-np.clip(score,-700,700)))
        return float(np.mean(np.logaddexp(0,score)-y*score)),X.T@(p-y)/len(y)
    fit=minimize(objective,np.array([0.,1.]),jac=True,method='L-BFGS-B',bounds=[(-100,100),(-100,100)])
    if not fit.success or max(abs(float(v)) for v in fit.x)>=99.99:return {'intercept':None,'slope':None,'reason':'Unstable/separated logistic diagnostic; finite unconstrained optimum not established.'}
    return {'intercept':float(fit.x[0]),'slope':float(fit.x[1]),'n':len(y),'usage':'Diagnostic fit on evaluation outcomes only; NEVER deployed or used to alter predictions.'}

def full_probability_metrics(probabilities,outcomes,bins=10):
    base=probability_metrics(probabilities,outcomes,bins)
    base['adaptive']=adaptive_reliability(probabilities,outcomes,bins)
    base['diagnostic']=calibration_diagnostic(probabilities,outcomes)
    base['maximum_fixed_bin_error']=max((abs(r['mean_probability']-r['observed_rate']) for r in base['reliability'] if r['n']),default=None)
    return base

def classwise_calibration(probability_vectors,labels,bins=10):
    if not probability_vectors:return {'n':0,'classwise_ece':None}
    if len(probability_vectors)!=len(labels):raise ValueError('class probability lengths differ')
    k=len(probability_vectors[0])
    if k<2 or any(len(v)!=k or any(isinstance(p,bool) or not isinstance(p,(int,float)) or not math.isfinite(p) or p<0 for p in v) or not math.isclose(sum(v),1,abs_tol=1e-8) for v in probability_vectors):raise ValueError('invalid class probability vector')
    if any(not isinstance(c,int) or isinstance(c,bool) or not 0<=c<k for c in labels):raise ValueError('invalid grade class')
    per=[probability_metrics([v[c] for v in probability_vectors],[int(y==c) for y in labels],bins) for c in range(k)]
    return {'n':len(labels),'classwise_ece':mean([p['ece_fixed_width'] for p in per]),'per_class':per,
            'meaning':'Ordinal-grade class calibration, distinct from acceptable-mark event calibration.'}

def retrieval_metrics(ranked,gold,k=5):
    if not isinstance(k,int) or isinstance(k,bool) or k<1:raise ValueError('k must be positive')
    if len(ranked)!=len(set(ranked)):raise ValueError('duplicate retrieval IDs would inflate ranking metrics')
    if any(isinstance(v,bool) or not isinstance(v,(int,float)) or not math.isfinite(v) or not 0<=v<=5 for v in gold.values()):raise ValueError('gold relevance must be finite in [0,5]')
    positive={key for key,v in gold.items() if v>0};top=ranked[:k];hits=sum(v in positive for v in top)
    dcg=sum((2**gold.get(v,0)-1)/math.log2(i+2) for i,v in enumerate(top))
    ideal=sum((2**v-1)/math.log2(i+2) for i,v in enumerate(sorted(gold.values(),reverse=True)[:k]))
    return {'k':k,'retrieved':len(top),'relevant_gold':len(positive),'precision_at_k':hits/k,
        'recall_at_k':hits/len(positive) if positive else None,'mrr_at_k':next((1/(i+1) for i,v in enumerate(top) if v in positive),0.) if positive else None,
        'ndcg_at_k':dcg/ideal if ideal else None,'definition':'Graded DCG gains=2^relevance-1; precision denominator is requested K, including unfilled ranks.'}

def precision_recall(predicted,gold):
    a,b=set(predicted),set(gold);tp=len(a&b)
    return {'true_positive':tp,'predicted_n':len(a),'gold_n':len(b),'precision':tp/len(a) if a else None,'recall':tp/len(b) if b else None,'f1':2*tp/(len(a)+len(b)) if a or b else None}

def grounding_metrics(record,k=5):
    result={'retrieval':retrieval_metrics(record.get('ranked_ids',[]),record.get('gold_relevance',{}),k)}
    for name in ('citation','answer_span'):
        pred=record.get(name+'_predicted',[]);gold=record.get(name+'_gold',[])
        def key(x):return tuple(x) if isinstance(x,list) else x
        result[name]=precision_recall([key(x) for x in pred],[key(x) for x in gold])
    labels=record.get('citation_entailment_labels',[])
    if any(v not in ('entailed','contradicted','insufficient',None) for v in labels):raise ValueError('invalid expert entailment label')
    valid=[v for v in labels if v is not None]
    result['faithfulness']={'audited_n':len(valid),'unaudited_n':len(labels)-len(valid),'entailed_rate':mean([int(v=='entailed') for v in valid]),'unsupported_rate':mean([int(v!='entailed') for v in valid])}
    result['span_definition']='Exact source/start/end identity; no model-inferred gold labels or fuzzy offset matches.'
    if 'concept_gold' in record:
        result['essential_concepts']=precision_recall(record.get('concept_predicted',[]),record['concept_gold'])
    metadata=record.get('retrieved_metadata',[])
    for row in metadata:
        if any(row.get(f) not in (True,False,None) for f in ('authorized','current_version')):raise ValueError('Retrieved authorization/version annotations must be booleans or null')
    result['source_scope_audit']={'retrieved_n':len(metadata),'authorized_label_n':sum(r.get('authorized') is not None for r in metadata),
        'unauthorized_rate':mean([int(r['authorized'] is False) for r in metadata if r.get('authorized') is not None]),
        'version_label_n':sum(r.get('current_version') is not None for r in metadata),
        'wrong_version_rate':mean([int(r['current_version'] is False) for r in metadata if r.get('current_version') is not None])}
    for name in ('retrieval_latency_seconds','context_tokens'):
        v=record.get(name)
        if v is not None:
            finite_values([v])
            if v<0:raise ValueError('Measured cost fields must be nonnegative')
        result[name]=v
    return result

def criterion_agreement(rows):
    """Exact/adjacent five-level ordinal agreement against supplied expert gold."""
    observed=[];predicted=[];missing=0;per=defaultdict(lambda:[[],[]])
    for row in rows:
        gold=row.get('criterion_gold',{})
        if not isinstance(gold,dict) or any(isinstance(v,bool) or not isinstance(v,int) or not 0<=v<=4 for v in gold.values()):raise ValueError('criterion_gold maps criterion IDs to expert ordinal levels 0..4')
        guesses={c['id']:min(4,int(math.floor(c['normalized_mean']*4+.5))) for c in row.get('engine',{}).get('criteria',[]) if c.get('normalized_mean') is not None}
        for key,label in gold.items():
            if key not in guesses:missing+=1;continue
            observed.append(label);predicted.append(guesses[key]);per[(row['question_id'],key)][0].append(label);per[(row['question_id'],key)][1].append(guesses[key])
    return {'complete_criterion_n':len(observed),'missing_prediction_n':missing,'exact_accuracy':mean([int(a==b) for a,b in zip(observed,predicted)]),'adjacent_accuracy':mean([int(abs(a-b)<=1) for a,b in zip(observed,predicted)]),
        'classification':classification_metrics(observed,predicted),'per_question_criterion':{q+'/'+c:classification_metrics(v[0],v[1]) for (q,c),v in per.items()},'reference':'Supplied faculty criterion_gold only; no inference from total mark'}

def cluster_bootstrap(rows,statistic,cluster='student_id',repetitions=1000,seed=42):
    if repetitions<100:raise ValueError('at least 100 bootstrap repetitions required')
    groups=defaultdict(list)
    for r in rows:
        if not r.get(cluster):raise ValueError('missing cluster identifier')
        groups[r[cluster]].append(r)
    keys=sorted(groups);estimate=statistic(rows)
    result={'estimate':estimate,'ci95':None,'cluster':cluster,'cluster_n':len(keys),'repetitions':repetitions,'seed':seed,'valid_resamples':0}
    if len(keys)<2:return {**result,'reason':'fewer than two independent clusters'}
    rng=random.Random(seed);vals=[]
    for _ in range(repetitions):
        sample=[r for key in rng.choices(keys,k=len(keys)) for r in groups[key]]
        v=statistic(sample)
        if v is not None and isinstance(v,(int,float)) and math.isfinite(v):vals.append(v)
    result['valid_resamples']=len(vals)
    if len(vals)<max(100,int(repetitions*.8)):result['reason']='too many undefined resamples; interval withheld'
    else:result['ci95']=[percentile(vals,.025),percentile(vals,.975)]
    if len(keys)<20:result['small_cluster_warning']='Fewer than 20 independent clusters; interpret uncertainty cautiously.'
    return result

def paired_permutation(cluster_differences,repetitions=10000,seed=42):
    differences={str(k):finite_values(v) for k,v in cluster_differences.items()}
    if any(not v for v in differences.values()):raise ValueError('empty cluster differences')
    keys=sorted(differences)
    if len(keys)<2:return {'p_value':None,'reason':'fewer than two independent clusters'}
    total_n=sum(len(v) for v in differences.values());sums=[sum(differences[k]) for k in keys]
    observed=abs(sum(sums)/total_n);exact=len(keys)<=16
    if exact:signs=itertools.product((-1,1),repeat=len(keys));draws=2**len(keys)
    else:
        if repetitions<100:raise ValueError('at least 100 permutation draws required')
        rng=random.Random(seed);signs=(rng.choices((-1,1),k=len(keys)) for _ in range(repetitions));draws=repetitions
    extreme=sum(abs(sum(s*v for s,v in zip(sign,sums))/total_n)>=observed-1e-12 for sign in signs)
    return {'mean_difference':sum(sums)/total_n,'p_value':extreme/draws if exact else (extreme+1)/(draws+1),
        'draws':draws,'exact':exact,'unit':'one sign per independent cluster; response-weighted mean','null':'paired exchangeability / sign symmetry under no method effect'}

def wilcoxon_clusters(cluster_differences):
    from scipy.stats import wilcoxon
    values=[mean(finite_values(v)) for v in cluster_differences.values()]
    if len(values)<2:return {'p_value':None,'reason':'fewer than two clusters'}
    if all(abs(v)<1e-15 for v in values):return {'statistic':0.,'p_value':1.,'unit':'equal-weight cluster mean differences'}
    result=wilcoxon(values,zero_method='wilcox',alternative='two-sided',method='auto')
    return {'statistic':float(result.statistic),'p_value':float(result.pvalue),'unit':'equal-weight cluster mean differences','assumption':'Independent clusters and symmetric difference distribution; differs from response-weighted MAE estimand.'}

def mcnemar(a,b):
    from scipy.stats import binomtest
    if len(a)!=len(b) or any(x not in (0,1) for x in list(a)+list(b)):raise ValueError('paired binary outcomes required')
    if not a:return {'p_value':None,'discordant':0,'reason':'No complete independent paired binary events'}
    ab=sum(x==1 and y==0 for x,y in zip(a,b));ba=sum(x==0 and y==1 for x,y in zip(a,b));n=ab+ba
    return {'a_only':ab,'b_only':ba,'discordant':n,'p_value':float(binomtest(ab,n,.5).pvalue) if n else 1.,'method':'Exact two-sided binomial McNemar','assumption':'Input pairs must be independent; aggregate repeated answers to a predeclared student event first.'}

def holm(p_values):
    if any(isinstance(p,bool) or not isinstance(p,(float,int)) or not math.isfinite(p) or not 0<=p<=1 for p in p_values.values()):raise ValueError('finite p-values in [0,1] required')
    ordered=sorted(p_values,key=p_values.get);adjusted={};running=0.
    for i,key in enumerate(ordered):running=max(running,(len(ordered)-i)*p_values[key]);adjusted[key]=min(1.,running)
    return {'raw':dict(p_values),'adjusted':adjusted,'method':'Holm step-down familywise correction','family_n':len(ordered)}

def risk_upper_bound(failures,total,alpha=.05):
    from scipy.stats import beta
    if not isinstance(failures,int) or not isinstance(total,int) or isinstance(failures,bool) or isinstance(total,bool) or not 0<=failures<=total or not 0<alpha<1:raise ValueError('invalid independent Bernoulli counts')
    return None if total==0 else (1. if failures==total else float(beta.ppf(1-alpha,failures+1,total-failures)))

def risk_gate(rows,threshold,max_risk=.05,min_coverage=.3):
    """Conservative cluster-level any-failure bound for a frozen advice threshold."""
    if any(isinstance(v,bool) or not isinstance(v,(int,float)) or not math.isfinite(v) or not 0<=v<=1 for v in (threshold,max_risk,min_coverage)):raise ValueError('invalid gate policy')
    for row in rows:
        p=row.get('calibrated_probability');y=row.get('acceptable_event')
        if p is not None and (isinstance(p,bool) or not isinstance(p,(int,float)) or not math.isfinite(p) or not 0<=p<=1):raise ValueError('invalid calibrated probability')
        if y is not None and (isinstance(y,bool) or y not in (0,1)):raise ValueError('invalid expert acceptable label')
    selected=[r for r in rows if r.get('calibrated_probability') is not None and r['calibrated_probability']>=threshold]
    groups=defaultdict(list)
    for r in selected:
        if not r.get('student_id'):raise ValueError('student cluster ID required')
        groups[r['student_id']].append(r.get('acceptable_event'))
    missing=sum(any(v is None for v in vals) for vals in groups.values())
    eligible=[v for v in groups.values() if all(x in (0,1) for x in v)]
    failures=sum(any(x==0 for x in v) for v in eligible);upper=risk_upper_bound(failures,len(eligible))
    coverage=len(selected)/len(rows) if rows else None
    return {'threshold':threshold,'selected_answers':len(selected),'coverage':coverage,'selected_students':len(groups),'eligible_students':len(eligible),
        'missing_label_students':missing,'student_any_failure_n':failures,'one_sided_95_upper_cluster_risk':upper,
        'passes':bool(upper is not None and upper<=max_risk and coverage>=min_coverage and missing==0),
        'unit':'Independent student any-unacceptable-selected-answer event, not independent answer rows',
        'operational_authorization':False,'note':'Threshold must be frozen using development data; this function does not authorize auto-release.'}

def descriptive(xs):
    xs=finite_values(xs)
    return {'n':len(xs),'mean':mean(xs),'median':statistics.median(xs) if xs else None,'p95':percentile(xs,.95) if xs else None,'minimum':min(xs) if xs else None,'maximum':max(xs) if xs else None}

def human_study(rows):
    groups=defaultdict(list)
    for r in rows:
        for f in ('reviewer_id','response_id','condition','order'):
            if r.get(f) in (None,''):raise ValueError('human study requires reviewer, response, condition and presentation order')
        duration=r.get('duration_seconds')
        if isinstance(duration,bool) or not isinstance(duration,(int,float)) or not math.isfinite(duration) or duration<0:raise ValueError('duration must be measured finite nonnegative seconds')
        if r['condition'] not in ('unaided','machine_first','human_first'):raise ValueError('unknown human-study condition')
        groups[r['condition']].append(r)
    result={}
    for name,records in groups.items():
        scores=[dict(r,predicted=r.get('review_mark')) for r in records]
        result[name]={'reviewers':len({r['reviewer_id'] for r in records}),'responses':len(records),'time':descriptive([r['duration_seconds'] for r in records]),
            'score':extended_scores(scores),'critical_miss_rate':mean([r['critical_error'] for r in records if r.get('critical_error') in (0,1)]),
            'machine_error_acceptance_rate':mean([r['machine_error_acceptance'] for r in records if r.get('machine_error_acceptance') in (0,1)])}
    result['design_warning']='Recorded condition/order does not establish randomization or a washout period; retain the preregistered assignment manifest. No simulated review time is accepted as observed.'
    return result

def mixed_effects(rows):
    """Crossed random-intercept diagnostic with fixed prediction effect."""
    import pandas as pd
    import statsmodels.formula.api as smf
    required=('student_id','question_id','course_id','rater_id','observed','predicted')
    if any(any(r.get(f) in (None,'') for f in required) for r in rows):raise ValueError('mixed model requires student/question/course/rater and observed/predicted')
    finite_values([r[k] for r in rows for k in ('observed','predicted')])
    frame=pd.DataFrame([{f:r[f] for f in required} for r in rows]);frame['all']='one'
    model=smf.mixedlm('observed ~ predicted',frame,groups='all',re_formula='0',vc_formula={f:'0 + C('+f+')' for f in required[:4]})
    fit=model.fit(reml=True,method='lbfgs')
    return {'converged':bool(fit.converged),'fixed_effects':{k:float(v) for k,v in fit.fe_params.items()},
            'variance_components':{k:float(v) for k,v in zip(model.exog_vc.names,fit.vcomp)},'n':len(rows),
            'usage':'Diagnostic crossed random-intercept model; inspect convergence and singularity, not a substitute for direct agreement.'}
