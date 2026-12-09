#!/usr/bin/env python3
"""Figures 1 to 8 of Paper B (data descriptor of the Bottega Index dataset).

Usage:  python3 figures_paperB.py --data <dataset folder> --repo <repository folder> [--out figures]

Reads only the published dataset (version 1.2.0; version 1.1.0 also works) and the code repository. Makes no network call.
Reads no course description. Where a figure repeats values printed in a table of the paper, the
values are typed in below and marked HAND-TYPED; MAP_paperB.csv lists them.
Each block carries a "Methods" comment that says how the figure was made.
"""
import argparse, os, json, csv, glob, collections, re, math, datetime as dt
import numpy as np, pandas as pd
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt, matplotlib.dates as mdates
from matplotlib.lines import Line2D
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch
from matplotlib.colors import LinearSegmentedColormap
from PIL import Image, ImageChops

ap_=argparse.ArgumentParser(); ap_.add_argument('--data',required=True); ap_.add_argument('--repo',required=True); ap_.add_argument('--out',default='figures')
args=ap_.parse_args()
DATA=os.path.abspath(args.data); REPO=os.path.abspath(args.repo); OUT=os.path.abspath(args.out)
os.makedirs(os.path.join(OUT,'parts'),exist_ok=True); os.chdir(OUT)

# The style the paper's figures were drawn with, written out so that no helper file is needed.
STYLE={'axes.labelsize':9.0,'axes.linewidth':0.6,'axes.spines.right':False,'axes.spines.top':False,'axes.titlelocation':'left','axes.titlesize':9.0,
       'font.family':['sans-serif'],'font.sans-serif':['DejaVu Sans'],'font.size':9.0,'legend.fontsize':8.0,'legend.frameon':False,'patch.linewidth':0.6,
       'pdf.fonttype':42,'ps.fonttype':42,'savefig.bbox':'tight','savefig.dpi':400.0,'xtick.labelsize':7.0,'xtick.major.size':3.0,'xtick.major.width':0.6,
       'ytick.labelsize':7.0,'ytick.major.size':3.0,'ytick.major.width':0.6}
def apply_figure_style(**_):
    matplotlib.rcdefaults(); matplotlib.use('Agg'); matplotlib.rcParams.update(STYLE)
def panel_letter(ax,letter,dx=-0.18,dy=1.02):
    ax.text(dx,dy,letter,transform=ax.transAxes,fontsize=matplotlib.rcParams['font.size']+1,fontweight='bold',ha='left',va='bottom')
INK='#191919'; SEC='#666666'; GRID='#E3E3E3'; BLUE='#257de0'; ORANGE='#f47230'; LIGHT='#9DC3F2'
def wilson(x,n,z=1.959964):
    p=x/n; d=1+z*z/n; c=(p+z*z/(2*n))/d; h=z*math.sqrt(p*(1-p)/n+z*z/(4*n*n))/d
    return c-h,c+h
def clean(A_):
    A_.xaxis.grid(True,color=GRID,lw=0.6); A_.set_axisbelow(True); A_.tick_params(axis='y',length=0); A_.tick_params(axis='x',colors=SEC)
    A_.spines['left'].set_visible(False); A_.spines['bottom'].set_color(GRID)

# ---------------------------------------------------------------- inputs
rows=list(csv.DictReader(open(REPO+'/results_round2/round2_sealed.csv',encoding='utf-8')))
ans={}
for f in sorted(glob.glob(REPO+'/results_round2/main-set-*.json')):
    j=json.load(open(f,encoding='utf-8')); ans.setdefault(j['coder'],{}).update(j['answers'])
idx=pd.read_csv(DATA+'/index/index.csv')
V120=os.path.exists(DATA+'/DATA_DICTIONARY.csv')   # files and columns added in dataset version 1.2.0
prov=pd.read_csv(DATA+'/provenance/course_provenance.csv',dtype=str,keep_default_na=False,usecols=['unitid','code','dedupe_group','description_chars','withheld_no_description']+(['course_id'] if V120 else []))
wc_rows=sum(1 for _ in open(DATA+'/catalog/whole_catalog_courses.csv',encoding='utf-8-sig'))-1
ro=pd.read_csv(DATA+'/index/roster.csv',dtype=str,keep_default_na=False); un=pd.read_csv(DATA+'/index/unscored_institutions.csv',dtype=str,keep_default_na=False)
ipj=pd.read_csv(DATA+'/index/ipeds_join.csv',dtype=str,keep_default_na=False)
sc_ids=set(idx.unitid.astype(str)); ctrl=dict(zip(ro.unitid,ro.control))
r231=idx[idx.ranked==True]
prov['dc']=prov.description_chars.astype(int)
desc=prov[prov.withheld_no_description=='False']
rep=open(DATA+'/validation/round2/round2_report.md',encoding='utf-8').read()

# ================================================================ Figure 1: workflow (a) and timeline (b)
# HAND-TYPED: every count in panel a is a number stated in the paper; every date in panel b is a date stated in the paper.
matplotlib.rcdefaults(); matplotlib.use('Agg')
plt.rcParams.update({'font.family':'DejaVu Sans','font.size':9,'axes.spines.top':False,'axes.spines.right':False,'savefig.dpi':300,'figure.dpi':150})
FILL='#EEF4FC'; FILL2='#FFF3EC'
# Methods: Figure1.png, panel a
# 1. A diagram of the processing steps and the human checks; boxes carry counts stated in the paper.
fig,ax=plt.subplots(figsize=(7.4,7.6)); ax.set_xlim(0,10.6); ax.set_ylim(0,13.6); ax.axis('off')
def box(x,y,w,h,title,sub,fc):
    ax.add_patch(FancyBboxPatch((x,y),w,h,boxstyle='round,pad=0.02,rounding_size=0.12',fc=fc,ec=INK,lw=0.8))
    ax.text(x+0.15,y+h-0.2,title,ha='left',va='top',fontsize=8.6,fontweight='bold',color=INK)
    ax.text(x+0.15,y+h-0.58,sub,ha='left',va='top',fontsize=7.6,color=INK,linespacing=1.3)
L=[("Target population","308 institutions: at least 50 art and design degrees\na year, or on the U.S. News fine-arts list"),
   ("Catalog harvest, 9–21 September 2026","257 institutions scored; 1,141,920 records"),
   ("Merge repeated records","993,796 distinct courses"),
   ("Identify the art unit by subject prefix","Model verdicts, published hand rulings, maker rule:\n84,254 records; 76,305 distinct courses"),
   ("Classify every described art-unit record","80,951 records; five measures and one of twelve\nsubject categories; model at temperature 0"),
   ("Apply rulings after classification","Industry roles (52 courses leave venture);\ncritique (73 courses leave creative process)"),
   ("Released files","Index (257 institutions; 231 reported), scorecards,\nprovenance, whole-catalog index, rulings, rubric")]
