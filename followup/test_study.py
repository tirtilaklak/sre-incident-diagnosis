import unittest
from fractions import Fraction

import study


def fixture():
    return [dict(problem_id=pid, attempt=str(i), configuration="example",
                 commit=study.COMMIT, noise="0", initial_diagnosis=str(int(pid in study.PAIR)),
                 mitigation="1") for pid in study.cohort() for i in (1, 2, 3)]


class Checks(unittest.TestCase):
    def test_duplicate_header(self):
        import io
        header = "configuration,commit,noise,problem_id,attempt,initial_diagnosis,mitigation"
        self.assertEqual(list(study.parse_attempts(io.StringIO(header + "\n"))), [])
        for text in (header+",initial_diagnosis",header+"\n1,2,3,4,5,6,7,8"):
            with self.assertRaises(ValueError):
                list(study.parse_attempts(io.StringIO(text)))

    def test_unclosed_grade(self):
        import io, csv
        header = "configuration,commit,noise,problem_id,attempt,initial_diagnosis,mitigation"
        text = header + '\nexample,commit,0,problem,1,0,"1'
        with self.assertRaises(csv.Error):
            list(study.parse_attempts(io.StringIO(text)))

    def test_visibility(self):
        events = list(study.timeline())
        self.assertTrue(all(0 <= e[0] <= e[1] for e in events))
        self.assertEqual([e[2] for e in study.visible(events, 14)],
                         ["screen", "retry", "diagnosis"])
        self.assertEqual([e[2] for e in study.visible(events, 15)][-1], "action")
        for t, k in [(34, 0), (35, 1), (36, 2)]:
            self.assertEqual(sum(e[2] == "processor" for e in study.visible(events, t)), k)
        self.assertEqual([e[2] for e in study.visible(events, 44)][-1], "revision")
        self.assertFalse(any(e[2] == "replay" for e in study.visible(events, 59)))
        self.assertEqual([(e[1], e[3].split()[-1]) for e in events if e[2] == "replay"],
                         [(60, "Fail."), (90, "Pass.")])

    def test_retry_is_necessary(self):
        for n in range(21):
            self.assertEqual(study.replay(True, n), [1] * 20)
            self.assertEqual(study.replay(False, n), [2] * n + [1] * (20 - n))

    def test_rounding(self):
        rows = list(study.rates())
        self.assertEqual(len(rows), 16)
        self.assertEqual(sum(r[-2] == r[-1] for r in rows), 5)
        self.assertEqual([r for r in rows if r[-3] != r[-1]],
                         [("Claude Code", "Claude Sonnet 4.6", False, "D", 164, 196,
                           "0.837", "0.836", "0.836")])

    def test_prospective_score(self):
        rows = fixture()
        self.assertEqual(study.score(rows), ({"pair": [0, 6], "eleven": [33, 33]}, 1))
        for r in rows:
            if r["problem_id"] in study.PAIR and r["attempt"] == "1":
                r["initial_diagnosis"] = "0"
        self.assertEqual(study.score(rows)[1], Fraction(2, 3))
        for r in rows:
            if r["problem_id"] in study.PAIR:
                r["mitigation"] = "0"
        self.assertIsNone(study.score(rows)[1])

    def test_reject_invalid_submissions(self):
        rows = fixture()
        for bad in [rows[:-1], rows + rows[:1], rows[:-1] + rows[:1]]:
            with self.assertRaises(ValueError):
                study.score(bad)
        for k, v in [("commit", "later"), ("noise", "1"), ("configuration", "other"),
                     ("mitigation", ""), ("initial_diagnosis", "2"), ("problem_id", "other")]:
            with self.subTest(k=k), self.assertRaises(ValueError):
                study.score([{**rows[0], k: v}, *rows[1:]])


if __name__ == "__main__":
    unittest.main()
