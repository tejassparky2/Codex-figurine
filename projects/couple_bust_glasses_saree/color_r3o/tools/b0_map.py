"""b0_map.py: unroll the bangle stack: axis from the ring planes, then radius / colour / front-visibility maps over (angle, position on the arm)."""
import numpy as np, trimesh, sys
from PIL import Image
z=np.load("color_r3n/parts/bride.npz"); v,f,l=z["v"].astype(float),z["f"].astype(np.int64),z["l"].astype(int).copy(); l[z["brush_gold"].astype(bool)]=6; c=v[f].mean(1)
g=(l==6)&(c[:,2]<33)&(c[:,0]<0)&(c[:,1]<-9); P=c[g]
# axis: direction minimising spread of t inside thin rings -> use ring 2 piece / fit plane to each connected gold arc
from scipy.sparse.csgraph import connected_components as cc; import scipy.sparse as S
from scipy.spatial import cKDTree
i=np.flatnonzero(g); T=cKDTree(P); pr=T.query_pairs(0.35,output_type="ndarray"); q=cc(S.coo_matrix((np.ones(len(pr)),(pr[:,0],pr[:,1])),shape=(len(P),)*2),directed=False)[1]
N=[]
for u in np.unique(q):
    w=P[q==u]
    if len(w)<1500: continue
    m=w.mean(0); n=np.linalg.svd(w-m,full_matrices=False)[2][2]; n*=np.sign(n@np.array((1,0,-1.0))); N.append(n); print("arc",len(w),m.round(1),n.round(3),"spread",np.ptp((w-m)@n).round(2))
ax=np.mean(N,0); ax/=np.linalg.norm(ax); print("axis",ax.round(3))
E1=np.cross(ax,(0,1.,0)); E1/=np.linalg.norm(E1); E2=np.cross(ax,E1); X=np.c_[P@E1,P@E2]; A=np.c_[2*X,np.ones(len(X))]; s=np.linalg.lstsq(A,(X**2).sum(1),rcond=None)[0]; r=np.sqrt(s[2]+s[0]**2+s[1]**2); O=s[0]*E1+s[1]*E2+ax*(P@ax).mean(); print("centre",O.round(2),"radius",r.round(2))
np.savez("color_r3o/work/cyl.npz",O=O,ax=ax,E1=E1,E2=E2,r=r)
t=np.arange(-9,9,0.05); th=np.radians(np.arange(0,360,0.5)); D=np.cos(th)[:,None]*E1+np.sin(th)[:,None]*E2; near=np.linalg.norm(c-O,axis=1)<25; import itertools
m=trimesh.Trimesh(v,f[near],process=False); idx=np.flatnonzero(near)
try: import embreex; print("embree")
except Exception as e: print("no embree",e)
org=(O+t[:,None,None]*ax).repeat(len(th),1).reshape(-1,3); d=np.tile(D,(len(t),1)); loc,ray,tri=m.ray.intersects_location(org,d,multiple_hits=True); rr=np.linalg.norm(loc-org[ray],axis=1); nrm=m.face_normals[tri]; out=(nrm*d[ray]).sum(1)>0
ok=out&(rr>3); o=np.lexsort((rr[ok],ray[ok])); ra,R,tr=ray[ok][o],rr[ok][o],tri[ok][o]; u,fi=np.unique(ra,return_index=True); H=np.full(len(org),np.nan); Lb=np.full(len(org),-1); Fd=np.full(len(org),-1); H[u]=R[fi]; Fd[u]=idx[tr[fi]]; Lb[u]=l[Fd[u]]
H=H.reshape(len(t),len(th)); Lb=Lb.reshape(H.shape); np.savez("color_r3o/work/map.npz",H=H,Lb=Lb,Fd=Fd.reshape(H.shape),t=t,th=th); print(H.shape,np.isfinite(H).mean(),np.nanpercentile(H,(2,50,98)).round(2))
pal=np.array([[230,186,168],[20,20,20],[244,244,242],[141,73,49],[133,76,131],[214,120,66],[239,193,58],[187,29,17],[255,255,255]],np.uint8); h=np.nan_to_num(H,nan=0); k=np.clip((h-np.nanpercentile(H,2))/(np.nanpercentile(H,90)-np.nanpercentile(H,2)),0,1); gy=np.gradient(h,axis=0)*14; sh=np.clip(0.5+gy,0,1)
Image.fromarray(np.vstack([np.repeat((k*255).astype(np.uint8)[...,None],3,2),np.repeat((sh*255).astype(np.uint8)[...,None],3,2),pal[Lb]])).resize((1440,1620*720//720),0).save("color_r3o/work/map.png")
