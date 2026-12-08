"""Leakage-resistant offline evaluation. Python 3.11 standard library only.

Run ``python -m experiments.run --help`` from the project root. No database writes,
network calls, auto-grading activation, or automatic model training are performed.
"""
from __future__ import annotations

import argparse
import bisect
import csv
import hashlib
import html
import json
import math
import random
import statistics
from collections import Counter, defaultdict
from datetime import datetime, timezone
from fractions import Fraction
from pathlib import Path

VERSION = "certigrade-offline-2"
SPLITS = {"train", "development", "calibration", "test"}
FIELDS = ["student_id", "question_id", "course_id", "exam_id", "split", "answer_hash",
          "max_mark", "predicted", "analytic_mark", "fuzzy_mark", "human1", "human2",
          "adjudicated", "critical_error", "raw_confidence", "group"]
REQUIRED = {"student_id", "question_id", "split", "answer_hash", "max_mark",
            "human1", "human2", "adjudicated", "critical_error", "raw_confidence"}
TARGETS = {"predicted", "analytic_mark", "fuzzy_mark"}
NUMERIC = TARGETS | {"max_mark", "human1", "human2", "adjudicated", "raw_confidence"}


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()


def digest(value):
    return hashlib.sha256(canonical(value)).hexdigest()


def write_json(path, value):
    Path(path).write_text(json.dumps(value, indent=2, sort_keys=True, allow_nan=False) + "\n", encoding="utf-8")


def row_key(row):
    return (row["student_id"], row["question_id"], row.get("exam_id", ""))


