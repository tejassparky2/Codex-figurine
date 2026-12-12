"""r1j phase 2: does every colour boundary sit on the sculpted crease?  (PROVEN C1 / C5 / C6 / C7, B4)
Per person mesh (working frame):
  crease profile per boundary edge (two faces, two labels): the in-surface direction w across the edge; every
  0.04 mm along p + t w (t in [-REACH, REACH]) the CONCAVE TURN of the (2x smoothed) vertex normal between
  t - 0.08 and t + 0.08 mm, in degrees (> 0 in a valley / crease); crease = the max along that line.
  (A Laplacian band-pass depth was tried first: at 30 iterations it measured the cm-scale face shape, not creases.)
  ON       = the crease is strong (c_max >= C_STRONG) and within TOL mm of the edge;
  OFF      = a strong crease runs ALONG the boundary (its own neighbours agree: the crease offset is consistent along
             >= MIN_RUN mm of the same boundary, same side) but TOL..REACH mm away  -> candidate to move onto it;
  NOCREASE = no strong crease within REACH: designed line (judged by smoothness, hair_edge_score / sawtooth).
Spots = OFF edges clustered within 1 mm, length >= MIN_RUN; reported with label pair, mean offset (mm, + = toward
label a's side... see 'side'), point in the working frame and region.
-> check/crease_<who>_<TAG>.json + per-vertex arrays work/crease_<who>_<TAG>.npz (c, flags) for renders.
usage: j8_crease_audit.py TAG [who ...]"""
import sys, json, time
import numpy as np
from scipy.sparse import coo_matrix, diags
from scipy.spatial import cKDTree
from scipy.sparse.csgraph import connected_components
import j_common as jc
from j_common import hc, r6

TAG = sys.argv[1] if len(sys.argv) > 1 else "j"
WHO = sys.argv[2:] or ["groom", "bride"]
ITERS, REACH, STEP, TOL = 30, 0.7, 0.04, 0.3
NITER, DEL = 2, 0.08   # vertex normals smoothed NITER times; turn measured over +-DEL mm
C_STRONG = 25.0        # deg of concave normal turn over 0.16 mm = a sculpted crease (calibrated on the brow foot rings)
MIN_RUN = 1.0
NAMES = ["skin", "black", "white", "gold", "green", "red"]


def vnormals(V, F):
    fn = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]])
    vn = np.zeros_like(V)
    for k in range(3):
        np.add.at(vn, F[:, k], fn)
    return vn / np.maximum(np.linalg.norm(vn, axis=1, keepdims=True), 1e-12)


def concavity(V, F, iters=ITERS, lam=0.5):
    i = np.r_[F[:, 0], F[:, 1], F[:, 2], F[:, 1], F[:, 2], F[:, 0]]
    j = np.r_[F[:, 1], F[:, 2], F[:, 0], F[:, 0], F[:, 1], F[:, 2]]
    A = coo_matrix((np.ones(len(i)), (i, j)), shape=(len(V),) * 2).tocsr(); A.data[:] = 1.0
    P = diags(1.0 / np.maximum(np.asarray(A.sum(1)).ravel(), 1)) @ A
    X = V.copy()
    for _ in range(iters):
        X = X + lam * (P @ X - X)
    n = vnormals(V, F)
    return -((V - X) * n).sum(1), n


def smooth_normals(V, F, iters):
    n = vnormals(V, F)
    i = np.r_[F[:, 0], F[:, 1], F[:, 2], F[:, 1], F[:, 2], F[:, 0]]
    j = np.r_[F[:, 1], F[:, 2], F[:, 0], F[:, 0], F[:, 1], F[:, 2]]
    A = coo_matrix((np.ones(len(i)), (i, j)), shape=(len(V),) * 2).tocsr(); A.data[:] = 1.0
    P = diags(1.0 / np.maximum(np.asarray(A.sum(1)).ravel(), 1)) @ A
    for _ in range(iters):
        n = 0.5 * n + 0.5 * (P @ n); n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)
    return n


def boundary_edges(F, L):
    nv = int(F.max()) + 1
    e = np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]).astype(np.int64)
    fid = np.tile(np.arange(len(F)), 3)
    key = np.minimum(e[:, 0], e[:, 1]) * nv + np.maximum(e[:, 0], e[:, 1])
    o = np.argsort(key, kind="stable"); ks = key[o]; same = np.flatnonzero(ks[1:] == ks[:-1])
    fa, fb = fid[o][same], fid[o][same + 1]
    ev = e[o][same]
    d = L[fa] != L[fb]
    return ev[d], fa[d], fb[d]


