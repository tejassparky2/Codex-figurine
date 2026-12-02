"""Lift the groom's fists out of the bride's saree and onto her wrist.
His fists (x < XC, a clean component separate from his torso, which starts at
x 50.7) are cut off, translated by (TX, 0, TZ) and unioned back, so the cut
face lands inside his own cuff.  usage: move_fists.py TX TZ [XC=50.5] [out=groom_m]"""
import sys, json, numpy as np, manifold3d as mf
from scipy.spatial import cKDTree
TX, TZ = float(sys.argv[1]), float(sys.argv[2]); XC = float(sys.argv[3]) if len(sys.argv) > 3 else 50.5
OUT = sys.argv[4] if len(sys.argv) > 4 else 'groom_m'
d = np.load('groom_s.npz'); v, f, c = d['v'].astype(np.float64), d['f'], d['c'].astype(np.float64)
G = mf.Manifold(mf.Mesh(vert_properties=np.hstack([v, c]).astype(np.float32), tri_verts=f.astype(np.uint32)))
box = mf.Manifold.cube([30, 30, 18]).translate([XC - 30, -15, 60])
fist = G ^ box; rest = G - box
out = rest + fist.translate([TX, 0, TZ])
m = out.to_mesh(); P = np.asarray(m.vert_properties); nf = np.asarray(m.tri_verts).astype(np.int64)
nv = P[:, :3].astype(np.float64); nc = P[:, 3:6].copy()
remap = np.arange(len(nv)); remap[np.asarray(m.merge_from_vert).astype(np.int64)] = np.asarray(m.merge_to_vert).astype(np.int64)
nf = remap[nf]; used = np.unique(nf); idx = -np.ones(len(nv), np.int64); idx[used] = np.arange(len(used))
nv, nc, nf = nv[used], nc[used], idx[nf]
# faces created by the cut carry no colour (0,0,0); give them the nearest original colour
bad = nc.sum(1) < 1e-6
if bad.any():
    src = np.vstack([v, v + [TX, 0, TZ]]); col = np.vstack([c, c])
    _, j = cKDTree(src).query(nv[bad]); nc[bad] = col[j]
chk = mf.Manifold(mf.Mesh(vert_properties=nv.astype(np.float32), tri_verts=nf.astype(np.uint32)))
print('fist %.1f mm3 moved by (%.1f, 0, %.1f); reload %s vol %.1f genus %d' % (fist.volume(), TX, TZ, chk.status(), chk.volume(), chk.genus()))
np.savez_compressed(OUT + '.npz', v=nv.astype(np.float32), f=nf.astype(np.int32), c=nc.astype(np.float32))
json.dump({'fist_cut_x': XC, 'tx': TX, 'tz': TZ}, open(OUT + '.json', 'w'))
