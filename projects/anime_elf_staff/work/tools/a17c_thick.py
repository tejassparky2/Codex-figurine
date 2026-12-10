"""A17b thickness rays (A2d-style): from each face of the bow/tails (kind 10), bridges (14) and tip cap (12, t < cap top)
inward along -normal to the first hit = local wall thickness. Reports min / p1 / p5 / median per part."""
import json, numpy as np, trimesh
z = np.load("staff_a17c.npz"); V = z["v"].astype(float); F = z["f"].astype(np.int64); K = z["kind"]
G = json.load(open("a2c_frame.json")); m, d = np.array(G["m"]), np.array(G["d"])
mesh = trimesh.Trimesh(V, F, process=False)
c = V[F].mean(1); n = mesh.face_normals; ar = mesh.area_faces; t = (c - m) @ d
from trimesh.ray.ray_pyembree import RayMeshIntersector
ri = RayMeshIntersector(mesh)
out = {}
for name, sel in (("tails", K == 10), ("bow", K == 15), ("crescent+stems", K == 16), ("tip cap", (K == 12) & (t < -40)), ("gold collar", (K == 12) & (t > 40))):
    idx = np.where(sel & (ar > 1e-5))[0]
    o = c[idx] - n[idx] * 1e-4
    loc, ir, it = ri.intersects_location(o, -n[idx], multiple_hits=False)
    th = np.full(len(idx), np.nan); th[ir] = np.linalg.norm(loc - o[ir], axis=1)
    th = th[np.isfinite(th)]
    out[name] = dict(faces=int(len(idx)), min=round(float(th.min()), 3), p1=round(float(np.percentile(th, 1)), 3), p5=round(float(np.percentile(th, 5)), 3), median=round(float(np.median(th)), 3))
    jj = np.argsort(np.nan_to_num(th0, nan=99))[:3] if False else None
    print(name, out[name])
json.dump(out, open("a17c_thick.json", "w"), indent=1)
