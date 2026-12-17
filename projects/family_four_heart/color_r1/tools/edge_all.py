"""smooth every colour edge with the crease pins OFF (registry line 45), protected design faces kept.  edge_all.py IN OUT"""
import sys, numpy as np; from common import *; import edge_cut as EC
z=np.load(sys.argv[1]); V=z["v"].astype(float); F=z["f"].astype(np.int64); L=z["l"].astype(np.int16); prot=z["protect"]; rgb=z["frgb"]; par=np.arange(len(F)); n0=len(F)
for s,dr in ((.3,.28),(.22,.2)):
    V,F,L,p=EC.cut_region(V,F,L,~prot[par],sigma=s,drift=dr,band=max(.8,2.6*s),crease_deg=181.,valley_k0=0); par=par[p]
print("edge_all faces",n0,"->",len(F)); np.savez(sys.argv[2],v=V,f=F.astype(np.int32),l=L.astype(np.int16),frgb=rgb[par],protect=prot[par],parent=par)
