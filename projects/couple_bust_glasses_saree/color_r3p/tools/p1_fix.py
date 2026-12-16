"""p1_fix.py : r3o -> r3p.  (1) her sideburn: black to the end of the sculpted strands (seed = Tripo colour-mode part, then clay_snap + edge_cut).
(2) the ~1 mm rim of HIS jacket that the person split left on HER piece goes back to his piece: rim = prism under the rim faces,
bride = bride - prism, groom = groom + prism (manifold3d), labels by face id, new contact faces = cap."""
import sys, numpy as np, manifold3d as m3, trimesh, scipy.sparse as S
sys.path[:0]=["../../scripts/auto","../../scripts","../..","../../scripts/qa"]
import clay_snap as CS, edge_cut as EC
from scipy.sparse.csgraph import connected_components as cc
from scipy.spatial import cKDTree
def nor(V,F):
    n=np.cross(V[F[:,1]]-V[F[:,0]],V[F[:,2]]-V[F[:,0]]); a=np.linalg.norm(n,axis=1)/2; return n,a
def adj(F):
    e=np.sort(np.r_[F[:,[0,1]],F[:,[1,2]],F[:,[2,0]]],1); fi=np.tile(np.arange(len(F)),3); s=np.lexsort((e[:,1],e[:,0])); e=e[s];fi=fi[s]; m=(e[1:]==e[:-1]).all(1); return fi[:-1][m],fi[1:][m]
def islands(F,L,A,free,mn):
    a,b=adj(F); k=L[a]==L[b]; c=cc(S.coo_matrix((np.ones(k.sum()),(a[k],b[k])),shape=(len(F),)*2),directed=False)[1]; ar=np.bincount(c,A); bad=free&(ar[c]<mn)
    for _ in range(60):
        q=(bad[a]!=bad[b]); 
        if not q.any(): break
        i=np.where(bad[a],a,b)[q]; j=np.where(bad[a],b,a)[q]; L[i]=L[j]; bad[i]=False
    return L
T=np.load("color_tseg/work/colour.npz"); tc=T["v"][T["f"]].mean(1); tb=T["best"]
z=dict(np.load("color_r3o/parts/bride.npz")); V=z["v"].astype(float);F=z["f"].astype(np.int64);L=z["l"].astype(np.int64); gold=z["brush_gold"].astype(bool); cap=z["cap"].astype(bool); L[gold]=6; C=V[F].mean(1)
d,i=cKDTree(tc).query(C,workers=-1); tl=np.where(d<0.5,tb[i],-1); _,A=nor(V,F)
def ref(V,F,L,par,free,sg):
    for s,dr in sg:
        V,F,L,p=EC.cut_region(V,F,L,free[par],sigma=s,drift=dr,band=max(.8,2.6*s),crease_deg=181.0,valley_k0=0); par=par[p]
    return V,F,L,par
# 1 sideburn
sb=(C[:,0]>17)&(C[:,0]<32)&(C[:,2]>77)&(C[:,2]<94)&(C[:,1]<-14)&~cap&np.isin(L,(0,1)); m=sb&(L==0)&(tl==1); L1=L.copy(); L1[m]=1; L1=islands(F,L1,A,sb,1.0); print("sideburn skin->black mm2",A[(L1!=L)&(L1==1)].sum().round(2),"box",C[(L1!=L)].min(0).round(1),C[(L1!=L)].max(0).round(1))
touch=cKDTree(C[L1!=L]).query(C,distance_upper_bound=2.0)[0]<2.0; fs=sb&touch
# close the notch between the old hair edge and the strands: skin within 0.7 mm of black, whose surroundings are black again (closing)
def near(mask,q,r): return cKDTree(C[mask]).query(C[q],distance_upper_bound=r)[0]<r
zz=np.flatnonzero(fs); D=np.zeros(len(F),bool); D[zz]=near(sb&(L1==1)|((L1==1)&(cKDTree(C[zz]).query(C,distance_upper_bound=1.5)[0]<1.5)),zz,0.7); out=fs&~D; cl=np.zeros(len(F),bool); cl[zz]=D[zz]&~near(out,zz,0.7); w=cl&(L1==0); L1[w]=1; print("notch closed mm2",A[w].sum().round(2)); L1=islands(F,L1,A,sb,1.0)
# 2 rim labels
rz=(((C>[12,12,48])&(C<[27,30,67])).all(1))&~cap; r=rz&(tl==3)&(L1==5); r=rz&(L1==5)&(cKDTree(C[r]).query(C,distance_upper_bound=0.22)[0]<0.22); L1[r]=3; L1=islands(F,L1,A,rz,1.0); print("rim mm2",A[L1==3].sum().round(2))
fr=rz&np.isin(L1,(3,5)); L1=islands(F,L1,A,rz,1.0)
V2,F2,L2,par=ref(V,F,L1,np.arange(len(F)),fs|fr,((0.6,0.45),(0.3,0.2))); cap2=cap[par]
# 3 prism
rim=np.flatnonzero(L2==3); n,_=nor(V2,F2); vn=np.zeros_like(V2)
for k in range(3): np.add.at(vn,F2[:,k],n)
R=F2[rim]; u,inv=np.unique(R,return_inverse=True); Q=inv.reshape(-1,3); P=V2[u]; nn=vn[u]; nt=cKDTree(P); nb=nt.query(P,k=min(400,len(P)))[1]; nn=nn[nb].sum(1); nn/=np.linalg.norm(nn,axis=1)[:,None]
def prism(top,bot):
    k=len(P); he=np.r_[Q[:,[0,1]],Q[:,[1,2]],Q[:,[2,0]]]; h=set(map(tuple,he.tolist())); bd=np.array([e for e in he.tolist() if (e[1],e[0]) not in h]); 
    f=np.r_[Q,Q[:,::-1]+k,np.c_[bd[:,1],bd[:,0],bd[:,0]+k],np.c_[bd[:,1],bd[:,0]+k,bd[:,1]+k]]; return np.r_[P+top*nn,P-bot*nn],f
