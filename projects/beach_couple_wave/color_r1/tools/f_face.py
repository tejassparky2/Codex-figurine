"""one face in its head frame: eyes / lashes / teeth traced on the clay (g_her, g_his.jpg, mm), brows + beard + hairline from the crisp texture; conforming cut, paint.  f_face.py her|his IN OUT   (RULES 4.9; catchlight on the art's side = upper left)"""
import sys, numpy as np, cv2; from common import *
from scipy import ndimage as ndi; from scipy.interpolate import splprep, splev; from scipy.spatial import cKDTree
from qa_az import render as RD; from pipeline.conforming_cut import split
NM=sys.argv[1]; PPM=60; HALF=15.
D=dict(
 her=dict(OP=[[(-8.5,0),(-8.2,1.2),(-7.7,1.9),(-7,2.35),(-6,2.6),(-5,2.4),(-4.1,1.85),(-3.4,1.1),(-2.95,.3),(-2.75,-.4),(-2.88,-1.05),(-3.3,-1.5),(-4,-1.72),(-5,-1.88),(-6,-1.97),(-7,-1.72),(-7.8,-1.4),(-8.35,-.7)],
              [(2.85,-.5),(3.05,.3),(3.5,1.1),(4.2,1.9),(5,2.4),(6,2.62),(7.2,2.35),(7.9,1.85),(8.4,1.1),(8.55,.3),(8.45,-.4),(8.1,-1.15),(7.5,-1.6),(6.6,-1.95),(5.6,-2.1),(4.7,-1.98),(3.6,-1.75),(3.05,-1.4)]],
  IR=[(-5.0,0,2.2),(4.95,0,2.2)], W=[.15,.28,.48,.72,.88,.88,.8],
  WG=[[(-8.2,1.3),(-8.4,2.4),(-9.0,2.5),(-9.6,2.15),(-9.7,1.4),(-9.5,.65),(-9.0,.4),(-8.45,.2)],[(8.3,1.3),(8.45,2.5),(9.0,2.5),(9.5,2.2),(9.7,1.5),(9.55,.65),(9.0,.4),(8.5,.2)]],
  TE=[(-3.55,-6.7),(-2.5,-7.02),(-1.5,-7.2),(0,-7.23),(1,-7.18),(2,-7.02),(3,-6.77),(3.55,-6.55),(3.35,-7.05),(2.9,-7.42),(2,-7.97),(1,-8.32),(0,-8.47),(-1,-8.32),(-2,-7.97),(-2.9,-7.47),(-3.35,-7.05)],
  ZN=(-11.5,11.5,10.5,-11.3,12.5)),
 his=dict(OP=[[(-8.8,0),(-8.6,1.0),(-8.0,1.85),(-7.2,2.4),(-6,2.72),(-5,2.5),(-4,2.0),(-3.3,1.25),(-2.9,.4),(-2.75,-.4),(-2.95,-1.2),(-3.5,-1.7),(-4.3,-1.9),(-5.2,-2.05),(-6.3,-2.07),(-7.4,-1.75),(-8.2,-1.3),(-8.7,-.7)],
              [(3.0,-.2),(3.2,.9),(3.8,1.8),(4.5,2.4),(5.5,2.85),(6.1,2.92),(7,2.6),(7.9,2.0),(8.6,1.2),(8.95,.4),(8.9,-.4),(8.5,-1.1),(7.8,-1.6),(6.9,-1.95),(5.9,-2.1),(4.9,-2.0),(3.9,-1.75),(3.25,-1.35),(3.0,-.8)]],
  IR=[(-4.98,0,2.2),(4.98,.05,2.2)], W=[.15,.28,.45,.62,.72,.72,.62],
  WG=[[(-8.6,.5),(-9.2,.45),(-9.35,1.0),(-9.05,1.75),(-8.4,1.7)],[(8.75,.5),(9.3,.5),(9.4,1.15),(9.1,1.95),(8.4,1.8)]],
  TE=[(-4.3,-7.8),(-3,-8.13),(-2,-8.33),(-1,-8.45),(0,-8.48),(1,-8.4),(2,-8.18),(3,-7.92),(4.0,-7.65),(3.9,-8.2),(3.3,-8.92),(2.4,-9.62),(1.5,-9.97),(0,-10.1),(-1.5,-10.02),(-2.5,-9.67),(-3.4,-9.02),(-4.05,-8.3)],
  ZN=(-13.2,13.2,12.6,-14.6,13.)))[NM]
