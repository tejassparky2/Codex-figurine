"""compose.py: FACE2 bride.  A = face_features (texture brows, --no-cut), B = the same with --brow-clay (--no-cut, same
refined mesh).  B's clay-snapped brow is taken for the bride's RIGHT brow (x < face centre: it follows the sculpted pad
to the end of the tail); B broke the LEFT brow (holes), so A is kept there.  Then the two edge_cut passes of
face_features, small enclosed specks (< MIN mm2) of skin/black in the face zone flipped, and restore_keep (gold, red,
green exactly as in bride_clean)."""
import sys, json
from pathlib import Path
import numpy as np
ROOT = Path(r"C:/Users/tejas/Documents/figurines")
for p in ("scripts", "", "scripts/qa", "scripts/auto"):
    sys.path.insert(0, str(ROOT / p))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import edge_cut as EC
import face_features as FF
from scipy import sparse
from scipy.sparse.csgraph import connected_components
W = Path(sys.argv[1]); OUT = sys.argv[2]; MIN = float(sys.argv[3]) if len(sys.argv) > 3 else 0.08
ANAME = sys.argv[4] if len(sys.argv) > 4 else "nc_A"
a = np.load(W / f"{ANAME}.npz"); b = np.load(W / "nc_B.npz"); z0 = np.load(W / "in.npz")
V, F = a["v"], a["f"]; LA = a["l"].astype(np.int64); LB = b["l"].astype(np.int64); par = a["parent"]
L_in = z0["l"].astype(np.int64)
rep = json.load(open(W / f"{ANAME}.json"))["faces"][0]; fc = np.array(rep["at"]); iod = rep["iod_mm"]
c = V[F].mean(1)
from scipy.spatial import cKDTree
PA = a["protect"].astype(bool)
browA = PA & (LA == 1) & (c[:, 2] > 175.6) & (c[:, 1] < -2)
rbA = browA & (c[:, 0] < fc[0])
hairA = (LA == 1) & ~PA
sub = np.flatnonzero(np.linalg.norm(c - fc, axis=1) < 2.6 * iod)
dist = lambda m, r: np.isfinite(cKDTree(c[np.flatnonzero(m)]).query(c[sub], distance_upper_bound=r)[0])
near_rb = np.zeros(len(F), bool); near_rb[sub] = dist(rbA, 2.5)
near_hair = np.zeros(len(F), bool); near_hair[sub] = dist(hairA, 0.3)
add = (LB == 1) & (LA == 0) & near_rb & (c[:, 0] < fc[0]) & (c[:, 2] > 173.8)
rem = (LB == 0) & (LA == 1) & rbA
L = LA.copy(); L[add] = 1; L[rem] = 0
print("from B (right brow on the clay pad): +", round(float(0), 1), int(add.sum()), "faces black,", int(rem.sum()), "faces back to skin")
# brow majority filter (radius R mm, area weighted) in a 0.8 mm band round both brows: takes the ragged fragments off the
# tail ends (the oblique temple) without moving the long edges more than ~R
white = np.zeros(len(F), bool); white[sub] = dist(LA == 2, 1.0)
lashA = PA & (LA == 1) & white                       # iris + lash: the majority filter stays 0.3 mm away from them
nlash = np.zeros(len(F), bool); nlash[sub] = dist(lashA, 0.3)
browN = (L == 1) & (PA | add) & (c[:, 2] > 175.4) & ~lashA
band = np.zeros(len(F), bool); band[sub] = dist(browN, 0.8)
farhair = np.zeros(len(F), bool); farhair[sub] = ~dist(browN, 1.5); farhair &= (L == 1)
nfh = np.zeros(len(F), bool); nfh[sub] = dist(farhair, 0.25)
band &= ~nfh & ~nlash & np.isin(L, (0, 1)) & (c[:, 2] > 175.4)
ar0 = np.linalg.norm(np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]), axis=1) / 2
bi = np.flatnonzero(band); T = cKDTree(c[bi])
for it in range(2):
    nbr = T.query_ball_point(c[bi], 0.18)
    blk = (L[bi] == 1).astype(float) * ar0[bi]; tot = ar0[bi]
    frac = np.array([blk[n].sum() / tot[n].sum() for n in nbr])
    newl = np.where(frac > 0.5, 1, 0)
    ch = newl != L[bi]; L[bi] = newl
    print(f"brow majority pass {it}: {int(ch.sum())} faces, {ar0[bi][ch].sum():.3f} mm2")
