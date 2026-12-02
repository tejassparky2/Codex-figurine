"""Split pinch edges (an edge shared by 4 faces = two sheets touching): around each end vertex the faces form two
fans (connected through the vertex's other edges); the fan that does NOT hold the first sheet gets its own copy of the
vertex, nudged NUDGE mm along that fan's mean normal (inward) so a slicer weld keeps them apart.
usage: python split_pinch.py parts/<name>.npz [...]   (in place)"""
import sys
import numpy as np
NUDGE = 0.003
for p in sys.argv[1:]:
    z = dict(np.load(p)); V = z["v"].astype(float); F = z["f"].astype(np.int64).copy()
    for it in range(5):
        E = np.sort(np.r_[F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]], 1); fid = np.tile(np.arange(len(F)), 3)
        key = E[:, 0] * len(V) + E[:, 1]; u, inv, cnt = np.unique(key, return_inverse=True, return_counts=True)
        bad = np.flatnonzero(cnt > 2)
        if not len(bad):
            break
        for b in bad:
            fs = fid[inv == b]; a_, b_ = divmod(int(u[b]), len(V))
            for v in (a_, b_):
                ring = np.flatnonzero((F == v).any(1))
                # fans: faces around v connected through edges (v, w) with w != the other end of the pinch edge
                other = b_ if v == a_ else a_
                lab = -np.ones(len(ring), int); k = 0
                for s in range(len(ring)):
                    if lab[s] >= 0: continue
                    stack = [s]; lab[s] = k
                    while stack:
                        i = stack.pop()
                        wi = set(F[ring[i]]) - {v}
                        for j in range(len(ring)):
                            if lab[j] < 0:
                                wj = set(F[ring[j]]) - {v}
                                if (wi & wj) - {other}:
                                    lab[j] = k; stack.append(j)
                    k += 1
                if k < 2:
                    continue
                first = lab[np.flatnonzero(ring == fs[0])[0]]
                move = ring[lab != first]
                fn = np.cross(V[F[move, 1]] - V[F[move, 0]], V[F[move, 2]] - V[F[move, 0]]).sum(0)
                fn /= np.linalg.norm(fn) + 1e-12
                nv = len(V)
                V = np.vstack([V, (V[v] - NUDGE * fn)[None]])
                Fm = F[move]; Fm[Fm == v] = nv; F[move] = Fm
        print(f"{p}: pass {it}, {len(bad)} pinch edges split")
    E = np.sort(np.r_[F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]], 1)
    _, cnt = np.unique(E[:, 0] * len(V) + E[:, 1], return_counts=True)
    print(f"{p}: edges not shared by exactly 2 faces now {int((cnt != 2).sum())}")
    z["v"] = V.astype(z["v"].dtype); z["f"] = F.astype(z["f"].dtype); np.savez(p, **z)
