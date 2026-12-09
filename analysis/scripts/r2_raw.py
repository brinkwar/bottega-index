#!/usr/bin/env python3
"""Round two: kappa, raw agreement and counts of marks for the two coders, by measure. Not pre-registered.

Usage:  python3 r2_raw.py --data <dataset folder> --repo <repository folder>

Reads results_round2/main-set-*.json and results_round2/round2_sealed.csv from the repository.
The dataset folder is not read; the argument is accepted so that every script is called the same way.
Paper B: Table 7 (round-two kappa) and the sentence on raw agreement for technology.
"""
import argparse, json, glob, os, csv
ap=argparse.ArgumentParser(); ap.add_argument('--data',required=True); ap.add_argument('--repo',required=True); a_=ap.parse_args()
d=os.path.join(os.path.abspath(a_.repo),'results_round2'); ans={}
for f in sorted(glob.glob(os.path.join(d,'main-set-*.json'))):
    j=json.load(open(f,encoding='utf-8')); ans.setdefault(j['coder'],{}).update(j['answers'])
C=sorted(ans); rows=list(csv.DictReader(open(os.path.join(d,'round2_sealed.csv'),encoding='utf-8')))
def kappa(a,b):
    n=len(a); po=sum(x==y for x,y in zip(a,b))/n; pa=sum(a)/n; pb=sum(b)/n; pe=pa*pb+(1-pa)*(1-pb); return (po-pe)/(1-pe)
five=sorted(i for i in ans[C[0]] if all(k in ans[C[0]][i] for k in 'TPVSA') and i in ans[C[1]])
neg={r['item_id'] for r in rows if r['stratum'] in ('T2a','T2b')}
NAME={'T':'technology','P':'employment','V':'venture','S':'creative process','A':'audience'}
for name,I in (('all items coded on five measures',five),('the 450 unmarked courses',[i for i in five if i in neg])):
    print(name,len(I))
    for k in 'TPVSA':
        a=[int(ans[C[0]][i][k]) for i in I]; b=[int(ans[C[1]][i][k]) for i in I]
        print(f'  {NAME[k]}: kappa {kappa(a,b):.2f}; raw agreement {sum(x==y for x,y in zip(a,b))/len(I):.3f}; {C[0]} marked {sum(a)}, {C[1]} marked {sum(b)}, both {sum(x and y for x,y in zip(a,b))}')
