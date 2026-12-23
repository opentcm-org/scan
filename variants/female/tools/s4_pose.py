import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from paths import REPO, MH, OUT
import numpy as np, json
from scipy.spatial import cKDTree
S=json.load(open(MH+'/makehuman/data/rigs/default.mhskel'))
WT=json.load(open(MH+'/makehuman/data/rigs/default_weights.mhw'))['weights']
ZJ={k:np.array(v) for k,v in json.load(open('zj.json')).items()}
m=np.load('mh.npz'); NB=13380; F=m['F']
def joints(X):
    j=lambda n: X[S['joints'][n]].mean(0)
    J={}
    for s,S_ in [('l','L'),('r','R')]:
        b=lambda n,e='head': j(S['bones'][f'{n}.{S_}'][e])
        J['shoulder.'+s]=b('upperarm01'); J['elbow.'+s]=b('lowerarm01'); J['wrist.'+s]=b('wrist')
        J['hand.'+s]=j(S['bones'][f'finger3-1.{S_}']['head'])
        J['hip.'+s]=b('upperleg01'); J['knee.'+s]=b('lowerleg01'); J['ankle.'+s]=b('foot'); J['toe.'+s]=b('foot','tail')
    return J
def rot(a,b):
    a=a/np.linalg.norm(a); b=b/np.linalg.norm(b); v=np.cross(a,b); c=a@b
    if np.linalg.norm(v)<1e-9: return np.eye(3)
    K=np.array([[0,-v[2],v[1]],[v[2],0,-v[0]],[-v[1],v[0],0]]); return np.eye(3)+K+K@K/(1+c)
def groups(S_):
    g={}
    for b in S['bones']:
        if not b.endswith('.'+S_): continue
        n=b[:-2]
        if n.startswith('upperarm'): g[b]='A1'
        elif n.startswith('lowerarm'): g[b]='A2'
        elif n.startswith(('wrist','finger','metacarpal')): g[b]='A3'
        elif n.startswith('upperleg'): g[b]='L1'
        elif n.startswith('lowerleg'): g[b]='L2'
        elif n.startswith(('foot','toe')): g[b]='L3'
    return g
def pose(X, G=None):
    X=X*100.0  # dm -> mm
    J=joints(X)
    if G is None:
        src=np.array([J[k] for k in ['shoulder.l','shoulder.r','hip.l','hip.r']]); dst=np.array([ZJ[k] for k in ['shoulder.l','shoulder.r','hip.l','hip.r']])
        sc=(np.linalg.norm(dst-dst.mean(0),axis=1).sum()/np.linalg.norm(src-src.mean(0),axis=1).sum())
        sc=1.0  # keep true size difference; male MH ~ Acu361 height
        t=dst.mean(0)-src.mean(0)*sc; G=(sc,t)
    sc,t=G; X=X*sc+t; J={k:v*sc+t for k,v in J.items()}
    T={}  # group -> (R, pivot_old, pivot_new)
    for s,S_ in [('l','L'),('r','R')]:
        # arm
        R1=rot(J['elbow.'+s]-J['shoulder.'+s], ZJ['elbow.'+s]-ZJ['shoulder.'+s])
        e1=J['shoulder.'+s]+R1@(J['elbow.'+s]-J['shoulder.'+s]); w1=J['shoulder.'+s]+R1@(J['wrist.'+s]-J['shoulder.'+s]); h1=J['shoulder.'+s]+R1@(J['hand.'+s]-J['shoulder.'+s])
        R2=rot(w1-e1, ZJ['wrist.'+s]-ZJ['elbow.'+s]); w2=e1+R2@(w1-e1); h2=e1+R2@(h1-e1)
        R3=rot(h2-w2, ZJ['hand.'+s]-ZJ['wrist.'+s])
        A1=lambda P,s=s,R1=R1: J['shoulder.'+s]+(P-J['shoulder.'+s])@R1.T
        A2=lambda P,A1=A1,R2=R2,e1=e1: e1+(A1(P)-e1)@R2.T
        A3=lambda P,A2=A2,R3=R3,w2=w2: w2+(A2(P)-w2)@R3.T
        # leg
        Q1=rot(J['knee.'+s]-J['hip.'+s], ZJ['knee.'+s]-ZJ['hip.'+s])
        k1=J['hip.'+s]+Q1@(J['knee.'+s]-J['hip.'+s]); a1=J['hip.'+s]+Q1@(J['ankle.'+s]-J['hip.'+s])
        Q2=rot(a1-k1, ZJ['ankle.'+s]-ZJ['knee.'+s])
        L1=lambda P,s=s,Q1=Q1: J['hip.'+s]+(P-J['hip.'+s])@Q1.T
        L2=lambda P,L1=L1,Q2=Q2,k1=k1: k1+(L1(P)-k1)@Q2.T
        for b,gr in groups(S_).items(): T[b]={'A1':A1,'A2':A2,'A3':A3,'L1':L1,'L2':L2,'L3':L2}[gr]
    out=np.zeros_like(X); wsum=np.zeros(len(X))
    for b,vw in WT.items():
        a=np.array(vw); idx=a[:,0].astype(int); w=a[:,1]
        P=T[b](X[idx]) if b in T else X[idx]
        np.add.at(out,idx,P*w[:,None]); np.add.at(wsum,idx,w)
    nz=wsum>0; out[nz]/=wsum[nz,None]; out[~nz]=X[~nz]
    return out[:NB], G
PM,G=pose(m['M']); PW,_=pose(m['W'],G)
np.savez('posed.npz',PM=PM,PW=PW,F=F)
z=np.load('z.npz'); Z=z['V']
d,_=cKDTree(PM).query(Z); print('Z->posedM dist mm: median %.1f p90 %.1f max %.1f'%(np.median(d),np.percentile(d,90),d.max()))
print('heights', PM[:,1].min(),PM[:,1].max(), PW[:,1].min(), PW[:,1].max())
