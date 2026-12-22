"""t8_membrane.py IN.npz OUT.npz [THK=0.30 RING=2 RAD=1.6] : r8d, both OUTER eye corners.  Port of the bust's proven lash-comb fix
(couple_bust_glasses_saree/color_r3m/tools/m1_membrane.py): the sculpted comb past each outer corner is a set of thin clay fins
(~0.5 mm long, much thinner than the nozzle; zoom_all r8c clay rows 0 e-25 / L35 e-25 / R35 e-25 / R60 / R90).  Per corner:
  fin faces = non-eyeball faces within RAD mm (face frame) of the designed outer corner whose inward ray (against the face normal)
              leaves the clay within THK mm (a sheet, never the lid or the head), + RING rings of neighbour faces (the root);
              only connected pieces that hold fin faces are kept;
  every vertex whose faces are all in that patch moves to the membrane over the patch border (uniform Laplace, same triangles).
Eyeball = white faces + black faces inside the designed almond; none of its vertices is ever in the moving set (r6 failed so).
Env ONLY=lr (eyes), FRONT=1 adds the second test of the bust note: faces seen from the front whose ray along -front (frame normal)
leaves within THK (an overhanging lip)."""
import sys, os
import numpy as np
from scipy.sparse import coo_matrix, diags, identity
from scipy.sparse.linalg import spsolve
from scipy.sparse.csgraph import connected_components
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); import fgrid
from qa_az import render as RD  # noqa: E402  (fgrid put scripts/ on the path)
os.environ.setdefault("IRIS_DA", "0.46")
import importlib.util
sp_ = importlib.util.spec_from_file_location("f3", os.path.join(HERE, "f3_eyes.py")); f3 = importlib.util.module_from_spec(sp_); sp_.loader.exec_module(f3)
THK = float(sys.argv[3]) if len(sys.argv) > 3 else 0.30; RING = int(sys.argv[4]) if len(sys.argv) > 4 else 2; RAD = float(sys.argv[5]) if len(sys.argv) > 5 else 1.6
ONLY = os.environ.get("ONLY", "lr"); FRONT = os.environ.get("FRONT", "0") == "1"
z = dict(np.load(sys.argv[1])); V = z["v"].astype(np.float64); F = z["f"].astype(np.int64); L = z["l"].astype(np.int64)
o, eu, ev, en = fgrid.frame(); C = V[F].mean(1); q = C - o; a, b, h = q @ eu, q @ ev, q @ en
P = V.copy(); eyev = np.zeros(len(V), bool); allpatch = np.zeros(len(F), bool); cnt = np.bincount(F.ravel(), minlength=len(V))
for s, e in [kv for kv in f3.EYES.items() if kv[0] in ONLY]:
    (ai, bi), (ao, bo) = e["inner"], e["outer"]; sg = np.sign(ao - ai)
    info = {}; Dd, _ = f3.design_all(np.array([[0.0]]), np.array([[0.0]]), info); aout = Dd[s]["a_out"]; cb = bi + (bo - bi) * ((aout - ai) / (ao - ai))
    if os.environ.get("CENTER") == "eye":   # r8g: the whole lid round the eye (owner "cut that raised skin lashes, make it smooth"), not only the outer corner
        aout, cb = 0.5 * (ai + ao) + float(os.environ.get("SHIFT_A", 0)) * sg, 0.5 * (bi + bo) + float(os.environ.get("SHIFT_B", 0))
    d2 = np.hypot(a - aout, b - cb); box = np.flatnonzero(d2 < RAD + 1.2)
    g = fgrid.grid(V, F, np.isin(np.arange(len(F)), box), o, eu, ev, en, aout - 0.3, aout + 0.3, cb - 0.3, cb + 0.3, 50); hm = np.nanmax(g["h"])
    near = np.zeros(len(F), bool); near[box[h[box] > hm - 2.5]] = True
    idn = np.flatnonzero(near); Dn, _ = f3.design_all(a[idn][None, :], b[idn][None, :], info); alm = np.zeros(len(F), bool); alm[idn] = Dn[s]["alm"].ravel()
    eye = near & ((L == 2) | (alm & (L == 1)))
    if os.environ.get("DISC"):   # r8d try 4: black inside the almond is only the iris when it lies on the sculpted disc; the rest is lash comb (may move)
        import json; dj = json.load(open(os.environ["DISC"]))[s]["disc_fit"]; IR = float(os.environ.get("IRIS_R", 0.92))
        eye = near & ((L == 2) | ((L == 1) & alm & (np.hypot(a - dj["a"], b - dj["b"]) < IR + 0.05)))
    nrm = np.cross(V[F[idn, 1]] - V[F[idn, 0]], V[F[idn, 2]] - V[F[idn, 0]]); nrm /= np.maximum(np.linalg.norm(nrm, axis=1), 1e-15)[:, None]
    NR = np.zeros((len(F), 3)); NR[idn] = nrm
    em = RD.EmbreeIds(V, F[idn]) if hasattr(RD, "EmbreeIds") else None
    cand = np.flatnonzero(near & ~eye & (d2 < RAD) & (sg * (a - aout) > -float(os.environ.get("BACKM", 0.6))))   # r8d try 2: BACKM 1.2 = also the lower-lid comb before the corner
    pr, di = em.cast(C[cand] - 0.003 * NR[cand], -NR[cand]); thin = cand[np.where(pr >= 0, di, np.inf) < THK]
    nf = 0
    if FRONT:
        fr = cand[(NR[cand] @ en) > 0.2]; pr2, di2 = em.cast(C[fr] - 0.003 * en, np.repeat(-en[None, :], len(fr), 0)); add = fr[np.where(pr2 >= 0, di2, np.inf) < THK]
        nf = len(np.setdiff1d(add, thin)); thin = np.union1d(thin, add)
    if os.environ.get("XSEED"):                                   # r8d: faces of the Tripo clay that already cross each other (t14_selfx.py) = fins too
        xs = np.load(os.environ["XSEED"]); xs = xs[near[xs] & ~eye[xs] & (d2[xs] < RAD + 0.5)]; print("  crossing seeds", len(np.setdiff1d(xs, thin))); thin = np.union1d(thin, xs)
    # face adjacency inside `near`
    Fn = F[idn]; E = np.sort(np.concatenate([Fn[:, [0, 1]], Fn[:, [1, 2]], Fn[:, [2, 0]]]), 1); fid = np.tile(np.arange(len(idn)), 3); key = E[:, 0] * (len(V) + 1) + E[:, 1]
    o_ = np.argsort(key, kind="stable"); ks = key[o_]; sm_ = np.flatnonzero(ks[1:] == ks[:-1]); fa, fb = fid[o_][sm_], fid[o_][sm_ + 1]
    ADJ = coo_matrix((np.ones(2 * len(fa)), (np.r_[fa, fb], np.r_[fb, fa])), shape=(len(idn),) * 2).tocsr()
    loc = np.full(len(F), -1); loc[idn] = np.arange(len(idn)); ptl = np.zeros(len(idn), bool); ptl[loc[thin]] = True; eyel = eye[idn]
    for _ in range(RING):
        ptl |= (ADJ @ ptl.astype(float) > 0) & ~eyel
    ix = np.flatnonzero(ptl); nc, lab = connected_components(ADJ[ix][:, ix], directed=False); th = np.zeros(len(idn), bool); th[loc[thin]] = True
    keep = np.isin(lab, np.unique(lab[th[ix]])); ptl[:] = False; ptl[ix[keep]] = True
    pt = np.zeros(len(F), bool); pt[idn[ptl]] = True
    cb_ = np.bincount(F[pt].ravel(), minlength=len(V)); mov = (cb_ > 0) & (cb_ == cnt)
    ve = np.zeros(len(V), bool); ve[F[eye].ravel()] = True; mov &= ~ve; eyev |= ve
    Eg = np.concatenate([F[pt][:, [0, 1]], F[pt][:, [1, 2]], F[pt][:, [2, 0]]])
    W = coo_matrix((np.ones(2 * len(Eg)), (np.r_[Eg[:, 0], Eg[:, 1]], np.r_[Eg[:, 1], Eg[:, 0]])), shape=(len(V),) * 2).tocsr(); W.data[:] = 1
    W = diags(1.0 / np.maximum(np.asarray(W.sum(1)).ravel(), 1)) @ W
    mi = np.flatnonzero(mov); fx = np.flatnonzero(~mov); Wm = W[mi]; A_ = (identity(len(mi)) - Wm[:, mi]).tocsc(); B_ = Wm[:, fx] @ V[fx]
    if len(mi):
        P[mi] = np.stack([spsolve(A_, B_[:, j]) for j in range(3)], 1)
    A0 = 0.5 * np.linalg.norm(np.cross(V[F[pt][:, 1]] - V[F[pt][:, 0]], V[F[pt][:, 2]] - V[F[pt][:, 0]]), axis=1)
    a1 = 0.5 * np.linalg.norm(np.cross(P[F[pt][:, 1]] - P[F[pt][:, 0]], P[F[pt][:, 2]] - P[F[pt][:, 0]]), axis=1)
    mv = np.linalg.norm(P[mi] - V[mi], axis=1) if len(mi) else np.zeros(1)
    print(f"eye {s}: corner ({aout:.2f}, {cb:.2f}) fin faces {len(thin)} (front test +{nf}), patch {pt.sum()} faces {A0.sum():.3f} -> {a1.sum():.3f} mm2, "
          f"moving vertices {len(mi)}, move median {np.median(mv):.3f} max {mv.max():.3f} mm, zero-area {int((a1 < 1e-10).sum())}, eyeball faces {eye.sum()}, labels in patch {dict(zip(*np.unique(L[pt], return_counts=True)))}")
    allpatch |= pt
# r8d: no lid crossing. A moved vertex whose path from its old place crosses a FIXED face (eyeball or lid) stops at 80 % of the way to it.
mvv = np.linalg.norm(P - V, axis=1); mi = np.flatnonzero(mvv > 1e-9); tf = np.zeros(len(V), bool); tf[mi] = True; stat = np.flatnonzero(~tf[F].any(1))
stat = stat[np.linalg.norm(C[stat] - V[mi].mean(0), axis=1) < 25]; emS = RD.EmbreeIds(V, F[stat]); dd = (P[mi] - V[mi]) / mvv[mi, None]
pr, di = emS.cast(V[mi] + 1e-5 * dd, dd); cr = (pr >= 0) & (di < mvv[mi] - 1e-5); P[mi[cr]] = V[mi[cr]] + 0.8 * di[cr, None] * dd[cr]
print("vertices stopped before crossing a fixed face:", int(cr.sum()))
print("eyeball vertices moved:", int((np.linalg.norm(P - V, axis=1)[eyev] > 0).sum()))
z["v"] = P.astype(z["v"].dtype); np.savez(sys.argv[2], **z); np.save(sys.argv[2].replace(".npz", "_patch.npy"), allpatch)
