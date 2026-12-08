"""Executable, isolated research workflow. No application database writes.

``python -m experiments.workflow --help``; the GUI uses run_workflow(rows,config).
Every result retains its origin and failed/abstained cases. No workflow output
confers permission to release academic marks.
"""
from __future__ import annotations
import argparse,copy,json,math,platform,random,hashlib,importlib.metadata
from collections import defaultdict
from pathlib import Path
from .datasets import load_records,validate_raw,audit_partitions,grouped_split,write_new,sha
from .predictors import predict_rows,METHODS
from .calibration_v14 import fit_frozen,apply_frozen,acceptable_event
from . import metrics_v14 as metrics

VERSION='certigrade-research-v14-1'
CONFIG_KEYS={'methods','provider','packages','provider_config','seed','policy','calibration','bootstrap','near_threshold','method_options','holdout_question','holdout_course','label','risk_threshold','min_group_n','ablations','routing','_encoder_bindings','_prediction_variant_label'}

def source_provenance():
    files={path.name:hashlib.sha256(path.read_bytes()).hexdigest() for path in sorted(Path(__file__).resolve().parent.glob('*.py'))}
    versions={}
    for name in ('numpy','scipy','torch','transformers','safetensors'):
        try:versions[name]=importlib.metadata.version(name)
        except importlib.metadata.PackageNotFoundError:versions[name]=None
    return {'files_sha256':files,'aggregate_sha256':sha(files),'installed_dependencies':versions}

def policy_check(policy):
    if not isinstance(policy,dict) or set(policy)!={'pass_percent','grade_thresholds','tolerance'}:raise ValueError('Declare policy pass_percent, grade_thresholds and tolerance explicitly')
    metrics.bands([],policy['grade_thresholds'])
    if any(isinstance(policy[n],bool) or not isinstance(policy[n],(float,int)) or not math.isfinite(policy[n]) for n in ('pass_percent','tolerance')) or not 0<=policy['pass_percent']<=100 or not 0<=policy['tolerance']<=10:raise ValueError('Invalid institutional policy thresholds')
    return policy

def ranked_selection(rows):
    """Choose/rank using predictions only; labels can evaluate, never select."""
    scored=[r for r in rows if r.get('selection_score') is not None]
    for r in scored:
        value=r['selection_score']
        if isinstance(value,bool) or not isinstance(value,(int,float)) or not math.isfinite(value) or not 0<=value<=1:raise ValueError('Selection scores must be finite in [0,1]')
    cells=[];prefix=[];area=0.;previous=0.
    for threshold in sorted({r['selection_score'] for r in scored},reverse=True):
        prefix.extend(r for r in scored if r['selection_score']==threshold)
        labelled=[r for r in prefix if r.get('acceptable_event') is not None]
        risk=metrics.mean([1-r['acceptable_event'] for r in labelled]);coverage=len(prefix)/len(rows) if rows else None
        cells.append({'threshold':threshold,'accepted_n':len(prefix),'coverage':coverage,'labelled_n':len(labelled),'unlabelled_n':len(prefix)-len(labelled),'observed_labelled_risk':risk})
        if risk is not None:area+=(coverage-previous)*risk
        previous=coverage
    complete=bool(rows) and len(scored)==len(rows) and all(r.get('acceptable_event') is not None for r in scored)
    return scored,{'total_answers':len(rows),'score_available_answers':len(scored),'score_missing_answers':len(rows)-len(scored),
        'score_and_label_available_answers':sum(r.get('acceptable_event') is not None for r in scored),'coverage_denominator':'all held-out answers',
        'risk_coverage':cells,'aurc_tie_group_right_step':area if complete else None,
        'aurc_note':'Full-cohort AURC is withheld if any answer lacks a score or outcome; complete-case diagnostics are reported separately.'}

