"""glued group: glue face visible from the front (mm2) with the parts at their place and with a 0.3 mm joint; picture of the seams.  seam.py SUFFIX OUTPREFIX"""
import sys; sys.path.insert(0,"leak"); from tr import *
N=["boy","dad","mom","girl"]; suf,out=sys.argv[1:3]
for tag,dx in (("glued",[0,0,0,0]),("gap03",[-.3,0,.3,.6])):
    V,F,L,K,P=[],[],[],[],[]; o=0
    for i,n in enumerate(N):
        z=np.load(suf.replace("NAME",n)); v=z["v"].astype(float)+[dx[i],0,0]; V.append(v); F.append(z["f"].astype(np.int64)+o); o+=len(v); L.append(z["l"]); K.append(z["cap"]>0); P.append(np.full(len(z["f"]),i))
    V,F,L,K,P=map(np.concatenate,(V,F,L,K,P)); np.savez(f"leak/{out}_{tag}.npz",v=V,f=F.astype(np.int32),l=L.astype(np.int16),cap=K.astype(np.uint8),part=P)
    S=RD.EmbreeIds(V,F); c=(V.min(0)+V.max(0))/2; hw=80; ppm=12
    for yaw in (0,-20,20,-35,35):
        ids,f=RD.ortho(S,None,RD.view_dir(yaw,0),c,hw,hw,ppm); ok=ids>=0; i0=np.clip(ids,0,None); cap=ok&K[i0]; lb,n=ndi.label(cap,np.ones((3,3))); ar=np.bincount(lb.ravel())/ppm**2; s=[]
        for k in np.argsort(-ar[1:])[:6]+1 if n else []:
            if ar[k]<.05: continue
            q=ids[lb==k]; x=V[F[q]].mean(1).mean(0); s.append(f"{N[P[q[0]]]} {ar[k]:.2f} at {x.round(1).tolist()} lab {np.bincount(L[q]).argmax()}")
        print(tag,"yaw",yaw,"glue visible mm2",round(float(cap.sum()/ppm**2),2),"|"," ; ".join(s))
