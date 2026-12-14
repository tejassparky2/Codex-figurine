"""Glue fit check for split (glued) figurines: run it on the two parts BEFORE any READY file (RULES 5.14,
owner 2026-12-14 "didnt you check glue and all when giving print file?").

Both npz in the SAME working frame (before any per-part turn/tilt), keys v, f, cap (cap = glue/sole cap faces).
Reports, and FAILS (exit 1) when:
  - the glue caps do not meet: cap-to-cap distance p95 > 0.05 mm;
  - the parts do not stand on one floor: floor z differ by > 0.05 mm;
  - the parts overlap: exact intersection volume (manifold3d boolean) > 0.5 mm3 (Tripo fuses bodies at contacts; the
    printed parts then cannot close).  The per-vertex ray test (trimesh) only LOCATES spots; it gives false positives
    next to the coincident glue caps and false negatives on self-crossing Tripo meshes (push_out.py looked clean by it
    and still overlapped 3.8 mm3).  Fix that worked (couple green saree 2026-12-14, 4.25 -> 0.08 mm3):
    color_v8/ready/carve.py B.npz A_recessed.npz OUT.npz (B minus A, A's caps recessed 0.04 mm), keep the largest body.
usage: glue_fit.py A.npz B.npz [--json out.json]"""
import sys, json, argparse
import numpy as np, trimesh
from scipy.spatial import cKDTree

ap = argparse.ArgumentParser(); ap.add_argument("a"); ap.add_argument("b"); ap.add_argument("--json")
ap.add_argument("--tol", type=float, default=0.1)
arg = ap.parse_args()
P = {"A": np.load(arg.a), "B": np.load(arg.b)}
rep = {"A": arg.a, "B": arg.b}; fails = []
fl = {k: float(z["v"][:, 2].min()) for k, z in P.items()}
rep["floor_z"] = fl
if abs(fl["A"] - fl["B"]) > 0.05: fails.append(f"floors differ {fl['A']:.3f} vs {fl['B']:.3f} mm")
seam = {}
for k, z in P.items():
    V, F = z["v"].astype(float), z["f"].astype(np.int64); c = V[F].mean(1)
    seam[k] = z["cap"].astype(bool) & (c[:, 2] > fl[k] + 1.5)
    rep[f"{k}_seam_cap_faces"] = int(seam[k].sum())
for a, b in (("A", "B"), ("B", "A")):
    Va, Fa = P[a]["v"].astype(float), P[a]["f"].astype(np.int64)
    if not seam[a].any() or not seam[b].any():
        fails.append(f"{a} or {b}: no glue cap faces"); continue
    pa = np.unique(Fa[seam[a]])
    tb = trimesh.Trimesh(P[b]["v"], P[b]["f"][seam[b]], process=False)
    d = trimesh.proximity.closest_point(tb, Va[pa])[1]
    rep[f"{a}_cap_to_{b}_cap_mm"] = {"median": round(float(np.median(d)), 4), "p95": round(float(np.percentile(d, 95)), 4)}
    if np.percentile(d, 95) > 0.05: fails.append(f"{a} cap does not meet {b} cap (p95 {np.percentile(d, 95):.3f} mm)")
    # outer surface of a inside b
    T = trimesh.Trimesh(P[b]["v"], P[b]["f"], process=False)
    capv = np.zeros(len(Va), bool); capv[np.unique(Fa[P[a]["cap"].astype(bool)])] = True
    near = np.where((cKDTree(P[b]["v"]).query(Va, distance_upper_bound=2.0)[0] < 2.0) & ~capv)[0]
    sd = np.concatenate([trimesh.proximity.signed_distance(T, Va[near[i:i + 30000]]) for i in range(0, len(near), 30000)]) \
        if len(near) else np.zeros(0)
    k = sd > arg.tol
    rep[f"{a}_inside_{b}"] = {"verts": int(k.sum()), "max_mm": round(float(sd.max()) if len(sd) else 0.0, 3),
                              "where": Va[near[k]].round(1)[:: max(1, int(k.sum()) // 8)].tolist()}
    if k.any(): fails.append(f"{a} surface inside {b}: {int(k.sum())} verts, up to {sd.max():.2f} mm")
try:
    import manifold3d as m3
    mm = lambda z: m3.Manifold(m3.Mesh(vert_properties=z["v"].astype(np.float32), tri_verts=z["f"].astype(np.uint32)))
    ov = abs((mm(P["A"]) ^ mm(P["B"])).volume()); rep["overlap_mm3"] = round(ov, 3)
    fails = [x for x in fails if " inside " not in x]          # exact volume decides; ray hits are locators
    if ov > 0.5: fails.append(f"parts overlap {ov:.2f} mm3 (exact boolean)")
except ImportError:
    rep["overlap_mm3"] = None
rep["fails"] = fails; rep["result"] = "FAIL" if fails else "PASS"
print(json.dumps(rep, indent=1))
if arg.json: json.dump(rep, open(arg.json, "w"), indent=1)
sys.exit(1 if fails else 0)
