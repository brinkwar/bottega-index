#!/usr/bin/env python3
"""Numbers in Paper B that the writer computed from the published files, each printed beside the value the paper states.

Usage:  python3 numbers_paperB.py --data <dataset folder> --repo <repository folder> [--out out]

Reads only the published dataset (version 1.2.0; version 1.1.0 also works) and the code repository. Makes no network call.
Reads no course description and prints no course title. Each line ends with OK or DIFFERS.
Writes <out>/floor_status_differences.csv and <out>/numbers_paperB.txt.
"""
import argparse, os, sys, json, csv, glob, collections, math, re
import numpy as np, pandas as pd
ap_=argparse.ArgumentParser(); ap_.add_argument('--data',required=True); ap_.add_argument('--repo',required=True); ap_.add_argument('--out',default='out')
args=ap_.parse_args()
DATA=os.path.abspath(args.data); REPO=os.path.abspath(args.repo); OUT=os.path.abspath(args.out); os.makedirs(OUT,exist_ok=True)
LOG=[]; BAD=[]
def say(*a):
    s=' '.join(str(x) for x in a); print(s); LOG.append(s)
def check(label,got,paper,tol=0):
    ok=(abs(got-paper)<=tol) if isinstance(paper,(int,float)) and not isinstance(paper,bool) else (got==paper)
    say(f'  {label}: computed {got} | paper {paper} | {"OK" if ok else "DIFFERS"}')
    if not ok: BAD.append(label)

# ------------------------------------------------------------ 1. files and joins (Data Records; Figure 3)
say('1. Files and joins')
idx=pd.read_csv(DATA+'/index/index.csv'); idx['u']=idx.unitid.astype(str)
V120=os.path.exists(DATA+'/DATA_DICTIONARY.csv')   # files and columns added in dataset version 1.2.0
prov=pd.read_csv(DATA+'/provenance/course_provenance.csv',dtype=str,keep_default_na=False,usecols=['unitid','code','dedupe_group','description_chars','withheld_no_description','truncated_in_prompt']+(['credits','course_id'] if V120 else []))
wc=pd.read_csv(DATA+'/catalog/whole_catalog_courses.csv',dtype=str,keep_default_na=False,usecols=['unitid','course_id','code','in_art_unit','venture_verdict'])
cnt=lambda f: sum(1 for _ in open(DATA+'/'+f,encoding='utf-8-sig'))-1
check('institutions in index/index.csv',len(idx),257)
check('scorecard files',len(glob.glob(DATA+'/index/scorecards/*.json')),257)
check('composition files',len(glob.glob(DATA+'/index/composition/*.json')),252 if V120 else 254)   # 1.2.0 removes two files that belonged to duplicate catalogs
check('art-unit records in the provenance file',len(prov),84254)
check('distinct art-unit courses (unitid, dedupe_group)',prov.drop_duplicates(['unitid','dedupe_group']).shape[0],76305)
check('distinct courses in the whole-catalog index',len(wc),993796)
check('rows of rulings applied after classification',cnt('index/stage17_course_board.csv'),127)
check('round-one items',cnt('validation/round1/sealed_390_items.csv'),390)
check('round-two rows',cnt('validation/round2/round2_sealed.csv'),1304)
check('pool-reading items',cnt('validation/census/census_sealed.csv'),294)
check('roster rows',cnt('index/roster.csv'),1221)
check('unscored institutions',cnt('index/unscored_institutions.csv'),51)
check('values shared by dedupe_group and course_id',len(set(prov.dedupe_group)&set(wc.course_id)),0)
art=wc[wc.in_art_unit=='True']
check('art-unit courses flagged in the whole-catalog index',len(art),76305)
m=prov[['unitid','code','dedupe_group']].merge(art[['unitid','code','course_id']],on=['unitid','code'],how='left')
g=m.dropna(subset=['course_id']).groupby(['unitid','dedupe_group']).course_id.nunique()
check('art-unit courses matched to more than one whole-catalog course on unitid and code',int((g>1).sum()),148)

