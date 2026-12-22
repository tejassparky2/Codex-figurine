"""t12_rim.py IN.npz OUT.npz [W1=1.25 MU=0.15] : r8d, both LOWER lids (crinkle / comb and the dark crease line seen from below).
Port of the bust's proven bust/color_r3n/tools/n2_rim.py (biharmonic + Laplace fill, same triangles; FACE_LESSONS K3: 1.25 mm,
0.75 mm left a ridge).  Per eye: eyeball = white faces + the iris on the sculpted disc (DISC env, t10_disc.py); the eyeball-to-lid
border vertices nearer the designed LOWER lid curve than the upper one seed a geodesic distance (Dijkstra on mesh edges); lid vertices
within W1 mm of it, nearer the lower curve, move to the minimiser of |Lp x|^2 + MU x'Lp x with everything else fixed (2 rings).
Eyeball vertices never move (asserted).  Labels unchanged."""
import sys, os, json
import numpy as np, scipy.sparse as S, scipy.sparse.linalg as SL
from scipy.sparse.csgraph import dijkstra
from scipy.spatial import cKDTree
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); import fgrid
os.environ.setdefault("IRIS_DA", "0.46")
import importlib.util
sp_ = importlib.util.spec_from_file_location("f3", os.path.join(HERE, "f3_eyes.py")); f3 = importlib.util.module_from_spec(sp_); sp_.loader.exec_module(f3)
W1 = float(sys.argv[3]) if len(sys.argv) > 3 else 1.25; MU = float(sys.argv[4]) if len(sys.argv) > 4 else 0.15; ONLY = os.environ.get("ONLY", "lr")
z = dict(np.load(sys.argv[1])); V = z["v"].astype(float); F = z["f"].astype(np.int64); L = z["l"].astype(int)
o, eu, ev, en = fgrid.frame(); C = V[F].mean(1); qc = C - o; ac, bc, hc = qc @ eu, qc @ ev, qc @ en; qv = V - o; av, bv, hv = qv @ eu, qv @ ev, qv @ en
dj = json.load(open(os.environ["DISC"])); IR = float(os.environ.get("IRIS_R", 0.92)); info = {}
Dd, _ = f3.design_all(np.zeros((1, 1)), np.zeros((1, 1)), info)
P = V.copy(); eyev_all = np.zeros(len(V), bool); rep = {}
for s, e in [kv for kv in f3.EYES.items() if kv[0] in ONLY]:
    (ai, bi), (ao, bo) = e["inner"], e["outer"]; amid = 0.5 * (ai + ao); bmid = 0.5 * (bi + bo)
    up_c, lo_c = Dd[s]["up_curve"], Dd[s]["lo_curve"]; tu, tl = cKDTree(up_c), cKDTree(lo_c)
    zone_f = (np.abs(ac - amid) < 4.2) & (np.abs(bc - bmid) < 2.6) & (np.linalg.norm(qc, axis=1) < 16)
    # front surface only (no back of the head): faces within 3 mm of the front height at their (a, b)
    g = fgrid.grid(V, F, zone_f, o, eu, ev, en, amid - 4.2, amid + 4.2, bmid - 2.6, bmid + 2.6, 40); hm = fgrid.sample(np.where(np.isfinite(g["h"]), g["h"], -99.0), g, C, -99)
    zone_f &= hc > hm - 3.0
    eye = zone_f & ((L == 2) | ((L == 1) & (np.hypot(ac - dj[s]["disc_fit"]["a"], bc - dj[s]["disc_fit"]["b"]) < IR + 0.05)))
    near = np.zeros(len(V), bool); near[F[zone_f].ravel()] = True
    mine = np.zeros(len(V), bool); mine[F[eye].ravel()] = True; other = np.zeros(len(V), bool); other[F[zone_f & ~eye].ravel()] = True
    xy = np.c_[av, bv]; bd = np.flatnonzero(mine & other); du = tu.query(xy[bd])[0]; dl = tl.query(xy[bd])[0]; UP = os.environ.get("UPPER") == "1"; low = bd[du < dl + 0.02] if UP else bd[dl < du + 0.02]
    if UP and os.environ.get("UPGEOM") == "1":            # r8g: upper half by the disc centre (her left eye's design curves sit off the paint)
        cbd = dj[s]["disc_fit"]["b"]; low = bd[bv[bd] > cbd - 0.1]
    E_ = np.unique(np.sort(np.r_[F[zone_f][:, [0, 1]], F[zone_f][:, [1, 2]], F[zone_f][:, [2, 0]]], 1), axis=0)
    ln = np.linalg.norm(V[E_[:, 0]] - V[E_[:, 1]], axis=1); G = S.coo_matrix((ln, (E_[:, 0], E_[:, 1])), shape=(len(V),) * 2).tocsr()
    d = dijkstra(G, directed=False, indices=low, min_only=True, limit=W1 + 1.0)
    upside = tu.query(xy)[0] < tl.query(xy)[0]
    if UP and os.environ.get("UPGEOM") == "1": upside = bv > dj[s]["disc_fit"]["b"] - 0.3
    sel = (near & ~mine & (d < W1) & ((tu.query(xy)[0] < W1 + 0.1) | (os.environ.get("UPGEOM") == "1")) & upside) if UP else (near & ~mine & (d < W1) & (tl.query(xy)[0] < W1 + 0.1) & ~upside)   # r8g UPPER=1: the upper lid (raised lash clay)
    if os.environ.get("FIXBLACK") == "1":     # r8g: the lash band (black) stays where it is; only the skin clay above it is smoothed
        bv = np.zeros(len(V), bool); bv[F[zone_f & (L == 1)].ravel()] = True; sel &= ~bv
    R = np.flatnonzero(sel)
    for _ in range(2):
        m = np.zeros(len(V), bool); m[R] = True; n2 = m.copy(); n2[E_[m[E_[:, 0]], 1]] = True; n2[E_[m[E_[:, 1]], 0]] = True; R = np.flatnonzero(n2)
    lo_ = np.full(len(V), -1); lo_[R] = np.arange(len(R)); ee = E_[(lo_[E_] >= 0).all(1)]; a_, b_ = lo_[ee[:, 0]], lo_[ee[:, 1]]
    A = S.coo_matrix((np.ones(2 * len(a_)), (np.r_[a_, b_], np.r_[b_, a_])), shape=(len(R),) * 2).tocsr(); Lp = S.identity(len(R)) - S.diags(1 / np.maximum(np.asarray(A.sum(1)).ravel(), 1)) @ A
    fr = np.flatnonzero(sel[R]); fx = np.flatnonzero(~sel[R]); Q = (Lp.T @ Lp + MU * Lp).tocsr()
    X = SL.spsolve(Q[fr][:, fr].tocsc(), -(Q[fr][:, fx] @ P[R[fx]])); mv = np.linalg.norm(X - P[R[fr]], axis=1); P[R[fr]] = X
    assert not (sel & mine).any(); eyev_all |= mine
    rep[s] = dict(lower_seed_vertices=int(len(low)), moved_vertices=int(len(fr)), move_p50_p95_max=[round(float(x), 3) for x in np.percentile(mv, (50, 95, 100))])
    print(s, rep[s])
A0 = 0.5 * np.linalg.norm(np.cross(P[F[:, 1]] - P[F[:, 0]], P[F[:, 2]] - P[F[:, 0]]), axis=1)
n0 = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); n1 = np.cross(P[F[:, 1]] - P[F[:, 0]], P[F[:, 2]] - P[F[:, 0]])
chg = np.flatnonzero(np.linalg.norm(P - V, axis=1)[F].max(1) > 0); flip = int(((n0[chg] * n1[chg]).sum(1) < 0).sum())
print("eyeball vertices moved:", int((np.linalg.norm(P - V, axis=1)[eyev_all] > 0).sum()), "zero-area:", int((A0 < 1e-12).sum()), "faces touched", len(chg), "faces flipped vs before", flip)
z["v"] = P; np.savez(sys.argv[2], **z)
