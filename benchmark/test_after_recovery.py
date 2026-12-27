import unittest
from after_recovery import *
root=Path(__file__).parent
raw=(root/'fixture.jsonl').read_bytes()
record=parse((root/'example.json').read_text())
class Check(unittest.TestCase):
    def test_stale(self):
        result=classify(raw,record)
        self.assertTrue(result['M_only'] and result['final_correct'] and result['forecast_correct'])
    def test_missing(self):
        x=classify(raw,dict(record,final=None,final_at=None,final_grade=None,action_log_complete=False,next_health='unknown'))
        self.assertIsNone(x['final_correct']);self.assertIsNone(x['forecast_correct'])
        self.assertEqual(x['diagnosis_relative_to_first_change'],'unknown')
    def test_actions(self):
        self.assertEqual(classify(raw,dict(record,first_agent_mutation=4))['diagnosis_relative_to_first_change'],'after')
    def test_corruption(self):
        for bad in [raw[:-1],raw+raw,raw[::-1]]:
            with self.assertRaises(ValueError):classify(bad,record)
    def test_phase_validity(self):
        lines=raw.splitlines(keepends=True)
        for bad in [raw+raw, b''.join(lines[:-1]),b''.join(lines[:2]+lines[3:4]+lines[2:3]+lines[4:])]:
            with self.assertRaises((KeyError,ValueError)):classify(bad,dict(record,ledger_sha256=hashlib.sha256(bad).hexdigest()))
    def test_leak(self):
        for c in [dict(final_at=38),dict(first_agent_mutation=29),dict(first_agent_mutation=13),dict(challenge_at=28),dict(first_verdict_visible_at=28),dict(challenge_at=41),dict(D=0),dict(forecast_at=float('nan')),dict(problem_id='other'),dict(evidence=[])]:
            with self.assertRaises(ValueError):classify(raw,dict(record,**c))