ys=[11.5,9.9,8.5,6.75,5.0,3.25,1.5]; hs=[1.35,1.05,1.05,1.4,1.4,1.4,1.4]
for (t,sub),y,h in zip(L,ys,hs): box(0.2,y,5.2,h,t,sub,FILL)
for i in range(len(ys)-1):
    ax.add_patch(FancyArrowPatch((2.8,ys[i]),(2.8,ys[i+1]+hs[i+1]),arrowstyle='-|>',mutation_scale=9,lw=0.8,color=INK))
R=[(6.75,"Art-unit boundary","Two coders; 80 subject prefixes"),
   (5.0,"Labels, round one","Three coders; 360 sampled courses; all\ncreative-process and audience labels"),
   (3.25,"Labels, round two","Pre-registered; two coders; 357 venture\nlabels; 450 unmarked courses; rulings"),
   (1.5,"Stability","385 courses reclassified with changed\ncompanions, order and day")]
for y,t,sub in R:
    box(6.0,y,4.4,1.4,t,sub,FILL2)
    ax.add_patch(FancyArrowPatch((6.0,y+0.7),(5.4,y+0.7),arrowstyle='-|>',mutation_scale=9,lw=0.8,color=SEC,linestyle=(0,(3,2))))
ax.text(0.2,13.5,"Processing",fontsize=9,fontweight='bold',color=SEC,va='top'); ax.text(6.0,8.65,"Human checks and tests",fontsize=9,fontweight='bold',color=SEC,va='top')
fig.savefig('parts/Figure1a_workflow.png',bbox_inches='tight',facecolor='white'); plt.close(fig)


apply_figure_style()
D=lambda m,d: dt.date(2026,m,d)
fig,ax=plt.subplots(figsize=(7.2,3.5)); fig.subplots_adjust(left=0.215,right=0.985,top=0.97,bottom=0.12)
lanes=['Catalogs and\nclassification','Instruction and\ndefinitions','Round one','Round two','Public releases']
Y={n:len(lanes)-1-i for i,n in enumerate(lanes)}
def bar(l,d0,d1,col,dy=0.0): ax.plot([d0,d1],[Y[l]+dy,Y[l]+dy],color=col,lw=5,solid_capstyle='butt',zorder=2)
def dot(l,d,col,dy=0.0,mk='o'): ax.scatter([d],[Y[l]+dy],s=30,color=col,marker=mk,zorder=3,edgecolor='white',lw=0.8)
def lab(l,d,txt,dy=0.0,dx=2,ha='left',va='center'): ax.annotate(txt,(d,Y[l]+dy),xytext=(dx,0),textcoords='offset points',ha=ha,va=va,fontsize=7,color=INK,linespacing=1.15)
L=lanes
bar(L[0],D(9,9),D(9,21),SEC,0.2); lab(L[0],D(9,21),'Catalog harvest, 9–21 September',0.2,dx=5)
bar(L[0],D(9,10),D(9,29),BLUE,-0.2); dot(L[0],D(9,29),BLUE,-0.2); lab(L[0],D(9,29),'Classification, 10–29 September; every described\nart-unit course classified by 29 September',-0.2,dx=5)
dot(L[1],D(9,10),INK,0.2); lab(L[1],D(9,10),'10 September: venture question in its released wording',0.2,dx=5)
dot(L[1],D(9,15),INK,-0.2); lab(L[1],D(9,15),'15 September: broader venture definition ruled; test set re-marked',-0.2,dx=5)
dot(L[2],D(9,21),BLUE,0.2); dot(L[2],D(9,22),BLUE,0.2); lab(L[2],D(9,22),'Sample drawn 21 September, sealed 22 September',0.2,dx=5)
bar(L[2],D(10,9),D(10,31),BLUE,-0.2); lab(L[2],D(10,9),'Coding from 9 October',-0.2,dx=-5,ha='right')
bar(L[3],D(10,30),D(11,8),ORANGE,0.0); lab(L[3],D(10,30),'Pre-registered coding, 30 October to 8 November;\nregistered analysis run 8 November',0.0,dx=-5,ha='right')
dot(L[4],D(11,13),INK,0.0,'D'); lab(L[4],D(11,13),'13 November: dataset 1.0.0,\ncode 1.0.0, companion preprint',0.0,dx=-5,ha='right')
dot(L[4],D(12,4),INK,0.0,'D'); lab(L[4],D(12,4),'4 December:\ndataset 1.1.0',0.0,dx=-5,ha='right')
ax.set_yticks([Y[n] for n in lanes]); ax.set_yticklabels(lanes,color=INK); ax.set_ylim(-0.6,len(lanes)-0.4)
ax.set_xlim(D(9,6),D(12,8)); ax.xaxis.set_major_locator(mdates.MonthLocator()); ax.xaxis.set_major_formatter(mdates.DateFormatter('1 %B'))
ax.xaxis.set_minor_locator(mdates.WeekdayLocator(byweekday=mdates.MO)); ax.tick_params(axis='x',which='minor',length=2,color=GRID)
ax.xaxis.grid(True,color=GRID,lw=0.6); ax.set_axisbelow(True); ax.tick_params(axis='y',length=0); ax.tick_params(axis='x',colors=SEC)
for yv in range(len(lanes)-1): ax.axhline(yv+0.5,color=GRID,lw=0.6,zorder=0)
ax.spines['left'].set_visible(False); ax.spines['bottom'].set_color(GRID); ax.set_xlabel('2026',color=SEC)
# Methods: Figure1.png, panel b
# 1. Every date is one stated in the manuscript's Methods, Data Records or Technical Validation; no date is inferred.
# 2. Bars show periods (harvest, classification, coding); points show single days.
# 3. The round-one coding bar runs from 9 October to the end of October, the month the manuscript gives; its end date is not recorded to the day.
fig.savefig('parts/Figure1b_timeline.png'); plt.close(fig)


matplotlib.rcdefaults(); matplotlib.use('Agg')   # the two panels are placed on a plain canvas, with no trimming on save
def _crop(im,pad=12):
    bg=Image.new('RGB',im.size,(255,255,255)); bb=ImageChops.difference(im,bg).getbbox()
    return im.crop((max(0,bb[0]-pad),max(0,bb[1]-pad),min(im.size[0],bb[2]+pad),min(im.size[1],bb[3]+pad)))
