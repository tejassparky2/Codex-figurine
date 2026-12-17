"""Glue faces that cannot fold: after `fig.py parts`, the membrane between two parts may cross itself where the solid has a pocket
(armpit, hair over an arm).  Here it is moved onto the 0.5 level of a harmonic field: 0 on A's outer surface, 1 on B's, solved inside
the whole solid (voxels).  Level sets never cross each other, the seam line stays where it is, both parts keep identical glue faces.
usage: joint_smooth.py WHOLE.npz(v,f) A.npz B.npz OUT_A.npz OUT_B.npz [--h 0.25] [--it 400]     (A, B from pipeline.parts: v, f, l, cap)
Measured 2026-12-17 (family of 4, mom | girl hugging): overlap 15.1 mm3 of folded membrane -> see projects/family_four_heart/README.md"""
import sys, argparse, numpy as np
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from scipy.spatial import cKDTree
from scipy.sparse import coo_matrix, diags
from scipy.sparse.linalg import cg
from scipy.ndimage import map_coordinates, distance_transform_edt
from joint_minwall import column_crossings
ap=argparse.ArgumentParser(); ap.add_argument("p",nargs=5); ap.add_argument("--h",type=float,default=.25); ap.add_argument("--it",type=int,default=400); a=ap.parse_args(); h=a.h
w=np.load(a.p[0]); V,F=w["v"].astype(float),w["f"].astype(np.int64); Z=[{k:v for k,v in np.load(q).items()} for q in a.p[1:3]]
fl=V[:,2].min(); CV=[]
for z in Z: f=z["f"].astype(np.int64); z["c"]=z["cap"].astype(bool)&(z["v"][f][:,:,2].max(1)>fl+.05); CV.append(np.unique(f[z["c"]]))
d,j=cKDTree(Z[1]["v"][CV[1]]).query(Z[0]["v"][CV[0]]); sh=d<1e-6; ia,ib=CV[0][sh],CV[1][j[sh]]                       # glue vertices both parts share
fa=Z[0]["f"].astype(np.int64)[Z[0]["c"]]; mk=np.zeros(len(Z[0]["v"]),bool); mk[ia]=True; fa=fa[mk[fa].all(1)]
oth=Z[0]["f"].astype(np.int64)[~Z[0]["c"]]; rim=np.isin(ia,np.unique(oth)); X=Z[0]["v"][ia].astype(float).copy(); pos=-np.ones(len(Z[0]["v"]),np.int64); pos[ia]=np.arange(len(ia)); T=pos[fa]
print("shared glue vertices",len(ia),"rim",rim.sum(),"faces",len(T))
lo,hi=X.min(0)-4,X.max(0)+4; ax=[np.arange(lo[i],hi[i],h) for i in range(3)]; n=[len(q) for q in ax]; print("grid",n)
i,k,y,s=column_crossings(V,F,ax[0],ax[2])[:4]; D=np.zeros((n[0],n[1]+1,n[2])); np.add.at(D,(i,np.clip(np.ceil((y-ax[1][0])/h).astype(int),0,n[1]),k),s); S=np.cumsum(D,1)[:,:-1]>.5
B=np.zeros(n); C=np.zeros(n)
for q,z in enumerate(Z):                                                        # boundary values: the outer skin just inside, 0 = A, 1 = B
    f=z["f"].astype(np.int64)[~z["cap"].astype(bool)]; t=z["v"][f].astype(float); m=((t.max(1)>lo)&(t.min(1)<hi)).all(1); t=t[m]; nn=np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]); nn/=np.maximum(np.linalg.norm(nn,axis=1,keepdims=True),1e-12)
    for b in ((1/3,1/3,1/3),(.7,.15,.15),(.15,.7,.15),(.15,.15,.7)):
        g=np.round((np.einsum("k,nkj->nj",b,t)-nn*h*.6-lo)/h).astype(int); o=((g>=0)&(g<n)).all(1); g=g[o]; np.add.at(B,tuple(g.T),q); np.add.at(C,tuple(g.T),1)
dr=(C>0)&S; fr=S&~dr; id_=-np.ones(n,np.int64); id_[fr]=np.arange(fr.sum()); val=np.where(dr,B/np.maximum(C,1),0); N=fr.sum(); print("inside",S.sum(),"free",N,"skin",dr.sum())
I,J,rhs,dg=[],[],np.zeros(N),np.zeros(N)
for x in range(3):
    for sg in (1,-1):
        sl=[slice(None)]*3; sl2=[slice(None)]*3; sl[x]=slice(0,-1) if sg>0 else slice(1,None); sl2[x]=slice(1,None) if sg>0 else slice(0,-1); sl,sl2=tuple(sl),tuple(sl2); p,q=id_[sl],id_[sl2]; m=p>=0
        e=m&(q>=0); I.append(p[e]); J.append(q[e]); np.add.at(dg,p[e],1); e=m&dr[sl2]; np.add.at(rhs,p[e],val[sl2][e]); np.add.at(dg,p[e],1)
I,J=np.concatenate(I),np.concatenate(J); dg=np.maximum(dg,1e-9); M=diags(dg)-coo_matrix((np.ones(len(I)),(I,J)),shape=(N,N)).tocsr(); u,info=cg(M+diags(np.full(N,1e-9)),rhs,x0=np.full(N,.5),rtol=1e-6,maxiter=4000,M=diags(1/dg)); print("solved",info)
P=val.copy(); P[fr]=u; ix=distance_transform_edt(~S,return_distances=False,return_indices=True); P=P[tuple(ix)]; G=np.stack(np.gradient(P,h),0)
sm=lambda A,X: map_coordinates(A,((X-lo)/h).T,order=1,mode="nearest")
e=np.unique(np.sort(np.r_[T[:,[0,1]],T[:,[1,2]],T[:,[2,0]]],1),axis=0); W=coo_matrix((np.ones(2*len(e)),(np.r_[e[:,0],e[:,1]],np.r_[e[:,1],e[:,0]])),shape=(len(X),)*2).tocsr(); dg=np.maximum(np.asarray(W.sum(1)).ravel(),1); mv=~rim
print("start: |field-.5| p50 %.3f p95 %.3f"%tuple(np.percentile(np.abs(sm(P,X[mv])-.5),(50,95))))
for it in range(a.it):
    g=np.stack([sm(G[q],X) for q in range(3)],1); g2=(g**2).sum(1); st=-((sm(P,X)-.5)/np.maximum(g2,1e-4))[:,None]*g; ln=np.linalg.norm(st,axis=1,keepdims=True); st*=np.minimum(1,.3/np.maximum(ln,1e-9))
    q=W@X/dg[:,None]-X; u_=g/np.sqrt(np.maximum(g2,1e-9))[:,None]; q-=.9*(q*u_).sum(1,keepdims=True)*u_; X[mv]+=(.5*q+(.6*st if it<a.it-5 else st))[mv]
print("end:   |field-.5| p50 %.3f p95 %.3f"%tuple(np.percentile(np.abs(sm(P,X[mv])-.5),(50,95)))); out=sm(S.astype(float),X[mv])<.5; print("glue points outside the solid",out.sum(),"of",mv.sum())
Z[0]["v"]=Z[0]["v"].astype(float); Z[1]["v"]=Z[1]["v"].astype(float); Z[0]["v"][ia]=X; Z[1]["v"][ib]=X
for z,o in zip(Z,a.p[3:]): z.pop("c"); np.savez(o,**z)
