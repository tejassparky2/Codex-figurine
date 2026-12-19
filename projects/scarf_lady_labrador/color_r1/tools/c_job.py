"""dog eyes from the texture (dark inside each eyeball), white only on MUFFIN / teeth, pink only in the mouth, islands < 1.2 mm2 merged.  c_job.py IN OUT"""
import sys, numpy as np; from common import *
from scipy.sparse import coo_matrix; from scipy.sparse.csgraph import connected_components
from skimage.color import rgb2lab
z=np.load(sys.argv[1]); D={k:z[k] for k in z.files}; v=D["v"].astype(float); f=D["f"].astype(np.int64); l=D["l"].astype(int).copy(); c=v[f].mean(1)
Lab=rgb2lab(D["frgb"][None].astype(float)/255)[0]; A=np.linalg.norm(np.cross(v[f[:,1]]-v[f[:,0]],v[f[:,2]]-v[f[:,0]]),axis=1)/2
fa=np.concatenate([f[:,[0,1]],f[:,[1,2]],f[:,[2,0]]]); fa.sort(1); ix=np.tile(np.arange(len(f)),3); k=fa[:,0]*len(v)+fa[:,1]; o=np.argsort(k,kind="stable"); s=k[o]; e=np.where(s[1:]==s[:-1])[0]; a,b=ix[o][e],ix[o][e+1]; ln=np.linalg.norm(v[fa[o][e][:,0]]-v[fa[o][e][:,1]],axis=1)
# dog eyes: dark texture faces in the dog head above the nose, grouped into the two biggest blobs
xz=lambda p:np.hypot(c[:,0]-p[0],c[:,2]-p[1])
hd=(l==6)&(c[:,1]<-30)&((np.linalg.norm(c-[33.7,-37.7,103.2],axis=1)<2.8)|(np.linalg.norm(c-[46.8,-41.5,99.1],axis=1)<2.8))&(Lab[:,0]<45)
m=hd[a]&hd[b]; n,cc=connected_components(coo_matrix((np.ones(m.sum()),(a[m],b[m])),shape=(len(f),)*2),directed=False)
ar=np.bincount(cc[hd],A[hd],minlength=n); top=np.argsort(-ar)[:2]
for t in top: i=np.flatnonzero(hd&(cc==t)); print("dog eye",ar[t].round(1),"mm2 at",c[i].mean(0).round(1))
eye=hd&np.isin(cc,top); l[eye]=1
near=(np.linalg.norm(c-[33.7,-37.7,103.2],axis=1)<2.8)|(np.linalg.norm(c-[46.8,-41.5,99.1],axis=1)<2.8)
m=(l[a]==l[b]); n2,c2=connected_components(coo_matrix((np.ones(m.sum()),(a[m],b[m])),shape=(len(f),)*2),directed=False); ar2=np.bincount(c2,A)
hole=near&(l!=1)&(ar2[c2]<2.5); l[hole]=1; eye|=hole; print("eye holes filled",A[hole].sum().round(2))
# dog nose: the whole leather black (texture dark-grey with highlights), holes filled
nose=(np.linalg.norm(c-[33,-53,91],axis=1)<4.2)&(Lab[:,0]<62)&(np.hypot(Lab[:,1],Lab[:,2])<18)&np.isin(l,[1,6])
print("nose black",A[nose&(l!=1)].sum().round(1),"added"); l[nose]=1
nc=np.array([33.98,-50.86,91.58]); dd=np.linalg.norm(c-nc,axis=1); dome=(l==6)&(np.linalg.norm(c-[33,-53,91],axis=1)<6)&(c[:,1]<-51.8)&(c[:,2]>89)&(c[:,0]>30)&(c[:,0]<36.6)
print("nose dome top black",A[dome].sum().round(1)); l[dome]=1; nose|=dome
m=(l[a]==l[b]); n3,c3=connected_components(coo_matrix((np.ones(m.sum()),(a[m],b[m])),shape=(len(f),)*2),directed=False); ar3=np.bincount(c3,A)
nh=(l==6)&(ar3[c3]<8)&(np.linalg.norm(c-[33,-53,91],axis=1)<6); print("nose cream islands -> black",A[nh].sum().round(1)); l[nh]=1; nose|=nh
# white only in the MUFFIN plate and her mouth; pink only in the dog mouth
wok=D["protect"]|((c[:,0]>28)&(c[:,0]<58)&(c[:,2]>58)&(c[:,2]<72)&(c[:,1]<-15))|(np.linalg.norm(c-[-37,-43,112],axis=1)<6)
bad=((l==2)&~wok)|((l==7)&(np.linalg.norm(c-[33,-43,85],axis=1)>14)); print("stray white/pink",A[bad].sum().round(1)); l[bad]=-1
pk=(l==7)&~(Lab[:,1]>18); print("pink without pink texture (lips, chin)",A[pk].sum().round(1)); l[pk]=-1
dsk=(l==0)&(c[:,0]>28); print("skin on the dog",A[dsk].sum().round(1)); l[dsk]=-1
ban=np.zeros(len(f),bool); ban[pk|dsk]=True
for it in range(200):
    u=l<0
    if not u.any(): break
    B=np.zeros((len(f),len(N))); q=(l[b]>=0)&u[a]; np.add.at(B,(a[q],l[b[q]]),ln[q]); q=(l[a]>=0)&u[b]; np.add.at(B,(b[q],l[a[q]]),ln[q]); B[ban,7]=0; B[ban&(c[:,0]>28),0]=0; g=u&(B.sum(1)>0); l[g]=B[g].argmax(1)
prot=D["protect"]
for it in range(8):
    m=l[a]==l[b]; n,cc=connected_components(coo_matrix((np.ones(m.sum()),(a[m],b[m])),shape=(len(f),)*2),directed=False); ar=np.bincount(cc,A)
    sm=(ar[cc]<1.2)&~prot
    if not sm.any(): break
    q=(l[a]!=l[b]); B=np.zeros((n,len(N))); np.add.at(B,(cc[a[q]],l[b[q]]),ln[q]); np.add.at(B,(cc[b[q]],l[a[q]]),ln[q]); l[sm]=B.argmax(1)[cc][sm]
for i,nm in enumerate(N): print(nm,A[l==i].sum().round(1))
D["l"]=l.astype(np.int16); D["protect"]=prot|eye; np.savez(sys.argv[2],**D)
