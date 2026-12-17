"""each piece only carries its own colours: crumbs of a neighbour's colour at the seam -> nearest own colour; hidden glue faces -> the colour
that is cheapest for the pauses (nearest own colour on the outer skin).  s4_own.py IN_DIR OUT_DIR"""
import sys, numpy as np; sys.path.insert(0,"scripts"); from scipy.spatial import cKDTree; import meshops
from scipy.sparse import coo_matrix; from scipy.sparse.csgraph import connected_components
N=["skin","black","white","brown","orange","red","blue","beige","denim","grey","pink"]; OWN=dict(boy="skin black white orange blue grey",dad="skin black white brown grey",mom="skin black white red beige",girl="skin black white denim pink")
for n,o in OWN.items():
    z=np.load(f"{sys.argv[1]}/{n}.npz"); v=z["v"].astype(float); f=z["f"].astype(np.int64); l=z["l"].astype(int).copy(); cap=z["cap"].astype(bool); ok=np.isin(l,[N.index(q) for q in o.split()]); c=v[f].mean(1); _,A=meshops.face_normals_areas(v,f)
    for k in np.unique(l[~ok]): m=(l==k)&~cap; print(n,N[k],"-> own colours",A[m].sum().round(2),"mm2 visible at",c[m].min(0).round(1) if m.any() else "-",c[m].max(0).round(1) if m.any() else "-")
    g=ok&~cap; ok&=~cap; l[~ok]=l[g][cKDTree(c[g]).query(c[~ok])[1]]
    fa,fb,ev=meshops.face_adjacency(f,len(v))
    for it in range(3):                                    # islands under 0.3 mm2 -> the colour round them
        s=l[fa]==l[fb]; k,cc=connected_components(coo_matrix((np.ones(s.sum()),(fa[s],fb[s])),shape=(len(f),)*2),directed=False); a=np.bincount(cc,A,k); e=~s; B=np.zeros((k,11)); L=np.linalg.norm(v[ev[e,0]]-v[ev[e,1]],axis=1); np.add.at(B,(cc[fa[e]],l[fb[e]]),L); np.add.at(B,(cc[fb[e]],l[fa[e]]),L); m=a[cc]<.3; print("  ",n,"islands <0.3 mm2:",(a<.3).sum(),a[a<.3].sum().round(2)); l[m]=B.argmax(1)[cc][m]
    np.savez(f"{sys.argv[2]}/{n}.npz",v=z["v"],f=z["f"],l=l.astype(np.int16),cap=cap)
