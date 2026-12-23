import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
# step 2: joint centres of the Acu361 body, estimated from its bone layer
import trimesh, numpy as np, json
from paths import REPO
sc=trimesh.load(REPO+'data/body/bone.glb')
def geo(n):
    for node in sc.graph.nodes_geometry:
        T,gn=sc.graph[node]
        if gn==n: return trimesh.transform_points(sc.geometry[n].vertices,T)
def ends(n,frac=0.04):
    X=geo(n); c=X.mean(0); _,_,vt=np.linalg.svd(X-c,full_matrices=False); a=vt[0]
    if a[1]<0: a=-a
    t=(X-c)@a; L=t.max()-t.min()
    return X[t>t.max()-frac*L].mean(0), X[t<t.min()+frac*L].mean(0)
J={}
for s in 'lr':
    J['shoulder.'+s],J['elbow.'+s]=ends(f'Humerus.{s}')
    _,wr=ends(f'Radius.{s}'); _,wu=ends(f'Ulna.{s}'); J['wrist.'+s]=(wr+wu)/2
    _,J['hand.'+s]=ends(f'Third metacarpal bone.{s}',0.1)
    J['hip.'+s],J['knee.'+s]=ends(f'Femur.{s}',0.03)
    _,J['ankle.'+s]=ends(f'Tibia.{s}')
    J['toe.'+s]=geo(f'Talus.{s}').mean(0)
json.dump({k:v.tolist() for k,v in J.items()},open('zj.json','w'))
