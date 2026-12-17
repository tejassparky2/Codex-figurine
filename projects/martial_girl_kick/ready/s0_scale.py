"""final npz -> 180 mm, standing on z = 0.  s0_scale.py IN OUT H"""
import sys, numpy as np
z=np.load(sys.argv[1]); v=z["v"].astype(float); k=float(sys.argv[3])/np.ptp(v[:,2]); v*=k; v[:,2]-=v[:,2].min(); np.savez(sys.argv[2],v=v,f=z["f"],l=z["l"],frgb=z["frgb"]); print("scale",round(k,5),"size",np.ptp(v,0).round(1))
F=z["f"]; C=v[F].mean(1); n=np.cross(v[F[:,1]]-v[F[:,0]],v[F[:,2]]-v[F[:,0]]); A=np.linalg.norm(n,axis=1)/2
for c in (.4,.8,1.2,1.6,2,2.4,2.8,3.2):
    m=C[:,2]<c; h=m&(C[:,0]<0); f=m&(C[:,0]>0); nz=-n[:,2]/2; print("cut",c,"hand mm2",nz[h].sum().round(),"foot mm2",nz[f].sum().round())