def fixed_coverage(rows,coverage,score_kwargs):
    if isinstance(coverage,bool) or not isinstance(coverage,(int,float)) or not math.isfinite(coverage) or not 0<=coverage<=1:raise ValueError('Fixed coverage must be finite in [0,1]')
    scored,_=ranked_selection(rows);chosen=[]
    for value in sorted({r['selection_score'] for r in scored},reverse=True):
        tied=[r for r in scored if r['selection_score']==value]
        if len(chosen)+len(tied)>coverage*len(rows)+1e-12:break
        chosen.extend(tied)
    labelled=[r for r in chosen if r.get('acceptable_event') is not None]
    return {'requested_coverage':coverage,'actual_coverage':len(chosen)/len(rows) if rows else None,'selected_answer_n':len(chosen),
        'selected_labelled_n':len(labelled),'selected_unlabelled_n':len(chosen)-len(labelled),
        'selected_keys_sha256':sha(sorted((r['student_id'],r['question_id'],r['exam_id']) for r in chosen)),
        'scores':metrics.extended_scores(chosen,**score_kwargs),'risk':metrics.mean([1-r['acceptable_event'] for r in labelled]),
        'risk_denominator':'labelled selected answers; unlabelled selected answers remain selected and are reported separately',
        'tie_policy':'Rank every available score without inspecting outcomes; never split equal-score ties; take the largest prefix not exceeding requested all-answer coverage.'}

