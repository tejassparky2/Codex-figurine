"""v8 READY glue check (owner 2026-12-14 "Glue parts position height all fit perfectly and hidden?"): on the prepped
parts in the shared working frame (ready/final/<p>_up.npz, before the per-part turn): seam cap areas, cap-to-cap
distance, interpenetration near the seam, floor height of both, and renders with the seam line in magenta
(front, 3/4, sides, back).  usage: glue_check.py"""
import sys, json
from pathlib import Path
H = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(H))
import numpy as np, rv
from scipy.spatial import cKDTree
import trimesh

R = H / "ready" / "final"
P = {p: dict(np.load(R / f"{p}_up.npz")) for p in ("groom", "bride")}
rep = {}
def area(V, F):
    return 0.5 * np.linalg.norm(np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]), axis=1)
zfloor = {p: float(P[p]["v"][:, 2].min()) for p in P}
rep["floor_z"] = zfloor
seam = {}
for p, z in P.items():
    V, F = z["v"].astype(float), z["f"].astype(np.int64); c = V[F].mean(1)
    m = z["cap"].astype(bool) & (c[:, 2] > zfloor[p] + 1.5)
    seam[p] = m
    rep[f"{p}_seam_cap_mm2"] = round(float(area(V, F[m]).sum()), 1)
    rep[f"{p}_sole_cap_mm2"] = round(float(area(V, F[z["cap"].astype(bool) & ~m]).sum()), 1)
for a, b in (("groom", "bride"), ("bride", "groom")):
    Va, Fa = P[a]["v"].astype(float), P[a]["f"].astype(np.int64)
    Vb, Fb = P[b]["v"].astype(float), P[b]["f"].astype(np.int64)
    pa = np.unique(Fa[seam[a]]); tb = trimesh.Trimesh(Vb, Fb[seam[b]], process=False)
    _, d, _ = trimesh.proximity.closest_point(tb, Va[pa])
    rep[f"{a}_cap_to_{b}_cap_mm"] = {"median": round(float(np.median(d)), 4), "p95": round(float(np.percentile(d, 95)), 4), "max": round(float(d.max()), 4)}
# interpenetration: bride vertices near the groom (non-cap) inside him
G = trimesh.Trimesh(P["groom"]["v"], P["groom"]["f"], process=False)
Vb = P["bride"]["v"].astype(float)
near = cKDTree(P["groom"]["v"]).query(Vb, distance_upper_bound=1.5)[0] < 1.5
idx = np.where(near)[0]
if len(idx) > 40000: idx = np.random.default_rng(0).choice(idx, 40000, replace=False)
sd = trimesh.proximity.signed_distance(G, Vb[idx])            # + inside
rep["bride_verts_near_groom"] = int(near.sum()); rep["sampled"] = len(idx)
rep["bride_inside_groom_count"] = int((sd > 0.02).sum()); rep["bride_inside_groom_max_mm"] = round(float(sd.max()), 3)
print(json.dumps(rep, indent=1))
json.dump(rep, open(H / "ready" / "glue_check.json", "w"), indent=1)
# renders: joined, seam boundary faces (non-cap faces touching a seam-cap vertex) painted magenta (label 6)
Vs, Fs, Ls = [], [], []; off = 0
for p, z in P.items():
    V, F, L = z["v"].astype(np.float32), z["f"].astype(np.int64), z["l"].astype(np.int16).copy()
    capv = np.zeros(len(V), bool); capv[np.unique(F[seam[p]])] = True
    ring = (~z["cap"].astype(bool)) & capv[F].any(1)
    for _ in range(2):                                             # widen 2 rings so the line is visible
        rv_ = np.zeros(len(V), bool); rv_[np.unique(F[ring])] = True; ring |= (~z["cap"].astype(bool)) & rv_[F].any(1)
    L[ring] = 8
    Vs.append(V); Fs.append(F + off); Ls.append(L); off += len(V)
V = np.vstack(Vs); F = np.vstack(Fs); L = np.concatenate(Ls)
hexes = rv.HEXPV
lk = rv.Look(V, F, L, hexes)
lo, hi = V.min(0), V.max(0); cen = (lo + hi) / 2; half = float((hi[2] - lo[2]) / 2 * 1.03)
t = []
for y in (0, 30, -30, 90, -90, 180, 150, -150):
    im, _ = lk.shot(cen, half, y, 0, 520, mode="lit", Hh=1000)
    t.append(rv.label(im, f"seam magenta y{y}"))
rv.grid(t, 4).convert("RGB").save(H / "renders" / "glue_seams.jpg", quality=88); print("ok")
