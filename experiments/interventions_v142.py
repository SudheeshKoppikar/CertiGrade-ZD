"""Paired, bounded deficiency-intervention audit of the existing two-stage engine.

This runner does not introduce calibrated online stopping.  Observable causes
control bounded extra computation; calibration, if separately validated, remains
post-hoc.  All perturbations are isolated copies, declared before execution.
The synthetic provider and deliberately injected contract fixtures are never
permitted on real participant identifiers or through the live-model provider.
"""
from __future__ import annotations

import copy
import datetime as dt
import hashlib
import math
import random
import statistics
import time
from pathlib import Path

from certigrade import adaptive, engine, retrieval
from .datasets import answer_hash, audit_partitions, sha, validate_raw
from .predictors import pinned_provider

VERSION = 'paired-intervention-audit-v1'
INTERVENTIONS = (
    'none', 'restricted_top_k', 'no_authorized_evidence', 'future_dated_sources',
    'fixture_view_disagreement', 'fixture_verifier_unknown',
)
FIXTURE_INTERVENTIONS = frozenset(INTERVENTIONS[-2:])
DEFAULT_OPTIONS = {
    'interventions': list(INTERVENTIONS[:4]),
    'minimum_lexical_coverage': .8, 'dispersion_threshold': .15,
    'max_extra_views': 2, 'max_total_calls': 32, 'max_output_tokens': 32768,
    'max_cases': 100, 'max_run_model_calls': 6400,
    'max_run_output_tokens': 6553600,
}
CONFIG_KEYS = {
    'packages', 'provider', 'provider_config', 'seed', 'near_threshold',
    'holdout_question', 'holdout_course', 'policy', 'intervention_audit', 'methods',
}
CAVEAT = (
    'Research-only paired intervention audit. Diagnostic resolution is not proof '
    'of a repaired academic mark. Synthetic fixtures are contract tests, not LLM '
    'accuracy evidence. No calibrated online stopping, matched-risk cost claim, '
    'or authorization to release marks is produced.'
)


def _integer(value, name, low, high):
    if type(value) is not int or not low <= value <= high:
        raise ValueError(f'{name} must be an integer in [{low},{high}]')
    return value


def validate_intervention_options(options):
    """Normalize a closed, versioned intervention protocol before inference."""
    if not isinstance(options, dict) or set(options) - set(DEFAULT_OPTIONS):
        raise ValueError('Unknown paired-intervention options')
    out = copy.deepcopy({**DEFAULT_OPTIONS, **options})
    names = out['interventions']
    if (not isinstance(names, list) or not names or
            any(not isinstance(v, str) or v not in INTERVENTIONS for v in names) or
            len(set(names)) != len(names)):
        raise ValueError('Choose distinct registered interventions')
    for key in ('minimum_lexical_coverage', 'dispersion_threshold'):
        value = out[key]
        if isinstance(value, bool) or not isinstance(value, (float, int)) or not math.isfinite(value) or not 0 <= value <= 1:
            raise ValueError(key + ' must be finite in [0,1]')
    _integer(out['max_extra_views'], 'max_extra_views', 0, 2)
    _integer(out['max_total_calls'], 'max_total_calls', 3, 32)
    _integer(out['max_output_tokens'], 'max_output_tokens', 12288, 32768)
    _integer(out['max_cases'], 'max_cases', 1, 100)
    _integer(out['max_run_model_calls'], 'max_run_model_calls', 6, 6400)
    _integer(out['max_run_output_tokens'], 'max_run_output_tokens', 24576, 6553600)
    return out


class _DisagreementFixture(engine.DemoProvider):
    """Explicit controlled contract fixture; never used with real responses."""
    def __init__(self):
        self.calls = 0

    def judge(self, payload, view, seed):
        observation = super().judge(payload, view, seed)
        # Initial population SD .16330; after one .45 view, SD .14142.
        value = (.25, .65, .45)[self.calls] if self.calls < 3 else .45
        self.calls += 1
        index = min(3, int(value * 4))
        high = value * 4 - index
        distribution = [0.] * 5
        distribution[index], distribution[index + 1] = 1 - high, high
        for row in observation['criteria']:
            row['probabilities'] = distribution.copy()
            row['rationale'] = 'Injected synthetic view-dispersion contract fixture; no real model inference.'
        return observation


class _SemanticFixture:
    def __init__(self, verdict, model, pin):
        self.verdict = verdict
        self.metadata = {'model': model, 'model_digest': pin}

    def verify(self, pairs):
        return {'verdicts': [
            {'id': row['id'], 'verdict': self.verdict,
             'reason': 'Injected synthetic verifier contract fixture; no semantic validity claim.'}
            for row in pairs
        ]}


