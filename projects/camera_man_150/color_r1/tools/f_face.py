"""one face in its head frame: eyes / lashes / teeth traced on the clay (g_her, g_his.jpg, mm), brows + beard + hairline from the crisp texture; conforming cut, paint.  f_face.py her|his IN OUT   (RULES 4.9; catchlight on the art's side = upper left)"""
import sys, numpy as np, cv2; from common import *
from scipy import ndimage as ndi; from scipy.interpolate import splprep, splev; from scipy.spatial import cKDTree
from qa_az import render as RD; from pipeline.conforming_cut import split
NM=sys.argv[1]; PPM=60; HALF=17.
D=dict(his=dict(OP=[[(np.float64(-9.054), np.float64(-0.73)), (np.float64(-8.554), np.float64(0.295)), (np.float64(-8.054), np.float64(0.795)), (np.float64(-7.554), np.float64(1.12)), (np.float64(-7.054), np.float64(1.32)), (np.float64(-6.554), np.float64(1.47)), (np.float64(-6.054), np.float64(1.545)), (np.float64(-5.554), np.float64(1.545)), (np.float64(-5.054), np.float64(1.47)), (np.float64(-4.554), np.float64(1.345)), (np.float64(-4.054), np.float64(1.095)), (np.float64(-3.554), np.float64(0.62)), (np.float64(-3.054), np.float64(-0.205)), (np.float64(-2.554), np.float64(-1.005)), (np.float64(-2.779), np.float64(-1.18)), (np.float64(-3.279), np.float64(-1.33)), (np.float64(-3.779), np.float64(-1.53)), (np.float64(-4.279), np.float64(-1.705)), (np.float64(-4.779), np.float64(-1.855)), (np.float64(-5.279), np.float64(-1.93)), (np.float64(-5.779), np.float64(-1.98)), (np.float64(-6.279), np.float64(-1.955)), (np.float64(-6.779), np.float64(-1.905)), (np.float64(-7.279), np.float64(-1.805)), (np.float64(-7.779), np.float64(-1.655)), (np.float64(-8.279), np.float64(-1.43)), (np.float64(-8.779), np.float64(-1.055))], [(np.float64(3.696), np.float64(-1.28)), (np.float64(4.196), np.float64(0.195)), (np.float64(4.696), np.float64(0.845)), (np.float64(5.196), np.float64(1.245)), (np.float64(5.696), np.float64(1.495)), (np.float64(6.196), np.float64(1.62)), (np.float64(6.696), np.float64(1.67)), (np.float64(7.196), np.float64(1.62)), (np.float64(7.696), np.float64(1.495)), (np.float64(8.196), np.float64(1.295)), (np.float64(8.696), np.float64(1.02)), (np.float64(9.196), np.float64(0.67)), (np.float64(9.696), np.float64(0.12)), (np.float64(10.071), np.float64(-0.63)), (np.float64(9.571), np.float64(-1.355)), (np.float64(9.071), np.float64(-1.705)), (np.float64(8.571), np.float64(-1.905)), (np.float64(8.071), np.float64(-2.055)), (np.float64(7.571), np.float64(-2.155)), (np.float64(7.071), np.float64(-2.205)), (np.float64(6.571), np.float64(-2.205)), (np.float64(6.071), np.float64(-2.105)), (np.float64(5.571), np.float64(-1.98)), (np.float64(5.071), np.float64(-1.83)), (np.float64(4.571), np.float64(-1.655)), (np.float64(4.071), np.float64(-1.43))]],
  IR=[(-5.679, np.float64(-0.218), 1.75), (6.621, np.float64(-0.268), 1.75)], W=[.15,.28,.45,.62,.72,.72,.62], WG=[[],[]], TE=[],
  ZN=(-16.5,16.5,15.5,-15.5,14.0)))[NM]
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
    wg=(mask(D["WG"][j])&~o) if D["WG"][j] else np.zeros((n,n),bool); lm=ndi.binary_closing(band|wg|o,iterations=int(.1*PPM))&~(o&(so>.2)); Lm|=lm&ndi.binary_dilation(band|wg,iterations=5)
    wh=o&~(si>0); thin=wh&~ndi.binary_opening(wh,iterations=int(.24*PPM)); pass  # camera man r1b: thin white slivers stay white (the owner read them as black dots)      # white hooks under ~0.5 mm do not print
    si=np.where(~o&(np.hypot(X-ix,Z-iz)<1.25*ir),np.maximum(si,.1),si)
    SO=np.maximum(SO,so); k=so>-.5; SI=np.where(k,np.maximum(SI,np.clip(ndi.gaussian_filter(np.clip(si,-1,1),.03*PPM),-1,1)),SI); SC=np.where(k,np.maximum(SC,np.clip(sc,-1,1)),SC)
SL=sm(Lm,.05); ST=sm(mask(D["TE"]),.05) if D["TE"] else np.full((n,n),-2.)
z=np.load(sys.argv[2]); V=z["v"].astype(float); F=z["f"].astype(np.int64); L=z["l"].astype(np.int16).copy(); rgb=z["frgb"]; prot=z["protect"].copy()
ids,fr=RD.ortho(RD.EmbreeIds(V,F),None,RD.view_dir(0,0),np.zeros(3),HALF,HALF,PPM); ok=ids>=0; i0=np.clip(ids,0,None); y=np.where(ok,V[F[i0]].mean(2)[...,1],99); yn=ndi.minimum_filter(y,int(.25*PPM))
# brows, beard, hairline: the texture (black on orange, crisp), eyes and mouth taken out, smoothed 0.1 mm
N3=np.cross(V[F[:,1]]-V[F[:,0]],V[F[:,2]]-V[F[:,0]]); N3/=np.maximum(np.linalg.norm(N3,axis=1),1e-12)[:,None]; cs=np.where(ok,-N3[i0][...,1],0)
tx=rgb[i0].astype("u1"); tx=np.stack([cv2.medianBlur(tx[...,c],5) for c in range(3)],-1).astype(float).max(-1); tx[~ok]=255
dk=tx<125; eye=ndi.binary_dilation((SO>0)|(SL>0),iterations=int(.55*PPM)); dk&=~eye; mth=ndi.binary_dilation(ST>0,iterations=int(.3*PPM)); dk&=~mth
if NM=="her" and False: dk&=~((np.abs(X)<6)&(Z<-5)&(Z>-9.3))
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
b=Q["B"]; kp=np.isin(l,[3,4,5,6]); l[(b>0)&~kp&((l!=2)|(C[m][:,2]>-11))]=1; l[(b<=0)&~kp&(l==1)]=0;Q={k:np.nan_to_num(q,nan=-9.) for k,q in Q.items()}
l[Q["T"]>0]=2; l[Q["L"]>0]=1; o=Q["O"]>0; l[o]=2; l[o&(Q["I"]>0)]=1; l[o&(Q["I"]>0)&(Q["C"]>0)]=2; L[m]=l
pr=np.zeros(len(m),bool)
for k in "OICLT": pr|=Q[k]>-.25
prot[m[pr]]=True; A=np.linalg.norm(np.cross(V[F[:,1]]-V[F[:,0]],V[F[:,2]]-V[F[:,0]]),axis=1)/2
for k in "OICLBT": print(k,A[m[Q[k]>0]].sum().round(1),end="  ")
np.savez(sys.argv[3],v=V,f=F.astype(np.int32),l=L,frgb=rgb,protect=prot,parent=np.arange(len(F))); print("faces",len(F))
