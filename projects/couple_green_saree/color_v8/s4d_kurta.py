"""color_v8 s4d: groom KURTA green -> WHITE (owner decision 2026-12-14 via the coordinator: "kurta is white to its hem;
green belongs to the stole and the dhoti below the hem only").
  1. (KU_TONGUE=1 only) the dhoti green ABOVE the kurta hem (his left front slit beside the stole, 164 mm2): conforming
     cut along the local hem height -> white.  OFF by default: the owner's tongue is on the bride-facing edge (2.);
  2. the wavy green strip along the kurta edge facing the bride, with the green spike at its top (the "2.4 mm tongue") (green components of the groom, u > 12 in his head frame,
     z 60-125, area < 120 mm2, every neighbour face white / gold) -> white, whole components (their edges are already
     the clay panel edge).  Stole (green components touching the gold border, z > 70) and everything else frozen.
usage: s4d_kurta.py in.npz out.npz [--probe]   -> work/s4d_kurta.json"""
import sys, os, json
from pathlib import Path
H0 = Path(__file__).resolve().parent; sys.path.insert(0, str(H0))
import numpy as np, v8
from scipy.spatial import cKDTree
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from face_trace import cut_split
XY = float(os.environ.get("KU_XY", "5.0")); MARG = float(os.environ.get("KU_MARG", "0.3"))
PROBE = "--probe" in sys.argv
z = dict(np.load(sys.argv[1])); OUT = sys.argv[2]
V = z["v"].astype(np.float64); F = z["f"].astype(np.int64); L = z["l"].astype(np.int64)
per = z["person"].astype(np.int64); prot = z["protect"].astype(bool)
akeys = [k for k in ("parent", "s4frame") if k in z]
GREEN, WHITE, GOLD = 4, 2, 3
o, R, U, N, _ = v8.frame("groom")


def comps(L, per):
    E = np.sort(np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]), 1); fid = np.tile(np.arange(len(F)), 3)
    key = E[:, 0] * len(V) + E[:, 1]; o_ = np.argsort(key); k = key[o_]; same = np.flatnonzero(k[1:] == k[:-1])
    a = fid[o_][same]; b = fid[o_][same + 1]
    g = (per == 0) & (L == GREEN); m = g[a] & g[b]
    nc, cc = connected_components(coo_matrix((np.ones(m.sum()), (a[m], b[m])), shape=(len(F), len(F))), directed=False)
    return cc, a, b


c = V[F].mean(1); ar = np.linalg.norm(np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]), axis=1) / 2
cc, a, b = comps(L, per)
g = (per == 0) & (L == GREEN)
ids, cnt = np.unique(cc[g], return_counts=True)
A_ = {i: float(ar[g & (cc == i)].sum()) for i in ids}
dhoti = max(A_, key=A_.get)
rep = dict(dhoti_mm2=round(A_[dhoti], 1))
# 2. strip components
u = (c - o) @ R
strip = []
for i in ids:
    if i == dhoti or A_[i] > 120 or A_[i] < 0.05:
        continue
    s = g & (cc == i)
    if not (np.median(u[s]) > 12 and 60 < np.median(c[s, 2]) < 125):
        continue
    nb = np.concatenate([b[(cc[a] == i) & s[a] & ~s[b]], a[(cc[b] == i) & s[b] & ~s[a]]])
    okn = np.isin(L[nb], [WHITE, GOLD]) | (per[nb] != 0)       # his white / gold, or the bride (her saree touches it)
    if len(nb) and okn.mean() > 0.9:
        strip.append(int(i))
rep["strip_components"] = {str(i): round(A_[i], 2) for i in strip}
# 1. hem field on the dhoti vertices
kw = (per == 0) & (L == WHITE) & (c[:, 2] < 80)
kt = cKDTree(c[kw][:, :2]); zw = c[kw][:, 2]
dg = g & (cc == dhoti)
vs = np.unique(F[dg]); idx = kt.query_ball_point(V[vs][:, :2], XY, workers=-1)
zh = np.array([np.percentile(zw[ii], 5) if len(ii) >= 5 else np.nan for ii in idx])
s = np.full(len(V), np.nan); s[vs] = (zh + MARG) - V[vs][:, 2]          # < 0 above the hem
if os.environ.get("KU_TONGUE", "0") != "1":
    s[:] = np.nan                     # default: the dhoti in his LEFT front slit stays (not on the bride-facing edge)
s[np.unique(F[~dg])] = np.nan
sf0 = np.where(np.isfinite(s[F]).all(1), s[F].mean(1), 1.0)
rep["tongue_faces_mm2_before_cut"] = round(float(ar[dg & (sf0 < 0)].sum()), 3)
if PROBE:
    print(rep); raise SystemExit
extra = [L, per, prot, cc] + [z[kk].astype(np.int64) for kk in akeys]
V, F, outa, ncut = cut_split(V, F, s, extra)
L, per, prot, cc = outa[0], outa[1].astype(np.int64), outa[2].astype(bool), outa[3]
for kk, arr in zip(akeys, outa[4:]):
    z[kk] = arr
s = np.concatenate([s, np.zeros(len(V) - len(s))]); sf = np.where(np.isfinite(s[F]).all(1), s[F].mean(1), 1.0)
ar = np.linalg.norm(np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]), axis=1) / 2
m1 = (per == 0) & (L == GREEN) & (cc == dhoti) & (sf < 0)
m2 = (per == 0) & (L == GREEN) & np.isin(cc, strip)
L[m1 | m2] = WHITE
rep.update(cut=int(ncut), tongue_to_white_mm2=round(float(ar[m1].sum()), 3), strip_to_white_mm2=round(float(ar[m2].sum()), 3))
print(rep)
z.update(v=V.astype(np.float32), f=F.astype(np.int32), l=L.astype(np.uint8), person=per.astype(np.int8), protect=prot)
np.savez(OUT, **z)
json.dump(rep, open(H0 / "work/s4d_kurta.json", "w"), indent=1)
