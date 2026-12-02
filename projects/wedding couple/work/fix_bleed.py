"""Reassign colour islands that are enclosed by a single other colour.

Tripo's texture bleeds the groom's maroon turban onto the bride's hair: a
reddish-brown band (#6B2F17 in the texture, genuinely that colour, not a
quantisation slip) running across her head. Her hair is the only thing around
it, and the real turban is never enclosed by hair, so the discriminator is the
island's BOUNDARY, not its colour or its position.

For every island, measure what colour its neighbours are. If one foreign colour
owns more than --frac of the boundary and the island is under --max-area, the
island is bleed and is given to that neighbour. A cut plane or a bounding box
would have caught the turban too, since it drapes over her head.
"""
import sys, argparse, numpy as np, scipy.sparse as sp
sys.path.insert(0, "scripts")
import mesh3mf
from mesh3mf import read_3mf

ap = argparse.ArgumentParser()
ap.add_argument("model"); ap.add_argument("-o","--out",required=True)
ap.add_argument("--frac", type=float, default=0.75)
ap.add_argument("--max-area", type=float, default=120.0)
a = ap.parse_args()

d = read_3mf(a.model)
v = np.asarray(d.mesh.vertices,float); f = np.asarray(d.mesh.triangles,int)
ci = np.asarray(d.mesh.face_color_index).astype(np.int32).copy()
pal = [h[:7].upper() for h in d.colorgroup]
p=v[f]; area=np.linalg.norm(np.cross(p[:,1]-p[:,0],p[:,2]-p[:,0]),axis=1)/2
cen=p.mean(1); n=len(f)

a_=np.sort(f[:,[0,1]],1); b_=np.sort(f[:,[1,2]],1); c_=np.sort(f[:,[2,0]],1)
E=np.vstack([a_,b_,c_]); fid=np.tile(np.arange(n),3)
o=np.lexsort((E[:,1],E[:,0])); E,fid=E[o],fid[o]
s=np.all(E[1:]==E[:-1],axis=1); i_,j_=fid[:-1][s],fid[1:][s]
A=sp.csr_matrix((np.ones(len(i_)*2),(np.concatenate([i_,j_]),np.concatenate([j_,i_]))),shape=(n,n)).tocsr()

moved_total = 0.0
for rnd in range(3):
    moved = 0.0
    for k in range(len(pal)):
        idx=np.flatnonzero(ci==k)
        if len(idx)==0: continue
        nb,lab=sp.csgraph.connected_components(A[idx][:,idx],directed=False)
        for t in range(nb):
            isl = idx[lab==t]
            ar = area[isl].sum()
            if ar > a.max_area or ar <= 0: continue
            nbrs = np.unique(A[isl].indices)
            nbrs = nbrs[ci[nbrs] != k]
            if len(nbrs)==0: continue
            w = np.bincount(ci[nbrs], weights=area[nbrs], minlength=len(pal))
            best = int(w.argmax())
            if w[best] >= a.frac * w.sum():
                ci[isl] = best
                moved += ar
                if ar > 15:
                    c=cen[isl]
                    print("   %s island %6.1f mm2 at z %5.1f..%5.1f  -> %s (%.0f%% of its border)"
                          % (pal[k], ar, c[:,2].min(), c[:,2].max(), pal[best], 100*w[best]/w.sum()))
    print("round %d: moved %.1f mm2" % (rnd+1, moved))
    moved_total += moved
    if moved < 1.0: break
print("\ntotal reassigned: %.1f mm2 (%.2f%% of surface)" % (moved_total, 100*moved_total/area.sum()))
for i,h in enumerate(pal):
    print("   %s  %6.2f%% area" % (h, 100*area[ci==i].sum()/area.sum()))
mesh3mf.write_colorgroup_3mf(a.out, v, f, ci, d.colorgroup)
print("-> %s" % a.out)