keep_ids = [3, 4, 5]
keep_in = np.isin(L_in, keep_ids); KEEPm = keep_in[par]
zone = np.linalg.norm(c - fc, axis=1) < 2.6 * iod
kz = np.flatnonzero(KEEPm & zone); zi = np.flatnonzero(zone)
d_, _ = cKDTree(c[kz]).query(c[zi], distance_upper_bound=0.4); zone[zi[np.isfinite(d_)]] = False; zone &= ~KEEPm
# specks: enclosed skin / black / white pieces < MIN mm2 inside the zone take the colour around them
ar = np.linalg.norm(np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]), axis=1) / 2
def specks(L, zone):
    idx = np.flatnonzero(zone); loc = -np.ones(len(F), np.int64); loc[idx] = np.arange(len(idx))
    e = np.concatenate([F[idx][:, [0, 1]], F[idx][:, [1, 2]], F[idx][:, [2, 0]]]); fid = np.tile(idx, 3)
    e = np.sort(e, 1); o = np.lexsort((e[:, 1], e[:, 0])); e, fid = e[o], fid[o]
    same = (e[1:] == e[:-1]).all(1); fa, fb = fid[:-1][same], fid[1:][same]
    sl = L[fa] == L[fb]
    G = sparse.coo_matrix((np.ones(sl.sum()), (loc[fa[sl]], loc[fb[sl]])), shape=(len(idx), len(idx)))
    n, comp = connected_components(G, directed=False)
    car = np.bincount(comp, ar[idx], n)
    nflip = 0; L2 = L.copy()
    small = np.flatnonzero(car < MIN)
    if len(small):
        dl = ~sl; ca, cb = comp[loc[fa[dl]]], comp[loc[fb[dl]]]
        for s_, t_ in ((ca, fb[dl]), (cb, fa[dl])):
            pass
        # neighbour colour per small comp (majority by edge count)
        nb = {}
        for comp_a, other in ((ca, L[fb[dl]]), (cb, L[fa[dl]])):
            m = np.isin(comp_a, small)
            for k, v in zip(comp_a[m], other[m]):
                nb.setdefault(int(k), []).append(int(v))
        for k, vs in nb.items():
            vs = np.array(vs); vals, cnt = np.unique(vs, return_counts=True)
            if vals[cnt.argmax()] in keep_ids:
                continue
            mem = idx[comp == k]
            if L[mem[0]] in keep_ids:
                continue
            L2[mem] = vals[cnt.argmax()]; nflip += 1
    return L2, nflip, float(sum(ar[idx[np.isin(comp, small)]]))
# EYES: the accepted (bride_clean) eyes, then the corner step (eyes_clay.grow_white: the white fills the lower inner /
# outer corner wedges up to the clay lid rims, inside the eye almond)
Lacc = L_in[par]
fc2 = fc
sub9 = np.flatnonzero((np.linalg.norm(c - fc, axis=1) < 9) & (c[:, 1] < -1))
eye = np.zeros(len(F), bool)
for LL in (L, Lacc):
    w_ = sub9[LL[sub9] == 2]; Tw = cKDTree(c[w_])
    blk = sub9[(LL[sub9] == 1) & (c[sub9, 2] < 176.3)]
    eye[w_] = True; eye[blk[np.isfinite(Tw.query(c[blk], distance_upper_bound=1.0)[0])]] = True
e_ = np.flatnonzero(eye); reg = np.zeros(len(F), bool)
reg[sub9[np.isfinite(cKDTree(c[e_]).query(c[sub9], distance_upper_bound=0.3)[0])]] = True; reg &= c[:, 2] < 176.3
L[reg] = Lacc[reg]
import eyes_clay as EY
from qa_az import render as RD
from qa_az.core import Part
kap = np.load(W / "kappa_0.12.npy") if (W / "kappa_0.12.npy").exists() else None
Pp = Part(V, F, L); Ee = RD.EmbreeIds(V, F)
wc = c[Lacc == 2]
cents = [wc[wc[:, 0] < fc[0]].mean(0), wc[wc[:, 0] > fc[0]].mean(0)]
L, dbg = EY.grow_white(Pp, Ee, L, cents, RD.view_dir(0, 0), kap, KR=0.35, reach=0.5)
print("eye corners: skin -> white faces", [g["to_w"] for g in dbg])
L, nf, sa = specks(L, zone); print(f"specks before cut: {nf} pieces flipped ({sa:.3f} mm2 small pieces)")
V1, F1, L1, p1 = EC.cut_region(V, F, L, zone, sigma=0.10, drift=0.12, band=0.4, valley_k0=0)
V2, F2, L2, p2 = EC.cut_region(V1, F1, L1, zone[p1]); pc = p1[p2]
par2 = par[pc]
L2, nres = FF.restore_keep(L2, L_in, par2, keep_in, keep_ids)
print("restored keep faces:", nres)
d = {k: a[k] for k in a.files}
nF = len(F)
for k in list(d):
    v = d[k]
    if k not in ("v", "f") and getattr(v, "shape", None) and len(v) == nF:
        d[k] = v[pc]
d["v"], d["f"], d["l"], d["parent"] = V2, F2, L2.astype(a["l"].dtype), par2
d["protect"] = d["protect"].astype(bool) | keep_in[par2]
cc = V2[F2].mean(1)
fz = (cc[:, 0] > -6.13) & (cc[:, 0] < 43.16) & (cc[:, 1] > -22.55) & (cc[:, 1] < 6.70) & (cc[:, 2] > 149.5) & (cc[:, 2] < 198.9)
ob = ~fz & (d["l"] != L_in[par2]); d["l"][ob] = L_in[par2][ob]
print("outside the face zone reverted to bride_clean:", int(ob.sum()), "faces")
np.savez(OUT, **d); print(OUT, len(F2), "faces")
