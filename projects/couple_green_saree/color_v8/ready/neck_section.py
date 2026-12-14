"""Narrowest neck cross-section of a part (mm2): planes normal to the head's up axis (work/frames.json, origin dz -1),
from T0 to T1 mm below the eye line every STEP; at each plane the section polygon that holds the skull axis (centroid of
the head vertices within 14 mm of the origin, then followed down by the centre of the piece one step above), area with holes removed.  The minimum over the
band is the neck (above: jaw and skull, below: collar and shoulders).
usage: neck_section.py part.npz WHO [T0 T1 STEP]   (working frame, before the per-part turn)"""
import sys, json
from pathlib import Path
import numpy as np
import manifold3d as mf

H = Path(__file__).resolve().parents[1]
z = np.load(sys.argv[1]); who = sys.argv[2]
t0, t1, st = (float(x) for x in sys.argv[3:6]) if len(sys.argv) > 5 else (6.0, 26.0, 0.5)
fr = json.load(open(H / "work/frames.json"))[who]
o = np.asarray(fr["origin"], float) + np.array([0, 0, -1.0]); U = np.asarray(fr["up"], float); U /= np.linalg.norm(U)
V = z["v"].astype(float)
ax = V[np.linalg.norm(V - o, axis=1) < 14].mean(0)
e1 = np.cross(U, [1.0, 0, 0]); e1 /= np.linalg.norm(e1); e2 = np.cross(U, e1)
Rm = np.c_[e1, e2, U]                       # local coords: (e1, e2, up)
Vl = (V - ax) @ Rm
M = mf.Manifold(mf.Mesh(vert_properties=Vl.astype(np.float32), tri_verts=z["f"].astype(np.uint32)))
if M.status() != mf.Error.NoError:
    raise SystemExit(f"not a manifold: {M.status()}")
h0 = float(np.dot(o - ax, U))               # eye line height in local coords


def inside(pt, polys):
    c = False
    for P in polys:
        x, y = P[:, 0], P[:, 1]; x2, y2 = np.roll(x, -1), np.roll(y, -1)
        cr = ((y > pt[1]) != (y2 > pt[1])) & (pt[0] < (x2 - x) * (pt[1] - y) / np.where(y2 - y == 0, 1e-12, y2 - y) + x)
        c ^= bool(cr.sum() % 2)
    return c


rows = []
track = (0.0, 0.0)                          # followed down: the centre of the piece found one step above
for t in np.arange(t0, t1 + 1e-9, st):
    cs = M.slice(h0 - t)
    best = None
    for piece in cs.decompose():
        if inside(track, [np.asarray(q) for q in piece.to_polygons()]):
            best = piece; break
    if best is None:
        continue
    b = best.bounds()
    track = (0.5 * (b[0] + b[2]), 0.5 * (b[1] + b[3]))
    rows.append((round(float(t), 2), round(float(best.area()), 1), round(b[2] - b[0], 1), round(b[3] - b[1], 1)))
k = int(np.argmin([r[1] for r in rows]))
print(json.dumps({"part": sys.argv[1], "who": who, "narrowest": {"t_below_eyes_mm": rows[k][0], "area_mm2": rows[k][1],
                  "extent_mm": [rows[k][2], rows[k][3]]}, "band": rows}))
