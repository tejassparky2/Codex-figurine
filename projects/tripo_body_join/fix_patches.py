"""Remove isolated colour islands that the body model inherited.

A maroon blob sits on the groom's cream sherwani. It is below the neck cut, so
it comes from the original 150 mm body paint, not from anything this job did.
The test is topological, not positional: a slot-0 island whose entire boundary
is slot-3 is a mistake, whatever its size -- real maroon on that garment always
runs to the dupatta edge.
"""
from pathlib import Path
import sys, numpy as np
import scipy.sparse as sp
import scipy.sparse.csgraph as csg
JOB = Path(__file__).resolve().parent
sys.path.insert(0, 'scripts'); sys.path.insert(0, str(JOB))
import mesh3mf, meshutil
from cutfield import r as rfield

RED, GOLD, WHITE = 0, 2, 3
a = np.load(JOB/'joined_repaired.npz'); v, f = a['vertices'], a['triangles']
ci = np.load(JOB/'painted_labels.npy')
area = meshutil.face_areas(v, f); c = v[f].mean(1)

E = np.sort(np.vstack([f[:,[0,1]], f[:,[1,2]], f[:,[2,0]]]), axis=1)
o = np.lexsort((E[:,1], E[:,0])); Es = E[o]; own = np.tile(np.arange(len(f)),3)[o]
same = np.all(Es[1:] == Es[:-1], axis=1)
A = np.concatenate([own[:-1][same], own[1:][same]])
B = np.concatenate([own[1:][same], own[:-1][same]])
nbr = sp.csr_matrix((np.ones(len(A)), (A, B)), shape=(len(f), len(f)))

fixed = 0
for slot, name in ((RED, 'maroon'), (GOLD, 'gold')):
    body = (ci == slot) & (rfield(c) < -2)          # garment, not head
    idx = np.flatnonzero(body)
    n, lc = csg.connected_components(nbr[idx][:, idx], directed=False)
    print('%s islands on the garment: %d components' % (name, n), flush=True)
    for k in range(n):
        m = np.zeros(len(f), bool); m[idx[lc == k]] = True
        aa = area[m].sum()
        if aa > 60: continue                        # the real dupatta / borders
        ring = (nbr.dot(m.astype(np.int8)) > 0) & ~m
        if not ring.any(): continue
        lab, cnt = np.unique(ci[ring], return_counts=True)
        dom = lab[cnt.argmax()]; frac = cnt.max()/cnt.sum()
        if dom == WHITE and frac > 0.92:
            ci[m] = WHITE; fixed += 1
            p = c[m].mean(0)
            print('   island %6.2f mm2 at x%6.1f y%6.1f z%6.1f  %.0f%% ringed by cream -> cream'
                  % (aa, p[0], p[1], p[2], 100*frac), flush=True)
print('reassigned %d island(s)' % fixed, flush=True)

np.save(JOB/'painted_labels.npy', ci)
pal = ['#931D1B','#123C9C','#D8A13B','#F0DCBC','#E9AC70','#211913']
vv = v.copy(); vv[:,0] = -vv[:,0]; ff = f[:, [0,2,1]]
vv[:,:2] -= (vv[:,:2].min(0)+vv[:,:2].max(0))/2; vv[:,2] -= vv[:,2].min()
rep = meshutil.topology_report(vv, ff); assert rep['body_count'] == 1 and rep['open_edges'] == 0, rep
dst = JOB/'output/couple_tripo_final_150mm.3mf'
mesh3mf.write_colorgroup_3mf(dst, vv, ff, ci, pal, name='Tripo heads joined, painted, patched, 150mm')
mesh3mf.write_obj_mtl(dst.with_suffix('.obj'), vv, ff, ci, pal)
print(rep)