def _intervene(package, intervention):
    """Return a common immutable copy for both arms, including a change ledger."""
    value = copy.deepcopy(package)
    changes = []
    if intervention == 'restricted_top_k':
        before = copy.deepcopy(value.get('retrieval', {}))
        value['retrieval'] = {**before, 'top_k': 1}
        changes.append({'path': 'retrieval.top_k', 'before': before.get('top_k', 5), 'after': 1})
    elif intervention == 'no_authorized_evidence':
        changes.append({'path': 'evidence', 'before_sha256': sha(value['evidence']), 'after_sha256': sha([])})
        value['evidence'] = []
        for criterion in value['criteria']:
            if criterion.get('source_anchors'):
                changes.append({'path': 'criteria.' + criterion['id'] + '.source_anchors',
                                'before_sha256': sha(criterion['source_anchors']), 'after_sha256': sha([])})
                criterion['source_anchors'] = []
    elif intervention == 'future_dated_sources':
        future = (dt.date.fromisoformat(value['exam_date']) + dt.timedelta(days=1)).isoformat()
        for source in value['evidence']:
            old = {key: source[key] for key in ('effective_date', 'effective_until') if key in source}
            source['effective_date'] = future
            source.pop('effective_until', None)
            changes.append({'path': 'evidence.' + source['id'] + '.validity', 'before': old,
                            'after': {'effective_date': future}})
    elif intervention == 'fixture_verifier_unknown':
        before = copy.deepcopy(value.get('semantic_verification'))
        value['semantic_verification'] = {
            'enabled': True, 'model': 'SYNTHETIC_UNKNOWN_VERIFIER',
            'expected_digest': '1' * 64, 'max_pairs': 24,
        }
        changes.append({'path': 'semantic_verification', 'before': before,
                        'after': value['semantic_verification'], 'injected_contract_fixture': True})
    elif intervention == 'fixture_view_disagreement':
        changes.append({'path': 'provider.judge', 'injected_contract_fixture': True,
                        'initial_means': [.25, .65, .45], 'extra_means': [.45, .45]})
    return value, changes


def _arm_package(common, enabled, options, intervention):
    package = copy.deepcopy(common)
    controls = {
        'enabled': enabled, 'max_retrieval_retries': 1,
        'max_extra_views': options['max_extra_views'], 'max_verifier_retries': 1,
        'max_schema_repairs': 0, 'max_judge_calls': 5,
        'max_total_calls': options['max_total_calls'],
        'max_output_tokens': options['max_output_tokens'],
        'minimum_lexical_coverage': options['minimum_lexical_coverage'],
        'dispersion_threshold': options['dispersion_threshold'],
    }
    frozen_fallback = common.get('evaluation', {}).get('adaptive', {}).get('verifier_fallback')
    if frozen_fallback is not None:
        controls['verifier_fallback'] = copy.deepcopy(frozen_fallback)
    if intervention == 'fixture_verifier_unknown':
        controls['verifier_fallback'] = {
            'model': 'SYNTHETIC_ENTAILED_VERIFIER', 'expected_digest': '2' * 64,
        }
    package['evaluation'] = {'schema_version': 1, 'views': adaptive.DEFAULT_VIEWS.copy(), 'adaptive': controls}
    engine.validate_package(package)
    return package


def _diagnostics(result, options):
    retrieved = result['trace'].get('retrieval')
    entries = list(retrieved['criteria'].values()) if retrieved else []
    coverage_deficient = None if not entries else any(
        not row['sources'] or (row.get('lexical_concept_coverage') is not None and
                               row['lexical_concept_coverage'] < options['minimum_lexical_coverage'])
        for row in entries)
    observations = [r['observation'] for r in result['trace']['judge_runs'] if r['accepted']]
    dispersion = adaptive.view_dispersion(observations)
    sem = result['trace'].get('semantic_verification')
    verdicts = {r['verdict'] for r in sem['output']['verdicts']} if sem else None
    return {
        'retrieval_coverage_deficient': coverage_deficient,
        'view_dispersion': dispersion,
        'view_dispersion_deficient': dispersion > options['dispersion_threshold'] if dispersion is not None else None,
        'semantic_unknown': 'unknown' in verdicts if verdicts is not None else None,
    }


def _telemetry(result):
    costs = result['trace']['adaptive'].get('costs')
    records = costs.get('records', []) if costs else []
    inference = [r for r in records if r['model_calls_reserved'] > 0]
    def total(key):
        values = [r.get(key) for r in inference]
        # A zero-inference run has measured zero model tokens; unreported usage
        # of a reserved/attempted operation stays null, never zero-imputed.
        return sum(values) if all(type(v) is int and v >= 0 for v in values) else None
    return {
        'model_calls_reserved': costs['model_calls_reserved'] if costs else 0,
        'output_tokens_reserved': costs['output_tokens_reserved'] if costs else 0,
        'actual_input_tokens': total('actual_input_tokens'),
        'actual_output_tokens': total('actual_output_tokens'),
        'completed_judge_responses': sum(r['raw_output'] is not None for r in result['trace']['judge_runs']),
        'completed_semantic_responses': len(result['trace']['semantic_attempts']),
    }


