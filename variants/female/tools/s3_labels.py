import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from paths import REPO, MH, OUT
import numpy as np, trimesh, json
from scipy.spatial import cKDTree
sc=trimesh.load(REPO+'data/body/bone.glb')
ARM=('humerus','radius','ulna','scaphoid','lunate','triquetr','pisiform','trapezium','trapezoid','capitate','hamate','metacarpal','phalan')
LEG=('femur','patella','tibia','fibula','talus','calcane','navicular','cuboid','cuneiform','metatarsal')
P=[];Lb=[]
for node in sc.graph.nodes_geometry:
    T,gn=sc.graph[node]; g=sc.geometry[gn]; n=gn.lower()
    V=trimesh.transform_points(g.vertices,T)
    if 'phalan' in n: lab = None  # decide by height below
    side=1 if n.endswith('.l') else 2
    if any(k in n for k in ARM) and not any(k in n for k in ('foot','toe')): lab=side  # 1 armL 2 armR
    elif any(k in n for k in LEG): lab=2+side          # 3 legL 4 legR
    else: lab=0
    if 'phalan' in n: lab = (side if V[:,1].mean()>300 else 2+side)
    if not (n.endswith('.l') or n.endswith('.r')) and lab!=0: lab=0
    idx=np.random.default_rng(0).choice(len(V),min(len(V),400),replace=False)
    P.append(V[idx]); Lb.append(np.full(len(idx),lab))
P=np.vstack(P); Lb=np.concatenate(Lb)
Z=np.load('z.npz')['V']; _,j=cKDTree(P).query(Z); ZL=Lb[j]
# MH labels from dominant weight group
WT=json.load(open(MH+'/makehuman/data/rigs/default_weights.mhw'))['weights']
n=13380; best=np.zeros(n); XL=np.zeros(n,int)
for b,vw in WT.items():
    a=np.array(vw); idx=a[:,0].astype(int); w=a[:,1]; m=idx<n; idx,w=idx[m],w[m]
    nm=b[:-2] if b[-2:] in ('.L','.R') else b
    s=1 if b.endswith('.L') else 2
    lab=s if nm.startswith(('upperarm','lowerarm','wrist','finger','metacarpal')) else (2+s if nm.startswith(('upperleg','lowerleg','foot','toe')) else 0)
    up=w>best[idx]; XL[idx[up]]=lab; best[idx[up]]=w[up]
print('Z labels',np.bincount(ZL),'X labels',np.bincount(XL))
np.savez('labels.npz',ZL=ZL,XL=XL)
ZL=np.load('labels.npz')['ZL']; XL=np.load('labels.npz')['XL']
m=(ZL==0)&(Z[:,1]<600); ZL[m]=np.where(Z[m,0]>0,3,4)
X0=np.load('mh.npz')['M'][:13380]*100
print('fixed low torso verts',m.sum())
np.savez('labels.npz',ZL=ZL,XL=XL)
