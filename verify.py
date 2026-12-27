"""Verify the release snapshot. --sources also retrieves pinned public inputs into a temporary copy."""
import csv,hashlib,io,json,os,shutil,subprocess,sys,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parent
def must(ok,msg):
    if not ok:raise ValueError(msg)
def integrity(root):
    seen=set()
    for line in (root/'SHA256SUMS').read_text().splitlines():
        digest,rel=line.split('  ',1)
        p=root/rel
        must(rel not in seen and root in p.resolve().parents and not p.is_symlink(),rel)
        seen.add(rel)
        must(hashlib.sha256(p.read_bytes()).hexdigest()==digest,'Missing or changed: '+rel)
    must(len(seen)>=60,'Incomplete inventory')
    print(len(seen),'files match the pinned inventory',flush=True)
    return seen
def run(root,*args,output=None):
    subprocess.run([sys.executable,'-B',*args],cwd=root,check=True,stdout=output)
def offline(root):
    for cmd in [('manuscript/check-labels.py',),('recount/recount.py','--check'),('bounds/analyze.py',),('bounds/check_split.py',),('decision/replay.py',)]:
        run(root,*cmd)
    for folder in ['recount','bounds','decision','benchmark','oracles','later']:
        run(root,'-m','unittest','discover','-s',folder)
    with (root/'replication/independent.csv').open() as fp:
        second=list(csv.DictReader(fp))
    with (root/'bounds/results/image_split.csv').open() as fp:
        first={(r['configuration'],r['subset']):r for r in csv.DictReader(fp)}
    keys={'Claude Code':'claude','Stratus-S':'stratus_s','Codex':'codex','Stratus-K':'stratus_k'}
    for r in second:
        key='pooled' if r['agent']=='Combined' else keys[r['agent']]+('_noisy' if r['noise']=='True' else '_clean')
        for subset,pref in [('two','pair_'),('eleven','other_')]:
            row=first.pop((key,subset))
            for a,b in [('joint','joint'),('only_min','M_only_min'),('only_max','M_only_max')]:
                must(row[a]==r[pref+b],'Independent bounds disagree')
    must(not first,'Incomplete cross-check')
def full(root,files):
    with tempfile.TemporaryDirectory() as folder:
        d=Path(folder).resolve()
        for f in files|{'SHA256SUMS'}:
            (d/f).parent.mkdir(parents=True,exist_ok=True)
            shutil.copyfile(root/f,d/f)
        pdf=d/'sregym.pdf'
        subprocess.run(['curl','--max-time','100','-fsSL','https://arxiv.org/pdf/2605.07161v4','-o',pdf],check=True)
        with (d/'bounds/joint.csv').open('wb') as out:run(d,'bounds/extract.py',pdf,output=out)
        run(d,'replication/verify.py',pdf,'--check')
        run(d,'oracles/audit.py','--fetch')
        run(d,'later/review.py')
        integrity(d)
        offline(d)
if __name__=='__main__':
    must(sys.argv[1:] in ([],['--sources']),'Usage: python3 -B verify.py [--sources]')
    files=integrity(ROOT)
    if sys.argv[1:]:full(ROOT,files)
    else:offline(ROOT)
    print('Verification complete.')
