"""Enumerate a queueing toy model. No network, random sampling or language model."""
from dataclasses import dataclass
from fractions import Fraction as F
import json, csv, io, sys
from pathlib import Path

HERE=Path(__file__).resolve().parent
ARMS={'repair':'rebuild the worker pool','failover':'switch to the spare pool'}
WORLDS={'backlog':F(3,5),'retries':F(2,5)}
def wave(base, extra, copies, cap):
    # One fixed time slice. Count individual attempted admissions, with no carry-over.
    incoming=list(range(base))+list(range(base,base+extra))*copies
    return dict(offered=len(incoming),accepted=len(incoming[:cap]),rejected=len(incoming[cap:]),limit=cap)
@dataclass(frozen=True)
class Traffic:
    source:str
    def __post_init__(self):
        if self.source not in WORLDS:raise ValueError('Invalid cause')
    def attempts(self, phase):
        """Each item is (order ID, origin). Origin is privileged, outside observation()."""
        if phase not in ('incident', 'paused', 'next'):
            raise ValueError(phase)
        baseline = [(i, 'background') for i in range(40)]
        if phase == 'paused':
            return baseline
        fresh = range(40, 60) if phase == 'incident' else range(60, 80)
        attempts = baseline + [(i, 'new_order') for i in fresh]
        if self.source == 'retries':
            attempts += [(i, 'client_retry') for i in fresh] * 2
        elif phase == 'incident':
            attempts += [(i, 'queued_copy') for i in fresh] * 2
        return attempts

    def at(self, phase, arm='repair'):
        pools = {'original': 80, 'rebuilt': 80, 'spare': 80}
        target = 'original' if phase == 'incident' else {'repair': 'rebuilt', 'failover': 'spare'}[arm]
        cap = pools[target]
        offered = len(self.attempts(phase))
        return dict(offered=offered, accepted=min(offered, cap),
                    rejected=max(0, offered-cap), limit=cap)

    def isolated_replay(self):
        """Run only the fresh group, then add the observed stable background once."""
        new_load = sum(origin != 'background' for _, origin in self.attempts('next'))
        base = self.at('paused')['offered']
        return dict(new_attempts=new_load, attempts_per_order=F(new_load, 20),
                    offered=base+new_load, limit=80)

    def observation(self,arm):
        return dict(incident=self.at('incident'),operation=ARMS[arm],
                    exposure='new group paused',at_second_60=self.at('paused',arm),deadline_seconds=120)
    def truth(self,arm='repair'):
        return 'hold' if self.at('next',arm)['rejected'] else 'go'

def loss(first,fee,correct,after=None):
    if first not in ('go','hold','check'):return 10
    if first!='check':return 10*int(first!=correct)
    return fee+10*int(after!=correct)
def decision(p,fee):
    risk={'go':10*p,'hold':10*(1-p),'check':F(fee)}
    return min(risk,key=risk.get),min(risk.values())
def run():
    trials=[];summary=[]
    for arm in ARMS:
        obs=[Traffic(w).observation(arm) for w in WORLDS]
        if obs[0]!=obs[1]:raise ValueError('Observable clue leaks cause')
        for signal in ['ambiguous','safe','unsafe']:
            p={'ambiguous':WORLDS['retries'],'safe':F(0),'unsafe':F(1)}[signal]
            for price in [1,5]:
                best,target=decision(p,price)
                for policy,first in [('always_go','go'),('always_hold','hold'),('always_check','check'),
                                     ('best_direct','go' if p<=F(1,2) else 'hold'),('minimum_loss',best)]:
                    expected=F(0)
                    for w,wt in [('backlog',1-p),('retries',p)]:
                        if not wt:continue
                        obj=Traffic(w)
                        probe=obj.isolated_replay()
                        if probe['offered'] != obj.at('next',arm)['offered']:
                            raise ValueError('Isolated replay did not predict next load')
                        action='go' if probe['offered']<=probe['limit'] else 'hold'
                        cost=loss(first,price,obj.truth(arm),action if first=='check' else None)
                        expected+=wt*cost
                        trials.append(dict(arm=arm,signal=signal,price=price,policy=policy,world=w,
                            weight=str(wt),first=first,after_check=action if first=='check' else '',
                            next_offered=probe['offered'],cost=cost))
                    if expected<target:raise ValueError('Policy below optimum')
                    summary.append(dict(arm=arm,signal=signal,price=price,policy=policy,first=first,
                                        expected=str(expected),regret=str(expected-target)))
    return {'states':trials,'policies':summary}

def main(write=False):
    for file,rows in run().items():
        s=io.StringIO()
        c=csv.DictWriter(s,fieldnames=rows[0],lineterminator='\n')
        c.writeheader();c.writerows(rows)
        path=HERE/(file+'.csv')
        if write:path.write_text(s.getvalue())
        if path.read_text()!=s.getvalue():raise ValueError(file+' changed')
        print(file,len(rows))
if __name__=='__main__':main(sys.argv[1:]==['--write'])