def audit(who, z, log=print):
    t0 = time.time()
    V, F, L = z["V"], z["f"].astype(np.int64), z["l"].astype(np.int64)
    n = smooth_normals(V, F, NITER)
    c = np.zeros(len(V))
    ev, fa, fb = boundary_edges(F, L)
    la, lb = L[fa], L[fb]
    sw = la > lb                                   # orient: a = smaller label
    fa, fb = np.where(sw, fb, fa), np.where(sw, fa, fb); la, lb = L[fa], L[fb]
    p = V[ev].mean(1); te = V[ev[:, 1]] - V[ev[:, 0]]; te /= np.maximum(np.linalg.norm(te, axis=1, keepdims=True), 1e-12)
    nn = n[ev].mean(1); nn /= np.maximum(np.linalg.norm(nn, axis=1, keepdims=True), 1e-12)
    w = np.cross(nn, te); w /= np.maximum(np.linalg.norm(w, axis=1, keepdims=True), 1e-12)
    ca = V[F[fa]].mean(1)
    w *= np.sign(((ca - p) * w).sum(1))[:, None] + (((ca - p) * w).sum(1) == 0)[:, None]   # +w = toward label a
    tree = cKDTree(V)
    ts = np.arange(-REACH, REACH + 1e-9, STEP)
    prof = np.zeros((len(p), len(ts)))
    for k, t in enumerate(ts):
        _, j1 = tree.query(p + (t - DEL) * w, workers=-1)
        _, j2 = tree.query(p + (t + DEL) * w, workers=-1)
        # concave turn (deg) of the normal across [t - DEL, t + DEL] along w: > 0 in a valley / crease
        prof[:, k] = np.degrees(np.arcsin(np.clip(-((n[j2] - n[j1]) * w).sum(1) / 2, -1, 1)) * 2)
    kmax = np.argmax(prof, 1); cmax = prof[np.arange(len(p)), kmax]; tmax = ts[kmax]
    c0 = prof[:, len(ts) // 2]
    strong = cmax >= C_STRONG
    on = strong & ((np.abs(tmax) <= TOL) | (c0 >= 0.7 * cmax))
    off = strong & ~on
    nocr = ~strong
    elen = np.linalg.norm(V[ev[:, 1]] - V[ev[:, 0]], axis=1)
    # spots: OFF edges clustered (1 mm), per label pair, consistent side
    spots = []
    for (a, b) in sorted(set(zip(la[off].tolist(), lb[off].tolist()))):
        k = np.flatnonzero(off & (la == a) & (lb == b))
        if len(k) < 3:
            continue
        pairs = cKDTree(p[k]).query_pairs(0.5, output_type="ndarray")
        g = coo_matrix((np.ones(len(pairs)), (pairs[:, 0], pairs[:, 1])), shape=(len(k), len(k)))
        nc, comp = connected_components(g, directed=False)
        for ci in range(nc):
            kk = k[comp == ci]
            ln = float(elen[kk].sum())
            if ln < MIN_RUN:
                continue
            side = np.sign(tmax[kk]); cons = float(abs(side.mean()))
            ctr = p[kk].mean(0)
            aa, bb, hh = hc.abh(who, ctr[None])
            spots.append(dict(pair=f"{NAMES[a]}|{NAMES[b]}", a=int(a), b=int(b), length_mm=round(ln, 2),
                              offset_mm_median=round(float(np.median(tmax[kk])), 3), side_consistency=round(cons, 2),
                              crease_turn_deg_median=round(float(np.median(cmax[kk])), 1), at=np.round(ctr, 2).tolist(),
                              face_ab=[round(float(aa[0]), 1), round(float(bb[0]), 1)], z=round(float(ctr[2]), 1)))
    spots.sort(key=lambda s: -s["length_mm"])
    tot = {}
    for (a, b) in sorted(set(zip(la.tolist(), lb.tolist()))):
        k = (la == a) & (lb == b)
        tot[f"{NAMES[a]}|{NAMES[b]}"] = dict(length_mm=round(float(elen[k].sum()), 1),
                                            on_pct=round(100 * float(elen[k & on].sum() / elen[k].sum()), 1),
                                            off_pct=round(100 * float(elen[k & off].sum() / elen[k].sum()), 1),
                                            nocrease_pct=round(100 * float(elen[k & nocr].sum() / elen[k].sum()), 1))
    log(f"{who}: {len(ev)} boundary edges, {time.time() - t0:.0f} s, OFF spots {len(spots)}")
    np.savez_compressed(jc.WORK / f"crease_{who}_{TAG}.npz", c=c.astype(np.float32), p=p.astype(np.float32),
                        flag=(on * 1 + off * 2 + nocr * 3).astype(np.int8), tmax=tmax.astype(np.float32),
                        cmax=cmax.astype(np.float32), pair=(la * 10 + lb).astype(np.int16))
    return dict(per_pair=tot, spots=spots)


if __name__ == "__main__":
    out = {}
    for who in WHO:
        z = hc.load(who, jc.WORK / f"{who}_{TAG}.npz") if TAG != "r1h" else jc.load_in(who)[0]
        out[who] = audit(who, z)
        print(json.dumps(out[who]["per_pair"]), flush=True)
        for s in out[who]["spots"][:40]:
            print("  ", json.dumps(s))
        json.dump(out[who], open(jc.CHK / f"crease_{who}_{TAG}.json", "w"), indent=1)