def read_data(path, target="analytic_mark"):
    if target not in TARGETS:
        raise ValueError("Unknown mark target")
    with Path(path).open(newline="", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        if reader.fieldnames is None or len(set(reader.fieldnames)) != len(reader.fieldnames):
            raise ValueError("CSV header is missing or contains duplicate columns")
        missing = (REQUIRED | {target}) - set(reader.fieldnames)
        if missing:
            raise ValueError("Missing columns: " + ", ".join(sorted(missing)))
        rows = []
        for line, raw in enumerate(reader, 2):
            if None in raw or any(v is None for v in raw.values()):
                raise ValueError(f"Row {line}: malformed CSV column count")
            row = {k: v.strip() for k, v in raw.items()}
            for field in ("student_id", "question_id", "split", "answer_hash"):
                if not row[field]:
                    raise ValueError(f"Row {line}: empty {field}")
            if row["split"] not in SPLITS:
                raise ValueError(f"Row {line}: invalid split")
            if len(row["answer_hash"]) != 64 or any(c not in "0123456789abcdef" for c in row["answer_hash"]):
                raise ValueError(f"Row {line}: answer_hash must be lowercase SHA-256 hex")
            for field in NUMERIC & row.keys():
                if row[field] == "":
                    row[field] = None
                else:
                    try:
                        row[field] = float(row[field])
                    except ValueError as exc:
                        raise ValueError(f"Row {line}: {field} must be a number or blank") from exc
                    if not math.isfinite(row[field]):
                        raise ValueError(f"Row {line}: nonfinite {field}")
            maximum = row["max_mark"]
            if maximum is None or maximum <= 0:
                raise ValueError(f"Row {line}: max_mark must be positive")
            for field in (TARGETS | {"human1", "human2", "adjudicated"}) & row.keys():
                if row[field] is not None and not 0 <= row[field] <= maximum:
                    raise ValueError(f"Row {line}: {field} outside [0,max_mark]")
            if row["raw_confidence"] is not None and not 0 <= row["raw_confidence"] <= 1:
                raise ValueError(f"Row {line}: raw_confidence outside [0,1]")
            if row["critical_error"] not in ("", "0", "1"):
                raise ValueError(f"Row {line}: critical_error must be 0, 1, or blank")
            row["critical_error"] = None if row["critical_error"] == "" else int(row["critical_error"])
            rows.append(row)
    validate_rows(rows)
    return rows


def validate_rows(rows):
    if not rows:
        raise ValueError("Dataset contains no rows")
    owners = {"student_id": {}, "answer_hash": {}, "exam_id": {}}
    seen = set()
    for row in rows:
        if row_key(row) in seen:
            raise ValueError("Duplicate response key: " + str(row_key(row)))
        seen.add(row_key(row))
        for field, values in owners.items():
            value = row.get(field)
            if not value:
                continue
            previous = values.setdefault(value, row["split"])
            if previous != row["split"]:
                raise ValueError(f"Cross-split leakage: {field} {value!r} in {previous} and {row['split']}")
    return {s: sum(r["split"] == s for r in rows) for s in sorted(SPLITS)}


def pava_fit(xs, ys):
    """Equal-weight isotonic least squares, pooling ties before PAVA."""
    if not xs or len(xs) != len(ys):
        raise ValueError("Calibration arrays must have equal nonzero lengths")
    tied = defaultdict(list)
    for x, y in zip(xs, ys):
        if not math.isfinite(x) or not math.isfinite(y) or not 0 <= x <= 1 or not 0 <= y <= 1:
            raise ValueError("PAVA values must be finite in [0,1]")
        tied[x].append(y)
    blocks = []
    for x in sorted(tied):
        block = {"lo": x, "hi": x, "n": len(tied[x]), "sum": sum(tied[x])}
        blocks.append(block)
        while len(blocks) >= 2 and blocks[-2]["sum"] / blocks[-2]["n"] > blocks[-1]["sum"] / blocks[-1]["n"]:
            b = blocks.pop()
            a = blocks.pop()
            blocks.append({"lo": a["lo"], "hi": b["hi"], "n": a["n"] + b["n"], "sum": a["sum"] + b["sum"]})
    return [{"lo": b["lo"], "hi": b["hi"], "n": b["n"], "p": b["sum"] / b["n"]} for b in blocks]


def pava_predict(blocks, x):
    # Step function at the midpoint of adjacent fitted blocks; constant tails.
    if not blocks or not math.isfinite(x) or not 0 <= x <= 1:
        raise ValueError("Invalid isotonic prediction")
    cutpoints = [(a["hi"] + b["lo"]) / 2 for a, b in zip(blocks, blocks[1:])]
    return blocks[bisect.bisect_right(cutpoints, x)]["p"]


def conformal_quantile(residuals, alpha):
    """Split conformal order statistic on normalized [0,1] residuals.

    k = ceil((n+1)(1-alpha)); k>n means full support [0,1], not max residual.
    """
    if not 0 < alpha < 1 or not residuals:
        raise ValueError("Conformal fit requires residuals and alpha in (0,1)")
    if any(not math.isfinite(r) or not 0 <= r <= 1 for r in residuals):
        raise ValueError("Normalized residuals must be finite in [0,1]")
    rank = (len(residuals) + 1) * (1 - Fraction(str(alpha)))
    k = -(-rank.numerator // rank.denominator)
    return {"n": len(residuals), "k": k, "alpha": alpha,
            "q": 1.0 if k > len(residuals) else sorted(residuals)[k - 1],
            "full_support": k > len(residuals)}


def accept_event(row, target, tolerance):
    if row.get(target) is None or row["adjudicated"] is None or row["critical_error"] is None:
        return None
    return int(abs(row[target] - row["adjudicated"]) * 10 / row["max_mark"] <= tolerance + 1e-12 and row["critical_error"] == 0)


def build_freeze(rows, target="analytic_mark", tolerance=1.0, alpha=0.1, bins=10, metadata=None):
    if target not in TARGETS or not math.isfinite(tolerance) or not 0 <= tolerance <= 10 or isinstance(bins, bool) or not isinstance(bins, int) or not 2 <= bins <= 100:
        raise ValueError("Invalid target, tolerance, or bin count")
    validate_rows(rows)
    cal = [r for r in rows if r["split"] == "calibration"]
    if not cal:
        raise ValueError("No calibration rows")
    required = [target, "human1", "human2", "adjudicated", "critical_error", "raw_confidence"]
    missing = sum(any(r.get(f) is None for f in required) for r in cal)
    if missing:
        raise ValueError(f"{missing} calibration rows lack predictions, confidence, double marks, adjudication, or critical labels")
    # Conformal calibration uses the maximum residual per student. This handles
    # repeated answers by the same student and targets simultaneous coverage for
    # all observed answers of a new exchangeable student cluster.
    cluster_residuals = defaultdict(list)
    for r in cal:
        cluster_residuals[r["student_id"]].append(abs(r[target] - r["adjudicated"]) / r["max_mark"])
    block = pava_fit([r["raw_confidence"] for r in cal], [accept_event(r, target, tolerance) for r in cal])
    result = {"tool_version": VERSION, "target": target, "tolerance_per_10_marks": tolerance,
              "bins": bins, "dataset_sha256": digest(rows), "split_counts": validate_rows(rows),
              "calibration_sha256": digest(cal), "calibration_n": len(cal),
              "calibration_students": len(cluster_residuals), "isotonic": block,
              "conformal": conformal_quantile([max(rs) for rs in cluster_residuals.values()], alpha),
              "interval_unit": "student-cluster maximum residual; exchangeable new student clusters",
              "event": "absolute normalized mark error <= tolerance AND critical_error == 0",
              "qwk_scale": "0..10; half-up rounded normalized marks",
              "data_origin": "synthetic_demonstration" if all(r["student_id"].startswith("SYNTHETIC_") for r in rows) else "user_supplied_unverified",
              "method_metadata": metadata or {},
              "mode": "offline_research_only", "auto_release": False}
    result["manifest_sha256"] = digest(result)
    return result


def verify_freeze(frozen, rows):
    body = {k: v for k, v in frozen.items() if k != "manifest_sha256"}
    if frozen.get("manifest_sha256") != digest(body):
        raise ValueError("Frozen manifest was modified or corrupted")
    if frozen.get("tool_version") != VERSION:
        raise ValueError("Manifest tool version differs; create a new documented run")
    if frozen["dataset_sha256"] != digest(rows):
        raise ValueError("Dataset changed after freeze; do not overwrite the primary run")


def average(xs):
    return statistics.mean(xs) if xs else None


def qwk(observed, predicted):
    if len(observed) != len(predicted) or not observed:
        return None
    n = len(observed)
    a, b = Counter(observed), Counter(predicted)
    actual = sum((x - y) ** 2 for x, y in zip(observed, predicted)) / n
    expected = sum(nx * ny * (x - y) ** 2 for x, nx in a.items() for y, ny in b.items()) / (n * n)
    return None if expected == 0 else 1 - actual / expected


def category(value):
    return max(0, min(10, int(math.floor(value + 0.5))))


def reliability(probabilities, outcomes, bins=10):
    cells = [[] for _ in range(bins)]
    for p, y in zip(probabilities, outcomes):
        cells[min(bins - 1, int(p * bins))].append((p, y))
    records = []
    for i, cell in enumerate(cells):
        records.append({"bin": i, "left": i / bins, "right": (i + 1) / bins, "n": len(cell),
                        "mean_probability": average([x[0] for x in cell]), "observed_rate": average([x[1] for x in cell])})
    ece = sum(c["n"] * abs(c["mean_probability"] - c["observed_rate"]) for c in records if c["n"]) / len(probabilities) if probabilities else None
    return records, ece


def risk_curve(probabilities, outcomes):
    """Tie-group thresholds; no arbitrary label-dependent ordering within ties."""
    tied = defaultdict(list)
    for p, y in zip(probabilities, outcomes):
        tied[p].append(y)
    records, count, failures = [], 0, 0
    n = len(probabilities)
    for p in sorted(tied, reverse=True):
        count += len(tied[p])
        failures += sum(1 - y for y in tied[p])
        records.append({"threshold": p, "accepted_n": count, "coverage": count / n, "risk": failures / count})
    previous, aurc = 0, 0.0
    for r in records:
        aurc += (r["coverage"] - previous) * r["risk"]
        previous = r["coverage"]
    return records, aurc if records else None


def probability_metrics(probabilities, outcomes, bins):
    if len(probabilities) != len(outcomes):
        raise ValueError("Probability and outcome arrays must have equal lengths")
    if isinstance(bins, bool) or not isinstance(bins, int) or not 2 <= bins <= 100:
        raise ValueError("Bin count must be an integer from 2 to 100")
    if any(isinstance(p, bool) or not isinstance(p, (int, float)) or not math.isfinite(p) or not 0 <= p <= 1 for p in probabilities):
        raise ValueError("Probabilities must be finite in [0,1]")
    if any(y not in (0, 1) for y in outcomes):
        raise ValueError("Outcomes must be binary")
    cells, ece = reliability(probabilities, outcomes, bins)
    curve, aurc = risk_curve(probabilities, outcomes)
    return {"n": len(outcomes), "brier": average([(p - y) ** 2 for p, y in zip(probabilities, outcomes)]),
            "nll": average([-math.log(max(1e-15, min(1 - 1e-15, p if y else 1 - p))) for p, y in zip(probabilities, outcomes)]),
            "ece_fixed_width": ece, "reliability": cells, "risk_coverage": curve,
            "aurc_tie_group_right_step": aurc}


def score_metrics(rows, target, tolerance):
    eligible = [r for r in rows if r.get(target) is not None and r["adjudicated"] is not None]
    errors = [r[target] - r["adjudicated"] for r in eligible]
    norm = [e * 10 / r["max_mark"] for e, r in zip(errors, eligible)]
    return {"n": len(eligible), "mae_marks": average([abs(e) for e in errors]),
            "rmse_marks": math.sqrt(average([e * e for e in errors])) if errors else None,
            "mae_per_10_marks": average([abs(e) for e in norm]),
            "rmse_per_10_marks": math.sqrt(average([e * e for e in norm])) if norm else None,
            "bias_per_10_marks": average(norm),
            "exact_rate": average([int(abs(e) < 1e-9) for e in errors]),
            "within_tolerance_rate": average([int(abs(e) <= tolerance + 1e-12) for e in norm]),
            "large_error_ge_2_per_10_rate": average([int(abs(e) >= 2 - 1e-12) for e in norm]),
            "qwk": qwk([category(r["adjudicated"] * 10 / r["max_mark"]) for r in eligible],
                       [category(r[target] * 10 / r["max_mark"]) for r in eligible])}


def evaluate_rows(rows, frozen, min_group_n=20):
    verify_freeze(frozen, rows)
    if isinstance(min_group_n, bool) or not isinstance(min_group_n, int) or min_group_n < 1:
        raise ValueError("min_group_n must be positive")
    target, tol = frozen["target"], frozen["tolerance_per_10_marks"]
    test = [r for r in rows if r["split"] == "test"]
    if not test:
        raise ValueError("No test rows")
    eligible = [r for r in test if r.get(target) is not None and r["adjudicated"] is not None]
    calibrated, raw, outcomes, detail = [], [], [], []
    cluster_covered = defaultdict(list)
    q = frozen["conformal"]["q"]
    for r in test:
        y = accept_event(r, target, tol)
        p = pava_predict(frozen["isotonic"], r["raw_confidence"]) if r["raw_confidence"] is not None else None
        if y is not None and p is not None:
            calibrated.append(p)
            raw.append(r["raw_confidence"])
            outcomes.append(y)
        pred = r.get(target)
        lo = max(0, pred - q * r["max_mark"]) if pred is not None else None
        hi = min(r["max_mark"], pred + q * r["max_mark"]) if pred is not None else None
        covered = None if pred is None or r["adjudicated"] is None else int(lo - 1e-12 <= r["adjudicated"] <= hi + 1e-12)
        # Simultaneous student coverage needs every answer observed. Silently
        # dropping a missing answer would overstate full-cluster coverage.
        cluster_covered[r["student_id"]].append(covered)
        detail.append({"student_id": r["student_id"], "question_id": r["question_id"],
                       "exam_id": r.get("exam_id", ""), "mark_target": target, "prediction": pred,
                       "reference": r["adjudicated"], "raw_confidence": r["raw_confidence"],
                       "calibrated_probability": p, "acceptable_event": y,
                       "interval_low": lo, "interval_high": hi, "interval_covered": covered})
    hh = [r for r in test if r["human1"] is not None and r["human2"] is not None]
    human_errors = [(r["human1"] - r["human2"]) * 10 / r["max_mark"] for r in hh]
    groups = {}
    for field in ("course_id", "question_id", "group"):
        group_rows = defaultdict(list)
        for r in test:
            group_rows[r.get(field) or "(missing)"].append(r)
        groups[field] = {key: {"rows": len(value), "students": len({r['student_id'] for r in value}),
                              "small_group": len({r['student_id'] for r in value}) < min_group_n,
                              "small_group_unit": "independent students",
                              "score": score_metrics(value, target, tol)} for key, value in sorted(group_rows.items())}
    valid_intervals = [r for r in detail if r["interval_covered"] is not None]
    complete_clusters = [v for v in cluster_covered.values() if all(x is not None for x in v)]
    result = {"tool_version": VERSION, "manifest_sha256": frozen["manifest_sha256"], "mode": "offline_research_only",
              "data_origin": frozen["data_origin"], "method_metadata": frozen["method_metadata"],
              "mark_target": target, "test_rows": len(test), "test_students": len({r["student_id"] for r in test}),
              "missing_prediction": sum(r.get(target) is None for r in test),
              "missing_adjudication": sum(r["adjudicated"] is None for r in test),
              "missing_critical_label": sum(r["critical_error"] is None for r in test),
              "missing_confidence": sum(r["raw_confidence"] is None for r in test),
              "score": score_metrics(test, target, tol),
              "calibrated": probability_metrics(calibrated, outcomes, frozen["bins"]),
              "raw_diagnostic_probability_benchmark": probability_metrics(raw, outcomes, frozen["bins"]),
              "human_disagreement": {"n": len(hh), "mae_per_10_marks": average([abs(x) for x in human_errors]),
                                     "within_tolerance_rate": average([int(abs(x) <= tol + 1e-12) for x in human_errors]),
                                     "qwk": qwk([category(r["human1"] * 10 / r["max_mark"]) for r in hh], [category(r["human2"] * 10 / r["max_mark"]) for r in hh])},
              "interval": {"n": len(valid_intervals), "student_n": len(complete_clusters),
                           "incomplete_student_n": len(cluster_covered) - len(complete_clusters),
                           "total_student_n": len(cluster_covered),
                           "answer_coverage": average([r["interval_covered"] for r in valid_intervals]),
                           "student_simultaneous_coverage": average([int(all(v)) for v in complete_clusters]),
                           "student_coverage_denominator": "students with all test answers having predictions and references",
                           "mean_width_marks": average([r["interval_high"] - r["interval_low"] for r in valid_intervals]),
                           "mean_width_fraction": average([(min(r["max_mark"], r[target] + q * r["max_mark"]) - max(0, r[target] - q * r["max_mark"])) / r["max_mark"] for r in eligible]),
                           "nominal_coverage": 1 - frozen["conformal"]["alpha"], "unit": frozen["interval_unit"]},
              "group_reports": groups,
              "limitations": ["Confidence/intervals require representative calibration and exchangeable student clusters.",
                              "Raw diagnostic confidence is not a validated probability; its probability metrics are benchmarks only.",
                              "Complete-case denominators are explicit. Missing data may bias results.",
                              "Fixed-width ECE differs from the source report's equal-mass proposal; binning is frozen here.",
                              "Observed test risk curves must never be used to choose an operational threshold.",
                              "Point estimates are research diagnostics, not a deployment authorization."]}
    return result, detail


def percentile(values, fraction):
    values = sorted(values)
    pos = (len(values) - 1) * fraction
    a, b = math.floor(pos), math.ceil(pos)
    return values[a] * (b - pos) + values[b] * (pos - a) if a != b else values[a]


def paired_bootstrap(rows_a, rows_b, target_a, target_b, repetitions=1000, seed=42):
    """Paired student-cluster bootstrap of MAE(A)-MAE(B); no row bootstrap."""
    if target_a not in TARGETS or target_b not in TARGETS:
        raise ValueError("Unknown comparison mark target")
    if repetitions < 100:
        raise ValueError("Use at least 100 bootstrap repetitions")
    a = {row_key(r): r for r in rows_a if r["split"] == "test"}
    b = {row_key(r): r for r in rows_b if r["split"] == "test"}
    if set(a) != set(b):
        raise ValueError("Comparison methods must have identical test response keys")
    clusters = defaultdict(list)
    skipped = 0
    for key in sorted(a):
        x, y = a[key], b[key]
        if any(x.get(k) != y.get(k) for k in ("adjudicated", "max_mark", "human1", "human2", "answer_hash", "course_id", "group")):
            raise ValueError("Comparison reference/identity metadata mismatch: " + str(key))
        if x.get(target_a) is None or y.get(target_b) is None or x["adjudicated"] is None:
            skipped += 1
            continue
        delta = (abs(x[target_a] - x["adjudicated"]) - abs(y[target_b] - y["adjudicated"])) * 10 / x["max_mark"]
        clusters[x["student_id"]].append(delta)
    students = sorted(clusters)
    if not students:
        raise ValueError("No paired complete test cases")
    values = [v for s in students for v in clusters[s]]
    result = {"tool_version": VERSION, "target_a": target_a, "target_b": target_b,
              "data_origin": "synthetic_demonstration" if all(r["student_id"].startswith("SYNTHETIC_") for r in rows_a + rows_b) else "user_supplied_unverified",
              "contrast": "MAE(A)-MAE(B), per 10 marks; negative favors A", "paired_rows": len(values),
              "excluded_missing_rows": skipped, "student_clusters": len(students), "mean_difference": average(values),
              "repetitions": repetitions, "seed": seed, "ci95": None,
              "method": "paired student-cluster percentile bootstrap, response-weighted MAE"}
    if len(students) < 2:
        result["warning"] = "Only one independent student cluster; interval is not estimable"
        return result
    rng = random.Random(seed)
    boot = []
    for _ in range(repetitions):
        sample = [v for s in rng.choices(students, k=len(students)) for v in clusters[s]]
        boot.append(average(sample))
    result["ci95"] = [percentile(boot, 0.025), percentile(boot, 0.975)]
    if len(students) < 20:
        result["warning"] = "Fewer than 20 clusters; uncertainty estimates may be unstable"
    return result


def write_csv(path, rows, fields=None, spreadsheet_safe=False):
    fields = fields or (list(rows[0]) if rows else [])
    def cell(value):
        if spreadsheet_safe and isinstance(value, str) and value.lstrip(" \t\r\n\ufeff").startswith(("=", "+", "-", "@")):
            return "'" + value
        return value
    with Path(path).open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fields, extrasaction="ignore")
        writer.writeheader()
        writer.writerows({key: cell(value) for key, value in row.items()} for row in rows)


def plot_svg(path, title, points, xlabel, ylabel, diagonal=False):
    # Precise, standalone plot of calculated values, no generated imagery.
    width, height, margin = 660, 470, 65
    def xy(x, y):
        return margin + x * (width - 2 * margin), height - margin - y * (height - 2 * margin)
    parts = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" role="img" aria-label="{html.escape(title)}">',
             '<rect width="100%" height="100%" fill="white"/>',
             f'<text x="330" y="25" text-anchor="middle" font-size="17" font-family="sans-serif">{html.escape(title)}</text>']
    for i in range(6):
        v = i / 5
        x, y = xy(v, v)
        parts += [f'<path d="M {x} {margin} V {height-margin} M {margin} {y} H {width-margin}" stroke="#ddd" fill="none"/>',
                  f'<text x="{x}" y="{height-margin+20}" text-anchor="middle" font-size="12">{v:.1f}</text>',
                  f'<text x="{margin-12}" y="{y+4}" text-anchor="end" font-size="12">{v:.1f}</text>']
    if diagonal:
        x1, y1 = xy(0, 0)
        x2, y2 = xy(1, 1)
        parts.append(f'<path d="M {x1} {y1} L {x2} {y2}" stroke="#888" stroke-dasharray="5 5"/>')
    for x, y in points:
        px, py = xy(x, y)
        parts.append(f'<circle cx="{px:.2f}" cy="{py:.2f}" r="5" fill="#123d6b"><title>{x:.6f}, {y:.6f}</title></circle>')
    if points and not diagonal:
        coords = " ".join(f"{xy(x,y)[0]:.2f},{xy(x,y)[1]:.2f}" for x, y in points)
        parts.append(f'<polyline points="{coords}" fill="none" stroke="#123d6b" stroke-width="2"/>')
    parts += [f'<text x="330" y="455" text-anchor="middle" font-size="14">{html.escape(xlabel)}</text>',
              f'<text transform="translate(18 235) rotate(-90)" text-anchor="middle" font-size="14">{html.escape(ylabel)}</text>', '</svg>']
    Path(path).write_text("\n".join(parts), encoding="utf-8")