a=_crop(Image.open('parts/Figure1a_workflow.png').convert('RGB')); b=_crop(Image.open('parts/Figure1b_timeline.png').convert('RGB'))
W=7.2; wa=a.size[0]/300.0; ha=a.size[1]/300.0   # workflow at the size it was drawn
wb=6.85; hb=wb*b.size[1]/b.size[0]               # timeline close to the size it was drawn
gap=0.30; top=0.05; H=top+ha+gap+hb
fig=plt.figure(figsize=(W,H))
xa=(W-wa)/2+0.1
axa=fig.add_axes([xa/W,(hb+gap)/H,wa/W,ha/H]); axa.imshow(np.asarray(a),interpolation='lanczos'); axa.axis('off')
axb=fig.add_axes([(W-wb)/W,0,wb/W,hb/H]); axb.imshow(np.asarray(b),interpolation='lanczos'); axb.axis('off')
fig.text(0.004,1-top/H-0.002,'a',fontsize=10,fontweight='bold',va='top',ha='left',family='DejaVu Sans')
fig.text(0.004,hb/H+0.012,'b',fontsize=10,fontweight='bold',va='top',ha='left',family='DejaVu Sans')
# Methods: Figure1.png
# 1. Panel a and panel b are drawn above, trimmed of their white borders and placed one above the other on a page-width canvas.
fig.savefig('Figure1.png',dpi=400,facecolor='white'); plt.close(fig)
print('Figure 1 written')

# ================================================================ Figure 2: status of the target population (a) and control (b)
apply_figure_style()
# ---------- status of the 308 with control (sector) of scored and unscored ----------
status=un.reason_group.value_counts().to_dict(); n_rep=int((idx.ranked==True).sum()); n_set=int((idx.ranked==False).sum())
cats=[("Reported",n_rep),("Scored, set aside below a reporting condition",n_set),("No adapter for the catalog platform",status['no downloader yet']),("No course catalog found",status['no catalog found']),("Harvest returned nothing",status['harvest got nothing']),("Same catalog as another institution",status['duplicate catalogue'])]
print(cats, sum(v for _,v in cats))
ctl_order=['Public','Private not-for-profit','Private for-profit']
sc_c=collections.Counter(ctrl[u] for u in sc_ids); un_c=collections.Counter(un.control)
print('scored',dict(sc_c),'unscored',dict(un_c))
fig=plt.figure(figsize=(7.2,4.9)); gs=fig.add_gridspec(2,1,height_ratios=[1.55,1],hspace=0.62,left=0.42,right=0.96,top=0.94,bottom=0.10)
a=fig.add_subplot(gs[0]); b=fig.add_subplot(gs[1])
names=[c_[0] for c_ in cats][::-1]; vals=[c_[1] for c_ in cats][::-1]
a.barh(names,vals,color=BLUE,height=0.62)
for i,v in enumerate(vals): a.text(v+3,i,str(v),va='center',ha='left',fontsize=8,color=INK)
a.set_xlim(0,260); a.set_xlabel('Institutions (of 308)',color=SEC); a.tick_params(axis='y',labelcolor=INK); clean(a); a.set_title('Status of the target population')
yy=np.arange(len(ctl_order))[::-1]; h=0.36
sv=[100*sc_c[k]/len(sc_ids) for k in ctl_order]; uv=[100*un_c[k]/len(un) for k in ctl_order]
b.barh(yy+h/2,sv,height=h,color=BLUE,label=f'Scored ({len(sc_ids)})'); b.barh(yy-h/2,uv,height=h,color=LIGHT,label=f'Not scored ({len(un)})')
for y,k,s_,u_ in zip(yy,ctl_order,sv,uv):
    b.text(s_+1.2,y+h/2,f'{s_:.0f}% ({sc_c[k]})',va='center',ha='left',fontsize=7,color=INK); b.text(u_+1.2,y-h/2,f'{u_:.0f}% ({un_c[k]})',va='center',ha='left',fontsize=7,color=INK)
b.set_yticks(yy); b.set_yticklabels(ctl_order,color=INK); b.set_xlim(0,100); b.set_xticks([0,25,50,75,100]); b.set_xticklabels(['0','25','50','75','100%'])
b.set_xlabel('Share of the group',color=SEC); clean(b); b.set_title('Control of scored and unscored institutions'); b.legend(loc='lower right',frameon=False,fontsize=8)
panel_letter(a,'a',dx=-0.74,dy=1.04); panel_letter(b,'b',dx=-0.74,dy=1.06)
# Methods: Figure2.png
# 1. Panel a counts the 308 institutions of the target population by status: index/index.csv (ranked true or false) for the 257 scored, index/unscored_institutions.csv (reason_group) for the 51 not scored.
# 2. Panel b takes each institution's control from index/roster.csv and gives, within the scored and the unscored group, the share under each control, with the count in parentheses.
# 3. No test of the difference between the groups is made.
fig.savefig('Figure2.png'); plt.close(fig)


# ================================================================ Figure 3: map of the released files
apply_figure_style()
FILL='#EEF4FC'; FILL2='#FFF3EC'; FILL3='#F3F3F3'
cnt=lambda f: sum(1 for _ in open(DATA+'/'+f,encoding='utf-8-sig'))-1
n_idx=len(idx); n_sc=len(glob.glob(DATA+'/index/scorecards/*.json')); n_co=len(glob.glob(DATA+'/index/composition/*.json'))
n_prov=len(prov); n_grp=prov.drop_duplicates(['unitid','dedupe_group']).shape[0]; n_wc=wc_rows
n_board=cnt('index/stage17_course_board.csv'); n_r1=cnt('validation/round1/sealed_390_items.csv'); n_r2=cnt('validation/round2/round2_sealed.csv'); n_cs=cnt('validation/census/census_sealed.csv')
n_ro=len(ro); n_un=len(un); n_ipj=len(ipj)
print(n_idx,n_sc,n_co,n_prov,n_grp,n_wc,n_board,n_r1,n_r2,n_cs,n_ro,n_un,n_ipj)
YLO=-15.3 if V120 else 0.0   # version 1.2.0 adds a row of three files under the map
fig,ax=plt.subplots(figsize=(7.2,5.0*(69.5-YLO)/69.5)); fig.subplots_adjust(left=0.005,right=0.995,top=0.995,bottom=0.005); ax.set_xlim(0,100); ax.set_ylim(YLO,69.5); ax.axis('off')
def box(x,y,w,h,name,lines,fc):
    ax.add_patch(FancyBboxPatch((x,y),w,h,boxstyle='round,pad=0.0,rounding_size=0.8',fc=fc,ec=INK,lw=0.7))
    ax.text(x+1.0,y+h-1.3,name,ha='left',va='top',fontsize=7,family='DejaVu Sans Mono',color=INK,fontweight='bold')
    ax.text(x+1.0,y+h-4.3,lines,ha='left',va='top',fontsize=7,color=INK,linespacing=1.25)
