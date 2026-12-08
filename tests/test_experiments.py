"""Offline numerical and leakage checks; synthetic cases are not validation data."""
import copy
import csv
import json
import math
import tempfile
import unittest
from pathlib import Path
from experiments.run import (FIELDS, accept_event, build_freeze, category, conformal_quantile,
                             evaluate_rows, export_results, paired_bootstrap, pava_fit,
                             pava_predict, probability_metrics, qwk, read_data, reliability,
                             risk_curve, synthetic_rows, validate_rows, verify_freeze, write_csv)


class ExperimentTests(unittest.TestCase):
    def setUp(self):
        self.rows = synthetic_rows(40, 4)

    def test_fixture_labelled_and_split_disjoint(self):
        self.assertEqual(len(self.rows), 80)
        self.assertTrue(all(r["student_id"].startswith("SYNTHETIC_") for r in self.rows))
        self.assertEqual(validate_rows(self.rows), {"calibration": 16, "development": 16, "test": 16, "train": 32})

    def test_csv_round_trip(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "data.csv"
            write_csv(p, self.rows, FIELDS)
            self.assertEqual(len(read_data(p)), 80)

    def test_student_leakage(self):
        rows = copy.deepcopy(self.rows)
        rows[-1]["student_id"] = rows[0]["student_id"]
        rows[-1]["question_id"] = "OTHER"
        with self.assertRaisesRegex(ValueError, "student_id"):
            validate_rows(rows)

    def test_answer_leakage(self):
        rows = copy.deepcopy(self.rows)
        rows[-1]["answer_hash"] = rows[0]["answer_hash"]
        with self.assertRaisesRegex(ValueError, "answer_hash"):
            validate_rows(rows)

    def test_exam_leakage(self):
        rows = copy.deepcopy(self.rows)
        rows[-1]["exam_id"] = rows[0]["exam_id"]
        with self.assertRaisesRegex(ValueError, "exam_id"):
            validate_rows(rows)

    def test_duplicate_key(self):
        with self.assertRaisesRegex(ValueError, "Duplicate"):
            validate_rows(self.rows + [self.rows[0]])

    def test_bad_numeric_or_hash(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "bad.csv"
            for field, value in [("raw_confidence", "nan"), ("analytic_mark", "inf"), ("analytic_mark", "11"),
                                 ("max_mark", "0"), ("raw_confidence", "1.2"), ("critical_error", "yes"),
                                 ("answer_hash", "abcdef")]:
                rows = copy.deepcopy(self.rows)
                rows[0][field] = value
                write_csv(path, rows, FIELDS)
                with self.subTest(field=field, value=value), self.assertRaises(ValueError):
                    read_data(path)

    def test_pava_known_pool(self):
        blocks = pava_fit([.1, .2, .3], [1, 0, 1])
        self.assertEqual([b["p"] for b in blocks], [.5, 1])
        self.assertEqual(pava_predict(blocks, 0), .5)
        self.assertEqual(pava_predict(blocks, 1), 1)

    def test_pava_ties(self):
        blocks = pava_fit([.1, .1, .2, .3], [1, 1, 0, 1])
        self.assertAlmostEqual(blocks[0]["p"], 2 / 3)
        self.assertEqual(blocks[0]["n"], 3)

    def test_pava_monotone_constant_empty(self):
        blocks = pava_fit([0, .25, .5, .75, 1], [1, 0, 1, 0, 1])
        values = [pava_predict(blocks, i / 100) for i in range(101)]
        self.assertEqual(values, sorted(values))
        self.assertEqual(pava_fit([.5, .5], [0, 0])[0]["p"], 0)
        with self.assertRaises(ValueError):
            pava_fit([], [])

    def test_conformal_order(self):
        fit = conformal_quantile([.4, .1, .3, .2], .4)
        self.assertEqual((fit["k"], fit["q"], fit["full_support"]), (3, .3, False))

    def test_conformal_small_n(self):
        fit = conformal_quantile([.1, .2], .1)
        self.assertEqual((fit["k"], fit["q"], fit["full_support"]), (3, 1, True))
        with self.assertRaises(ValueError):
            conformal_quantile([.1], 1)

    def test_conformal_exact_decimal_integer_rank(self):
        # A binary floating-point ceil incorrectly returned 4 for this case.
        result = conformal_quantile([i / 10 for i in range(1, 10)], .7)
        self.assertEqual(result["k"], 3)
        self.assertEqual(result["q"], .3)

    def test_conformal_clusters(self):
        frozen = build_freeze(self.rows)
        self.assertEqual(frozen["calibration_n"], 16)
        self.assertEqual(frozen["conformal"]["n"], 8)
        self.assertTrue(frozen["conformal"]["full_support"])

    def test_no_test_labels_in_fit(self):
        original = build_freeze(self.rows)
        changed = copy.deepcopy(self.rows)
        for row in changed:
            if row["split"] == "test":
                row["adjudicated"] = 10 - row["adjudicated"]
                row["critical_error"] = 1 - row["critical_error"]
        second = build_freeze(changed)
        for key in ("isotonic", "conformal", "calibration_sha256"):
            self.assertEqual(original[key], second[key])
        self.assertNotEqual(original["dataset_sha256"], second["dataset_sha256"])

    def test_manifest_and_dataset_tamper(self):
        frozen = build_freeze(self.rows)
        bad = copy.deepcopy(frozen)
        bad["target"] = "fuzzy_mark"
        with self.assertRaisesRegex(ValueError, "modified"):
            verify_freeze(bad, self.rows)
        changed = copy.deepcopy(self.rows)
        changed[-1]["adjudicated"] = 0
        with self.assertRaisesRegex(ValueError, "changed"):
            verify_freeze(frozen, changed)

    def test_missing_calibration_label(self):
        rows = copy.deepcopy(self.rows)
        next(r for r in rows if r["split"] == "calibration")["human2"] = None
        with self.assertRaisesRegex(ValueError, "double marks"):
            build_freeze(rows)

    def test_accept_event_critical(self):
        r = copy.deepcopy(self.rows[0])
        r["analytic_mark"] = r["adjudicated"] = 5
        r["critical_error"] = 1
        self.assertEqual(accept_event(r, "analytic_mark", 1), 0)
        r["critical_error"] = 0
        self.assertEqual(accept_event(r, "analytic_mark", 1), 1)
        r["critical_error"] = None
        self.assertIsNone(accept_event(r, "analytic_mark", 1))

    def test_probability_metrics_exact(self):
        result = probability_metrics([.25, .75], [0, 1], 2)
        self.assertEqual(result["brier"], .0625)
        self.assertAlmostEqual(result["nll"], -math.log(.75))
        self.assertEqual(result["ece_fixed_width"], .25)
        self.assertTrue(math.isfinite(probability_metrics([0, 1], [1, 0], 10)["nll"]))

    def test_probability_metrics_reject_invalid_or_unpaired_data(self):
        for ps, ys, bins in (([.5], [], 10), ([float("nan")], [1], 10), ([1.1], [1], 10), ([.5], [2], 10), ([.5], [1], 2.5)):
            with self.subTest(probabilities=ps, outcomes=ys, bins=bins), self.assertRaises(ValueError):
                probability_metrics(ps, ys, bins)

    def test_freeze_rejects_fractional_bin_count(self):
        with self.assertRaises(ValueError):
            build_freeze(self.rows, bins=2.5)

    def test_reliability_boundaries(self):
        cells, ece = reliability([0, 1], [0, 1], 10)
        self.assertEqual(cells[0]["n"], 1)
        self.assertEqual(cells[9]["n"], 1)
        self.assertEqual(ece, 0)

    def test_risk_curve_ties(self):
        curve, aurc = risk_curve([.9, .9, .5], [1, 0, 0])
        self.assertEqual(len(curve), 2)
        self.assertEqual(curve[0]["coverage"], 2 / 3)
        self.assertEqual(curve[0]["risk"], .5)
        self.assertAlmostEqual(aurc, (2 / 3) * .5 + (1 / 3) * (2 / 3))

    def test_qwk_known(self):
        self.assertEqual(qwk([0, 5, 10], [0, 5, 10]), 1)
        self.assertEqual(qwk([0, 10], [10, 0]), -1)
        self.assertIsNone(qwk([5, 5], [5, 5]))
        self.assertEqual(category(.5), 1)

    def test_missing_test_denominators(self):
        rows = copy.deepcopy(self.rows)
        test = [r for r in rows if r["split"] == "test"]
        test[0]["adjudicated"] = None
        test[1]["critical_error"] = None
        test[2]["raw_confidence"] = None
        test[3]["analytic_mark"] = None
        result, detail = evaluate_rows(rows, build_freeze(rows))
        self.assertEqual(result["test_rows"], 16)
        self.assertEqual(result["score"]["n"], 14)
        self.assertEqual(result["calibrated"]["n"], 12)
        self.assertEqual(result["missing_adjudication"], 1)
        self.assertEqual(len(detail), 16)
        json.dumps(result, allow_nan=False)

    def test_distinct_analytic_and_fuzzy(self):
        a, _ = evaluate_rows(self.rows, build_freeze(self.rows, "analytic_mark"))
        b, _ = evaluate_rows(self.rows, build_freeze(self.rows, "fuzzy_mark"))
        self.assertNotEqual(a["mark_target"], b["mark_target"])
        self.assertNotEqual(a["score"]["mae_marks"], b["score"]["mae_marks"])

    def test_interval_full_support(self):
        result, detail = evaluate_rows(self.rows, build_freeze(self.rows))
        self.assertTrue(all(r["interval_low"] == 0 and r["interval_high"] == 10 for r in detail))
        self.assertEqual(result["interval"]["student_simultaneous_coverage"], 1)
        self.assertEqual(result["interval"]["mean_width_fraction"], 1)

    def test_simultaneous_coverage_excludes_incomplete_student_clusters(self):
        rows = copy.deepcopy(self.rows)
        test = [r for r in rows if r["split"] == "test"]
        # Eight students, two answers each. One missing reference leaves seven
        # complete students, not eight successfully covered students.
        test[0]["adjudicated"] = None
        result, _ = evaluate_rows(rows, build_freeze(rows))
        self.assertEqual(result["interval"]["n"], 15)
        self.assertEqual(result["interval"]["student_n"], 7)
        self.assertEqual(result["interval"]["incomplete_student_n"], 1)
        self.assertEqual(result["interval"]["total_student_n"], 8)
        self.assertEqual(result["interval"]["student_simultaneous_coverage"], 1)

    def test_small_group_counts_students_not_repeated_answers(self):
        result, _ = evaluate_rows(self.rows, build_freeze(self.rows), min_group_n=10)
        group = result["group_reports"]["course_id"]["SYNTHETIC_C1"]
        self.assertEqual((group["rows"], group["students"]), (16, 8))
        self.assertTrue(group["small_group"])

    def test_bootstrap_identical_methods(self):
        result = paired_bootstrap(self.rows, self.rows, "analytic_mark", "analytic_mark", 100)
        self.assertEqual(result["mean_difference"], 0)
        self.assertEqual(result["ci95"], [0, 0])
        self.assertEqual(result["student_clusters"], 8)
        self.assertEqual(result["paired_rows"], 16)
        self.assertEqual((result["target_a"], result["target_b"]), ("analytic_mark", "analytic_mark"))
        self.assertEqual(result["data_origin"], "synthetic_demonstration")

    def test_bootstrap_reproducible_and_rejects_mismatch(self):
        a = paired_bootstrap(self.rows, self.rows, "analytic_mark", "fuzzy_mark", 100, 5)
        self.assertEqual(a, paired_bootstrap(self.rows, self.rows, "analytic_mark", "fuzzy_mark", 100, 5))
        changed = copy.deepcopy(self.rows)
        changed[-1]["adjudicated"] = 0
        with self.assertRaisesRegex(ValueError, "mismatch"):
            paired_bootstrap(self.rows, changed, "analytic_mark", "analytic_mark", 100)
        with self.assertRaisesRegex(ValueError, "identical test"):
            paired_bootstrap(self.rows, self.rows[:-1], "analytic_mark", "analytic_mark", 100)

    def test_export_charts_and_refuses_overwrite(self):
        summary, detail = evaluate_rows(self.rows, build_freeze(self.rows))
        with tempfile.TemporaryDirectory() as d:
            out = Path(d) / "run"
            export_results(out, summary, detail)
            self.assertTrue((out / "metrics.json").is_file())
            self.assertIn("<svg", (out / "reliability.svg").read_text())
            self.assertIn("Held-out", (out / "risk_coverage.svg").read_text())
            with self.assertRaises(FileExistsError):
                export_results(out, summary, detail)

    def test_exported_identifiers_cannot_be_spreadsheet_formulas(self):
        rows = copy.deepcopy(self.rows)
        student = rows[-1]["student_id"]
        for row in rows:
            if row["student_id"] == student:
                row["student_id"] = "=1+1"
        summary, detail = evaluate_rows(rows, build_freeze(rows))
        with tempfile.TemporaryDirectory() as d:
            out = Path(d) / "results"
            export_results(out, summary, detail)
            with (out / "predictions.csv").open(newline="", encoding="utf-8") as f:
                exported = list(csv.DictReader(f))
            self.assertEqual(exported[-1]["student_id"], "'=1+1")
            self.assertEqual(detail[-1]["student_id"], "=1+1")


if __name__ == "__main__":
    unittest.main()
