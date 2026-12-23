import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from paths import REPO, MH, OUT
# step 6: carry points, meridian samples and ruler ends from the Acu361 skin to the posed MakeHuman female.
# Each Acu361 surface point is matched to the MakeHuman male fitted onto the Acu361 skin (same body segment only);
# the triangle and barycentric weights found there are applied to the MakeHuman female (same mesh, same triangles).
import numpy as np, trimesh, json, copy, csv, shutil, struct
from scipy.spatial import cKDTree
R=REPO
p=np.load('posed.npz'); PW=p['PW'].copy(); PM=p['PM']; PW[:,1]-=PW[:,1].min(); Q=p['F']; X=np.load('fitM.npy')   # feet on the floor
T=np.vstack([Q[:,[0,1,2]],Q[:,[0,2,3]]])
lab=np.load('labels.npz'); ZL=lab['ZL']; XL=lab['XL']; Z=np.load('z.npz')['V']; zt=cKDTree(Z)
TL=np.array([np.bincount(XL[t],minlength=5).argmax() for t in T])
# outer skin only: MakeHuman's surface continues into the mouth and eye sockets. From a cavity face, a ray along its
# normal hits the BACK of another surface (the inside of the lips or lids); from real skin it escapes or hits a front face.
_fm=trimesh.Trimesh(PW,T,process=False); _c=_fm.triangles_center; _n=_fm.face_normals
OUTER=np.ones(len(T),bool); head=np.where(_c[:,1]>PW[:,1].max()-330)[0]
for blk in np.array_split(head,max(1,len(head)//1500)):
    loc,ri,ti=_fm.ray.intersects_location(_c[blk]+_n[blk]*0.3,_n[blk],multiple_hits=False)
    back=(np.einsum('ij,ij->i',_n[ti],_n[blk][ri])>0.2)&(np.linalg.norm(loc-_c[blk][ri],axis=1)<150)
    OUTER[blk[ri[back]]]=False
print('interior head faces excluded', (~OUTER).sum())
subs={k:(np.where((TL==k)&OUTER)[0],trimesh.Trimesh(X,T[(TL==k)&OUTER],process=False)) for k in range(5)}
fem=trimesh.Trimesh(PW,T,process=False)
fem_out=trimesh.Trimesh(PW,T[OUTER],process=False)
XC=None
def carry(P):
    # match on the fitted male, but only to triangles that were also close BEFORE fitting (posed male within 45 mm):
    # this keeps points off the mouth and eye-socket walls that the fit dragged up against the lips and lids
    global XC
    P=np.atleast_2d(np.asarray(P,float)); out=np.zeros_like(P); L=ZL[zt.query(P)[1]]
    if XC is None: XC=(cKDTree(X[T].mean(1)), PM[T].mean(1))
    tree,pmc=XC
    for j,(q,l) in enumerate(zip(P,L)):
        cand=tree.query_ball_point(q,25)
        cand=[t for t in cand if TL[t]==l and np.linalg.norm(pmc[t]-q)<45]
        if not cand: cand=[t for t in tree.query(q,k=12)[1] if TL[t]==l] or list(tree.query(q,k=1)[1:2])
        tri=X[T[cand]]; m=trimesh.Trimesh(tri.reshape(-1,3),np.arange(len(cand)*3).reshape(-1,3),process=False)
        c,_,t=trimesh.proximity.closest_point(m,[q]); b=trimesh.triangles.points_to_barycentric(m.triangles[t],c)
        out[j]=b[0]@PW[T[cand[t[0]]]]
    c,_,_=trimesh.proximity.closest_point(fem,out); return c   # exactly on the female skin
r2=lambda a:[round(float(x),2) for x in a]
COPY=("MakeHuman base mesh and targets (CC0, makehumancommunity/makehuman), posed to the Acu361 stance. "
      "Acu361 point data carried onto it: CC BY-SA 4.0. Display model: points carried over automatically, not verified by practitioners.")
def save(mesh,name,path):
    sc=trimesh.Scene(); sc.add_geometry(mesh,node_name=name,geom_name=name)
    b=trimesh.exchange.gltf.export_glb(sc,include_normals=True); jl=struct.unpack('<I',b[12:16])[0]; j=json.loads(b[20:20+jl]); j['asset']['copyright']=COPY
    js=json.dumps(j).encode(); js+=b' '*((4-len(js)%4)%4); rest=b[20+jl:]
    open(path,'wb').write(struct.pack('<III',0x46546C67,2,20+len(js)+len(rest))+struct.pack('<II',len(js),0x4E4F534A)+js+rest)
os.makedirs(OUT+'data/body',exist_ok=True)
save(fem,'Skin',OUT+'data/body/skin.glb')
# garment: shorts where the Acu361 garment covers the fitted male, plus a chest band; shells offset from the female skin
P0={q['id']:q['pos'] for q in json.load(open(R+'data/points.json'))['points']}
yp=lambda c: carry([P0[c]])[0][1]
yn, yc, yw = yp('ST17_L'), yp('CV1_M'), yp('CV6_M')     # nipple, perineum, 1.5 cun below the navel
cy=PW[T].mean(1)[:,1]; tl=np.array([np.bincount(XL[t],minlength=5).argmax() for t in T])
shorts_f=(cy>yc-150)&(cy<yw)&(tl!=1)&(tl!=2)          # straight hems: mid-thigh to below the navel, not the arms/hands
band_f=(cy>yn-70)&(cy<yn+50)&(tl==0)
Fsel=T[shorts_f|band_f]
def shell(F_):
    sub=trimesh.Trimesh(PW,F_,process=False); sub.remove_unreferenced_vertices(); N=sub.vertex_normals; nv=len(sub.vertices)
    e=trimesh.grouping.group_rows(np.sort(sub.edges,1),require_count=1); rim=sub.edges[e]
    V=np.vstack([sub.vertices+N*4.0,sub.vertices+N*1.5])
    Fs=[sub.faces,sub.faces[:,::-1]+nv,np.c_[rim[:,0],rim[:,1],rim[:,1]+nv],np.c_[rim[:,0],rim[:,1]+nv,rim[:,0]+nv]]
    return trimesh.Trimesh(V,np.vstack(Fs),process=False)
gar=shell(Fsel); save(gar,'Garment',OUT+'garment.glb')
# points
P=json.load(open(R+'data/points.json')); new=carry([q['pos'] for q in P['points']]); P2=copy.deepcopy(P)
for q,v in zip(P2['points'],new): q['pos']=r2(v)
P2['description']=('FEMALE DISPLAY VARIANT, NOT VERIFIED. Point positions carried automatically from the Acu361 male body onto the '
  'MakeHuman female (CC0). Not reviewed by practitioners. nearest_bone and bone_distance_mm refer to the male skeleton. ')+P['description']
P2['variant']={'body':'female','verified':False,'method':'see variants/female/README.md'}
json.dump(P2,open(OUT+'data/points.json','w'),ensure_ascii=False,indent=1)
rows=list(csv.reader(open(R+'data/points.csv',encoding='utf-8'))); h=rows[0]; ix=h.index('x_mm'); byid={q['id']:q['pos'] for q in P2['points']}
for r in rows[1:]: r[ix:ix+3]=[f'{v:.2f}' for v in byid[r[0]]]
csv.writer(open(OUT+'data/points.csv','w',encoding='utf-8',newline='')).writerows(rows)
# meridians
M=json.load(open(R+'data/meridians.json')); allp=[q for mer in M['meridians'].values() for segs in mer['lines'].values() for s in segs for q in s['points']]
nm=carry(allp); k=0
for mer in M['meridians'].values():
    for segs in mer['lines'].values():
        for s in segs: n=len(s['points']); s['points']=[r2(q) for q in nm[k:k+n]]; k+=n
json.dump(M,open(OUT+'data/meridians.json','w'),ensure_ascii=False)
# rulers
Ru=json.load(open(R+'data/rulers.json'))
for lm in Ru['landmarks'].values(): lm['pos']=r2(carry([lm['pos']])[0])
for r in Ru['rulers']:
    for i_ in r['instances']:
        a=carry([i_['a']])[0]; b=carry([i_['b']])[0]; i_['a']=r2(a); i_['b']=r2(b); i_['length_mm']=round(float(np.linalg.norm(a-b)),1)
json.dump(Ru,open(OUT+'data/rulers.json','w'),ensure_ascii=False,indent=1)
shutil.copy(R+'data/manifest.json',OUT+'data/manifest.json')
print('female height %.0f mm; garment faces %d'%(PW[:,1].max()-PW[:,1].min(),len(gar.faces)))