def summary(rows,policy,repetitions=200,seed=42,risk_threshold=None,min_group_n=20):
    test=[r for r in rows if r['split']=='test'];kwargs={'grade_thresholds':policy['grade_thresholds'],'pass_percent':policy['pass_percent'],'tolerance':policy['tolerance']}
    scores=metrics.extended_scores(test,**kwargs)
    complete=[r for r in test if r.get('calibrated_probability') is not None and r.get('acceptable_event') is not None]
    probability=metrics.full_probability_metrics([r['calibrated_probability'] for r in complete],[r['acceptable_event'] for r in complete])
    raw=[r for r in test if r.get('raw_confidence') is not None and acceptable_event(r,policy['tolerance']) is not None]
    raw_probability=metrics.full_probability_metrics([r['raw_confidence'] for r in raw],[acceptable_event(r,policy['tolerance']) for r in raw])
    selectable=[r for r in test if r.get('selection_score') is not None and r.get('acceptable_event') is not None]
    selection=metrics.probability_metrics([r['selection_score'] for r in selectable],[r['acceptable_event'] for r in selectable],10)
    _,selection_population=ranked_selection(test)
    ci={}
    for field in ('mae','rmse','exact','within_tolerance','qwk_0_to_10','icc_2_1_absolute_agreement','icc_3_1_consistency','pass_reversal_rate','band_reversal_rate','serious_error_composite_rate'):
        ci[field]=metrics.cluster_bootstrap(test,lambda sample:metrics.extended_scores(sample,**kwargs)[field],repetitions=repetitions,seed=seed)
    for field in ('macro_f1','balanced_accuracy'):
        ci[field]=metrics.cluster_bootstrap(test,lambda sample:metrics.extended_scores(sample,**kwargs)['grades'][field],repetitions=repetitions,seed=seed)
    for field in ('brier','nll','ece_fixed_width','aurc_tie_group_right_step'):
        ci[field]=metrics.cluster_bootstrap(complete,lambda sample:metrics.probability_metrics([r['calibrated_probability'] for r in sample],[r['acceptable_event'] for r in sample],10)[field],repetitions=repetitions,seed=seed)
    ci['question_cluster_sensitivity_mae']=metrics.cluster_bootstrap(test,lambda sample:metrics.extended_scores(sample,**kwargs)['mae'],cluster='question_id',repetitions=repetitions,seed=seed)
    ci['selection_aurc']={**metrics.cluster_bootstrap(selectable,lambda rs:metrics.probability_metrics([r['selection_score'] for r in rs],[r['acceptable_event'] for r in rs],10)['aurc_tie_group_right_step'],repetitions=repetitions,seed=seed),'population':'Complete cases with both selection score and expert outcome; not an all-answer guarantee when incomplete'}
    groups={}
    for field in ('question_id','course_id','group','score_band','answer_length_band','language_quality'):
        collected=defaultdict(list)
        for row in test:
            value=row.get(field,'(unrecorded)')
            if field=='score_band' and row.get('adjudicated') is not None:value='grade_band_'+str(metrics.bands([100*row['adjudicated']/row['max_mark']],policy['grade_thresholds'])[0])
            if field=='answer_length_band':value='0_to_50_words' if len(row['answer'].split())<=50 else '51_to_150_words' if len(row['answer'].split())<=150 else 'over_150_words'
            collected[str(value)].append(row)
        groups[field]={k:({'n':len(rs),'students':len({r['student_id'] for r in rs}),'suppressed':True,'reason':'Below predeclared minimum independent-student subgroup size'} if len({r['student_id'] for r in rs})<min_group_n else {'n':len(rs),'students':len({r['student_id'] for r in rs}),'suppressed':False,'scores':metrics.extended_scores(rs,**kwargs)}) for k,rs in collected.items()}
    covered=[];width=[];cluster_covered=defaultdict(list)
    for row in test:
        ok=None
        if row.get('interval_low') is not None and row.get('adjudicated') is not None:
            ok=int(row['interval_low']-1e-12<=row['adjudicated']<=row['interval_high']+1e-12);covered.append(ok);width.append(10*(row['interval_high']-row['interval_low'])/row['max_mark'])
        cluster_covered[row['student_id']].append(ok)
    cluster_values=[int(all(v)) for v in cluster_covered.values() if all(x is not None for x in v)]
    ordinal=[r for r in test if r.get('class_probabilities') is not None and r.get('adjudicated') is not None]
    hh=[dict(r,predicted=r.get('human1'),adjudicated=r.get('human2'),critical_error=None) for r in test if r.get('human1') is not None and r.get('human2') is not None]
    selective={str(coverage):fixed_coverage(test,coverage,kwargs) for coverage in (.25,.5,.75)}
    route_counts=defaultdict(int)
    for row in test:route_counts[row.get('research_route',{}).get('route','UNAVAILABLE')]+=1
    tokens=[]
    for row in test:
        envelopes=row.get('engine',{}).get('trace',{}).get('provider_envelopes',[])
        counts=row.get('token_counts')
        if counts:tokens.append(counts)
        tokens.extend({'input':e.get('prompt_eval_count'),'output':e.get('eval_count')} for e in envelopes if isinstance(e,dict))
    return {'test_rows':len(test),'scores':scores,'criterion_agreement':metrics.criterion_agreement(test),'human_human':metrics.extended_scores(hh,**kwargs),'calibrated_probability':probability,
        'raw_diagnostic_probability_metrics':{**raw_probability,'warning':'Raw diagnostic evaluated as an uncalibrated score; does not establish probability semantics.'},
        'selection_metrics':{**selection_population,'n':len(selectable),'score_kinds':sorted({r.get('selection_score_kind','unavailable') for r in test}),
            'complete_case_risk_coverage':selection['risk_coverage'],'complete_case_aurc':selection['aurc_tie_group_right_step'],
            'complete_case_coverage_denominator':'answers with both an available score and acceptable-event label',
            'meaning':'Ranking/selective-error evaluation; a raw diagnostic selection score is not a calibrated probability.'},
        'confidence_intervals':ci,'subgroups':groups,'intervals':{'complete_answers':len(covered),'answer_coverage':metrics.mean(covered),'mean_width_per_10':metrics.mean(width),'complete_students':len(cluster_values),'student_simultaneous_coverage':metrics.mean(cluster_values),'missing_student_clusters':len(cluster_covered)-len(cluster_values)},
        'classwise_calibration':metrics.classwise_calibration([r['class_probabilities'] for r in ordinal],[min(10,int(math.floor(10*r['adjudicated']/r['max_mark']+.5))) for r in ordinal]),
        'latency_seconds':metrics.descriptive([r['latency_seconds'] for r in test]),'selective_at_fixed_coverage':selective,
        'research_route_counts':dict(route_counts),'token_usage':{'observed_envelopes':len(tokens),'input_tokens':sum(x['input'] for x in tokens) if tokens and all(isinstance(x.get('input'),int) for x in tokens) else None,'output_tokens':sum(x['output'] for x in tokens) if tokens and all(isinstance(x.get('output'),int) for x in tokens) else None,'monetary_cost':None,'cost_note':'No price or hardware tariff assumed; absent provider token usage remains unavailable'},
        'risk_gate':metrics.risk_gate(test,risk_threshold) if risk_threshold is not None else {'passes':False,'reason':'No development-frozen risk threshold supplied','operational_authorization':False}}

