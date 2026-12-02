"""Stage 4: hair edges traced to the sculpt. For each person the hair colour (hair, sideburns, moustache) against
everything else is re-cut along the crease at the foot of the hair (snap.snap), then cut smooth.
usage: python s4_hair.py in.npz out.npz [people]"""
import sys, numpy as np
from scipy.spatial import cKDTree
import geo, snap

HAIR = {0: geo.SILVER, 1: geo.SILVER, 2: geo.BLACK, 3: geo.BLACK, 4: geo.BLACK, 5: geo.BLACK}


def no_new_islands(F, A, wasA, log=print):
    """a snap may move an edge, never open a new island: changed pieces that do not touch the side they joined
    (as it was before) are undone."""
    A = A.copy()
    for grew in (True, False):
        ch = (A & ~wasA) if grew else (~A & wasA)
        if not ch.any(): continue
        target = wasA if grew else ~wasA                       # the old region the piece claims to extend
        idx = np.flatnonzero(ch | target); sub = F[idx]; fa, fb = geo.adjacency(sub)
        chl = ch[idx]
        from scipy.sparse import coo_matrix
        from scipy.sparse.csgraph import connected_components
        m = chl[fa] & chl[fb]
        n, comp = connected_components(coo_matrix((np.ones(m.sum(), bool), (fa[m], fb[m])), shape=(len(idx), len(idx))), directed=False)
        touch = np.zeros(n, bool); x = chl[fa] & ~chl[fb]; touch[comp[fa[x]]] = True; x = chl[fb] & ~chl[fa]; touch[comp[fb[x]]] = True
        bad = chl & ~touch[comp]
        A[idx[bad]] = not grew
        if bad.any(): log(f"    undone {int(bad.sum())} island faces ({'grown' if grew else 'lost'})")
    return A


def no_thin_changes(V, F, A, wasA, active, r=0.4, log=print):
    """changed faces whose 0.4 mm neighbourhood is mostly the old side go back: a snap may not leave slivers
    thinner than a nozzle line (a skin streak between two hair strands, a hair thread on a cheek)."""
    ch = np.flatnonzero((A != wasA) & active)
    if len(ch) == 0: return A
    cen = V[F].mean(1); N, ar = geo.normals(V, F)
    box = np.flatnonzero(active & (np.abs(cen - cen[ch].mean(0)) < np.ptp(cen[ch], axis=0) / 2 + 1).all(1))
    tree = cKDTree(cen[box]); nb = tree.query_ball_point(cen[ch], r)
    A = A.copy(); n = 0
    for f, lst in zip(ch, nb):
        j = box[lst]; w = ar[j]; share = (w * (A[j] == A[f])).sum() / w.sum()
        if share < 0.45: A[f] = wasA[f]; n += 1
    if n: log(f"    thin slivers undone: {n} faces")
    return A


def relabel(V, F, L, A, wasA, lab, cand_ok):
    """faces that joined A get `lab`; faces that left A get the label of the nearest not-A face (cand_ok)."""
    L = L.copy(); L[A & ~wasA] = lab
    left = np.flatnonzero(~A & wasA)
    if len(left):
        cen = V[F].mean(1); c = np.flatnonzero(cand_ok & ~A & ~wasA & (L != lab))
        near = c[np.linalg.norm(cen[c] - cen[left].mean(0), axis=1) < np.ptp(cen[left], axis=0).max() + 6]
        _, j = cKDTree(cen[near]).query(cen[left]); L[left] = L[near[j]]
    return L


if __name__ == "__main__":
    z = np.load(sys.argv[1]); V, F, L, par = z["v"], z["f"].astype(np.int64), z["l"].astype(np.int16), z["parent"]
    prot, keep, frm0 = z["prot"], z["frm"], z["frm0"]; per = geo.person_of(par)
    import sys as _s; _s.path.append(str(geo.JOB.parents[1] / 'scripts'))
    from colorspace import srgb_to_lab
    lab_ = np.asarray(srgb_to_lab(np.load(geo.C / 'printable.npz')['rgb'].astype(float) / 255.0))
    Lt = lab_[:, 0]; Ct = np.hypot(lab_[:, 1], lab_[:, 2])
    people = [int(x) for x in sys.argv[3].split(",")] if len(sys.argv) > 3 else range(6)
    for p in people:
        lab = HAIR[p]
        region = per == p
        fixed = prot | frm0
        A = region & (L == lab) & ~fixed
        prior = np.clip((45 - Lt[par]) / 12, -1, 1) if lab == geo.BLACK else np.clip((16 - Ct[par]) / 6, -1, 1)
        print(geo.NAMES[p], "hair faces", int(A.sum()), flush=True)
        for it in range(2):
            V, F, L, (region, fixed, par, per, prot, keep, frm0, wasA, prior), A = snap.snap(V, F, L, A, region, fixed, [par, per, prot, keep, frm0, A.copy(), prior], prior=prior, eps=0.1)
            A = no_new_islands(F, A, wasA)
            A = no_thin_changes(V, F, A, wasA, region & ~fixed)
            L = relabel(V, F, L, A, wasA, lab, region & ~fixed)
    np.savez(sys.argv[2], v=V, f=F.astype(np.int32), l=L.astype(np.uint8), parent=par, prot=prot, frm=keep, frm0=frm0)