def head(x,y,t,sub): 
    ax.text(x,y,t,ha='left',va='bottom',fontsize=9,color=INK,fontweight='bold'); ax.text(x,y-0.6,sub,ha='left',va='top',fontsize=7,color=SEC)
W=31.5; X=[0.8,34.2,67.6]
head(X[0],66.3,'Institutions','one row or one file for each institution')
head(X[1],66.3,'Courses','rows carry the institution and the course code')
head(X[2],66.3,'Validation samples','items carry the institution and the course code')
# institution column
yb=[53.0,42.3,31.6,20.9,7.0]; hb=[8.6,8.6,8.6,8.6,11.8]
box(X[0],yb[0],W,hb[0],'index/index.csv',f'{n_idx} rows: counts, shares and\nflags for each institution',FILL)
box(X[0],yb[1],W,hb[1],'index/scorecards/{unitid}.json',f'{n_sc} files: the courses counted\non each measure',FILL)
box(X[0],yb[2],W,hb[2],'index/composition/{unitid}.json',f'{n_co} files: the subject category\nof each art-unit course',FILL)
box(X[0],yb[3],W,hb[3],'index/ipeds_join.csv',f'{n_ipj} rows: sector, size and\nCarnegie classifications',FILL)
box(X[0],yb[4],W,hb[4],'index/roster.csv',f'{n_ro:,} rows: the roster behind\nthe target population\nunscored_institutions.csv:\n{n_un} rows',FILL)
# course column
yc=[47.0,28.5,14.5]; hc=[14.6,14.6,10.0]
box(X[1],yc[0],W,hc[0],'provenance/\ncourse_provenance.csv',f'\n{n_prov:,} rows: every art-unit\ncatalog record, with its hash;\ndedupe_group gathers records\ninto {n_grp:,} courses',FILL2)
box(X[1],yc[1],W,hc[1],'catalog/\nwhole_catalog_courses.csv',f'\n{n_wc:,} rows: every distinct\ncourse in every unit; course_id;\nin_art_unit marks the\n{n_grp:,} art-unit courses',FILL2)
box(X[1],yc[2],W,hc[2],'index/\nstage17_course_board.csv',f'\n{n_board} rows: rulings applied\nafter classification',FILL2)
# validation column
yv_=[51.6,39.6,27.6,13.0]; hv=[10.0,10.0,10.0,12.6]
box(X[2],yv_[0],W,hv[0],'validation/round1/\nsealed_390_items.csv',f'\n{n_r1} items of round one',FILL3)
box(X[2],yv_[1],W,hv[1],'validation/round2/\nround2_sealed.csv',f'\n{n_r2:,} rows of round two',FILL3)
box(X[2],yv_[2],W,hv[2],'validation/census/\ncensus_sealed.csv',f'\n{n_cs} items of the pool reading',FILL3)
box(X[2],yv_[3],W,hv[3],"Coders' answers",'in the code repository\n(results_round1/, results_round2/)\nand validation/pool_reading/,\nkeyed by item_id',FILL3)
def link(x0,y0,x1,y1,txt,tx,ty,ha='center',style='-'):
    ax.add_patch(FancyArrowPatch((x0,y0),(x1,y1),arrowstyle='-',lw=0.9,color=SEC,linestyle=style,shrinkA=0,shrinkB=0))
    ax.text(tx,ty,txt,ha=ha,va='center',fontsize=7,family='DejaVu Sans Mono',color=INK,bbox=dict(fc='white',ec='none',pad=0.6))
# institution spine
ax.plot([X[0]+W+1.0]*2,[yb[4]+hb[4]/2,yb[0]+hb[0]/2],color=SEC,lw=0.9)
for y,h_ in zip(yb,hb): ax.plot([X[0]+W,X[0]+W+1.0],[y+h_/2]*2,color=SEC,lw=0.9)
# course spine
xs=X[1]-1.0; ax.plot([xs]*2,[yc[2]+hc[2]/2,yc[0]+hc[0]/2],color=SEC,lw=0.9)
for y,h_ in zip(yc,hc): ax.plot([xs,X[1]],[y+h_/2]*2,color=SEC,lw=0.9)
# validation spine
xv=X[2]-1.0; ax.plot([xv]*2,[yv_[3]+hv[3]/2,yv_[0]+hv[0]/2],color=SEC,lw=0.9)
for y,h_ in zip(yv_,hv): ax.plot([xv,X[2]],[y+h_/2]*2,color=SEC,lw=0.9)
# cross links at the bottom
ax.plot([X[0]+W+1.0, X[0]+W+1.0],[yb[4]+hb[4]/2, 3.3],color=SEC,lw=0.9); ax.plot([xs,xs],[yc[2]+hc[2]/2,3.3],color=SEC,lw=0.9); ax.plot([xv,xv],[yv_[3]+hv[3]/2,3.3],color=SEC,lw=0.9)
ax.plot([X[0]+W+1.0, xv],[3.3,3.3],color=SEC,lw=0.9)
ax.text((X[0]+W+1.0+xs)/2+8,3.3,'unitid',ha='center',va='center',fontsize=7,family='DejaVu Sans Mono',color=INK,bbox=dict(fc='white',ec='none',pad=0.8))
ax.text((xs+xv)/2+8,3.3,'unitid + code',ha='center',va='center',fontsize=7,family='DejaVu Sans Mono',color=INK,bbox=dict(fc='white',ec='none',pad=0.8))
if V120:
    # the two course files now share course_id
    n_link=prov[prov.course_id!=''].drop_duplicates(['unitid','dedupe_group']).shape[0]
    xm=X[1]+W/2; ax.plot([xm,xm],[yc[1]+hc[1],yc[0]],color=SEC,lw=0.9)
    ax.text(xm,(yc[1]+hc[1]+yc[0])/2,'course_id',ha='center',va='center',fontsize=7,family='DejaVu Sans Mono',color=INK,bbox=dict(fc='white',ec='none',pad=0.6))
    head(X[0],-2.3,'About the harvest and the fields','files added or extended in version 1.2.0')
    n_cr=cnt('provenance/capture_routes.csv'); n_scp=cnt('catalog/catalog_scope.csv'); n_dd=cnt('DATA_DICTIONARY.csv')
    box(X[0],-14.6,W,8.6,'provenance/capture_routes.csv',f'{n_cr} rows: route, date and scope\nof each harvested catalog file',FILL)
    box(X[1],-14.6,W,8.6,'catalog/catalog_scope.csv',f'{n_scp} rows: whether the harvest\ncovers the whole catalog',FILL)
    box(X[2],-14.6,W,8.6,'DATA_DICTIONARY.csv',f'{n_dd} rows: every field of every\ntable, with type and meaning',FILL3)
    print('course_id links',n_link,'of',n_grp,'art-unit courses;',n_cr,n_scp,n_dd)
