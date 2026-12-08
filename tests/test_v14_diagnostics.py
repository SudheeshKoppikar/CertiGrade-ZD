"""Measured-profile contracts and robust ablations, using declared synthetic data.

These fixtures verify math, data boundaries and replay, not academic validity.
"""
import copy
import math
import statistics
import unittest

from certigrade import diagnostics, engine, fuzzy
from tests.test_engine import package, ANSWER
from tests.test_v14_method import SemanticFixture


def lexical_rows():
    return [{'id':str(i),'split':'train','text':text} for i,text in enumerate([
        'Atomicity makes database transactions all or nothing.',
        'Isolation prevents interference between simultaneous transactions.',
        'Concurrent transactions use isolation; atomicity is all or nothing.',
        'Database transactions commit atomically and execute in isolation.',
        'Atomicity rollback ensures nothing partial remains after failure.',
        'Isolation protects concurrent transaction state from interference.'])]


def support_rows(split):
    return [{'id':split+str(i),'group_id':split+'-group-'+str(i),'pair_sha256':engine.digest(split+str(i)),
             'split':split,'verdict':'entailed' if i<10 else 'contradicted','supported':i<9 or i==10} for i in range(20)]


def retrieval_reference(p):
    evidence=p['evidence']; first=evidence[0]
    criteria={c['id']:{'relevance':{e['id']:3 for e in evidence},
        'concept_anchors':{concept:[{'evidence_id':first['id'],'start':0,'end':len(first['text'])}] for concept in c['concepts']},
        'source_quality':{e['id']:.9 for e in evidence}} for c in p['criteria']}
    return diagnostics.build_retrieval_reference(p,criteria,'Synthetic independent relevance/anchor fixture; not a campus measurement.')


def complete_package():
    p=package()
    p['semantic_verification']={'enabled':True,'model':'verifier:1','expected_digest':'1'*64}
    scope=diagnostics.diagnostic_scope(p)
    p['diagnostic_reference']=diagnostics.build_diagnostic_reference(p,
        ood_reference=diagnostics.fit_ood_reference(lexical_rows(),scope),
        grounding_reference=diagnostics.fit_grounding_reference(support_rows('train'),support_rows('validation'),scope,'1'*64,
            validation_reference='Explicit synthetic independently labeled fixture; no academic validity claimed.'),
        retrieval_reference=retrieval_reference(p))
    return p