# ------------------------------------------------------------ 2. status and control (Figure 2)
say('2. Status of the target population and control')
ro=pd.read_csv(DATA+'/index/roster.csv',dtype=str,keep_default_na=False); un=pd.read_csv(DATA+'/index/unscored_institutions.csv',dtype=str,keep_default_na=False)
check('reported institutions',int((idx.ranked==True).sum()),231); check('scored and set aside',int((idx.ranked==False).sum()),26)
rg=un.reason_group.value_counts().to_dict()
for k,v in (('no downloader yet',26),('no catalog found',15),('harvest got nothing',8),('duplicate catalogue',2)): check('unscored: '+k,rg.get(k,0),v)
ctrl=dict(zip(ro.unitid,ro.control)); sc=collections.Counter(ctrl.get(u) for u in idx.u); uc=collections.Counter(un.control)
for k,a,b in (('Public',180,31),('Private not-for-profit',70,18),('Private for-profit',7,2)):
    check(f'control {k}, scored',sc[k],a); check(f'control {k}, not scored',uc[k],b)

# ------------------------------------------------------------ 3. overview of the data (Data Overview; Figure 4)
say('3. Overview of the data')
r231=idx[idx.ranked==True]
check('median distinct art-unit courses at the 231',float(r231.n_art_courses.median()),230.0)
check('smallest and largest art unit at the 231',(int(r231.n_art_courses.min()),int(r231.n_art_courses.max())),(82,3609))
prov['dc']=prov.description_chars.astype(int); desc=prov[prov.withheld_no_description=='False']
check('art-unit records with a description',len(desc),80951)
check('median description length in characters',float(desc.dc.median()),345.0)
check('descriptions over 700 characters',int((desc.dc>700).sum()),13816); check('descriptions over 900 characters',int((desc.dc>900).sum()),7978)
for col,lab,z in (('pct_technology','technology',1),('pct_practice','employment',3),('pct_venture','venture',111),('pct_self','creative process',149),('pct_audience','audience',121)):
    check(f'reported institutions with no {lab} course',int((r231[col]==0).sum()),z)
for mname,n in (('technology',226),('practice',216),('venture',0),('self',0),('audience',0)):
    check(f'institutions with a rank on {mname}',int(idx['rank_'+mname].notna().sum()),n)

# ------------------------------------------------------------ 4. subject categories (Technical Validation; Figure 7; Table 10)
say('4. Subject categories: coders against the sealed sample file and against the dataset')
rows=list(csv.DictReader(open(REPO+'/results_round2/round2_sealed.csv',encoding='utf-8')))
ans={}
for f in sorted(glob.glob(REPO+'/results_round2/main-set-*.json')):
    j=json.load(open(f,encoding='utf-8')); ans.setdefault(j['coder'],{}).update(j['answers'])
C=sorted(ans)
MAP={'1':'studio','2':'history_theory','3':'independent','4':'capstone','5':'technology','6':'practice','7':'liberal_arts','8':'pedagogy','9':'venture','0':'self','Q':'audience','W':'other'}
comp={}
for f in glob.glob(DATA+'/index/composition/*.json'):
    j=json.load(open(f)); u=str(j['unitid'])
    for co in j['courses']:
        comp.setdefault((u,co['code']),[]).append(co['bucket'])
        for al in co.get('also_listed_as',[]) or []:
            comp.setdefault((u,al if isinstance(al,str) else al.get('code')),[]).append(co['bucket'])
T3={r['item_id']:r for r in rows if r['stratum']=='T3'}
ds={i:(sorted(set(comp[(r['unitid'],r['code'])]))[0] if (r['unitid'],r['code']) in comp and len(set(comp[(r['unitid'],r['code'])]))==1 else None) for i,r in T3.items()}
def cohen(a,b):
    a=np.asarray(a,dtype=object);b=np.asarray(b,dtype=object);cats=set(a)|set(b);po=(a==b).mean();pe=sum((a==c_).mean()*(b==c_).mean() for c_ in cats); return (po-pe)/(1-pe)
