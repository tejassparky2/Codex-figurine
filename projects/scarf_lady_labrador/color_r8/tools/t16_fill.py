"""t16_fill.py IN.npz OUT.npz [RING=0.30 RAD=2.2] : r8e, her RIGHT outer eye corner (env CORNER=a,b, default the f3 'l' outer
corner -6.79,-0.45).  The Tripo clay there crosses itself (t14_selfx.py: 72 faces left after r8d); paint cannot fix it.
  1. region = faces within RAD mm (face frame a, b) of the corner, front surface; crossing faces = triangle-triangle crossings inside it;
  2. patch = crossing faces + every face within RING mm of them, never an eyeball face (white, or black inside the disc iris circle);
     grown by rings until it is ONE disc (one boundary loop, Euler 1);
  3. the patch is deleted and the hole re-triangulated in the plane of its boundary loop (Delaunay of the loop + inner points at the loop's
     own spacing, only triangles inside the loop; every loop edge must come back), new inner vertices lifted by a BIHARMONIC fill
     (boundary loop + one outer ring fixed = tangent-continuous with the lid and cheek); face orientation matched to the old mesh;
  4. new faces: skin (labels / frgb / parent from the nearest deleted face); the lash band is painted afterwards (t11_tail.py ONLY=l).
Prints: crossing faces before / after in the region, patch size, loop count, eyeball vertices moved (0 by construction)."""
import sys, os, json
import numpy as np, scipy.sparse as S, scipy.sparse.linalg as SL
from scipy.spatial import cKDTree, Delaunay
from matplotlib.path import Path as MPath
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); import fgrid
RING = float(sys.argv[3]) if len(sys.argv) > 3 else 0.30; RAD = float(sys.argv[4]) if len(sys.argv) > 4 else 2.2
CA, CB = [float(x) for x in os.environ.get("CORNER", "-6.79,-0.45").split(",")]
dj = json.load(open(os.environ["DISC"])); IR = float(os.environ.get("IRIS_R", 0.92)); EYE = os.environ.get("EYE", "l")
z = dict(np.load(sys.argv[1])); V = z["v"].astype(float); F = z["f"].astype(np.int64); L = z["l"].astype(np.int64)
o, eu, ev, en = fgrid.frame()
def frame(P): q = P - o; return q @ eu, q @ ev, q @ en
C = V[F].mean(1); a, b, h = frame(C)
def seg_hits(P0, P1, Ta):
    d = P1 - P0; e1 = Ta[:, 1] - Ta[:, 0]; e2 = Ta[:, 2] - Ta[:, 0]; p = np.cross(d, e2); det = (e1 * p).sum(1); ok = np.abs(det) > 1e-14
    inv = np.where(ok, 1 / np.where(ok, det, 1), 0); s = P0 - Ta[:, 0]; u = (s * p).sum(1) * inv; q = np.cross(s, e1); v = (d * q).sum(1) * inv; t = (e2 * q).sum(1) * inv
    eps = 1e-7; return ok & (u > eps) & (v > eps) & (u + v < 1 - eps) & (t > eps) & (t < 1 - eps)
def crossing(Vx, Fx, ids):
    Cx = Vx[Fx[ids]].mean(1); rf = np.linalg.norm(Vx[Fx[ids]] - Cx[:, None], axis=2).max(1); tr = cKDTree(Cx)
    pr = tr.query_pairs(2 * np.percentile(rf, 99.5) + 1e-9, output_type="ndarray"); I, J = pr[:, 0], pr[:, 1]
    k = np.linalg.norm(Cx[I] - Cx[J], axis=1) < rf[I] + rf[J]; I, J = I[k], J[k]
    sh = (Fx[ids[I]][:, :, None] == Fx[ids[J]][:, None, :]).any((1, 2)); I, J = I[~sh], J[~sh]
    TA, TB = Vx[Fx[ids[I]]], Vx[Fx[ids[J]]]; hit = np.zeros(len(I), bool)
    for u, w in ((0, 1), (1, 2), (2, 0)): hit |= seg_hits(TA[:, u], TA[:, w], TB) | seg_hits(TB[:, u], TB[:, w], TA)
    return np.unique(np.r_[ids[I[hit]], ids[J[hit]]]), int(hit.sum())
