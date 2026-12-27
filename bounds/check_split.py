"""Post hoc stability checks, retaining configuration-level capacity restrictions."""
from analyze import *
def summaries():
    d=generate()
    split=[r for r in d['image_split'] if r['configuration']!='pooled']
    rows=read('recount/results/sregym.csv')
    report=[]
    for mode in ('clean','noisy'):
        for group in ['All','Ported','Similar','New']:
            z=[r for r in rows if (r['noise']=='True')==(mode=='noisy') and r['group']==group]
            j=sum(int(r['joint']) for r in z);x=sum(int(r['M_only']) for r in z)
            report.append(dict(condition=mode,subset=group,n=sum(int(r['n']) for r in z),joint=j,
                only_min=x,only_max=x,share_min_pct=pct(x,j),share_max_pct=pct(x,j)))
    keys=list(KEYS.values())
    cohort=[r['problem_id'] for r in read('oracles/cohort_0508.csv') if r['group']=='New Failures']
    table={r['problem_id']:r for r in read('bounds/joint.csv') if r['problem_id'] in cohort}
    for mode in ['clean','noisy']+['omit_'+k for k in keys]:
        configs=[k+'_'+m for k in keys for m in ['clean','noisy'] if mode==m or (mode.startswith('omit_') and mode!='omit_'+k)]
        scores={n:sum(int(table[n][c]) for c in configs) for n in cohort}
        check(min(scores[i] for i in PAIR)>max(scores[i] for i in set(cohort)-PAIR),'Rank changed')
        for part in ('two','eleven'):
            z=[r for r in split if r['configuration'] in configs and r['subset']==part]
            j,lo,hi=[sum(v[k] for v in z) for k in ('joint','only_min','only_max')]
            report.append(dict(condition=mode,subset=part,n=3*len(configs)*z[0]['faults'],joint=j,
                only_min=lo,only_max=hi,share_min_pct=pct(lo,j),share_max_pct=pct(hi,j)))
    return report
def main(write=False):
    d=summaries()
    s=io.StringIO()
    out=csv.DictWriter(s,fieldnames=d[0],lineterminator='\n')
    out.writeheader();out.writerows(d)
    file=OUT/'sensitivity.csv'
    if write:file.write_bytes(s.getvalue().encode())
    check(s.getvalue().encode()==file.read_bytes(),'Sensitivity output changed')
    print('sensitivity',len(d))
if __name__=='__main__':main(sys.argv[1:]==['--write'])
