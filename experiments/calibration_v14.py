"""Versioned observable-only calibrators. Unknown features are never imputed.

This module fits probability mappings, not production authority. Callers must
enforce independent partitions, approved features and model/package bindings.
"""
from __future__ import annotations
import math
from collections import defaultdict
from .datasets import sha,answer_hash,audit_partitions,PREDICTION_FIELDS
from .run import pava_fit,pava_predict,conformal_quantile

VERSION='observable-calibration-v14-1'
OBSERVABLE_FEATURES=frozenset({'raw_confidence','raw_dc','cross_view_stability',
    'retrieval_lexical_coverage','retrieval_sufficiency','semantic_grounding','ood_risk','raw_c0',
    'analytic_fuzzy_gap_normalized','mean_view_entropy','view_dispersion',
    'mean_normalized_predictive_entropy','max_criterion_view_dispersion','fuzzy_margin',
    'exact_citation_presence_weighted','contradiction_free_observation_fraction',
    'semantic_advisory_entailed_fraction','raw_diagnostic_c0'})

def feature_vector(row,features):
    values=[row.get(name) for name in features]
    if any(value is None for value in values):return None
    if any(isinstance(v,bool) or not isinstance(v,(int,float)) or not math.isfinite(v) or not 0<=v<=1 for v in values):raise ValueError('Observable features must be finite in [0,1] or unavailable (null)')
    return [float(v) for v in values]

def fit_observable_calibrator(feature_rows,labels,method='composite',features=None,regularization=.01):
    """Fit ONLY supplied independent calibration rows; never consumes test rows.

    Input feature names are explicitly allowlisted. Composite logistic requires
    at least two observed features. Missing diagnostics cause an explicit error.
    Single-class calibration is refused rather than inventing discrimination.
    """
    features=list(features or ['raw_confidence'])
    if method not in ('isotonic','logistic','composite','beta'):raise ValueError('Unknown calibration method')
    if not features or len(set(features))!=len(features) or set(features)-OBSERVABLE_FEATURES:raise ValueError('Unknown, repeated or forbidden calibration features')
    if method in ('isotonic','beta') and len(features)!=1:raise ValueError('Isotonic/beta require exactly one feature')
    if method=='composite' and len(features)<2:raise ValueError('Composite requires two or more observed features')
    if len(feature_rows)!=len(labels) or len(labels)<2:raise ValueError('At least two paired calibration records required')
    if any(isinstance(y,bool) or y not in (0,1) for y in labels) or set(labels)!={0,1}:raise ValueError('Both expert-annotated acceptable and unacceptable outcomes are required')
    if not isinstance(regularization,(int,float)) or isinstance(regularization,bool) or not math.isfinite(regularization) or regularization<=0:raise ValueError('Positive finite L2 regularization required')
    vectors=[feature_vector(row,features) for row in feature_rows]
    if any(v is None for v in vectors):raise ValueError('Requested observable diagnostic is unavailable; no zero/one imputation is permitted')
    asset={'version':VERSION,'method':method,'features':features,'n':len(labels),'positive_n':sum(labels),
           'training_sha256':sha({'features':vectors,'labels':labels}),'missing_policy':'withhold_probability',
           'event':'Caller-bound binary acceptable-mark event; not score-class confidence'}
    if method=='isotonic':asset['isotonic']=pava_fit([v[0] for v in vectors],labels)
    else:
        import numpy as np
        from scipy.optimize import minimize
        x=np.array(vectors,dtype=float);y=np.array(labels,dtype=float)
        if method=='beta':
            p=np.clip(x[:,0],1e-8,1-1e-8);x=np.column_stack((np.log(p),-np.log1p(-p)))
        center=x.mean(axis=0);scale=x.std(axis=0);scale[scale<1e-12]=1
        X=np.column_stack((np.ones(len(x)),(x-center)/scale))
        def objective(b):
            z=X@b;p=1/(1+np.exp(-np.clip(z,-700,700)))
            loss=np.mean(np.logaddexp(0,z)-y*z)+regularization*np.sum(b[1:]**2)/2
            grad=X.T@(p-y)/len(y);grad[1:]+=regularization*b[1:]
            return float(loss),grad
        fit=minimize(objective,np.zeros(X.shape[1]),jac=True,method='L-BFGS-B',bounds=[(None,None)]+([(0,None)]*(X.shape[1]-1) if method=='beta' else [(None,None)]*(X.shape[1]-1)))
        if not fit.success or not np.isfinite(fit.x).all():raise ValueError('Calibration optimization did not converge: '+str(fit.message))
        asset.update(coefficients=fit.x.tolist(),center=center.tolist(),scale=scale.tolist(),regularization=regularization,
                     optimizer='scipy-L-BFGS-B',objective=float(fit.fun),converged=True)
    asset['asset_sha256']=sha(asset)
    return asset

def predict_observable_calibrator(asset,feature_dict):
    if asset.get('version')!=VERSION or asset.get('asset_sha256')!=sha({k:v for k,v in asset.items() if k!='asset_sha256'}):raise ValueError('Unknown or altered calibration asset')
    values=feature_vector(feature_dict,asset['features'])
    if values is None:return None
    if asset['method']=='isotonic':return pava_predict(asset['isotonic'],values[0])
    if asset['method']=='beta':
        p=max(1e-8,min(1-1e-8,values[0]));values=[math.log(p),-math.log1p(-p)]
    z=asset['coefficients'][0]+sum(c*(v-m)/s for c,v,m,s in zip(asset['coefficients'][1:],values,asset['center'],asset['scale']))
    return 1/(1+math.exp(-max(-700,min(700,z))))

