"""semi-real face in its frame (frames.json): shapes traced on the clay 1 mm grid -> conforming cut -> paint.
f_semi.py her|dog IN OUT.  her: eyes = black almond (squinting smile: opening + lash rows), teeth white, brows black from the texture."""
import sys, numpy as np, cv2; from common import *
from scipy import ndimage as ndi; from scipy.interpolate import splprep, splev
from qa_az import render as RD; from pipeline.conforming_cut import split
NM=sys.argv[1]; PPM=60; CX,CZ,HALF={"her":(4.,-1.,13.),"dog":(0.,3.,12.)}[NM]
D=dict(her=dict(
  K0=[[(-3.55,1.85),(-2.6,2.35),(-2.2,2.9),(-1.1,3.7),(0,3.95),(1.1,4.17),(1.7,4.1),(2.15,3.6),(2.1,3.45),(1.67,3.62),(0.91,3.52),(0.04,3.14),(-0.83,2.71),(-1.7,2.27),(-2.57,1.95),(-3.43,1.7)],
     [(7.4,4.45),(7.8,4.75),(8.46,5.12),(9.11,5.55),(9.76,5.88),(10.41,6.05),(11.07,6.08),(11.45,5.9),(11.2,5.6),(10.6,5.1),(9.98,4.7),(9.2,4.45),(8.4,4.3),(7.7,4.25)]],
  K=[],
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
if NM=="her":   # r2 EYES (owner 2026-12-19 "where is eyes"): PROVEN C3 semi-real: white = the sculpted opening (depth recess between the lid ridges),
    # iris dark, clipped by the lids, d = 0.45 W, centred (straight gaze, same both eyes), lash = 0.42 mm band above the upper lid, inner 12 % bare, nothing on the lower lid
    yy=np.where(ok,y,np.nan); base=ndi.gaussian_filter(np.nan_to_num(yy,nan=float(np.nanmean(yy))),.6*PPM); dep=yy-base
    EY=[dict(loose=[(-2.8,1.95),(-2,2.25),(-1,2.7),(0,3.25),(1,3.45),(1.7,3.45),(2.0,3.2),(2.0,2.6),(1.5,2.0),(1,1.85),(0,1.8),(-1,1.85),(-2,1.95)],inner=+1),
        dict(loose=[(7.7,4.55),(8.5,4.95),(9.2,5.2),(9.8,5.5),(10.3,5.6),(10.7,5.5),(10.7,5.1),(10.2,4.75),(9.5,4.4),(8.7,4.35),(8,4.4)],inner=-1)]
    dk2=np.ones((int(.2*PPM),)*2,bool); OP=[]
    for e in EY:
        m=np.zeros((n,n),"u1"); P=np.array(e["loose"]); cv2.fillPoly(m,[np.c_[(P[:,0]-CX+HALF)*PPM,(CZ+HALF-P[:,1])*PPM].round().astype(np.int32)],1)
        m=(m>0)&ok&(dep>.03); lab,nl=ndi.label(m); m=lab==(np.argmax(np.bincount(lab[lab>0]))) ; m=ndi.binary_fill_holes(ndi.binary_closing(m,dk2)); m=sm(m,.05)>0; OP.append(m)
    # sculpted opening with SMOOTH lids: top / bottom of the depth opening fitted per column (deg 2), lash along the fitted upper lid out to the clay outer corner
    XO=[(-3.45,1.85),(11.0,5.75)]; xs=CX-HALF+(np.arange(n)+.5)/PPM; zs=CZ+HALF-(np.arange(n)+.5)/PPM; XX,ZZ=np.meshgrid(xs,zs)
    WH=np.zeros((n,n),bool); IR=np.zeros((n,n),bool); LA=np.zeros((n,n),bool); RZ=None
    for m,e,xo in zip(OP,EY,XO):
        c=np.flatnonzero(m.any(0)); x=xs[c]; tz=np.array([zs[np.flatnonzero(m[:,j])[0]] for j in c]); bz=np.array([zs[np.flatnonzero(m[:,j])[-1]] for j in c])
        pt=np.polyfit(x,tz,2); pb=np.polyfit(x,bz,2); x0,x1=x.min(),x.max(); Wi=x1-x0; RZ=RZ or .225*Wi
        UP=np.polyval(pt,XX); LO=np.polyval(pb,XX); alm=(XX>=x0)&(XX<=x1)&(ZZ<=UP)&(ZZ>=LO); WH|=alm
        xm=(x0+x1)/2; zm=(np.polyval(pt,xm)+np.polyval(pb,xm))/2; IR|=alm&(((XX-xm)/(.225*Wi))**2+((ZZ-zm)/RZ)**2<1)
        (xo,zo)=xo; pl=np.polyfit(np.r_[x,xo],np.r_[tz,zo],2,w=np.r_[np.ones(len(x)),np.sqrt(len(x))*3])   # lash curve: the upper lid AND the clay outer corner, one smooth arc
        LUP=np.polyval(pl,XX)
        xin=x1 if e["inner"]>0 else x0; t=(XX-xin)/(xo-xin)            # 0 at the inner end, 1 at the clay outer corner
        LA|=(t>.12)&(t<=1)&(ZZ>=np.where((XX>=x0)&(XX<=x1),np.minimum(UP,LUP),LUP))&(ZZ<LUP+.42)
        print("eye W %.2f (lash to %.2f), H %.2f mm, iris %.2f x %.2f mm, fit rms top %.3f bot %.3f"%(Wi,xo,(np.polyval(pt,x)-np.polyval(pb,x)).max(),.45*Wi,2*RZ,np.std(tz-np.polyval(pt,x)),np.std(bz-np.polyval(pb,x))))
    LA=sm(LA,.03)>0; LA&=~WH
    im=cv2.applyColorMap((np.clip((np.nan_to_num(dep)+.25)/.5,0,1)*255).astype(np.uint8),cv2.COLORMAP_BONE); im[WH]=(240,240,240); im[IR]=(30,30,30); im[LA]=(0,0,200)
    cv2.imwrite(W+"look/eye_design.png",im); np.savez_compressed(W+"eye_masks.npz",WH=WH,IR=IR,LA=LA,yn=yn)
    ez=np.zeros((n,n),bool)
    for m in OP: ez|=m
    ez=ndi.binary_dilation(ez,iterations=int(1.6*PPM)); S["R"]=(sm(ez,.02),2.5,0)        # reset old eye black/white to skin first (brows untouched: outside)
    S["E"]=(sm(WH,.02),2.5,2); S["I"]=(sm(IR&WH,.02),2.5,1); S["L"]=(sm(LA,.02),2.5,1)
if NM=="her" and __import__("os").environ.get("SCULPT"):   # r3 (owner 2026-12-19 "make her eyes eyebrows everything follow sculpt"): lash / white /
    # iris / brows = pieces of the clay relief from s_masks.py (work/s_masks.npz); order: reset ring, teeth, brows, white, iris, lash
    q=np.load(W+"s_masks.npz"); xs_,zs_=q["xs"],q["zs"]; P2=float(q["PPM"])
    ix=np.round((X-xs_[0])*P2).astype(int); iz=np.round((zs_[0]-Z)*P2).astype(int); ins=(ix>=0)&(ix<len(xs_))&(iz>=0)&(iz<len(zs_))
    g=lambda k:ins&q[k][np.clip(iz,0,len(zs_)-1),np.clip(ix,0,len(xs_)-1)]
    WH=g("whiteL")|g("whiteR"); IR=g("irisL")|g("irisR"); LA=g("lashL")|g("lashR"); BR=g("browL")|g("browR")
    ez=ndi.binary_dilation(WH|LA,iterations=int(1.6*PPM))|ndi.binary_dilation(BR,iterations=int(.6*PPM))
    S2={"R":(sm(ez,.02),2.5,0)}
    if "W" in S: S2["W"]=S["W"]
    S2.update(B=(sm(BR,.03),1.2,1),E=(sm(WH,.02),2.5,2),I=(sm(IR&WH,.02),2.5,1),L=(sm(LA,.02),2.5,1)); S=S2
    print("sculpt masks mm2",{k:round(v.sum()/PPM**2,2) for k,v in dict(WH=WH,IR=IR,LA=LA,BR=BR).items()})
def samp(s,P,dep):
    c=[(CZ+HALF-P[:,2])*PPM-.5,(P[:,0]-CX+HALF)*PPM-.5]; v=ndi.map_coordinates(s,c,order=1,cval=np.nan); v[P[:,1]>ndi.map_coordinates(yn,c,order=0,cval=-99)+dep]=np.nan; return v
box=lambda P:(np.abs(P[:,0]-CX)<HALF-.2)&(np.abs(P[:,2]-CZ)<HALF-.2)&(P[:,1]<9)
for k,(s,dep,col) in S.items():
    sv=np.full(len(V),np.nan); m=box(V); t=samp(s,V[m],dep); t[np.abs(t)>.4]=np.nan; sv[m]=t; V,F,(L,rgb,prot),*_=split(V,F,sv,[L,rgb,prot])
C=V[F].mean(1); m=np.flatnonzero(box(C)); A=np.linalg.norm(np.cross(V[F[:,1]]-V[F[:,0]],V[F[:,2]]-V[F[:,0]]),axis=1)/2
for k,(s,dep,col) in S.items():
    q=np.nan_to_num(samp(s,C[m],dep),nan=-9.); sel=m[q>0]
    if k=="R": sel=sel[np.isin(L[sel],[1,2])]
    L[sel]=col; prot[m[q>-.25]]=True; print(k,"->",N[col],A[sel].sum().round(2),"mm2")
    if k=="W": inW=np.zeros(len(F),bool); inW[sel]=True
if "W" in S:
    st=np.zeros(len(F),bool); st[m]=True; st&=(L==2)&~inW&(np.abs(C[:,0]-6)<5)&(C[:,2]<-3)&(C[:,2]>-9); L[st]=0; print("stray white near the mouth -> skin",A[st].sum().round(2))
np.savez(sys.argv[3],v=V,f=F.astype(np.int32),l=L,frgb=rgb,protect=prot); print("faces",len(F))
