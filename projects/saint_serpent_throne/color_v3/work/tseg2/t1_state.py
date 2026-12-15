"""tseg2 1: working state.  U = the original closed solid (raw.npz in the r5 frame: no carved voids round the pot).  Every
outer face gets its colour and its OWNER (saint / cobra / pot) from the approved tseg parts (same outer triangles, exact
point-triangle distance), then: orange below the hood stripes on the cobra (coil backs + edge lines) -> black.
out: st.npz (V F L own d)  + t1.json   run in work/tseg2"""
import sys, json
import numpy as np
from scipy.spatial import cKDTree
sys.path[:0] = ["..", "../../../../../scripts", "../../../../../scripts/f1"]; import pal, meshops
from pin_holes import tri_closest
R = np.load("../raw.npz"); V = (R["v"] - [0, 0, 0.35]) * 1.002339; F = R["f"].astype(np.int64); C = V[F].mean(1); A = meshops.face_areas(V, F)
Ta, Tb, Tc, Tl, To = [], [], [], [], []
for k, nm in enumerate(("pot", "saint", "cobra")):
    z = np.load(f"../tseg_{nm}.npz"); cap = z["cap"].astype(bool) | (z["newcap"].astype(bool) if "newcap" in z.files else False); f = z["f"].astype(np.int64)[~cap]; v = z["v"].astype(float)
    Ta.append(v[f[:, 0]]); Tb.append(v[f[:, 1]]); Tc.append(v[f[:, 2]]); Tl.append(z["l"].astype(np.int64)[~cap]); To.append(np.full(len(f), k))
Ta, Tb, Tc = map(np.vstack, (Ta, Tb, Tc)); Tl = np.concatenate(Tl); To = np.concatenate(To)
I = cKDTree((Ta + Tb + Tc) / 3).query(C, k=10, workers=-1)[1]; best = np.full(len(C), np.inf); bi = I[:, 0].copy()
for j in range(10):
    q = tri_closest(C, Ta[I[:, j]], Tb[I[:, j]], Tc[I[:, j]]); d = np.linalg.norm(q - C, axis=1); u = d < best - 1e-9; best[u] = d[u]; bi[u] = I[u, j]
L = Tl[bi]; own = To[bi]; far = best > 0.05
m = (own == 0) & far; own[m & (L != pal.GOLD)] = 2
rep = {"faces": len(F), "matched_mm2": round(float(A[~far].sum()), 1), "far_mm2": round(float(A[far].sum()), 1), "far_by_owner": [round(float(A[far & (own == k)].sum()), 1) for k in range(3)]}
o = (own == 2) & (L == pal.ORANGE); h = np.histogram(C[o, 2], bins=np.arange(0, 155, 5), weights=A[o])[0]; rep["cobra_orange_by_z5"] = dict(zip(range(0, 150, 5), np.round(h, 1).tolist()))
w = (own == 2) & (L == pal.WHITE); rep["cobra_white_zmin"] = round(float(np.percentile(C[w, 2], 0.1)), 1)
np.savez("st.npz", V=V, F=F.astype(np.int32), L=L.astype(np.int8), own=own.astype(np.int8), d=best.astype(np.float32)); print(json.dumps(rep)); json.dump(rep, open("t1.json", "w"), indent=1)
