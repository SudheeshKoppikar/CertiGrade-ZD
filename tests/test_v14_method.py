"""Independent dissertation goldens and bounded-controller branch tests.

Every provider here is an explicitly synthetic test double. These tests are not
measurements of model accuracy, independent view sampling or campus acceptance.
"""
import copy
import json
import math
import statistics
import unittest
from unittest.mock import patch

from certigrade import adaptive, engine, fuzzy
from tests.test_engine import package as basic_package, ANSWER

# Original dissertation PDF viewer 130 / printed 103 and 132 / printed 105.
FIRST_TABLE = [[0,0,0,1,1],[0,1,1,2,2],[1,2,2,2,3],[2,2,3,3,3],[2,3,3,4,4]]
FINAL_TABLE = [[0,0,0,0,1],[0,1,1,1,2],[1,2,2,2,3],[2,2,2,3,3],[2,3,3,4,4]]
NODE_RULES = {'root.L': {'version': 'original-AM-v1', 'table': FIRST_TABLE},
              'root': {'version': 'original-KH-v1', 'table': FINAL_TABLE}}
HIERARCHY = [['A','M'],'H']
MAXIMA = [1.5,1,1.5,1.5,2,1.5,1]
PROBABILITIES = [[.01,.04,.10,.25,.60],[.02,.08,.20,.40,.30],[.05,.20,.40,.25,.10],
                 [.02,.05,.13,.30,.50],[.01,.04,.15,.35,.45],[.20,.35,.30,.12,.03],[.02,.08,.25,.40,.25]]
TRIANGLES = {'A': [.708984,.727500,.746016], 'M': [.581524,.608929,.636333], 'H': [.676484,.695000,.713516]}
PRINTED_DMS = {'A': [0,0,.152752,.916206,0], 'M': [0,0,.607330,.491460,0], 'H': [0,0,.273787,.795171,0]}
OFFSETS = [-.04,-.02,-.01,0,.01,.02,.04]
MECHANISM_OFFSETS = [-.06,-.03,-.01,0,.01,.03,.06]


def independent_node(left, right, table):
    bins = [[] for _ in range(5)]
    for a in range(5):
        for b in range(5):
            bins[table[a][b]].append(min(left[a], right[b]))
    return [max(values, default=0.) for values in bins]


def distribution(value):
    lower = min(3, int(value * 4))
    fraction = value * 4 - lower
    probabilities = [0.] * 5
    probabilities[lower], probabilities[lower + 1] = 1 - fraction, fraction
    return probabilities


def dissertation_package():
    names = ['Atomicity','Consistency','Isolation','Durability','WAL','Recovery','Relevance']
    return {'title':'Declared synthetic Chapter 7 reconstruction',
            'question':'Explain Atomicity Consistency Isolation Durability WAL Recovery Relevance',
            'max_mark':10, 'exam_date':'2026-09-19',
            'criteria':[{'id':f'C{i+1}', 'label':name, 'dimension':'A' if i<4 else 'M' if i<6 else 'H',
                         'max_mark':MAXIMA[i], 'concepts':[name]} for i,name in enumerate(names)],
            'evidence':[{'id':'E1', 'title':'Synthetic evidence for arithmetic test only',
                         'effective_date':'2026-01-01', 'text':'Atomicity Consistency Isolation Durability WAL Recovery Relevance'}],
            'evaluation':{'schema_version':1, 'views':list(engine.VIEW_REGISTRY)},
            'fuzzy':{'teacher_approved':True, 'hierarchy':HIERARCHY, 'rule_schema_version':2,
                     'node_rules':copy.deepcopy(NODE_RULES), 'cnfn_method':'exact_bootstrap', 'n_boot':1000}}


