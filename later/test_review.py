import csv
import json
import unittest

from review import ROOT, SHA, grades, stage_seen, unpack


class ReviewTests(unittest.TestCase):
    def test_bad_input(self):
        with self.assertRaises(ValueError):
            unpack(b"wrong archive")

    def test_missing(self):
        self.assertEqual(grades({"Diagnosis.success": "False"}), ("False", ""))
        with self.assertRaises(ValueError):
            grades({"Mitigation.success": "N/A"})

    def test_distinct_receipts(self):
        text = '{"stage":"diagnosis","message":"Submission received"}'
        self.assertTrue(stage_seen(text, "diagnosis"))
        self.assertFalse(stage_seen(text, "mitigation"))
        self.assertFalse(stage_seen('{"stage":"diagnosis"}', "diagnosis"))

    def test_report(self):
        stats = json.loads((ROOT / "summary.json").read_text())
        self.assertEqual(stats["archive_sha256"], SHA)
        matrix = stats["diagnosis_by_mitigation"]
        self.assertEqual(sum(sum(v.values()) for v in matrix.values()), 255)
        self.assertEqual(sum(v["missing"] for v in matrix.values()), 15)
        with (ROOT / "cases.csv").open(newline="") as f:
            cases = list(csv.DictReader(f))
        self.assertEqual(len(cases), matrix["False"]["True"])
        writes = [r for r in cases if r["prior_workload_steps"]]
        self.assertEqual(len(writes), 2)
        self.assertEqual(len({r["problem_id"] for r in writes}), 1)
        self.assertEqual(sum(bool(r["prior_probe_steps"]) for r in cases), 4)
        self.assertEqual(sum(r["diagnosis_step"] == r["mitigation_step"] for r in cases), 2)
        self.assertEqual(sum(r["recovery_response_after_last_write"] == "True" for r in cases), 3)


if __name__ == "__main__":
    unittest.main()
