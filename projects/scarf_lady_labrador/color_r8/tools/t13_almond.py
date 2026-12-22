"""t13_almond.py IN.npz OUT.npz [TOL_UP=0.10 MAXD=0.8] : r8d point 8 (FACE_LESSONS E1, section 1 'Almond'): white = each eye's WHOLE
sculpted almond.  Clay test per eye: a face is EYEBALL when its centroid lies within [-0.50, +TOL_UP] mm of the eyeball sphere fitted by
t10_disc.py (disc.json: sphere_c / sphere_r; -0.5 keeps the iris dish) and its normal is within ~37 deg of the sphere's radial direction.
Skin faces on the eyeball that connect (face adjacency, through eyeball faces only, within MAXD mm of the existing white) to the eye's
white become white, or black inside the disc iris circle (IRIS_R).  Lash / lid paint is not touched.  Reports what is left: skin on the
eyeball not reached, black lash lying on the eyeball (outside the iris), white on the lids (resid > 0.15)."""
import sys, os, json
import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import dijkstra
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import fgrid
z = dict(np.load(sys.argv[1])); V = z["v"]; F = z["f"].astype(np.int64); L = z["l"].astype(np.int16).copy()
TOL = float(sys.argv[3]) if len(sys.argv) > 3 else 0.10; MAXD = float(sys.argv[4]) if len(sys.argv) > 4 else 0.8
dj = json.load(open(os.environ["DISC"])); IR = float(os.environ.get("IRIS_R", 0.92))
EYES = {"l": ((-2.18, -0.35), (-6.77, -0.45)), "r": ((4.40, -0.03), (9.05, 0.38))}
o, eu, ev, en = fgrid.frame(); C = V[F].mean(1); q = C - o; a, b = q @ eu, q @ ev
N = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); Ar = 0.5 * np.linalg.norm(N, axis=1); N /= np.maximum(2 * Ar[:, None], 1e-30)
rep = {}
for s, ((ai, bi), (ao, bo)) in [kv for kv in EYES.items() if kv[0] in os.environ.get("ONLY", "lr")]:
    sc = np.array(dj[s]["sphere_c"]); sr = dj[s]["sphere_r"]; ca, cb = dj[s]["disc_fit"]["a"], dj[s]["disc_fit"]["b"]
    amid, bmid, hw = 0.5 * (ai + ao), 0.5 * (bi + bo), 0.5 * abs(ao - ai)
    zone = (np.abs(a - amid) < hw + 0.7) & (np.abs(b - bmid) < 1.8) & (np.linalg.norm(C - sc, axis=1) < sr + 0.8)
    idn = np.flatnonzero(zone); rad = C[idn] - sc; dist = np.linalg.norm(rad, axis=1); res = dist - sr; cosn = (N[idn] * rad).sum(1) / dist
    ball = (res > -0.5) & (res < TOL) & (cosn > 0.8)
    Fn = F[idn]; E = np.sort(np.concatenate([Fn[:, [0, 1]], Fn[:, [1, 2]], Fn[:, [2, 0]]]), 1); fid = np.tile(np.arange(len(idn)), 3); key = E[:, 0] * (len(V) + 1) + E[:, 1]
    o_ = np.argsort(key, kind="stable"); ks = key[o_]; sm = np.flatnonzero(ks[1:] == ks[:-1]); fa, fb = fid[o_][sm], fid[o_][sm + 1]
    w = np.linalg.norm(C[idn][fa] - C[idn][fb], axis=1); ok = ball[fa] & ball[fb]
    G = coo_matrix((w[ok], (fa[ok], fb[ok])), shape=(len(idn),) * 2).tocsr()
    Lz = L[idn]; seed = np.flatnonzero(ball & (Lz == 2))
    d = dijkstra(G, directed=False, indices=seed, min_only=True, limit=MAXD) if len(seed) else np.full(len(idn), np.inf)
    grow = ball & (Lz == 0) & np.isfinite(d)
    inI = np.hypot(a[idn] - ca, b[idn] - cb) < IR
    L[idn[grow & inI]] = 1; L[idn[grow & ~inI]] = 2
    left = ball & (Lz == 0) & ~grow; lashball = ball & (Lz == 1) & ~inI & (res > -0.2); wl = (Lz == 2) & (res > 0.15)
    rep[s] = dict(eyeball_faces=int(ball.sum()), skin_to_white_mm2=round(float(Ar[idn][grow & ~inI].sum()), 4), skin_to_iris_mm2=round(float(Ar[idn][grow & inI].sum()), 4),
                  skin_on_eyeball_left_mm2=round(float(Ar[idn][left].sum()), 4), black_on_eyeball_outside_iris_mm2=round(float(Ar[idn][lashball].sum()), 4),
                  white_on_lids_mm2=round(float(Ar[idn][wl].sum()), 4))
    print(s, rep[s])
z["l"] = L; np.savez(sys.argv[2], **z); json.dump(rep, open(sys.argv[2] + ".json", "w"), indent=1)