I=list(T3); agree=[i for i in I if ans[C[0]][i]['cat']==ans[C[1]][i]['cat']]
check('subject-category items',len(I),150); check('items on which the two coders agree',len(agree),129)
check('items with no category in the sealed sample file',sum(1 for i in I if not T3[i]['comp_category']),27)
check('items found in the dataset with one category',sum(1 for i in I if ds[i]),150)
check('agreed items matching the sealed file',sum(MAP.get(ans[C[0]][i]['cat'])==T3[i]['comp_category'] for i in agree),93)
check('agreed items matching the dataset',sum(MAP.get(ans[C[0]][i]['cat'])==ds[i] for i in agree),113)
for c_,k1,k2 in zip(C,(.55,.56),(.70,.73)):
    check(f'kappa, {c_} with the sealed file',round(cohen([MAP.get(ans[c_][i]['cat'],'x') for i in I],[T3[i]['comp_category'] for i in I]),2),k1)
    check(f'kappa, {c_} with the dataset',round(cohen([MAP.get(ans[c_][i]['cat'],'x') for i in I],[ds[i] for i in I]),2),k2)

# ------------------------------------------------------------ 5. the 100-course condition applied to the released counts (Methods; Usage Notes)
say('5. Reporting conditions applied to the released counts')
idx['floor_ok']=(idx.n_art_courses.fillna(0)>=100)&(idx.description_coverage>=0.70)
chg=idx[idx.floor_ok!=idx.ranked]
check('institutions whose status differs',len(chg),5)
check('reported institutions under the released counts',int(idx.floor_ok.sum()),228)
check('venture courses at the 231',int(idx[idx.ranked==True].count_venture.sum()),357)
# the index leaves the counts of a set-aside institution blank, so the count for the 228 is read from the scorecards
vent=lambda ids: sum((json.load(open(DATA+f'/index/scorecards/{u}.json'))['axes']['venture'].get('n_matched_art') or 0) for u in ids)
check('venture courses at the 231, from the scorecards',vent(idx[idx.ranked==True].u),357)
check('venture courses at the 228, from the scorecards',vent(idx[idx.floor_ok].u),360)
out=chg[['u','name','ranked','floor_ok','n_art_courses','n_art_courses_raw','description_coverage','unranked_reason']].rename(columns={'u':'unitid','ranked':'reported_in_dataset','floor_ok':'meets_both_conditions_on_released_counts'})
out.to_csv(os.path.join(OUT,'floor_status_differences.csv'),index=False)
for _,r_ in out.iterrows(): say(f'    {r_.unitid} {r_["name"]}: reported {r_.reported_in_dataset}; distinct art-unit courses {int(r_.n_art_courses)}')

# ------------------------------------------------------------ 6. intervals (Technical Validation; Figure 6)
say('6. Intervals')
def wilson(x,n,z=1.959964):
    p=x/n; d=1+z*z/n; c=(p+z*z/(2*n))/d; h=z*math.sqrt(p*(1-p)/n+z*z/(4*n*n))/d; return round(c-h,3),round(c+h,3)
say('  Wilson 95% interval, technology 42 of 53:',wilson(42,53),'; employment 23 of 33:',wilson(23,33),'; venture 326 of 357:',wilson(326,357))
check('venture precision interval (Wilson), 326 of 357',wilson(326,357),(.879,.938))
try:
    from scipy.stats import beta
    x,n,N=3,200,57734; lo=beta.ppf(0.025,x,n-x+1); hi=beta.ppf(0.975,x+1,n-x)
    check('records that 3 of 200 stand for in the pool of 57,734',round(x/n*N),866)
    check('exact 95% interval for 3 of 200, per cent',(round(100*lo,2),round(100*hi,2)),(0.31,4.32))
    check('the same interval in records',(round(lo*N),round(hi*N)),(179,2495))
    pool=next((int(r['pool_size']) for r in rows if r['stratum'] in ('T2a','T2b') and int(r['pool_size'])==57734),None)
    check('a round-two pool of 57,734 records in the sealed file',pool,57734)
except ImportError:
    say('  scipy is not installed: the exact interval was not recomputed')

# ------------------------------------------------------------ 7. round one with the excluded coder (Table 6; Figure 5)
say('7. Round one: Krippendorff alpha for three coders and with the excluded coder')
def load(c,x=''):
    return {r['item_id']:r for r in csv.DictReader(open(os.path.join(REPO,'results_round1',f'round1_main_{c}{x}.csv'),encoding='utf-8-sig'))}
