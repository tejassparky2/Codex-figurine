"""truth per face of MESH.npz (experiments only; never read by the tool): p2_truth.py MESH.npz OUT.npz TRUTH.npz..."""
import numpy as np, sys
R="C:/Users/tejas/Documents/figurines"; sys.path[:0]=[R+"/scripts/qa",R+"/scripts"]
import partmap_score as S
from scipy.spatial import cKDTree
z=np.load(sys.argv[1]); V=z["v"].astype(float); F=z["f"].astype(np.int64)
Vt,Ft,Lt,keep=S.load_truth(sys.argv[3:],[("brush_gold",6)])
C=V[F].mean(1); Ct=Vt[Ft].mean(1); ti=np.flatnonzero(keep); d,i=cKDTree(Ct[ti]).query(C,workers=-1)
np.savez(sys.argv[2],truth=Lt[ti][i].astype(np.int16),ok=d<0.6); print("ok share",(d<0.6).mean(),np.bincount(Lt[ti][i]))
