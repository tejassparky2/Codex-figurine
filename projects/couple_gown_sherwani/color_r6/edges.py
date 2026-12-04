"""Snap helpers (from family color_r14/s4_hair.py): a snap may move an edge, never open a new island or leave a sliver
thinner than a nozzle line; faces that left side A take the nearest not-A label.  Plus run_snap: the crease min-cut
(snap.snap) on a part dict, carrying cap/src/protect and extra per-face arrays through the cut."""
import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from scipy.spatial import cKDTree
import r6, snap


def no_new_islands(F, A, wasA, log=print):
    A = A.copy()
    for grew in (True, False):
        ch = (A & ~wasA) if grew else (~A & wasA)
        if not ch.any():
            continue
        target = wasA if grew else ~wasA
        idx = np.flatnonzero(ch | target); sub = F[idx]; fa, fb = r6.adjacency(sub)
        chl = ch[idx]
        m = chl[fa] & chl[fb]
        n, comp = connected_components(coo_matrix((np.ones(m.sum(), bool), (fa[m], fb[m])), shape=(len(idx), len(idx))), directed=False)
        touch = np.zeros(n, bool); x = chl[fa] & ~chl[fb]; touch[comp[fa[x]]] = True; x = chl[fb] & ~chl[fa]; touch[comp[fb[x]]] = True
        bad = chl & ~touch[comp]
        A[idx[bad]] = not grew
        if bad.any():
            log(f"    undone {int(bad.sum())} island faces ({'grown' if grew else 'lost'})")
    return A


def no_thin_changes(V, F, A, wasA, active, r=0.4, log=print):
    ch = np.flatnonzero((A != wasA) & active)
    if len(ch) == 0:
        return A
    cen = V[F].mean(1); _, ar = r6.normals(V, F)
    box = np.flatnonzero(active & (np.abs(cen - cen[ch].mean(0)) < np.ptp(cen[ch], axis=0) / 2 + 1).all(1))
    tree = cKDTree(cen[box]); nb = tree.query_ball_point(cen[ch], r)
    A = A.copy(); n = 0
    for f, lst in zip(ch, nb):
        j = box[lst]; w = ar[j]; share = (w * (A[j] == A[f])).sum() / max(w.sum(), 1e-12)
        if share < 0.45:
            A[f] = wasA[f]; n += 1
    if n:
        log(f"    thin slivers undone: {n} faces")
    return A


def relabel(V, F, L, A, wasA, lab, cand_ok):
    L = L.copy(); L[A & ~wasA] = lab
    left = np.flatnonzero(~A & wasA)
    if len(left):
        cen = V[F].mean(1); c = np.flatnonzero(cand_ok & ~A & ~wasA & (L != lab))
        near = c[np.linalg.norm(cen[c] - cen[left].mean(0), axis=1) < np.ptp(cen[left], axis=0).max() + 6]
        _, j = cKDTree(cen[near]).query(cen[left]); L[left] = L[near[j]]
    return L


def run_snap(d, A, region, fixed, lab, iters=2, extra=(), log=print, thin=True, **kw):
    """d: part dict (modified copy returned). A: bool side A (gets label lab). extra: per-face arrays carried along
    (returned as a list). kw -> snap.snap (R, eps, h0, gmin, prior, eps_prior, fixed_side, smooth_it)."""
    V, F, L = d["v"], d["f"], d["l"]
    cap, src, prot = d["cap"], d["src"], d["protect"]
    extra = list(extra)
    prior = kw.pop("prior", None)
    fixed_side = kw.pop("fixed_side", None)
    for it in range(iters):
        arrs = [cap, src, prot, A.copy()] + extra
        if prior is not None: arrs.append(prior)
        if fixed_side is not None: arrs.append(fixed_side)
        V, F, L, out, A = snap.snap(V, F, L, A, region, fixed, arrs, prior=prior, fixed_side=fixed_side, log=log, **kw)
        region, fixed = out[0], out[1]; cap, src, prot, wasA = out[2:6]; rest = out[6:]
        if fixed_side is not None: fixed_side = rest.pop()
        if prior is not None: prior = rest.pop()
        extra = rest
        A = no_new_islands(F, A, wasA, log)
        if thin:
            A = no_thin_changes(V, F, A, wasA, region & ~fixed, log=log)
        L = relabel(V, F, L, A, wasA, lab, region & ~fixed)
    d = dict(d); d.update(v=V, f=F, l=L, cap=cap, src=src, protect=prot)
    return d, A, region, fixed, extra
