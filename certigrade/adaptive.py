"""Versioned, bounded research controller; never authorizes an official release.

Only observable quantities are calculated. Missing semantic/OOD validation is
represented by None, not filled with a favorable constant.
"""
from __future__ import annotations

import json
import math
import statistics

VIEW_REGISTRY = {
    'criterion-first-v1': {'id': 'criterion-first-v1', 'instruction': 'Assess each rubric criterion against the response and authorized evidence. Give observable support and limitations.', 'order': 'original'},
    'counterexample-first-v1': {'id': 'counterexample-first-v1', 'instruction': 'Check for omissions and misconceptions before assigning each rubric-level distribution. Do not penalize uncertainty as academic performance.', 'order': 'reverse'},
    'evidence-first-v1': {'id': 'evidence-first-v1', 'instruction': 'Inspect the cited source and student spans first, then independently assess criterion satisfaction. Treat alternative correct wording fairly.', 'order': 'rotate'},
    'rubric-first-v1': {'id': 'rubric-first-v1', 'instruction': 'Compare each answer claim with the ordered rubric descriptors before assigning probabilities. Cite exact supplied evidence.', 'order': 'original'},
    'alternative-answer-v1': {'id': 'alternative-answer-v1', 'instruction': 'Check acceptable alternative explanations and paraphrases. Preserve justified partial credit and cite supplied evidence.', 'order': 'reverse'},
    'mechanism-check-v1': {'id': 'mechanism-check-v1', 'instruction': 'Inspect the direction and sequence of mechanisms, causal claims and stated misconceptions against the authorized evidence.', 'order': 'rotate'},
    'consistency-audit-v1': {'id': 'consistency-audit-v1', 'instruction': 'Assess internal consistency and check whether each cited span supports the criterion. Do not infer correctness from another evaluator.', 'order': 'original'},
}
DEFAULT_VIEWS = list(VIEW_REGISTRY)[:3]
DEFAULT_ADAPTIVE = {
    'enabled': False, 'max_retrieval_retries': 1, 'max_extra_views': 2,
    'max_verifier_retries': 1, 'max_schema_repairs': 0,
    'max_judge_calls': 8, 'max_total_calls': 32, 'max_output_tokens': 32768,
    'minimum_lexical_coverage': .8, 'dispersion_threshold': .15,
}


def _int(value, name, low, high):
    if isinstance(value, bool) or not isinstance(value, int) or not low <= value <= high:
        raise ValueError(f'{name} must be an integer in [{low},{high}]')
    return value


def _unit(value, name):
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value) or not 0 <= value <= 1:
        raise ValueError(name + ' must be finite and in [0,1]')
    return float(value)


def validate_evaluation_config(package):
    raw = package.get('evaluation', {})
    if not isinstance(raw, dict) or set(raw) - {'schema_version', 'views', 'adaptive'}:
        raise ValueError('unknown evaluation configuration fields')
    if isinstance(raw.get('schema_version', 1), bool) or not isinstance(raw.get('schema_version', 1), int) or raw.get('schema_version', 1) != 1:
        raise ValueError('evaluation schema_version must be 1')
    ids = raw.get('views', DEFAULT_VIEWS)
    if not isinstance(ids, list) or not 1 <= len(ids) <= 7 or any(not isinstance(i, str) or i not in VIEW_REGISTRY for i in ids) or len(set(ids)) != len(ids):
        raise ValueError('views must contain one to seven distinct registered view IDs')
    options = raw.get('adaptive', {})
    if not isinstance(options, dict) or set(options) - (set(DEFAULT_ADAPTIVE) | {'extra_view_ids', 'verifier_fallback'}):
        raise ValueError('unknown adaptive configuration fields')
    cfg = {**DEFAULT_ADAPTIVE, **options}
    if not isinstance(cfg['enabled'], bool):
        raise ValueError('adaptive.enabled must be boolean')
    for name, maximum in [('max_retrieval_retries', 1), ('max_extra_views', 2), ('max_verifier_retries', 1), ('max_schema_repairs', 1)]:
        _int(cfg[name], name, 0, maximum)
    _int(cfg['max_judge_calls'], 'max_judge_calls', 1, 8)
    _int(cfg['max_total_calls'], 'max_total_calls', 1, 32)
    _int(cfg['max_output_tokens'], 'max_output_tokens', 1, 32768)
    _unit(cfg['minimum_lexical_coverage'], 'minimum_lexical_coverage')
    _unit(cfg['dispersion_threshold'], 'dispersion_threshold')
    if cfg['max_judge_calls'] < len(ids):
        raise ValueError('max_judge_calls cannot be smaller than the frozen initial view count')
    extras = cfg.get('extra_view_ids', [i for i in VIEW_REGISTRY if i not in ids][:cfg['max_extra_views']])
    if not isinstance(extras, list) or len(extras) > cfg['max_extra_views'] or any(not isinstance(i, str) or i not in VIEW_REGISTRY or i in ids for i in extras) or len(set(extras)) != len(extras):
        raise ValueError('extra_view_ids must be distinct unused registered views within the extra-view budget')
    cfg['extra_view_ids'] = extras
    fallback = cfg.get('verifier_fallback')
    if fallback is not None:
        if not isinstance(fallback, dict) or set(fallback) != {'model', 'expected_digest'}:
            raise ValueError('verifier_fallback requires model and expected_digest')
        model, pin = fallback['model'], fallback['expected_digest']
        if not isinstance(model, str) or not model.strip() or len(model) > 200 or not isinstance(pin, str) or len(pin) != 64 or any(c not in '0123456789abcdef' for c in pin):
            raise ValueError('verifier fallback requires a named model and exact SHA256 digest')
        if not package.get('semantic_verification', {}).get('enabled'):
            raise ValueError('verifier fallback requires enabled semantic verification')
        original = package['semantic_verification']
        if fallback['expected_digest'] == original.get('expected_digest'):
            raise ValueError('fallback verifier must be a separately pinned model')
    return {'schema_version': 1, 'views': list(ids), 'adaptive': cfg}


