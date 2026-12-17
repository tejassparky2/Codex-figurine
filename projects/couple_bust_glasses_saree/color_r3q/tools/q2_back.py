"""q2_back.py IN OUT : her back arm: saw-tooth sleeve hem -> plane fitted to the hem; ragged saree edge below the elbow crease (no clay line there) -> one smooth curve; purple crumb between waist and arm -> skin."""
import sys; sys.path[:0]=["scripts","scripts/auto","."]
import numpy as np, scipy.sparse as sp; from scipy.sparse.csgraph import connected_components; from pipeline.conforming_cut import split
z=np.load(sys.argv[1]); V=z["v"].astype(float); F=z["f"].astype(np.int64); L=z["l"].astype(np.int16).copy(); cap=z["cap"].copy(); bg=z["brush_gold"].copy(); G=lambda:V[F].mean(1)
ar=lambda: np.linalg.norm(np.cross(V[F[:,1]]-V[F[:,0]],V[F[:,2]]-V[F[:,0]]),axis=1)/2; nx=lambda:np.cross(V[F[:,1]]-V[F[:,0]],V[F[:,2]]-V[F[:,0]])[:,0]
def bnd(a,b,m):
    e=np.sort(np.r_[F[m][:,[0,1]],F[m][:,[1,2]],F[m][:,[2,0]]],1); t=np.tile(np.flatnonzero(m),3); k=e[:,0]*(len(V)+1)+e[:,1]; o=np.argsort(k); k=k[o]; t=t[o]; e=e[o]; i=np.flatnonzero(k[1:]==k[:-1]); x,y=L[t[i]],L[t[i+1]]; s=((x==a)&(y==b))|((x==b)&(y==a)); return V[e[i[s]]].mean(1)
def cut(s,lim=.5):
    global V,F,L,cap,bg
    s=s.copy(); s[np.abs(s)>lim]=np.nan; V,F,(L,cap,bg),*_=split(V,F,s,[L,cap,bg])
# hem
C=G(); m=(C[:,1]>18.2)&(C[:,2]>17)&(C[:,2]<36)&(C[:,0]>25)&~cap; B=bnd(5,0,m); print("hem edge points",len(B),B.min(0).round(1),B.max(0).round(1)); q=B[B[:,1]>19.5]
feat=lambda P:np.c_[np.ones(len(P)),P[:,0],P[:,1],P[:,0]**2,P[:,1]**2,P[:,0]*P[:,1]]
for _ in range(5): w=np.linalg.lstsq(feat(q),q[:,2],rcond=None)[0]; r=q[:,2]-feat(q)@w; q=q[np.abs(r)<max(2.5*r.std(),.1)] 
print("hem residual mm",r.std().round(3),"kept",len(q)); lo,hi=q.min(0)-.3,q.max(0)+.3; fld=lambda P:P[:,2]-feat(P)@w; inb=lambda P:(P[:,0]>lo[0])&(P[:,0]<hi[0])&(P[:,1]>lo[1])&(P[:,1]<hi[1])&(P[:,2]>lo[2]-1.5)&(P[:,2]<hi[2]+1.5)
s=np.full(len(V),np.nan); i=inb(V); s[i]=fld(V[i]); cut(s,2.5); C=G(); i=np.flatnonzero(inb(C)&np.isin(L,(0,5))&~cap); t=fld(C[i]); i=i[np.abs(t)<1.1]; t=t[np.abs(t)<1.1]; new=np.where(t>0,5,0); A=ar(); print("hem changed mm2",A[i[new!=L[i]]].sum().round(2)); L[i]=new
# saree edge: smooth curve in (y,z), outer side (+x)
zz=np.array([-1.,0,3,6,9,11.2,12.4]); yy=np.array([20.75,20.8,21.15,21.75,22.65,23.6,24.3]); p=np.polyfit(zz,yy,3); fld=lambda P:np.polyval(p,P[:,2])-P[:,1]; inb=lambda P:(P[:,2]<13.2)&(P[:,1]>17)&(P[:,1]<28)&(P[:,0]>5)
s=np.full(len(V),np.nan); i=inb(V); s[i]=fld(V[i]); cut(s); C=G(); N=nx(); i=np.flatnonzero(inb(C)&np.isin(L,(0,4))&(N>0)&~cap&(np.abs(fld(C))<3.2)&(C[:,2]>.02)); new=np.where((fld(C[i])>0)&((C[i,2]<12.1)|(L[i]==4)),4,0); A=ar(); print("saree changed mm2",A[i[new!=L[i]]].sum().round(2)); L[i]=new
# purple crumbs in skin
C=G(); m=np.flatnonzero((L==4)&(C[:,1]>15)&(C[:,2]>1)&(C[:,2]<40)&(C[:,0]>0)); f=F[m]; g=sp.coo_matrix((np.ones(2*len(f)),(np.r_[f[:,0],f[:,1]],np.r_[f[:,1],f[:,2]])),(len(V),)*2); _,c=connected_components(g,False); c=c[f[:,0]]; A=ar()
for u in np.unique(c):
    j=m[c==u]; a=A[j].sum(); 
    if a<6: print("purple piece",a.round(2),C[j].mean(0).round(1)); L[j]=0 if a<6 else 4
e=np.sort(np.r_[F[:,[0,1]],F[:,[1,2]],F[:,[2,0]]],1); k=np.unique(e[:,0]*(len(V)+1)+e[:,1],return_counts=True)[1]; print("edges not shared by 2:",(k!=2).sum(),"faces",len(F))
np.savez(sys.argv[2],v=V.astype(z["v"].dtype),f=F.astype(z["f"].dtype),l=L.astype(z["l"].dtype),cap=cap,brush_gold=bg)
