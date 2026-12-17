"""smooth every colour edge with the crease pins OFF (registry line 45), protected design faces kept.  edge_all.py IN OUT"""
import sys, numpy as np; from common import *; import edge_cut as EC
z=np.load(sys.argv[1]); V=z["v"].astype(float); F=z["f"].astype(np.int64); L=z["l"].astype(np.int16); prot=z["protect"]; rgb=z["frgb"]; C_=V[F].mean(1); X_=np.abs(C_[:,0]); prot=prot&~((((C_[:,0]<0)&(abs(X_-12.5)<1.8))|((C_[:,0]>0)&(abs(X_-15.5)<1.8)))&(C_[:,2]>4.6)&(C_[:,2]<10.5)&(C_[:,1]<10)); par=np.arange(len(F)); n0=len(F)
for s,dr in ((.3,.28),(.22,.2)):
    V,F,L,p=EC.cut_region(V,F,L,~prot[par],sigma=s,drift=dr,band=max(.8,2.6*s),crease_deg=181.,valley_k0=0); par=par[p]
print("edge_all faces",n0,"->",len(F)); np.savez(sys.argv[2],v=V,f=F.astype(np.int32),l=L.astype(np.int16),frgb=rgb[par],protect=prot[par],parent=par)