# region: front surface near the corner
reg0 = np.flatnonzero((np.hypot(a - CA, b - CB) < RAD) & (np.linalg.norm(C - (o + CA * eu + CB * ev), axis=1) < RAD + 4))
g = fgrid.grid(V, F, np.isin(np.arange(len(F)), reg0), o, eu, ev, en, CA - RAD, CA + RAD, CB - RAD, CB + RAD, 40)
hm = fgrid.sample(np.where(np.isfinite(g["h"]), g["h"], -99.0), g, C[reg0], -99); reg = reg0[h[reg0] > hm - 2.0]
X, npairs = crossing(V, F, reg); print("region faces", len(reg), "crossing faces", len(X), "pairs", npairs)
# eyeball faces (never deleted)
ca, cb = dj[EYE]["disc_fit"]["a"], dj[EYE]["disc_fit"]["b"]
eyeball = (L == 2) | ((L == 1) & (np.hypot(a - ca, b - cb) < IR + 0.05))
# face adjacency in the region
def adjacency(ids):
    Fn = F[ids]; E = np.sort(np.concatenate([Fn[:, [0, 1]], Fn[:, [1, 2]], Fn[:, [2, 0]]]), 1); fid = np.tile(np.arange(len(ids)), 3)
    key = E[:, 0] * (len(V) + 1) + E[:, 1]; o_ = np.argsort(key, kind="stable"); ks = key[o_]; sm = np.flatnonzero(ks[1:] == ks[:-1])
    fa, fb = fid[o_][sm], fid[o_][sm + 1]; return S.coo_matrix((np.ones(2 * len(fa)), (np.r_[fa, fb], np.r_[fb, fa])), shape=(len(ids),) * 2).tocsr()
ADJ = adjacency(reg); loc = np.full(len(F), -1); loc[reg] = np.arange(len(reg))
pt = np.zeros(len(reg), bool)
if len(X):
    d = cKDTree(C[X]).query(C[reg])[0]; pt = (d < RING) & ~eyeball[reg]
def loops_of(mask):
    ids = reg[mask]; Fn = F[ids]; he = np.concatenate([Fn[:, [0, 1]], Fn[:, [1, 2]], Fn[:, [2, 0]]]); key = np.sort(he, 1)
    u, inv, cnt = np.unique(key, axis=0, return_inverse=True, return_counts=True); bd = he[cnt[inv] == 1]
    nxt = {int(p): int(q) for p, q in bd}; seen = set(); loops = []
    for s0 in list(nxt):
        if s0 in seen: continue
        lp = [s0]; seen.add(s0); c = nxt[s0]
        while c != s0 and c not in seen and c in nxt: lp.append(c); seen.add(c); c = nxt[c]
        loops.append(lp)
    nv = len(np.unique(Fn)); ne = len(u); return loops, nv - ne + len(ids), len(bd) == len(nxt)
from scipy.sparse.csgraph import connected_components

