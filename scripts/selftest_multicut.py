"""Selftest for scripts/multicut.py (exact multi-label conforming cut, port of ChatGPT QA round 2 cut.cpp).
Cases ported from external/chatgpt_qa_round2/Figurine_QA_Roun/test.py + closed sphere / torus six-label partitions,
+ two-label agreement with pipeline/conforming_cut.split, + a timing case.  No network, no GPU.
python scripts/selftest_multicut.py [--big]   (--big adds a ~1.3 M-face timing case)"""
import sys, time, math
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / "scripts"))
import multicut as MC

X = np.array([[0, 0, 0], [1, 0, 0], [0, 1, 0], [0, 0, 1]], float)
TF = np.array([[0, 2, 1], [0, 1, 3], [1, 2, 3], [2, 0, 3]])
RES = []


def ok(name, cond, info=""):
    RES.append((name, bool(cond)))
    print(("PASS " if cond else "FAIL ") + name + (f"  [{info}]" if info else ""))


def icosphere(level):
    t = (1 + 5 ** 0.5) / 2
    V = [[-1, t, 0], [1, t, 0], [-1, -t, 0], [1, -t, 0], [0, -1, t], [0, 1, t], [0, -1, -t], [0, 1, -t],
         [t, 0, -1], [t, 0, 1], [-t, 0, -1], [-t, 0, 1]]
    F = [[0, 11, 5], [0, 5, 1], [0, 1, 7], [0, 7, 10], [0, 10, 11], [1, 5, 9], [5, 11, 4], [11, 10, 2], [10, 7, 6],
         [7, 1, 8], [3, 9, 4], [3, 4, 2], [3, 2, 6], [3, 6, 8], [3, 8, 9], [4, 9, 5], [2, 4, 11], [6, 2, 10],
         [8, 6, 7], [9, 8, 1]]
    V = np.array(V, float); V /= np.linalg.norm(V, axis=1)[:, None]
    F = np.array(F, np.int64)
    for _ in range(level):
        E = np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]])
        Es = np.sort(E, 1)
        uk, inv = np.unique(Es, axis=0, return_inverse=True)
        inv = inv.ravel()
        mid = V[uk[:, 0]] + V[uk[:, 1]]
        mid /= np.linalg.norm(mid, axis=1)[:, None]
        m = len(F)
        a, b, c = F[:, 0], F[:, 1], F[:, 2]
        ab, bc, ca = len(V) + inv[:m], len(V) + inv[m:2 * m], len(V) + inv[2 * m:]
        V = np.concatenate([V, mid])
        F = np.concatenate([np.stack([a, ab, ca], 1), np.stack([b, bc, ab], 1), np.stack([c, ca, bc], 1),
                            np.stack([ab, bc, ca], 1)])
    return V, F


def torus(nu=48, nv=24, R=3.0, r=1.0):
    u = np.arange(nu) * 2 * np.pi / nu
    v = np.arange(nv) * 2 * np.pi / nv
    U, Vv = np.meshgrid(u, v, indexing="ij")
    P = np.stack([(R + r * np.cos(Vv)) * np.cos(U), (R + r * np.cos(Vv)) * np.sin(U), r * np.sin(Vv)], -1).reshape(-1, 3)
    idx = lambda i, j: (i % nu) * nv + (j % nv)
    F = []
    for i in range(nu):
        for j in range(nv):
            a, b, c, d = idx(i, j), idx(i + 1, j), idx(i + 1, j + 1), idx(i, j + 1)
            F += [[a, b, c], [a, c, d]]
    return P, np.array(F, np.int64)


def full_checks(name, V, F, V2, F2, L2, P2, closed=True):
    v = MC.verify_cut(V, F, V2, F2, P2, closed=closed)
    ok(name + " closed manifold (every directed edge paired, single vertex links)",
       v["out_open"] == 0 and v["repeated"] == 0 and v["link_bad"] == 0, str(v))
    ok(name + " area per parent within 1e-9 relative", v["area_rel_max"] < 1e-9, f"{v['area_rel_max']:.2e}")
    ok(name + " no zero-area / flipped children", v["zero_area"] == 0 and v["flipped"] == 0)
    return v


