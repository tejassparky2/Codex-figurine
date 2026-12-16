"""Upright saint files: visible (outer) faces within 0.4 mm of a sliced support move, split by how they face (down / side / up) and grouped
in areas; picture = clay front + under views with touched faces red (down), magenta (side), blue (up).
usage: marks_up.py PART.npz SLICE_DIR OUT_PREFIX [BLOCK.npy]"""
import sys, json, numpy as np
sys.path[:0]=["scripts","projects/couple_bust_glasses_saree/color_r1/tools"]
import meshops, fragile_gate as fg
from pathlib import Path
from scipy.spatial import cKDTree
z=np.load(sys.argv[1]); v=z["v"].astype(float); f=z["f"].astype(np.int64); l=z["l"]; n,a=meshops.face_normals_areas(v,f); cap=z["cap"].astype(bool)|z["base"].astype(bool); c=v[f].mean(1)
conv=fg.gcode_to_model(sys.argv[2],v); P=[]; 
for t,zc,p in fg.parse_gcode(Path(sys.argv[2])/"plate_1.gcode"):
    if t.lower().startswith("support"): P.append(conv(np.c_[np.array(p[1:]),np.full(len(p)-1,zc)]))
P=np.vstack(P); hit=(cKDTree(P).query(c,distance_upper_bound=0.4)[0]<0.4)&~cap
dn=hit&(n[:,2]<-.5); up=hit&(n[:,2]>.3); sd=hit&~dn&~up; fr=n[:,1]<-.2
print('visible touched mm2: down %.0f side %.0f up %.0f | facing front: down %.0f side %.0f up %.0f'%tuple(a[m].sum() for m in (dn,sd,up,dn&fr,sd&fr,up&fr)))
for nm,m in(('down',dn),('side',sd),('up',up)):
    k=np.round(c[m]/8).astype(int); q,i=np.unique(k,axis=0,return_inverse=True); i=i.ravel(); s=np.bincount(i,a[m])
    for j in np.argsort(-s)[:10]:
        w=i==j; print('  %-4s %5.1f mm2 at %s front %.0f%% labels %s'%(nm,s[j],(q[j]*8).tolist(),100*a[m][w][fr[m][w]].sum()/s[j],{int(x):round(float(a[m][w][l[m][w]==x].sum()),1) for x in np.unique(l[m][w])}))
np.savez_compressed(sys.argv[3]+'.npz',dn=dn,sd=sd,up=up)
L2=l.astype(np.int64).copy(); L2[dn]=20; L2[sd]=21; L2[up]=22; np.savez(sys.argv[3]+'_paint.npz',v=v,f=f,l=L2)
