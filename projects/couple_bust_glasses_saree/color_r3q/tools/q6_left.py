"""q6_left.py IN OUT : her left hairline + sideburn (faces the viewer): the small saw-teeth of the hair / skin edge smoothed with the shared edge_cut tool."""
import sys; sys.path[:0]=["scripts","scripts/auto","."]; import numpy as np; import edge_cut as EC; from scipy.spatial import cKDTree
z=np.load(sys.argv[1]); V=z["v"].astype(float); F=z["f"].astype(np.int64); L=z["l"].astype(np.int16).copy(); C=V[F].mean(1); box=(C[:,0]>13)&(C[:,0]<34)&(C[:,1]<-8)&(C[:,2]>81)&(C[:,2]<105); free=box&np.isin(L,(0,1))&~((C[:,0]<17.5)&(C[:,2]<95.5))
for _ in range(2): V,F,L,par=EC.cut_region(V,F,L,free,sigma=.3,drift=.45,pairs=[(0,1)],crease_deg=181,valley_k0=0); free=free[par]; cap=(cap if _ else z["cap"])[par]; bg=(bg if _ else z["brush_gold"])[par]
e=np.sort(np.r_[F[:,[0,1]],F[:,[1,2]],F[:,[2,0]]],1); k=np.unique(e[:,0]*(len(V)+1)+e[:,1],return_counts=True)[1]; print("edges not shared by 2:",(k!=2).sum(),"faces",len(F))
np.savez(sys.argv[2],v=V.astype(z["v"].dtype),f=F.astype(z["f"].dtype),l=L.astype(z["l"].dtype),cap=cap,brush_gold=bg)
