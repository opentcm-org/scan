import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from paths import REPO, MH, OUT
import numpy as np, scipy.sparse as sp
from scipy.spatial import cKDTree
p=np.load('posed.npz'); PM=p['PM']; PW=p['PW']; Q=p['F']
Z=np.load('z.npz')['V']; ZF=np.load('z.npz')['F']
T=np.vstack([Q[:,[0,1,2]],Q[:,[0,2,3]]]); n=len(PM)
e=np.vstack([T[:,[0,1]],T[:,[1,2]],T[:,[2,0]]]); e=np.vstack([e,e[:,::-1]])
A=sp.coo_matrix((np.ones(len(e)),(e[:,0],e[:,1])),shape=(n,n)).tocsr(); A.data[:]=1
deg=np.asarray(A.sum(1)).ravel(); L=sp.diags(1/deg)@A  # averaging operator
def vnormals(V,F):
    N=np.zeros_like(V); fn=np.cross(V[F[:,1]]-V[F[:,0]],V[F[:,2]]-V[F[:,0]])
    for k in range(3): np.add.at(N,F[:,k],fn)
    return N/ (np.linalg.norm(N,axis=1,keepdims=True)+1e-12)
ZN=vnormals(Z,ZF)
lab=np.load('labels.npz'); ZL=lab['ZL']; XL=lab['XL']
def segquery(Src,SL,Dst,DL):
    d=np.full(len(Src),np.inf); j=np.zeros(len(Src),int)
    for k in range(5):
        a=np.where(SL==k)[0]; b=np.where(DL==k)[0]
        dd,jj=cKDTree(Dst[b]).query(Src[a]); d[a]=dd; j[a]=b[jj]
    return d,j
X=PM.copy()
for it,(sm,k) in enumerate([(40,1)]*8+[(20,1)]*8+[(10,1)]*8+[(4,1)]*8+[(2,1)]*6):
    XN=vnormals(X,T)
    d,j=segquery(X,XL,Z,ZL)
    # point-to-plane target, reject normal-flipped matches
    ok=(np.einsum('ij,ij->i',XN,ZN[j])>0.3)
    tgt=X+ (np.einsum('ij,ij->i',Z[j]-X,ZN[j]))[:,None]*ZN[j]
    D=np.where(ok[:,None],tgt-X,0.0); w=ok.astype(float)
    # reverse pull: Z points pull nearest X
    d2,i2=segquery(Z,ZL,X,XL)
    Dr=np.zeros_like(X); wr=np.zeros(n); np.add.at(Dr,i2,Z-X[i2]); np.add.at(wr,i2,1)
    D=D+Dr; w=w+wr; D=np.where(w[:,None]>0,D/np.maximum(w,1)[:,None],0)
    for _ in range(sm): D=L@D
    X=X+D*0.8
    if it%8==7: 
        d,_=segquery(X,XL,Z,ZL); d2,_=segquery(Z,ZL,X,XL); print(it,'X->Z med %.1f p95 %.1f | Z->X med %.1f p95 %.1f'%(np.median(d),np.percentile(d,95),np.median(d2),np.percentile(d2,95)))
np.save('fitM.npy',X)
