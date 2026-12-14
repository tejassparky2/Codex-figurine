"""Earring stem check: (1) min horizontal section of each earring in its stem band (sum of the free pieces in the
earring's xy box), (2) gold gained / lost seen at yaw 0 (flat label render, 30 px/mm) around each earring vs bride_cv1.
usage: ear_check.py after.npz [after2.npz ...]"""
import sys
from pathlib import Path
import numpy as np, manifold3d as mf
H = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(H))
import rv
EARS = (("earR", [6.75, 5.14], [9.81, 11.9], 166.77, 168.17, [8.3, 6.9, 165.5]),
        ("earL", [24.38, 3.01], [27.69, 9.7], 166.74, 167.94, [26.1, 4.8, 165.3]))
GOLD = np.array([0xEF, 0xC1, 0x3A])
def gold_mask(z, c, yaw):
    V = z["v"]; F = z["f"]; L = z["l"].astype(np.int16)
    keep = np.linalg.norm(V[F].mean(1) - c, axis=1) < 12
    im = np.asarray(rv.Look(V, F[keep], L[keep]).shot(np.asarray(c), 5.5, yaw, 0, 330, mode="flat", ss=1)[0].convert("RGB")).astype(int)
    return im, 11.0 / 330
def gold_of(im):
    # gold = the flat colour of label 3 (take the most common colour among saturated yellow pixels)
    return (im[:, :, 0] > 180) & (im[:, :, 1] > 140) & (im[:, :, 2] < 120)
base = np.load(H / "ready/final/bride_cv1.npz")
for f in sys.argv[1:]:
    z = np.load(f)
    M = mf.Manifold(mf.Mesh(vert_properties=z["v"].astype(np.float32), tri_verts=z["f"].astype(np.uint32)))
    for nm, lo, hi, z0, z1, c in EARS:
        rows = []
        for h in np.arange(z0, z1, 0.05):
            tot = 0; n = 0
            for p in M.slice(float(h)).decompose():
                b = p.bounds()
                if b[0] >= lo[0] - 0.3 and b[2] <= hi[0] + 0.3 and b[1] >= lo[1] - 0.3 and b[3] <= hi[1] + 0.3:
                    tot += p.area(); n += 1
            if n: rows.append((round(tot, 2), round(float(h), 2)))
        m = min(rows)
        out = []
        for yaw in (0,):
            i0, px = gold_mask(base, c, yaw); i1, _ = gold_mask(z, c, yaw)
            g0, g1 = gold_of(i0), gold_of(i1)
            out.append("yaw %d gold gained %.3f lost %.3f mm2 (gold %.2f mm2)" % (yaw, (g1 & ~g0).sum() * px * px, (g0 & ~g1).sum() * px * px, g0.sum() * px * px))
        print(Path(f).name, nm, "stem band min section %.2f mm2 at z %.2f;" % m, "; ".join(out))