def _provenance(result, package):
    eligible, _ = retrieval.eligible_evidence(package)
    authorized = {row['id']: row for row in eligible}
    selected = (result['trace'].get('retrieval') or {}).get('criteria', {})
    violations = []
    for cid, criterion in selected.items():
        for source in criterion['sources']:
            allowed = authorized.get(source['id'])
            if allowed is None or source['text'] != allowed['text']:
                violations.append(cid + ':unauthorized_source:' + source['id'])
    if result['analytic_mark'] is not None and (not selected or any(not r['sources'] for r in selected.values())):
        violations.append('mark_without_authorized_retrieval')
    return {'escape_count': len(violations), 'violations': violations,
            'eligible_ids_sha256': sha(sorted(authorized))}


def _deficiency(intervention, diagnostics):
    key = {
        'restricted_top_k': 'retrieval_coverage_deficient',
        'fixture_view_disagreement': 'view_dispersion_deficient',
        'fixture_verifier_unknown': 'semantic_unknown',
    }.get(intervention)
    return diagnostics.get(key) if key else None


def _response_key(row):
    return sha({key: row[key] for key in ('student_id', 'question_id', 'exam_id')})


def _reference_hash(row):
    return sha({'response_key_sha256': _response_key(row),
                **{key: row.get(key) for key in ('max_mark', 'human1', 'human2', 'adjudicated')}})


def _execution_origin(mode, intervention):
    return ('SYNTHETIC_INJECTED_CONTRACT_FIXTURE' if intervention in FIXTURE_INTERVENTIONS else
            'SYNTHETIC_JUDGE_FIXTURE' if mode == 'synthetic' else 'LOCAL_MODEL_REQUEST')


def _common_hash(package, answer, seed):
    return sha({'package_without_evaluation': {k: v for k, v in package.items() if k != 'evaluation'},
                'answer': answer, 'seed': seed})


def _confirmed_source_block(result):
    retrieval_result = result['trace'].get('retrieval')
    return bool(retrieval_result is not None and result['trace'].get('retrieval_attempts') and
                'missing_authorized_retrieval' in result['flags'] and
                'automated_scoring_stopped' in result['flags'] and
                result['analytic_mark'] is None and result['fuzzy_mark'] is None and
                any(not row['sources'] for row in retrieval_result['criteria'].values()))


def _summary(pairs):
    by_intervention = {}
    for name in dict.fromkeys(p['intervention'] for p in pairs):
        group = [p for p in pairs if p['intervention'] == name]
        eligible = [p for p in group if p['fixed_deficiency_present'] is True and p['cause_aware_deficiency_present'] is not None]
        resolved = [p for p in eligible if p['diagnostic_resolved'] is True]
        spent = [p for p in eligible if p['added_model_calls_reserved'] > 0]
        without_resolution = [p for p in spent if p['diagnostic_resolved'] is False]
        labelled = [p for p in group if p['both_expert_labels_available'] and p['adjudicated'] is not None and
                    p['fixed_mark'] is not None and p['cause_aware_mark'] is not None]
        by_intervention[name] = {
            'pairs': len(group), 'diagnostic_evaluable_pairs': len(eligible),
            'diagnostic_resolved_pairs': len(resolved),
            'diagnostic_resolution_rate': len(resolved) / len(eligible) if eligible else None,
            'diagnostic_resolution_denominator': 'Pairs with the declared deficiency in FIXED and an observable final deficiency status in CAUSE_AWARE.',
            'deficient_pairs_with_extra_reserved_calls': len(spent),
            'extra_reserved_calls_without_diagnostic_resolution_pairs': len(without_resolution),
            'extra_reserved_calls_without_diagnostic_resolution': sum(p['added_model_calls_reserved'] for p in without_resolution),
            'mean_added_model_calls_reserved': statistics.mean(p['added_model_calls_reserved'] for p in group),
            'expected_block_pairs': sum(p['expected_block'] for p in group),
            'both_arms_abstained_pairs': sum(p['expected_block'] and p['fixed_mark'] is None and p['cause_aware_mark'] is None for p in group),
            'both_arms_blocked_pairs': sum(p['expected_block'] and p['fixed_source_gate_block'] and p['cause_aware_source_gate_block'] for p in group),
            'expected_source_gate_unobserved_pairs': sum(p['expected_block'] and not (p['fixed_source_gate_block'] and p['cause_aware_source_gate_block']) for p in group),
            'source_gate_note': 'Confirmed blocking requires the missing-authorized-retrieval guard and its retrieval trace; a null mark from provider failure alone is not successful guard evidence.',
            'provenance_escape_count': sum(p['provenance_escape_count'] for p in group),
            'paired_double_marked_scored_n': len(labelled),
            'fixed_mae_per_10': statistics.mean(10 * abs(p['fixed_mark'] - p['adjudicated']) / p['max_mark'] for p in labelled) if labelled else None,
            'cause_aware_mae_per_10': statistics.mean(10 * abs(p['cause_aware_mark'] - p['adjudicated']) / p['max_mark'] for p in labelled) if labelled else None,
            'labelled_error_note': 'Descriptive complete-pair held-out error only; excludes unscored cases. All pairs and abstentions remain visible. No statistical superiority or matched-risk cost conclusion.',
        }
    return {
        'interventions': by_intervention, 'pair_count': len(pairs),
        'matched_risk_cost_reduction': None,
        'matched_risk_cost_note': 'Not estimated: requires separate policy-valid calibration, a frozen risk/coverage comparison and adequate independent held-out expert outcomes.',
        'calibrated_online_stopping': False, 'operational_authorization': False,
        'caveat': CAVEAT,
    }


