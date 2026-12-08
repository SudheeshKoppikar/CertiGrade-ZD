"""Regressions for reproduced synchronization-audit failures, not model accuracy."""
import copy
import math
import random
import unittest
from decimal import localcontext, ROUND_UP, Inexact
from fractions import Fraction

from certigrade import adaptive, engine, fuzzy
from tests.test_engine import package, ANSWER
from tests.test_v14_method import adaptive_package, SemanticFixture, VariableFixture


class ExactOverlapAuditTests(unittest.TestCase):
    def test_adjacent_float_triangle_cannot_have_more_overlap_than_its_area(self):
        triangle=[.5-1e-16,.5,.5+1e-16]
        actual=fuzzy.degree_of_match(triangle,triangle)
        expected=(triangle[2]-triangle[0])/2
        self.assertEqual(actual['overlap_area'],expected)
        self.assertEqual(actual['union_area'],expected)
        self.assertEqual(actual['symmetric_normalized'],1.)
        self.assertEqual(actual['fact_normalized'],1.)

    def test_positive_subnormal_support_remains_defined(self):
        tiny=math.nextafter(0.,1.)
        actual=fuzzy.degree_of_match([0.,tiny,2*tiny],[0.,tiny,2*tiny])
        self.assertEqual(actual['overlap_area'],tiny)
        self.assertEqual(actual['fact_normalized'],1.)
        self.assertEqual(actual['symmetric_normalized'],1.)

    def test_area_display_underflow_retains_exact_nonzero_denominator(self):
        tiny=math.nextafter(0.,1.)
        actual=fuzzy.degree_of_match([0.,0.,tiny],[0.,0.,tiny])
        self.assertTrue(actual['area_reporting_underflow'])
        self.assertEqual(actual['fact_area'],0.)
        self.assertEqual(Fraction(actual['exact_areas_if_underflow']['fact_area']),Fraction(tiny)/2)
        self.assertEqual(actual['fact_normalized'],1.)
        self.assertIsNone(fuzzy.degree_of_match([0.,0.,0.],[0.,0.,0.])['fact_normalized'])

    def test_overlap_symmetry_bounds_and_identical_sets_across_scales(self):
        rng=random.Random(931)
        for _ in range(75):
            center=rng.uniform(.02,.98);width=10**rng.uniform(-15,-2)
            first=[max(0,center-width),center,min(1,center+width)]
            center2=min(.99,max(.01,center+rng.uniform(-width,width)))
            second=[max(0,center2-width),center2,min(1,center2+width)]
            a=fuzzy.degree_of_match(first,second);b=fuzzy.degree_of_match(second,first)
            self.assertEqual(a['overlap_area'],b['overlap_area'])
            self.assertEqual(a['max_min'],b['max_min'])
            self.assertEqual(a['symmetric_normalized'],b['symmetric_normalized'])
            self.assertLessEqual(a['overlap_area'],min(a['fact_area'],a['set_area']))
            self.assertGreaterEqual(a['union_area'],max(a['fact_area'],a['set_area']))
            self.assertTrue(all(0<=a[key]<=1 for key in ('max_min','fact_normalized','set_normalized','symmetric_normalized')))
            self.assertEqual(fuzzy.degree_of_match(first,first)['symmetric_normalized'],1.)

    def test_monotone_rule_indices_do_not_prove_monotone_height_output(self):
        def grade(x):
            vectors={key:[fuzzy.degree_of_match([value]*3,s)['max_min'] for s in fuzzy.LINGUISTIC_SETS]
                     for key,value in [('A',x),('B',.11)]}
            return fuzzy.infer_hierarchy(vectors)['mark_normalized']
        # Counterexample retained as evidence for the dissertation limitation.
        # The inherited rule/matching method is not changed to force monotonicity.
        fuzzy.validate_rule_table(fuzzy.DEFAULT_RULE_TABLE)
        self.assertAlmostEqual(grade(.16),1/28)
        self.assertAlmostEqual(grade(.17),1/32)
        self.assertLess(grade(.17),grade(.16))


class DecimalConformalAuditTests(unittest.TestCase):
    def test_conformal_rank_is_independent_of_ambient_decimal_precision(self):
        reference=fuzzy.split_conformal_interval(.5,[.1,.2],1,.333)
        with localcontext() as context:
            context.prec=2
            actual=fuzzy.split_conformal_interval(.5,[.1,.2],1,.333)
        self.assertEqual(actual,reference)
        self.assertEqual(actual['rank'],3)
        self.assertTrue(actual['full_range'])
        self.assertEqual((actual['lower'],actual['upper']),(0.,1.))

    def test_conformal_integer_rank_and_empty_data_do_not_narrow_unsafely(self):
        self.assertEqual(fuzzy.split_conformal_interval(.5,[i/10 for i in range(1,10)],1,.7)['rank'],3)
        empty=fuzzy.split_conformal_interval(.5,[],1,.1)
        self.assertTrue(empty['full_range'])
        self.assertEqual((empty['lower'],empty['upper']),(0.,1.))

    def test_decimal_analytic_trace_ignores_ambient_rounding_and_inexact_trap(self):
        entries=[{'probabilities':[0,1,0,0,0]},{'probabilities':[0,1,0,0,0]},{'probabilities':[0,0,1,0,0]}]
        expected=engine._analytic_criterion(entries,1)
        with localcontext() as context:
            context.prec=2;context.rounding=ROUND_UP;context.traps[Inexact]=True
            actual=engine._analytic_criterion(entries,1)
        self.assertEqual(actual,expected)
        self.assertEqual(actual[-1],'0.'+'3'*50)


