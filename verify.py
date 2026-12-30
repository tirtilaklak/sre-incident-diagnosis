"""Verify the release snapshot. --sources also retrieves pinned public inputs into a temporary copy."""
import argparse, csv, shutil, subprocess, sys, tempfile
from verification.inventory import freeze, integrity
from verification.paper import EDITIONS, build
from pathlib import Path
ROOT=Path(__file__).resolve().parent
def must(ok,msg):
    if not ok:raise ValueError(msg)
def run(root,*args,output=None):
    subprocess.run([sys.executable,'-B',*args],cwd=root,check=True,stdout=output)
def offline(root):
    for cmd in [('manuscript/check-labels.py',),('recount/recount.py','--check'),('bounds/analyze.py',),('bounds/check_split.py',),('bounds/pair_sensitivity.py',),('later/comparison.py',),('decision/replay.py',),('followup/study.py',),('followup/historical.py',)]:
        run(root,*cmd)
    for folder in ['recount','bounds','decision','benchmark','oracles','later','replication','verification','followup']:
        run(root,'-m','unittest','discover','-v','-s',folder)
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
        subprocess.run(['curl','--retry','2','--max-time','100','-fsSL','https://arxiv.org/pdf/2605.07161v4','-o',pdf],check=True)
        with (d/'bounds/joint.csv').open('wb') as out:run(d,'bounds/extract.py',pdf,output=out)
        run(d,'replication/verify.py',pdf,'--check')
        run(d,'oracles/audit.py','--fetch')
        run(d,'later/comparison.py','--sources')
        integrity(d)
        offline(d)
def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sources", action="store_true", help="verify pinned public inputs")
    parser.add_argument("--paper", nargs="?", const="1.0", choices=sorted(EDITIONS),
                        help="rebuild the specified paper (default edition when omitted: 1.0)")
    parser.add_argument("--reference-pdf", type=Path, help="use a local copy of the selected Zenodo PDF with --paper")
    parser.add_argument("--freeze", action="store_true", help="maintainer only, refresh the roster and checksums")
    args = parser.parse_args()
    if args.reference_pdf and not args.paper:
        parser.error("--reference-pdf requires --paper")
    if args.freeze:
        if args.sources or args.paper:
            parser.error("freeze and verify separately")
        freeze(ROOT)
        return
    files = integrity(ROOT)
    if args.sources:
        full(ROOT, files)
    else:
        offline(ROOT)
    if args.paper:
        build(ROOT, files, args.reference_pdf, edition=args.paper)
    print("Verification complete.")


if __name__ == "__main__":
    main()
