"""left man's glasses, after s1_glasses (owner 2026-12-17: "strong, should not snap"): (1) outer side rims 0.45 -> ~1.05 mm wide,
grown OUTWARD (lens opening kept) and 2.7 mm deep; (2) solid web arm -> head on dad's side, coloured by what is seen behind it.
s2_rims.py g3.npz OUT.npz [WIDTH] [DEPTH]"""
import sys, numpy as np
from scipy import ndimage
R="C:/Users/tejas/Documents/figurines"; sys.path[:0]=[R+"/scripts",R+"/projects/couple_green_saree/color_v8/ready/glasses"]
import raycam, fragile_fix as FX
z=np.load(sys.argv[1]); V,F,L=z["v"],z["f"].astype(np.int64),z["l"].astype(np.int64).copy()
W=float(sys.argv[3]) if len(sys.argv)>3 else 1.05; D=float(sys.argv[4]) if len(sys.argv)>4 else 2.7
def cast(s,p,d):
    r=s.run(p.astype(np.float32),np.repeat(np.float32([d]),len(p),0),output=1); return r["geomID"]>=0,r["tfar"].astype(float),r["primID"].astype(np.int64)
s0=raycam.scene_of(V,F); V0,F0,L0=V,F,L.copy()
RY=(np.array([1.,0,0]),np.array([0,0,1.]),np.array([0,1.,0]))
# name, centre x z, knots: angle, width share 0..1 (0 = as it is), depth mm
for nm,cx,cz,kn in (("dad side",-18.9,127.1,((-88,0,2.0),(-74,.12,2.3),(-45,1,2.5),(8,1,2.5),(24,.55,2.9),(40,.3,3.4),(58,.3,3.4),(72,.2,3.4),(82,0,3.))),
                    ("dad side, nose corner",-18.9,127.1,((98,0,3.),(108,.2,3.4),(125,.45,3.3),(142,.45,3.1),(156,.1,2.8),(162,0,2.4))),
                    ("ear side, nose corner",-31.5,129.0,((6,0,2.4),(14,.2,2.8),(26,.5,3.1),(42,.45,3.4),(56,.2,3.4),(66,0,3.))),
                    ("ear side",-31.5,129.0,((82,0,3.),(92,.25,3.4),(108,.3,3.4),(122,.25,3.2),(146,.8,2.6),(160,1,2.5),(215,1,2.5),(240,.35,2.4),(258,0,2.0)))):
    ka,kw,kd=np.array(kn,float).T; th=np.arange(ka[0]-6,ka[-1]+7,1.); t=np.radians(th); rr=np.arange(1.5,8.5,.02); ri=np.full(len(th),np.nan); ro=ri.copy(); yf=ri.copy(); G=lambda q,s: ndimage.gaussian_filter1d(q,s,mode="nearest")
    for k,a in enumerate(t):
        P=np.c_[cx+np.cos(a)*rr,np.full(len(rr),-40.),cz+np.sin(a)*rr]; h,d,p=cast(s0,P,[0,1,0]); y=-40+d; pl=-15.6-.21*(-14.5-P[:,0])-.13*(P[:,2]-127)   # rim plane
        m=h&(L0[np.clip(p,0,None)]==1)&(y<pl+1.1)
        if not m.any(): continue
        i=np.flatnonzero(m)[0]; j=i
        while j+1<len(m) and m[j+1]: j+=1
        ri[k],ro[k],yf[k]=rr[i],min(rr[j],rr[i]+1.6),y[i:j+1].min()
    ok=np.isfinite(ri); ri,ro,yf=[np.interp(th,th[ok],ndimage.median_filter(q[ok],5)) for q in (ri,ro,yf)]
    ri,yf=G(ri,2),G(yf,3); dr=np.gradient(ri,t); cs=G(ri/np.hypot(ri,dr),4); wid=G(np.minimum((ro-ri)*cs,1.3),3)
    env=G(np.interp(th,ka,kw),3); dep=G(np.interp(th,ka,kd),3); wt=np.where(wid<W,wid+(W-wid)*env,wid-.1); wt=np.where(env<.03,np.minimum(wt,wid-.1),wt); rn=G(ri+wt/cs,3)
    print(nm,"front width",np.round(wid[6:-6:10],2),"->",np.round(wt[6:-6:10],2))
    VX=.05; FX.VX=VX; X=np.arange(cx-9,cx+9,VX); Z=np.arange(cz-9,cz+9,VX); xx,zz=np.meshgrid(X,Z,indexing="ij"); r=np.hypot(xx-cx,zz-cz); q=np.degrees(np.arctan2(zz-cz,xx-cx)); mid=(ka[0]+ka[-1])/2; q=(q-mid+180)%360-180+mid
    I=lambda f:np.interp(q,th,f); band=(r>=I(ri)+.06)&(r<=I(rn))&(q>=ka[0])&(q<=ka[-1]); band=ndimage.binary_opening(band,iterations=2)
    e=ndimage.distance_transform_edt(band)*VX; rd=.3; off=np.where(e<rd,rd-np.sqrt(np.clip(rd**2-(rd-e)**2,0,None)),0)      # rounded front edge
    y0=I(yf)+.06+off; y1=I(yf)+I(dep); Y=np.arange(yf.min()-.3,(yf+dep).max()+.4,VX)
    fill=band[...,None]&(Y>=y0[...,None])&(Y<=y1[...,None]); Wv,ff=FX._mesh_fill(fill,np.array([X[0],Y[0],Z[0]]),RY,sigma=1.2)
    V,F,L,_=FX._union(V,F,L,{},Wv,ff,9,print); V=np.asarray(V); F=np.asarray(F).astype(np.int64); L=np.asarray(L).astype(np.int64)
    n=np.flatnonzero(L==9); c=V[F[n]].mean(1); qa=np.degrees(np.arctan2(c[:,2]-cz,c[:,0]-cx)); qa=(qa-mid+180)%360-180+mid; L[n]=np.where((c[:,1]>np.interp(qa,th,yf)+1.95)&(c[:,2]>cz+1.5),0,1)      # deep part under the brow = skin, as s1_glasses
