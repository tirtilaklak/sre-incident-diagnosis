"""Finite-population bounds for joint-pass figures. Pure Python 3.9+."""
import csv, hashlib, io, itertools, sys
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'bounds/results'
PAIR={'faulty_image_correlated','update_incompatible_correlated'}
KEYS={('Claude Code','Claude Sonnet 4.6'):'claude',('Stratus','Claude Sonnet 4.6'):'stratus_s',
      ('Codex','GPT-5.4'):'codex',('Stratus','Kimi K2.5'):'stratus_k'}
GROUPS={'Ported':34,'Similar':43,'New':13}
def check(b,msg):
    if not b:raise ValueError(msg)
def read(path,pin=None):
    b=(ROOT/path).read_bytes()
    if pin:check(hashlib.sha256(b).hexdigest()==pin,f'Wrong digest: {path}')
    return list(csv.DictReader(io.StringIO(b.decode())))
def bounds(total, inside, outside):
    check(all(type(x)==int and x>=0 for x in [total,inside,outside]) and total<=inside+outside,'Infeasible counts')
    return max(0,total-outside),min(total,inside)
def allocate(cap,want,subset,high):
    # Construct an anonymous feasible table. This is NOT reconstructed trial data.
    out={}
    for n in sorted(cap,key=lambda n: ((n in subset)!=high,n)):
        out[n]=min(want,cap[n])
        want-=out[n]
    check(want==0,'Not enough slots')
    return out
def pct(x,both):
    return round(100*x/(x+both),6) if x+both else ''
def result(ids,e,lo,hi):
    # Defined shares exclude allocations with no passing mitigation.
    return dict(faults=len(ids),joint=e,only_min=lo,only_max=hi,M_min=e+lo,M_max=e+hi,
                share_min_pct=(100 if not e and hi else pct(lo,e)),share_max_pct=pct(hi,e),
                M_can_be_zero=int(e+lo==0))