class SevenViewFixture:
    metadata = {'name':'declared-seven-view-test-fixture', 'mode':'demo', 'model_digest':None}
    def __init__(self):
        self.calls = 0
    def judge(self, payload, view, seed):
        index = list(engine.VIEW_REGISTRY).index(view['id'])
        self.calls += 1
        rows = []
        for criterion in payload['criteria']:
            n = int(criterion['id'][1:])-1
            center = sum(p*i*.25 for i,p in enumerate(PROBABILITIES[n]))
            offset = MECHANISM_OFFSETS[index] if criterion['dimension']=='M' else OFFSETS[index]
            source = payload['retrieval'][criterion['id']]['sources'][0]
            rows.append({'id':criterion['id'], 'probabilities':distribution(center+offset),
                         'answer_spans':[{'start':0,'end':len(payload['answer']),'text':payload['answer']}],
                         'evidence':[{'id':source['id'],'start':0,'end':len(source['text']),'text':source['text']}],
                         'rationale':'Synthetic probability vector chosen only to reproduce the documented macro observations.',
                         'critical_error':False, 'contradiction':False})
        return {'criteria':rows}


class VariableFixture(engine.DemoProvider):
    def __init__(self, values, fence=False, contradiction=False, corrupt_citation=False):
        self.values, self.calls = values, 0
        self.fence, self.contradiction, self.corrupt_citation = fence, contradiction, corrupt_citation
    def judge(self, payload, view, seed):
        output = super().judge(payload, view, seed)
        value = self.values[min(self.calls, len(self.values)-1)]
        for row in output['criteria']:
            row['probabilities'] = distribution(value)
            row['contradiction'] = self.contradiction
            if self.corrupt_citation and row['evidence']:
                row['evidence'][0]['id'] = 'unauthorized-source'
        self.calls += 1
        return '```json\n'+json.dumps(output)+'\n```' if self.fence else output


class SemanticFixture:
    def __init__(self, verdict, model='verifier:1', pin='1'*64):
        self.verdict, self.calls = verdict, 0
        self.metadata = {'model':model,'model_digest':pin}
    def verify(self, pairs):
        self.calls += 1
        return {'verdicts':[{'id':p['id'],'verdict':self.verdict,'reason':'Declared test verdict.'} for p in pairs]}


def adaptive_package(**options):
    p = basic_package()
    p['evaluation'] = {'schema_version':1,'views':adaptive.DEFAULT_VIEWS.copy(), 'adaptive':{'enabled':True, **options}}
    return p


