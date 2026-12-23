import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
# step 1: MakeHuman male and female (race-averaged young adults, CC0 assets)
import numpy as np
from paths import MH, W
D=MH+'/makehuman/data/'
V=[];BF=[];g=None
for l in open(D+'3dobjs/base.obj'):
    if l.startswith('v '): V.append([float(x) for x in l.split()[1:4]])
    elif l.startswith('g '): g=l.split()[1]
    elif l.startswith('f ') and g=='body': BF.append([int(x.split('/')[0])-1 for x in l.split()[1:]])
V=np.array(V); F=np.array([f for f in BF if len(f)==4])
def tgt(n):
    d=np.zeros_like(V)
    for l in open(D+'targets/macrodetails/'+n):
        if l[0]=='#' or not l.strip(): continue
        p=l.split(); d[int(p[0])]=[float(x) for x in p[1:4]]
    return d
M=V+sum(tgt(f'{r}-male-young.target') for r in ['african','asian','caucasian'])/3
Wm=V+sum(tgt(f'{r}-female-young.target') for r in ['african','asian','caucasian'])/3
np.savez(W+'mh.npz',M=M,W=Wm,F=F)
import trimesh
from paths import REPO
s=trimesh.load(REPO+'data/body/skin.glb',force='mesh'); np.savez(W+'z.npz',V=s.vertices,F=s.faces)