n=int(2*HALF*PPM); X,Z=np.meshgrid((np.arange(n)+.5)/PPM-HALF,HALF-(np.arange(n)+.5)/PPM)
sdf=lambda m:(ndi.distance_transform_edt(m)-ndi.distance_transform_edt(~m))/PPM
def mask(P,sm=.01):
    P=np.array(P,float); tck,_=splprep(np.r_[P,P[:1]].T,s=sm*len(P)*.1,per=1); q=np.array(splev(np.linspace(0,1,900),tck)).T; m=np.zeros((n,n),"u1"); cv2.fillPoly(m,[np.c_[(q[:,0]+HALF)*PPM,(HALF-q[:,1])*PPM].round().astype(np.int32)],1); return m>0
sm=lambda m,s:ndi.gaussian_filter(np.clip(sdf(m),-2,2),s*PPM)
SO=np.full((n,n),-2.); SI=SO.copy(); SC=SO.copy(); Lm=np.zeros((n,n),bool)
for j in (0,1):
    o=mask(D["OP"][j]); so=sm(o,.05); o=so>0; ix,iz,ir=D["IR"][j]; si=ir-np.hypot(X-ix,Z-iz); sc=.28*ir-np.hypot(X-(ix-.33*ir),Z-(iz+.40*ir))
    cc=np.where(o.any(0))[0]; tx=X[0][cc]; tz=np.array([Z[np.where(o[:,q])[0][0],q] for q in cc]); ds=np.r_[0,np.cumsum(np.hypot(np.diff(tx),np.diff(tz)))]; u=ds/ds[-1]; u=1-u if j==0 else u
    w=np.interp(u,[0,.05,.2,.4,.6,.8,1],D["W"]); reg=ndi.binary_dilation(o,iterations=int(1.2*PPM))&~o; ii=np.where(reg); d,q=cKDTree(np.c_[tx,tz]).query(np.c_[X[ii],Z[ii]]); band=np.zeros((n,n),bool); band[ii]=(w[q]>d)&(Z[ii]>np.interp(X[ii],tx,tz,left=9,right=9)-.02)
    wg=mask(D["WG"][j])&~o; lm=ndi.binary_closing(band|wg|o,iterations=int(.1*PPM))&~(o&(so>.2)); Lm|=lm&ndi.binary_dilation(band|wg,iterations=5)
    wh=o&~(si>0); thin=wh&~ndi.binary_opening(wh,iterations=int(.24*PPM)); si=np.where(thin&((Z>iz)|(np.abs(X-ix)>1)),np.maximum(si,.1),si)      # white hooks under ~0.5 mm do not print
    si=np.where(~o&(np.hypot(X-ix,Z-iz)<1.25*ir),np.maximum(si,.1),si)
    SO=np.maximum(SO,so); k=so>-.5; SI=np.where(k,np.maximum(SI,np.clip(ndi.gaussian_filter(np.clip(si,-1,1),.03*PPM),-1,1)),SI); SC=np.where(k,np.maximum(SC,np.clip(sc,-1,1)),SC)