# Methods: Figure3.png
# 1. Row and file counts are read from the published archive in this block.
# 2. Joins shown are those tested on the files: institution files share unitid; course files and validation samples share unitid and the course code.
# 3. In version 1.2.0 the provenance file carries course_id, the key of the whole-catalog index, and the map shows that join. In version 1.1.0 the two files share no key and the map shows none.
# 4. In version 1.2.0 a row of three files is added under the map: the capture routes, the catalog scope and the data dictionary.
fig.savefig('Figure3.png'); plt.close(fig)

# ================================================================ Figure 4: overview of the data
apply_figure_style()
rng=np.random.default_rng(7)
fig=plt.figure(figsize=(7.2,5.4)); gs=fig.add_gridspec(2,2,hspace=0.62,wspace=0.42,left=0.10,right=0.975,top=0.93,bottom=0.10,width_ratios=[1,1.15])
a=fig.add_subplot(gs[0,0]); b=fig.add_subplot(gs[1,0]); c2=fig.add_subplot(gs[0,1]); d2=fig.add_subplot(gs[1,1])
# a: art-unit size
sz=r231.n_art_courses.values; bins=np.logspace(np.log10(70),np.log10(4000),24)
a.hist(sz,bins=bins,color=BLUE,edgecolor='white',lw=0.4); a.set_xscale('log'); a.set_xticks([100,300,1000,3000]); a.set_xticklabels(['100','300','1k','3k']); a.minorticks_off()
a.axvline(np.median(sz),color=INK,lw=0.9,ls=(0,(3,2))); a.text(np.median(sz)*1.08,a.get_ylim()[1]*0.93,f'median {int(np.median(sz))}',fontsize=7,color=INK,va='top')
a.set_xlabel('Distinct courses in the art unit',color=SEC); a.set_ylabel('Institutions',color=SEC); a.set_title('Size of the art unit')
# b: description coverage
dcov=100*r231.description_coverage.values
b.hist(dcov,bins=np.arange(70,101.5,1.5),color=BLUE,edgecolor='white',lw=0.4); b.set_xlim(69,101); b.set_xticks([70,80,90,100]); b.set_xticklabels(['70','80','90','100%'])
b.set_xlabel('Courses with a description',color=SEC); b.set_ylabel('Institutions',color=SEC); b.set_title('Description coverage')
# c: shares per measure
cols5=[('pct_technology','Technology'),('pct_practice','Employment'),('pct_venture','Venture'),('pct_self','Creative process'),('pct_audience','Audience')]
yv=np.arange(len(cols5))[::-1]
for y,(col,lab) in zip(yv,cols5):
    v=r231[col].values; c2.scatter(v,y+rng.uniform(-0.22,0.22,len(v)),s=5,color=BLUE,alpha=0.45,lw=0,zorder=2)
    c2.plot([np.median(v)]*2,[y-0.34,y+0.34],color=INK,lw=1.6,zorder=3)
c2.set_yticks(yv); c2.set_yticklabels([c_[1] for c_ in cols5],color=INK); c2.set_xlim(-0.8,31); c2.set_xticks([0,10,20,30]); c2.set_xticklabels(['0','10','20','30%'])
c2.set_xlabel('Share of art-unit courses carrying the label',color=SEC); c2.set_title('Labeled share, by measure'); c2.tick_params(axis='y',length=0); c2.spines['left'].set_visible(False)
# d: description length
L=desc.dc.values; cap=2000
d2.hist(np.clip(L,0,cap),bins=np.arange(0,cap+50,50),color=BLUE,edgecolor='white',lw=0.3)
for xv,lab in ((700,'700'),(900,'900')):
    d2.axvline(xv,color=INK,lw=0.9,ls=(0,(3,2)))
top=d2.get_ylim()[1]
d2.text(690,top*0.97,'700',fontsize=7,color=INK,ha='right',va='top'); d2.text(915,top*0.97,'900',fontsize=7,color=INK,ha='left',va='top')
d2.set_xlim(0,cap+50); d2.set_xticks([0,500,1000,1500,2000]); d2.set_xticklabels(['0','500','1,000','1,500','2,000+'])
d2.set_yticks([0,2000,4000,6000]); d2.set_yticklabels(['0','2k','4k','6k'])
d2.set_xlabel('Characters in the description',color=SEC); d2.set_ylabel('Records',color=SEC); d2.set_title('Length of descriptions')
for ax_ in (a,b,d2): ax_.yaxis.grid(True,color=GRID,lw=0.6); ax_.set_axisbelow(True); ax_.tick_params(colors=SEC)
c2.xaxis.grid(True,color=GRID,lw=0.6); c2.set_axisbelow(True); c2.tick_params(axis='x',colors=SEC)
panel_letter(a,'a',dx=-0.24,dy=1.06); panel_letter(b,'c',dx=-0.24,dy=1.06); panel_letter(c2,'b',dx=-0.42,dy=1.06); panel_letter(d2,'d',dx=-0.20,dy=1.06)
print('n institutions',len(r231),'median size',np.median(sz),'range',sz.min(),sz.max()); print('coverage median',np.median(dcov),'min',dcov.min())
for col,lab in cols5: print(lab,'median %.2f'%r231[col].median(),'max %.2f'%r231[col].max(),'zero at',int((r231[col]==0).sum()))
print('described records',len(L),'median chars',np.median(L),'over 700',int((L>700).sum()),'over 900',int((L>900).sum()),'at or over 2000',int((L>=2000).sum()))
# Methods: Figure4.png
# 1. Panels a to c use the 231 reported institutions in index/index.csv; no institution is named.
# 2. a: distinct art-unit courses (n_art_courses), log scale, with the median. c: share of courses with a description (description_coverage).
# 3. b: for each measure, pct_<measure> for every institution as a jittered point, with a tick at the median; the creative process and employment columns are pct_self and pct_practice.
# 4. d: description length in characters (description_chars) for the 80,951 art-unit records with a description in provenance/course_provenance.csv; lengths of 2,000 or more are gathered in the last bar.
# 5. Dashed lines in d mark 700 and 900 characters, the lengths read by the two classification passes.
fig.savefig('Figure4.png'); plt.close(fig)


