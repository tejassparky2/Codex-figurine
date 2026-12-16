"""arm2.py arm_flat.npz OUT : full namam on the right upper arm = white U (two legs + base) + orange srichurnam line in the middle, same parts as the chest; drawn in the flat map (mm), cut along the edges, raised."""
import sys, numpy as np, trimesh
sys.path[:0]=["../../../..","../../../../scripts"]
from pipeline import conforming_cut as CC
from scipy.spatial import cKDTree
z=np.load(sys.argv[1]); V,F,L,cap=z["v"],z["f"],z["l"].astype(int),z["cap"].astype(bool); pv,T,UV=z["pv"],z["T"],z["uv"]; P=V[pv]; tm=trimesh.Trimesh(P,T,process=False)
P0=np.array((0.5,0.0)); AX=np.array((4.8,20.4)); AX/=np.linalg.norm(AX); BK=np.array((-AX[1],AX[0]))          # front edge of the old band: start, direction up the arm, direction to the back of the arm
LEG,GAP,ORG,TOP,BASE,UP=3.1,0.95,2.2,20.9,2.7,0.28; WD=2*LEG+2*GAP+ORG
def uv(X):
    ok=cKDTree(P).query(X)[0]<0.8; o=np.full((len(X),2),np.nan); i=np.flatnonzero(ok); q,_,t=trimesh.proximity.closest_point(tm,X[i]); b=trimesh.triangles.points_to_barycentric(P[T[t]],q); o[i]=(UV[T[t]]*b[...,None]).sum(1); return o
def box(p,x0,x1,y0,y1,r):                                                       # rounded box, + inside
    h=np.array(((x1-x0)/2,(y1-y0)/2)); q=np.abs(p-np.array(((x0+x1)/2,(y0+y1)/2)))-h+r; return -(np.linalg.norm(np.maximum(q,0),axis=1)+np.minimum(q.max(1),0)-r)
def fields(X):
    w=uv(X)-P0; p=np.c_[w@BK,w@AX]; x,y=p[:,0],p[:,1]; R=WD/2; rr=np.hypot(x-R,y-R); legs=np.maximum(box(p,0,LEG,TOP-12,TOP,0.7),box(p,WD-LEG,WD,TOP-12,TOP,0.7))      # round U (owner: "make that box u shape")
    u=np.where(y<R,np.minimum(R-rr,rr-(R-LEG)),np.minimum(R-np.abs(x-R),np.abs(x-R)-(R-LEG))); white=np.where(y>TOP-5,legs,u); org=box(p,LEG+GAP,LEG+GAP+ORG,LEG+GAP,TOP-0.5,0.45); o2=box(p,LEG+GAP,LEG+GAP+ORG,LEG+GAP,TOP+9,ORG/2-0.01); org=np.where(y<LEG+GAP+5,o2,org)
    return np.nan_to_num(white,nan=-9),np.nan_to_num(org,nan=-9)
def cut(V,F,L,cap,k,lv):
    nearv=np.zeros(len(V),bool); c=cKDTree(P).query(V)[0]<0.5; i=np.flatnonzero(c); s=np.full(len(V),np.nan); s[i]=fields(V[i])[k]-lv; s[np.abs(s)>0.6]=np.nan; V,F,(L,cap),n=CC.split(V,F,s,[L,cap]); return V,F,L,cap,n
for k in (0,1):
    for lv in (0.0,0.1,0.22): V,F,L,cap,n=cut(V,F,L,cap,k,lv); print("cut",k,lv,n)
c=V[F].mean(1); i=np.flatnonzero((cKDTree(P).query(c)[0]<0.5)&(L==0)&~cap); fn=np.cross(V[F[i][:,1]]-V[F[i][:,0]],V[F[i][:,2]]-V[F[i][:,0]]); fn/=np.maximum(np.linalg.norm(fn,axis=1),1e-12)[:,None]; tn=tm.face_normals[trimesh.proximity.closest_point(tm,c[i])[2]]; i=i[(fn*tn).sum(1)>0.5]
w,g=fields(c[i]); L=L.copy(); L[i[w>0]]=3; L[i[g>0]]=1; new=np.zeros(len(F),bool); new[i[(w>0)|(g>0)]]=True
vn=np.array(trimesh.Trimesh(V,F,process=False).vertex_normals); vi=np.unique(F[new]); w,g=fields(V[vi]); t=np.clip(np.maximum(w,g)/0.22,0,1); D=np.zeros(len(V)); D[vi]=UP*t*t*(3-2*t); V=V+D[:,None]*vn
a=np.linalg.norm(np.cross(V[F[:,1]]-V[F[:,0]],V[F[:,2]]-V[F[:,0]]),axis=1)/2
np.savez(sys.argv[2],v=V,f=F,l=L,cap=cap); t=trimesh.Trimesh(V,F,process=False); print(sys.argv[2],"white",a[new&(L==3)].sum().round(1),"orange",a[new&(L==1)].sum().round(1),"mm2; watertight",t.is_watertight,"bodies",t.body_count,"z",V[F[new]][...,2].min().round(1),V[F[new]][...,2].max().round(1))
