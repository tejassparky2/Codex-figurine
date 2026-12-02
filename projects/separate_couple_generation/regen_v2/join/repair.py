"""Close each figure's pinholes: cut the faces on every non-manifold edge, then
fan-fill every boundary loop, and repeat. Same method that closed the barista.
"""
from pathlib import Path
import sys, numpy as np
ROOT = Path(__file__).resolve().parents[4]; J = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT/'scripts'))
import meshutil

def edge_counts(f):
    he = np.concatenate([f[:, [0,1]], f[:, [1,2]], f[:, [2,0]]])
    key = np.sort(he, axis=1)
    u, inv, cnt = np.unique(key, axis=0, return_inverse=True, return_counts=True)
    return he, inv.ravel(), cnt

for who in ('groom', 'bride'):
    d = np.load(J/('%s_w.npz' % who)); v, f, c = d['v'], d['f'].astype(np.int64), d['c']
    for ROUND in range(8):
        for _ in range(6):
            he, inv, cnt = edge_counts(f)
            bad = cnt[inv] > 2
            if not bad.any(): break
            f = np.delete(f, np.unique(np.where(bad)[0] % len(f)), axis=0)
        for _ in range(8):
            he, inv, cnt = edge_counts(f)
            bnd = he[cnt[inv] == 1]
            if not len(bnd): break
            nxt = {}
            for a, b in bnd: nxt.setdefault(int(a), int(b))
            new, seen = [], set()
            for st in list(nxt):
                if st in seen: continue
                loop, cur = [], st
                while cur in nxt and cur not in seen:
                    seen.add(cur); loop.append(cur); cur = nxt[cur]
                if len(loop) >= 3:
                    P = v[loop]; k = int(np.argmin(((P-P.mean(0))**2).sum(1)))
                    L = loop[k:] + loop[:k]
                    for i in range(1, len(L)-1): new.append([L[0], L[i+1], L[i]])   # reversed: a filling face runs opposite to the boundary
            if not new: break
            f = np.vstack([f, np.array(new, np.int64)])
        k = np.sort(f, axis=1); _, keep = np.unique(k, axis=0, return_index=True)
        f = f[np.sort(keep)]
        r = meshutil.topology_report(v, f)
        if r['open_edges'] == 0 and r['non_manifold_edges'] == 0: break
        # A defect that survives a round is a knot the edge-only cut cannot
        # reach (typically a fill triangle that duplicates an existing face).
        # Widen: drop every face touching a vertex of a remaining bad edge,
        # growing the patch by one ring each round, and let the fill re-close it.
        he, inv, cnt = edge_counts(f)
        badv = np.unique(he[(cnt[inv] != 2)])
        for _ in range(ROUND+1):
            touch = np.isin(f, badv).any(1)
            badv = np.unique(f[touch])
        f = f[~np.isin(f, badv).any(1) | ~touch] if False else f[~touch]
    used = np.unique(f); remap = -np.ones(len(v), np.int64); remap[used] = np.arange(len(used))
    v, c, f = v[used], c[used], remap[f]
    print('%s: %d faces  %s' % (who, len(f), meshutil.topology_report(v, f)), flush=True)
    np.savez_compressed(J/('%s_r.npz' % who), v=v, f=f, c=c)