def export_results(outdir, summary, detail):
    out = Path(outdir)
    out.mkdir(parents=True, exist_ok=False)
    write_json(out / "metrics.json", summary)
    write_csv(out / "predictions.csv", detail, spreadsheet_safe=True)
    cal = summary["calibrated"]
    write_csv(out / "reliability.csv", cal["reliability"], spreadsheet_safe=True)
    write_csv(out / "risk_coverage.csv", cal["risk_coverage"], ["threshold", "accepted_n", "coverage", "risk"], spreadsheet_safe=True)
    origin = "SYNTHETIC ONLY" if summary["data_origin"] == "synthetic_demonstration" else "OFFLINE / UNVERIFIED"
    plot_svg(out / "reliability.svg", "Held-out reliability — " + origin,
             [(c["mean_probability"], c["observed_rate"]) for c in cal["reliability"] if c["n"]], "Mean calibrated probability", "Observed acceptable-event rate", True)
    plot_svg(out / "risk_coverage.svg", "Held-out risk / coverage — " + origin,
             [(c["coverage"], c["risk"]) for c in cal["risk_coverage"]], "Hypothetical accepted fraction", "Observed unacceptable-event rate")
    (out / "README.txt").write_text("OFFLINE RESEARCH ONLY. Check the dataset origin. Synthetic examples provide no evidence of real accuracy. No routing policy or live marks are changed. The manifest identifies the frozen run. Do not tune using these test results.\n", encoding="utf-8")