# ================================================================ Figure 5: agreement between coders
# HAND-TYPED: the values below are those printed in Table 6 (panel a) and in Technical Validation (panel b).
apply_figure_style()
Mm=['Technology','Employment','Venture','Creative process','Audience']
a3=[(.85,.77,.91),(.72,.60,.81),(.85,.79,.90),(.76,.66,.85),(.54,.45,.62)]
a4=[.73,.59,.57,.53,.51]; k_all=[.51,.77,.88,.78,.71]; k_miss=[.38,.81,.74,.77,.65]
grp=[('Disputed-course test set',.81,(.29,.44)),('Industry-role rulings',.72,(.08,.15))]
ha_=[Line2D([],[],marker='o',color=BLUE,lw=1.4,markerfacecolor=BLUE,markeredgecolor='white',markersize=7,label='Round one, α, three coders (95% interval)'),
     Line2D([],[],marker='o',color='none',markerfacecolor='white',markeredgecolor=BLUE,markeredgewidth=1.5,markersize=6.5,label='Round one, α, with the excluded coder'),
     Line2D([],[],marker='s',color='none',markerfacecolor=ORANGE,markeredgecolor='white',markersize=7,label='Round two, κ, all items'),
     Line2D([],[],marker='s',color='none',markerfacecolor='white',markeredgecolor=ORANGE,markeredgewidth=1.5,markersize=6.5,label='Round two, κ, 450 unmarked courses')]
hb_=[Line2D([],[],marker='s',color='none',markerfacecolor=ORANGE,markeredgecolor='white',markersize=7,label='The two coders with each other'),
     Line2D([],[],marker='D',color='none',markerfacecolor=INK,markeredgecolor='white',markersize=6.5,label='Each coder with the author')]
fig=plt.figure(figsize=(7.2,4.0))
gs=fig.add_gridspec(1,2,width_ratios=[2.05,1],wspace=0.24,left=0.155,right=0.975,top=0.88,bottom=0.30)
ax=fig.add_subplot(gs[0]); bx=fig.add_subplot(gs[1])
for i,m in enumerate(Mm):
    y=len(Mm)-1-i
    ax.plot([a3[i][1],a3[i][2]],[y+0.24,y+0.24],color=BLUE,lw=1.4,zorder=2)
    ax.scatter(a3[i][0],y+0.24,s=46,color=BLUE,zorder=3,edgecolor='white',lw=1.2)
    ax.scatter(a4[i],y+0.08,s=40,facecolor='white',edgecolor=BLUE,lw=1.5,zorder=3)
    ax.scatter(k_all[i],y-0.08,s=46,marker='s',color=ORANGE,zorder=3,edgecolor='white',lw=1.2)
    ax.scatter(k_miss[i],y-0.24,s=40,marker='s',facecolor='white',edgecolor=ORANGE,lw=1.5,zorder=3)
ax.set_yticks(range(len(Mm))); ax.set_yticklabels(Mm[::-1],color=INK); ax.set_xlim(0.3,1.0); ax.set_ylim(-0.55,len(Mm)-0.30)
for v in (.667,.80): ax.axvline(v,color=SEC,lw=0.7,ls=(0,(2,3)),zorder=1)
ax.text(.667,len(Mm)-0.33,'.667',ha='center',va='bottom',fontsize=7,color=SEC); ax.text(.80,len(Mm)-0.33,'.80',ha='center',va='bottom',fontsize=7,color=SEC)
ax.set_xticks([.3,.4,.5,.6,.7,.8,.9,1.0]); ax.set_xticklabels(['.3','.4','.5','.6','.7','.8','.9','1.0'])
ax.set_xlabel('Agreement between coders (α or κ)',color=SEC); ax.set_title('By measure',pad=14)
for j,(name,cc,ca) in enumerate(grp):
    y=1-j
    bx.scatter(cc,y,s=46,marker='s',color=ORANGE,zorder=3,edgecolor='white',lw=1.2)
    bx.scatter(list(ca),[y,y],s=44,marker='D',color=INK,zorder=3,edgecolor='white',lw=1.0)
    bx.text(0.0,y+0.26,name,ha='left',va='bottom',fontsize=8,color=INK)
bx.set_xlim(-0.02,1.0); bx.set_ylim(-0.6,1.75); bx.set_yticks([]); bx.set_xticks([0,.2,.4,.6,.8,1.0]); bx.set_xticklabels(['0','.2','.4','.6','.8','1.0'])
bx.set_xlabel('Agreement (κ)',color=SEC); bx.set_title("On the author's rulings",pad=14)
for A in (ax,bx):
    A.xaxis.grid(True,color=GRID,lw=0.6); A.set_axisbelow(True); A.tick_params(axis='y',length=0); A.tick_params(axis='x',colors=SEC)
    A.spines['left'].set_visible(False); A.spines['bottom'].set_color(GRID)
panel_letter(ax,'a',dx=-0.30,dy=1.07); panel_letter(bx,'b',dx=-0.10,dy=1.07)
fig.legend(handles=ha_,loc='lower left',ncol=1,frameon=False,fontsize=8,handletextpad=0.4,bbox_to_anchor=(0.15,0.0))
fig.legend(handles=hb_,loc='lower left',ncol=1,frameon=False,fontsize=8,handletextpad=0.4,bbox_to_anchor=(0.685,0.085))
# Methods: Figure5.png
# 1. Panel a repeats the values of Table 6: round-one Krippendorff alpha for three coders with bootstrap intervals, alpha with the excluded coder, and round-two Cohen kappa on all items and on the 450 unmarked courses.
# 2. Panel b uses the kappa values of the registered round-two analysis: the two coders with each other and each coder with the author's verdicts.
# 3. Test set: 58 rows coded, 55 with a decided verdict for the comparison with the author; industry-role rulings: 59 rows.
# 4. Dotted lines mark Krippendorff's thresholds of .667 and .80.
fig.savefig('Figure5.png'); plt.close(fig)


# ================================================================ Figure 6: precision (a) and estimated recall (b)
# HAND-TYPED: counts and intervals are those printed in Table 7 and Technical Validation; the Wilson intervals for 42 of 53 and 23 of 33 are computed here.
apply_figure_style()
w_t=wilson(42,53); w_e=wilson(23,33); w_v=wilson(326,357)
M5=['Technology','Employment','Venture','Creative process','Audience']
# precision: (value, lo, hi, round, filled)
prec=[(42/53,*w_t,1,True),(23/33,*w_e,1,True),(326/357,.879,.938,2,True),(.888,.843,.929,1,False),(.936,.907,.962,1,True)]
rec=[(75,64,87),(55,45,68),(25,14,61),(65,52,81),(76,66,86)]
h=[Line2D([],[],marker='o',color=BLUE,lw=1.4,markerfacecolor=BLUE,markeredgecolor='white',markersize=7,label='Round one, majority of three coders'),
   Line2D([],[],marker='o',color=BLUE,lw=1.4,markerfacecolor='white',markeredgecolor=BLUE,markersize=6.5,label='Round one, courses not titled critique'),
   Line2D([],[],marker='s',color=ORANGE,lw=1.4,markerfacecolor=ORANGE,markeredgecolor='white',markersize=7,label='Round two, both coders')]
