"""Paint the eyebrows explicitly, in boxes read off a mm grid of each face.

Every automatic attempt failed the same way: a global detector cannot tell a
brow from the hairline, the beard edge or the crease where his nose meets her
forehead -- one run anchored on that crease and smeared dark across both faces.
So the search is confined to a box per brow, read off grid_bride_fromY+.png and
grid_groom_fromY+.png, and inside each box the texture's own dark pixels give
the brow its shape.  Nothing outside the boxes can be touched.
"""
from pathlib import Path
import sys, json
import numpy as np
from scipy.spatial import cKDTree
import scipy.sparse as sp
JOB = Path(__file__).resolve().parent
sys.path.insert(0, 'scripts'); sys.path.insert(0, str(JOB))
import mesh3mf, meshutil
from colorspace import srgb_to_lab
from cutfield import r as rfield

# x_lo, x_hi, z_lo, z_hi  -- unmirrored frame, from the gridded projections
BOXES = {'bride brow': (0.0, 5.2, 120.6, 123.2, 'dark'),
         'groom brow': (0.3, 5.8, 133.0, 135.4, 'dark'),
         'bride lips': (-0.6, 2.2, 115.4, 117.6, 'red'),
         'tikka chain': (1.0, 14.0, 122.3, 126.8, 'gold'),
         'jhumka':      (5.0, 10.0, 111.0, 118.0, 'gold')}
MARGIN, DILATE, SKIN, DARK, RED, GOLD = 6.0, 1, 4, 5, 0, 2

t = mesh3mf.read_3mf(JOB/'output/couple_tripo_heads_joined_150mm.3mf')
ci = np.asarray(t.mesh.face_color_index, np.int32).copy()
a = np.load(JOB/'joined_repaired.npz'); v, f = a['vertices'], a['triangles']
b = np.load(JOB/'conformed.npz'); sv, sc = b['tripo_v'], b['tripo_c']
c = v[f].mean(1)
_, j = cKDTree(sv).query(c); L = srgb_to_lab(sc[j])[:, 0]
area = meshutil.face_areas(v, f)

E = np.sort(np.vstack([f[:,[0,1]], f[:,[1,2]], f[:,[2,0]]]), axis=1)
o = np.lexsort((E[:,1], E[:,0])); Es = E[o]; own = np.tile(np.arange(len(f)),3)[o]
same = np.all(Es[1:] == Es[:-1], axis=1)
A = np.concatenate([own[:-1][same], own[1:][same]])
B = np.concatenate([own[1:][same], own[:-1][same]])
nbr = sp.csr_matrix((np.ones(len(A)), (A, B)), shape=(len(f), len(f)))

LAB = srgb_to_lab(sc[j]); A_ = LAB[:, 1]; B_ = LAB[:, 2]
out = {}
for name, (x0, x1, z0, z1, kind) in BOXES.items():
    box = (c[:,0] > x0) & (c[:,0] < x1) & (c[:,2] > z0) & (c[:,2] < z1) & (rfield(c) > 3.0)
    # gold sits on skin AND on hair, so both are eligible for a gold box
    eligible = (ci == SKIN) if kind != 'gold' else ((ci == SKIN) | (ci == DARK) | (ci == 3))
    skin = box & eligible
    if skin.sum() < 50:
        print('  %-11s EMPTY BOX -- %d skin faces' % (name, skin.sum())); continue
    ymid = np.median(c[skin][:,1])
    front = skin & (c[:,1] < ymid + 2.0)              # the visible side only
    if kind == 'dark':
        thr = np.median(L[front]) - MARGIN
        brow = front & (L < thr)
    elif kind == 'red':                      # lips: redder than their surround
        thr = np.median(A_[front]) + 3.0
        brow = front & (A_ > thr) & (L > 30)
    else:
        # gold vs skin separates on a*, not b*: the model's gold sits at a* ~7
        # and its skin at a* ~25, while both run b* 45-55.  Thresholding b*
        # catches only the brightest highlight of the chain.
        thr = 16.0
        brow = front & (A_ < thr) & (B_ > 36) & (L > 45)
        print('      in-box a*: p5 %.1f p20 %.1f p50 %.1f   b*: p50 %.1f'
              % (*np.percentile(A_[front],[5,20,50]), np.median(B_[front])), flush=True)
    for _ in range(DILATE):
        brow = (brow | (nbr.dot(brow.astype(np.int8)) > 0)) & front
    print('  %-11s box skin %6d  front %6d  thr %.1f -> %5d faces  %6.2f mm2'
          % (name, skin.sum(), front.sum(), thr, brow.sum(), area[brow].sum()), flush=True)
    out[name] = (brow, kind)

for name, (m, kind) in out.items():
    ci[m] = {'dark': DARK, 'red': RED, 'gold': GOLD}[kind]
total = np.zeros(len(f), bool)
for m, _ in out.values(): total |= m
print('painted %d faces, %.2f mm2 total' % (total.sum(), area[total].sum()), flush=True)

np.save(JOB/'painted_labels.npy', ci)   # unmirrored, for the grid diagnostics
pal = ['#931D1B','#123C9C','#D8A13B','#F0DCBC','#E9AC70','#211913']
vv = v.copy(); vv[:,0] = -vv[:,0]; ff = f[:, [0,2,1]]
vv[:,:2] -= (vv[:,:2].min(0)+vv[:,:2].max(0))/2; vv[:,2] -= vv[:,2].min()
rep = meshutil.topology_report(vv, ff); assert rep['body_count'] == 1 and rep['open_edges'] == 0, rep
dst = JOB/'output/couple_tripo_final_150mm.3mf'
mesh3mf.write_colorgroup_3mf(dst, vv, ff, ci, pal, name='Tripo heads joined, brows painted, 150mm')
mesh3mf.write_obj_mtl(dst.with_suffix('.obj'), vv, ff, ci, pal)
(JOB/'brows.json').write_text(json.dumps({'boxes': BOXES, 'margin': MARGIN,
    'dilate': DILATE, 'faces': int(total.sum()), 'mm2': float(area[total].sum())}, indent=2))
print(rep)