def synthetic_rows(students=160, seed=42):
    if students < 20:
        raise ValueError("Use at least 20 synthetic students")
    rng = random.Random(seed)
    rows = []
    for i in range(students):
        fraction = i / students
        split = "train" if fraction < .4 else "development" if fraction < .6 else "calibration" if fraction < .8 else "test"
        for j in range(2):
            reference = float(rng.randrange(0, 11))
            noise = rng.choice([0, 0, .5, -.5, 1.5, -2])
            analytic = min(10, max(0, reference + noise))
            fuzzy = min(10, max(0, analytic + rng.choice([-.4, 0, .4])))
            row = {"student_id": f"SYNTHETIC_S{i:04d}", "question_id": f"SYNTHETIC_Q{j+1}", "course_id": "SYNTHETIC_C1",
                   "exam_id": "SYNTHETIC_" + split, "split": split,
                   "answer_hash": hashlib.sha256(f"SYNTHETIC ANSWER ONLY {seed} {i} {j}".encode()).hexdigest(),
                   "max_mark": 10, "predicted": analytic, "analytic_mark": analytic, "fuzzy_mark": round(fuzzy, 3),
                   "human1": min(10, max(0, reference + rng.choice([0, 0, -1, 1]))),
                   "human2": min(10, max(0, reference + rng.choice([0, 0, -1, 1]))),
                   "adjudicated": reference, "critical_error": int(rng.random() < .04),
                   "raw_confidence": round(min(.99, max(.01, .9 - abs(noise) * .2 + rng.uniform(-.12, .12))), 4),
                   "group": "SYNTHETIC_GROUP_A" if i % 2 else "SYNTHETIC_GROUP_B"}
            rows.append(row)
    return rows


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    synth = commands.add_parser("synthetic", help="Create explicitly synthetic workflow data")
    synth.add_argument("--out", required=True)
    synth.add_argument("--students", type=int, default=160)
    synth.add_argument("--seed", type=int, default=42)
    val = commands.add_parser("validate")
    val.add_argument("csv")
    val.add_argument("--target", choices=sorted(TARGETS), default="analytic_mark")
    fit = commands.add_parser("fit", help="Fit using calibration split only, freeze configuration")
    fit.add_argument("csv")
    fit.add_argument("--target", choices=sorted(TARGETS), default="analytic_mark")
    fit.add_argument("--tolerance", type=float, default=1.0, help="Acceptable absolute error per 10 marks")
    fit.add_argument("--alpha", type=float, default=.1)
    fit.add_argument("--bins", type=int, default=10)
    fit.add_argument("--out", required=True)
    fit.add_argument("--metadata", help="JSON method registry: model/prompt/package versions, seed, configuration")
    ev = commands.add_parser("evaluate", help="Evaluate once against frozen dataset/configuration")
    ev.add_argument("csv")
    ev.add_argument("--frozen", required=True)
    ev.add_argument("--out", required=True)
    ev.add_argument("--min-group-n", type=int, default=20)
    for name in ("compare", "ablation"):
        cmp = commands.add_parser(name, help="Paired comparison of precomputed, genuinely executed methods")
        cmp.add_argument("csv_a")
        cmp.add_argument("csv_b")
        cmp.add_argument("--target-a", choices=sorted(TARGETS), default="analytic_mark")
        cmp.add_argument("--target-b", choices=sorted(TARGETS), default="analytic_mark")
        cmp.add_argument("--repetitions", type=int, default=1000)
        cmp.add_argument("--seed", type=int, default=42)
        cmp.add_argument("--out", required=True)
    args = parser.parse_args(argv)
    try:
        if args.command == "synthetic":
            if Path(args.out).exists():
                raise ValueError("Output already exists; choose a new file")
            rows = synthetic_rows(args.students, args.seed)
            write_csv(args.out, rows, FIELDS)
            print(json.dumps({"origin": "SYNTHETIC_DEMONSTRATION_ONLY", "rows": len(rows), "out": args.out}))
        elif args.command == "validate":
            rows = read_data(args.csv, args.target)
            print(json.dumps({"rows": len(rows), "splits": validate_rows(rows), "sha256": digest(rows)}))
        elif args.command == "fit":
            if Path(args.out).exists():
                raise ValueError("Frozen manifest exists; choose a new version")
            rows = read_data(args.csv, args.target)
            metadata = json.loads(Path(args.metadata).read_text(encoding="utf-8")) if args.metadata else {}
            if not isinstance(metadata, dict):
                raise ValueError("Method metadata must be a JSON object")
            frozen = build_freeze(rows, args.target, args.tolerance, args.alpha, args.bins, metadata)
            write_json(args.out, frozen)
            print(json.dumps({"out": args.out, "calibration_n": frozen["calibration_n"], "manifest_sha256": frozen["manifest_sha256"]}))
        elif args.command == "evaluate":
            frozen = json.loads(Path(args.frozen).read_text(encoding="utf-8"))
            rows = read_data(args.csv, frozen["target"])
            summary, detail = evaluate_rows(rows, frozen, args.min_group_n)
            export_results(args.out, summary, detail)
            print(json.dumps({"out": args.out, "test_rows": summary["test_rows"], "score": summary["score"]}))
        else:
            if Path(args.out).exists():
                raise ValueError("Comparison output exists; choose a new version")
            a, b = read_data(args.csv_a, args.target_a), read_data(args.csv_b, args.target_b)
            result = paired_bootstrap(a, b, args.target_a, args.target_b, args.repetitions, args.seed)
            result.update({"dataset_a_sha256": digest(a), "dataset_b_sha256": digest(b), "analysis": args.command})
            write_json(args.out, result)
            print(json.dumps(result))
    except (ValueError, OSError, KeyError, TypeError) as exc:
        parser.exit(2, f"error: {exc}\n")


if __name__ == "__main__":
    main()
