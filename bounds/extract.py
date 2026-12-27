"""Recover SREGym's 720 joint-pass counts directly from the pinned figure rasters.
Needs Poppler (pdfimages, pdftotext) and Pillow. Writes a candidate CSV on stdout.
"""
import csv
import hashlib
import re
import subprocess
import sys
import tempfile
from pathlib import Path
from PIL import Image
ROOT=Path(__file__).resolve().parents[1]
SHA="3e99f9eb63ffac4580734f29042b2993c47183a78c2e7da5c9e6343f36f0f8b3"
RGB=[(178,24,43),(241,174,147),(151,195,220),(33,102,172)]
def norm(x):
    return re.sub('[^a-z0-9]','',x)
def extract(pdf):
    if hashlib.sha256(Path(pdf).read_bytes()).hexdigest()!=SHA:
        raise ValueError("Wrong PDF version or damaged source")
    with (ROOT/'oracles/cohort_0508.csv').open() as f:
        names={norm(r['problem_id']):r['problem_id'] for r in csv.DictReader(f)}
    if len(names)!=90: raise ValueError('ID collision or missing problem')
    data={}
    with tempfile.TemporaryDirectory() as tmp:
        for page in (24,25):
            args=['-f',str(page),'-l',str(page)]
            lines=subprocess.check_output(['pdftotext','-layout',*args,pdf,'-']).decode().splitlines()
            labels=[names[norm(x)] for line in lines for x in [re.sub('[0-3]/3','',line)] if norm(x) in names]
            if set(labels)!=set(names.values()) or len(labels)!=90:
                raise ValueError('Ambiguous labels')
            if page==24:
                first=labels
            elif first!=labels: raise ValueError('Figure order changed')
            path=Path(tmp)/'fig'
            subprocess.run(['pdfimages',*args,'-png',pdf,str(path)],check=True)
            img=Image.open(str(path)+'-000.png').convert('RGB')
            if img.size!=(1106,3006) or set(x[1] for x in img.getcolors(5) or [])!=set(RGB):
                raise ValueError('Unexpected size or palette')
            for i,id_ in enumerate(labels):
                row=data.setdefault(id_,[])
                for j in range(4):
                    colors={img.getpixel((int((j+x)*img.width/4),int((i+y)*img.height/90)))
                            for x in (.25,.5,.75) for y in (.25,.5,.75)}
                    if len(colors)!=1:raise ValueError('Inconsistent cell interior')
                    row.append(RGB.index(colors.pop()))
    out=csv.writer(sys.stdout,lineterminator='\n')
    out.writerow(['figure_row','problem_id']+[n+'_'+mode for mode in ('clean','noisy') for n in ('claude','stratus_s','codex','stratus_k')])
    for i,(name,values) in enumerate(data.items(),1):out.writerow([i,name,*values])
if __name__=='__main__': extract(sys.argv[1])