ys=list(range(len(M5)))[::-1]
fig,(a,b)=plt.subplots(1,2,figsize=(7.2,3.1),sharey=True,gridspec_kw={'wspace':0.10,'left':0.17,'right':0.975,'bottom':0.36,'top':0.87})
for y,(v,lo,hi,rnd,filled) in zip(ys,prec):
    col=BLUE if rnd==1 else ORANGE; mk='o' if rnd==1 else 's'
    a.plot([lo,hi],[y,y],color=col,lw=1.4,zorder=2,solid_capstyle='butt')
    a.scatter(v,y,s=46,marker=mk,facecolor=col if filled else 'white',edgecolor='white' if filled else col,lw=1.2 if filled else 1.5,zorder=3)
    a.text(hi+0.025,y,f'{v:.2f}'.lstrip('0'),va='center',ha='left',fontsize=7,color=INK)
for y,(v,lo,hi) in zip(ys,rec):
    b.plot([lo,hi],[y,y],color=ORANGE,lw=1.4,zorder=2,solid_capstyle='butt')
    b.scatter(v,y,s=46,marker='s',facecolor=ORANGE,edgecolor='white',lw=1.2,zorder=3)
    b.text(hi+2.5,y,f'{v}%',va='center',ha='left',fontsize=7,color=INK)
a.set_yticks(ys); a.set_yticklabels(M5,color=INK); a.set_ylim(-0.6,len(M5)-0.4)
a.set_xlim(0.4,1.08); a.set_xticks([.4,.6,.8,1.0]); a.set_xticklabels(['.4','.6','.8','1.0'])
b.set_xlim(0,100); b.set_xticks([0,25,50,75,100]); b.set_xticklabels(['0','25','50','75','100%'])
a.set_xlabel('Share of labels that coders confirmed',color=SEC); b.set_xlabel('Share of qualifying courses that carry the label',color=SEC)
a.set_title('Precision'); b.set_title('Estimated recall')
for ax in (a,b):
    ax.xaxis.grid(True,color=GRID,lw=0.6); ax.set_axisbelow(True); ax.tick_params(axis='y',length=0); ax.tick_params(axis='x',colors=SEC)
    ax.spines['left'].set_visible(False); ax.spines['bottom'].set_color(GRID)
panel_letter(a,'a',dx=-0.40,dy=1.05); panel_letter(b,'b',dx=-0.07,dy=1.05)
fig.legend(handles=h[:2],loc='lower left',ncol=1,frameon=False,fontsize=8,handletextpad=0.5,bbox_to_anchor=(0.16,0.0))
fig.legend(handles=h[2:],loc='lower left',ncol=1,frameon=False,fontsize=8,handletextpad=0.5,bbox_to_anchor=(0.585,0.075))
# Methods:
# 1. Values are those printed in Table 7 and Technical Validation of the manuscript; nothing is re-estimated here except two intervals.
# 2. Precision: venture is 326 of 357 with its Wilson interval; audience and creative process are the round-one shares with the bootstrap intervals given in the text.
# 3. Technology (42 of 53) and employment (23 of 33): Wilson 95% intervals computed here from those counts.
# 4. Creative process precision is drawn open because it covers the courses not titled critique and predates the critique rulings.
# 5. Estimated recall and its interval are the last column of Table 7; lines are 95% intervals.
fig.savefig('Figure6.png'); plt.close(fig)

# ================================================================ Figure 7: subject categories, coders against the dataset
apply_figure_style()
MAP={'1':'studio','2':'history_theory','3':'independent','4':'capstone','5':'technology','6':'practice','7':'liberal_arts','8':'pedagogy','9':'venture','0':'self','Q':'audience','W':'other'}
C=sorted(ans)
comp={}
for f in glob.glob(DATA+'/index/composition/*.json'):
    j=json.load(open(f)); u=str(j['unitid'])
    for co in j['courses']:
        comp.setdefault((u,co['code']),[]).append(co['bucket'])
        for al in co.get('also_listed_as',[]) or []:
            k=al if isinstance(al,str) else al.get('code')
            comp.setdefault((u,k),[]).append(co['bucket'])
print('composition course keys', len(comp), collections.Counter(len(set(v)) for v in comp.values()))
T3={r['item_id']:r for r in rows if r['stratum']=='T3'}
found=collections.Counter(); look={}
for i,r in T3.items():
    b=comp.get((r['unitid'],r['code']))
    look[i]=(sorted(set(b))[0] if b and len(set(b))==1 else ('AMBIG' if b else None))
    found[(bool(r['comp_category']), look[i] is not None)]+=1
print('(has category in sample file, found in composition file):', dict(found))
# consistency where both exist
both=[(r['comp_category'],look[i]) for i,r in T3.items() if r['comp_category'] and look[i]]
print('agree where both exist:', sum(a==b for a,b in both), 'of', len(both))
def cohen(a,b):
    a=np.asarray(a);b=np.asarray(b);cats=np.union1d(a,b);po=(a==b).mean();pe=sum((a==c_).mean()*(b==c_).mean() for c_ in cats); return (po-pe)/(1-pe)
I=list(T3)
agree=[i for i in I if ans[C[0]][i]['cat']==ans[C[1]][i]['cat']]
ds={i:look[i] for i in I}
print('agreed',len(agree),'registered match',sum(MAP.get(ans[C[0]][i]['cat'])==T3[i]['comp_category'] for i in agree),'match with dataset categories',sum(MAP.get(ans[C[0]][i]['cat'])==ds[i] for i in agree))
for c_ in C:
    print(c_,'kappa vs sample-file category %.3f'%cohen([MAP.get(ans[c_][i]['cat'],'x') for i in I],[T3[i]['comp_category'] for i in I]),' vs dataset category %.3f'%cohen([MAP.get(ans[c_][i]['cat'],'x') for i in I],[ds[i] for i in I]))