def paired_compare(a,b,tolerance=1.,seed=42,repetitions=200):
    def key(r):return r['student_id'],r['question_id'],r['exam_id']
    aa=[r for r in a if r['split']=='test'];bb=[r for r in b if r['split']=='test']
    a={key(r):r for r in aa};b={key(r):r for r in bb}
    if len(a)!=len(aa) or len(b)!=len(bb):raise ValueError('Duplicate paired held-out response key')
    if set(a)!=set(b):raise ValueError('Paired comparison requires identical held-out response keys')
    differences=defaultdict(list);binary=defaultdict(lambda:[[],[]]);paired=[];excluded=0
    for k in sorted(a):
        x,y=a[k],b[k]
        if any(x.get(f)!=y.get(f) for f in ('adjudicated','max_mark','answer_hash')):raise ValueError('Paired references or raw answer hashes differ')
        for i,row in enumerate((x,y)):binary[x['student_id']][i].append(acceptable_event(row,tolerance))
        if x.get('predicted') is None or y.get('predicted') is None or x.get('adjudicated') is None:excluded+=1;continue
        delta=10*(abs(x['predicted']-x['adjudicated'])-abs(y['predicted']-y['adjudicated']))/x['max_mark']
        differences[x['student_id']].append(delta);paired.append({'student_id':x['student_id'],'delta':delta,'a':x,'b':y})
    complete=[(int(all(x)),int(all(y))) for x,y in binary.values() if all(z is not None for z in x+y)]
    def qwk_diff(rs):
        values=[metrics.extended_scores([r[k] for r in rs])['qwk_0_to_10'] for k in ('a','b')]
        return None if any(x is None for x in values) else values[0]-values[1]
    def aurc_diff(rs):
        complete=[r for r in rs if all(r[k].get('selection_score',r[k].get('calibrated_probability')) is not None and r[k].get('acceptable_event') is not None for k in ('a','b'))]
        values=[metrics.probability_metrics([r[k].get('selection_score',r[k].get('calibrated_probability')) for r in complete],[r[k]['acceptable_event'] for r in complete],10)['aurc_tie_group_right_step'] for k in ('a','b')]
        return None if any(x is None for x in values) else values[0]-values[1]
    return {'paired_n':len(paired),'excluded_pairs':excluded,'mae_difference':metrics.cluster_bootstrap(paired,lambda rs:metrics.mean([r['delta'] for r in rs]),repetitions=repetitions,seed=seed),
        'qwk_difference':metrics.cluster_bootstrap(paired,qwk_diff,repetitions=repetitions,seed=seed),
        'aurc_difference':metrics.cluster_bootstrap(paired,aurc_diff,repetitions=repetitions,seed=seed),
        'paired_cluster_permutation':metrics.paired_permutation(differences,seed=seed),
        'wilcoxon_cluster_means':metrics.wilcoxon_clusters(differences),
        'mcnemar_student_all_acceptable':metrics.mcnemar([x for x,y in complete],[y for x,y in complete]),
        'mcnemar_complete_students':len(complete),'mcnemar_incomplete_students':len(binary)-len(complete),
        'mcnemar_definition':'One paired binary all-observed-answers-acceptable event per independent student; incomplete expert labels excluded'}