def cdt(Pt, nb):
    """constrained triangulation of the loop polygon Pt[:nb] (in order) + inner points Pt[nb:]: ear clipping, then point insertion with
    Lawson flips that never flip a loop edge."""
    n = nb; idx = list(range(n)); ar = 0.5 * sum(Pt[i, 0] * Pt[(i + 1) % n, 1] - Pt[(i + 1) % n, 0] * Pt[i, 1] for i in range(n))
    if ar < 0: idx = idx[::-1]
    cross = lambda o_, p_, q_: (Pt[p_, 0] - Pt[o_, 0]) * (Pt[q_, 1] - Pt[o_, 1]) - (Pt[p_, 1] - Pt[o_, 1]) * (Pt[q_, 0] - Pt[o_, 0])
    def inside(p_, a_, b_, c_):
        return cross(a_, b_, p_) > 1e-15 and cross(b_, c_, p_) > 1e-15 and cross(c_, a_, p_) > 1e-15
    T = []; poly = idx[:]; guard = 0
    while len(poly) > 3 and guard < 100000:
        guard += 1; m = len(poly); best = None
        for k in range(m):
            i0, i1, i2 = poly[k - 1], poly[k], poly[(k + 1) % m]
            if cross(i0, i1, i2) <= 1e-15: continue
            if any(inside(q, i0, i1, i2) for q in poly if q not in (i0, i1, i2)): continue
            # prefer the fattest ear
            e = [np.linalg.norm(Pt[i1] - Pt[i0]), np.linalg.norm(Pt[i2] - Pt[i1]), np.linalg.norm(Pt[i0] - Pt[i2])]
            qual = cross(i0, i1, i2) / max(e) ** 2
            if best is None or qual > best[0]: best = (qual, k)
        if best is None: raise SystemExit("ear clipping failed")
        k = best[1]; T.append([poly[k - 1], poly[k], poly[(k + 1) % m]]); poly.pop(k)
    T.append(poly[:]); T = [list(x) for x in T]
    cons = set(); [cons.update({(idx[i], idx[(i + 1) % n]), (idx[(i + 1) % n], idx[i])}) for i in range(n)]
    def incirc(a_, b_, c_, d_):
        m_ = np.array([[Pt[q, 0] - Pt[d_, 0], Pt[q, 1] - Pt[d_, 1], (Pt[q, 0] - Pt[d_, 0]) ** 2 + (Pt[q, 1] - Pt[d_, 1]) ** 2] for q in (a_, b_, c_)])
        return np.linalg.det(m_) > 1e-18
    for pi in range(nb, len(Pt)):
        TA = np.array(T); A_, B_, C_ = Pt[TA[:, 0]], Pt[TA[:, 1]], Pt[TA[:, 2]]; p = Pt[pi]
        w0 = (B_[:, 0] - A_[:, 0]) * (p[1] - A_[:, 1]) - (B_[:, 1] - A_[:, 1]) * (p[0] - A_[:, 0])
        w1 = (C_[:, 0] - B_[:, 0]) * (p[1] - B_[:, 1]) - (C_[:, 1] - B_[:, 1]) * (p[0] - B_[:, 0])
        w2 = (A_[:, 0] - C_[:, 0]) * (p[1] - C_[:, 1]) - (A_[:, 1] - C_[:, 1]) * (p[0] - C_[:, 0])
        hit = np.flatnonzero((w0 > 1e-14) & (w1 > 1e-14) & (w2 > 1e-14))
        if not len(hit): continue
        ti = int(hit[0]); a_, b_, c_ = T[ti]; T[ti] = [a_, b_, pi]; T.append([b_, c_, pi]); T.append([c_, a_, pi])
        stack = [(a_, b_), (b_, c_), (c_, a_)]
        while stack:
            u, v = stack.pop()
            if (u, v) in cons: continue
            t1 = [k for k, tt in enumerate(T) if pi in tt and u in tt and v in tt]
            t2 = [k for k, tt in enumerate(T) if u in tt and v in tt and pi not in tt]
            if not t1 or not t2: continue
            x = [q for q in T[t2[0]] if q not in (u, v)][0]
            if incirc(u, v, pi, x):
                T[t1[0]] = [u, x, pi]; T[t2[0]] = [x, v, pi]; stack += [(u, x), (x, v)]
    return np.array(T)
for it in range(12):
    ix = np.flatnonzero(pt); nc, lab = connected_components(ADJ[ix][:, ix], directed=False)
    loops, chi, simple = loops_of(pt)
    print(f"  grow {it}: patch faces {pt.sum()}, components {nc}, loops {len(loops)}, Euler {chi}, boundary simple {simple}")
    if nc == 1 and len(loops) == 1 and chi == 1 and simple: break
    nb = (ADJ @ pt.astype(float)) > 0; pt = pt | (nb & ~eyeball[reg])
else:
    sys.exit("patch did not become a disc")
