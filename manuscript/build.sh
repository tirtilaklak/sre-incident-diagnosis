#!/bin/sh
set -eu
tectonic --keep-logs --keep-intermediates paper.tex > build.log 2>&1 || { tail -30 build.log; exit 1; }
grep -Ei 'warning|error|undefined|overfull|underfull' build.log |tail -15 || true
pdfinfo paper.pdf |grep -E 'Pages:|size:'
pdftotext -layout paper.pdf manuscript.txt
python3 - <<'PY'
for i,p in enumerate(open('manuscript.txt').read().strip().split('\f')):
 lines=[s.strip() for s in p.splitlines() if s.strip()]
 print(i+1,len(p.split()),lines[0][:50], '...',lines[-2][-48:])
PY
