"""v12_clay.py IN.npz OUT.npz [--dbg DIR] : clay fixes BEFORE the v12 repaint (FACE_LESSONS L2 / K2 / B2, "clay follows paint"):
 1. forehead baby-hair wisps (thin carved strands in front of the hair mass, 3 groups: parting right, parting left, left temple in the
    owner's front view) -> smoothed away with scripts/auto/clay_smooth.smooth_along (solid hair, owner rule 2026-11-18; they printed as
    skin / black specks every round).  Polylines picked on renders/p12/w*_clay.png (front ortho, 100 px/mm, world x / z).
 2. the sculpted lash comb on both upper lids (teeth on the lash ridge) -> smoothed into one bevel (bust r3m method, owner OK
    2026-12-16): smooth_along over the ridge centre line (from work/eyemask_*.npz 'lash', skeleton by columns), eyeball vertices locked
    (K4: every vertex of a face inside the traced opening is put back).
Method (v12b, after the height-field smooth_along left the overhanging blades crumpled): the bust r3m MEMBRANE (m1_membrane.py):
every face whose centroid lies within a tube round the line is the patch; every vertex whose faces are all in the patch moves to the
uniform-Laplace solution with the patch border fixed (blades and flap undersides included); eyeball vertices never move.
Faces, labels and every other array unchanged; only v moves."""
import sys, argparse
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parents[4]; sys.path[:0] = [str(ROOT), str(ROOT / "scripts"), str(ROOT / "scripts" / "auto")]
from clay_smooth import smooth_along
from scipy.spatial import cKDTree
from scipy.sparse import coo_matrix, diags, identity
from scipy.sparse.linalg import spsolve
from qa_az import render as RD
ap = argparse.ArgumentParser(); ap.add_argument("inp"); ap.add_argument("out"); ap.add_argument("--no_lash", action="store_true"); ap.add_argument("--no_wisp", action="store_true")
ap.add_argument("--wr", type=float, default=0.38); ap.add_argument("--lr", type=float, default=0.36); ap.add_argument("--lf", type=float, default=0.25); ap.add_argument("--lw", type=float, default=0.9)
a = ap.parse_args()
z = dict(np.load(a.inp)); V0 = z["v"].astype(np.float64); F = z["f"].astype(np.int64); L = z["l"]
V = V0.copy(); W = Path(a.inp).parent
WISPS = [  # (x, z) world, front view; each strand its own line
    [(-31.10, 137.85), (-29.8, 136.2), (-28.40, 134.45)],
    [(-29.40, 136.20), (-28.90, 135.40), (-28.40, 134.40)],                 # second pass on the lower ends (left a line at r 0.38)
    [(-30.75, 138.00), (-29.5, 136.6), (-28.15, 135.05)],
    [(-29.50, 137.20), (-28.20, 136.10)],
    [(-31.50, 137.55), (-31.60, 136.75)],
    [(-32.05, 136.45), (-32.45, 135.30)],
    [(-32.85, 136.30), (-33.20, 135.20), (-34.00, 134.65), (-35.15, 134.40)],
    [(-34.40, 135.45), (-35.80, 134.75)],
    [(-42.15, 132.00), (-42.50, 130.80), (-43.10, 130.00), (-43.80, 129.35)],
    [(-41.15, 133.05), (-41.50, 131.20), (-42.00, 130.30)],
]
E = RD.EmbreeIds(V, F)
def on_front(pts):
    P = np.array([[x, -200.0, zz] for x, zz in pts]); prim, dist = E.cast(P, np.repeat([[0, 1.0, 0]], len(P), 0))
    assert (prim >= 0).all(), pts
    return P + dist[:, None] * np.array([0, 1.0, 0])
def dens(P, step=0.12):
    out = [P[0]]
    for p, q in zip(P[:-1], P[1:]):
        n = max(1, int(np.ceil(np.linalg.norm(q - p) / step))); out += [p + (q - p) * k / n for k in range(1, n + 1)]
    return np.array(out)