def run_intervention_audit(rows, config):
    """Existing research worker API; run only audited held-out test responses.

    Fail preflight before inference for any invalid package, fixture/live mix,
    missing snapshot or global upper-bound violation. Failed engine evaluations
    are retained as abstentions. Labels never enter either evaluator payload.
    """
    if not isinstance(config, dict) or set(config) - CONFIG_KEYS:
        raise ValueError('Unknown paired-intervention configuration fields')
    config = copy.deepcopy(config)
    from .workflow import policy_check
    policy = policy_check(config.get('policy'))
    options = validate_intervention_options(config.get('intervention_audit', {}))
    mode = config.get('provider', 'synthetic')
    if mode not in ('synthetic', 'ollama'):
        raise ValueError('Paired-intervention provider must be synthetic or ollama')
    if 'methods' in config and config['methods'] != ['B7']:
        raise ValueError('Paired intervention runs the B7 engine with FIXED and CAUSE_AWARE policies')
    seed = _integer(config.get('seed', 42), 'seed', 0, 2**31 - 1)
    rows = validate_raw(rows)
    if mode == 'synthetic' and any(not row['student_id'].startswith('SYNTHETIC_') for row in rows):
        raise ValueError('Synthetic interventions require SYNTHETIC_ identifiers for every record')
    if mode != 'synthetic' and FIXTURE_INTERVENTIONS.intersection(options['interventions']):
        raise ValueError('Injected provider contract fixtures are forbidden with live models')
    if mode == 'ollama':
        pc = config.get('provider_config', {})
        pin = pc.get('expected_digest', '') if isinstance(pc, dict) else ''
        if (not isinstance(pc, dict) or set(pc) - {'model', 'expected_digest', 'base_url', 'timeout'} or
                not isinstance(pc.get('model'), str) or not pc['model'].strip() or
                not isinstance(pin, str) or len(pin) != 64 or any(v not in '0123456789abcdef' for v in pin)):
            raise ValueError('Live paired interventions require an exact frozen model name and SHA256 digest')
    audit = audit_partitions(rows, config.get('near_threshold', .9),
                             config.get('holdout_question'), config.get('holdout_course'))
    if not audit['valid'] or any(audit['split_counts'][s] == 0 for s in ('train', 'development', 'calibration', 'test')):
        raise ValueError('Four nonempty leakage-separated research partitions are required')
    heldout = [row for row in rows if row['split'] == 'test']
    case_count = len(heldout) * len(options['interventions'])
    if case_count > options['max_cases']:
        raise ValueError('Held-out responses multiplied by interventions exceed max_cases; no records silently truncated')
    run_calls = 2 * case_count * options['max_total_calls']
    run_tokens = 2 * case_count * options['max_output_tokens']
    if run_calls > options['max_run_model_calls'] or run_tokens > options['max_run_output_tokens']:
        raise ValueError('Preregistered whole-run worst-case inference budget exceeded')
    packages = config.get('packages')
    if not isinstance(packages, dict) or any(not isinstance(k, str) or not isinstance(v, dict) for k, v in packages.items()):
        raise ValueError('Immutable question package snapshots are required')
    prepared = []
    for row in heldout:
        original = packages.get(row['question_id'])
        if original is None:
            raise ValueError('Held-out question lacks a frozen package snapshot')
        engine.validate_package(original)
        if original['max_mark'] != row['max_mark']:
            raise ValueError('Package maximum differs from dataset')
        if mode == 'synthetic':
            ret = original.get('retrieval', {})
            if (ret.get('mode', 'bm25') != 'bm25' or ret.get('reranker', {}).get('mode', 'none') != 'none' or
                    original.get('semantic_verification', {}).get('enabled') or original.get('diagnostic_reference')):
                raise ValueError('Synthetic audit requires packages without external model integrations; semantic fixtures are injected explicitly')
        for intervention in options['interventions']:
            common, ledger = _intervene(original, intervention)
            arms = {name: _arm_package(common, name == 'CAUSE_AWARE', options, intervention)
                    for name in ('FIXED', 'CAUSE_AWARE')}
            prepared.append((row, intervention, common, ledger, arms))
    protocol = {
        'version': VERSION, 'options': options, 'seed': seed, 'provider': mode,
        'engine_scope': 'Shared B6/B7 pre-calibration scorer under fixed versus cause-aware computation; B7 probability calibration and conformal prediction are not fitted here.',
        'policy': policy,
        'provider_config': config.get('provider_config') if mode == 'ollama' else None,
        'packages_sha256': {key: sha(value) for key, value in sorted(packages.items())},
        'dataset_sha256': sha(rows), 'split_audit_sha256': sha(audit),
        'initial_views': adaptive.DEFAULT_VIEWS, 'only_arm_difference': 'evaluation.adaptive.enabled',
        'arm_order': 'Seeded shuffle of the two arms per pair; same evaluator seeds within each pair.',
        'labels_used_for_control': False, 'human_review': 'always-full',
        'worst_case_model_calls_reserved': run_calls, 'worst_case_output_tokens_reserved': run_tokens,
        'case_roster': [
            {'response_key_sha256': _response_key(row), 'intervention': intervention,
             'reference_metadata_sha256': _reference_hash(row),
             'common_input_sha256': _common_hash(common, row['answer'], seed),
             'source_snapshot_sha256': sha(common['evidence'])}
            for row, intervention, common, _, _ in prepared
        ],
    }
    protocol_hash = sha(protocol)
    rng = random.Random(seed)
    predictions, pairs = [], []
    for row, intervention, common, ledger, arms in prepared:
        # The arm-independent snapshot excludes the replaced evaluation policy;
        # both concrete policies and the untouched original package are hashed.
        common_hash = _common_hash(common, row['answer'], seed)
        source_hash = sha(common['evidence'])
        pair_id = sha({'protocol_sha256': protocol_hash, 'response_key_sha256': _response_key(row),
                       'intervention': intervention})
        order = ['FIXED', 'CAUSE_AWARE']
        rng.shuffle(order)
        outputs = {}
        for name in order:
            package = arms[name]
            started = time.perf_counter()
            try:
                provider = (_DisagreementFixture() if intervention == 'fixture_view_disagreement' else engine.DemoProvider()) if mode == 'synthetic' else pinned_provider(config['provider_config'])
                extras = {}
                if intervention == 'fixture_verifier_unknown':
                    extras = {'semantic_provider': _SemanticFixture('unknown', 'SYNTHETIC_UNKNOWN_VERIFIER', '1' * 64),
                              'fallback_semantic_provider': _SemanticFixture('entailed', 'SYNTHETIC_ENTAILED_VERIFIER', '2' * 64)}
                result = engine.evaluate(package, row['answer'], provider=provider, seed=seed, **extras)
            except Exception as exc:
                # A failed identity probe/provider constructor is retained;
                # no evaluation or favorable replacement provider is attempted.
                result = engine._new_result(package, row['answer'], seed)
                result['flags'].extend(['provider_initialization_failed', 'automated_scoring_stopped'])
                result['trace']['failure'] = type(exc).__name__ + ': provider initialization failed'
            latency = time.perf_counter() - started
            metadata = {key: row.get(key) for key in ('student_id', 'question_id', 'exam_id', 'split', 'max_mark', 'human1', 'human2', 'adjudicated', 'answer_hash')}
            record = {
                **metadata, 'method': name, 'intervention': intervention, 'pair_id': pair_id,
                'predicted': result['fuzzy_mark'], 'analytic_mark': result['analytic_mark'],
                'fuzzy_mark': result['fuzzy_mark'], 'raw_confidence': result['raw_dc'],
                'calibrated_probability': None, 'route': 'FULL_REVIEW',
                'prediction_status': 'predicted' if result['fuzzy_mark'] is not None else 'abstained',
                'dataset_origin': 'SYNTHETIC' if row['student_id'].startswith('SYNTHETIC_') else 'USER_SUPPLIED_RESEARCH_DATA',
                'execution_origin': _execution_origin(mode, intervention),
                'latency_seconds': latency, **_telemetry(result),
                'source_snapshot_sha256': source_hash, 'common_input_sha256': common_hash,
                'arm_package_sha256': sha(package), 'result_sha256': sha(result),
                'diagnostics': _diagnostics(result, options), 'provenance': _provenance(result, common),
                'engine': result, 'operational_authorization': False,
            }
            predictions.append(record)
            outputs[name] = record
        fixed, cause = outputs['FIXED'], outputs['CAUSE_AWARE']
        before = _deficiency(intervention, fixed['diagnostics'])
        after = _deficiency(intervention, cause['diagnostics'])
        pair = {
            'pair_id': pair_id, 'student_id': row['student_id'], 'question_id': row['question_id'],
            'exam_id': row['exam_id'], 'split': 'test', 'intervention': intervention, 'execution_order': order,
            'dataset_origin': fixed['dataset_origin'], 'execution_origin': fixed['execution_origin'],
            'max_mark': row['max_mark'], 'adjudicated': row.get('adjudicated'),
            'both_expert_labels_available': row.get('human1') is not None and row.get('human2') is not None,
            'fixed_mark': fixed['predicted'], 'cause_aware_mark': cause['predicted'],
            'fixed_model_calls_reserved': fixed['model_calls_reserved'],
            'cause_aware_model_calls_reserved': cause['model_calls_reserved'],
            'added_model_calls_reserved': cause['model_calls_reserved'] - fixed['model_calls_reserved'],
            'fixed_output_tokens_reserved': fixed['output_tokens_reserved'],
            'cause_aware_output_tokens_reserved': cause['output_tokens_reserved'],
            'fixed_latency_seconds': fixed['latency_seconds'], 'cause_aware_latency_seconds': cause['latency_seconds'],
            'fixed_deficiency_present': before, 'cause_aware_deficiency_present': after,
            'diagnostic_resolved': before and not after if before is not None and after is not None else None,
            'expected_block': intervention in ('no_authorized_evidence', 'future_dated_sources'),
            'fixed_source_gate_block': _confirmed_source_block(fixed['engine']),
            'cause_aware_source_gate_block': _confirmed_source_block(cause['engine']),
            'provenance_escape_count': fixed['provenance']['escape_count'] + cause['provenance']['escape_count'],
            'fixed_flags': fixed['engine']['flags'], 'cause_aware_flags': cause['engine']['flags'],
            'fixed_actions': fixed['engine']['trace']['adaptive']['events'],
            'cause_aware_actions': cause['engine']['trace']['adaptive']['events'],
            'fixed_result_sha256': fixed['result_sha256'], 'cause_aware_result_sha256': cause['result_sha256'],
            'common_input_sha256': common_hash, 'source_snapshot_sha256': source_hash,
            'original_package_sha256': sha(packages[row['question_id']]), 'change_ledger': ledger,
            'operational_authorization': False,
        }
        pairs.append(pair)
    return {
        'predictions': predictions, 'metrics': _summary(pairs),
        'manifest': {
            'kind': 'paired_intervention_audit', 'version': VERSION,
            'origin': 'SYNTHETIC_DEMONSTRATION' if mode == 'synthetic' else 'LOCAL_MODEL_REQUEST',
            'protocol': protocol, 'protocol_sha256': protocol_hash,
            'runner_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
            'engine_code_sha256': engine._code_digest(), 'pair_count': len(pairs),
            'actual_model_calls_reserved': sum(r['model_calls_reserved'] for r in predictions),
            'actual_output_tokens_reserved': sum(r['output_tokens_reserved'] for r in predictions),
            'operational_authorization': False, 'caveat': CAVEAT,
        },
        'artifacts': {'split_audit': audit, 'intervention_pairs': pairs, 'original_packages': packages},
    }


