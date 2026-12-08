"""r1d G11b: after g11_weld (slicer-style weld at 1e-4 mm), 30 edges at the eye/frame cuts still carry 4 faces (sliver
fans of 1e-8..1e-17 mm2 from the g2/g8 crease snaps).  Each is repaired locally: remove the faces touching the bad
edges' vertices (ring 1, then 2 ...), fill each boundary loop with a fan from its mean point (labels / per-face arrays
= the majority of the removed faces), weld at 1e-4 again, repeat until every edge has exactly 2 faces.  The removed
patches are < 0.001 mm2 each (invisible).  usage: g11b_patch.py in.npz out.npz"""
import sys, json
import numpy as np
from collections import defaultdict, Counter
from scipy.spatial import cKDTree
import os
TOL = float(os.environ.get("TOL", 3e-4))   # > 1.73e-4 = the diagonal of the gate's 1e-4 rounding cell
z = dict(np.load(sys.argv[1])); V = z["v"].astype(float); F = z["f"].astype(np.int64)
keys = [k for k in z if k not in ("v", "f") and np.ndim(z[k]) >= 1 and len(z[k]) == len(F)]
A = {k: np.asarray(z[k]) for k in keys}


def bad_edges(F):
    e = np.sort(np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]), 1)
    u, c = np.unique(e, axis=0, return_counts=True)
    return u[c != 2]


def weld(V, F, A):
    pairs = cKDTree(V).query_pairs(TOL, output_type="ndarray")
    rep = np.arange(len(V))
    def root(x):
        while rep[x] != x:
            rep[x] = rep[rep[x]]; x = rep[x]
        return x
    for a, b in pairs:
        ra, rb = root(a), root(b)
        if ra != rb:
            rep[max(ra, rb)] = min(ra, rb)
    R = np.array([root(i) for i in range(len(V))]); F = R[F]
    keep = (F[:, 0] != F[:, 1]) & (F[:, 1] != F[:, 2]) & (F[:, 2] != F[:, 0])
    F = F[keep]; A = {k: v[keep] for k, v in A.items()}
    srt = np.sort(F, 1); _, inv, cnt = np.unique(srt, axis=0, return_inverse=True, return_counts=True); inv = inv.ravel()
    drop = np.zeros(len(F), bool)
    for g in np.unique(inv[cnt[inv] > 1]):
        idx = np.flatnonzero(inv == g)
        def par(t):
            i = int(np.argmin(t)); t2 = np.roll(t, -i); return t2[1] < t2[2]
        pos = [i for i in idx if par(F[i])]; neg = [i for i in idx if not par(F[i])]
        k = min(len(pos), len(neg))
        for i in pos[:k] + neg[:k]:
            drop[i] = True
        for i in (pos[k:] + neg[k:])[1:]:
            drop[i] = True
    return V, F[~drop], {k: v[~drop] for k, v in A.items()}


log = []
for it in range(12):
    V, F, A = weld(V, F, A)
    be = bad_edges(F)
    log.append({"iter": it, "bad_edges": int(len(be)), "faces": int(len(F))})
    if not len(be):
        break
    S = set(np.unique(be).tolist())
    ring = 1 + it // 3
    rem = np.zeros(len(F), bool)
    for _ in range(ring):
        rem |= np.isin(F, list(S)).any(1)
        S = set(np.unique(F[rem]).tolist())
    remi = np.flatnonzero(rem)
    # group removed faces into connected patches by shared vertices
    parent = {}
    def fnd(x):
        while parent.get(x, x) != x:
            x = parent[x]
        return x
    for f in remi:
        a, b, c = F[f]
        for u in (b, c):
            ra, rb = fnd(a), fnd(u)
            if ra != rb:
                parent[rb] = ra
    keepF = F[~rem]; keepA = {k: v[~rem] for k, v in A.items()}
    # boundary half-edges of the kept mesh around the holes: directed edges of kept faces whose reverse is missing
    he = np.concatenate([keepF[:, [0, 1]], keepF[:, [1, 2]], keepF[:, [2, 0]]])
    hv = set(np.unique(F[remi]).tolist())
    cand = he[np.isin(he[:, 0], list(hv)) & np.isin(he[:, 1], list(hv))]
    hs = set(map(tuple, he[np.isin(he[:, 0], list(hv)) | np.isin(he[:, 1], list(hv))].tolist()))
    bnd = [(a, b) for a, b in map(tuple, cand.tolist()) if (b, a) not in hs]
    nxt = defaultdict(list)
    for a, b in bnd:
        nxt[b].append(a)          # hole loop runs opposite to the kept faces: b -> a
    used = set(); newV = []; newF = []; newA = {k: [] for k in keys}
    patch_lab = {}
    for f in remi:
        patch_lab.setdefault(fnd(F[f][0]), []).append(f)
    ok = True
    for a, b in bnd:
        if (b, a) in used:
            continue
        loop = [b]; cur = b; prev = None; guard = 0
        while guard < 10000:
            guard += 1
            opts = [x for x in nxt[cur] if (cur, x) not in used]
            if not opts:
                ok = False; break
            x = opts[0]; used.add((cur, x)); loop.append(x); cur = x
            if cur == b:
                break
        if not ok or loop[-1] != b:
            ok = False; break
        loop = loop[:-1]
        c = len(V) + len(newV); newV.append(V[loop].mean(0))
        fs = patch_lab.get(fnd(loop[0]), remi[:1].tolist())
        for i in range(len(loop)):
            newF.append([loop[i], loop[(i + 1) % len(loop)], c])
            for k in keys:
                vals = A[k][fs]
                newA[k].append(Counter(vals.tolist()).most_common(1)[0][0] if vals.dtype != bool else bool(vals.mean() >= 0.5))
    if not ok:
        log[-1]["walk_failed"] = True
        continue
    V = np.r_[V, np.array(newV).reshape(-1, 3)]
    F = np.r_[keepF, np.array(newF, np.int64).reshape(-1, 3)]
    A = {k: np.r_[keepA[k], np.array(newA[k], dtype=keepA[k].dtype)] for k in keys}
    log[-1].update({"removed": int(len(remi)), "loops": len(newV), "ring": ring})
used = np.unique(F); m = np.full(len(V), -1); m[used] = np.arange(len(used)); V = V[used]; F = m[F]
out = dict(z); out["v"] = V; out["f"] = F.astype(np.int32)
for k in keys:
    out[k] = A[k]
np.savez(sys.argv[2], **out)
print(json.dumps(log)); json.dump(log, open(sys.argv[2] + ".json", "w"))
