"""Reproducible synthetic numerical/workflow tests, not model validation."""
import copy,json,math,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from experiments.datasets import answer_hash,validate_raw,audit_partitions,grouped_split,write_new
from experiments.calibration_v14 import fit_observable_calibrator,predict_observable_calibrator,fit_frozen,apply_frozen
from experiments.predictors import OrdinalEncoder,LexicalBaseline,predict_rows,aggregate
from experiments.workflow import synthetic_demo,run_workflow,run_ablations,paired_compare
from experiments import metrics_v14 as m

class V14ExperimentTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.rows,cls.config=synthetic_demo(40,17)
    def test_raw_hash_is_checked_not_trusted(self):
        rows=copy.deepcopy(self.rows);rows[0]['answer_hash']='0'*64
        with self.assertRaisesRegex(ValueError,'does not match'):validate_raw(rows)
        self.assertEqual(answer_hash(' A\n B '),answer_hash('A B'))
    def test_student_and_exam_leakage_detected(self):
        for field in ('student_id','exam_id'):
            rows=copy.deepcopy(self.rows);rows[-1][field]=rows[0][field]
            self.assertFalse(audit_partitions(rows)['valid'])
    def test_near_duplicates_cannot_cross_splits(self):
        rows=copy.deepcopy(self.rows);rows[-1]['answer']=rows[0]['answer']+' extra';rows[-1].pop('answer_hash')
        self.assertFalse(audit_partitions(rows)['valid'])
    def test_grouped_partition_reproducible_and_holdout_safe(self):
        rows=copy.deepcopy(self.rows)
        for i,r in enumerate(rows):r.pop('split');r['question_id']='Q2' if i<5 else 'Q1'
        a,manifest=grouped_split(rows,holdout_question='Q2',seed=4)
        b,_=grouped_split(rows,holdout_question='Q2',seed=4)
        self.assertEqual(a,b);self.assertTrue(manifest['valid'])
        self.assertTrue(all(r['split']=='test' for r in a if r['question_id']=='Q2'))
    def test_connected_holdout_refuses_inadequate_design(self):
        rows=copy.deepcopy(self.rows)
        for r in rows:r['exam_id']='one_cohort'
        with self.assertRaisesRegex(ValueError,'insufficient'):grouped_split(rows,holdout_course='SYNTHETIC_C1')
    def test_ordinal_encoder_actually_learns_train_only(self):
        train=[r for r in self.rows if r['split']=='train'];model=OrdinalEncoder(train,seed=5,epochs=60,dimension=8)
        self.assertLess(model.asset['final_loss'],model.asset['initial_loss'])
        test=dict(self.rows[-1],answer='unique_test_only_token')
        p=model.predict(test);self.assertNotIn('unique_test_only_token',model.encoder.vocabulary)
        self.assertAlmostEqual(sum(p['class_probabilities']),1);self.assertTrue(all(v>=0 for v in p['class_probabilities']))
        self.assertTrue(0<=p['predicted']<=10)
        self.assertEqual(model.manifest(),OrdinalEncoder(train,seed=5,epochs=60,dimension=8).manifest())
    def test_lexical_zero_overlap_and_cosine_bounds(self):
        model=LexicalBaseline(self.rows[:10]);p=model.predict(dict(self.rows[-1],answer='xyznewtoken'))
        self.assertEqual(p['raw_confidence'],0);self.assertTrue(0<=p['predicted']<=10)
        self.assertLessEqual(model.predict(self.rows[0])['raw_confidence'],1)
    def test_isotonic_logistic_beta_composite(self):
        rows=[{'raw_dc':i/9,'cross_view_stability':(9-i)/9} for i in range(10)];labels=[0]*5+[1]*5
        for method in ('isotonic','logistic','beta','composite'):
            features=['raw_dc','cross_view_stability'] if method=='composite' else ['raw_dc']
            asset=fit_observable_calibrator(rows,labels,method,features)
            low=predict_observable_calibrator(asset,rows[0]);high=predict_observable_calibrator(asset,rows[-1])
            self.assertLess(low,high);self.assertIsNone(predict_observable_calibrator(asset,{}))
            tampered=copy.deepcopy(asset);tampered['n']+=1
            with self.assertRaisesRegex(ValueError,'altered'):predict_observable_calibrator(tampered,rows[0])
    def test_unknown_diagnostics_never_imputed(self):
        with self.assertRaisesRegex(ValueError,'unavailable'):fit_observable_calibrator([{'raw_dc':.2},{'raw_dc':.8}],[0,1],'composite',['raw_dc','semantic_grounding'])
        with self.assertRaisesRegex(ValueError,'forbidden'):fit_observable_calibrator([{},{}],[0,1],'logistic',['adjudicated'])
        with self.assertRaisesRegex(ValueError,'Both'):fit_observable_calibrator([{'raw_dc':.2},{'raw_dc':.8}],[1,1],'isotonic',['raw_dc'])
    def test_frozen_fit_does_not_use_test_labels(self):
        rows=[dict(r,predicted=r['adjudicated'] if i%2 else max(0,r['adjudicated']-3),raw_confidence=.2 if i%2==0 else .8,critical_error=int(i%7==0)) for i,r in enumerate(self.rows)]
        a=fit_frozen(rows);changed=copy.deepcopy(rows)
        for r in changed:
            if r['split']=='test':r['adjudicated']=10-r['adjudicated']
        self.assertEqual(a,fit_frozen(changed));result=apply_frozen(rows[-1],a)
        self.assertTrue(result['interval_low']<=result['predicted']<=result['interval_high'])
    def test_metric_identities(self):
        self.assertAlmostEqual(m.icc([1,2,4,8],[1,2,4,8]),1)
        self.assertIsNone(m.icc([2,2],[2,2]));self.assertEqual(m.bland_altman([1,2,3],[1,2,3])['bias'],0)
        c=m.classification_metrics([0,1,1],[0,1,1]);self.assertEqual(c['macro_f1'],1);self.assertEqual(c['balanced_accuracy'],1)
        self.assertAlmostEqual(m.retrieval_metrics(['a','b'],{'a':3,'b':2},2)['ndcg_at_k'],1)
        self.assertIsNone(m.retrieval_metrics(['a'],{},2)['recall_at_k'])
        c=m.criterion_agreement([{'question_id':'Q','criterion_gold':{'C':3,'D':2},'engine':{'criteria':[{'id':'C','normalized_mean':.75}]}}])
        self.assertEqual(c['exact_accuracy'],1);self.assertEqual(c['missing_prediction_n'],1)
    def test_ties_not_split_and_undefined_preserved(self):
        result=m.adaptive_reliability([.4]*30,[0,1]*15,10);self.assertEqual(len(result['bins']),1)
        self.assertAlmostEqual(result['ece_equal_mass_ties_preserved'],.1)
        self.assertIsNone(m.calibration_diagnostic([.5]*4,[0,0,1,1])['slope'])
    def test_statistics_exact_known_cases(self):
        self.assertAlmostEqual(m.paired_permutation({'a':[1],'b':[1],'c':[1]})['p_value'],.25)
        self.assertEqual(m.mcnemar([1]*5,[0]*5)['p_value'],.0625)
        h=m.holm({'a':.01,'b':.04,'c':.03})['adjusted'];self.assertEqual(h,{'a':.03,'c':.06,'b':.06})
        self.assertAlmostEqual(m.risk_upper_bound(0,10),1-.05**.1)
    def test_risk_gate_missing_label_cannot_pass(self):
        rows=[{'student_id':'S'+str(i),'calibrated_probability':.99,'acceptable_event':1} for i in range(100)]
        self.assertTrue(m.risk_gate(rows,.9)['passes']);rows[0]['acceptable_event']=None
        self.assertFalse(m.risk_gate(rows,.9)['passes'])
    def test_synthetic_cannot_grade_real_participants(self):
        rows=copy.deepcopy(self.rows);rows[0]['student_id']='REAL_PERSON'
        with self.assertRaisesRegex(ValueError,'Synthetic fixtures'):predict_rows(rows,self.config)
    def test_provider_failure_retained_in_denominator(self):
        cfg=copy.deepcopy(self.config);cfg['methods']=['B2'];cfg['packages']={}
        predictions,_=predict_rows(self.rows,cfg)
        self.assertEqual(len(predictions),len(self.rows));self.assertTrue(all(r['prediction_status']=='failed' and r['predicted'] is None for r in predictions))
    def test_undefined_area_match_is_abstention_not_false_number(self):
        cfg=copy.deepcopy(self.config);cfg['methods']=['B6'];cfg['method_options']={'B6':{'fuzzy':{'dm_variant':'fact_normalized'}}}
        predictions,_=predict_rows(self.rows[:2],cfg)
        self.assertTrue(all(r['prediction_status']=='abstained' and r['predicted'] is None for r in predictions))
        self.assertTrue(all('numerical_dm_undefined' in r['engine']['flags'] for r in predictions))
    def test_aggregation_methods_are_executed_and_distinct(self):
        result={'analytic_mark':5,'fuzzy_mark':5,'criteria':[{'max_mark':10,'view_values':[.25,.75,.75]}],'trace':{'fuzzy':{'beta':[1,0,0,0,0]}}}
        self.assertEqual(aggregate(result,'majority'),7.5)
        result['criteria'][0]['view_values']=[0,0,0]
        self.assertEqual(aggregate(result,'sugeno'),0)
        self.assertGreater(aggregate(result,'mamdani'),0);self.assertLess(aggregate(result,'mamdani'),1)
    def test_paired_reference_mismatch_rejected(self):
        a=[dict(r,predicted=4) for r in self.rows];b=copy.deepcopy(a);b[-1]['adjudicated']=9.123
        with self.assertRaisesRegex(ValueError,'references'):paired_compare(a,b)
    def test_complete_synthetic_workflow(self):
        output=run_workflow(self.rows,self.config)
        self.assertEqual(set(output),{'predictions','metrics','manifest','artifacts'})
        self.assertEqual(len(output['predictions']),320);self.assertEqual(output['manifest']['failed_predictions'],0)
        self.assertFalse(output['manifest']['operational_authorization']);self.assertEqual(output['manifest']['origin'],'SYNTHETIC_DEMONSTRATION')
        self.assertIn('pretrained_v14.py',output['manifest']['source_provenance']['files_sha256']);self.assertIn('no_context_v14.py',output['manifest']['source_provenance']['files_sha256'])
        self.assertEqual(output['metrics']['methods']['B0']['human_human']['critical_label_n'],0)
        self.assertTrue(all(not r['research_route']['auto_release'] for r in output['predictions']))
        json.dumps(output,allow_nan=False)
    def test_ablation_actually_changes_execution_manifest(self):
        cfg=copy.deepcopy(self.config);cfg['methods']=['B6'];cfg['ablations']=[{'name':'one','method':'B6','options':{'evaluation':{'views':['criterion-first-v1']}}},{'name':'three','method':'B6','options':{}}]
        result=run_workflow(self.rows,cfg);a=[r for r in result['predictions'] if r['ablation']=='one'][0];b=[r for r in result['predictions'] if r['ablation']=='three'][0]
        self.assertNotEqual(a['package_sha256'],b['package_sha256'])
        self.assertEqual(len(a['engine']['trace']['judge_runs']),1);self.assertEqual(len(b['engine']['trace']['judge_runs']),3)
    def test_matched_no_context_keeps_views_fusion_and_never_invents_evidence(self):
        from experiments.ablation_catalog import recipes
        cfg=copy.deepcopy(self.config);cfg['ablations']=recipes(1)
        result=run_workflow(self.rows,cfg)
        a=[r for r in result['predictions'] if r['ablation']=='matched_with_context'][0]
        b=[r for r in result['predictions'] if r['ablation']=='matched_no_context'][0]
        self.assertEqual(a['predicted'],b['predicted']) # lexical fixture ignores context by design
        self.assertEqual([r['view'] for r in a['engine']['trace']['judge_runs']],[r['view'] for r in b['engine']['trace']['judge_runs']])
        self.assertEqual(a['engine']['trace']['dimensions'],b['engine']['trace']['dimensions'])
        self.assertTrue(all(not c['evidence'] for run in b['engine']['trace']['judge_runs'] for c in run['observation']['criteria']))
        self.assertIsNone(b['engine']['trace']['diagnostics']['semantic_grounding'])
        from certigrade.engine import evaluate,DemoProvider
        package=copy.deepcopy(self.config['packages']['SYNTHETIC_Q1']);package['evidence']=[]
        self.assertIsNone(evaluate(package,self.rows[0]['answer'],DemoProvider())['analytic_mark'])
    def test_raw_comparator_keeps_probability_unavailable(self):
        cfg=copy.deepcopy(self.config);cfg['methods']=['B6'];cfg['calibration']={'method':'raw'}
        result=run_workflow(self.rows,cfg)
        self.assertTrue(all(r['calibrated_probability'] is None and r['selection_score']==r['raw_confidence'] for r in result['predictions']))
        self.assertTrue(all(r['selection_score_kind']=='uncalibrated_raw_diagnostic' and not r['research_route']['auto_release'] for r in result['predictions']))
        self.assertEqual(result['metrics']['methods']['B6']['calibrated_probability']['n'],0)
        self.assertGreater(result['metrics']['methods']['B6']['selection_metrics']['n'],0)
    def test_outputs_never_overwrite(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'x.json';write_new(p,{'x':1})
            with self.assertRaises(FileExistsError):write_new(p,{'x':2})

if __name__=='__main__':unittest.main()
