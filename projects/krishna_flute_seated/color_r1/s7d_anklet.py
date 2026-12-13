"""krishna color_r1 s7d: the front anklet (two bead rows round the left ankle) stayed YELLOW: it touches the dhoti
hem, so s2b's "big yellow component = dhoti" rule swallowed it (and the lap relief filter dropped it).  By shape:
yellow faces in the ankle box that lie within RMAX of a skin face (beads sit on the skin; the hem cloth stands
far off it), connected pieces with >= MINA mm2 -> gold.  in/out work/krishna_r1.npz (copy krishna_r1_pre7d.npz).
argv: [dry]  (dry: writes check/s7d_dbg.npy only, label 7 = candidate)"""
import sys, json, shutil
sys.path.insert(0, __file__.replace("\\", "/").rsplit("/", 1)[0])
import numpy as np, job, meshops
from scipy.spatial import cKDTree
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
dry = "dry" in sys.argv
src = job.W / "krishna_r1.npz"
base = job.W / ("krishna_r1_pre7d.npz" if (job.W / "krishna_r1_pre7d.npz").exists() else "krishna_r1.npz")
z = dict(np.load(base)); V = z["v"].astype(float); F = z["f"].astype(np.int64); L = z["l"].astype(np.int64)
n = len(F); c = V[F].mean(1); A = meshops.face_areas(V, F)
RMAX, MINA = 2.2, 3.0
box = (np.abs(c[:, 0] + 16) < 12) & (np.abs(c[:, 1] + 22) < 12) & (c[:, 2] > 4) & (c[:, 2] < 24)
sk = box & (L == job.SKIN)
d, ii = cKDTree(c[sk]).query(c, distance_upper_bound=RMAX + 0.5)
fn = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); fn /= np.maximum(np.linalg.norm(fn, axis=1, keepdims=True), 1e-12)
ski = np.flatnonzero(sk); ok = d < RMAX
nsk = np.zeros_like(fn); nsk[ok] = fn[ski[ii[ok]]]
# first try took the dhoti cuff LINING too (inside the cuff, it faces the shin): keep faces that do not face the skin,
# then grow back 3 rings inside the candidate set (bead undersides)
cand0 = box & (L == job.YELLOW) & ok
core = cand0 & ((fn * nsk).sum(1) > -0.2)
fa0, fb0, _ = meshops.face_adjacency(F, len(V)); s0 = core[fa0] & core[fb0]
nc0, cp0 = connected_components(coo_matrix((np.ones(s0.sum()), (fa0[s0], fb0[s0])), shape=(n, n)), directed=False)
ca0 = np.bincount(cp0, weights=A * core, minlength=nc0)
zr = {int(k): (round(float(ca0[k]), 1), round(float(c[core & (cp0 == k), 2].min()), 1), round(float(c[core & (cp0 == k), 2].max()), 1)) for k in np.flatnonzero(ca0 >= MINA)}
print("core comps", zr)
# second try still took the lining strip (joined to the anklet ring): erode 4 rings, keep the pieces whose median
# distance to the cuff's gold bead border (gold component > 30 mm2 in the box) is > 1.5 mm, grow back
gb = box & (L == job.GOLD); sg = gb[fa0] & gb[fb0]
ncg, cpg = connected_components(coo_matrix((np.ones(sg.sum()), (fa0[sg], fb0[sg])), shape=(n, n)), directed=False)
cag = np.bincount(cpg, weights=A * gb, minlength=ncg); border = gb & (cag[cpg] > 30)
dB, _ = cKDTree(c[border]).query(c)
er = core.copy()
for _ in range(4):
    bad = np.zeros(n, bool); bad[fa0[~er[fb0]]] = True; bad[fb0[~er[fa0]]] = True
    er &= ~bad
s1 = er[fa0] & er[fb0]
nc1, cp1 = connected_components(coo_matrix((np.ones(s1.sum()), (fa0[s1], fb0[s1])), shape=(n, n)), directed=False)
ca1 = np.bincount(cp1, weights=A * er, minlength=nc1)
keep = []
for k in np.flatnonzero(ca1 >= 2.0):
    m = er & (cp1 == k); md = float(np.median(dB[m]))
    print("eroded piece", int(k), round(float(ca1[k]), 1), "median dist to cuff border", round(md, 2))
    if md > 1.5:
        keep.append(k)
cand = er & np.isin(cp1, keep)
for _ in range(6):
    g = np.zeros(n, bool); g[fa0[cand[fb0]]] = True; g[fb0[cand[fa0]]] = True
    cand = cand | (g & cand0 & (dB > 1.6))
fa, fb, _ = meshops.face_adjacency(F, len(V)); s = cand[fa] & cand[fb]
nc, cp = connected_components(coo_matrix((np.ones(s.sum()), (fa[s], fb[s])), shape=(n, n)), directed=False)
ca = np.bincount(cp, weights=A * cand, minlength=nc)
ext = {}
for k in np.flatnonzero(ca >= MINA):
    m = cand & (cp == k); ext[int(k)] = (round(float(ca[k]), 1), np.round(c[m].min(0), 1).tolist(), np.round(c[m].max(0), 1).tolist())
print(ext)
pick = cand & (ca[cp] >= MINA)
rep = {"anklet_gold_mm2": round(float(A[pick].sum()), 2), "pieces": len(ext)}
print(rep)
if dry:
    Ld = L.copy(); Ld[pick] = 7; np.save(job.W / "s7d_dbg.npy", Ld)
else:
    if not (job.W / "krishna_r1_pre7d.npz").exists():
        shutil.copy(src, job.W / "krishna_r1_pre7d.npz")
    L[pick] = job.GOLD; z["l"] = L.astype(np.uint8); np.savez(src, **z)
    json.dump(rep, open(job.W / "s7d.json", "w"), indent=1)
