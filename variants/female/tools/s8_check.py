import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from paths import REPO, MH, OUT
import json, numpy as np, trimesh, csv, sys
from scipy.spatial import cKDTree
R=REPO; FIX='--fix' in sys.argv
z=np.load('z.npz'); Z=z['V']; ZL=np.load('labels.npz')['ZL']; zt=cKDTree(Z)
lab=lambda p: ZL[zt.query(p)[1]]
PJ=json.load(open(R+'variants/female/data/points.json'))
Pm={p['id']:p for p in json.load(open(R+'data/points.json'))['points']}
Pf={p['id']:np.array(p['pos']) for p in PJ['points']}
Rm=json.load(open(R+'data/rulers.json'))['rulers']; Rf=json.load(open(R+'variants/female/data/rulers.json'))['rulers']
lift=json.load(open(R+'site/public/female/body/lift.json'))['points']
skin=trimesh.load(R+'variants/female/data/body/skin.glb',force='mesh')
def coords(p,ins,cun):
    a=np.array(ins['a']); b=np.array(ins['b']); ab=b-a; L=np.linalg.norm(ab); u=ab/L; mm=L/cun
    t=(p-a)@u/mm; perp=np.linalg.norm((p-a)-((p-a)@u)*u)/mm; return t,perp,u,mm
INST=[]
for rm,rf in zip(Rm,Rf):
    for im,iff in zip(rm['instances'],rf['instances']):
        INST.append((rm['id'],rm['cun'],im,iff,lab((np.array(im['a'])+np.array(im['b']))/2)))
TOL_T,TOL_P=0.3,0.5
CHEST_NIPPLE={'ST16','ST17','ST18','CV17','PC1','KI22','KI23','KI24','SP17','SP18','SP19','GB22','GB23','LR14','HT1'}
rows=[]; fixed={}
for pid,p in Pm.items():
    pm=np.array(p['pos']); pf=Pf[pid]; L=lab(pm); res=[]
    for rid,cun,im,iff,rl in INST:
        if rl!=L: continue
        if im['side'] not in ('M',p['side']) and p['side']!='M': continue
        t,pp,_,_=coords(pm,im,cun)
        if not (-0.5<=t<=cun+0.5 and pp<=2.5): continue
        t2,pp2,u,mm=coords(pf,iff,cun); res.append((pp,rid,t,t2,pp2,u,mm))
    chest=(pid in lift and pm[1]>1150 and pm[2]>40) or p['code'] in CHEST_NIPPLE
    r={'id':pid,'code':p['code'],'rulers':len(res),'chest_under_breast':bool(chest)}
    if res:
        res.sort(key=lambda x:x[0]); pp,rid,t,t2,pp2,u,mm=res[0]
        if FIX and abs(t2-t)>TOL_T and not chest:
            q=pf+(t-t2)*mm*u; c,_,_=trimesh.proximity.closest_point(skin,[q]); pf=c[0]; fixed[pid]=[round(float(t2),2),round(float(t),2),rid]
            Pf[pid]=pf
        worst=-1; wr=None
        for pp_,rid_,t_,_,_,_,_ in res:
            iff=[x for x in INST if x[0]==rid_][0]
            ins_=[x for x in INST if x[0]==rid_ and (x[2]['side'] in ('M',p['side']) or p['side']=='M')][0]
            t2_,pp2_,_,_=coords(pf,ins_[3],ins_[1]); s=max(abs(t2_-t_)/TOL_T,abs(pp2_-pp_)/TOL_P)
            if s>worst: worst=s; wr=(rid_,round(t_,2),round(t2_,2),round(pp_,2),round(pp2_,2))
        r.update(primary_ruler=rid, worst_ruler=wr[0], cun_along_male=wr[1], cun_along_female=wr[2], cun_off_male=wr[3], cun_off_female=wr[4], score=round(worst,2))
        r['status']='flag' if worst>1 else 'ok'
    else: r['status']='no ruler'
    if pid in fixed: r['corrected']={'from_cun':fixed[pid][0],'to_cun':fixed[pid][1],'ruler':fixed[pid][2]}
    if chest: r['status']='chest: needs practitioner'
    rows.append(r)
from collections import Counter
c=Counter(r['status'] for r in rows); print(c, 'corrected', len(fixed))
for s in c: print(s, sorted({r['code'] for r in rows if r['status']==s}))
if FIX:
    for p in PJ['points']: p['pos']=[round(float(v),2) for v in Pf[p['id']]]
    json.dump(PJ,open(R+'variants/female/data/points.json','w'),ensure_ascii=False,indent=1)
    rows_=list(csv.reader(open(R+'variants/female/data/points.csv',encoding='utf-8'))); h=rows_[0]; ix=h.index('x_mm')
    for rr in rows_[1:]: rr[ix:ix+3]=[f'{v:.2f}' for v in Pf[rr[0]]]
    csv.writer(open(R+'variants/female/data/points.csv','w',encoding='utf-8',newline='')).writerows(rows_)
json.dump({'description':("Automatic check of the female display variant (NOT verification). For every point and every WHO proportional-bone ruler "
  "on the same body segment that it lies along, the point's position in cun along and across the ruler is measured on the male (panel-agreed) "
  "and the female (carried) body. A point that drifted along its primary ruler was moved back to the male cun value and re-projected onto the "
  "skin ('corrected'). 'flag': still off by more than 0.3 cun along or 0.5 cun across some ruler. 'chest: needs practitioner': defined by the "
  "nipple or intercostal spaces under the breast, which this skin-only model cannot show. 'no ruler': no proportional ruler covers it "
  "(many are defined by bony landmarks such as vertebrae); only a practitioner can check these."),
  'tolerance_cun':{'along':TOL_T,'across':TOL_P},'summary':dict(c),'corrected':len(fixed),'points':rows},open(R+'variants/female/data/check.json','w'),indent=1)