def main():
    big = "--big" in sys.argv
    # --- test.py: triple junction in one face (identity scores on a tetrahedron)
    V2, F2, L2, P2 = MC.cut(X, TF, np.eye(4, dtype=int))
    ok("triple: 14 vertices", len(V2) == 14, str(len(V2)))
    ok("triple: 24 faces", len(F2) == 24, str(len(F2)))
    ok("triple: junction at (1/3,1/3,0)", np.any(np.linalg.norm(V2 - [1 / 3, 1 / 3, 0], axis=1) < 1e-10))
    full_checks("triple:", X, TF, V2, F2, L2, P2)
    # --- interior winner: label 4 wins no corner but wins inside faces
    V2, F2, L2, P2 = MC.cut(X, TF, np.c_[np.eye(4, dtype=int) * 10, [4] * 4])
    ok("interior winner: label 4 present", 4 in L2)
    full_checks("interior:", X, TF, V2, F2, L2, P2)
    # --- ties: lowest id wins
    V2, F2, L2, P2 = MC.cut(X, TF, np.zeros((4, 3), int))
    ok("tie: all faces label 0, no new vertices", (L2 == 0).all() and len(V2) == 4)
    S = np.array([[1, 1, 0], [0, 0, 1], [1, 1, 0], [0, 0, 0]])     # labels 0 and 1 tie everywhere
    V2, F2, L2, P2 = MC.cut(X, TF, S)
    ok("tie: 0 and 1 tie -> 1 never appears", 1 not in L2 and 0 in L2)
    # --- invalid meshes rejected by the check
    c = MC.check_mesh(X, TF[:-1])
    ok("check: open mesh has open edges", c["open_edges"] == 3)
    Xb = np.vstack((X, -X[1:]))
    Fb = np.vstack((TF, np.where(TF, TF + 3, 0)))
    c = MC.check_mesh(Xb, Fb)
    ok("check: bow-tie vertex link rejected", c["link_bad"] == 1, str(c))
    # --- sliver rejection (C++ throws "sliver at source face")
    try:
        MC.cut(X, TF, np.array([[1, 0], [0, 10000], [0, 10000], [0, 10000]]))
        ok("sliver: rejected", False)
    except ValueError as e:
        ok("sliver: rejected", "sliver" in str(e), str(e)[:60])
    # same input with snap_scores: no rejection, boundary moved onto the vertex
    Qs, moved = MC.snap_scores(X, TF, np.array([[1, 0], [0, 10000], [0, 10000], [0, 10000]]), tmin=0.05)
    V2, F2, L2, P2, info = MC.cut(X, TF, Qs, return_info=True)
    ok("sliver: snap_scores removes it", moved >= 1 and info["low_q_children"] == 0, f"moved {moved}, {info['children']} ch")
    # --- closed sphere, six labels (+-x,+-y,+-z), irregular offsets so junctions are generic
    V, F = icosphere(4)
    dirs = np.array([[1, 0, 0], [-1, 0, 0], [0, 1, 0], [0, -1, 0], [0, 0, 1], [0, 0, -1]], float)
    dirs += np.random.default_rng(1).normal(0, 0.15, dirs.shape)
    S = V @ dirs.T + 0.01 * np.sin(7 * V[:, :1] + 3 * V[:, 1:2])
    Q, _ = MC.quantise(S)
    Qs, moved = MC.snap_scores(V, F, Q, tmin=0.02)
    t = time.time()
    V2, F2, L2, P2, info = MC.cut(V, F, Qs, qmin=0.01, return_info=True, on_low="report")
    ok("sphere6: six labels present", len(np.unique(L2)) == 6, str(np.bincount(L2)))
    ok("sphere6: has exact multi-label faces", info["multi_label"] > 0, str({k: info[k] for k in ("two_label", "multi_label", "interior_vertices", "min_child_q", "low_q_children")}))
    full_checks("sphere6:", V, F, V2, F2, L2, P2)
    # boundary check: every child's label is the argmax of the interpolated scores at its centroid
    bc = V2[F2].mean(1)
    # barycentric of centroid in parent
    A, B, C = V[F[P2, 0]], V[F[P2, 1]], V[F[P2, 2]]
    def bary(p, a, b, c):
        v0, v1, v2 = b - a, c - a, p - a
        d00, d01, d11 = (v0 * v0).sum(1), (v0 * v1).sum(1), (v1 * v1).sum(1)
        d20, d21 = (v2 * v0).sum(1), (v2 * v1).sum(1)
        den = d00 * d11 - d01 * d01
        w1 = (d11 * d20 - d01 * d21) / den; w2 = (d00 * d21 - d01 * d20) / den
        return np.stack([1 - w1 - w2, w1, w2], 1)
    w = bary(bc, A, B, C)
    Sc = (w[:, :, None] * Qs[F[P2]].astype(float)).sum(1)
    ok("sphere6: every child carries the argmax label at its centroid", (Sc.argmax(1) == L2).mean() > 0.9999,
       f"{(Sc.argmax(1) == L2).mean():.6f}")
    # --- closed torus, six angular sectors
    V, F = torus()
    ang = np.arctan2(V[:, 1], V[:, 0])
    S = np.stack([np.cos(ang - 2 * np.pi * k / 6 - 0.13) + 0.3 * np.cos(3 * np.arctan2(V[:, 2], np.hypot(V[:, 0], V[:, 1]) - 3) + k) for k in range(6)], 1)
    Q, _ = MC.quantise(S)
    Qs, moved = MC.snap_scores(V, F, Q, tmin=0.02)
    V2, F2, L2, P2, info = MC.cut(V, F, Qs, qmin=0.005, return_info=True, on_low="report")
    ok("torus6: six labels present", len(np.unique(L2)) == 6, str(np.bincount(L2)))
    full_checks("torus6:", V, F, V2, F2, L2, P2)
    # --- two labels: same boundary as pipeline/conforming_cut.split (crossings away from vertices so it does not snap)
    from pipeline import conforming_cut as CC
    V, F = icosphere(4)
    V = V * 10.0                                           # mm-ish scale
    best = None
    E = np.unique(np.sort(np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]), 1), axis=0)
    for off in np.linspace(0.0, 2.0, 401):
        s = V[:, 2] - 1.3 - off + 0.7 * np.sin(0.5 * V[:, 0]) * np.cos(0.4 * V[:, 1])
        sa, sb = s[E[:, 0]], s[E[:, 1]]
        x = sa * sb < 0
        tt = sa[x] / (sa[x] - sb[x])
        if np.minimum(tt, 1 - tt).min() < 0.035:          # conforming_cut clamps t to [0.03, 0.97]
            continue
        Vc, Fc_, arr, ncut, inf = CC.split(V, F, s, [np.arange(len(F))], return_info=True)
        if inf["snapped"] == 0:
            best = (s, Vc, Fc_, arr)
            break
    if best is None:
        ok("2-label vs conforming_cut: found a no-snap field", False)
    else:
        s, Vc, Fc_, arr = best
        V2, F2, L2, P2 = MC.cut(V, F, np.stack([s, -s], 1))
        from scipy.spatial import cKDTree
        a = Vc[len(V):]
        b = V2[len(V):]
        d1 = cKDTree(b).query(a)[0].max()
        d2 = cKDTree(a).query(b)[0].max()
        ok("2-label vs conforming_cut: same crossing count", len(a) == len(b), f"{len(a)} vs {len(b)}")
        ok("2-label vs conforming_cut: crossings within 1e-6 mm", max(d1, d2) < 1e-6, f"{max(d1, d2):.2e} mm")
        # label side agrees: conforming_cut leaves labels to the caller; s>0 side must be label 0 here
        cen = V2[F2].mean(1)
        sc = np.zeros(len(F2))
        w = bary(cen, V[F[P2, 0]], V[F[P2, 1]], V[F[P2, 2]])
        sc = (w * s[F[P2]]).sum(1)
        ok("2-label: s>0 side is label 0, s<0 side label 1", ((sc > 0) == (L2 == 0)).all())
        full_checks("2-label:", V, F, V2, F2, L2, P2)
    # --- timing on a large mesh (6 labels, ~1-5 % faces cut)
    if big:
        V, F = icosphere(8)
        S = V @ dirs.T + 0.02 * np.sin(40 * V[:, :1]) * np.cos(30 * V[:, 1:2])
        Q, _ = MC.quantise(S)
        t = time.time()
        Qs, moved = MC.snap_scores(V, F, Q, tmin=0.02)
        ts = time.time() - t
        V2, F2, L2, P2, info = MC.cut(V, F, Qs, qmin=0.01, return_info=True, on_low="report")
        print("big:", len(F), "faces", f"snap {ts:.1f}s", {k: (round(v, 3) if isinstance(v, float) else v) for k, v in info.items()})
        ok(f"big: {len(F)} faces cut in < 120 s", info["t_total"] + ts < 120, f"{info['t_total'] + ts:.1f}s")
        full_checks("big:", V, F, V2, F2, L2, P2)
    n = sum(r[1] for r in RES)
    print(f"\nselftest_multicut: {n}/{len(RES)} passed")
    return 0 if n == len(RES) else 1


if __name__ == "__main__":
    sys.exit(main())
