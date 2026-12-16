"""n3_finish.py: colour changes allowed only inside each eye's own box; everything outside = the r3m label of the nearest old face. Report."""
import sys; sys.path[:0]=["color_r3m/tools","../.."]
import numpy as np, trimesh
from scipy.spatial import cKDTree
for who,src,old,bx in (("groom","color_r3n/work/g2.npz","color_r3m/parts/groom.npz",(3.6,1.75)),("bride","color_r3n/work/b3.npz","color_r3m/parts/bride.npz",(4.2,2.6))):
    z=dict(np.load(src)); o=np.load(old); V,F,L=z["v"].astype(float),z["f"].astype(np.int64),z["l"].astype(int).copy(); Vo,Fo,Lo=o["v"].astype(float),o["f"].astype(np.int64),o["l"].astype(int)
    C=V[F].mean(1); d,i=cKDTree(Vo[Fo].mean(1)).query(C); A=np.linalg.norm(np.cross(V[F[:,1]]-V[F[:,0]],V[F[:,2]]-V[F[:,0]]),axis=1)/2; inb=np.zeros(len(F),bool)
    for k in "lr":
        t=np.load(f"color_r3n/work/tr_{who}_{k}.npz"); q=C-t["eye"]; x=q@t["R"]-t["outline"][:,0].mean(); y=q@t["U"]-t["outline"][:,1].mean(); inb|=(np.abs(x)<bx[0])&(np.abs(y)<bx[1])&(np.abs(q@t["N"])<4)
    ch=(L!=Lo[i])&~inb; print(who,"label changes outside the eyes: mm2",A[ch].sum().round(3),"n",ch.sum(),C[ch].mean(0).round(1) if ch.any() else ""); L[ch]=Lo[i][ch]
    mv=d>0.02; print("  faces off the old surface by >0.02 mm outside eye boxes:",int((mv&~inb).sum())," gold mm2",A[z["brush_gold"].astype(bool)].sum().round(1))
    # crumbs: pieces < 0.05 mm2 inside the eye boxes take the neighbour's colour
    e=np.sort(np.r_[F[:,[0,1]],F[:,[1,2]],F[:,[2,0]]],1); fi=np.tile(np.arange(len(F)),3); s=np.lexsort((e[:,1],e[:,0])); e=e[s]; fi=fi[s]; m=(e[1:]==e[:-1]).all(1); a,b=fi[:-1][m],fi[1:][m]
    import scipy.sparse as S; from scipy.sparse.csgraph import connected_components as cc
    for _ in range(3):
        sm=L[a]==L[b]; c=cc(S.coo_matrix((np.ones(sm.sum()),(a[sm],b[sm])),shape=(len(F),)*2),directed=False)[1]; ar=np.bincount(c,A); bad=(ar[c]<0.05)&inb
        k=bad[a]&~bad[b]; L[a[k]]=L[b[k]]; k=bad[b]&~bad[a]; L[b[k]]=L[a[k]]; print("  crumbs",int(bad.sum()))
    z["l"]=L.astype(o["l"].dtype); z.pop("eye"); np.savez(f"color_r3n/parts/{who}.npz",**z); t=trimesh.Trimesh(V,F,process=False); print("  ",who,len(F),"faces, watertight",t.is_watertight,t.body_count)