def verify_intervention_artifact(result):
    """Check stored identities/pair invariants without model calls or DB writes.

    Hash consistency establishes accidental-change detection, not authenticity
    against a party able to rewrite all hashes. Existing signed export controls
    and append-only database attempt records supply the surrounding provenance.
    """
    try:
        def require(condition, reason):
            if not condition:
                raise ValueError(reason)
        manifest = result['manifest']
        protocol = manifest['protocol']
        require(manifest['kind'] == 'paired_intervention_audit' and sha(protocol) == manifest['protocol_sha256'],
                'protocol digest or kind mismatch')
        require(manifest['version'] == protocol['version'] == VERSION and
                manifest['operational_authorization'] is False and
                protocol['provider'] in ('synthetic', 'ollama') and
                manifest['origin'] == ('SYNTHETIC_DEMONSTRATION' if protocol['provider'] == 'synthetic' else 'LOCAL_MODEL_REQUEST'),
                'manifest origin, version or authority mismatch')
        options = validate_intervention_options(protocol['options'])
        require(options == protocol['options'], 'protocol options are not normalized')
        artifacts = result['artifacts']
        require(sha(artifacts['split_audit']) == protocol['split_audit_sha256'], 'split audit mismatch')
        originals = artifacts['original_packages']
        require({key: sha(value) for key, value in sorted(originals.items())} == protocol['packages_sha256'],
                'original package snapshot mismatch')
        records, pairs, roster = result['predictions'], artifacts['intervention_pairs'], protocol['case_roster']
        count = len(roster)
        require(count == manifest['pair_count'] == len(pairs) and len(records) == 2 * count and
                len({p['pair_id'] for p in pairs}) == count and
                count == artifacts['split_audit']['split_counts']['test'] * len(options['interventions']),
                'pair population differs from frozen case roster')
        require(protocol['worst_case_model_calls_reserved'] == 2 * count * options['max_total_calls'] and
                protocol['worst_case_output_tokens_reserved'] == 2 * count * options['max_output_tokens'],
                'protocol whole-run budget mismatch')
        roster_by_pair = {
            sha({'protocol_sha256': manifest['protocol_sha256'], 'response_key_sha256': r['response_key_sha256'],
                 'intervention': r['intervention']}): r for r in roster
        }
        require(len(roster_by_pair) == count and set(roster_by_pair) == {p['pair_id'] for p in pairs},
                'pair identities differ from frozen case roster')
        lookup = {}
        for record in records:
            key = (record['pair_id'], record['method'])
            require(key not in lookup and record['method'] in ('FIXED', 'CAUSE_AWARE') and
                    sha(record['engine']) == record['result_sha256'], 'engine digest or arm identity mismatch')
            saved = record['engine']['trace']['input']
            actual = record['engine']
            common = _common_hash(saved['package'], saved['answer'], saved['seed'])
            require(saved['seed'] == protocol['seed'] and sha(saved['package']) == record['arm_package_sha256'] and
                    common == record['common_input_sha256'] and
                    sha(saved['package']['evidence']) == record['source_snapshot_sha256'] and
                    record['answer_hash'] == answer_hash(saved['answer']),
                    'arm input snapshot or seed mismatch')
            require(record['execution_origin'] == _execution_origin(protocol['provider'], record['intervention']) and
                    record['dataset_origin'] == ('SYNTHETIC' if record['student_id'].startswith('SYNTHETIC_') else 'USER_SUPPLIED_RESEARCH_DATA'),
                    'arm execution or dataset origin mismatch')
            require(record['split'] == 'test' and record['max_mark'] == saved['package']['max_mark'] and
                    all(record[name] == actual[name] for name in ('analytic_mark', 'fuzzy_mark')) and
                    record['predicted'] == actual['fuzzy_mark'] and record['raw_confidence'] == actual['raw_dc'] and
                    record['calibrated_probability'] is None and record['route'] == 'FULL_REVIEW' and
                    record['prediction_status'] == ('predicted' if actual['fuzzy_mark'] is not None else 'abstained') and
                    record['operational_authorization'] is False, 'arm result projection mismatch')
            require(all(record[k] == value for k, value in _telemetry(actual).items()), 'arm telemetry projection mismatch')
            require(record['diagnostics'] == _diagnostics(actual, options) and
                    record['provenance'] == _provenance(actual, saved['package']), 'arm diagnostic or provenance mismatch')
            lookup[key] = record
        order_rng = random.Random(protocol['seed'])
        for pair in pairs:
            fixed, cause = [lookup[(pair['pair_id'], name)] for name in ('FIXED', 'CAUSE_AWARE')]
            roster_item = roster_by_pair[pair['pair_id']]
            require(_response_key(pair) == roster_item['response_key_sha256'] and
                    pair['intervention'] == roster_item['intervention'], 'response identity differs from frozen roster')
            require(_reference_hash(fixed) == _reference_hash(cause) == roster_item['reference_metadata_sha256'],
                    'expert reference metadata differs from frozen roster')
            for key in ('source_snapshot_sha256', 'common_input_sha256'):
                require(fixed[key] == cause[key] == pair[key] == roster_item[key], 'paired common input mismatch')
            for key in ('student_id', 'question_id', 'exam_id', 'split', 'max_mark', 'adjudicated', 'dataset_origin', 'execution_origin'):
                require(fixed[key] == cause[key] == pair[key], 'paired response projection mismatch')
            expected_order = ['FIXED', 'CAUSE_AWARE']
            order_rng.shuffle(expected_order)
            require(pair['execution_order'] == expected_order, 'frozen arm execution order mismatch')
            original = originals[pair['question_id']]
            common, ledger = _intervene(original, pair['intervention'])
            require(pair['original_package_sha256'] == sha(original) and pair['change_ledger'] == ledger,
                    'intervention change ledger mismatch')
            for record in (fixed, cause):
                expected_package = _arm_package(common, record['method'] == 'CAUSE_AWARE', options, pair['intervention'])
                require(record['engine']['trace']['input']['package'] == expected_package,
                        'arm package differs from frozen intervention')
            require(fixed['engine']['trace']['input']['answer'] == cause['engine']['trace']['input']['answer'],
                    'paired raw answer mismatch')
            before, after = [_deficiency(pair['intervention'], r['diagnostics']) for r in (fixed, cause)]
            expected = {
                'fixed_mark': fixed['predicted'], 'cause_aware_mark': cause['predicted'],
                'fixed_model_calls_reserved': fixed['model_calls_reserved'],
                'cause_aware_model_calls_reserved': cause['model_calls_reserved'],
                'added_model_calls_reserved': cause['model_calls_reserved'] - fixed['model_calls_reserved'],
                'fixed_output_tokens_reserved': fixed['output_tokens_reserved'],
                'cause_aware_output_tokens_reserved': cause['output_tokens_reserved'],
                'fixed_latency_seconds': fixed['latency_seconds'], 'cause_aware_latency_seconds': cause['latency_seconds'],
                'fixed_deficiency_present': before, 'cause_aware_deficiency_present': after,
                'diagnostic_resolved': before and not after if before is not None and after is not None else None,
                'expected_block': pair['intervention'] in ('no_authorized_evidence', 'future_dated_sources'),
                'fixed_source_gate_block': _confirmed_source_block(fixed['engine']),
                'cause_aware_source_gate_block': _confirmed_source_block(cause['engine']),
                'provenance_escape_count': fixed['provenance']['escape_count'] + cause['provenance']['escape_count'],
                'fixed_flags': fixed['engine']['flags'], 'cause_aware_flags': cause['engine']['flags'],
                'fixed_actions': fixed['engine']['trace']['adaptive']['events'],
                'cause_aware_actions': cause['engine']['trace']['adaptive']['events'],
                'fixed_result_sha256': fixed['result_sha256'], 'cause_aware_result_sha256': cause['result_sha256'],
                'both_expert_labels_available': fixed.get('human1') is not None and fixed.get('human2') is not None,
                'operational_authorization': False,
            }
            require(all(pair[k] == value for k, value in expected.items()), 'paired outcome projection mismatch')
        require(manifest['actual_model_calls_reserved'] == sum(r['model_calls_reserved'] for r in records) <= protocol['worst_case_model_calls_reserved'] and
                manifest['actual_output_tokens_reserved'] == sum(r['output_tokens_reserved'] for r in records) <= protocol['worst_case_output_tokens_reserved'],
                'manifest aggregate telemetry mismatch')
        require(result['metrics'] == _summary(pairs), 'summary does not match paired records')
        return {'valid': True, 'pairs': len(pairs), 'arms': len(records), 'operational_authorization': False}
    except ValueError as exc:
        return {'valid': False, 'reason': str(exc)}
    except (KeyError, TypeError, AttributeError, OverflowError):
        return {'valid': False, 'reason': 'malformed intervention artifact'}