def M(v,f,off): return m3.Manifold(m3.Mesh(vert_properties=np.ascontiguousarray(v,np.float32),tri_verts=np.ascontiguousarray(f,np.uint32),face_id=np.arange(off,off+len(f),dtype=np.uint32)))
Xv,Xf=prism(0.3,1.35); Yv,Yf=prism(0.0,1.35)
g=dict(np.load("color_r3o/parts/groom.npz")); B=M(V2,F2,0); X=M(Xv,Xf,10**7); G=M(g["v"],g["f"],0); Y=M(Yv,Yf,10**7); print("status",B.status(),X.status(),G.status(),Y.status(),"volumes",B.volume(),X.volume(),G.volume())
B2=B-X; G2=G+Y
def back(R,v0,f0,arr,topn,toplab):
    o=R.to_mesh(); v=np.asarray(o.vert_properties)[:,:3].astype(float); f=np.asarray(o.tri_verts).astype(np.int64); id_=np.asarray(o.face_id).astype(np.int64); old=id_<10**7; c=v[f].mean(1); j=np.where(old,id_,0); j[~old]=cKDTree(v0[f0].mean(1)).query(c[~old])[1]; out={k:a[j].copy() for k,a in arr.items()}
    new=~old; top=new&(id_-10**7<topn); out["cap"][new&~top]=True
    if toplab is not None: out["cap"][top]=False; out["l"][new]=toplab
    e=np.r_[f[:,[0,1]],f[:,[1,2]],f[:,[2,0]]]; cp=cc(S.coo_matrix((np.ones(len(e)),(e[:,0],e[:,1])),shape=(len(v),)*2),directed=False)[1][f[:,0]]; b=np.bincount(cp); keep=cp==b.argmax(); print("bodies",(b>0).sum(),"dropped faces",(~keep).sum(),"new faces",new.sum(),"volume",R.volume())
    w=np.unique(f[keep]); rm=np.full(len(v),-1); rm[w]=np.arange(len(w)); out={k:a[keep] for k,a in out.items()}; out["v"]=v[w]; out["f"]=rm[f[keep]].astype(np.int32); return out
Lb=L2.copy(); Lb[Lb==3]=5
b=back(B2,V2,F2,{"l":Lb,"cap":cap2.copy()},0,None); b["brush_gold"]=b["l"]==6; b["l"]=np.where(b["brush_gold"],4,b["l"]).astype(z["l"].dtype)
gg=back(G2,g["v"],g["f"],{k:g[k] for k in g if k not in("v","f")},len(Yf) if False else len(Q),3)
for nm,o in(("bride",b),("groom",gg)):
    t=trimesh.Trimesh(o["v"],o["f"],process=False); print(nm,len(o["f"]),"watertight",t.is_watertight,"bodies",t.body_count); np.savez(f"color_r3p/parts/{nm}.npz",**o)
