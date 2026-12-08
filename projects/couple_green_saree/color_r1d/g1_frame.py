"""r1d G1: his glasses frame as ONE object by geometry on the final part.
frame = (a) prefuse faces in the glasses box whose solid is thin (ray along the inward normal exits < THIN mm; the
head is > 10 mm), big connected pieces only (s4_glasses rule), lifted to the final part through 'src'; plus (b) the
r1b fuse fill (final faces src < 0 & ~cap).  Writes work/frame_mask.npy (per final face) + a check sheet.
usage: g1_frame.py final.npz out_mask.npy sheet.png"""
import sys, json, time
import numpy as np
sys.path.insert(0, __import__("os").path.dirname(__file__))
import r1d, rv, meshops
import trimesh
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
THIN = 2.2
t0 = time.time()
z = r1d.load(sys.argv[1], "groom")
p = np.load(r1d.JOBD / "color_r1/parts/groom_prefuse.npz")
Vp = p["v"].astype(float) + [0, 0, 1.0]; Fp = p["f"].astype(np.int64)
o, eu, ev, en, D = r1d.frame("groom")
c = Vp[Fp].mean(1); rel = c - o
u, v, n = rel @ eu / D, rel @ ev / D, rel @ en
box = (np.abs(u) < 1.45) & (v > -0.8) & (v < 0.6) & (n > -1.3 * D) & ~p["cap"]
idx = np.flatnonzero(box)
m = trimesh.Trimesh(Vp, Fp, process=False)
fn = m.face_normals[idx]; org = c[idx] - fn * 1e-3
loc, ri, ti = m.ray.intersects_location(org, -fn, multiple_hits=False)
t = np.full(len(idx), np.inf); t[ri] = np.linalg.norm(loc - org[ri], axis=1)
thin = t < THIN
area = m.area_faces[idx]
fa, fb, _ = meshops.face_adjacency(Fp, len(Vp))
pos = -np.ones(len(Fp), np.int64); pos[idx[thin]] = np.arange(thin.sum())
k = (pos[fa] >= 0) & (pos[fb] >= 0); nt = int(thin.sum())
g = coo_matrix((np.ones(k.sum()), (pos[fa[k]], pos[fb[k]])), shape=(nt, nt))
ncomp, cl = connected_components(g, directed=False)
ca = np.bincount(cl, weights=area[thin], minlength=ncomp)
keep = ca[cl] >= 8.0
print("thin pieces", ncomp, "kept", int((ca >= 8).sum()), np.round(np.sort(ca)[::-1][:6], 1).tolist())
tt = np.flatnonzero(thin); thin[tt[~keep]] = False
pm = np.zeros(len(Fp), bool); pm[idx[thin]] = True
ps = p["src"]; lut = -np.ones(max(ps.max(), z["src"].max()) + 1, np.int64); lut[ps[ps >= 0]] = np.flatnonzero(ps >= 0)
s = z["src"]; fm = np.zeros(len(s), bool); ok = s >= 0
fm[ok] = pm[lut[s[ok]]]
# g0_refill 'restored' faces (src -2) lie on the prefuse surface: take the thin flag of the nearest prefuse face
from scipy.spatial import cKDTree
rs = np.flatnonzero(s == -2)
if len(rs):
    cz = z["V"][z["f"][rs]].mean(1)
    dd, jj = cKDTree(c).query(cz)
    fm[rs] = pm[jj] & (dd < 0.2)
fill = (s == -1) & ~z["cap"]
frame = fm | fill
np.save(sys.argv[2], frame); np.save(sys.argv[2].replace(".npy", "_fill.npy"), fill)
A = 0.5 * np.linalg.norm(np.cross(*(z["V"][z["f"][:, 1:]] - z["V"][z["f"][:, :1]]).transpose(1, 0, 2)), axis=1)
L = z["l"]
print(json.dumps({"frame_faces": int(frame.sum()), "sculpt_mm2": round(float(A[fm].sum()), 2), "fill_mm2": round(float(A[fill].sum()), 2),
                  "frame_label_mm2": {r: round(float(A[frame & (L == i)].sum()), 2) for i, r in enumerate(["skin", "black", "white", "gold", "green", "red"])},
                  "seconds": round(time.time() - t0, 1)}))
L2 = L.astype(np.int16).copy(); L2[(s == -2) & ~fm] = 0; L2[fm] = 7; L2[fill] = 8
lk = rv.Look(z["V"], z["f"], L2)
tiles = r1d.face_shots(lk, "groom", r1d.FACE_VIEWS, half=6.0, modes=("grey", "flat"))
rv.grid(tiles, 6).save(sys.argv[3]); print("wrote", sys.argv[3])