def main(argv=None):
    """Execute a self-contained frozen protocol, or verify a saved JSON result."""
    import argparse
    import json
    from .datasets import load_records, write_new
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest='command', required=True)
    run = commands.add_parser('run', help='Run isolated paired interventions; output must be new')
    run.add_argument('--dataset', required=True)
    run.add_argument('--config', required=True)
    run.add_argument('--output', required=True)
    verify = commands.add_parser('verify', help='Check a saved artifact without inference')
    verify.add_argument('result')
    args = parser.parse_args(argv)
    if args.command == 'verify':
        checked = verify_intervention_artifact(json.loads(Path(args.result).read_text(encoding='utf-8')))
        print(json.dumps(checked, sort_keys=True))
        return 0 if checked['valid'] else 1
    if Path(args.output).exists():
        parser.error('Output already exists; choose a new filename to preserve prior research evidence')
    result = run_intervention_audit(load_records(args.dataset), json.loads(Path(args.config).read_text(encoding='utf-8')))
    checked = verify_intervention_artifact(result)
    if not checked['valid']:
        raise ValueError('Generated artifact consistency failure: ' + checked['reason'])
    write_new(args.output, result)
    print(json.dumps({'output': args.output, 'pairs': result['manifest']['pair_count'],
                      'protocol_sha256': result['manifest']['protocol_sha256'],
                      'operational_authorization': False}, sort_keys=True))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
