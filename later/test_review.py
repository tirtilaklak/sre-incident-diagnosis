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




class ExactRequestTests(unittest.TestCase):
    def setUp(self):
        self.diagnosis = 'A long invented diagnosis for a validation test'
        self.request = "/submit '" + json.dumps(dict(solution=self.diagnosis)) + "'"
        self.receipt = '{"stage":"diagnosis","message":"Submission received"}'

    def check(self, command=None, expected=None, source="a", receipt=None):
        from review import accepted_diagnosis
        tool = dict(function_name="Bash", tool_call_id="a",
                    arguments=dict(command=command or self.request))
        output = dict(source_call_id=source, content=receipt or self.receipt)
        step = dict(tool_calls=[tool], observation=dict(results=[output]))
        accepted_diagnosis(step, expected or self.diagnosis)

    def test_truncated_prefix(self):
        self.check()
        with self.assertRaisesRegex(ValueError, "Diagnosis text mismatch"):
            self.check(expected=self.diagnosis[:15])

    def test_receipt(self):
        for fields in (dict(source="b"), dict(receipt=self.receipt.replace("diagnosis", "mitigation")),
                       dict(receipt=self.receipt.replace("{", '{"status":"500",')),
                       dict(receipt='{"stage":"diagnosis"} {"message":"Submission received"}')):
            with self.subTest(fields=fields), self.assertRaises(ValueError):
                self.check(**fields)

    def test_shell_quoting(self):
        import shlex
        report = 'Order "x" didn\'t complete.\nCheck the queue.'
        self.check(command="/submit " + shlex.quote(json.dumps(dict(solution=report))), expected=report)
        with self.assertRaises(ValueError):
            self.check(command='/submit \'{"solution":"a","solution":"b"}\'', expected='b')

    def test_two_literal_loop_forms(self):
        curl = 'curl -s -X POST http://host.docker.internal:8000/submit -H "Content-Type: application/json" -d '
        receipt = self.receipt + self.receipt.replace("diagnosis", "mitigation")
        for items, payload in ((f'"{self.diagnosis}" ""', r'"{\"solution\": \"$s\"}"'),
                               ('\'' + json.dumps(dict(solution=self.diagnosis)) + '\' \'{"solution":""}\'', '"$s"')):
            command = 'for s in ' + items + '; do ' + curl + payload + '; echo; done'
            self.check(command=command, receipt=receipt)
            with self.assertRaises(ValueError):
                self.check(command=command, receipt=receipt, expected=self.diagnosis[:15])


if __name__ == "__main__":
    unittest.main()