class OriginalDissertationGoldenTests(unittest.TestCase):
    def test_original_two_tables_and_printed_degree_vectors(self):
        intermediate = independent_node(PRINTED_DMS['A'], PRINTED_DMS['M'], FIRST_TABLE)
        expected = independent_node(intermediate, PRINTED_DMS['H'], FINAL_TABLE)
        actual = fuzzy.infer_hierarchy(PRINTED_DMS, hierarchy=HIERARCHY, node_rules=NODE_RULES, rule_schema_version=2)
        self.assertEqual(actual['beta'], expected)
        self.assertAlmostEqual(10*actual['mark_normalized'], 6.72318205204979, places=7)
        self.assertAlmostEqual(actual['raw_dc'], .607330)
        self.assertEqual([n['rule_version'] for n in actual['trace']], ['original-AM-v1','original-KH-v1'])
        self.assertEqual(len(actual['trace']), 2)
        self.assertTrue(all(len(n['rules'])==25 for n in actual['trace']))

    def test_printed_triangles_reproduce_printed_dms_with_rounding_tolerance(self):
        for dimension, triangle in TRIANGLES.items():
            actual = [fuzzy.degree_of_match(triangle, s)['max_min'] for s in fuzzy.LINGUISTIC_SETS]
            for a,b in zip(actual,PRINTED_DMS[dimension]):
                self.assertAlmostEqual(a,b,delta=6e-6)

    def test_seven_observations_exact_empirical_bootstrap_and_engine(self):
        p = dissertation_package(); provider = SevenViewFixture()
        result = engine.evaluate(p, 'Declared synthetic seven-view numerical example.', provider=provider)
        self.assertEqual(provider.calls,7)
        self.assertEqual(len(result['trace']['judge_runs']),7)
        self.assertAlmostEqual(result['analytic_mark'],6.8275,places=10)
        expected_macros = {'A':[.7275+x for x in OFFSETS], 'M':[2.13125/3.5+x for x in MECHANISM_OFFSETS], 'H':[.695+x for x in OFFSETS]}
        vectors = {}
        for name, values in expected_macros.items():
            mean = sum(values)/7
            # Independently derive population variance / n for bootstrap means.
            sd = math.sqrt(sum((v-mean)**2 for v in values)/49)
            triangle = [mean-2*sd,mean,mean+2*sd]
            cnfn = result['trace']['dimensions'][name]['cnfn']
            self.assertEqual(cnfn['method'],'exact_bootstrap')
            for a,b in zip(cnfn['triangle'],triangle): self.assertAlmostEqual(a,b,places=12)
            vectors[name] = [fuzzy.degree_of_match(triangle,s)['max_min'] for s in fuzzy.LINGUISTIC_SETS]
        expected_beta = independent_node(independent_node(vectors['A'],vectors['M'],FIRST_TABLE),vectors['H'],FINAL_TABLE)
        expected_mark = 10*sum(i*.25*v for i,v in enumerate(expected_beta))/sum(expected_beta)
        self.assertAlmostEqual(result['fuzzy_mark'],expected_mark,places=12)
        self.assertAlmostEqual(result['fuzzy_mark'],6.7232,delta=.0001)
        self.assertTrue(engine.replay(json.loads(json.dumps(result)))['matches'])
        self.assertIsNone(result['calibrated_probability'])
        self.assertIsNone(result['trace']['diagnostics']['ood_risk'])

    def test_original_analytic_and_human_correction_totals(self):
        awards=[maximum*sum(p*i*.25 for i,p in enumerate(row)) for maximum,row in zip(MAXIMA,PROBABILITIES)]
        self.assertAlmostEqual(sum(awards),6.8275,places=12)
        self.assertAlmostEqual(sum(awards)-awards[5],6.29125,places=12)

    def test_illustrative_composite_is_explicit_not_runtime_fake(self):
        value=adaptive.diagnostic_composite({'D':.607330,'R':.92,'G':.8855,'S':.84,'margin':.333543,'F':.7,'O':.05})
        self.assertAlmostEqual(value['value'],.700770635,places=10)
        unknown=adaptive.diagnostic_composite({'D':.6,'R':.9,'G':None,'S':.8,'margin':.3,'F':1.,'O':None})
        self.assertFalse(unknown['available']);self.assertIsNone(unknown['value'])

    def test_finite_bootstrap_and_point_methods_are_distinct(self):
        values=[.2,.4,.7,.8,.9,.6,.5]
        finite=fuzzy.bootstrap_cnfn(values,seed=42)
        exact=fuzzy.bootstrap_cnfn(values,method='exact_bootstrap')
        point=fuzzy.bootstrap_cnfn(values,method='point')
        self.assertNotEqual(finite['bootstrap_std'],exact['bootstrap_std'])
        self.assertAlmostEqual(exact['bootstrap_std'],statistics.pstdev(values)/math.sqrt(7))
        self.assertEqual(point['triangle'],[statistics.mean(values)]*3)

    def test_every_crisp_cell_of_both_original_matrices(self):
        for table in [FIRST_TABLE,FINAL_TABLE]:
            for a in range(5):
                for b in range(5):
                    x=[float(i==a) for i in range(5)];y=[float(i==b) for i in range(5)]
                    expected=[float(i==table[a][b]) for i in range(5)]
                    self.assertEqual(fuzzy.rule_node(x,y,table)['beta'],expected)

    def test_node_asset_completeness_versions_and_monotonicity(self):
        bad_cases=[({},2),({'root':NODE_RULES['root']},2),({**NODE_RULES,'root.R':NODE_RULES['root']},2),(NODE_RULES,1),({**NODE_RULES,'root':{'version':'','table':FINAL_TABLE}},2)]
        broken=copy.deepcopy(NODE_RULES);broken['root']['table'][4][4]=0;bad_cases.append((broken,2))
        for rules,version in bad_cases:
            with self.subTest(rules=rules,version=version),self.assertRaises(ValueError):
                fuzzy.infer_hierarchy(PRINTED_DMS,hierarchy=HIERARCHY,node_rules=rules,rule_schema_version=version)


