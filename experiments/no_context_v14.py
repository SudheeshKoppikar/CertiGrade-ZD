"""Isolated no-context research control with matched views and numerical fusion.

This is NEVER called by the operational engine/service. It intentionally permits
experimental scoring without evidence and marks every such result review-only.
It does not fabricate citations or weaken engine.evaluate's retrieval gates.
"""
from __future__ import annotations
import statistics,time,hashlib
from pathlib import Path
from decimal import Decimal,localcontext
from .datasets import sha

def evaluate_no_context(package,answer,provider,seed=42):
    from certigrade.engine import (_new_result,_payload,_analytic_criterion,_safe_raw,validate_package,
        validate_observation,IDENTITY_RE,INJECTION_RE)
    from certigrade.adaptive import VIEW_REGISTRY,validate_evaluation_config,observable_diagnostics
    from certigrade.fuzzy import LINGUISTIC_SETS,bootstrap_cnfn,degree_of_match,infer_hierarchy
    validate_package(package);evaluation=validate_evaluation_config(package)
    if evaluation['adaptive']['enabled']:raise ValueError('Matched no-context ablation requires adaptive extras disabled in BOTH reference and control')
    if not isinstance(answer,str) or len(answer)>20000 or not answer.strip():raise ValueError('Bounded nonempty answer required')
    result=_new_result(package,answer,seed);result['manifest']['research_control']='matched_no_context_v1'
    result['manifest']['research_source_sha256']=hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
    result['flags'].extend(['research_only_no_retrieval_context','missing_citation','semantic_entailment_unavailable'])
    result['manifest']['provider']=dict(provider.metadata)
    if IDENTITY_RE.search(answer) or INJECTION_RE.search(answer) or any(INJECTION_RE.search(e['text']) for e in package['evidence']):
        result['flags'].extend(['identity_or_prompt_injection_guard','automated_scoring_stopped']);return result
    retrieval={'criteria':{c['id']:{'sources':[],'lexical_concept_coverage':None,'missing_concepts':list(c['concepts'])} for c in package['criteria']},
        'method':'experimental-context-removed','excluded':[],'source_count':0,'evidence_available':False}
    result['trace']['retrieval']=retrieval;observations=[]
    if callable(getattr(provider,'configure_budget',None)):provider.configure_budget(len(evaluation['views']))
    try:
        for number,key in enumerate(evaluation['views']):
            view=VIEW_REGISTRY[key];payload=_payload(package,answer,retrieval,view);started=time.perf_counter()
            run={'view':view,'seed':seed+number,'input_sha256':sha(payload),'accepted':False,'raw_output':None,'observation':None,'rejection':None}
            result['trace']['judge_runs'].append(run)
            raw=provider.judge(payload,view,seed+number);run['raw_output']=_safe_raw(raw) if not isinstance(raw,str) or len(raw)<=128000 else raw[:128000]
            try:observation=validate_observation(raw,payload)
            except Exception as exc:run['rejection']=type(exc).__name__+': '+str(exc)[:500];raise
            run.update(accepted=True,observation=observation,elapsed_seconds=time.perf_counter()-started);observations.append(observation)
        if callable(getattr(provider,'finish',None)):provider.finish()
        cfg=package.get('fuzzy',{});vectors={};decimal_marks={}
        for criterion in package['criteria']:
            cid=criterion['id'];entries=[next(c for c in obs['criteria'] if c['id']==cid) for obs in observations]
            values,mean,mark,decimal_marks[cid]=_analytic_criterion(entries,criterion['max_mark']);vectors[cid]=values
            if any(c['contradiction'] for c in entries):result['flags'].extend(['source_or_answer_contradiction','automated_scoring_stopped']);return result
            if any(c['critical_error'] for c in entries):result['flags'].append('suspected_critical_error_no_automatic_cap')
            result['criteria'].append({'id':cid,'label':criterion['label'],'dimension':criterion['dimension'],'max_mark':criterion['max_mark'],'normalized_mean':mean,'analytic_mark':mark,'view_values':values,'observations':entries,'critical_cap_applied':False})
        with localcontext() as ctx:ctx.prec=50;total=sum((Decimal(v) for v in decimal_marks.values()),Decimal(0))
        result['analytic_mark']=float(total);result['trace']['analytic_decimal']={'method':'decimal-string-input-precision50-v1','criterion_marks':decimal_marks,'total':str(total)}
        dimensions={}
        for number,name in enumerate(sorted({c['dimension'] for c in package['criteria']})):
            relevant=[c for c in package['criteria'] if c['dimension']==name];weight=sum(c['max_mark'] for c in relevant)
            values=[sum(c['max_mark']*vectors[c['id']][b] for c in relevant)/weight for b in range(len(observations))]
            cnfn=bootstrap_cnfn(values,seed=seed+1000+number,n_boot=cfg.get('n_boot',1000),method=cfg.get('cnfn_method','bootstrap'))
            matches=[degree_of_match(cnfn['possibility_vertices'],triangle) for triangle in cfg.get('sets',LINGUISTIC_SETS)]
            dimensions[name]=[m[cfg.get('dm_variant','max_min')] for m in matches]
            result['trace']['dimensions'][name]={'criteria':[c['id'] for c in relevant],'cnfn':cnfn,'degree_of_match':matches}
            if any(v is None for v in dimensions[name]):result['analytic_mark']=None;result['flags'].extend(['numerical_dm_undefined','automated_scoring_stopped']);return result
        fuzzy=infer_hierarchy(dimensions,cfg.get('rule_table'),cfg.get('hierarchy'),cfg.get('node_rules'),cfg.get('rule_schema_version',1));result['trace']['fuzzy']=fuzzy
        result['raw_dc']=fuzzy['raw_dc'];result['fuzzy_mark']=None if fuzzy['mark_normalized'] is None else package['max_mark']*fuzzy['mark_normalized']
        result['trace']['diagnostics']=observable_diagnostics(retrieval,observations,package['criteria'],fuzzy,None)
        result['trace']['diagnostics']['exact_citation_presence_weighted']=None
        result['trace']['diagnostics']['contradiction_free_observation_fraction']=None
        result['trace']['diagnostics']['analytic_fuzzy_gap']=None if result['fuzzy_mark'] is None else abs(result['analytic_mark']-result['fuzzy_mark'])
        result['trace']['diagnostics']['evidence_note']='No source context supplied by experimental design; grounding/entailment/OOD/composite diagnostics are unavailable, not favorable constants.'
        return result
    except Exception as exc:
        result['analytic_mark']=result['fuzzy_mark']=result['raw_dc']=None;result['flags'].extend(['research_judge_validation_failure','automated_scoring_stopped']);result['trace']['failure']=type(exc).__name__+': '+str(exc)[:500];return result
    finally:
        result['trace']['provider_envelopes']=getattr(provider,'raw_envelopes',[])
        result['trace']['adaptive']['stop_reason']='research_no_context_complete_or_stopped'
        result['manifest']['judge_trace_sha256']=sha(result['trace']['judge_runs'])