def acceptable_event(row,tolerance=1.):
    if row.get('predicted') is None or row.get('adjudicated') is None or row.get('critical_error') is None:return None
    if isinstance(row['critical_error'],bool) or row['critical_error'] not in (0,1):raise ValueError('Expert critical annotation must be 0,1 or null')
    return int(abs(row['predicted']-row['adjudicated'])*10/row['max_mark']<=tolerance+1e-12 and row['critical_error']==0)

def _predictor_signature(row):
    provider=row.get('provider') or {}
    return {'method':row.get('method'),'aggregation':row.get('aggregation'),'trained_model_sha256':row.get('trained_model_sha256'),
        'predictor_config_sha256':row.get('predictor_config_sha256'),'critical_label_key':row.get('critical_label_key'),
        'provider':{name:provider.get(name) for name in ('name','model','model_digest')}}

def fit_frozen(rows,method='isotonic',features=None,tolerance=1.,alpha=.1,regularization=.01,near_threshold=.9):
    if not 0<=tolerance<=10 or not 0<alpha<1:raise ValueError('Invalid tolerance or alpha')
    audit=audit_partitions([{k:v for k,v in r.items() if k not in PREDICTION_FIELDS} for r in rows],near_threshold)
    if not audit['valid']:raise ValueError('Calibration dataset contains cross-partition student/exam/answer leakage')
    calibration=[r for r in rows if r['split']=='calibration']
    if any(any(r.get(f) is None for f in ('predicted','human1','human2','adjudicated','critical_error')) for r in calibration):raise ValueError('Calibration requires complete predictions, blind double marks, adjudication and method-specific expert critical labels for every calibration response')
    complete=[r for r in calibration if acceptable_event(r,tolerance) is not None]
    asset=fit_observable_calibrator(complete,[acceptable_event(r,tolerance) for r in complete],method,features,regularization)
    groups=defaultdict(list)
    for row in calibration:
        groups[row['student_id']].append(None if row.get('predicted') is None or row.get('adjudicated') is None else abs(row['predicted']-row['adjudicated'])/row['max_mark'])
    residuals=[max(v) for v in groups.values() if all(x is not None for x in v)]
    if not residuals:raise ValueError('No complete student clusters for conformal fit')
    signatures={sha(_predictor_signature(r)) for r in calibration}
    if len(signatures)!=1:raise ValueError('Calibration records mix predictor methods/models/aggregation configurations')
    package_bindings={}
    for r in calibration:
        if r.get('package_sha256') is not None:
            old=package_bindings.setdefault(r['question_id'],r['package_sha256'])
            if old!=r['package_sha256']:raise ValueError('Calibration mixes package versions within a question')
    frozen={'version':'research-freeze-v14-1','calibrator':asset,'tolerance':tolerance,'alpha':alpha,'near_duplicate_threshold':near_threshold,
        'calibration_keys':[[r['student_id'],r['question_id'],r['exam_id']] for r in calibration],
        'calibration_groups':{'student_id':sorted({r['student_id'] for r in calibration}),'exam_id':sorted({r['exam_id'] for r in calibration}),'answer_hash':sorted({answer_hash(r['answer']) for r in calibration})},
        'predictor_signature':_predictor_signature(calibration[0]),'package_bindings':package_bindings,
        'calibration_sha256':sha(calibration),'conformal':{**conformal_quantile(residuals,alpha),'cluster':'student_id','complete_clusters':len(residuals),'missing_clusters':len(groups)-len(residuals)},
        'scope':'Independent calibration only; methods/features/hyperparameters selected on development or preregistered; no operational authorization',
        'weighting':'Probability fit gives each response equal weight; conformal gives each complete student cluster equal weight using its maximum residual'}
    frozen['freeze_sha256']=sha(frozen);return frozen

def apply_frozen(row,frozen):
    if frozen.get('freeze_sha256')!=sha({k:v for k,v in frozen.items() if k!='freeze_sha256'}):raise ValueError('Altered research freeze')
    if row['split']=='test' and [row['student_id'],row['question_id'],row['exam_id']] in frozen['calibration_keys']:raise ValueError('Calibration record reused as test')
    if frozen.get('predictor_signature') is not None and _predictor_signature(row)!=frozen['predictor_signature']:raise ValueError('Frozen probability/interval asset belongs to a different predictor')
    if row.get('question_id') in frozen.get('package_bindings',{}) and row.get('package_sha256')!=frozen['package_bindings'][row['question_id']]:raise ValueError('Frozen asset question package version changed')
    if row['split']!='calibration':
        groups=frozen.get('calibration_groups',{});actual_hash=answer_hash(row['answer']) if isinstance(row.get('answer'),str) else row.get('answer_hash')
        if row.get('answer_hash') is not None and actual_hash!=row['answer_hash']:raise ValueError('Prediction answer hash does not match supplied raw answer')
        if any(value in groups.get(name,[]) for name,value in [('student_id',row.get('student_id')),('exam_id',row.get('exam_id')),('answer_hash',actual_hash)]):raise ValueError('Calibration student/examination/answer reused outside calibration')
    pred=row.get('predicted');q=frozen['conformal']['q']
    return {**row,'calibrated_probability':predict_observable_calibrator(frozen['calibrator'],row) if pred is not None else None,
        'acceptable_event':acceptable_event(row,frozen['tolerance']),
        'interval_low':max(0,pred-q*row['max_mark']) if pred is not None else None,
        'interval_high':min(row['max_mark'],pred+q*row['max_mark']) if pred is not None else None}