class AdaptiveControlTests(unittest.TestCase):
    def test_legacy_default_still_uses_three_views(self):
        out=engine.evaluate(basic_package(),ANSWER)
        self.assertEqual(len(out['trace']['judge_runs']),3)
        self.assertEqual(out['route'],'full_review')

    def test_frozen_registry_rejects_unknown_duplicate_and_over_budget(self):
        for ids in [['unknown'],['criterion-first-v1']*2,list(engine.VIEW_REGISTRY)+['unknown']]:
            p=basic_package();p['evaluation']={'views':ids}
            self.assertIn('automated_scoring_stopped',engine.evaluate(p,ANSWER)['flags'])
        with self.assertRaises(ValueError):adaptive.validate_evaluation_config(adaptive_package(max_judge_calls=2))

    def test_stable_views_stop_without_extra_calls(self):
        provider=VariableFixture([.5,.5,.5]);out=engine.evaluate(adaptive_package(),ANSWER,provider)
        self.assertEqual(provider.calls,3);self.assertNotIn('adaptive_view_added',out['flags'])
        self.assertTrue(engine.replay(out)['matches'])

    def test_dispersion_adds_only_two_registered_views(self):
        provider=VariableFixture([0,1,0,1,0]);p=adaptive_package(dispersion_threshold=.1)
        out=engine.evaluate(p,ANSWER,provider)
        self.assertEqual(provider.calls,5)
        self.assertIn('adaptive_view_added',out['flags']);self.assertIn('model_dispersion_unresolved',out['flags'])
        self.assertEqual(len(out['trace']['adaptive']['events']),2)
        self.assertTrue(engine.replay(out)['matches'])

    def test_judge_budget_prevents_sixth_or_even_fifth_request(self):
        provider=VariableFixture([0,1,0,1,0]);out=engine.evaluate(adaptive_package(dispersion_threshold=.1,max_judge_calls=4),ANSWER,provider)
        self.assertEqual(provider.calls,4);self.assertIn('adaptive_budget_exhausted',out['flags'])
        self.assertIsNone(out['analytic_mark'])

    def test_reserved_token_budget_stops_before_unaffordable_call(self):
        provider=VariableFixture([.5]);out=engine.evaluate(adaptive_package(max_output_tokens=4096),ANSWER,provider)
        self.assertEqual(provider.calls,1);self.assertIn('adaptive_budget_exhausted',out['flags'])
        self.assertIsNone(out['analytic_mark'])

    def test_hard_contradiction_never_seeks_favorable_views(self):
        provider=VariableFixture([.9],contradiction=True)
        out=engine.evaluate(adaptive_package(),ANSWER,provider)
        self.assertEqual(provider.calls,1);self.assertIn('source_or_answer_contradiction',out['flags'])
        self.assertIsNone(out['analytic_mark']);self.assertEqual(out['trace']['adaptive']['stop_reason'],'hard_contradiction')

    def test_invalid_citation_never_repaired(self):
        provider=VariableFixture([.8],corrupt_citation=True)
        out=engine.evaluate(adaptive_package(max_schema_repairs=1),ANSWER,provider)
        self.assertEqual(provider.calls,1);self.assertIn('judge_output_rejected',out['flags']);self.assertIsNone(out['analytic_mark'])

    def test_single_fence_repair_is_syntax_only_and_audited(self):
        class FirstFence(VariableFixture):
            def judge(self,*args):
                self.fence=self.calls==0
                return super().judge(*args)
        provider=FirstFence([.5]);out=engine.evaluate(adaptive_package(max_schema_repairs=1),ANSWER,provider)
        self.assertEqual(provider.calls,3);self.assertIn('schema_repair_used',out['flags'])
        self.assertTrue(out['trace']['judge_runs'][0]['raw_output'].startswith('```'))
        self.assertEqual(out['trace']['judge_runs'][0]['schema_repair']['method'],'remove_single_json_fence')
        self.assertTrue(engine.replay(out)['matches'])

    def test_second_fence_beyond_repair_budget_stops(self):
        provider=VariableFixture([.5],fence=True);out=engine.evaluate(adaptive_package(max_schema_repairs=1),ANSWER,provider)
        self.assertEqual(provider.calls,2);self.assertIsNone(out['analytic_mark'])

    def test_authorized_retrieval_expansion_uses_same_immutable_sources(self):
        p=adaptive_package(minimum_lexical_coverage=1)
        p['retrieval']={'mode':'bm25','top_k':1}
        p['criteria']=[{'id':'c1','label':'Alpha concept','dimension':'A','max_mark':10,'concepts':['alpha','beta']}]
        p['question']='Explain alpha alpha'
        p['evidence']=[{'id':'a','title':'A','text':'alpha alpha alpha','effective_date':'2026-01-01'},
                       {'id':'b','title':'B','text':'beta','effective_date':'2026-01-01'},
                       {'id':'future','title':'Excluded','text':'alpha beta','effective_date':'2027-01-01'}]
        original=copy.deepcopy(p);out=engine.evaluate(p,'alpha beta')
        self.assertEqual(p,original)
        self.assertEqual(len(out['trace']['retrieval_attempts']),2)
        self.assertIn('adaptive_retrieval_expanded',out['flags'])
        self.assertEqual({r['id'] for r in out['trace']['retrieval']['criteria']['c1']['sources']},{'a','b'})
        self.assertNotIn('unresolved_retrieval_coverage',out['flags'])
        self.assertTrue(engine.replay(out)['matches'])

    def test_missing_corpus_does_not_create_evidence_or_call_judge(self):
        p=adaptive_package();p['evidence']=[];provider=VariableFixture([1])
        out=engine.evaluate(p,ANSWER,provider)
        self.assertEqual(provider.calls,0);self.assertIsNone(out['analytic_mark'])
        self.assertLessEqual(len(out['trace']['retrieval_attempts']),2)

    def test_unknown_semantic_support_can_use_one_pinned_fallback(self):
        p=adaptive_package(verifier_fallback={'model':'second:1','expected_digest':'2'*64})
        p['semantic_verification']={'enabled':True,'model':'verifier:1','expected_digest':'1'*64,'max_pairs':24}
        first=SemanticFixture('unknown');second=SemanticFixture('entailed','second:1','2'*64)
        out=engine.evaluate(p,ANSWER,semantic_provider=first,fallback_semantic_provider=second)
        self.assertIsNotNone(out['analytic_mark'],out['trace'].get('failure'))
        self.assertEqual((first.calls,second.calls),(1,1));self.assertIn('adaptive_verifier_retried',out['flags'])
        self.assertIsNone(out['trace']['diagnostics']['semantic_grounding'])
        self.assertEqual(out['trace']['diagnostics']['semantic_advisory_entailed_fraction'],1.)
        with patch.object(engine.retrieval_adapters,'OllamaSemanticVerifier',side_effect=AssertionError('network')):
            self.assertTrue(engine.replay(out)['matches'])

    def test_semantic_contradiction_is_not_overruled_by_fallback(self):
        p=adaptive_package(verifier_fallback={'model':'second:1','expected_digest':'2'*64})
        p['semantic_verification']={'enabled':True,'model':'verifier:1','expected_digest':'1'*64}
        first=SemanticFixture('contradicted');second=SemanticFixture('entailed','second:1','2'*64)
        out=engine.evaluate(p,ANSWER,semantic_provider=first,fallback_semantic_provider=second)
        self.assertEqual(second.calls,0);self.assertIsNone(out['analytic_mark'])

    def test_source_anchors_misconception_ids_and_effective_end(self):
        p=basic_package();p['criteria'][0].update(misconception_ids=['MC1'],criticality='critical',source_anchors=[{'evidence_id':'e1','start':0,'end':9}])
        self.assertIs(engine.validate_package(p),p)
        for change in [{'source_anchors':[{'evidence_id':'other','start':0,'end':1}]},{'misconception_ids':['MC1','MC1']},{'criticality':'always-pass'}]:
            q=copy.deepcopy(p);q['criteria'][0].update(change)
            with self.assertRaises(ValueError):engine.validate_package(q)
        p['evidence'][0]['effective_until']='2026-08-31'
        self.assertIsNone(engine.evaluate(p,ANSWER)['analytic_mark'])

    def test_point_fact_area_is_undefined_and_fails_closed(self):
        p=basic_package();p['fuzzy']={'cnfn_method':'point','dm_variant':'fact_normalized'}
        out=engine.evaluate(p,ANSWER)
        self.assertIn('numerical_dm_undefined',out['flags']);self.assertIsNone(out['analytic_mark']);self.assertIsNone(out['fuzzy_mark'])

    def test_execution_context_is_excluded_from_model_configuration(self):
        p=basic_package();a=engine.evaluate(p,ANSWER)
        p['execution_context']={'correlation_id':'job-2-attempt-1','job_id':2,'response_id':1,'attempt':1}
        b=engine.evaluate(p,ANSWER)
        self.assertEqual(a['manifest']['configuration_sha256'],b['manifest']['configuration_sha256'])
        self.assertEqual(b['manifest']['execution_context'],p['execution_context'])