R1={'R1':load('R1'),'R2':load('R2'),'R3':load('R3','_excluded'),'R4':load('R4')}
def alpha(units):
    o=collections.Counter()
    for u in units:
        m_=len(u)
        for i in range(m_):
            for j in range(m_):
                if i!=j: o[(u[i],u[j])]+=1/(m_-1)
    n=collections.Counter()
    for (a,b),v in o.items(): n[a]+=v
    N=sum(n.values()); Do=sum(v for (a,b),v in o.items() if a!=b); De=sum(n[a]*n[b] for a in n for b in n if a!=b)/(N-1)
    return 1-Do/De
sv={r['item_id']:r for r in csv.DictReader(open(DATA+'/validation/round1/sealed_390_verdicts_16b.csv',encoding='utf-8-sig'))}
blank=[i for i,r in sv.items() if r['axes']=='UNCLASSIFIED' and i.startswith('M')]
check('round-one main items',len(R1['R1']),360); check('main items the classifier left without labels, excluded',len(blank),3)
items=sorted(i for i in R1['R1'] if i not in blank); check('items in the agreement statistics',len(items),357)
for k,name,p3,p4 in (('T','technology',.85,.73),('P','employment',.72,.59),('V','venture',.85,.57),('S','creative process',.76,.53),('A','audience',.54,.51)):
    check(f'alpha, three coders, {name}',round(alpha([[R1[c][i][k] for c in ('R1','R2','R4')] for i in items]),2),p3)
    check(f'alpha, four coders, {name}',round(alpha([[R1[c][i][k] for c in ('R1','R2','R3','R4')] for i in items]),2),p4)

# ------------------------------------------------------------ 8. the instruction's signature (Methods)
say('8. Signature of the course instruction, from the released rubric and script')
try:
    import importlib.util
    sys.dont_write_bytecode=True
    spec=importlib.util.spec_from_file_location('score',REPO+'/pipeline/score.py'); mod=importlib.util.module_from_spec(spec)
    try: spec.loader.exec_module(mod)
    except SystemExit: pass
    rub=json.load(open(REPO+'/pipeline/rubric_v0.56.json',encoding='utf-8'))
    check('model identifier in the rubric',rub['classifier']['model'],'claude-sonnet-4-6')
    check('signature',mod.prompt_signature(rub,rub['classifier']['model']),'32a672745485881f')
except Exception as e:
    say('  not recomputed:',type(e).__name__,e)


# ------------------------------------------------------------ 9. Table 5: from harvested records to classified records
say('9. Table 5 (the first row, 274 files and 1,162,233 records, is from the harvest and is not in the dataset)')
check('records at the scored institutions',int(idx.n_courses_raw.sum()),1141920); check('distinct courses at the scored institutions',int(idx.n_courses.sum()),993796)
check('art-unit records',int(idx.n_art_courses_raw.sum()),84254); check('distinct art-unit courses',int(idx.n_art_courses.sum()),76305)
check('art-unit records without a description',int((prov.withheld_no_description=='True').sum()),3303)
check('distinct described art-unit courses',desc.drop_duplicates(['unitid','dedupe_group']).shape[0],73652)
check('distinct art-unit courses at the 231',int(r231.n_art_courses.sum()),73558)
check('distinct described art-unit courses at the 231',desc[desc.unitid.isin(set(r231.u))].drop_duplicates(['unitid','dedupe_group']).shape[0],72002)
scope={u:json.load(open(DATA+f'/index/scorecards/{u}.json')).get('catalog_scope') for u in idx.u}
whole=[u for u in r231.u if scope[u]=='whole_catalog']
check('reported institutions with a whole catalog',len(whole),221); check('distinct courses at those institutions',int(idx[idx.u.isin(whole)].n_courses.sum()),929759)