def seg_x(p1, p2, p3, p4):
    d = lambda a_, b_, c_: (b_[..., 0] - a_[..., 0]) * (c_[..., 1] - a_[..., 1]) - (b_[..., 1] - a_[..., 1]) * (c_[..., 0] - a_[..., 0])
    return (d(p1, p2, p3) * d(p1, p2, p4) < 0) & (d(p3, p4, p1) * d(p3, p4, p2) < 0)
def plane_try(lp):
    Q = V[lp]; c0 = Q.mean(0); _, _, Vt = np.linalg.svd(Q - c0); cands = [Vt[2] * np.sign(Vt[2] @ en), en]
    for th in (15, 30, 45, 60):
        for ph in range(0, 360, 30):
            r = np.radians(th); p_ = np.radians(ph); cands.append(np.cos(r) * en + np.sin(r) * (np.cos(p_) * eu + np.sin(p_) * ev))
    segs = np.c_[np.arange(len(lp)), np.roll(np.arange(len(lp)), -1)]
    for nrm in cands:
        nrm = nrm / np.linalg.norm(nrm); ax1 = np.cross(nrm, ev); ax1 /= np.linalg.norm(ax1); ax2 = np.cross(nrm, ax1)
        uv = np.c_[(Q - c0) @ ax1, (Q - c0) @ ax2]; A1, A2 = uv[segs[:, 0]], uv[segs[:, 1]]
        nI = sum(int(seg_x(A1[i][None], A2[i][None], A1, A2).sum()) for i in range(len(segs)))
        if nI == 0: return c0, nrm, ax1, ax2, uv, segs, A1, A2
    return None
for it2 in range(6):
    P = reg[pt]; lp = np.array(loops[0]); res = plane_try(lp)
    print("patch faces", len(P), "loop vertices", len(lp), "simple plane found" if res else "no simple plane: grow")
    if res: break
    nb = (ADJ @ pt.astype(float)) > 0; pt2 = pt | (nb & ~eyeball[reg]); loops2, chi2, simple2 = loops_of(pt2)
    ix = np.flatnonzero(pt2); nc2, _ = connected_components(ADJ[ix][:, ix], directed=False)
    if not (nc2 == 1 and len(loops2) == 1 and chi2 == 1 and simple2): print("  grown patch not a disc (loops", len(loops2), "Euler", chi2, ")")
    pt = pt2; loops = loops2
else:
    sys.exit("no plane where the loop is simple: stop (no change)")