class RoutingGateTests(unittest.TestCase):
    def route(self,**kw):
        base={'probability':.95,'interval':[7.1,7.9],'maximum':10,'calibration_valid':True,'use_authorized':True}
        base.update(kw);return adaptive.route_policy(**base)
    def test_authorized_low_risk_is_only_a_policy_recommendation(self):
        self.assertEqual(self.route()['route'],'AUTO_ACCEPT_WITH_RANDOM_AUDIT');self.assertFalse(self.route()['auto_release'])
    def test_all_hard_flags_dominate_high_probability(self):
        for reason in ['injection','model_changed','unresolved_retrieval_coverage','audit_unavailable']:
            self.assertEqual(self.route(hard_flags=[reason])['route'],'FULL_REVIEW')
    def test_consequential_boundary_and_equality_force_review(self):
        for interval in [[6,8],[7,8],[6,7]]:
            self.assertEqual(self.route(interval=interval,boundaries=[7])['route'],'FULL_REVIEW')
    def test_missing_calibration_interval_and_authorization_force_review(self):
        for change in [{'probability':None},{'calibration_valid':False},{'interval':None},{'use_authorized':False}]:
            self.assertEqual(self.route(**change)['route'],'FULL_REVIEW')
    def test_thresholds_and_human_ambiguity(self):
        self.assertEqual(self.route(probability=.69)['route'],'FULL_REVIEW')
        self.assertEqual(self.route(probability=.70)['route'],'QUICK_VERIFY')
        self.assertEqual(self.route(probability=.85)['route'],'AUTO_ACCEPT_WITH_RANDOM_AUDIT')
        self.assertEqual(self.route(human_reference_ambiguous=True)['route'],'TWO_MARKER_ADJUDICATION')


if __name__=='__main__':unittest.main()