def run_workflow(rows,config):
    """GUI/worker API: JSON-serializable rows+config -> four documented sections."""
    if not isinstance(config,dict) or set(config)-CONFIG_KEYS:raise ValueError('Unknown research configuration fields')
    config=copy.deepcopy(config)
    if 'ablations' in config:
        recipes=config.pop('ablations');combined=run_ablations(rows,config,recipes)
        return {'predictions':[dict(r,ablation=name) for name,run in combined['runs'].items() for r in run['predictions']],
            'metrics':{'ablations':{name:r['metrics'] for name,r in combined['runs'].items()},'comparisons':combined['comparisons'],'holm_permutation_family':combined['holm_permutation_family']},
            'manifest':{'version':VERSION,'origin':next(iter(combined['runs'].values()))['manifest']['origin'],'reference':combined['reference'],'recipes':recipes,'operational_authorization':False,'runs':{name:r['manifest'] for name,r in combined['runs'].items()}},
            'artifacts':{name:r['artifacts'] for name,r in combined['runs'].items()}}
    rows=validate_raw(rows);policy=policy_check(config.get('policy'))
    if not isinstance(config.get('seed',42),int) or isinstance(config.get('seed',42),bool):raise ValueError('Integer seed required')
    repetitions=config.get('bootstrap',200)
    if not isinstance(repetitions,int) or isinstance(repetitions,bool) or not 100<=repetitions<=10000:raise ValueError('Bootstrap repetitions must be 100..10000')
    min_group_n=config.get('min_group_n',20)
    if not isinstance(min_group_n,int) or isinstance(min_group_n,bool) or min_group_n<2:raise ValueError('min_group_n must be an integer >=2')
    audit=audit_partitions(rows,config.get('near_threshold',.9),config.get('holdout_question'),config.get('holdout_course'))
    if not audit['valid']:raise ValueError('Leakage audit failed: '+json.dumps(audit['connected_crossings'][:5]))
    if any(audit['split_counts'][s]==0 for s in ('train','development','calibration','test')):raise ValueError('All four independent partitions must be nonempty')
    predictions,assets=predict_rows(rows,config);frozen={};by_method={};summaries={};cal=config.get('calibration',{})
    if not isinstance(cal,dict) or set(cal)-{'method','features','alpha','regularization'}:raise ValueError('Unknown calibration configuration')
    for method in config['methods']:
        records=[r for r in predictions if r['method']==method]
        try:
            if cal.get('method')=='raw':raise ValueError('Explicit raw diagnostic comparator: no probability calibrator or conformal interval is fitted')
            frozen[method]=fit_frozen(records,method=cal.get('method','isotonic'),features=cal.get('features',['raw_confidence']),tolerance=policy['tolerance'],alpha=cal.get('alpha',.1),regularization=cal.get('regularization',.01),near_threshold=config.get('near_threshold',.9))
            records=[apply_frozen(r,frozen[method]) for r in records]
        except ValueError as exc:
            frozen[method]={'available':False,'reason':str(exc)}
            records=[dict(r,calibrated_probability=None,acceptable_event=acceptable_event(r,policy['tolerance'])) for r in records]
        for record in records:
            raw_mode=cal.get('method')=='raw'
            record['selection_score']=record.get('raw_confidence') if raw_mode and record.get('predicted') is not None else record.get('calibrated_probability')
            record['selection_score_kind']='uncalibrated_raw_diagnostic' if raw_mode else 'calibrated_acceptable_event_probability'
        routing=config.get('routing',{'mode':'cause_aware','accept':.85,'quick':.70})
        if not isinstance(routing,dict) or set(routing)!={'mode','accept','quick'} or routing['mode'] not in ('threshold_only','cause_aware'):raise ValueError('Routing needs explicit mode, accept and quick')
        from certigrade.adaptive import route_policy
        for record in records:
            p=record.get('calibrated_probability');bounds=[record['max_mark']*v/100 for v in policy['grade_thresholds']]
            interval=[record.get('interval_low'),record.get('interval_high')]
            flags=record.get('engine',{}).get('flags',[])
            if routing['mode']=='threshold_only':
                # Numerical comparator only; keep operational auto_release false.
                interval=[record.get('predicted'),record.get('predicted')];flags=[];bounds=[]
            record['research_route']=route_policy(p,interval,record['max_mark'],hard_flags=flags,boundaries=bounds,accept=routing['accept'],quick=routing['quick'],calibration_valid=p is not None,use_authorized=True)
            if cal.get('method')=='raw':
                score=record['selection_score'];candidate='FULL_REVIEW'
                if score is not None and (routing['mode']=='threshold_only' or not flags):candidate='RAW_HIGH_DIAGNOSTIC_REVIEW' if score>=routing['accept'] else 'RAW_MID_DIAGNOSTIC_REVIEW' if score>=routing['quick'] else 'FULL_REVIEW'
                record['research_route']={'route':candidate,'auto_release':False,'reasons':['uncalibrated_raw_comparator'],'selection_score_kind':'uncalibrated_raw_diagnostic','calibration_valid':False}
            record['research_route']['research_only']=True
        by_method[method]=records
        summaries[method]=summary(records,policy,repetitions,config.get('seed',42),config.get('risk_threshold'),min_group_n)
    comparisons={};pvalues={}
    # Freeze family as every method versus the first listed baseline; no cherry-picking.
    base=config['methods'][0]
    for method in config['methods'][1:]:
        key=base+'_vs_'+method;comparisons[key]=paired_compare(by_method[base],by_method[method],policy['tolerance'],config.get('seed',42),repetitions)
        p= comparisons[key]['paired_cluster_permutation'].get('p_value')
        if p is not None:pvalues[key]=p
    predictions=[r for method in config['methods'] for r in by_method[method]]
    return {'predictions':predictions,'metrics':{'methods':summaries,'paired_comparisons':comparisons,'holm_permutation_family':metrics.holm(pvalues)},
        'manifest':{'version':VERSION,'python':platform.python_version(),'source_provenance':source_provenance(),'dataset_sha256':sha(rows),'configuration_sha256':sha(config),'partition_audit':audit,
            'methods':{m:METHODS[m] for m in config['methods']},'origin':'SYNTHETIC_DEMONSTRATION' if all(r['student_id'].startswith('SYNTHETIC_') for r in rows) else 'MEASURED_ALGORITHM_RUN' if set(config['methods'])<={'B0','B1'} else 'LOCAL_MODEL_REQUEST',
            'dataset_origin':'SYNTHETIC' if all(r['student_id'].startswith('SYNTHETIC_') for r in rows) else 'USER_SUPPLIED_RESEARCH_DATA',
            'execution_origins':sorted({r['execution_origin'] for r in predictions}),
            'configuration':config,'hypothesis_family':'Every listed method versus first listed baseline; two-sided cluster permutation with Holm adjustment',
            'calibration_design':'Method, features, hyperparameters and any risk threshold preregistered or chosen with development only; calibration fits locked independent calibration rows; test used for final metrics only',
            'operational_authorization':False,'failed_predictions':sum(r['prediction_status']=='failed' for r in predictions),'abstained_predictions':sum(r['prediction_status']=='abstained' for r in predictions)},
        'artifacts':{'trained_models':assets,'frozen_calibration':frozen}}