def generate():
    source=read('oracles/cohort_0508.csv','c2ecf1460ae49d79c509bf945a1891d88615582cdd293886283edf472ff3b47d')
    cohort={r['problem_id']:r['group'].split()[0] for r in source}
    ids={g:{n for n in cohort if cohort[n]==g} for g in GROUPS}
    check(len(cohort)==90 and {g:len(v) for g,v in ids.items()}==GROUPS,'Invalid groups')
    cells=read('bounds/joint.csv','8496c5fbf0ce79c669727360dedfdaddfb74fc0283383c4de1441c0a31121a53')
    js={r['problem_id']:{k:int(r[k]) for k in list(r)[2:]} for r in cells}
    check(set(js)==set(cohort) and len(cells)==90 and all(len(v)==8 and all(0<=x<=3 for x in v.values()) for v in js.values()),'Bad heatmap')
    rows=read('recount/results/sregym.csv','d30ba76337beda5a6b86ca767256d1147c20cd1b90c31d6001a3dfdc063c94df')
    expected={(a,m,noise,g) for a,m in KEYS for noise in ('True','False') for g in list(GROUPS)+['All']}
    check({(r['agent'],r['model'],r['noise'],r['group']) for r in rows}==expected and len(rows)==32,'Unknown or duplicate key')
    for a,m,mode,g in expected:
        if g!='All':continue
        part=[r for r in rows if (r['agent'],r['model'],r['noise'])==(a,m,mode)]
        for k in ('D','M','joint','D_only','M_only','neither','n'):
            check(sum(int(r[k])*(1 if r['group']=='All' else -1) for r in part)==0,'Table 3 disagreement')
    checks={}
    for t in ['v1','current']:
        pin={'v1':'2b99654319993b35199677280d5c81f8b95d441b1f0dca6690b1e1306546c9db','current':'ba357addc77b89058d90667a5849744af8a9aca60cac0170c187c091fc312c76'}[t]
        snapshot=read('oracles/'+t+'.csv',pin)
        check(len(set(r['problem_id'] for r in snapshot))==len(snapshot)==(90 if t=='v1' else 99),'Bad snapshot')
        checks[t]={r['problem_id']:r['checks'] for r in snapshot if r['problem_id'] in cohort}
        check(set(checks[t])==set(cohort) and {n for n in ids['New'] if checks[t][n]=='IncorrectImageMitigationOracle'}==PAIR,'Check assignment changed')
    data={}
    for r in rows:
        g=r['group']
        if g=='All':continue
        check(r['noise'] in ['True','False'],'Missing noise label')
        config=KEYS[r['agent'],r['model']]+('_noisy' if r['noise']=='True' else '_clean')
        joint={n:js[n][config] for n in sorted(ids[g])}
        e=sum(joint.values())
        N=3*len(joint)
        m,d=int(r['M']),int(r['D'])
        check((g,config) not in data and N==int(r['n']) and e==int(r['joint']) and e<=min(d,m)
              and m+d-e<=N and m-e==int(r['M_only']),'Table 4 does not match figures')
        data[g,config]=(joint,m-e,d-e)
    check(len(data)==24 and len(rows)==32,'Missing stratum')
    def split(g,c,S,witness=None):
        joint,r,d=data[g,c]
        cap={n:3-x for n,x in joint.items()}
        lo,hi=bounds(r,sum(cap[n] for n in S),sum(cap[n] for n in cap if n not in S))
        for high,edge in enumerate([lo,hi]):
            a=allocate(cap,r,S,high)
            b=allocate({n:cap[n]-a[n] for n in cap},d,S,False)
            check(sum(a[n] for n in S)==edge,'Infeasible endpoint')
            if witness is not None:
                for n in cap:
                    witness.append(dict(endpoint=['pair_min','pair_max'][high],configuration=c,problem_id=n,
                        joint=joint[n],possible_M_only=a[n],possible_D_only=b[n],possible_neither=cap[n]-a[n]-b[n]))
        return result(S,sum(joint[n] for n in S),lo,hi)
    def pool(g,S):
        rs=[split(g,c,S) for group,c in data if g==group]
        return result(S,*(sum(r[k] for r in rs) for k in ('joint','only_min','only_max')))
    blocks=[];repeats=[];witness=[];oracles=[];pairs=[]
    for g,c in data:
        joint,r,d=data[g,c]
        if g=='New':
            for label,S in [('two',PAIR),('eleven',ids[g]-PAIR)]:
                blocks.append(dict(configuration=c,subset=label,**split(g,c,S,witness if label=='two' else None)))
        for label,S in [('zero_of_three',{n for n in joint if joint[n]==0}),
                        ('zero_of_twenty_four',{n for n in joint if not any(js[n].values())})]:
            repeats.append(dict(group=g,configuration=c,subset=label,**split(g,c,S)))
        for t,assign in checks.items():
            for kind in sorted({assign[n] for n in joint}):
                S={n for n in joint if assign[n]==kind}
                oracles.append(dict(snapshot=t,group=g,configuration=c,check=kind,**split(g,c,S)))
    for label,S in [('two',PAIR),('eleven',ids['New']-PAIR)]:
        blocks.append(dict(configuration='pooled',subset=label,**pool('New',S)))
    for a,b in itertools.combinations(sorted(ids['New']),2):
        left=pool('New',{a,b})
        right=pool('New',ids['New']-{a,b})
        pairs.append(dict(first=a,second=b,pair_joint=left['joint'],pair_M_only_max=left['only_max'],**right))
    return {'image_split':blocks,'all_pairs':sorted(pairs,key=lambda r:-r['pair_joint']),
            'by_check':oracles,'zero_joint':repeats,'feasible_examples_not_trials':witness}

def main(write=False):
    if write:OUT.mkdir(exist_ok=True)
    for name,rows in generate().items():
        buf=io.StringIO()
        w=csv.DictWriter(buf,fieldnames=rows[0].keys(),lineterminator='\n')
        w.writeheader();w.writerows(rows)
        file=OUT/(name+'.csv')
        if write:file.write_bytes(buf.getvalue().encode())
        check(file.read_bytes()==buf.getvalue().encode(),f'Output changed: {file.name}')
        print(name,len(rows))
if __name__=='__main__':main(sys.argv[1:]==['--write'])