class FrozenMeasurementTests(unittest.TestCase):
    def test_complete_measured_composite_and_network_free_replay(self):
        p=complete_package()
        result=engine.evaluate(p,ANSWER,semantic_provider=SemanticFixture('entailed'))
        self.assertNotIn('automated_scoring_stopped',result['flags'],result['trace'].get('failure'))
        diag=result['trace']['diagnostics']; trace=result['trace']['diagnostic_measurement']
        self.assertAlmostEqual(diag['retrieval_sufficiency'],.98)
        self.assertAlmostEqual(diag['semantic_grounding'],.9)
        self.assertIsNotNone(diag['ood_risk'])
        expected=(.30*result['raw_dc']+.20*.98+.20*.9+.15*diag['cross_view_stability']+.10*diag['fuzzy_margin']+.05)*(1-diag['ood_risk'])
        self.assertAlmostEqual(diag['raw_diagnostic_c0'],expected)
        self.assertIsNone(result['calibrated_probability'])
        self.assertEqual(result['route'],'full_review')
        self.assertEqual(trace['profile_sha256'],p['diagnostic_reference']['sha256'])
        self.assertTrue(engine.replay(json_roundtrip(result))['matches'])

    def test_absent_profile_never_fabricates_grounding_ood_or_composite(self):
        result=engine.evaluate(package(),ANSWER)
        for field in ('semantic_grounding','ood_risk','raw_diagnostic_c0'):
            self.assertIsNone(result['trace']['diagnostics'][field])
        self.assertIsNone(result['trace']['diagnostic_measurement'])

    def test_partial_profile_reports_exact_missing_components(self):
        p=package(); p['diagnostic_reference']=diagnostics.build_diagnostic_reference(p,ood_reference=diagnostics.fit_ood_reference(lexical_rows(),diagnostics.diagnostic_scope(p)))
        result=engine.evaluate(p,ANSWER)
        self.assertEqual(result['trace']['diagnostic_measurement']['composite']['missing'],['R','G'])
        self.assertIn('diagnostic_reference_incomplete',result['flags'])
        self.assertIsNotNone(result['analytic_mark'])

    def test_train_only_fit_duplicate_and_test_rejection(self):
        for mutate in [lambda r:r[0].update(split='test'),lambda r:r[0].update(split='validation'),lambda r:r[1].update(id=r[0]['id']),lambda r:r[1].update(text=r[0]['text'])]:
            rows=lexical_rows(); mutate(rows)
            with self.assertRaises(ValueError): diagnostics.fit_ood_reference(rows,'a'*64)

    def test_unknown_vocabulary_has_measured_maximum_distance_and_tail(self):
        p=complete_package(); profile=p['diagnostic_reference']
        # Direct diagnostics call isolates shift measurement from answer-scoring gates.
        result=engine.evaluate(p,ANSWER,semantic_provider=SemanticFixture('entailed'))
        t=diagnostics.measure_diagnostics(p,'xylophonic extraterrestrial quasars',result['trace']['retrieval'],
            [r['observation'] for r in result['trace']['judge_runs']],result['trace']['fuzzy'],copy.deepcopy(result['trace']['diagnostics']),result['trace']['semantic_verification'])
        self.assertEqual(t['measurements']['O']['cosine_distance'],1)
        self.assertEqual(t['measurements']['O']['unseen_token_fraction'],1)
        self.assertEqual(t['signals']['O'],1)
        self.assertIn('not a true OOD probability',t['measurements']['O']['meaning'])

    def test_training_answer_cannot_masquerade_as_unseen_measurement(self):
        p=complete_package(); result=engine.evaluate(p,lexical_rows()[2]['text'],semantic_provider=SemanticFixture('entailed'))
        self.assertIsNone(result['trace']['diagnostics']['ood_risk'])
        self.assertEqual(result['trace']['diagnostic_measurement']['measurements']['O']['reason'],'current_answer_in_training_reference')
        self.assertIn('diagnostic_reference_incomplete',result['flags'])

    def test_grounding_fit_split_leakage_and_independent_labels(self):
        for field in ('id','group_id','pair_sha256'):
            train=support_rows('train'); validation=support_rows('validation'); validation[0][field]=train[0][field]
            with self.assertRaisesRegex(ValueError,'leakage'):
                diagnostics.fit_grounding_reference(train,validation,'a'*64,'1'*64,validation_reference='fixture')
        rows=support_rows('train'); rows[0]['supported']=1
        with self.assertRaises(ValueError):diagnostics.fit_grounding_reference(rows,support_rows('validation'),'a'*64,'1'*64,validation_reference='fixture')

    def test_grounding_underpopulated_bins_fail_before_measurement(self):
        train=support_rows('train')
        for row in train[:8]:row['verdict']='unknown'
        with self.assertRaisesRegex(ValueError,'fewer than five'):
            diagnostics.fit_grounding_reference(train,support_rows('validation'),'a'*64,'1'*64,validation_reference='fixture')

    def test_grounding_empirical_rates_and_heldout_brier_are_recomputed(self):
        asset=complete_package()['diagnostic_reference']['grounding_reference']
        self.assertEqual(asset['bins']['entailed'],{'n':10,'supported':9,'value':.9})
        self.assertAlmostEqual(asset['validation_brier'],.09)
        p=complete_package(); p['diagnostic_reference']['grounding_reference']['bins']['entailed']['value']=1
        p['diagnostic_reference']['grounding_reference']=diagnostics._seal({k:v for k,v in p['diagnostic_reference']['grounding_reference'].items() if k!='sha256'})
        p['diagnostic_reference']=diagnostics._seal({k:v for k,v in p['diagnostic_reference'].items() if k!='sha256'})
        with self.assertRaisesRegex(ValueError,'mapping'):engine.validate_package(p)

    def test_verifier_pin_mismatch_does_not_produce_grounding(self):
        p=complete_package(); result=engine.evaluate(p,ANSWER,semantic_provider=SemanticFixture('entailed'))
        semantic=copy.deepcopy(result['trace']['semantic_verification']); semantic['model_digest']='2'*64
        measured=diagnostics._grounding_measurement(p['diagnostic_reference']['grounding_reference'],semantic,p['criteria'])
        self.assertIsNone(measured['value']); self.assertIn('model_mismatch',measured['reason'])

    def test_current_pair_cannot_be_a_fit_or_validation_label(self):
        p=complete_package(); result=engine.evaluate(p,ANSWER,semantic_provider=SemanticFixture('entailed'))
        asset=copy.deepcopy(p['diagnostic_reference']['grounding_reference'])
        asset['train'][0]['pair_sha256']=result['trace']['semantic_verification']['pairs'][0]['id']
        measured=diagnostics._grounding_measurement(asset,result['trace']['semantic_verification'],p['criteria'])
        self.assertIsNone(measured['value']); self.assertIn('fitting_or_validation',measured['reason'])

    def test_scope_digest_and_measurement_replay_tamper_are_rejected(self):
        p=complete_package(); p['question']+=' Changed'
        with self.assertRaisesRegex(ValueError,'scope mismatch'):engine.validate_package(p)
        p=complete_package(); p['diagnostic_reference']['ood_reference']['centroid']['atomicity']+=.01
        with self.assertRaisesRegex(ValueError,'digest mismatch'):engine.validate_package(p)
        result=engine.evaluate(complete_package(),ANSWER,semantic_provider=SemanticFixture('entailed'))
        result['trace']['diagnostic_measurement']['signals']['O']=.001
        with self.assertRaisesRegex(ValueError,'measurement digest'):engine.replay(result)

    def test_relevance_anchor_validation_and_expired_idcg(self):
        p=package(); p['evidence'].append({'id':'future','title':'Future','text':'all or nothing isolation','effective_date':'2027-01-01'})
        ref=retrieval_reference(p)
        ref['criteria']['c1']['relevance']['e1']=1
        ref=diagnostics._seal({k:v for k,v in ref.items() if k!='sha256'})
        p['diagnostic_reference']=diagnostics.build_diagnostic_reference(p,retrieval_reference=ref)
        result=engine.evaluate(p,ANSWER)
        self.assertEqual(result['trace']['diagnostic_measurement']['measurements']['R']['criteria'][0]['ndcg'],1)
        bad=copy.deepcopy(ref['criteria']); bad['c1']['concept_anchors']['atomicity'][0]['end']=999999
        with self.assertRaisesRegex(ValueError,'offsets'):diagnostics.build_retrieval_reference(p,bad,'fixture')

    def test_missing_gold_positive_relevance_keeps_R_unavailable(self):
        p=package(); ref=retrieval_reference(p)
        for row in ref['criteria'].values():row['relevance']={'e1':0}
        ref=diagnostics._seal({k:v for k,v in ref.items() if k!='sha256'})
        p['diagnostic_reference']=diagnostics.build_diagnostic_reference(p,retrieval_reference=ref)
        result=engine.evaluate(p,ANSWER)
        self.assertIsNone(result['trace']['diagnostics']['retrieval_sufficiency'])

    def test_gold_ndcg_penalizes_missing_relevant_ranks_at_frozen_cutoff(self):
        p=package(); p['evidence'].append({'id':'unretrieved','title':'Relevant reference',
            'text':'A semantically relevant passage expressed using different vocabulary.', 'effective_date':'2026-01-01'})
        reference=retrieval_reference(p)
        retrieved=engine.retrieve(p)
        for row in retrieved['criteria'].values():row['sources']=[s for s in row['sources'] if s['id']=='e1']
        measured=diagnostics._retrieval_measurement(reference,retrieved,p['criteria'],5)
        self.assertAlmostEqual(measured['criteria'][0]['ndcg'],1/(1+1/math.log2(3)))
        self.assertEqual(measured['criteria'][0]['ndcg_cutoff'],5)

    def test_semantic_independence_requires_distinct_judge_digest(self):
        class SameModel(engine.DemoProvider):
            metadata={'name':'declared-test','mode':'demo','model_digest':'1'*64}
        result=engine.evaluate(complete_package(),ANSWER,provider=SameModel(),semantic_provider=SemanticFixture('entailed'))
        self.assertIn('automated_scoring_stopped',result['flags'])
        self.assertIn('cannot reuse',result['trace']['failure'])

    def test_local_diagnostic_provider_contract_and_offline_replay(self):
        class Fixture:
            metadata={'id':'declared-test','version':'1','asset_sha256':'b'*64}
            calls=0
            def measure(self,request):
                self.calls+=1
                self.request=request
                return {'schema_version':1,'signals':{'R':.8,'G':.7,'O':.1},
                    'evidence':{key:{'measurement_sha256':engine.digest([key,request['answer_sha256']]),'sample_count':20,'note':'Synthetic contract fixture, not empirical deployment data.'} for key in ('R','G','O')}}
        fixture=Fixture(); p=package()
        spec={**fixture.metadata,'fields':{'R':'synthetic retrieval','G':'synthetic grounding','O':'synthetic shift'},'validation_reference':'Declared test fixture'}
        p['diagnostic_reference']=diagnostics.build_diagnostic_reference(p,provider=spec)
        result=engine.evaluate(p,ANSWER,diagnostic_provider=fixture)
        self.assertEqual(fixture.calls,1)
        self.assertIsNotNone(result['trace']['diagnostics']['raw_diagnostic_c0'])
        self.assertFalse(any('human' in key for key in fixture.request))
        self.assertTrue(engine.replay(json_roundtrip(result))['matches'])
        self.assertEqual(fixture.calls,1)
        missing=engine.evaluate(p,ANSWER)
        self.assertIn('automated_scoring_stopped',missing['flags'])

    def test_local_provider_cannot_impute_unregistered_fields_or_nan(self):
        spec={'fields':{'O':'test'}}
        for value in [float('nan'),True,1.1,-.1]:
            with self.assertRaises(ValueError):diagnostics._validate_provider_output({'schema_version':1,'signals':{'O':value},'evidence':{'O':{'measurement_sha256':'a'*64,'sample_count':1,'note':'fixture'}}},spec)
        with self.assertRaises(ValueError):diagnostics._validate_provider_output({'schema_version':1,'signals':{'G':.9},'evidence':{'G':{}}},spec)