# ------------------------------------------------------------ 10. Table 7, first column: courses labeled at the 231
say('10. Table 7, courses labeled at the 231 reported institutions')
for col,lab,v in (('count_technology','technology',6731),('count_practice','employment',3016),('count_venture','venture',357),('count_self','creative process',199),('count_audience','audience',309)):
    check(lab,int(r231[col].sum()),v)

# ------------------------------------------------------------ 11. Table 8: pools of unmarked courses and estimated missed records
say('11. Table 8: pools, courses sampled, courses both coders marked, and the estimates of missed records')
pools=collections.OrderedDict()
for r in rows:
    if r['stratum'] in ('T2a','T2b'):
        p_=pools.setdefault(r['substratum'],{'pool':int(r['pool_size']),'prob':float(r['inclusion_prob']),'n':0,'T':0,'P':0,'V':0,'S':0,'A':0}); p_['n']+=1
        for a in 'TPVSA':
            if all(ans[c][r['item_id']][a] for c in C): p_[a]+=1
PAPER9={'haiku_self':(1172,70,.060,0,0,0,7,0),'haiku_audience':(595,60,.101,1,1,7,0,10),'haiku_venture':(317,60,.189,1,11,31,0,2),'haiku_practice':(2231,30,.013,0,13,0,0,0),'haiku_technology':(5542,30,.005,6,3,0,0,0),'neither':(57734,200,.003,3,1,3,0,0)}
for k,v in PAPER9.items():
    p_=pools[k]; check('pool '+k,(p_['pool'],p_['n'],round(p_['prob'],3),p_['T'],p_['P'],p_['V'],p_['S'],p_['A']),v)
check('records in all pools',sum(p_['pool'] for p_ in pools.values()),67591)
for a,lab,v in (('T','technology',1990),('P','employment',1878),('V','venture',1099),('S','creative process',117),('A','audience',110)):
    check('estimated missed records, '+lab,round(sum(p_[a]*p_['pool']/p_['n'] for p_ in pools.values())),v)
say('  (the bootstrap intervals of these estimates are in the registered output, results_round2/round2_results.md, and are not recomputed here)')
check('kappa between the two coders on the subject category',round(cohen([ans[C[0]][i]['cat'] for i in I],[ans[C[1]][i]['cat'] for i in I]),2),.81)

# ------------------------------------------------------------ 12. Table 9 and Figure 8: stability, read from the report in the dataset
say('12. Table 9: share of 385 items with the same complete label set (rows that the report tabulates)')
rep_=open(DATA+'/validation/round2/round2_report.md',encoding='utf-8').read()
tab={}
for line in rep_[rep_.find('## Item 3'):rep_.find('Reading: if A')].split('\n'):
    if line.startswith('|') and '%' in line:
        cells=[x.strip() for x in line.strip('|').split('|')]; tab[cells[0].replace('*','')]=float(re.search(r'\(([\d.]+)%\)',cells[1]).group(1))
for k,v in (('B vs replicate 1',96.4),('B vs replicate 2',95.8),('A vs B',89.6),('D vs A',88.8),('C vs A',87.3),('C vs B',87.0),('production vs replicate 1',88.3),('A vs production',85.2)):
    check('same label set, '+k,tab.get(k),v)
say('  (the 99.0% for two fresh runs and the 88.8% for the second fixed-order rerun are stated elsewhere in the same report and were typed by hand)')


