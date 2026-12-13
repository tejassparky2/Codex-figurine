"""color_v8 n1: find Tripo's thick round DONUT nose ring on her LEFT nostril (viewer's right, +u in her face frame).
Method: mirror her RIGHT half of the nose/cheek (u < midline) about the face midline (nose-tip u) and measure, for every
left-side face, the distance to that mirrored surface (dense samples, KD-tree).  Faces of the real wing sit within
~0.2 mm of the mirror; the ring stands 0.4-2 mm off it.  Ring = the connected pieces of far faces in the nostril box,
grown by GROW rings of faces so the cut runs on plain skin round the ring's fillet.
out: work/ring.npy (bool per base face), work/n1.json, renders/n1_ring.png (grey | ring magenta, yaw 0/-35/-70/below)"""
import sys, json
from pathlib import Path
H = Path(__file__).resolve().parent
sys.path.insert(0, str(H))
import numpy as np, v8
import meshops
from scipy.spatial import cKDTree
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components

FAR, GROW, THIN = 0.30, 2, 1.2
V, F = v8.mesh()
o, R, U, N, D = v8.frame("bride")
hd = v8.heads()["bride"]
umid = float((np.asarray(hd["nose_tip"]) - o) @ R)
c = V[F].mean(1); rel = c - o; u, v, n = rel @ R, rel @ U, rel @ N
nrm, area = meshops.face_normals_areas(V, F)
box = (u > umid - 6) & (u < umid + 6) & (v > -9.5) & (v < -1.0) & (n > -9)
print(f"midline u {umid:+.2f} mm; box faces {box.sum()}")
# dense samples on the right half (u < umid), mirrored
src = np.flatnonzero(box & (u < umid + 0.3))
rng = np.random.default_rng(0)
k = 6
w = rng.dirichlet(np.ones(3), size=(len(src), k))
P = np.einsum("fkj,fjd->fkd", w, V[F[src]]).reshape(-1, 3)
P = np.vstack([P, V[F[src]].reshape(-1, 3)])
pu = (P - o) @ R
Pm = P - 2 * (pu - umid)[:, None] * R[None]
tree = cKDTree(Pm)
left = np.flatnonzero(box & (u > umid + 0.4))
d, _ = tree.query(c[left])
far = np.zeros(len(F), bool); far[left[d > FAR]] = True
dist = np.zeros(len(F)); dist[left] = d
# r2: the mirror test also flags her whole left cheek (asymmetric smile), so the ring = THIN solid: a ray from just inside
# each face along its inward normal leaves the solid within THIN mm (the ring tube is ~0.6 mm; wing and cheek > 1.5 mm)
import trimesh
tb = box & (u - umid > 0.6) & (u - umid < 4.8) & (v > -7.8) & (v < -2.2)
idx = np.flatnonzero(tb)
tm = trimesh.Trimesh(V, F, process=False)
org = c[idx] - nrm[idx] * 1e-3
loc, ri, _ = tm.ray.intersects_location(org, -nrm[idx], multiple_hits=False)
t = np.full(len(idx), np.inf); t[ri] = np.linalg.norm(loc - org[ri], axis=1)
thin = np.zeros(len(F), bool); thin[idx[t < THIN]] = True
fa, fb, _ = meshops.face_adjacency(F, len(V))
s = thin[fa] & thin[fb]
nc, cp = connected_components(coo_matrix((np.ones(s.sum()), (fa[s], fb[s])), shape=(len(F), len(F))), directed=False)
ca = np.bincount(cp, area * thin, nc)
cand = np.flatnonzero(ca > 2.0)
print("thin pieces > 2 mm2:", [(int(i), round(float(ca[i]), 2)) for i in cand], " all thin", round(float(area[thin].sum()), 2))
ring = thin & np.isin(cp, cand)
for _ in range(GROW):
    g = ring.copy(); g[fa[ring[fb]]] = True; g[fb[ring[fa]]] = True
    ring = g & box
rd = ring & far
print(f"ring faces {ring.sum()} ({area[ring].sum():.2f} mm2); far core {rd.sum()}; max off-mirror {dist[ring].max():.2f} mm; "
      f"u {u[ring].min() - umid:+.2f}..{u[ring].max() - umid:+.2f}, v {v[ring].min():.2f}..{v[ring].max():.2f}, "
      f"n {n[ring].min():.2f}..{n[ring].max():.2f}")
np.save(H / "work/ring.npy", ring)
json.dump({"umid": umid, "far_mm": FAR, "grow": GROW, "faces": int(ring.sum()), "area_mm2": float(area[ring].sum()),
           "max_off_mirror_mm": float(dist[ring].max())}, open(H / "work/n1.json", "w"), indent=1)
if "--render" in sys.argv:
    import rv
    sub = np.flatnonzero(box | ((np.abs(u - umid) < 12) & (v > -14) & (v < 6) & (n > -14)))
    remap = -np.ones(len(V), np.int64); vs = np.unique(F[sub]); remap[vs] = np.arange(len(vs))
    L = np.where(ring[sub], 8, 6)
    lk = rv.Look(V[vs], remap[F[sub]], L)
    p = o + R * (umid + 1.5) + U * (-4.8)
    tiles = []
    for (yw, el) in ((0, 0), (-35, 0), (-70, 0), (0, -50)):
        yaw = yw + hd["yaw_deg"]
        im, _ = lk.shot(p, 4.0, yaw, el, 420, mode="lit"); tiles.append(rv.label(im, f"y{yw} e{el}"))
    rv.grid(tiles, 4).save(H / "renders/n1_ring.png")
