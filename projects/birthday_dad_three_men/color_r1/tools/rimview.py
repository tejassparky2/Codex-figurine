"""clay of the nose-side rim with a 1 mm grid of the 3D position, from 3 yaws (to trace the rim centre line)."""
import sys, numpy as np, cv2
R="C:/Users/tejas/Documents/figurines"; sys.path[:0]=[R,R+"/scripts"]
from qa_az import render as RD
z=np.load(sys.argv[1]); V=z["v"].astype(float); F=z["f"].astype(np.int64); L=z["l"]; E=RD.EmbreeIds(V,F)
n=np.cross(V[F[:,1]]-V[F[:,0]],V[F[:,2]]-V[F[:,0]]); n/=np.maximum(np.linalg.norm(n,axis=1,keepdims=True),1e-9); C=V[F].mean(1); o=[]
for yw in (0,-30,-60):
    c=np.array([-21.5,-20,125.0]); ids,fr=RD.ortho(E,None,RD.view_dir(yw,0),c,4.5,4.5,180)
    lt=-fr["d"]*.6+fr["u"]*.7-fr["s"]*.4; lt/=np.linalg.norm(lt); g=np.clip(60+190*np.clip(n[np.clip(ids,0,None)]@lt,0,1),0,255); im=np.repeat(g[...,None],3,-1).astype("u1"); im[ids<0]=255
    b=(L[np.clip(ids,0,None)]==1); im[b]=(im[b]*.75+np.array([60,0,0])).astype("u1")
    P=C[np.clip(ids,0,None)]
    for x in np.arange(-25,-17,1.):
        for q in np.arange(121,130,1.):
            d=np.hypot(P[...,0]-x,P[...,2]-q); d[ids<0]=9; i=np.unravel_index(d.argmin(),d.shape)
            if d[i]<.06: cv2.circle(im,(i[1],i[0]),5,(0,160,0),-1); cv2.putText(im,f"{x:.0f},{q:.0f},{P[i][1]:.1f}",(i[1]+6,i[0]-6),0,.5,(200,0,200),1)
    o.append(im)
cv2.imwrite(sys.argv[2],np.hstack(o)[...,::-1])
