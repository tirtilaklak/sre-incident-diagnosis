import unittest
from replay import *
class TestReplay(unittest.TestCase):
    def test_equal_information(self):
        for arm in ARMS:
            a,b=[Traffic(w) for w in WORLDS]
            self.assertEqual(a.observation(arm),b.observation(arm))
            self.assertEqual((a.at('incident')['rejected'],b.at('paused')['rejected']),(20,0))
            self.assertEqual((a.at('next')['offered'],b.at('next')['offered']),(60,100))
    def test_choice(self):
        for k,expected in [(0,'go'),(4,'check'),(6,'check'),(10,'hold')]:
            self.assertEqual(decision(F(k,10),1)[0],expected)
        self.assertEqual(decision(F(4,10),5),('go',4))
        self.assertEqual(decision(F(6,10),5),('hold',4))
    def test_abstentions(self):
        self.assertEqual(loss('abstain',1,'hold'),10)
        self.assertEqual(loss('check',1,'go',None),11)
        self.assertEqual(loss('check',5,'hold','go'),15)
    def test_sweep(self):
        rows=run()['policies']
        self.assertEqual(len(rows),60)
        self.assertFalse(any(F(r['regret']) for r in rows if r['policy']=='minimum_loss'))
        self.assertEqual({(r['price'],int(r['regret'])) for r in rows
            if r['signal']=='ambiguous' and r['policy']=='best_direct'},{(1,3),(5,0)})

class ObservableEvidence(unittest.TestCase):
    def test_same_launch_ids_distinct_origin(self):
        a, b = [Traffic(w).attempts('incident') for w in WORLDS]
        self.assertEqual([i for i, origin in a], [i for i, origin in b])
        self.assertEqual(sum(origin == 'queued_copy' for i, origin in a), 40)
        self.assertEqual(sum(origin == 'client_retry' for i, origin in b), 40)

    def test_fresh_ids_and_load(self):
        for world, expected in [('backlog', 1), ('retries', 3)]:
            traffic = Traffic(world)
            launch, fresh = [{i for i, origin in traffic.attempts(phase) if origin != 'background'}
                             for phase in ('incident', 'next')]
            self.assertEqual((len(launch), len(fresh), len(launch & fresh)), (20, 20, 0))
            check = traffic.isolated_replay()
            self.assertEqual(check['attempts_per_order'], expected)
            self.assertEqual(check['offered'], 40 + expected*20)