def run_ablations(rows,config,recipes):
    """Actually re-run each frozen package/method variant, not CSV relabeling."""
    if not isinstance(recipes,list) or not recipes:raise ValueError('Nonempty ablation recipe array required')
    seen=set();runs={}
    for recipe in recipes:
        if not isinstance(recipe,dict) or not {'name','method','options'}<=set(recipe) or set(recipe)-{'name','method','options','calibration','routing'} or not re_name(recipe['name']) or recipe['name'] in seen:raise ValueError('Each ablation requires a unique safe name, method and explicit options; optional calibration/routing')
        seen.add(recipe['name']);cfg=copy.deepcopy(config);cfg['methods']=[recipe['method']];base_options=copy.deepcopy(config.get('method_options',{}).get(recipe['method'],{}));options=copy.deepcopy(base_options)
        for key,value in recipe['options'].items():
            options[key]={**options.get(key,{}),**value} if isinstance(value,dict) and isinstance(options.get(key,{}),dict) else copy.deepcopy(value)
        cfg['method_options']={recipe['method']:options};cfg['label']=recipe['name']
        cfg['_prediction_variant_label']=recipe['name'] if options!=base_options else None
        for field in ('calibration','routing'):
            if field in recipe:cfg[field]=recipe[field]
        runs[recipe['name']]=run_workflow(rows,cfg)
    names=list(runs);comparisons={};pvalues={}
    for name in names[1:]:
        pair=paired_compare(runs[names[0]]['predictions'],runs[name]['predictions'],config['policy']['tolerance'],config.get('seed',42),config.get('bootstrap',200));comparisons[name]=pair
        if pair['paired_cluster_permutation'].get('p_value') is not None:pvalues[name]=pair['paired_cluster_permutation']['p_value']
    return {'reference':names[0],'runs':runs,'comparisons':comparisons,'holm_permutation_family':metrics.holm(pvalues),'warning':'One frozen reference versus all declared variants; changes to multiple factors require explicitly labelled joint ablations.'}

def re_name(name):
    import re
    return isinstance(name,str) and re.fullmatch('[a-zA-Z0-9_-]{1,60}',name) is not None

