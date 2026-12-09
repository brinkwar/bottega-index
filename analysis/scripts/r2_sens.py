#!/usr/bin/env python3
"""Sensitivity check, not pre-registered: the two round-two coders (codebook 3) on courses that the released
labels mark audience, creative process or venture.

Usage:  python3 r2_sens.py --data <dataset folder> --repo <repository folder>

Reads results_round2/main-set-*.json and results_round2/round2_sealed.csv from the repository.
The dataset folder is not read; the argument is accepted so that every script is called the same way.
No number from this script is printed in Paper B. It is kept as a ready answer to a referee
(audience under the final definition: 13 of 20).
"""
import argparse, json, glob, os, csv, math, collections
ap=argparse.ArgumentParser(); ap.add_argument('--data',required=True); ap.add_argument('--repo',required=True); a_=ap.parse_args()
d=os.path.join(os.path.abspath(a_.repo),'results_round2')
ans={}
for f in sorted(glob.glob(os.path.join(d,'main-set-*.json'))):
    j=json.load(open(f,encoding='utf-8')); ans.setdefault(j['coder'],{}).update(j['answers'])
C=sorted(ans); print('coders',C,{c:len(ans[c]) for c in C})
rows=list(csv.DictReader(open(os.path.join(d,'round2_sealed.csv'),encoding='utf-8')))
def wilson(x,n,z=1.96):
    p=x/n; dd=1+z*z/n; c=(p+z*z/(2*n))/dd; h=z*math.sqrt(p*(1-p)/n+z*z/(4*n*n))/dd; return c-h,c+h
print('strata', collections.Counter(r['stratum'] for r in rows))
for k,name in (('A','audience'),('S','creative process'),('V','venture')):
    seen={}; 
    for r in rows:
        if r[k] in ('1','1.0') and all(r['item_id'] in ans[c] and k in ans[c][r['item_id']] for c in C):
            seen.setdefault(r['item_id'],set()).add(r['stratum'])
    I=sorted(seen); n=len(I)
    by=collections.Counter('+'.join(sorted(s)) for s in seen.values())
    if n==0: print(f'{name}: no released-marked items among the five-axis sets'); continue
    both=sum(all(ans[c][i][k] for c in C) for i in I); eith=sum(any(ans[c][i][k] for c in C) for i in I)
    lo,hi=wilson(both,n) if n else (0,0)
    print(f'{name}: released-marked items coded on five axes by both coders n={n} {dict(by)}; both {both} ({both/n:.3f}, Wilson {lo:.3f}-{hi:.3f}); either {eith}; '+'; '.join(f'{c} {sum(ans[c][i][k] for i in I)}' for c in C))
    # by whether also venture-marked
    if k!='V':
        rv={r['item_id']:r['V'] for r in rows}
        for v in ('1','0'):
            J=[i for i in I if rv[i].startswith(v)]
            if J: print(f'   with V={v}: n={len(J)} both {sum(all(ans[c][i][k] for c in C) for i in J)}')
        cant=sum(any(ans[c][i].get('X') for c in C) for i in I); print('   any cannot-tell:',cant)
