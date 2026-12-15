"""r8: thin saint walls at the loops (RULES 8.9) -> joint node targets for r6_split.py b8 (file r8_hfix.npz, accumulated).
Thin face = saint outer face (loop zone z 40-72) whose inward ray meets a glue face within WALL mm.  For its column (x, z)
cast a ray along +y through the union's outer surface (saint + part 1 non-glue faces), take the solid interval [a, b]
holding the face; A: move the joint to a - 0.05 (the whole interval goes to part 1) when the saint's faces in that
interval are all black; else B: move it to b + 0.05 (whole interval to the saint) when part 1's faces there are all
black; else leave it (reported).  Usage: r8_thin.py SAINT PART1 [WALL]"""
import sys, json, os
import numpy as np, trimesh
sys.path[:0] = ["../../../../scripts"]; import meshops, pal
G, X0, Z0, NX, NZ = 0.4, -56.0, 7.0, 281, 363
WALL = float(sys.argv[3]) if len(sys.argv) > 3 else 1.2
S = np.load(sys.argv[1]); P = np.load(sys.argv[2])
V = S["v"].astype(float); F = S["f"].astype(np.int64); L = S["l"]; cap = S["cap"].astype(bool) | S["newcap"].astype(bool)
c = V[F].mean(1); nrm, ar = meshops.face_normals_areas(V, F)
zone = ~cap & (L == pal.BLACK) & (c[:, 2] > 44) & (c[:, 2] < 68)   # the hip loops + strip (same set as r7_loops_strength.py)
lo, hi = c[zone].min(0) - 6, c[zone].max(0) + 6; crop = np.all((c > lo) & (c < hi), 1); cid = np.flatnonzero(crop)
tm = trimesh.Trimesh(V, F[crop], process=False)
idx = np.flatnonzero(zone); o = c[idx] - nrm[idx] * 0.01
loc, ri, ti = tm.ray.intersects_location(o, -nrm[idx], multiple_hits=False)
th = np.full(len(idx), np.inf); th[ri] = np.linalg.norm(loc - o[ri], axis=1)
hitcap = np.zeros(len(idx), bool); hitcap[ri] = cap[cid[ti]]
thin = idx[(th < WALL) & hitcap]
rep = {"wall": WALL, "thin_mm2": round(float(ar[thin].sum()), 1), "thin_by_label": {pal.NAMES[k]: round(float(ar[thin][L[thin] == k].sum()), 1) for k in np.unique(L[thin])}}
# outer surface of the union = non-glue faces of both parts
PV = P["v"].astype(float); PF = P["f"].astype(np.int64); PL = P["l"]; pcap = P["cap"].astype(bool) | P["newcap"].astype(bool)
UV = np.r_[V, PV]; UF = np.r_[F[~cap], PF[~pcap] + len(V)]; UL = np.r_[L[~cap], PL[~pcap]]; UO = np.r_[np.zeros((~cap).sum(), int), np.ones((~pcap).sum(), int)]
uc = UV[UF].mean(1); ub = np.all((uc > lo - 30 * np.array([0, 1, 0])) & (uc < hi + 30 * np.array([0, 1, 0])), 1)
tmu = trimesh.Trimesh(UV, UF[ub], process=False); ubi = np.flatnonzero(ub)
fx = (c[thin, 0] - X0) / G; fz = (c[thin, 2] - Z0) / G
org = np.c_[c[thin, 0], np.full(len(thin), -150.0), c[thin, 2]]
hl, hr, ht = tmu.ray.intersects_location(org, np.tile([0.0, 1.0, 0.0], (len(thin), 1)), multiple_hits=True)
from scipy.spatial import cKDTree
zb = np.flatnonzero(ub); colq = [zb[q] for q in cKDTree(uc[zb][:, [0, 2]]).query_ball_point(c[thin][:, [0, 2]], 0.6, p=np.inf, workers=-1)]
A = []; B = []; left = 0.0
for r in range(len(thin)):
    m = hr == r; y = hl[m, 1]; fi = ubi[ht[m]]; o_ = np.argsort(y); y = y[o_]; fi = fi[o_]
    if len(y) < 2: continue
    yf = c[thin[r], 1]
    # the interval holding the face: last crossing at or before yf (entry) and the first after (exit), by parity
    k = np.searchsorted(y, yf + 1e-3) - 1
    k0 = k if k % 2 == 0 else k - 1; k0 = max(k0, 0); k1 = min(k0 + 1, len(y) - 1)
    a, b = y[k0], y[k1]
    if b < yf - 0.5: a, b = y[max(k - 1, 0)], y[min(k + 1, len(y) - 1)]
    cand = np.asarray(colq[r], int); inside = cand[(uc[cand, 1] >= a - 0.3) & (uc[cand, 1] <= b + 0.3)]
    sl = UL[inside][UO[inside] == 0]; pl = UL[inside][UO[inside] == 1]
    i0_ = int(np.clip(np.floor(fx[r]), 0, NX - 2)); k0_ = int(np.clip(np.floor(fz[r]), 0, NZ - 2))
    if np.all(sl == pal.BLACK):
        for di in (0, 1):
            for dk in (0, 1): A.append((i0_ + di, k0_ + dk, a - 0.05))
    elif np.all(pl == pal.BLACK) and b - a <= 6.0:
        for di in (0, 1):
            for dk in (0, 1): B.append((i0_ + di, k0_ + dk, b + 0.05))
    else: left += ar[thin[r]]
rep["A_faces_to_part1"] = len(A) // 4; rep["B_faces_whole_to_saint"] = len(B) // 4; rep["left_mm2"] = round(float(left), 1)
old = dict(np.load("r8_hfix.npz")) if os.path.exists("r8_hfix.npz") else {k: np.zeros(0) for k in ("Ai", "Ak", "Ay", "Bi", "Bk", "By")}
A = np.array(A).reshape(-1, 3); B = np.array(B).reshape(-1, 3)
np.savez("r8_hfix.npz", Ai=np.r_[old["Ai"], A[:, 0]].astype(int), Ak=np.r_[old["Ak"], A[:, 1]].astype(int), Ay=np.r_[old["Ay"], A[:, 2]],
         Bi=np.r_[old["Bi"], B[:, 0]].astype(int), Bk=np.r_[old["Bk"], B[:, 1]].astype(int), By=np.r_[old["By"], B[:, 2]])
print(json.dumps(rep))