# beam: dad's-side arm as tall as its own hinge block all the way, plus a solid joint to the head where the head or black hair hides it
VX=.06; FX.VX=VX; sc=raycam.scene_of(V,F); Y=np.arange(-13.6,-3.0,VX); Z=np.arange(126,131.5,VX); yy,zz=np.meshgrid(Y,Z,indexing="ij"); P=np.c_[np.full(yy.size,-12.2),yy.ravel(),zz.ravel()]; d=[-1,0,0]
h1,t1,p1=cast(sc,P,d); Q=P.copy(); Q[:,0]-=t1+1e-3; h2,t2,_=cast(sc,Q,d)
arm=(h1&h2&(L[np.clip(p1,0,None)]==1)&(t1<2.4)&(t2<2.6)).reshape(yy.shape); arm=ndimage.binary_opening(arm,iterations=3); T1=t1.reshape(yy.shape); T2=t2.reshape(yy.shape)
g=np.flatnonzero(arm.any(1)); g=g[Y[g]<-5]; zc=np.array([Z[arm[i]].mean() for i in g]); x1=np.array([np.median((-12.2-T1)[i][arm[i]]) for i in g]); x2=np.array([np.median((-12.2-T1-T2)[i][arm[i]]) for i in g])
pc=np.polyfit(Y[g],zc,1); po=np.polyfit(Y[g],x1,2); zc=np.polyval(pc,Y); xo=np.polyval(po,Y)-.12; xi=xo-np.interp(Y,Y[g],ndimage.gaussian_filter1d(np.maximum(x1-x2,1.75),5))+.12
HH=.80; X=np.arange(-18.5,-12,VX); YY,ZZ,XX=np.meshgrid(Y,Z,X,indexing="ij",sparse=True); inz=np.abs(ZZ-zc[:,None,None])<=HH
beam=inz&(XX<=xo[:,None,None])&(XX>=xi[:,None,None])&(YY<-3.6)
cand=inz&(XX<xi[:,None,None]+.1)&(YY>-8.4)&(YY<-3.6); i=np.argwhere(cand); pt=np.c_[X[i[:,2]],Y[i[:,0]],Z[i[:,1]]]
hb,_,_=cast(s0,pt,[0,-1,0]); hf,_,pf=cast(s0,pt,[0,1,0]); s35=np.array([np.sin(np.radians(35)),-np.cos(np.radians(35)),0]); good=hb|(hf&(L0[np.clip(pf,0,None)]==1))       # hidden from the front, or black in front of black
hx,tx,_=cast(sc,pt,[-1,0,0]); good&=hx&(tx<3.0); cand[:]=False; cand[tuple(i[good].T)]=True; cand=ndimage.binary_opening(cand,iterations=2)
fill=beam|cand; fill|=ndimage.binary_closing(fill,iterations=3); fill=np.pad(ndimage.binary_dilation(fill,structure=np.array([0,0,0,0,1,1,1,0,0][3:6]).reshape(1,1,3),iterations=5)&(inz&(XX<=xo[:,None,None])),((3,3),(3,3),(0,0))); lb,k=ndimage.label(fill); fill=lb==(1+np.argmax(np.bincount(lb.ravel())[1:]))
print("beam mm3",round(beam.sum()*VX**3,1),"joint mm3",round(cand.sum()*VX**3,1),"joint y",Y[cand.any((1,2))][[0,-1]] if cand.any() else None)
Wv,ff=FX._mesh_fill(fill,np.array([X[0],Y[0]-3*VX,Z[0]-3*VX]),(np.array([0,1.,0]),np.array([0,0,1.]),np.array([1.,0,0])),sigma=1.0)
V,F,L,_=FX._union(V,F,L,{},Wv,ff,1,print)
# ear-side arm: its short free stretch 0.7 mm thicker on the inner side only
V=np.asarray(V); F=np.asarray(F).astype(np.int64); L=np.asarray(L).astype(np.int64); sc=raycam.scene_of(V,F); Y=np.arange(-16.2,-10.4,VX); Z=np.arange(129.5,135.5,VX); yy,zz=np.meshgrid(Y,Z,indexing="ij"); P=np.c_[np.full(yy.size,-60.),yy.ravel(),zz.ravel()]; d=[1,0,0]
h1,t1,p1=cast(sc,P,d); Q=P.copy(); Q[:,0]+=t1+1e-3; h2,t2,_=cast(sc,Q,d); x1=-60+t1
arm=(h1&h2&(L[np.clip(p1,0,None)]==1)&(x1>-39.5)&(x1<-35)&(t2<2.6)).reshape(yy.shape); arm=ndimage.binary_erosion(ndimage.binary_opening(arm,iterations=5),iterations=1); lb,k=ndimage.label(arm); arm=lb==(1+np.argmax(np.bincount(lb.ravel())[1:]))
xi=(x1+t2).reshape(yy.shape); X=np.arange(-39.5,-32,VX); top=np.minimum(xi+.7,-34.45); fill=np.pad(arm[...,None]&(X>=xi[...,None]-.3)&(X<=top[...,None]),((3,3),(3,3),(0,0)))
Wv,ff=FX._mesh_fill(fill,np.array([X[0],Y[0]-3*VX,Z[0]-3*VX]),(np.array([0,1.,0]),np.array([0,0,1.]),np.array([1.,0,0])),sigma=1.0); print("ear-side arm mm2",round(arm.sum()*VX**2,1))
V,F,L,_=FX._union(V,F,L,{},Wv,ff,1,print)
np.savez(sys.argv[2],v=V,f=np.asarray(F).astype(np.int32),l=np.asarray(L).astype(np.int16))
