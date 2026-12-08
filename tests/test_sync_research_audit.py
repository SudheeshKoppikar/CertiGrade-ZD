"""Regression checks for the dissertation/source synchronization audit.

These analytical fixtures test contracts and arithmetic, not real-model accuracy.
"""
import copy
from decimal import localcontext
import unittest
from unittest.mock import patch

from experiments.datasets import answer_hash, audit_partitions, validate_raw
from experiments.run import conformal_quantile
from experiments.calibration_v14 import fit_frozen, apply_frozen
from experiments.metrics_v14 import calibration_diagnostic
from experiments.predictors import LexicalBaseline, OrdinalEncoder, predict_rows
from experiments.workflow import synthetic_demo, fixed_coverage, ranked_selection, paired_compare, run_ablations


class SyncResearchAuditTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows, cls.config = synthetic_demo(40, 17)

    def calibration_rows(self):
        return [dict(r, method='B0', predicted=r['adjudicated'] if i % 2 else max(0, r['adjudicated']-3),
                     raw_confidence=.8 if i % 2 else .2, critical_error=int(i % 7 == 0))
                for i, r in enumerate(copy.deepcopy(self.rows))]

    def test_raw_rows_cannot_supply_runner_diagnostics(self):
        for field, value in [('semantic_grounding', 1.), ('raw_dc', .99), ('engine', {}), ('class_probabilities', [1.])]:
            with self.subTest(field=field):
                rows = copy.deepcopy(self.rows); rows[0][field] = value
                with self.assertRaisesRegex(ValueError, 'runner|prediction|reserved'):
                    validate_raw(rows)

    def test_identifier_and_annotation_validation(self):
        for field, value in [('student_id', ' S1'), ('exam_id', 'E\n1'), ('critical_errors', {'': 0})]:
            rows = copy.deepcopy(self.rows); rows[0][field] = value
            with self.assertRaises(ValueError): validate_raw(rows)

    def test_near_duplicate_threshold_validation(self):
        for value in [True, float('nan'), 0, 1.01]:
            with self.assertRaises(ValueError): audit_partitions(self.rows, value)

    def test_holdout_design_must_exist_and_be_single_dimension(self):
        with self.assertRaises(ValueError): audit_partitions(self.rows, holdout_question='missing')
        with self.assertRaises(ValueError): audit_partitions(self.rows, holdout_question='SYNTHETIC_Q1', holdout_course='SYNTHETIC_C1')

    def test_conformal_rank_ignores_decimal_context(self):
        with localcontext() as context:
            context.prec = 2
            result = conformal_quantile([.1, .2], .333)
        self.assertEqual(result['k'], 3)
        self.assertEqual(result['q'], 1.)
        self.assertEqual(conformal_quantile([.1]*9, .1)['k'], 9)

    def test_complete_and_quasi_separation_are_undefined(self):
        for probabilities, outcomes in [([.1,.2,.8,.9],[0,0,1,1]), ([.1,.2,.8,.9],[1,1,0,0]), ([.1,.5,.5,.9],[0,0,1,1])]:
            result = calibration_diagnostic(probabilities, outcomes)
            self.assertIsNone(result['slope']); self.assertIn('separation', result['reason'])

    def test_overlapping_logistic_diagnostic_has_finite_fit(self):
        result = calibration_diagnostic([.1,.3,.5,.7,.9], [0,1,0,1,1])
        self.assertIsNotNone(result['slope'])

    def selection_rows(self):
        return [dict(r, selection_score=.95-i*.1, acceptable_event=i%2, predicted=r['adjudicated'])
                for i, r in enumerate(copy.deepcopy(self.rows[-4:]))]

    def test_missing_outcome_never_changes_selected_students(self):
        rows = self.selection_rows(); original = fixed_coverage(rows, .5, {})
        rows[0]['acceptable_event'] = None
        changed = fixed_coverage(rows, .5, {})
        self.assertEqual(original['selected_keys_sha256'], changed['selected_keys_sha256'])
        self.assertEqual(changed['selected_answer_n'], 2)
        self.assertEqual(changed['selected_unlabelled_n'], 1)

    def test_full_cohort_aurc_withheld_on_missing_score_or_label(self):
        rows = self.selection_rows()
        self.assertIsNotNone(ranked_selection(rows)[1]['aurc_tie_group_right_step'])
        rows[0]['acceptable_event'] = None
        self.assertIsNone(ranked_selection(rows)[1]['aurc_tie_group_right_step'])
        self.assertEqual(ranked_selection(rows)[1]['risk_coverage'][0]['accepted_n'], 1)
        self.assertEqual(ranked_selection(rows)[1]['risk_coverage'][0]['unlabelled_n'], 1)
        rows[0]['acceptable_event'] = 0; rows[0]['selection_score'] = None
        self.assertIsNone(ranked_selection(rows)[1]['aurc_tie_group_right_step'])

    def test_fixed_coverage_does_not_split_ties(self):
        rows = self.selection_rows(); rows[1]['selection_score'] = rows[0]['selection_score']
        self.assertEqual(fixed_coverage(rows, .25, {})['selected_answer_n'], 0)
        with self.assertRaises(ValueError): fixed_coverage(rows, float('nan'), {})

    def test_mcnemar_retains_missing_answers_in_student_completeness(self):
        rows = self.calibration_rows()[-4:]
        for i, row in enumerate(rows):
            row['student_id'] = 'student'+str(i//2); row['question_id'] = 'Q'+str(i%2)
        other = copy.deepcopy(rows)
        other[1]['predicted'] = None; other[3]['predicted'] = None
        result = paired_compare(rows, other, repetitions=100)
        self.assertEqual(result['paired_n'], 2)
        self.assertEqual(result['mcnemar_complete_students'], 0)
        self.assertEqual(result['mcnemar_incomplete_students'], 2)
        self.assertIsNone(result['mcnemar_student_all_acceptable']['p_value'])

    def test_duplicate_paired_key_rejected(self):
        rows = self.calibration_rows()[-2:]; rows.append(copy.deepcopy(rows[0]))
        with self.assertRaisesRegex(ValueError, 'Duplicate'): paired_compare(rows, rows)

    def test_direct_trainable_constructors_reject_test_rows(self):
        for constructor in (LexicalBaseline, OrdinalEncoder):
            with self.assertRaisesRegex(ValueError, 'TRAIN'): constructor(self.rows[-2:])

    def test_nonfinite_predictor_output_is_retained_as_failure(self):
        cfg = copy.deepcopy(self.config); cfg['methods'] = ['B0']
        with patch.object(LexicalBaseline, 'predict', return_value={'predicted':float('nan'), 'raw_confidence':.8}):
            rows, _ = predict_rows(self.rows, cfg)
        self.assertEqual(len(rows), len(self.rows))
        self.assertTrue(all(r['prediction_status']=='failed' and r['predicted'] is None for r in rows))

    def test_unimplemented_direct_prompt_options_rejected(self):
        cfg = copy.deepcopy(self.config); cfg.update(methods=['B2'], method_options={'B2':{'aggregation':'mean'}})
        with self.assertRaisesRegex(ValueError, 'do not implement'): predict_rows(self.rows, cfg)

    def test_ablation_preserves_base_options_and_requires_variant_labels(self):
        cfg = copy.deepcopy(self.config); cfg['methods']=['B6']
        cfg['method_options']={'B6':{'evaluation':{'views':['criterion-first-v1']}, 'fuzzy':{'cnfn_method':'exact_bootstrap'}}}
        rows = copy.deepcopy(self.rows)
        for row in rows: row['critical_errors']['B6@point'] = 1
        recipes=[{'name':'point','method':'B6','options':{'fuzzy':{'cnfn_method':'point'}}}]
        result=run_ablations(rows,cfg,recipes)['runs']['point']
        first=result['predictions'][0]
        self.assertEqual(len(first['engine']['trace']['judge_runs']),1)
        self.assertEqual(first['critical_label_key'],'B6@point'); self.assertEqual(first['critical_error'],1)
        for row in rows: row['critical_errors'].pop('B6@point')
        missing=run_ablations(rows,cfg,recipes)['runs']['point']
        self.assertTrue(all(r['critical_error'] is None for r in missing['predictions']))
        self.assertFalse(missing['artifacts']['frozen_calibration']['B6']['available'])

    def test_calibration_only_ablation_keeps_prediction_label(self):
        cfg=copy.deepcopy(self.config); cfg['methods']=['B6']
        result=run_ablations(self.rows,cfg,[{'name':'raw','method':'B6','options':{},'calibration':{'method':'raw'}}])['runs']['raw']
        self.assertTrue(all(r['critical_label_key']=='B6' for r in result['predictions']))

    def test_frozen_fit_rejects_cross_partition_leakage(self):
        rows = self.calibration_rows(); cal=next(r for r in rows if r['split']=='calibration')
        rows[-1]['student_id']=cal['student_id']
        with self.assertRaisesRegex(ValueError, 'leakage'): fit_frozen(rows)

    def test_freeze_carries_actual_near_duplicate_threshold(self):
        self.assertEqual(fit_frozen(self.calibration_rows(),near_threshold=1.)['near_duplicate_threshold'],1.)

    def test_apply_freeze_rejects_reused_student_exam_or_answer(self):
        rows=self.calibration_rows(); frozen=fit_frozen(rows); cal=next(r for r in rows if r['split']=='calibration')
        for field in ('student_id','exam_id','answer'):
            row=copy.deepcopy(rows[-1]); row[field]=cal[field]
            if field=='answer': row['answer_hash']=answer_hash(row['answer'])
            with self.subTest(field=field):
                with self.assertRaisesRegex(ValueError, 'reused'): apply_frozen(row,frozen)

    def test_freeze_binds_predictor_and_question_version(self):
        rows=self.calibration_rows()
        for row in rows: row['package_sha256']='original'
        frozen=fit_frozen(rows)
        for field,value in [('method','B1'),('aggregation','mean'),('trained_model_sha256','other'),('package_sha256','new')]:
            row=copy.deepcopy(rows[-1]); row[field]=value
            with self.subTest(field=field):
                with self.assertRaisesRegex(ValueError,'different predictor|version changed'): apply_frozen(row,frozen)
        next(r for r in rows if r['split']=='calibration')['method']='B1'
        with self.assertRaisesRegex(ValueError,'mix predictor'): fit_frozen(rows)

    def test_frozen_asset_cannot_cross_same_package_context_ablation(self):
        cfg=copy.deepcopy(self.config);cfg['methods']=['B6']
        original,_=predict_rows(self.rows,cfg);frozen=fit_frozen(original)
        cfg['method_options']['B6']={'no_context':True}
        changed,_=predict_rows(self.rows,cfg)
        self.assertEqual(original[-1]['package_sha256'],changed[-1]['package_sha256'])
        self.assertNotEqual(original[-1]['predictor_config_sha256'],changed[-1]['predictor_config_sha256'])
        with self.assertRaisesRegex(ValueError,'different predictor'):apply_frozen(changed[-1],frozen)


if __name__=='__main__': unittest.main()
