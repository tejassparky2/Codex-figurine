import sys
from pathlib import Path
import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
ROOT=Path(__file__).resolve().parents[3];sys.path.insert(0,str(ROOT/'scripts'))
import mesh3mf,meshutil
t=mesh3mf.read_3mf(ROOT/'projects/traditional_couple_150mm/models/traditional_couple_150mm_6color.3mf')
v,f,ci=t.mesh.vertices,t.mesh.triangles,t.mesh.face_color_index
c=v[f].mean(1); ar=meshutil.face_areas(v,f); adj=meshutil.face_adjacency(f)
for k in [0,2]:
    sel=np.flatnonzero(ci==k); mask=(ci[adj[:,0]]==k)&(ci[adj[:,1]]==k)
    inv=np.full(len(f),-1);inv[sel]=np.arange(len(sel));e=inv[adj[mask]]
    a=coo_matrix((np.ones(len(e)),(e[:,0],e[:,1])),shape=(len(sel),len(sel))).tocsr()
    n,lab=connected_components(a,directed=False)
    print('COLOR',k)
    for j in np.argsort(np.bincount(lab,weights=ar[sel]))[::-1][:25]:
        ix=sel[lab==j]
        print('component',j,'area',round(ar[ix].sum(),2),'min',np.round(c[ix].min(0),2),'max',np.round(c[ix].max(0),2),'center',np.round(np.average(c[ix],axis=0,weights=ar[ix]),2))
