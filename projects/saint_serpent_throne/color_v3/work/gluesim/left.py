import numpy as np, sys
sys.path[:0]=["../tseg2"]
exec(open("fit.py").read().split("cell = lambda")[0].replace('sys.argv[1:5]','["k_saint","k_saint.npz","cobra","../tseg2/f_cobra.npz"]').replace('sys.argv[5:8]','[0,-1,0]').replace('if len(sys.argv) > 8 else ""','if 0 else ""'))
from jlib import rim_points
rz=np.load("../tseg2/rest.npz"); rim=rim_points(rz["v"],rz["f"].astype(np.int64),rz["own"].astype(np.int64),[1],[2]); rt=cKDTree(rim)
def dep(g):
    i=np.flatnonzero(inside(g)); d=np.zeros(len(g)); act=i
    for s in np.arange(.02,.62,.02):
        if not len(act): break
        d[act]=s; act=act[inside(g[act]-Nn[act]*s)]
    return d
out_=[]
for sag in (0,.1,.2):
    g=G+np.where((dz<-.5)[:,None],np.array([0,0,-sag])@za["M"].T,0); d=dep(g); i=np.flatnonzero(d>.04); r=rt.query(g[i])[0]
    c,ix=np.unique(np.floor(g[i]/.25).astype(int),axis=0,return_index=True); rr=r[ix]
    print("sag",sag,"cells >0.04:",len(c),"within .4 / .8 / 1.6 mm of the visible seam:",(rr<.4).mean().round(2),(rr<.8).mean().round(2),(rr<1.6).mean().round(2))
    far=ix[rr>1.6]; 
    if len(far): print("   away from the seam:",np.c_[g[i][far],d[i][far]][:400:40].round(2).tolist())
    j=i[d[i]>.12]; jc=np.unique(np.floor(g[j]/4).astype(int),axis=0,return_counts=True); o=np.argsort(-jc[1])[:10]; print("   >.12 clusters (4 mm boxes):",[(list(map(int,jc[0][k]*4+2)),int(jc[1][k])) for k in o])
    out_.append(np.c_[g[i],d[i],Nn[i]]); np.save(f"left_sag{sag}.npy",out_[-1])