class BudgetExceeded(ValueError):
    pass


class Budget:
    """Reserve worst-case generation tokens before each model operation.

    Model calls count generation requests and embedding batches; identity probes
    are not model inference. Token reservations are upper bounds, not measured
    usage. Unreported actual token usage remains None.
    """
    def __init__(self, config):
        self.config = config
        self.calls = self.judge_calls = self.output_tokens_reserved = 0
        self.records = []

    def reserve(self, kind, calls=1, output_tokens=0, payload=None):
        if type(calls) is not int or calls < 0 or type(output_tokens) is not int or output_tokens < 0:
            raise ValueError('reserved calls and tokens must be nonnegative integers')
        if self.calls + calls > self.config['max_total_calls'] or self.output_tokens_reserved + output_tokens > self.config['max_output_tokens'] or (kind == 'judge' and self.judge_calls + calls > self.config['max_judge_calls']):
            raise BudgetExceeded('configured call or reserved output-token budget exhausted')
        self.calls += calls
        self.judge_calls += calls if kind == 'judge' else 0
        self.output_tokens_reserved += output_tokens
        record = {'kind': kind, 'model_calls_reserved': calls, 'output_tokens_reserved': output_tokens,
                  'request_bytes': len(json.dumps(payload, sort_keys=True, ensure_ascii=False, allow_nan=False).encode()) if payload is not None else None,
                  'actual_output_tokens': None, 'actual_input_tokens': None, 'elapsed_ms': None}
        self.records.append(record)
        return record

    def snapshot(self):
        return {'model_calls_reserved': self.calls, 'judge_calls': self.judge_calls,
                'output_tokens_reserved': self.output_tokens_reserved, 'records': self.records,
                'meaning': 'Reserved upper bounds and observed provider telemetry; missing actual token usage is null.'}


def view_dispersion(observations):
    if len(observations) < 2:
        return None
    ids = [row['id'] for row in observations[0]['criteria']]
    per_criterion = []
    for cid in ids:
        values = [sum(i * .25 * p for i, p in enumerate(next(r for r in obs['criteria'] if r['id'] == cid)['probabilities'])) for obs in observations]
        per_criterion.append(statistics.pstdev(values))
    return max(per_criterion, default=0.)


def observable_diagnostics(retrieval, observations, criteria, fuzzy, semantic=None):
    coverage = [r['lexical_concept_coverage'] for r in retrieval['criteria'].values() if r.get('lexical_concept_coverage') is not None]
    rows = [r for obs in observations for r in obs['criteria']]
    semantic_verdicts = [] if semantic is None else semantic.get('output', {}).get('verdicts', [])
    entropy = [-sum(p * math.log(p) for p in row['probabilities'] if p > 0) / math.log(5) for row in rows]
    weights = {c['id']: c['max_mark'] for c in criteria}
    denominator = sum(weights[r['id']] for r in rows)
    cited_weight = sum(weights[r['id']] for r in rows if r['evidence'])
    diagnostic = {
        'retrieval_lexical_coverage': statistics.mean(coverage) if coverage else None,
        'cross_view_stability': 1 - min(1., 2 * view_dispersion(observations)) if len(observations) >= 2 else None,
        'max_criterion_view_dispersion': view_dispersion(observations),
        'mean_normalized_predictive_entropy': statistics.mean(entropy) if entropy else None,
        'exact_citation_presence_weighted': cited_weight / denominator if denominator else None,
        'semantic_advisory_entailed_fraction': sum(r['verdict'] == 'entailed' for r in semantic_verdicts) / len(semantic_verdicts) if semantic_verdicts else None,
        'contradiction_free_observation_fraction': sum(not r['contradiction'] for r in rows) / len(rows) if rows else None,
        'fuzzy_margin': fuzzy['margin'], 'semantic_grounding': None, 'ood_risk': None,
        'human_reference_uncertainty': None, 'raw_diagnostic_c0': None,
        'c0_note': 'The original composite requires validated semantic grounding and OOD measurements. Lexical coverage or model advice does not fill those fields.',
        'dependence_note': 'Controlled views can be dependent. Stability is an observed dispersion diagnostic, not independent evidence or a correctness probability.',
    }
    return diagnostic


