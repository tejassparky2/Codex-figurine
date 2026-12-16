"""h1_hair.py IN OUT REACH : his hairline onto the sculpted crease under the curls (clay_snap), then a smooth cut (edge_cut, no pins).  Zone = skin/black edges on the forehead and temples above the glasses."""
import sys; sys.path[:0]=["../../scripts/auto","../../scripts","../..","../../scripts/qa"]
import numpy as np, clay_snap as CS, edge_cut as EC, trimesh, json
z=dict(np.load(sys.argv[1])); V=z["v"].astype(float); F=z["f"].astype(np.int64); L=z["l"].astype(np.int64); C=V[F].mean(1); R=float(sys.argv[3])
fr=json.load(open("color_r1/work/frames.json"))["groom"]; q=C-np.array(fr["origin"]); u=q@np.array(fr["up"]); n=q@np.array(fr["normal"]); r=q@np.array(fr["right"])
free=(u>8.5)&(n>-16)&np.isin(L,(0,1))&~z["cap"].astype(bool); print("free",free.sum())
L1,rep=CS.snap_region(V,F,L,free,reach=R,sigma=0.15,k0=0.4,stay=0.35,mu=0.1,pairs={(0,1)},min_valley=0.0,min_gain=-1,skeleton=0.0)
A=np.linalg.norm(np.cross(V[F[:,1]]-V[F[:,0]],V[F[:,2]]-V[F[:,0]]),axis=1)/2; print("skin->black",A[(L==0)&(L1==1)].sum().round(1),"black->skin",A[(L==1)&(L1==0)].sum().round(1))
from scipy.sparse import coo_matrix; from scipy.sparse.csgraph import connected_components
e=np.sort(np.r_[F[:,[0,1]],F[:,[1,2]],F[:,[2,0]]],1); fi=np.tile(np.arange(len(F)),3); s=np.lexsort((e[:,1],e[:,0])); e=e[s]; fi=fi[s]; m=(e[1:]==e[:-1]).all(1); a,b=fi[:-1][m],fi[1:][m]
sm=L1[a]==L1[b]; cc=connected_components(coo_matrix((np.ones(sm.sum()),(a[sm],b[sm])),shape=(len(F),)*2),directed=False)[1]; ar=np.bincount(cc,A); q=free&(ar[cc]<1.0); print("islands flipped",A[q].sum().round(2)); L1[q]=1-L1[q]
par=np.arange(len(F)); V2,F2,L2=V,F,L1
for sg,dr in ((0.6,0.45),(0.3,0.2)):
    V2,F2,L2,p=EC.cut_region(V2,F2,L2,free[par],sigma=sg,drift=dr,band=max(0.8,2.6*sg),crease_deg=181.0,valley_k0=0); par=par[p]
for k in z:
    if k not in("v","f","l") and len(z[k])==len(F): z[k]=z[k][par]
z["v"],z["f"],z["l"]=V2,F2,L2.astype(z["l"].dtype); np.savez(sys.argv[2],**z); T=trimesh.Trimesh(V2,F2,process=False); print(len(F),"->",len(F2),T.is_watertight,T.body_count)