class RobustPossibilityTests(unittest.TestCase):
    def test_decimal_analytic_arithmetic_is_independent_of_global_context(self):
        from decimal import localcontext
        entries=[{'probabilities':[.1,.2,.3,.3,.1]}]*3
        with localcontext() as context:
            context.prec=4
            values,mean,mark,exact=engine._analytic_criterion(entries,1.7)
        self.assertEqual(values,[.525]*3)
        self.assertEqual(mean,.525)
        self.assertEqual(mark,.8925)
        self.assertEqual(exact,'0.8925')
        result=engine.evaluate(package(),ANSWER)
        self.assertTrue(engine.replay(result)['matches'])
        result['trace']['analytic_decimal']['total']='0'
        self.assertFalse(engine.replay(result)['matches'])

    def test_mean_std_mad_quantiles_have_declared_exact_arithmetic(self):
        values=[.1,.2,.3,.4,.9]
        mean=fuzzy.bootstrap_cnfn(values,method='mean_std')
        self.assertAlmostEqual(mean['center'],statistics.mean(values))
        self.assertAlmostEqual(mean['dispersion'],statistics.stdev(values))
        mad=fuzzy.bootstrap_cnfn(values,method='median_mad')
        self.assertEqual(mad['center'],.3)
        self.assertAlmostEqual(mad['dispersion'],.14826)
        self.assertAlmostEqual(mad['triangle'][0],.00348)
        quantile=fuzzy.bootstrap_cnfn(values,method='empirical_quantile')
        for a,b in zip(quantile['triangle'],[.11,.3,.85]):self.assertAlmostEqual(a,b)
        trap=fuzzy.bootstrap_cnfn(values,method='empirical_quantile_trapezoid')
        self.assertIsNone(trap['triangle']); self.assertEqual(trap['shape'],'trapezoid')
        for a,b in zip(trap['possibility_vertices'],[.11,.2,.4,.85]):self.assertAlmostEqual(a,b)
        for result in (mean,mad,quantile,trap):
            self.assertEqual(result['resamples_executed'],0); self.assertIsNone(result['bootstrap_std'])

    def test_symmetric_jaccard_independent_formula_and_singletons(self):
        a=(0,.25,.5); b=(.25,.5,.75)
        match=fuzzy.degree_of_match(a,b)
        self.assertAlmostEqual(match['symmetric_normalized'],1/7)
        self.assertEqual(match['symmetric_normalized'],fuzzy.degree_of_match(b,a)['symmetric_normalized'])
        self.assertIsNone(fuzzy.degree_of_match((.5,.5,.5),(.5,.5,.5))['symmetric_normalized'])

    def test_trapezoid_exact_area_and_membership_against_independent_grid(self):
        trap=[.1,.2,.6,.9]; triangle=[.05,.5,1]
        exact=fuzzy.degree_of_match(trap,triangle)
        self.assertAlmostEqual(exact['fact_area'],.6)
        self.assertEqual(fuzzy.possibility_membership(.4,trap),1)
        self.assertEqual(fuzzy.possibility_membership(.05,trap),0)
        n=20000
        def trap_mu(x):
            return max(0,min(1,(x-.1)/.1,(.9-x)/.3))
        def tri_mu(x):
            return max(0,min((x-.05)/.45,(1-x)/.5))
        area=sum(min(trap_mu((i+.5)/n),tri_mu((i+.5)/n))/n for i in range(n))
        self.assertAlmostEqual(exact['overlap_area'],area,places=7)

    def test_all_robust_variants_execute_and_replay(self):
        for method in ('mean_std','median_mad','empirical_quantile','empirical_quantile_trapezoid'):
            p=package(); p['fuzzy']={'cnfn_method':method,'dm_variant':'max_min'}
            result=engine.evaluate(p,ANSWER)
            self.assertNotIn('automated_scoring_stopped',result['flags'],result['trace'].get('failure'))
            self.assertTrue(engine.replay(json_roundtrip(result))['matches'])
            self.assertTrue(all(d['cnfn']['method']==method for d in result['trace']['dimensions'].values()))

    def test_trapezoid_order_and_version_types_rejected(self):
        with self.assertRaises(ValueError):fuzzy.degree_of_match([.1,.6,.2,.9],[.2,.5,.7])
        p=package();p['evaluation']={'schema_version':1.0}
        with self.assertRaises(ValueError):engine.validate_package(p)
        p=package();p['fuzzy']={'unexpected':1}
        with self.assertRaises(ValueError):engine.validate_package(p)


def json_roundtrip(value):
    import json
    return json.loads(json.dumps(value))


if __name__=='__main__':unittest.main()
