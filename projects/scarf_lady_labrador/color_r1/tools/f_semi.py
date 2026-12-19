"""semi-real face in its frame (frames.json): shapes traced on the clay 1 mm grid -> conforming cut -> paint.
f_semi.py her|dog IN OUT.  her: eyes = black almond (squinting smile: opening + lash rows), teeth white, brows black from the texture."""
import sys, numpy as np, cv2; from common import *
from scipy import ndimage as ndi; from scipy.interpolate import splprep, splev
from qa_az import render as RD; from pipeline.conforming_cut import split
NM=sys.argv[1]; PPM=60; CX,CZ,HALF={"her":(4.,-1.,13.),"dog":(0.,3.,12.)}[NM]
D=dict(her=dict(
  K=[[(-3.55,1.85),(-2.6,2.35),(-2.2,2.9),(-1.1,3.7),(0,3.95),(1.1,4.17),(1.7,4.1),(2.15,3.6),(2.1,3.45),(1.67,3.62),(0.91,3.52),(0.04,3.14),(-0.83,2.71),(-1.7,2.27),(-2.57,1.95),(-3.43,1.7)],
     [(7.4,4.45),(7.8,4.75),(8.46,5.12),(9.11,5.55),(9.76,5.88),(10.41,6.05),(11.07,6.08),(11.45,5.9),(11.2,5.6),(10.6,5.1),(9.98,4.7),(9.2,4.45),(8.4,4.3),(7.7,4.25)]],
  W=[[(1.6,-6.15),(3,-6.08),(5,-6.0),(7,-5.95),(8.3,-5.85),(8.9,-5.6),(9.2,-5.1),(9.1,-5.6),(8.7,-6.2),(8,-6.7),(7,-7.0),(6,-7.12),(5,-7.12),(4,-6.92),(3,-6.8),(2,-6.45)]]),
 dog=dict(K=[],W=[]))[NM]
n=int(2*HALF*PPM); X,Z=np.meshgrid(CX+(np.arange(n)+.5)/PPM-HALF,CZ+HALF-(np.arange(n)+.5)/PPM)
sdf=lambda m:(ndi.distance_transform_edt(m)-ndi.distance_transform_edt(~m))/PPM
def mask(P,sm=.003):
    P=np.array(P,float); tck,_=splprep(np.r_[P,P[:1]].T,s=sm*len(P),per=1); q=np.array(splev(np.linspace(0,1,1200),tck)).T; m=np.zeros((n,n),"u1")
    cv2.fillPoly(m,[np.c_[(q[:,0]-CX+HALF)*PPM,(CZ+HALF-q[:,1])*PPM].round().astype(np.int32)],1); return m>0
sm=lambda m,s:ndi.gaussian_filter(np.clip(sdf(m),-2,2),s*PPM)
z=np.load(sys.argv[2]); V=z["v"].astype(float); F=z["f"].astype(np.int64); L=z["l"].astype(np.int16).copy(); rgb=z["frgb"]; prot=z["protect"].copy()
ids,_=RD.ortho(RD.EmbreeIds(V,F),None,RD.view_dir(0,0),np.array([CX,0,CZ]),HALF,HALF,PPM); ok=ids>=0; i0=np.clip(ids,0,None); y=np.where(ok,V[F[i0]].mean(2)[...,1],99); yn=ndi.minimum_filter(y,int(.25*PPM))
S={}
for k,col in (("K",1),("W",2)):
    m=np.zeros((n,n),bool)
    for P in D[k]: m|=mask(P)
    if m.any(): S[k]=(sm(m,.04),1.2,col)
def stroke(P,w0,w1):   # tapered brow: centre line inner -> outer, half-widths w0 -> w1 (mm)
    P=np.array(P,float); tck,_=splprep(P.T,s=0,k=min(3,len(P)-1)); t=np.linspace(0,1,600); q=np.array(splev(t,tck)).T; m=np.zeros((n,n),"u1")
    for (x,zz),tt in zip(q,t):
        w=w0+(w1-w0)*tt**1.3; cv2.circle(m,(int(round((x-CX+HALF)*PPM)),int(round((CZ+HALF-zz)*PPM))),max(1,int(round(w*PPM))),1,-1)
    return m>0
if NM=="her":   # brows: designed tapered arcs on the texture brows (inner end thick, tail thin)
    dk=stroke([(2.6,5.15),(1.3,5.55),(0,5.65),(-1.3,5.45),(-2.6,5.05),(-3.6,4.6)],.34,.13)|stroke([(7.6,6.8),(8.5,7.2),(9.5,7.5),(10.5,7.75),(11.4,7.85)],.34,.13)
    print("brow area mm2",dk.sum()/PPM**2); S["B"]=(sm(dk,.03),1.2,1)
def samp(s,P,dep):
    c=[(CZ+HALF-P[:,2])*PPM-.5,(P[:,0]-CX+HALF)*PPM-.5]; v=ndi.map_coordinates(s,c,order=1,cval=np.nan); v[P[:,1]>ndi.map_coordinates(yn,c,order=0,cval=-99)+dep]=np.nan; return v
box=lambda P:(np.abs(P[:,0]-CX)<HALF-.2)&(np.abs(P[:,2]-CZ)<HALF-.2)&(P[:,1]<6)
for k,(s,dep,col) in S.items():
    sv=np.full(len(V),np.nan); m=box(V); t=samp(s,V[m],dep); t[np.abs(t)>.4]=np.nan; sv[m]=t; V,F,(L,rgb,prot),*_=split(V,F,sv,[L,rgb,prot])
C=V[F].mean(1); m=np.flatnonzero(box(C)); A=np.linalg.norm(np.cross(V[F[:,1]]-V[F[:,0]],V[F[:,2]]-V[F[:,0]]),axis=1)/2
for k,(s,dep,col) in S.items():
    q=np.nan_to_num(samp(s,C[m],dep),nan=-9.); sel=m[q>0]; L[sel]=col; prot[m[q>-.25]]=True; print(k,"->",N[col],A[sel].sum().round(2),"mm2")
    if k=="W": inW=np.zeros(len(F),bool); inW[sel]=True
if "W" in S:
    st=np.zeros(len(F),bool); st[m]=True; st&=(L==2)&~inW&(np.abs(C[:,0]-6)<5)&(C[:,2]<-3)&(C[:,2]>-9); L[st]=0; print("stray white near the mouth -> skin",A[st].sum().round(2))
np.savez(sys.argv[3],v=V,f=F.astype(np.int32),l=L,frgb=rgb,protect=prot); print("faces",len(F))
