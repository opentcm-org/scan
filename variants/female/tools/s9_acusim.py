import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from paths import REPO, OUT
# step 9 (optional): compare head and neck points with AcuSim (Sun et al. 2025, Scientific Data, doi:10.1038/s41597-025-04934-9;
# github.com/ZoeApokalypse/acuSim, data public domain on Dryad). Its test_F.blend / test_M.blend hold 3D markers for ~100
# cervicocranial points on one female and one male model. Each AcuSim set is aligned to ours by a similarity transform;
# a female point is flagged when it disagrees with AcuSim's female by 10 mm more than the panel male disagrees with AcuSim's male.
import json, re, pathlib, numpy as np
from blender_asset_tracer import blendfile
AC=os.environ.get('ACUSIM','')
if not AC: sys.exit('set ACUSIM to a checkout of github.com/ZoeApokalypse/acuSim')
def markers(fn):
    bf=blendfile.open_cached(pathlib.Path(fn)); d={}
    for b in bf.find_blocks_from_code(b'OB'):
        d[b.id_name.decode('utf8','ignore')[2:]]=np.array(b.get(b'obmat')).reshape(4,4)[3,:3]
    return d
AF,AM=markers(AC+'/test/test_F.blend'),markers(AC+'/test/test_M.blend')
male={p['id']:np.array(p['pos']) for p in json.load(open(REPO+'data/points.json'))['points']}
fem={p['id']:np.array(p['pos']) for p in json.load(open(OUT+'data/points.json'))['points']}
MAP={'DU':'GV','RN':'CV','SJ':'TE'}
def code(k):
    m=re.match(r'([A-Z]+)(\d+)_',k)
    if not m or k.startswith('EX'): return None
    c=MAP.get(m.group(1),m.group(1))+m.group(2); return 'LI20' if c=='LI120' else c
def pairs(S,ours,side):
    P,Q,ids=[],[],[]
    for k,v in S.items():
        c=code(k)
        if not c: continue
        for sid in (f'{c}_M',f'{c}_{side}',f'{c}_{"R" if side=="L" else "L"}'):
            if sid in ours:
                x,y,z=v; P.append([x*1000,z*1000,-y*1000]); Q.append(ours[sid]); ids.append(sid); break
    return np.array(P),np.array(Q),ids
def fit(P,Q):
    mp,mq=P.mean(0),Q.mean(0); X,Y=P-mp,Q-mq; U,S,Vt=np.linalg.svd(Y.T@X)
    D=np.eye(3); D[2,2]=np.sign(np.linalg.det(U@Vt)); R=U@D@Vt; s=(S*np.diag(D)).sum()/(X**2).sum()
    return np.linalg.norm((P-mp)@R.T*s+mq-Q,axis=1)
P,Q,ids=pairs(AM,male,'L'); gm=dict(zip(ids,fit(P,Q)))
P,Q,ids=pairs(AF,fem,'L');  gf=dict(zip(ids,fit(P,Q)))
c=json.load(open(OUT+'data/check.json')); n=0
for r in c['points']:
    pid=r['id']; base=pid if pid in gf else (pid[:-1]+('L' if pid.endswith('R') else 'R'))
    if base in gf and base in gm:
        r['acusim']={'female_gap_mm':round(float(gf[base]),1),'male_gap_mm':round(float(gm[base]),1)}
        if gf[base]-gm[base]>10 and not r['status'].startswith('chest'): r['status']='flag'; n+=1
from collections import Counter
c['summary']=dict(Counter(r['status'] for r in c['points']))
c['acusim']={'source':'AcuSim test_F/test_M markers, github.com/ZoeApokalypse/acuSim (public domain)','points_compared':len(gf),
  'median_gap_mm':{'female_vs_ours':round(float(np.median(list(gf.values()))),1),'male_vs_panel':round(float(np.median(list(gm.values()))),1)},
  'rule':'flag when the female gap exceeds the male gap by more than 10 mm'}
json.dump(c,open(OUT+'data/check.json','w'),indent=1)
print('AcuSim: compared',len(gf),'| median gap female %.1f mm, male baseline %.1f mm | newly flagged %d'%(np.median(list(gf.values())),np.median(list(gm.values())),n), c['summary'])
