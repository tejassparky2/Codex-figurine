"""face in the head frame: shapes traced on the clay (g2/g3.jpg, mm), conforming cut, paint.  f_face.py IN OUT   (RULES 4.9: opening = clay eyeball, black iris, catchlight on the art's side = upper left)"""
import sys, numpy as np, cv2; from common import *
from scipy import ndimage as ndi; from scipy.interpolate import splprep, splev; from scipy.sparse import coo_matrix; from scipy.sparse.csgraph import connected_components
from qa_az import render as RD; from pipeline.conforming_cut import split
PPM=40; HALF=27.
OP=[[(-15.6,-1.9),(-15.1,-.35),(-14.4,.6),(-13,1.48),(-11.3,1.92),(-9.25,1.98),(-7.7,1.7),(-6.3,1.06),(-5.2,.08),(-4.5,-1.03),(-4.25,-2.05),(-4.8,-2.95),(-6,-3.5),(-7.7,-3.95),(-9.5,-4.3),(-11.3,-4.0),(-13.6,-3.4),(-15.1,-2.7)],
    [(8.45,-2.75),(8.95,-1.5),(9.4,-.3),(9.97,.64),(11.1,1.76),(12.5,2.44),(14.4,2.72),(16.4,2.6),(18.1,2.02),(19.2,1.1),(20,.1),(20.4,-.75),(20,-1.35),(18.6,-2.2),(16.95,-3.0),(15.3,-3.52),(13.9,-3.72),(11.9,-3.45),(9.97,-3.2)]]
IR=[(-11.05,-1.2,3.15),(12.7,-.65,3.2)]
CB=[[(-12.6,2.4),(-13.4,2.72),(-14.4,2.4),(-15.2,1.95),(-16.1,1.3),(-17.0,.7),(-17.7,.2),(-18.15,-.5),(-18.0,-1.2),(-17.4,-1.85),(-16.4,-2.05),(-15.5,-1.95),(-14.4,.7)],
    [(17.2,2.9),(18.4,3.0),(19.4,2.7),(20.4,2.1),(21.4,1.4),(22.4,.9),(22.75,.2),(22.6,-.35),(21.9,-.75),(21,-.85),(20.3,-.75),(19.3,1.1)]]
BR=[[(-3.15,7.0),(-3.6,7.75),(-5.3,8.1),(-8,8.4),(-11.7,8.6),(-14,8.3),(-16,7.5),(-17.9,5.95),(-19.1,3.9),(-19.6,3.05),(-18.3,4.75),(-16,5.35),(-13.5,5.5),(-10,5.35),(-6.8,5.0),(-4.6,4.65),(-3.35,4.75),(-3.0,5.6)],
    [(6.35,4.9),(6.2,6.1),(6.6,7.5),(7.5,8.2),(9.1,8.65),(11.4,9.05),(13.6,9.3),(16.1,9.5),(18.1,9.2),(20,8.35),(21.4,7.25),(22.5,6.0),(23.4,4.55),(22.2,5.35),(20.2,6.25),(17.5,6.55),(14,6.2),(11,5.75),(8.2,5.2),(7,4.8)]]
TE=[[(-7.2,-20.35),(-5,-20.5),(-2,-20.72),(0,-20.88),(1.5,-20.9),(3,-20.9),(5,-20.6),(8,-20.08),(10.5,-19.5),(12.4,-19.0),(13.0,-18.85),(12.4,-19.65),(11,-21.0),(9.5,-22.05),(7,-22.95),(5,-23.4),(2,-23.75),(0,-23.68),(-2,-23.4),(-4,-22.85),(-5.5,-22.05),(-6.6,-21.15)]]
n=int(2*HALF*PPM); X,Z=np.meshgrid((np.arange(n)+.5)/PPM-HALF,HALF-(np.arange(n)+.5)/PPM)
sdf=lambda m:(ndi.distance_transform_edt(m)-ndi.distance_transform_edt(~m))/PPM
def mask(P,sm=.02):
    P=np.array(P,float); tck,_=splprep(np.r_[P,P[:1]].T,s=sm*len(P)*.1,per=1); q=np.array(splev(np.linspace(0,1,900),tck)).T; m=np.zeros((n,n),"u1"); cv2.fillPoly(m,[np.c_[(q[:,0]+HALF)*PPM,(HALF-q[:,1])*PPM].round().astype(np.int32)],1); return m>0