def synthetic_demo(n=48,seed=42):
    if n<40:raise ValueError('At least 40 demo cases required')
    rng=random.Random(seed);package=json.loads((Path(__file__).resolve().parents[1]/'examples'/'assessment_package.json').read_text())
    package['fuzzy']={'teacher_approved':True,'cnfn_method':'exact_bootstrap','n_boot':1000}
    concepts=['stack','last in first out','push','pop','undo'];rows=[]
    for i in range(n):
        included=[x for x in concepts if rng.random()<.65]
        # Unique nonsense tokens keep this numerical fixture from asserting independence of copied prose.
        nonce=' '.join('fixture'+str(i)+'token'+str(j) for j in range(16))
        answer=' '.join(included)+' '+nonce
        lexical=sum(c['max_mark']*sum(x in included for x in c['concepts'])/len(c['concepts']) for c in package['criteria'])
        reference=min(10,max(0,lexical+(2 if i%3==0 else 0)))
        split=('train','development','calibration','test')[min(3,int(i*4/n))]
        rows.append({'student_id':f'SYNTHETIC_S{i:04d}','exam_id':f'SYNTHETIC_INDEPENDENT_EXAM_{i:04d}','question_id':'SYNTHETIC_Q1','course_id':'SYNTHETIC_C1','answer':answer,'max_mark':10,'human1':reference,'human2':reference,'adjudicated':reference,'critical_errors':{m:int(i%7==0) for m in METHODS},'split':split,'group':'synthetic_group_'+str(i%2)})
    config={'methods':list(METHODS),'provider':'synthetic','packages':{'SYNTHETIC_Q1':package},'seed':seed,'policy':{'pass_percent':40,'grade_thresholds':[40,60,80],'tolerance':1},'calibration':{'method':'isotonic'},'bootstrap':100,'method_options':{'B1':{'epochs':60,'dimension':8}},'min_group_n':2}
    return validate_raw(rows),config

def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__);sub=parser.add_subparsers(dest='command',required=True)
    for command in ('run','ablate'):
        p=sub.add_parser(command);p.add_argument('dataset');p.add_argument('--config',required=True);p.add_argument('--out',required=True)
        if command=='ablate':p.add_argument('--recipes',required=True)
    for command in ('split','audit'):
        p=sub.add_parser(command);p.add_argument('dataset');p.add_argument('--out',required=True);p.add_argument('--near-threshold',type=float,default=.9);p.add_argument('--holdout-question');p.add_argument('--holdout-course');p.add_argument('--seed',type=int,default=42)
    for command in ('grounding','human-study','mixed-effects','holm'):
        p=sub.add_parser(command);p.add_argument('dataset');p.add_argument('--out',required=True)
    p=sub.add_parser('demo');p.add_argument('--out',required=True);p.add_argument('--n',type=int,default=48);p.add_argument('--seed',type=int,default=42)
    args=parser.parse_args(argv)
    if args.command=='demo':
        out=Path(args.out);out.mkdir(parents=True,exist_ok=False);rows,config=synthetic_demo(args.n,args.seed);write_new(out/'dataset.json',rows);write_new(out/'config.json',config);write_new(out/'results.json',run_workflow(rows,config));print(str(out));return
    if args.command in ('run','ablate'):
        rows=load_records(args.dataset);config=json.loads(Path(args.config).read_text());result=run_workflow(rows,config) if args.command=='run' else run_ablations(rows,config,json.loads(Path(args.recipes).read_text()))
    elif args.command in ('split','audit'):
        rows=load_records(args.dataset);kwargs={'near_threshold':args.near_threshold,'holdout_question':args.holdout_question,'holdout_course':args.holdout_course}
        if args.command=='split':
            rows,manifest=grouped_split(rows,seed=args.seed,**kwargs);result={'rows':rows,'manifest':manifest}
        else:result=audit_partitions(rows,**kwargs)
    else:
        rows=json.loads(Path(args.dataset).read_text());result={'grounding':lambda:[metrics.grounding_metrics(r) for r in rows],'human-study':lambda:metrics.human_study(rows),'mixed-effects':lambda:metrics.mixed_effects(rows),'holm':lambda:metrics.holm(rows)}[args.command]()
    write_new(args.out,result);print(args.out)

if __name__=='__main__':main()