Cc0 = V0[F].mean(1)
def membrane(P, r, lockv, tag):
    global V
    lo, hi = P.min(0) - r - 0.2, P.max(0) + r + 0.2; cand = np.flatnonzero(((Cc0 >= lo) & (Cc0 <= hi)).all(1))
    d, _ = cKDTree(P).query(Cc0[cand]); pt = np.zeros(len(F), bool); pt[cand[d < r]] = True
    cnt = np.bincount(F.ravel(), minlength=len(V)); cb = np.bincount(F[pt].ravel(), minlength=len(V)); mov = (cb > 0) & (cb == cnt) & ~lockv
    Eg = np.concatenate([F[pt][:, [0, 1]], F[pt][:, [1, 2]], F[pt][:, [2, 0]]])
    Wm = coo_matrix((np.ones(2 * len(Eg)), (np.r_[Eg[:, 0], Eg[:, 1]], np.r_[Eg[:, 1], Eg[:, 0]])), shape=(len(V),) * 2).tocsr(); Wm.data[:] = 1
    Wm = diags(1.0 / np.maximum(np.asarray(Wm.sum(1)).ravel(), 1)) @ Wm
    mi = np.flatnonzero(mov); fx = np.flatnonzero(~mov); A_ = (identity(len(mi)) - Wm[mi][:, mi]).tocsc(); B_ = Wm[mi][:, fx] @ V[fx]
    new = np.stack([spsolve(A_, B_[:, j]) for j in range(3)], 1); mv = np.linalg.norm(new - V[mi], axis=1); V[mi] = new
    print(f"  {tag}: patch {int(pt.sum())} faces, moved {len(mi)} vertices, median {np.median(mv):.3f} max {mv.max():.3f} mm", flush=True)
if not a.no_wisp:
    for w in WISPS:
        P = dens(on_front(w), 0.04); membrane(P, a.wr, np.zeros(len(V), bool), f"wisp {w[0]}")
# lash ridge centre lines
if not a.no_lash:
    lock = np.zeros(len(V), bool)
    for name in ("R", "L"):
        m = np.load(W / f"eyemask_{name}.npz"); ppm = float(m["ppm"]); hw = float(m["hw"]); c, s_, u_, d_ = m["c"], m["s"], m["u"], m["d"]
        op, lash, dd = m["op"], m["lash"], m["dd"]
        # eyeball lock: vertices of faces whose centroid is in the opening and seen in the eye view
        Cc = V0[F].mean(1); rel = Cc - c; x = (rel @ s_ + hw) * ppm - 0.5; y = (hw - rel @ u_) * ppm - 0.5; t = rel @ d_
        inw = (x >= 0) & (x < op.shape[1] - 1) & (y >= 0) & (y < op.shape[0] - 1); idx = np.flatnonzero(inw)
        xi, yi = np.round(x[idx]).astype(int), np.round(y[idx]).astype(int); inop = op[yi, xi] & (np.abs(t[idx] - dd[yi, xi]) < 0.08)
        eyef = idx[inop]; eyef = np.union1d(eyef, np.flatnonzero((L == 2) & (np.linalg.norm(Cc - c, axis=1) < 4)))
        lock[F[eyef].ravel()] = True
        ys, xs = np.nonzero(lash); pts = []
        for xc in range(xs.min(), xs.max() + 1, 6):
            sel = np.abs(xs - xc) <= 3
            if sel.sum() < 3: continue
            yc = ys[sel].mean(); xm = xs[sel].mean(); yy, xx = int(round(yc)), int(round(xm))
            tt = dd[yy, xx]; pts.append(c + ((xm + 0.5) / ppm - hw) * s_ + (hw - (yc + 0.5) / ppm) * u_ + tt * d_)
        P = dens(np.array(pts), 0.08)
        print(name, "lash line", len(pts), "pts, length", round(float(np.linalg.norm(np.diff(P, axis=0), axis=1).sum()), 2), "mm; eyeball verts locked", int(lock.sum()))
        membrane(dens(np.array(pts), 0.03), a.lr, lock, f"lash {name}")
        # outer end: the comb's tail teeth stand further out -> second pass, wider tube, line extended 0.7 mm along its end tangent
        Pp = np.array(pts);
        if abs(Pp[0, 0] + 31.5) > abs(Pp[-1, 0] + 31.5): Pp = Pp[::-1]
        k = int(len(Pp) * 0.65); tail = Pp[k:]; tg = tail[-1] - tail[-4]; tg /= np.linalg.norm(tg)
        tail = np.vstack([tail, tail[-1] + tg * 0.35, tail[-1] + tg * 0.7])
        for _ in range(2): membrane(dens(tail, 0.03), a.lr + 0.22, lock, f"lash {name} outer")
    V[lock] = V0[lock]
mv = np.linalg.norm(V - V0, axis=1); print("moved", int((mv > 1e-4).sum()), "vertices, max", round(float(mv.max()), 3), "mm")
z["v"] = V.astype(np.float32); np.savez(a.out, **z)