c0, nrm, ax1, ax2, uv, segs, A1, A2 = res; print("projection normal . en = %.3f" % (nrm @ en))
sp = np.median(np.linalg.norm(A2 - A1, axis=1)); poly = MPath(uv)
lo, hi = uv.min(0), uv.max(0); gx, gy = np.meshgrid(np.arange(lo[0], hi[0], sp), np.arange(lo[1], hi[1], sp * 0.866)); gx[1::2] += sp / 2
G = np.c_[gx.ravel(), gy.ravel()]; G = G[poly.contains_points(G)]
if len(G): G = G[cKDTree(uv).query(G)[0] > 0.6 * sp]
Pt = np.r_[uv, G]; tri = cdt(Pt, len(uv))
te = np.sort(np.concatenate([tri[:, [0, 1]], tri[:, [1, 2]], tri[:, [2, 0]]]), 1); tes = set(map(tuple, te))
miss = [s for s in np.sort(segs, 1) if tuple(s) not in tes]; print("new faces", len(tri), "inner points", len(G), "loop edges missing", len(miss))
if miss: sys.exit("loop edges not recovered: stop (no change)")
# indices: loop -> old vertex ids, inner -> new
nv0 = len(V); newid = np.r_[lp, nv0 + np.arange(len(G))]; NF = newid[tri]
# orientation: every loop edge (p, q) of the old mesh faces outside the patch must appear as (q, p) in the new faces
keep = np.ones(len(F), bool); keep[P] = False
Fo = F[keep]; heo = set(map(tuple, np.concatenate([Fo[:, [0, 1]], Fo[:, [1, 2]], Fo[:, [2, 0]]]).tolist()))
hen = np.concatenate([NF[:, [0, 1]], NF[:, [1, 2]], NF[:, [2, 0]]]); same = sum(1 for p_, q_ in hen.tolist() if (p_, q_) in heo)
if same: NF = NF[:, ::-1]; print("new faces flipped to match the old orientation (", same, "clashing half-edges )")
# lift: biharmonic, inner vertices free, loop + one outer ring fixed
Vn = np.r_[V, c0 + G[:, :1] * ax1 + G[:, 1:2] * ax2] if len(G) else V.copy()
ring = np.unique(F[keep][np.isin(F[keep], lp).any(1)].ravel()); Fl = np.r_[F[keep][np.isin(F[keep], lp).any(1)], NF]
R = np.unique(np.r_[ring, newid]); li = np.full(len(Vn), -1); li[R] = np.arange(len(R))
E = np.unique(np.sort(np.concatenate([Fl[:, [0, 1]], Fl[:, [1, 2]], Fl[:, [2, 0]]]), 1), axis=0); ea, eb = li[E[:, 0]], li[E[:, 1]]
Aj = S.coo_matrix((np.ones(2 * len(ea)), (np.r_[ea, eb], np.r_[eb, ea])), shape=(len(R),) * 2).tocsr()
Lp = S.identity(len(R)) - S.diags(1 / np.maximum(np.asarray(Aj.sum(1)).ravel(), 1)) @ Aj; Qm = (Lp.T @ Lp).tocsr()
free = li[nv0 + np.arange(len(G))] if len(G) else np.zeros(0, int); fixd = np.setdiff1d(np.arange(len(R)), free)
if len(free):
    Xs = SL.spsolve(Qm[free][:, free].tocsc(), -(Qm[free][:, fixd] @ Vn[R[fixd]])); Vn[R[free]] = Xs
F2 = np.r_[F[keep], NF]
# per-face arrays: copy kept, new from the nearest deleted face (label -> skin)
nC = Vn[NF].mean(1); nn = P[cKDTree(C[P]).query(nC)[1]]
out = {}
for k_, arr in z.items():
    if k_ == "v": out[k_] = Vn
    elif k_ == "f": out[k_] = F2.astype(arr.dtype)
    elif len(arr) == len(F): out[k_] = np.r_[arr[keep], arr[nn]]
    else: out[k_] = arr
out["l"] = out["l"].copy(); out["l"][len(F) - len(P):] = 0
if "protect" in out: out["protect"] = out["protect"].copy(); out["protect"][len(F) - len(P):] = False
# unreferenced old vertices of the patch interior stay in v (harmless, unreferenced) -> compact
used = np.zeros(len(Vn), bool); used[F2.ravel()] = True; remap = np.cumsum(used) - 1
out["v"] = Vn[used]; out["f"] = remap[F2].astype(z["f"].dtype)
# checks
C2 = out["v"][out["f"].astype(np.int64)].mean(1); a2, b2, _ = frame(C2)
reg2 = np.flatnonzero((np.hypot(a2 - CA, b2 - CB) < RAD) & (np.linalg.norm(C2 - (o + CA * eu + CB * ev), axis=1) < RAD + 4))
X2, np2 = crossing(out["v"], out["f"].astype(np.int64), reg2); print("AFTER: crossing faces in the region", len(X2), "pairs", np2)
ev_ = np.unique(F[eyeball].ravel()); moved = 0  # eyeball faces are never in the patch; their vertices keep their coordinates
print("eyeball faces deleted:", int(eyeball[P].sum()))
Ar = 0.5 * np.linalg.norm(np.cross(out["v"][out["f"][:, 1]] - out["v"][out["f"][:, 0]], out["v"][out["f"][:, 2]] - out["v"][out["f"][:, 0]]), axis=1)
print("zero-area:", int((Ar < 1e-12).sum()), "new face area %.3f mm2" % Ar[len(F) - len(P):].sum(), "max lift from the plane %.3f" % (np.abs((Vn[nv0:] - c0) @ nrm).max() if len(G) else 0))
np.savez(sys.argv[2], **out)
