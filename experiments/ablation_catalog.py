"""Executable recipe constructors for dissertation Chapter 8.9.

Each recipe is accepted by workflow.run_ablations. Groups 2/4 need approved
external inputs; group14 is a counterbalanced human-interface study, not a judge
switch, and is deliberately not represented by fabricated model predictions.
"""
from certigrade.adaptive import VIEW_REGISTRY

def recipe(name,method='B6',options=None,**overrides):return {'name':name,'method':method,'options':options or {},**overrides}

def recipes(group,embedding=None,donor_question=None,features=None):
    features=features or ['raw_dc','cross_view_stability','retrieval_lexical_coverage','fuzzy_margin']
    full=recipe('full')
    if group==1:return [recipe('matched_with_context',options={'evaluation':{'adaptive':{'enabled':False}}}),recipe('matched_no_context',options={'no_context':True,'evaluation':{'adaptive':{'enabled':False}}})]
    if group==2:
        if not isinstance(embedding,dict) or set(embedding)!={'embedding_model','embedding_digest','min_cosine'}:raise ValueError('Dense/hybrid ablation requires explicit pinned embedding configuration')
        return [recipe('bm25',options={'retrieval':{'mode':'bm25'}}),recipe('dense',options={'retrieval':{'mode':'dense',**embedding}}),recipe('hybrid',options={'retrieval':{'mode':'hybrid',**embedding}})]
    if group==3:return [full,recipe('without_reranker',options={'retrieval':{'reranker':{'mode':'none'}}}),recipe('without_mmr',options={'retrieval':{'mmr':{'enabled':False}}})]
    if group==4:
        if not donor_question:raise ValueError('Explicit donor question package required')
        return [full,recipe('random_context',options={'context_control':{'mode':'random','question_id':donor_question}}),recipe('wrong_course_context',options={'context_control':{'mode':'wrong_course','question_id':donor_question}})]
    if group==5:return [recipe('holistic','B2'),recipe('criterion_no_retrieval','B3')]
    if group==6:return [recipe('views_'+str(n),options={'evaluation':{'views':list(VIEW_REGISTRY)[:n],'adaptive':{'enabled':False}}}) for n in (1,3,5,7)]
    if group==7:return [full,recipe('crisp','B4'),recipe('point_matching',options={'fuzzy':{'cnfn_method':'point'}})]
    if group==8:return [full]+[recipe(name,'B5',{'aggregation':name}) for name in ('mean','majority','mamdani','sugeno')]
    if group==9:return [recipe(name,options={'fuzzy':{'dm_variant':name}}) for name in ('max_min','fact_normalized','set_normalized','symmetric_normalized')]
    if group==10:return [recipe(name,options={'fuzzy':{'cnfn_method':name}}) for name in ('mean_std','median_mad','empirical_quantile','empirical_quantile_trapezoid')]
    if group==11:
        if len(features)<3:raise ValueError('At least three declared features needed for one-at-a-time composite omissions')
        return [recipe('all_features',calibration={'method':'composite','features':features})]+[recipe('omit_'+name,calibration={'method':'composite','features':[f for f in features if f!=name]}) for name in features]
    if group==12:return [recipe('raw_dc',calibration={'method':'raw'})]+[recipe(name,calibration={'method':name,'features':features if name=='composite' else ['raw_confidence']}) for name in ('isotonic','logistic','beta','composite')]
    if group==13:return [recipe(mode,routing={'mode':mode,'accept':.85,'quick':.70}) for mode in ('threshold_only','cause_aware')]
    if group==14:raise ValueError('Ablation14 requires the counterbalanced score-only/evidence-interface human study; it is not a model-only prediction experiment')
    raise ValueError('Ablation group must be 1..14')