# ------------------------------------------------------------ 13. Columns and files added in dataset version 1.2.0
if V120:
    say('13. Dataset version 1.2.0: new columns and files')
    mcr=idx.meets_conditions_released.astype(str)=='True'
    check('institutions meeting both conditions on the released counts (new column)',int(mcr.sum()),228)
    check('the new column equals the two conditions computed in section 5',bool((mcr==idx.floor_ok).all()),True)
    check('institutions at which it differs from ranked',sorted(idx[mcr!=(idx.ranked==True)].u),['110097','110422','186876','199111','217484'])
    check('art-unit records with a credits value',int((prov.credits!='').sum()),54489)
    check('share of art-unit records with a credits value, per cent',round(100*(prov.credits!='').mean(),1),64.7)
    check('records carrying two credit values',int(prov.credits.str.contains('; ').sum()),10)
    check('art-unit records with a course_id',int((prov.course_id!='').sum()),84216)
    gid=prov.groupby(['unitid','dedupe_group']).course_id.agg(lambda s_: len(set(s_)-{''}))
    check('art-unit courses with a course_id',int((gid==1).sum()),76272); check('art-unit courses without one',int((gid==0).sum()),33)
    check('course_id values found in the whole-catalog index, all in the art unit',bool(prov[prov.course_id!=''].course_id.isin(set(art.course_id)).all()),True)
    cr=pd.read_csv(DATA+'/provenance/capture_routes.csv',dtype=str,keep_default_na=False)
    check('harvested catalog files in provenance/capture_routes.csv',len(cr),274)
    check('records in the harvested catalog files (first row of Table 5)',int(cr.n_records.astype(int).sum()),1162233)
    pc=cr.platform.value_counts().to_dict()
    for k,v in (('agent_csv',43),('coursedog',27),('pdf',10),('pages',6),('manual',4)): check('capture files, platform '+k,pc.get(k,0),v)
    ag=cr[cr.platform=='agent_csv']
    check('agent captures: distinct import files (two files of one university share one)',int(ag.import_file.nunique()),42)
    check('agent captures read from an interface, files',int((ag.interface!='').sum()),10)
    check('rows with a recorded robots refusal',int((cr.robots_refusal_recorded!='').sum()),9); check('of them, scored',int(((cr.robots_refusal_recorded!='')&(cr.scored=='True')).sum()),4)
    scp=pd.read_csv(DATA+'/catalog/catalog_scope.csv',dtype=str,keep_default_na=False)
    check('captures noted as partial',int((scp.capture_scope_note!='').sum()),3)
    check('rows of DATA_DICTIONARY.csv',cnt('DATA_DICTIONARY.csv'),342)
else:
    say('13. Dataset version 1.2.0 checks skipped: this folder is an earlier version')


# ------------------------------------------------------------ 14. The venture estimate with the exact interval; recall in the registered form
say('14. Missed venture records with the exact interval for the largest pool; recall as registered')
try:
    from scipy.stats import beta
    est={a:sum(p_[a]*p_['pool']/p_['n'] for p_ in pools.values()) for a in 'TPVSA'}
    big=pools['neither']; x_,n_,N_=big['V'],big['n'],big['pool']
    lo_=beta.ppf(0.025,x_,n_-x_+1)*N_; hi_=beta.ppf(0.975,x_+1,n_-x_)*N_; other=est['V']-x_/n_*N_
    check('missed venture records estimated from the other pools',round(other),233)
    check('missed venture records, exact interval for the largest pool and the others at their estimates',(round(lo_+other),round(hi_+other)),(412,2728))
    ratio=desc.drop_duplicates(['unitid','dedupe_group']).shape[0]/len(desc)   # distinct described courses for each described record
    rec=lambda m_: round(100*326/(326+m_*ratio))
    check('estimated venture recall at the point estimate, per cent',rec(est['V']),25)
    check('estimated venture recall at the ends of that interval, per cent',(rec(hi_+other),rec(lo_+other)),(12,46))
except ImportError:
    say('  scipy is not installed: the exact interval was not recomputed')
for col,a,lab,v in (('count_technology','T','technology',77),('count_practice','P','employment',62),('count_venture','V','venture',25),('count_self','S','creative process',63),('count_audience','A','audience',74)):
    rel=int(r231[col].sum()); check('recall in the registered form, per cent, '+lab,round(100*rel/(rel+sum(p_[a]*p_['pool']/p_['n'] for p_ in pools.values()))),v)
if V120:
    part=set(scp[scp.capture_scope_note!=''].unitid)
    keep=[u for u in whole if u not in part]
    check('reported whole-catalog institutions without the three partial captures',len(keep),218)
    check('distinct courses at those institutions',int(idx[idx.u.isin(keep)].n_courses.sum()),922322)

say(''); say('Not reproduced:' if BAD else 'Every number above matches the paper.')
for b in BAD: say('  '+b)
open(os.path.join(OUT,'numbers_paperB.txt'),'w',encoding='utf-8').write('\n'.join(LOG)+'\n')