conf2=collections.Counter((MAP.get(ans[C[0]][i]['cat'],'?'),ds[i]) for i in agree)
print(pd.Series(conf2).unstack(fill_value=0).to_string())
# ---------- subject-category grid with the dataset's categories ----------
order=['studio','history_theory','technology','capstone','independent','practice','pedagogy','venture']
NAME={'studio':'Studio','history_theory':'History and theory','technology':'Technology','capstone':'Capstone','independent':'Independent study','practice':'Professional practice','pedagogy':'Art education','venture':'Venture'}
mat=np.array([[conf2.get((r_,c_),0) for c_ in order] for r_ in order]); print(mat.sum(), int(np.trace(mat)))
fig,ax=plt.subplots(figsize=(5.2,3.9)); fig.subplots_adjust(left=0.29,right=0.98,top=0.70,bottom=0.05)
cm=LinearSegmentedColormap.from_list('b',['#FFFFFF','#CFE1F8','#257de0','#0f3f7a'])
ax.imshow(np.ma.masked_equal(mat,0),cmap=cm,vmin=0,vmax=mat.max(),aspect='auto')
for i in range(len(order)):
    for j in range(len(order)):
        v=mat[i,j]
        if v: ax.text(j,i,str(v),ha='center',va='center',fontsize=8,color='white' if v>=20 else INK)
        else: ax.text(j,i,'·',ha='center',va='center',fontsize=7,color='#B5B5B5')
    ax.add_patch(plt.Rectangle((i-0.5,i-0.5),1,1,fill=False,ec=INK,lw=0.8))
ax.set_xticks(range(len(order))); ax.set_xticklabels([NAME[c_] for c_ in order],rotation=40,ha='left',rotation_mode='anchor',color=INK)
ax.xaxis.tick_top(); ax.set_yticks(range(len(order))); ax.set_yticklabels([NAME[c_] for c_ in order],color=INK); ax.tick_params(length=0)
for sp in ax.spines.values(): sp.set_visible(False)
ax.set_xlabel("Classifier's category in the dataset",color=SEC); ax.xaxis.set_label_position('top'); ax.set_ylabel("Category on which both coders agreed",color=SEC)
# Methods: Figure7.png
# 1. The 150 round-two subject-category items (stratum T3) and both coders' published answers; kept the 129 courses on which the coders chose the same category.
# 2. Columns are the classifier's category for each course as released in index/composition/{unitid}.json, matched by institution and course code (all 150 matched; one category each).
# 3. The sealed sample file has no category for 27 of the 150 (23 of the 129); where it has one, it equals the dataset's for all 123.
# 4. Outlined cells are matches; dots are zero.
fig.savefig('Figure7.png'); plt.close(fig)

# ================================================================ Figure 8: stability of the labels
# HAND-TYPED: the seven bars of panel a are the values of Table 9 (three are the mean of two comparisons); panel b is read from the dataset by code.
apply_figure_style()
# ---------- stability: whole label set (a) and per measure (b) ----------
tab={}
for line in rep[rep.find('## Item 3'):rep.find('Reading: if A')].split('\n'):
    if line.startswith('|') and '%' in line:
        cells=[x.strip() for x in line.strip('|').split('|')]; name=cells[0].replace('*','')
        whole=float(re.search(r'\(([\d.]+)%\)',cells[1]).group(1)); ks=[float(re.search(r'κ ([\d.]+)',x).group(1)) for x in cells[2:7]]
        tab[name]={'whole':whole,'k':dict(zip(['technology','venture','practice','self','audience'],ks))}
for k,v in tab.items(): print(k,v)
rowsS=[("Two fresh runs of the same requests",99.0),("Later run of the same requests (mean of two)",96.1),("Different companion courses",89.6),("Same requests, reverse order",88.8),("Released labels against a fixed-order rerun (mean of two)",88.6),("Each course alone against a request of 20 (mean of two)",87.1),("Released labels against own-institution requests",85.2)]
same=['B vs replicate 1','B vs replicate 2']; ctxt=['A vs B','A vs production','C vs A','C vs B','D vs A','production vs replicate 1']
meas=[('technology','Technology'),('practice','Employment'),('venture','Venture'),('self','Creative process'),('audience','Audience')]
fig=plt.figure(figsize=(7.2,5.6)); gs=fig.add_gridspec(2,1,height_ratios=[1.25,1],hspace=0.55,left=0.47,right=0.955,top=0.95,bottom=0.17)
a=fig.add_subplot(gs[0]); b=fig.add_subplot(gs[1])
names=[r_[0] for r_ in rowsS][::-1]; vals=[r_[1] for r_ in rowsS][::-1]
a.barh(names,vals,color=BLUE,height=0.62)
for i,v in enumerate(vals): a.text(v+0.6,i,f'{v:.1f}%',va='center',ha='left',fontsize=7,color=INK)
a.set_xlim(0,112); a.set_xticks([0,20,40,60,80,100]); a.set_xlabel('Courses with the same labels on all five measures (of 385)',color=SEC); a.tick_params(axis='y',labelcolor=INK); clean(a); a.set_title('Complete label set')
ym=np.arange(len(meas))[::-1]
for y,(key,lab) in zip(ym,meas):
    cv=[tab[c_]['k'][key] for c_ in ctxt]; sv_=[tab[c_]['k'][key] for c_ in same]
    b.plot([min(cv),max(cv)],[y-0.13,y-0.13],color=ORANGE,lw=1.2,zorder=2); b.scatter(cv,[y-0.13]*len(cv),s=22,color=ORANGE,zorder=3,edgecolor='white',lw=0.6)
    b.scatter(sv_,[y+0.13]*len(sv_),s=26,color=BLUE,zorder=3,edgecolor='white',lw=0.6)
b.set_yticks(ym); b.set_yticklabels([m_[1] for m_ in meas],color=INK); b.set_xlim(0.6,1.0); b.set_xticks([.6,.7,.8,.9,1.0]); b.set_xticklabels(['.6','.7','.8','.9','1.0']); b.set_ylim(-0.6,len(meas)-0.4)
b.set_xlabel('Agreement between two classifications of the same 385 courses (κ)',color=SEC); clean(b); b.set_title('By measure')
hh=[Line2D([],[],marker='o',color='none',markerfacecolor=BLUE,markeredgecolor='white',markersize=6.5,label='Same requests on a later day (two comparisons)'),
    Line2D([],[],marker='o',color=ORANGE,lw=1.2,markerfacecolor=ORANGE,markeredgecolor='white',markersize=6,label='Companions, order or request size changed (six comparisons)')]
fig.legend(handles=hh,loc='lower left',frameon=False,fontsize=8,bbox_to_anchor=(0.30,0.0))
panel_letter(a,'a',dx=-0.86,dy=1.03); panel_letter(b,'b',dx=-0.86,dy=1.05)
# Methods: Figure8.png
# 1. Panel a repeats the whole-label-set agreement of the stability table (385 items of the round-one sample), three bars as the mean of two comparisons.
# 2. Panel b reads Cohen's kappa for each measure from the comparison table in validation/round2/round2_report.md, parsed by code.
# 3. Blue points: the two comparisons of the same requests run on a later day. Orange points: the six comparisons in which companions, order or request size differ, joined by a line over their range.
fig.savefig('Figure8.png'); plt.close(fig)

print('all figures written to',OUT)
