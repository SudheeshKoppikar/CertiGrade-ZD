"""Deterministic CNFN and max–min research implementation (standard library only).

Primary DM is max–min possibility match. Both disputed area normalizations are
retained as sensitivity outputs; neither is described as a probability.
"""
from __future__ import annotations
import math
import random
import statistics
import hashlib
import json
from fractions import Fraction

LABELS = ("Incorrect", "Limited", "Partial", "Good", "Excellent")
LEVELS = (0.0, 0.25, 0.5, 0.75, 1.0)
LINGUISTIC_SETS = ((0., 0., .25), (.10, .25, .50), (.25, .50, .75), (.50, .75, 1.), (.75, 1., 1.))
DEFAULT_RULE_TABLE = tuple(tuple((i + j) // 2 for j in range(5)) for i in range(5))
DM_DEFINITION = "max-min-piecewise-linear-v1"
TOLERANCE = 1e-12


def _number(value, name="value"):
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
        raise ValueError(f"{name} must be a finite number")
    return float(value)


def validate_triangle(triangle):
    if not isinstance(triangle, (list, tuple)) or len(triangle) != 3:
        raise ValueError("triangle requires three vertices")
    a, b, c = (_number(v, "vertex") for v in triangle)
    if not 0 <= a <= b <= c <= 1:
        raise ValueError("triangle requires 0 <= a <= b <= c <= 1")
    return a, b, c


def triangle_membership(x, triangle):
    a, b, c = validate_triangle(triangle)
    x = _number(x, "x")
    if x < a or x > c:
        return 0.0
    if x == b:
        return 1.0
    if x < b:
        return (x - a) / (b - a) if b > a else 1.0
    return (c - x) / (c - b) if c > b else 1.0


def _affine(triangle, midpoint):
    """Affine coefficients on an OPEN partition interval, handling vertical edges."""
    a, b, c = triangle
    if midpoint < a or midpoint > c or a == c:
        return 0.0, 0.0
    if midpoint < b and b > a:
        return 1.0 / (b - a), -a / (b - a)
    if midpoint > b and c > b:
        return -1.0 / (c - b), c / (c - b)
    return 0.0, 1.0


def validate_possibility(vertices):
    """A triangular or trapezoidal, normalized possibility distribution."""
    if not isinstance(vertices, (list, tuple)) or len(vertices) not in (3, 4):
        raise ValueError('possibility requires three or four vertices')
    values = tuple(_number(v, 'vertex') for v in vertices)
    if values != tuple(sorted(values)) or not 0 <= values[0] <= values[-1] <= 1:
        raise ValueError('possibility vertices must be ordered in [0,1]')
    return values


def possibility_membership(x, vertices):
    vertices = validate_possibility(vertices)
    x = _number(x, 'x')
    if len(vertices) == 3:
        return triangle_membership(x, vertices)
    a, b, c, d = vertices
    if x < a or x > d: return 0.
    if b <= x <= c: return 1.
    if x < b: return (x-a)/(b-a) if b>a else 1.
    return (d-x)/(d-c) if d>c else 1.


def _possibility_affine(vertices, midpoint):
    if len(vertices) == 3:
        return _affine(vertices, midpoint)
    a,b,c,d = vertices
    if midpoint<a or midpoint>d or a==d: return 0.,0.
    if midpoint<b and b>a: return 1/(b-a),-a/(b-a)
    if midpoint>c and d>c: return -1/(d-c),d/(d-c)
    return 0.,1.


def _possibility_area(vertices):
    if len(vertices)==3: return (vertices[2]-vertices[0])/2
    a,b,c,d=vertices
    return (b-a)/2 + c-b + (d-c)/2


def degree_of_match(fact, linguistic):
    """Exact piecewise-linear sup-min and lower-envelope area (no grid error).

    A singleton has zero Lebesgue area: its fact-normalized area DM is undefined
    (None); max–min remains defined. Report this, never divide by an epsilon.
    """
    fact, linguistic = validate_possibility(fact), validate_triangle(linguistic)
    # Rational arithmetic on the exact validated binary64 vertices avoids
    # catastrophic cancellation in m*x+b for very narrow possibility supports.
    # It also preserves positive subnormal areas until the reporting boundary.
    fact_r = tuple(Fraction(v) for v in fact)
    set_r = tuple(Fraction(v) for v in linguistic)

    def affine(vertices, midpoint):
        a, b, c, d = vertices if len(vertices) == 4 else (vertices[0], vertices[1], vertices[1], vertices[2])
        if midpoint < a or midpoint > d or a == d:
            return 0, 0
        if midpoint < b and b > a:
            return 1 / (b-a), -a / (b-a)
        if midpoint > c and d > c:
            return -1 / (d-c), d / (d-c)
        return 0, 1

    def membership(x, vertices):
        a, b, c, d = vertices if len(vertices) == 4 else (vertices[0], vertices[1], vertices[1], vertices[2])
        if x < a or x > d:
            return Fraction(0)
        if b <= x <= c:
            return Fraction(1)
        return (x-a)/(b-a) if x < b else (d-x)/(d-c)

    base = sorted(set((Fraction(0), Fraction(1)) + fact_r + set_r))
    candidates = set(base)
    for lo, hi in zip(base, base[1:]):
        mf, bf = affine(fact_r, (lo + hi) / 2)
        mg, bg = affine(set_r, (lo + hi) / 2)
        if mf != mg:
            crossing = (bg-bf)/(mf-mg)
            if lo < crossing < hi:
                candidates.add(crossing)
    points = sorted(candidates)
    maximum = max(min(membership(x, fact_r), membership(x, set_r)) for x in points)
    overlap = Fraction(0)
    for lo, hi in zip(points, points[1:]):
        midpoint = (lo + hi) / 2
        mf, bf = affine(fact_r, midpoint)
        mg, bg = affine(set_r, midpoint)
        m, b = (mf, bf) if mf*midpoint + bf <= mg*midpoint + bg else (mg, bg)
        overlap += ((m*lo+b)+(m*hi+b))*(hi-lo)/2
    fact_area = _possibility_area(fact_r)
    set_area = _possibility_area(set_r)
    union_area = fact_area + set_area - overlap
    areas = {'overlap_area': overlap, 'fact_area': fact_area, 'set_area': set_area, 'union_area': union_area}
    underflow = any(v > 0 and float(v) == 0 for v in areas.values())
    return {"definition_id": DM_DEFINITION, "max_min": float(maximum),
            **{key: float(value) for key, value in areas.items()},
            "fact_normalized": float(overlap/fact_area) if fact_area else None,
            "set_normalized": float(overlap/set_area) if set_area else None,
            "symmetric_normalized": float(overlap/union_area) if union_area else None,
            "symmetric_definition": "fuzzy-Jaccard-area-intersection-over-union-v1",
            "integration_method": "exact-piecewise-linear-lower-envelope",
            "numeric_arithmetic": "exact-rational-from-binary64-vertices-v1",
            "area_reporting_underflow": underflow,
            "exact_areas_if_underflow": {key: str(value) for key, value in areas.items()} if underflow else None,
            "integration_tolerance": TOLERANCE, "candidate_points": [float(x) for x in points],
            "area_definition_note": "Fact-area and set-area are separate sensitivity analyses; source denominators conflict."}



def bootstrap_cnfn(values, seed=42, n_boot=1000, method="bootstrap"):
    values = [_number(v) for v in values]
    if not values or any(v < 0 or v > 1 for v in values):
        raise ValueError("view values must be nonempty and in [0,1]")
    if isinstance(n_boot, bool) or not isinstance(n_boot, int) or not 1000 <= n_boot <= 100000:
        raise ValueError("n_boot must be an integer from 1000 to 100000")
    if method not in ("bootstrap", "exact_bootstrap", "point", "mean_std", "median_mad", "empirical_quantile", "empirical_quantile_trapezoid"):
        raise ValueError("unknown CNFN method")
    if isinstance(seed, bool) or not isinstance(seed, int):
        raise ValueError("bootstrap seed must be an integer")
    rng = random.Random(seed)
    canonical_values = sorted(values)
    mean = statistics.mean(values)
    if method == "bootstrap":
        means = [sum(rng.choice(canonical_values) for _ in canonical_values) / len(canonical_values) for _ in range(n_boot)]
        deviation = statistics.stdev(means)
    elif method == "exact_bootstrap":
        # Exact SD of the empirical-bootstrap distribution of the mean. This
        # is not the sample-SD/sqrt(n) estimator and uses no Monte Carlo draw.
        deviation = statistics.pstdev(values) / math.sqrt(len(values))
    elif method == 'mean_std':
        deviation = statistics.stdev(values) if len(values)>1 else 0.
    elif method == 'median_mad':
        deviation = 1.4826 * statistics.median(abs(v-statistics.median(values)) for v in values)
    else:
        deviation = 0.
    center = statistics.median(values) if method in ('median_mad','empirical_quantile','empirical_quantile_trapezoid') else mean
    def quantile(probability):
        position=(len(canonical_values)-1)*probability
        left=math.floor(position); right=math.ceil(position)
        return canonical_values[left] + (canonical_values[right]-canonical_values[left])*(position-left)
    vertices = [max(0., center - 2 * deviation), center, min(1., center + 2 * deviation)]
    if method == 'empirical_quantile': vertices = [quantile(.025),quantile(.5),quantile(.975)]
    if method == 'empirical_quantile_trapezoid': vertices = [quantile(.025),quantile(.25),quantile(.75),quantile(.975)]
    return {"triangle": vertices if len(vertices)==3 else None, "possibility_vertices": vertices,
            "shape": 'triangle' if len(vertices)==3 else 'trapezoid',
            "mean": mean, "center": center, "bootstrap_std": deviation if method in ('bootstrap','exact_bootstrap') else None,
            "dispersion": deviation if 'quantile' not in method else None,
            "quantile_definition": 'linear interpolation at (n-1)*p' if 'quantile' in method else None,
            "n_boot": n_boot, "seed": seed,
            "view_count": len(values), "observed_values": values, "method": method,
            "resamples_executed": n_boot if method == 'bootstrap' else 0,
            "seed_used": seed if method == 'bootstrap' else None,
            "assumption": "Controlled views need not be independent or exchangeable; width is diagnostic, not a confidence interval."}


def validate_rule_table(table):
    if not isinstance(table, (list, tuple)) or len(table) != 5 or any(not isinstance(row, (list, tuple)) or len(row) != 5 for row in table):
        raise ValueError("rule table must be complete 5 by 5")
    table = [list(row) for row in table]
    for i in range(5):
        for j in range(5):
            v = table[i][j]
            if isinstance(v, bool) or not isinstance(v, int) or not 0 <= v < 5:
                raise ValueError("rule consequents must be integer levels 0..4")
            if (i and v < table[i - 1][j]) or (j and v < table[i][j - 1]):
                raise ValueError("rule table must be monotone in both antecedents")
    return table


def _validate_vector(vector):
    if not isinstance(vector, (list, tuple)) or len(vector) != 5:
        raise ValueError("DM vector must contain five entries")
    out = [_number(v) for v in vector]
    if any(v < 0 or v > 1 for v in out):
        raise ValueError("DM must lie in [0,1]")
    return out


def rule_node(left, right, table=DEFAULT_RULE_TABLE):
    table = validate_rule_table(table)
    left, right = _validate_vector(left), _validate_vector(right)
    beta, rules = [0.] * 5, []
    for i in range(5):
        for j in range(5):
            strength = min(left[i], right[j])
            consequent = table[i][j]
            beta[consequent] = max(beta[consequent], strength)
            rules.append({"left_level": i, "right_level": j, "consequent": consequent, "strength": strength})
    return {"beta": beta, "rules": rules}


def default_hierarchy(names):
    names = sorted(names)
    if not names:
        raise ValueError("at least one dimension is required")
    if len(names) == 1:
        return names[0]
    split = len(names) // 2
    return [default_hierarchy(names[:split]), default_hierarchy(names[split:])]


def infer_hierarchy(dimensions, rule_table=None, hierarchy=None, node_rules=None, rule_schema_version=1):
    if not dimensions or len(dimensions) > 32:
        raise ValueError("one to 32 dimensions required")
    vectors = {name: _validate_vector(vector) for name, vector in dimensions.items()}
    table = validate_rule_table(rule_table if rule_table is not None else DEFAULT_RULE_TABLE)
    hierarchy = default_hierarchy(vectors) if hierarchy is None else hierarchy
    if isinstance(rule_schema_version, bool) or not isinstance(rule_schema_version, int) or rule_schema_version not in (1, 2):
        raise ValueError("rule_schema_version must be 1 or 2")
    if node_rules is not None and rule_schema_version != 2:
        raise ValueError("node-specific rules require rule_schema_version 2")
    if rule_schema_version == 2 and not isinstance(node_rules, dict):
        raise ValueError("rule schema 2 requires a complete node_rules mapping")
    normalized_rules = {}
    if node_rules is not None:
        for path, asset in node_rules.items():
            if not isinstance(path, str) or not path or not isinstance(asset, dict) or set(asset) != {"version", "table"}:
                raise ValueError("node rule asset requires path, version and table")
            version = asset["version"]
            if not isinstance(version, str) or not version.strip() or len(version) > 100:
                raise ValueError("node rule version must be nonempty text up to 100 characters")
            normalized_rules[path] = {"version": version, "table": validate_rule_table(asset["table"])}
    seen, trace = [], []
    def visit(node, path="root"):
        if len(path) > 130:
            raise ValueError("hierarchy exceeds maximum depth")
        if isinstance(node, str):
            if node not in vectors:
                raise ValueError("hierarchy references an unknown dimension")
            seen.append(node)
            return vectors[node]
        if not isinstance(node, (list, tuple)) or len(node) != 2:
            raise ValueError("hierarchy nodes must be dimension names or binary pairs")
        left, right = visit(node[0], path + ".L"), visit(node[1], path + ".R")
        if rule_schema_version == 2 and path not in normalized_rules:
            raise ValueError("missing rule asset for node " + path)
        asset = normalized_rules.get(path, {"version": "legacy-global-v1", "table": table})
        output = rule_node(left, right, asset["table"])
        trace.append({"node": path, "left": left, "right": right, "rule_version": asset["version"],
                      "rule_table": asset["table"], "rule_sha256": hashlib.sha256(json.dumps(asset, sort_keys=True, separators=(",", ":")).encode()).hexdigest(), **output})
        return output["beta"]
    beta = visit(hierarchy)
    if sorted(seen) != sorted(vectors):
        raise ValueError("hierarchy must use every dimension exactly once")
    if rule_schema_version == 2 and set(normalized_rules) != {row["node"] for row in trace}:
        raise ValueError("node_rules must cover exactly the internal hierarchy nodes")
    total, dc = sum(beta), max(beta)
    ordered = sorted(beta, reverse=True)
    tied = sum(abs(value - dc) <= TOLERANCE for value in beta) > 1
    return {"beta": beta, "raw_dc": dc, "margin": ordered[0] - ordered[1],
            "mark_normalized": sum(v * z for v, z in zip(beta, LEVELS)) / total if total else None,
            "label": None if tied or not total else LABELS[beta.index(dc)],
            "tied": tied, "abstain": not total, "hierarchy": hierarchy, "trace": trace,
            "rule_table": table, "rule_schema_version": rule_schema_version, "node_rules": normalized_rules,
            "raw_dc_meaning": "fuzzy rule support; not probability of correctness"}


def split_conformal_interval(prediction, residuals, max_mark, alpha=0.1):
    prediction, max_mark, alpha = _number(prediction), _number(max_mark), _number(alpha)
    if max_mark <= 0 or not 0 <= prediction <= max_mark or not 0 < alpha < 1:
        raise ValueError("invalid conformal arguments")
    residuals = sorted(_number(r, "residual") for r in residuals)
    if any(r < 0 for r in residuals):
        raise ValueError("residuals must be nonnegative")
    n = len(residuals)
    # Exact decimal-string semantics without dependence on ambient Decimal
    # precision: a rounded-down rank can otherwise narrow the interval unsafely.
    rank = math.ceil((n + 1) * (1 - Fraction(str(alpha))))
    if rank > n:
        # The theoretical order statistic is infinity, NOT the largest residual.
        return {"lower": 0., "upper": max_mark, "quantile": None, "rank": rank,
                "n": n, "alpha": alpha, "full_range": True, "reason": "insufficient_calibration_order_statistic"}
    q = residuals[rank - 1]
    return {"lower": max(0., prediction - q), "upper": min(max_mark, prediction + q),
            "quantile": q, "rank": rank, "n": n, "alpha": alpha, "full_range": False,
            "assumptions": "Marginal coverage requires exchangeability and a frozen predictor/calibration split."}
