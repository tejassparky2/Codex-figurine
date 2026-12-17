"""part map -> allowed colours per zone (each colour only where that garment is); the rest takes the nearest allowed colour by texture; islands merged."""
import sys, numpy as np, cv2; from common import *
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
z=np.load(W+"pm.npz"); v=z["v"].astype(float); f=z["f"].astype(np.int64); l=z["l"].astype(int).copy(); rgb=z["frgb"]
c=v[f].mean(1); x,y,h=c.T; A=np.linalg.norm(np.cross(v[f[:,1]]-v[f[:,0]],v[f[:,2]]-v[f[:,0]]),axis=1)/2
lab=cv2.cvtColor((rgb[None].astype(np.float32)/255),cv2.COLOR_RGB2LAB)[0]; g=N.index
P=np.stack([np.median(lab[l==i],0) for i in range(len(N))]); print(dict(zip(N,P.round(0).tolist())))
foot=h<14.5
Zn=dict(blue=(x<-19)&(h>83)&(h<101)&(y<6),denim=(x>21)&(h>25)&(h<47),pink=foot&(x>20),grey=foot&(x<9),brown=(x<13)&(h>55)&(h<109)&(y>-16),red=(x>0)&(h>37)&(h<66),
 orange=(x<-17)&(h>37)&(h<84),beige=(x>-2)&(x<36)&(h>46)&(h<101))
Zn["skin"]=np.ones(len(f),bool); Zn["black"]=~foot; Zn["white"]=~((h>60)&(h<84)&(x<20))
ok=np.stack([Zn[n] for n in N],1); bad=~ok[np.arange(len(f)),l]
for i,n in enumerate(N): print(n,"outside its zone mm2",A[bad&(l==i)].sum().round(1))
D=np.linalg.norm(lab[bad][:,None]-P[None],axis=-1); D[~ok[bad]]=1e9; l[bad]=D.argmin(1)
fa=np.concatenate([f[:,[0,1]],f[:,[1,2]],f[:,[2,0]]]); fa.sort(1); ix=np.tile(np.arange(len(f)),3); k=fa[:,0]*len(v)+fa[:,1]; o=np.argsort(k,kind="stable"); s=k[o]; e=np.where(s[1:]==s[:-1])[0]; a,b=ix[o][e],ix[o][e+1]; ln=np.linalg.norm(v[fa[o][e][:,0]]-v[fa[o][e][:,1]],axis=1)
for it in range(8):
    m=l[a]==l[b]; n,cc=connected_components(coo_matrix((np.ones(m.sum()),(a[m],b[m])),shape=(len(f),)*2),directed=False); ar=np.bincount(cc,A); sm=ar[cc]<1.2
    if not sm.any(): break
    q=(l[a]!=l[b]); B=np.zeros((n,len(N))); np.add.at(B,(cc[a[q]],l[b[q]]),ln[q]); np.add.at(B,(cc[b[q]],l[a[q]]),ln[q]); l[sm]=B.argmax(1)[cc][sm]
for i,nm in enumerate(N): print(nm,A[l==i].sum().round(1))
L_,a_,b_=lab.T; G=g("grey"); WH=g("white"); SK=g("skin"); PK=g("pink")
m=foot&(x<9)&(l==SK)&(a_>42)&(L_<56)&(h<12.5); print("red lining / heel button -> grey",A[m].sum().round(1)); l[m]=G
boy=foot&(x<-29.9); m=boy&(l==G)&((b_>22)|(L_>62)); l[m]=WH
def comps(m):
    e_=m[a]&m[b]; n,cc=connected_components(coo_matrix((np.ones(e_.sum()),(a[e_],b[e_])),shape=(len(f),)*2),directed=False); return cc,np.bincount(cc,A*m)
cc,ar=comps(boy&(l==G)); hz=np.bincount(cc,A*h*(l==G))/np.maximum(ar,1e-9); m=boy&(l==G)&((ar[cc]<60)|(hz[cc]<2.2)); print("boy sole stripes -> white",A[m].sum().round(1),[(round(q,1),round(w,1)) for q,w in zip(ar,hz) if q>5]); l[m]=WH
m=foot&(l==PK)&(L_>60)&(b_>14)&(a_<66); print("mom sole salmon -> white",A[m].sum().round(1)); l[m]=WH
m=foot&(l==WH)&(x>28.2)&(h<8)&(y<-8); print("clog toe patch -> pink",A[m].sum().round(1)); l[m]=PK
for q,to,mn in ((PK,WH,40),(WH,PK,8),(SK,G,3)):
    cc,ar=comps(foot&(l==q)); m=foot&(l==q)&(ar[cc]<mn)&((x>9) if q!=SK else (x<9)); print(N[q],"crumbs ->",N[to],A[m].sum().round(1)); l[m]=to
np.savez(W+"b1.npz",v=z["v"],f=z["f"],l=l.astype(np.int16),frgb=rgb)
