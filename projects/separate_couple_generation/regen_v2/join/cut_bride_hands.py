"""Trim the bride's hands past the bangles so her wrists end inside his fists.

Both models came out of Tripo with their hands reaching for a partner standing
at their own centre line; placed nose to nose, her open hands run ~10 mm past
his fists into his sleeves and his fists sit inside her bangles. Cutting her
hands at the far edge of the bangles reads as the key image: he holds her hand.
Her torso front is <= 50 mm here, so a box starting at XC never touches it.
usage: python cut_bride_hands.py [XC=52.0]"""
import sys, json, numpy as np, manifold3d as mf
from scipy.spatial import cKDTree
XC = float(sys.argv[1]) if len(sys.argv) > 1 else 52.0
d = np.load('bride_s.npz'); v, f, c = d['v'].astype(np.float64), d['f'], d['c'].astype(np.float64)
B = mf.Manifold(mf.Mesh(vert_properties=np.hstack([v, c]).astype(np.float32), tri_verts=f.astype(np.uint32)))
box = mf.Manifold.cube([40, 26, 20]).translate([XC, -13, 58])
out = B - box
m = out.to_mesh(); P = np.asarray(m.vert_properties); nf = np.asarray(m.tri_verts).astype(np.int64)
nv = P[:, :3].astype(np.float64); nc = P[:, 3:6].copy() if P.shape[1] >= 6 else np.zeros((len(nv), 3))
# property seams split vertices; fold them back with manifold's own merge vectors
remap = np.arange(len(nv)); mfrom = np.asarray(m.merge_from_vert).astype(np.int64); mto = np.asarray(m.merge_to_vert).astype(np.int64)
remap[mfrom] = mto; nf = remap[nf]
used = np.unique(nf); idx = -np.ones(len(nv), np.int64); idx[used] = np.arange(len(used))
nv, nc, nf = nv[used], nc[used], idx[nf]
cap = np.abs(nv[:, 0] - XC) < 1e-3
_, j = cKDTree(v).query(nv[cap]); nc[cap] = c[j]          # cap gets the colour of the wrist it closes
chk = mf.Manifold(mf.Mesh(vert_properties=nv.astype(np.float32), tri_verts=nf.astype(np.uint32)))
print('reload check:', chk.status(), round(chk.volume(), 1))
print('bride %.1f -> %.1f mm3 (removed %.1f), genus %d, %d cap verts'
      % (B.volume(), out.volume(), B.volume() - out.volume(), out.genus(), cap.sum()))
np.savez_compressed('bride_c.npz', v=nv.astype(np.float32), f=nf.astype(np.int32), c=nc.astype(np.float32))
np.savez_compressed('groom_c.npz', **{k: np.load('groom_s.npz')[k] for k in ('v', 'f', 'c')})
json.dump({'bride_hand_cut_x_mm': XC, 'box_y': [-13, 13], 'box_z': [58, 78]}, open('cut.json', 'w'), indent=1)