sm=lambda m,s:ndi.gaussian_filter(np.clip(sdf(m),-2,2),s*PPM)
SO=np.full((n,n),-2.); SI=SO.copy(); SC=SO.copy(); Lm=np.zeros((n,n),bool)
for j in (0,1):
    o=mask(OP[j]); so=sm(o,.08); o=so>0; ix,iz,ir=IR[j]; si=ir-np.hypot(X-ix,Z-iz); sc=.29*ir-np.hypot(X-(ix-.40*ir),Z-(iz+.40*ir))
    cc=np.where(o.any(0))[0]; tx=X[0][cc]; tz=np.array([Z[np.where(o[:,q])[0][0],q] for q in cc]); ds=np.r_[0,np.cumsum(np.hypot(np.diff(tx),np.diff(tz)))]; u=ds/ds[-1]; u=1-u if j==0 else u
    w=np.interp(u,[0,.05,.2,.4,.6,.8,1],[0,.12,.5,.85,1.08,1.1,1.0])
    from scipy.spatial import cKDTree
    reg=ndi.binary_dilation(o,iterations=int(1.4*PPM))&~o; ii=np.where(reg); d,q=cKDTree(np.c_[tx,tz]).query(np.c_[X[ii],Z[ii]]); band=np.zeros((n,n),bool); band[ii]=(w[q]>d)&(Z[ii]>np.interp(X[ii],tx,tz,left=9,right=9)-.02)
    lm=band|(mask(CB[j])&~o&(Z>-2.3)); lm=ndi.binary_closing(lm|o,iterations=int(.15*PPM))&~(o&(so>.3)); Lm|=lm&(ndi.binary_dilation(band|mask(CB[j]),iterations=4))
    wh=o&~(si>0); thin=wh&~ndi.binary_opening(wh,iterations=int(.28*PPM)); si=np.where(thin&(Z>iz),np.maximum(si,.12),si)       # white hooks above the iris under 0.55 mm do not print
    si=np.where(~o&(Z>iz)&(np.abs(X-ix)<.9*ir),np.maximum(si,.12),si)
    SO=np.maximum(SO,so); k=so>-.6; SI=np.where(k,np.maximum(SI,np.clip(ndi.gaussian_filter(np.clip(si,-1,1),.03*PPM),-1,1)),SI); SC=np.where(k,np.maximum(SC,np.clip(sc,-1,1)),SC)
SL=sm(Lm,.07); SB=sm(mask(BR[0])|mask(BR[1]),.1); ST=sm(mask(TE[0]),.08)
z=np.load(sys.argv[1]); V=z["v"].astype(float); F=z["f"].astype(np.int64); L=z["l"].astype(np.int16).copy(); rgb=z["frgb"]; prot=np.zeros(len(F),bool)
def comps():
    e=np.sort(np.r_[F[:,[0,1]],F[:,[1,2]],F[:,[2,0]]],1); t=np.tile(np.arange(len(F)),3); k=e[:,0]*(len(V)+1)+e[:,1]; o=np.argsort(k); k=k[o]; t=t[o]; m=k[1:]==k[:-1]; a,b=t[:-1][m],t[1:][m]; q=L[a]==L[b]; A=np.linalg.norm(np.cross(V[F[:,1]]-V[F[:,0]],V[F[:,2]]-V[F[:,0]]),axis=1)/2
    c=connected_components(coo_matrix((np.ones(q.sum()),(a[q],b[q])),(len(F),)*2),False)[1]; return c,np.bincount(c,A),A
C=V[F].mean(1); cc,ar,A=comps(); m=(L!=0)&(ar[cc]<120)&(C[:,0]>-20)&(C[:,0]<24)&(C[:,2]>-27)&(C[:,2]<10)&(C[:,1]<22); print("old face paint -> skin",A[m].sum().round(1)); L[m]=0
ids,fr=RD.ortho(RD.EmbreeIds(V,F),None,RD.view_dir(0,0),np.zeros(3),HALF,HALF,PPM); ok=ids>=0; y=np.where(ok,V[F[np.clip(ids,0,None)]].mean(2)[...,1],99); yn=ndi.minimum_filter(y,int(.3*PPM))
def samp(s,P,dep):
    c=[(HALF-P[:,2])*PPM-.5,(P[:,0]+HALF)*PPM-.5]; v=ndi.map_coordinates(s,c,order=1,cval=np.nan); v[P[:,1]>ndi.map_coordinates(yn,c,order=0,cval=-99)+dep]=np.nan; return v
S=dict(O=(SO,1.2),I=(SI,1.2),C=(SC,1.2),L=(SL,1.9),B=(SB,2.2),T=(ST,2.0)); Q={}
for k,(s,dep) in S.items():
    sv=np.full(len(V),np.nan); m=(np.abs(V[:,0])<HALF-.2)&(np.abs(V[:,2])<HALF-.2)&(V[:,1]<25); t=samp(s,V[m],dep); t[np.abs(t)>.5]=np.nan; sv[m]=t; V,F,(L,rgb,prot),*_=split(V,F,sv,[L,rgb,prot])
C=V[F].mean(1); m=np.flatnonzero((np.abs(C[:,0])<HALF-.2)&(np.abs(C[:,2])<HALF-.2)&(C[:,1]<25)); Q={k:np.nan_to_num(samp(s,C[m],dep),nan=-9.) for k,(s,dep) in S.items()}; l=L[m].copy()
l[Q["B"]>0]=1; l[Q["T"]>0]=2; l[Q["L"]>0]=3; o=Q["O"]>0; l[o]=2; l[o&(Q["I"]>0)]=3; l[o&(Q["I"]>0)&(Q["C"]>0)]=2; L[m]=l
pr=np.zeros(len(m),bool)
for k in Q: pr|=Q[k]>-.3
prot[m[pr]]=True
cc,ar,A=comps(); C=V[F].mean(1); g=np.flatnonzero((L==2)&(ar[cc]<60)&(C[:,2]<-25)&(C[:,0]<-20)&(C[:,1]>30)); print("pony strand",A[g].sum().round(1)); L[g]=1
for k in "OICLBT": print(k,A[m[Q[k]>0]].sum().round(1),end="  ")
np.savez(sys.argv[2],v=V,f=F.astype(np.int32),l=L,frgb=rgb,protect=prot,parent=np.arange(len(F))); print("faces",len(F))