SL=sm(Lm,.05); ST=sm(mask(D["TE"]),.05)
z=np.load(sys.argv[2]); V=z["v"].astype(float); F=z["f"].astype(np.int64); L=z["l"].astype(np.int16).copy(); rgb=z["frgb"]; prot=z["protect"].copy()
ids,fr=RD.ortho(RD.EmbreeIds(V,F),None,RD.view_dir(0,0),np.zeros(3),HALF,HALF,PPM); ok=ids>=0; i0=np.clip(ids,0,None); y=np.where(ok,V[F[i0]].mean(2)[...,1],99); yn=ndi.minimum_filter(y,int(.25*PPM))
# brows, beard, hairline: the texture (black on orange, crisp), eyes and mouth taken out, smoothed 0.1 mm
N3=np.cross(V[F[:,1]]-V[F[:,0]],V[F[:,2]]-V[F[:,0]]); N3/=np.maximum(np.linalg.norm(N3,axis=1),1e-12)[:,None]; cs=np.where(ok,-N3[i0][...,1],0)
tx=rgb[i0].astype("u1"); tx=np.stack([cv2.medianBlur(tx[...,c],5) for c in range(3)],-1).astype(float).max(-1); tx[~ok]=255
dk=tx<125; eye=ndi.binary_dilation((SO>0)|(SL>0),iterations=int(.55*PPM)); dk&=~eye; mth=ndi.binary_dilation(ST>0,iterations=int(.3*PPM)); dk&=~mth
if NM=="her": dk&=~((np.abs(X)<6)&(Z<-5)&(Z>-9.3))
dk=ndi.binary_opening(ndi.binary_closing(dk,iterations=int(.12*PPM)),iterations=int(.14*PPM)); lb,k=ndi.label(dk); ar=np.bincount(lb.ravel())/PPM**2; dk&=ar[lb]>1.2
lb,k=ndi.label(~dk); ar=np.bincount(lb.ravel())/PPM**2; dk|=(ar[lb]<.5); SB=sm(dk,.09)
x0,x1,zt,zb,yd=D["ZN"]; zone=(X>x0)&(X<x1)&(Z<zt)&(Z>zb); zone&=ndi.gaussian_filter(cs,.15*PPM)>.3; SB[~zone]=np.nan
cv2.imwrite(W+f"dk_{NM}.png",np.hstack([np.nan_to_num(tx).astype("u1"),(np.nan_to_num(SB,nan=-.5)*127+127).clip(0,255).astype("u1")]))
def samp(s,P,dep,order=1):
    c=[(HALF-P[:,2])*PPM-.5,(P[:,0]+HALF)*PPM-.5]; v=ndi.map_coordinates(s,c,order=order,cval=np.nan); v[P[:,1]>ndi.map_coordinates(yn,c,order=0,cval=-99)+dep]=np.nan; return v
S=dict(B=(SB,1.6),O=(SO,1.0),I=(SI,1.0),C=(SC,1.0),L=(SL,2.6),T=(ST,1.6))
for k,(s,dep) in S.items():
    sv=np.full(len(V),np.nan); m=(np.abs(V[:,0])<HALF-.2)&(np.abs(V[:,2])<HALF-.2)&(V[:,1]<yd); t=samp(s,V[m],dep); t[np.abs(t)>.4]=np.nan; sv[m]=t; V,F,(L,rgb,prot),*_=split(V,F,sv,[L,rgb,prot])
C=V[F].mean(1); m=np.flatnonzero((np.abs(C[:,0])<HALF-.2)&(np.abs(C[:,2])<HALF-.2)&(C[:,1]<yd)); Q={k:samp(s,C[m],dep) for k,(s,dep) in S.items()}; l=L[m].copy()
b=Q["B"]; l[(b>0)&((l!=2)|(C[m][:,2]>-11))]=1; l[(b<=0)&(l!=2)]=0; l[(b<=0)&(C[m][:,2]>-11)]=0; Q={k:np.nan_to_num(q,nan=-9.) for k,q in Q.items()}
l[Q["T"]>0]=2; l[Q["L"]>0]=1; o=Q["O"]>0; l[o]=2; l[o&(Q["I"]>0)]=1; l[o&(Q["I"]>0)&(Q["C"]>0)]=2; L[m]=l
pr=np.zeros(len(m),bool)
for k in "OICLT": pr|=Q[k]>-.25
prot[m[pr]]=True; A=np.linalg.norm(np.cross(V[F[:,1]]-V[F[:,0]],V[F[:,2]]-V[F[:,0]]),axis=1)/2
for k in "OICLBT": print(k,A[m[Q[k]>0]].sum().round(1),end="  ")
np.savez(sys.argv[3],v=V,f=F.astype(np.int32),l=L,frgb=rgb,protect=prot,parent=np.arange(len(F))); print("faces",len(F))
