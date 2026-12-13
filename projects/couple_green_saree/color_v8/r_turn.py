"""color_v8 renders: per person 4-side turnaround (front/right/back/left, one locked lens) in filament colours (flat)
and grey clay, plus close-ups of the skin pieces below the head (hands/arms; the biggest skin clusters, front and
-35/+35) and the earrings/nath.  Person = the npz person ids (0 groom, 1 bride).
usage: r_turn.py in.npz TAG   -> renders/<TAG>_turn_<who>_<mode>.jpg, renders/<TAG>_hands_<who>.jpg"""
import sys
from pathlib import Path
H = Path(__file__).resolve().parent
sys.path.insert(0, str(H))
import numpy as np, v8, rv
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
sys.path.insert(0, str(H.parents[2] / "scripts"))
import meshops

z = np.load(sys.argv[1]); TAG = sys.argv[2]
V = z["v"].astype(np.float32); F = z["f"].astype(np.int64); L = z["l"].astype(np.int16); per = z["person"].astype(int)
for who, pid in (("groom", 0), ("bride", 1)):
    m = per == pid
    rm = -np.ones(len(V), np.int64); vs = np.unique(F[m]); rm[vs] = np.arange(len(vs))
    Vp, Fp, Lp = V[vs], rm[F[m]], L[m]
    lk = rv.Look(Vp, Fp, Lp)
    lo, hi = Vp.min(0), Vp.max(0); cen = (lo + hi) / 2; half = float(max(hi[2] - lo[2], 1) / 2 * 1.04)
    for mode in ("flat", "grey"):
        im = rv.turnaround(lk, W=520, Hh=1000, mode=mode, centre=cen, half=half, title=f"{who} {mode}")
        im.convert("RGB").save(H / f"renders/{TAG}_turn_{who}_{mode}.jpg", quality=90)
    # skin clusters below the head
    o, R, U, N, D = v8.frame(who)
    c = Vp[Fp].mean(1)
    sk = (Lp == v8.SKIN) & (c[:, 2] < o[2] - 22)
    fa, fb, _ = meshops.face_adjacency(Fp, len(Vp))
    e = sk[fa] & sk[fb]
    nc, cp = connected_components(coo_matrix((np.ones(e.sum()), (fa[e], fb[e])), shape=(len(Fp),) * 2), directed=False)
    _, ar = meshops.face_normals_areas(Vp.astype(float), Fp)
    sz = np.bincount(cp[sk], ar[sk], nc)
    tiles = []
    for k in np.argsort(-sz)[:3]:
        if sz[k] < 20:
            continue
        sel = sk & (cp == k); p = c[sel].mean(0); ext = float(np.ptp(c[sel], axis=0).max())
        hf = min(max(ext / 2 * 1.1, 6), 16)
        for yw in (0, -35, 35):
            img, _ = lk.shot(p, hf, yw, 0, 420, mode="flat"); tiles.append(rv.label(img, f"{who} skin piece {sz[k]:.0f} mm2 y{yw}"))
    if tiles:
        rv.grid(tiles, 3).convert("RGB").save(H / f"renders/{TAG}_hands_{who}.jpg", quality=90)
    print(who, "ok")