class ControllerAdmissionAuditTests(unittest.TestCase):
    @staticmethod
    def rerank_package(count):
        p=package()
        p['evidence']=[{**p['evidence'][0],'id':'e'+str(i)} for i in range(count)]
        p['retrieval']={'mode':'bm25','top_k':5,'candidate_k':count,
                        'reranker':{'mode':'ollama','model':'rerank:test','expected_digest':'b'*64}}
        p['evaluation']={'schema_version':1,'adaptive':{'enabled':False}}
        return p

    class CountingReranker:
        metadata={'model':'rerank:test','model_digest':'b'*64}
        def __init__(self):self.requests=0
        def rank(self,query,documents):
            # These fixtures are small plain strings: independent oracle is ceil(n/8).
            self.requests+=math.ceil(len(documents)/8)
            return {'scores':[{'id':doc['id'],'score':.9,'reason':'Synthetic bounded-call fixture.'} for doc in documents]}

    def test_all_reranker_batches_are_reserved_before_execution_and_replayed(self):
        p=self.rerank_package(9);provider=self.CountingReranker()
        result=engine.evaluate(p,ANSWER,reranker_provider=provider)
        self.assertIsNotNone(result['analytic_mark'],result['trace'].get('failure'))
        cost=result['trace']['adaptive']['costs']
        self.assertEqual(provider.requests,4)  # two criteria, two batches each
        self.assertEqual(cost['model_calls_reserved'],7)  # four reranker + three judge
        self.assertEqual(cost['output_tokens_reserved'],7*4096)
        self.assertEqual(next(row for row in cost['records'] if row['kind']=='reranking')['model_calls_reserved'],4)
        self.assertTrue(engine.replay(result)['matches'])
        self.assertEqual(provider.requests,4)

    def test_unaffordable_rerank_batch_pool_makes_no_reranker_call(self):
        p=self.rerank_package(41);provider=self.CountingReranker()
        result=engine.evaluate(p,ANSWER,reranker_provider=provider)
        self.assertEqual(provider.requests,0)
        self.assertIn('adaptive_budget_exhausted',result['flags'])
        self.assertIsNone(result['analytic_mark'])

    def test_oversized_single_reservation_has_explicit_budget_failure(self):
        cfg=adaptive.validate_evaluation_config(package())['adaptive']
        for calls,tokens in [(33,0),(1,32769)]:
            budget=adaptive.Budget(cfg)
            with self.assertRaises(adaptive.BudgetExceeded):budget.reserve('test',calls,tokens)
            self.assertEqual(budget.snapshot()['model_calls_reserved'],0)
            self.assertFalse(budget.records)

    def test_fallback_cannot_reuse_the_judge_digest(self):
        class Judge(VariableFixture):metadata={'name':'fixture','mode':'demo','model_digest':'2'*64}
        p=adaptive_package(verifier_fallback={'model':'second:1','expected_digest':'2'*64})
        p['semantic_verification']={'enabled':True,'model':'verifier:1','expected_digest':'1'*64}
        first=SemanticFixture('unknown');second=SemanticFixture('entailed','second:1','2'*64)
        result=engine.evaluate(p,ANSWER,provider=Judge([.5]),semantic_provider=first,fallback_semantic_provider=second)
        self.assertEqual((first.calls,second.calls),(1,0))
        self.assertIn('automated_scoring_stopped',result['flags'])
        self.assertIn('cannot reuse',result['trace']['failure'])

    def test_fallback_alias_of_same_model_is_not_a_distinct_verifier(self):
        p=adaptive_package(verifier_fallback={'model':'alias:1','expected_digest':'1'*64})
        p['semantic_verification']={'enabled':True,'model':'verifier:1','expected_digest':'1'*64}
        with self.assertRaisesRegex(ValueError,'separately pinned'):engine.validate_package(p)

    def test_one_view_does_not_manufacture_cross_view_stability(self):
        p=package();p['evaluation']={'schema_version':1,'views':[adaptive.DEFAULT_VIEWS[0]]}
        result=engine.evaluate(p,ANSWER)
        self.assertIsNotNone(result['analytic_mark'])
        self.assertIsNone(result['trace']['diagnostics']['cross_view_stability'])
        self.assertIsNone(result['trace']['diagnostics']['max_criterion_view_dispersion'])
        self.assertTrue(engine.replay(result)['matches'])

    def test_adaptive_one_view_adds_a_frozen_view_before_estimating_dispersion(self):
        p=adaptive_package();p['evaluation']['views']=[adaptive.DEFAULT_VIEWS[0]]
        provider=VariableFixture([.5]);result=engine.evaluate(p,ANSWER,provider)
        self.assertEqual(provider.calls,2)
        self.assertEqual(result['trace']['adaptive']['events'][0]['cause'],'insufficient_controlled_views')
        self.assertEqual(result['trace']['diagnostics']['cross_view_stability'],1.)
        self.assertTrue(engine.replay(result)['matches'])

    def test_incomplete_composite_still_rejects_invalid_observed_values(self):
        signals={'D':.5,'R':None,'G':.5,'S':.5,'margin':.5,'F':.5,'O':.1}
        for bad in [float('nan'),float('inf'),2,-.1,True]:
            with self.assertRaises(ValueError):adaptive.diagnostic_composite({**signals,'D':bad})
        self.assertEqual(adaptive.diagnostic_composite(signals)['missing'],['R'])


if __name__=='__main__':unittest.main()