def diagnostic_composite(signals):
    """Evaluate Appendix A.8 only when each named input has an explicit value.

    This mathematical helper does not assert measurement validity. Runtime code
    leaves c0 unavailable if semantic or OOD evidence is missing.
    """
    names = ('D', 'R', 'G', 'S', 'margin', 'F', 'O')
    if not isinstance(signals, dict) or set(signals) != set(names):
        raise ValueError('diagnostic composite requires exactly D,R,G,S,margin,F,O')
    numbers = {n: _unit(signals[n], n) for n in names if signals[n] is not None}
    if any(signals[n] is None for n in names):
        return {'available': False, 'value': None, 'missing': [n for n in names if signals[n] is None]}
    weights = {'D': .30, 'R': .20, 'G': .20, 'S': .15, 'margin': .10, 'F': .05}
    contributions = {n: numbers[n] * w for n, w in weights.items()}
    return {'available': True, 'value': sum(contributions.values()) * (1 - numbers['O']),
            'contributions': contributions, 'ood_multiplier': 1 - numbers['O'],
            'meaning': 'Raw diagnostic combination; not a calibrated correctness probability.'}


def route_policy(probability, interval, maximum, hard_flags=(), boundaries=(), accept=.85, quick=.70,
                 calibration_valid=False, use_authorized=False, human_reference_ambiguous=False):
    """Conservative policy calculation for a governed caller; no DB mutation."""
    if isinstance(maximum, bool) or not isinstance(maximum, (int, float)) or not math.isfinite(maximum) or maximum <= 0:
        raise ValueError('positive finite maximum required')
    accept, quick = _unit(accept, 'accept'), _unit(quick, 'quick')
    if quick >= accept:
        raise ValueError('quick threshold must be below accept threshold')
    if any(not isinstance(x, bool) for x in (calibration_valid, use_authorized, human_reference_ambiguous)):
        raise ValueError('routing authorization and validation flags must be boolean')
    if not isinstance(hard_flags, (list, tuple)) or any(not isinstance(f, str) or not f for f in hard_flags):
        raise ValueError('hard flags must be strings')
    reasons = list(dict.fromkeys(hard_flags))
    if human_reference_ambiguous:
        reasons.append('human_reference_ambiguity')
    if probability is None or not calibration_valid:
        reasons.append('calibration_unavailable_or_invalid')
    else:
        probability = _unit(probability, 'calibrated probability')
    if not isinstance(boundaries, (list, tuple)) or any(isinstance(b, bool) or not isinstance(b, (int, float)) or not math.isfinite(b) or not 0 < b < maximum for b in boundaries):
        raise ValueError('boundaries must lie strictly inside the mark domain')
    if not isinstance(interval, (list, tuple)) or len(interval) != 2 or any(isinstance(x, bool) or not isinstance(x, (int, float)) or not math.isfinite(x) for x in interval) or not 0 <= interval[0] <= interval[1] <= maximum:
        reasons.append('interval_unavailable_or_invalid')
    elif any(interval[0] <= b <= interval[1] for b in boundaries):
        reasons.append('consequential_boundary_crossing')
    if reasons:
        return {'route': 'TWO_MARKER_ADJUDICATION' if human_reference_ambiguous else 'FULL_REVIEW', 'reasons': reasons, 'auto_release': False}
    if probability < quick:
        return {'route': 'FULL_REVIEW', 'reasons': ['below_quick_threshold'], 'auto_release': False}
    if probability < accept:
        return {'route': 'QUICK_VERIFY', 'reasons': ['below_accept_threshold'], 'auto_release': False}
    return {'route': 'AUTO_ACCEPT_WITH_RANDOM_AUDIT' if use_authorized else 'FULL_REVIEW',
            'reasons': [] if use_authorized else ['use_not_authorized'], 'auto_release': False}
