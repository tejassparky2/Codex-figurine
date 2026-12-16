"""left man's glasses, after deepen_frame: (1) joins deeper than the slim rim depth -> skin; (2) arms thicker on the inner side only.
s1_glasses.py p2.npz(orig) g2.npz(deepened, 'orig' = face id or -1) OUT"""
import sys, numpy as np
from scipy import ndimage
R="C:/Users/tejas/Documents/figurines"; sys.path[:0]=[R+"/scripts",R+"/projects/couple_green_saree/color_v8/ready/glasses"]
import raycam, fragile_fix as FX
z0=np.load(sys.argv[1]); V0,F0=z0["v"],z0["f"].astype(np.int64); s0=raycam.scene_of(V0,F0)
z=np.load(sys.argv[2]); V,F,L,og=z["v"],z["f"].astype(np.int64),z["l"].astype(np.int64).copy(),z["orig"]
def cast(s,p,d):
    r=s.run(p.astype(np.float32),np.repeat(np.float32([d]),len(p),0),output=1); return r["geomID"]>=0,r["tfar"].astype(float),r["primID"].astype(np.int64)
c=V[F].mean(1); n=np.flatnonzero(og<0); p=c[n].copy(); p[:,1]=-60; h,t,_=cast(s0,p,[0,1,0]); deep=c[n,1]-(t-60)
m=n[deep>2.1]; L[m]=0; print("new faces",len(n),"skin join",len(m))
sc=raycam.scene_of(V,F); VX=.06
for nm,x0,sg,y0,y1,z0_,z1_,xa,xb in (("left",-60,1,-17,-7,130.5,135,-39.5,-35.4),("right",-12.8,-1,-13.5,-7,127,131,-14.2,-12.9)):
    TH=1.6 if nm=="left" else 1.7; Y=np.arange(y0,y1,VX); Z=np.arange(z0_,z1_,VX); yy,zz=np.meshgrid(Y,Z,indexing="ij"); P=np.c_[np.full(yy.size,float(x0)),yy.ravel(),zz.ravel()]; d=[sg,0,0]
    h1,t1,p1=cast(sc,P,d); Q=P.copy(); Q[:,0]+=sg*(t1+1e-3); h2,t2,_=cast(sc,Q,d); Q[:,0]+=sg*(t2+1e-3); h3,t3,_=cast(sc,Q,d)
    x1=P[:,0]+sg*t1; arm=h1&h2&(L[np.clip(p1,0,None)]==1)&(x1>xa)&(x1<xb)&(t2<1.55)
    arm=ndimage.binary_erosion(ndimage.binary_opening(arm.reshape(yy.shape),iterations=6),iterations=2).ravel()      # 0.12 mm inside the arm's own side outline
    gap=np.where(h3,t3,9.); want=np.maximum(TH-t2,0); joins=gap<want+.5; add=np.where(joins,gap+.3,want)
    add=np.where(arm,add,0); G=lambda q:ndimage.gaussian_filter(q.reshape(yy.shape),4).ravel(); add=np.where(arm,G(add)/np.maximum(G(arm.astype(float)),1e-6),0)
    a0=t1+t2-.2; a1=t1+t2+add; lo,hi=a0[arm].min()-4*VX,a1[arm].max()+4*VX; X=np.arange(lo,hi,VX)
    fill=(arm[:,None]&(X[None]>=a0[:,None])&(X[None]<=a1[:,None])).reshape(*yy.shape,len(X)); fill=np.pad(fill,((3,3),(3,3),(0,0)))
    Wv,ff=FX._mesh_fill(fill,np.array([x0+sg*lo,y0-3*VX,z0_-3*VX]),(np.array([0,1.,0]),np.array([0,0,1.]),np.array([sg*1.,0,0])))
    print(nm,"arm mm2",round(arm.sum()*VX**2,1),"thick",round(float(np.median(t2[arm])),2),"->",round(float(np.median((t2+add)[arm])),2),"joined",round(float((joins&arm).sum()/arm.sum()),2))
    V,F,L,_=FX._union(V,F,L,{},Wv,ff,1,print); sc=raycam.scene_of(V,F); V=np.asarray(V); F=np.asarray(F).astype(np.int64); L=np.asarray(L)
np.savez(sys.argv[3],v=V,f=F.astype(np.int32),l=L.astype(np.int16))
