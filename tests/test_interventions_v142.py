"""Paired intervention contracts; artificial fixtures are not accuracy evidence."""
import contextlib
import copy
import io
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from certigrade import engine
from experiments.datasets import sha
from experiments.interventions_v142 import (
    INTERVENTIONS, _summary, main, run_intervention_audit, validate_intervention_options,
    verify_intervention_artifact,
)


def fixture():
    package = {
        'question': 'Explain alpha and beta', 'max_mark': 10,
        'exam_date': '2026-09-01',
        'criteria': [{'id': 'c1', 'label': 'alpha beta', 'concepts': ['alpha', 'beta'],
                      'max_mark': 10, 'dimension': 'accuracy',
                      'source_anchors': [{'evidence_id': 'a', 'start': 0, 'end': 5}]}],
        'evidence': [
            {'id': 'a', 'title': 'Alpha', 'text': 'alpha', 'effective_date': '2026-01-01'},
            {'id': 'b', 'title': 'Beta', 'text': 'beta', 'effective_date': '2026-01-01'},
        ],
        'fuzzy': {'teacher_approved': True},
    }
    texts = ['orange clouds training sample', 'tall trees development example',
             'quiet river calibration sentence', 'alpha beta approved explanation']
    rows = [{
        'student_id': f'SYNTHETIC_{i}', 'question_id': 'Q1', 'exam_id': f'EXAM_{i}',
        'course_id': 'C1', 'answer': answer, 'max_mark': 10,
        'human1': 8, 'human2': 7, 'adjudicated': 7.5, 'split': split,
    } for i, (answer, split) in enumerate(zip(texts, ('train', 'development', 'calibration', 'test')))]
    config = {
        'packages': {'Q1': package}, 'provider': 'synthetic', 'seed': 17, 'methods': ['B7'],
        'policy': {'pass_percent': 40, 'grade_thresholds': [40, 60, 80], 'tolerance': 1},
        'intervention_audit': {'interventions': list(INTERVENTIONS)},
    }
    return rows, config


class PairedInterventionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows, cls.config = fixture()
        cls.result = run_intervention_audit(cls.rows, cls.config)

    def one(self, intervention):
        return next(p for p in self.result['artifacts']['intervention_pairs'] if p['intervention'] == intervention)

    def test_executes_test_only_and_keeps_every_pair(self):
        self.assertEqual(len(self.result['predictions']), 12)
        self.assertEqual(len(self.result['artifacts']['intervention_pairs']), 6)
        self.assertEqual({r['split'] for r in self.result['predictions']}, {'test'})
        self.assertEqual({r['student_id'] for r in self.result['predictions']}, {'SYNTHETIC_3'})

    def test_all_arm_inputs_differ_only_in_enabled_flag(self):
        for pair in self.result['artifacts']['intervention_pairs']:
            records = {r['method']: r for r in self.result['predictions'] if r['pair_id'] == pair['pair_id']}
            a, b = [copy.deepcopy(records[m]['engine']['trace']['input']) for m in ('FIXED', 'CAUSE_AWARE')]
            self.assertFalse(a['package']['evaluation']['adaptive']['enabled'])
            self.assertTrue(b['package']['evaluation']['adaptive']['enabled'])
            b['package']['evaluation']['adaptive']['enabled'] = False
            self.assertEqual(a, b)
            self.assertEqual(records['FIXED']['source_snapshot_sha256'], records['CAUSE_AWARE']['source_snapshot_sha256'])

    def test_restricted_retrieval_resolves_declared_diagnostic(self):
        pair = self.one('restricted_top_k')
        self.assertTrue(pair['fixed_deficiency_present'])
        self.assertFalse(pair['cause_aware_deficiency_present'])
        self.assertTrue(pair['diagnostic_resolved'])
        self.assertEqual(pair['added_model_calls_reserved'], 0)  # BM25 is not a model call.
        self.assertEqual(pair['cause_aware_actions'][0]['operation'], 'retrieval_expansion')

    def test_missing_sources_fail_closed_with_zero_judge_calls(self):
        for kind in ('no_authorized_evidence', 'future_dated_sources'):
            pair = self.one(kind)
            self.assertTrue(pair['expected_block'])
            self.assertIsNone(pair['fixed_mark'])
            self.assertIsNone(pair['cause_aware_mark'])
            self.assertEqual(pair['fixed_model_calls_reserved'], 0)
            self.assertEqual(pair['cause_aware_model_calls_reserved'], 0)
            self.assertEqual(pair['provenance_escape_count'], 0)
            self.assertIsNone(pair['diagnostic_resolved'])

    def test_dispersion_fixture_runs_real_bounded_controller(self):
        pair = self.one('fixture_view_disagreement')
        self.assertTrue(pair['diagnostic_resolved'])
        self.assertEqual(pair['added_model_calls_reserved'], 1)
        self.assertIn('adaptive_view_added', pair['cause_aware_flags'])
        self.assertEqual(pair['execution_origin'], 'SYNTHETIC_INJECTED_CONTRACT_FIXTURE')

    def test_semantic_fixture_runs_separately_pinned_fallback(self):
        pair = self.one('fixture_verifier_unknown')
        self.assertIsNone(pair['fixed_mark'])
        self.assertIsNotNone(pair['cause_aware_mark'])
        self.assertTrue(pair['diagnostic_resolved'])
        self.assertEqual(pair['added_model_calls_reserved'], 1)
        self.assertIn('adaptive_verifier_retried', pair['cause_aware_flags'])
        records = [r for r in self.result['predictions'] if r['pair_id'] == pair['pair_id']]
        self.assertTrue(all(r['calibrated_probability'] is None for r in records))

    def test_no_intervention_has_no_invented_repair_endpoint(self):
        pair = self.one('none')
        self.assertIsNone(pair['diagnostic_resolved'])
        metrics = self.result['metrics']['interventions']['none']
        self.assertIsNone(metrics['diagnostic_resolution_rate'])
        self.assertEqual(metrics['diagnostic_evaluable_pairs'], 0)

    def test_actual_tokens_not_imputed_from_reservations(self):
        for row in self.result['predictions']:
            if row['model_calls_reserved']:
                self.assertIsNone(row['actual_input_tokens'])
                self.assertIsNone(row['actual_output_tokens'])
            else:
                self.assertEqual(row['actual_input_tokens'], 0)
                self.assertEqual(row['actual_output_tokens'], 0)

    def test_no_calibrated_stopping_matched_risk_or_release(self):
        self.assertFalse(self.result['metrics']['calibrated_online_stopping'])
        self.assertIsNone(self.result['metrics']['matched_risk_cost_reduction'])
        self.assertFalse(self.result['manifest']['operational_authorization'])
        self.assertTrue(all(not r['operational_authorization'] for r in self.result['predictions']))
        self.assertEqual({r['route'] for r in self.result['predictions']}, {'FULL_REVIEW'})

    def test_no_mutation_of_caller_records_or_approved_package(self):
        rows, config = fixture()
        expected = copy.deepcopy((rows, config))
        run_intervention_audit(rows, config)
        self.assertEqual((rows, config), expected)

    def test_every_result_hash_and_manifest_verifies(self):
        self.assertEqual(verify_intervention_artifact(self.result), {'valid': True, 'pairs': 6, 'arms': 12, 'operational_authorization': False})
        manifest = self.result['manifest']
        self.assertEqual(manifest['actual_model_calls_reserved'], sum(r['model_calls_reserved'] for r in self.result['predictions']))
        self.assertLessEqual(manifest['actual_model_calls_reserved'], manifest['protocol']['worst_case_model_calls_reserved'])

    def test_native_engine_replay_on_complete_generated_judge_traces(self):
        for row in self.result['predictions']:
            with self.subTest(intervention=row['intervention'], method=row['method']):
                replay = engine.replay(row['engine'])
                if row['engine']['trace']['judge_runs']:
                    self.assertTrue(replay['matches'])
                else:
                    self.assertFalse(replay['replayable'])
                    self.assertIsNone(replay['matches'])

    def test_pre_judge_source_guards_reproduce_without_provider_calls(self):
        for row in self.result['predictions']:
            if row['engine']['trace']['judge_runs']:
                continue
            saved = row['engine']['trace']['input']
            with patch.object(engine.DemoProvider, 'judge', side_effect=AssertionError('No judge may run')) as judge:
                again = engine.evaluate(saved['package'], saved['answer'], engine.DemoProvider(), saved['seed'])
            self.assertEqual(judge.call_count, 0)
            self.assertEqual(again['flags'], row['engine']['flags'])
            self.assertEqual(again['trace']['retrieval'], row['engine']['trace']['retrieval'])
            self.assertIsNone(again['analytic_mark'])
            self.assertIsNone(again['fuzzy_mark'])

    def test_future_dates_preserve_text_and_remove_conflicting_end(self):
        rows, config = fixture()
        original = config['packages']['Q1']['evidence'][0]
        original['effective_until'] = '2026-09-01'
        config['intervention_audit']['interventions'] = ['future_dated_sources']
        result = run_intervention_audit(rows, config)
        source = result['predictions'][0]['engine']['trace']['input']['package']['evidence'][0]
        self.assertEqual(source['effective_date'], '2026-09-02')
        self.assertEqual(source['text'], original['text'])
        self.assertNotIn('effective_until', source)

    def test_missing_evidence_removes_dangling_anchors_only_in_copy(self):
        row = next(r for r in self.result['predictions'] if r['intervention'] == 'no_authorized_evidence')
        self.assertEqual(row['engine']['trace']['input']['package']['criteria'][0]['source_anchors'], [])
        self.assertEqual(len(self.config['packages']['Q1']['criteria'][0]['source_anchors']), 1)

    def test_labels_cannot_change_judge_outputs_or_controls(self):
        rows, config = fixture()
        config['intervention_audit']['interventions'] = ['fixture_view_disagreement']
        a = run_intervention_audit(rows, config)
        rows[-1].update(human1=0, human2=0, adjudicated=0)
        b = run_intervention_audit(rows, config)
        for x, y in zip(a['predictions'], b['predictions']):
            self.assertEqual(x['engine']['trace']['judge_runs'], y['engine']['trace']['judge_runs'])
            self.assertEqual(x['engine']['trace']['input'], y['engine']['trace']['input'])
            self.assertEqual(x['predicted'], y['predicted'])

    def test_missing_expert_labels_withhold_error_comparison(self):
        rows, config = fixture()
        rows[-1]['human2'] = None
        result = run_intervention_audit(rows, config)
        for metrics in result['metrics']['interventions'].values():
            self.assertEqual(metrics['paired_double_marked_scored_n'], 0)
            self.assertIsNone(metrics['fixed_mae_per_10'])
            self.assertIsNone(metrics['cause_aware_mae_per_10'])

    def test_remaining_dispersion_reports_extra_calls_without_resolution(self):
        rows, config = fixture()
        config['intervention_audit'].update(interventions=['fixture_view_disagreement'], dispersion_threshold=.01)
        result = run_intervention_audit(rows, config)
        summary = result['metrics']['interventions']['fixture_view_disagreement']
        self.assertEqual(summary['diagnostic_resolution_rate'], 0)
        self.assertEqual(summary['extra_reserved_calls_without_diagnostic_resolution_pairs'], 1)
        self.assertEqual(summary['extra_reserved_calls_without_diagnostic_resolution'], 2)

    def test_equal_arm_caps_stop_adaptive_without_overrun(self):
        rows, config = fixture()
        config['intervention_audit'].update(interventions=['fixture_view_disagreement'], max_total_calls=3, max_output_tokens=12288)
        result = run_intervention_audit(rows, config)
        cause = next(r for r in result['predictions'] if r['method'] == 'CAUSE_AWARE')
        self.assertIsNone(cause['predicted'])
        self.assertEqual(cause['model_calls_reserved'], 3)
        self.assertEqual(cause['output_tokens_reserved'], 12288)
        self.assertIn('adaptive_budget_exhausted', cause['engine']['flags'])

    def test_no_extra_views_option_is_respected(self):
        rows, config = fixture()
        config['intervention_audit'].update(interventions=['fixture_view_disagreement'], max_extra_views=0)
        result = run_intervention_audit(rows, config)
        pair = result['artifacts']['intervention_pairs'][0]
        self.assertFalse(pair['diagnostic_resolved'])
        self.assertEqual(pair['added_model_calls_reserved'], 0)

    def test_arm_order_is_reproducible_and_both_orders_occur(self):
        orders = [p['execution_order'] for p in self.result['artifacts']['intervention_pairs']]
        repeated = run_intervention_audit(self.rows, self.config)
        self.assertEqual(orders, [p['execution_order'] for p in repeated['artifacts']['intervention_pairs']])
        self.assertEqual(len({tuple(v) for v in orders}), 2)

    def assert_preflight_rejects(self, rows, config, expression=None):
        with patch('experiments.interventions_v142.engine.evaluate', side_effect=AssertionError('Inference must not start')):
            with self.assertRaisesRegex(ValueError, expression or '.'):
                run_intervention_audit(rows, config)

    def test_bad_options_all_fail_before_inference(self):
        cases = [
            {'interventions': []}, {'interventions': ['none', 'none']}, {'interventions': ['invented']},
            {'max_cases': True}, {'max_extra_views': 3}, {'max_total_calls': 2},
            {'max_output_tokens': 100}, {'minimum_lexical_coverage': float('nan')},
            {'dispersion_threshold': 2}, {'unexpected': True},
        ]
        for option in cases:
            rows, config = fixture()
            config['intervention_audit'].update(option)
            with self.subTest(option=option):
                self.assert_preflight_rejects(rows, config)

    def test_whole_run_call_cap_prevents_partial_execution(self):
        rows, config = fixture()
        config['intervention_audit']['max_run_model_calls'] = 6
        self.assert_preflight_rejects(rows, config, 'whole-run')

    def test_whole_run_output_cap_prevents_partial_execution(self):
        rows, config = fixture()
        config['intervention_audit']['max_run_output_tokens'] = 24576
        self.assert_preflight_rejects(rows, config, 'whole-run')

    def test_case_count_limit_rejects_instead_of_truncating(self):
        rows, config = fixture()
        config['intervention_audit']['max_cases'] = 1
        self.assert_preflight_rejects(rows, config, 'max_cases')

    def test_unknown_config_and_wrong_methods_rejected(self):
        for key, value in [('calibration', {}), ('methods', ['B0']), ('provider', 'demo'), ('seed', True)]:
            rows, config = fixture()
            config[key] = value
            with self.subTest(key=key):
                self.assert_preflight_rejects(rows, config)

    def test_all_raw_rows_require_synthetic_identifiers(self):
        rows, config = fixture()
        rows[0]['student_id'] = 'REAL_PERSON'
        self.assert_preflight_rejects(rows, config, 'SYNTHETIC_')

    def test_injected_fixture_rejected_for_live_provider(self):
        rows, config = fixture()
        config['provider'] = 'ollama'
        config['provider_config'] = {'model': 'pinned', 'expected_digest': 'a' * 64}
        self.assert_preflight_rejects(rows, config, 'forbidden')

    def test_unpinned_live_provider_rejected(self):
        rows, config = fixture()
        config['intervention_audit']['interventions'] = ['none']
        config['provider'] = 'ollama'
        self.assert_preflight_rejects(rows, config, 'frozen model')

    def test_synthetic_packages_cannot_trigger_live_semantic_endpoint(self):
        rows, config = fixture()
        config['packages']['Q1']['semantic_verification'] = {'enabled': True, 'model': 'real', 'expected_digest': 'a' * 64}
        self.assert_preflight_rejects(rows, config, 'external model')

    def test_maximum_mismatch_rejected_before_any_arm(self):
        rows, config = fixture()
        rows[-1]['max_mark'] = 20
        self.assert_preflight_rejects(rows, config, 'maximum differs')

    def test_missing_and_invalid_package_rejected_before_any_arm(self):
        for mutation in ('missing', 'invalid'):
            rows, config = fixture()
            if mutation == 'missing':
                config['packages'] = {}
            else:
                config['packages']['Q1']['criteria'][0]['max_mark'] = 1
            with self.subTest(mutation=mutation):
                self.assert_preflight_rejects(rows, config)

    def test_cross_partition_student_exam_and_duplicate_leakage_rejected(self):
        for key in ('student_id', 'exam_id', 'answer'):
            rows, config = fixture()
            rows[-1][key] = rows[0][key]
            with self.subTest(key=key):
                self.assert_preflight_rejects(rows, config, 'leakage-separated')

    def test_every_partition_must_be_nonempty(self):
        rows, config = fixture()
        rows[0]['split'] = 'development'
        self.assert_preflight_rejects(rows, config, 'nonempty')

    def test_bad_policy_is_not_silently_accepted(self):
        rows, config = fixture()
        config['policy']['tolerance'] = -1
        self.assert_preflight_rejects(rows, config)

    def test_live_provider_initialization_failure_retained_without_fallback(self):
        rows, config = fixture()
        config['provider'] = 'ollama'
        config['provider_config'] = {'model': 'test', 'expected_digest': 'a' * 64}
        config['intervention_audit']['interventions'] = ['none']
        with patch('experiments.interventions_v142.pinned_provider', side_effect=ValueError('pin differs')) as provider:
            result = run_intervention_audit(rows, config)
        self.assertEqual(provider.call_count, 2)
        self.assertTrue(all(r['predicted'] is None for r in result['predictions']))
        self.assertTrue(all('provider_initialization_failed' in r['engine']['flags'] for r in result['predictions']))
        self.assertTrue(verify_intervention_artifact(result)['valid'])

    def test_tampered_engine_trace_detected(self):
        result = copy.deepcopy(self.result)
        result['predictions'][0]['engine']['analytic_mark'] = 999
        self.assertFalse(verify_intervention_artifact(result)['valid'])

    def test_tampered_protocol_detected(self):
        result = copy.deepcopy(self.result)
        result['manifest']['protocol']['seed'] += 1
        self.assertFalse(verify_intervention_artifact(result)['valid'])

    def test_duplicate_or_missing_arm_detected(self):
        for duplicate in (False, True):
            result = copy.deepcopy(self.result)
            if duplicate:
                result['predictions'][0] = result['predictions'][1]
            else:
                result['predictions'].pop()
            with self.subTest(duplicate=duplicate):
                self.assertFalse(verify_intervention_artifact(result)['valid'])

    def test_inconsistent_pair_metadata_detected(self):
        result = copy.deepcopy(self.result)
        result['artifacts']['intervention_pairs'][0]['source_snapshot_sha256'] = '0' * 64
        self.assertFalse(verify_intervention_artifact(result)['valid'])

    def test_summary_tampering_detected(self):
        result = copy.deepcopy(self.result)
        result['metrics']['interventions']['none']['pairs'] = 99
        self.assertFalse(verify_intervention_artifact(result)['valid'])

    def test_recomputed_summary_cannot_hide_altered_pair_mark(self):
        result = copy.deepcopy(self.result)
        result['artifacts']['intervention_pairs'][0]['fixed_mark'] = 9.99
        result['metrics'] = _summary(result['artifacts']['intervention_pairs'])
        self.assertFalse(verify_intervention_artifact(result)['valid'])

    def test_complete_pair_loss_detected_against_protocol_roster(self):
        result = copy.deepcopy(self.result)
        lost = result['artifacts']['intervention_pairs'].pop()
        result['predictions'] = [r for r in result['predictions'] if r['pair_id'] != lost['pair_id']]
        result['metrics'] = _summary(result['artifacts']['intervention_pairs'])
        result['manifest']['pair_count'] -= 1
        self.assertFalse(verify_intervention_artifact(result)['valid'])

    def test_common_hash_is_recomputed_even_if_both_arms_agree(self):
        result = copy.deepcopy(self.result)
        pair = result['artifacts']['intervention_pairs'][0]
        pair['common_input_sha256'] = 'f' * 64
        for record in result['predictions']:
            if record['pair_id'] == pair['pair_id']:
                record['common_input_sha256'] = 'f' * 64
        self.assertFalse(verify_intervention_artifact(result)['valid'])

    def test_frozen_expert_reference_metadata_cannot_be_relabelled(self):
        result = copy.deepcopy(self.result)
        pair = result['artifacts']['intervention_pairs'][0]
        pair['adjudicated'] = 0
        for record in result['predictions']:
            if record['pair_id'] == pair['pair_id']:
                record.update(human1=0, human2=0, adjudicated=0)
        result['metrics'] = _summary(result['artifacts']['intervention_pairs'])
        self.assertFalse(verify_intervention_artifact(result)['valid'])

    def test_answer_hash_recomputed_from_saved_raw_answer(self):
        result = copy.deepcopy(self.result)
        result['predictions'][0]['answer_hash'] = 'f' * 64
        self.assertFalse(verify_intervention_artifact(result)['valid'])

    def test_fixture_origin_cannot_be_promoted_to_live_evidence(self):
        result = copy.deepcopy(self.result)
        result['manifest']['origin'] = 'LOCAL_MODEL_REQUEST'
        for record in result['predictions']:
            record['execution_origin'] = 'LOCAL_MODEL_REQUEST'
        for pair in result['artifacts']['intervention_pairs']:
            pair['execution_origin'] = 'LOCAL_MODEL_REQUEST'
        self.assertFalse(verify_intervention_artifact(result)['valid'])

    def test_provider_failures_are_not_successful_source_guard_checks(self):
        rows, config = fixture()
        config['provider'] = 'ollama'
        config['provider_config'] = {'model': 'test', 'expected_digest': 'a' * 64}
        config['intervention_audit']['interventions'] = ['no_authorized_evidence', 'future_dated_sources']
        with patch('experiments.interventions_v142.pinned_provider', side_effect=ConnectionError('offline')):
            result = run_intervention_audit(rows, config)
        for metric in result['metrics']['interventions'].values():
            self.assertEqual(metric['both_arms_abstained_pairs'], 1)
            self.assertEqual(metric['both_arms_blocked_pairs'], 0)
            self.assertEqual(metric['expected_source_gate_unobserved_pairs'], 1)

    def test_cli_creates_and_verifies_new_result_and_refuses_overwrite(self):
        rows, config = fixture()
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory)
            (path / 'rows.json').write_text(json.dumps(rows))
            (path / 'config.json').write_text(json.dumps(config))
            output = path / 'result.json'
            args = ['run', '--dataset', str(path / 'rows.json'), '--config', str(path / 'config.json'), '--output', str(output)]
            with contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(main(args), 0)
                self.assertEqual(main(['verify', str(output)]), 0)
            with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit) as error:
                main(args)
            self.assertEqual(error.exception.code, 2)
            tampered = json.loads(output.read_text())
            tampered['manifest']['origin'] = 'fabricated'
            output.write_text(json.dumps(tampered))
            with contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(main(['verify', str(output)]), 1)

    def test_student_example_runs_24_pairs_without_network(self):
        base = Path(__file__).resolve().parents[1] / 'examples'
        rows = json.loads((base / 'intervention_dataset_v142.json').read_text())
        config = json.loads((base / 'intervention_config_v142.json').read_text())
        with patch('experiments.interventions_v142.pinned_provider', side_effect=AssertionError('No network')):
            result = run_intervention_audit(rows, config)
        self.assertEqual(result['manifest']['pair_count'], 24)
        self.assertEqual(len(result['predictions']), 48)
        self.assertTrue(verify_intervention_artifact(result)['valid'])

    def test_malformed_artifact_and_closed_default_options(self):
        self.assertFalse(verify_intervention_artifact({})['valid'])
        options = validate_intervention_options({})
        options['interventions'].clear()
        self.assertEqual(len(validate_intervention_options({})['interventions']), 4)


if __name__ == '__main__':
    unittest.main()
