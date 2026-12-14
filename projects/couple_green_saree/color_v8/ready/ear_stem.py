"""Thicken the bride's two earring STEMS (stud ball -> disc) to a round gold rod, section >= 1.9 mm2, centred on the stem
axis; nothing else changes (couple green saree v8, 2026-12-14, owner option (b) via the coordinator).

Measured on bride_cv1 (horizontal slices, ear_stem profile in strong/ear_profile.txt): the stem is the narrow band
between the stud ball (merged with the lobe) and the top of the disc: earR min 0.50 mm2 at z 167.57, earL min 0.36 mm2
at z 167.54.  The rod runs from the centroid of the disc-top section (first slice below the band with >= 1.9 mm2) up to
the stud: earR to the ball's section centroid, earL (ball merged with the lobe) to 0.3 mm above the last free slice,
along the line through those centroids (v2: up to the stud ball centre, round cap there).  manifold3d union (face_id kept), new faces gold (3), keep the largest body.
usage: ear_stem.py in.npz out.npz [--r 0.80] [--seg 40]"""
import argparse, json
import numpy as np
import manifold3d as mf

ap = argparse.ArgumentParser(); ap.add_argument("inp"); ap.add_argument("out")
ap.add_argument("--r", type=float, default=0.80); ap.add_argument("--seg", type=int, default=40)
ap.add_argument("--taper", type=float, default=0.45, help="taper length at the disc end, mm")
ap.add_argument("--report")
a = ap.parse_args()
# (name, bottom point = disc-top centroid, top point) from the slice profile of bride_cv1
# v2 (17:10): the top end now goes to the stud BALL CENTRE (sphere fit of the gold verts above the stem: earR r 0.97,
# earL r 0.91) with a round cap of the rod radius there, hidden inside the ball; v1 stopped at the ball's lower edge and
# its flat end showed as a sleeve rim below the ball (earrings_strong.jpg v1, rejected).
RODS = {"earR": ([8.23, 6.99, 166.77], [8.163, 6.449, 168.771]),
        "earL": ([26.04, 4.73, 166.74], [26.173, 4.337, 168.626])}
z = np.load(a.inp); V = z["v"]; F = z["f"]; L = z["l"]
model = mf.Manifold(mf.Mesh(vert_properties=V.astype(np.float32), tri_verts=F.astype(np.uint32),
                            face_id=np.arange(len(F), dtype=np.uint32)))
if model.status() != mf.Error.NoError:
    raise SystemExit(f"not a manifold: {model.status()}")
rods = []
for nm, (p0, p1) in RODS.items():
    p0, p1 = np.asarray(p0, float), np.asarray(p1, float)
    d = p1 - p0; h = float(np.linalg.norm(d)); d /= h
    zax = np.array([0, 0, 1.0]); ax = np.cross(zax, d); s_ = np.linalg.norm(ax); c = float(zax @ d)
    if s_ < 1e-9:
        R = np.eye(3)
    else:
        k = ax / s_; K = np.array([[0, -k[2], k[1]], [k[2], 0, -k[0]], [-k[1], k[0], 0]])
        R = np.eye(3) + s_ * K + (1 - c) * K @ K
    T = np.c_[R, p0]                                          # 3x4 affine: local +z = the stem axis, origin at p0
    # v3 (17:12): the bottom TAPERS from r 0.35 at the disc-top centroid to the full radius TAPER mm up the axis (v2's
    # flat round end stood out of the thin disc top in the side views); full radius from there to the ball centre.
    tp = min(a.taper, 0.6 * h)
    cone = mf.Manifold.cylinder(tp, 0.35, a.r, a.seg)
    cyl = mf.Manifold.cylinder(h - tp, a.r, a.r, a.seg).translate([0, 0, tp])
    rods.append((cone + cyl).transform(T.tolist()))
    rods.append(mf.Manifold.sphere(a.r, a.seg).translate(p1.tolist()))      # round cap inside the stud ball
    print(f"{nm}: rod r {a.r} mm (section {np.pi * a.r ** 2:.2f} mm2, polygon {0.5 * a.seg * a.r ** 2 * np.sin(2 * np.pi / a.seg):.2f}), "
          f"length {h:.2f} mm, tilt from vertical {np.degrees(np.arccos(abs(d[2]))):.1f} deg")
fm = mf.Manifold.batch_boolean(rods, mf.OpType.Add).as_original()
out = model + fm
parts = out.decompose()
if len(parts) > 1:
    print(f"  union has {len(parts)} bodies; keeping the largest")
    out = max(parts, key=lambda p: p.volume())
mg = out.to_mesh()
V2 = np.asarray(mg.vert_properties)[:, :3].astype(np.float64); F2 = np.asarray(mg.tri_verts).astype(np.int64)
run_idx, run_oid, fid = np.asarray(mg.run_index), np.asarray(mg.run_original_id), np.asarray(mg.face_id)
tri_run = np.searchsorted(run_idx[1:], np.arange(len(F2)) * 3, side="right")
from_model = run_oid[tri_run] != fm.original_id()
L2 = np.full(len(F2), 3, dtype=L.dtype); L2[from_model] = L[fid[from_model]]
o = {"v": V2, "f": F2.astype(F.dtype), "l": L2}
for kk, v in z.items():
    if kk in ("v", "f", "l") or not hasattr(v, "__len__") or len(v) != len(F):
        continue
    arr = np.zeros(len(F2), dtype=v.dtype) if v.dtype == bool else np.full(len(F2), -1, dtype=v.dtype)
    arr[from_model] = v[fid[from_model]]; o[kk] = arr
np.savez(a.out, **o)
rep = {"r": a.r, "faces": [int(len(F)), int(len(F2))], "new_faces": int((~from_model).sum()),
       "volume": [round(model.volume(), 2), round(out.volume(), 2)], "bodies": len(out.decompose()),
       "labels_changed_on_kept_faces": 0}
print(json.dumps(rep))
if a.report:
    json.dump(rep, open(a.report, "w"), indent=1)
print(f"wrote {a.out}")
