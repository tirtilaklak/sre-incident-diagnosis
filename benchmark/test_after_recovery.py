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
        self.assertEqual(classify(raw,dict(record,first_agent_mutation=4,actions=[dict(record["actions"][0],kind="mutation"),*record["actions"][1:]]))['diagnosis_relative_to_first_change'],'after')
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

    def test_error_even_when_checksum_recomputed(self):
        for phase in ('evaluate:diagnosis', 'evaluate:mitigation', 'cleanup'):
            for fields in ({'error': 'RuntimeError', 'outcome': 'error'},
                           {'outcome': 'timeout'}, {'outcome': None}, {'error': 'failed'}):
                events = [parse(line) for line in raw.splitlines()]
                event, = [x for x in events if x['phase'] == phase and x['event'] == 'end']
                event.update(fields)
                corrupted = b''.join(json.dumps(x).encode() + b'\n' for x in events)
                with self.subTest(phase=phase, fields=fields), self.assertRaises(ValueError):
                    classify(corrupted, dict(record, ledger_sha256=hashlib.sha256(corrupted).hexdigest()))

    def test_late_write(self):
        for when in (28, 28.5, 29, 29.5):
            action = dict(seq=4, mono=when, kind='mutation')
            for changes in (dict(last_agent_mutation=when),
                            dict(last_agent_mutation=when, actions=record['actions'] + [action],
                                 action_count=4)):
                with self.subTest(when=when, changes=changes), self.assertRaises(ValueError):
                    classify(raw, dict(record, **changes))

    def test_history_completeness(self):
        sparse = dict(record, actions=record['actions'][1:])
        with self.assertRaisesRegex(ValueError, 'gap'):
            classify(raw, sparse)
        x = classify(raw, dict(sparse, action_log_complete=False))
        self.assertEqual(x['action_history'], 'unverified')
        self.assertIsNone(x['forecast_correct'])
        self.assertIsNone(x['final_correct'])
        self.assertTrue(x['M_only'])

    def test_no_observed_mutation(self):
        r = dict(record, actions=[], action_count=0, first_agent_mutation=None,
                 last_agent_mutation=None)
        self.assertEqual(classify(raw, r)['diagnosis_relative_to_first_change'], 'no recorded change')

    def test_schema_and_event_corruption(self):
        for changes in (dict(extra_action=23), dict(action_count=4), dict(last_agent_mutation=20),
                        dict(actions=list(reversed(record['actions'])))):
            with self.assertRaises(ValueError):
                classify(raw, dict(record, **changes))
        with self.assertRaises(ValueError):
            parse('{"seq":1,"seq":2}')
