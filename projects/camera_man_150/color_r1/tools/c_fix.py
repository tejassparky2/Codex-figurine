"""second leak round, both heads: gaps at brow tails + lash flicks closed (0.3 mm), white on the lip underside -> skin, temples / beard line / shirt hem smoothed, specks merged.  c_fix.py IN OUT"""
import sys, numpy as np; from common import *; from heads import fr; import edge_cut as EC
from scipy.spatial import cKDTree; from scipy.sparse import coo_matrix; from scipy.sparse.csgraph import connected_components
z=np.load(sys.argv[1]); V=z["v"].astype(float); F=z["f"].astype(np.int64); L=z["l"].astype(np.int16).copy(); rgb=z["frgb"]; prot=z["protect"].copy()
geo=lambda:(V[F].mean(1),np.cross(V[F[:,1]]-V[F[:,0]],V[F[:,2]]-V[F[:,0]]))
def closing(i,r,c=1,other=0):
    """c grows over gaps of `other` narrower than 2 r inside the face set i"""
    P=C[i]; a=L[i]==c; s=np.flatnonzero(~a); d=cKDTree(P[a]).query(P[s],distance_upper_bound=r)[0]; g=a.copy(); g[s[np.isfinite(d)]]=True
    if (~g).sum()==0: return 0.
    far=cKDTree(P[~g]).query(P[g])[0]; k=np.flatnonzero(g)[far>r]; n=i[k[(L[i[k]]==other)]]; L[n]=c; return A[n].sum()
C,N3=geo(); A=np.linalg.norm(N3,axis=1)/2; N3/=np.maximum(2*A,1e-12)[:,None]
for nm in ("her","his"):
    o,M=fr(nm); Q=(C-o)@M.T; NQ=N3@M.T; s=1 if nm=="her" else 1.05
    br=np.flatnonzero((np.abs(Q[:,0])<12)&(Q[:,2]>3.6)&(Q[:,2]<10)&(Q[:,1]<9)); print(nm,"brow gaps",closing(br,.3).round(2))
    ls=np.flatnonzero((np.abs(Q[:,0])>7.8)&(np.abs(Q[:,0])<10.6)&(Q[:,2]>-.3)&(Q[:,2]<3.2)&(Q[:,1]<8)); print(nm,"lash gaps",closing(ls,.45).round(2))
    zt=-6.2 if nm=="her" else -7.4; t=np.flatnonzero((L==2)&(np.abs(Q[:,0])<6)&(Q[:,2]<zt)&(Q[:,2]>zt-5)&(Q[:,1]<9)); up=t[NQ[t,2]<-.75]; print(nm,"lip underside white -> skin",A[up].sum().round(2)); L[up]=0
def reg(tag,fn,s,dr,free=False):
    global V,F,L,rgb,prot
    Q=V[F].mean(1); m=fn(Q)&(free|~prot); n=len(F); V,F,L,p=EC.cut_region(V,F,L,m,sigma=s,drift=dr,band=max(.8,2.6*s),crease_deg=181.,valley_k0=0); rgb=rgb[p]; prot=prot[p]; print(tag,n,"->",len(F))
def inh(nm,f):
    o,M=fr(nm); return lambda C: f(*((C-o)@M.T).T)
reg("his temples + beard side",inh("his",lambda x,y,h:(np.abs(x)>9.2)&(np.abs(x)<15)&(h>-11)&(h<12)&(y<14)),.6,.6)
reg("her temples",inh("her",lambda x,y,h:(np.abs(x)>7.5)&(np.abs(x)<14)&(h>2.5)&(h<13)&(y<12)&~((np.abs(x)<10.2)&(h<8.6))),.5,.5)
reg("brows",lambda C: inh("his",lambda x,y,h:(np.abs(x)<12)&(h>3.8)&(h<10)&(y<9))(C)|inh("her",lambda x,y,h:(np.abs(x)<10.2)&(h>3.9)&(h<9)&(y<8))(C),.35,.3,True)
reg("lash tails",lambda C: inh("his",lambda x,y,h:(np.abs(x)>8.2)&(np.abs(x)<10.8)&(h>-.2)&(h<3.4)&(y<9))(C)|inh("her",lambda x,y,h:(np.abs(x)>7.7)&(np.abs(x)<10.8)&(h>-.2)&(h<3.4)&(y<8))(C),.22,.25,True)
reg("teeth",lambda C: inh("his",lambda x,y,h:(np.abs(x)<5.5)&(h<-7.2)&(h>-11)&(y<8))(C)|inh("her",lambda x,y,h:(np.abs(x)<4.6)&(h<-6)&(h>-9.4)&(y<8))(C),.2,.2,True)
reg("hem + waist",lambda C:((C[:,0]>2)&(C[:,2]>40)&(C[:,2]<46))|((C[:,0]<-2)&(C[:,2]>42)&(C[:,2]<62)),.4,.4)
A=np.linalg.norm(np.cross(V[F[:,1]]-V[F[:,0]],V[F[:,2]]-V[F[:,0]]),axis=1)/2
fa=np.sort(np.r_[F[:,[0,1]],F[:,[1,2]],F[:,[2,0]]],1); ix=np.tile(np.arange(len(F)),3); k=fa[:,0]*len(V)+fa[:,1]; o=np.argsort(k,kind="stable"); kk=k[o]; e=np.where(kk[1:]==kk[:-1])[0]; a,b=ix[o][e],ix[o][e+1]
for it in range(5):
    m=L[a]==L[b]; n,cc=connected_components(coo_matrix((np.ones(m.sum()),(a[m],b[m])),shape=(len(F),)*2),directed=False); ar=np.bincount(cc,A); sm=ar[cc]<.6
    if not sm.any(): break
    q=L[a]!=L[b]; B=np.zeros((n,4)); np.add.at(B,(cc[a[q]],L[b[q]]),1); np.add.at(B,(cc[b[q]],L[a[q]]),1); print("specks",A[sm].sum().round(2)); L[sm]=B.argmax(1)[cc][sm]
e2,cn=np.unique(k,return_counts=True); print("bad edges",(cn!=2).sum(),"faces",len(F)); np.savez(sys.argv[2],v=V,f=F.astype(np.int32),l=L.astype(np.int16),frgb=rgb,protect=prot)
