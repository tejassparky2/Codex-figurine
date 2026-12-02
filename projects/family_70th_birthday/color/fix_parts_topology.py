"""Family 70th parts: make each part survive a slicer's vertex weld (print_gate: "after slicer-style welding: N
non-manifold edges, M degenerate triangles").  Labels and per-face arrays (l, cap, src) are carried face by face.
 1. collapse micro edges (< MICRO mm, left by exact colour cuts such as the girl's designed brow stroke): union-find on
    short edges, merged vertex at the mean, collapsed and duplicate faces dropped;
 2. vertices that a 0.1 um weld would merge although they are different vertices (they would create a non-manifold
    edge or a degenerate face): each copy is pushed NUDGE mm along its own vertex normal (inwards) so the weld keeps
    them apart;
 3. check: every edge shared by exactly 2 faces before and after a simulated weld, no degenerate faces, volume change.
Same recipe as projects/barista/tools/fix_topology.py (EXP-094), numpy only.
usage: python fix_parts_topology.py name [name ...]      (parts/<name>.npz in place; a .bak copy is kept)
"""
import shutil
import sys
from pathlib import Path

import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components

H = Path(__file__).resolve().parent
MICRO = float(__import__("os").environ.get("MICRO", "0.005"))
WELD = 1e-4
NUDGE = 0.003


def volume(V, F):
    a, b, c = V[F[:, 0]], V[F[:, 1]], V[F[:, 2]]
    return float(np.einsum("ij,ij->i", a, np.cross(b, c)).sum() / 6.0)


def edge_use(F, nv):
    E = np.sort(np.r_[F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]], 1)
    _, cnt = np.unique(E[:, 0] * nv + E[:, 1], return_counts=True)
    return int((cnt > 2).sum()), int((cnt == 1).sum())


def welded(V, F):
    key = np.round(V / WELD).astype(np.int64)
    _, inv = np.unique(key, axis=0, return_inverse=True)
    Fw = inv.ravel()[F]
    deg = (Fw[:, 0] == Fw[:, 1]) | (Fw[:, 1] == Fw[:, 2]) | (Fw[:, 0] == Fw[:, 2])
    nm, op = edge_use(Fw[~deg], inv.max() + 1)
    return nm, int(deg.sum()), inv.ravel()


def main():
    for nm in sys.argv[1:]:
        p = H / "parts" / f"{nm}.npz"
        z = dict(np.load(p))
        V, F = z["v"].astype(float), z["f"].astype(np.int64)
        per = {k: v for k, v in z.items() if k not in ("v", "f") and hasattr(v, "__len__") and len(v) == len(F)}
        vol0 = volume(V, F)
        nm0, dg0, _ = welded(V, F)
        # 1) micro edges
        for it in range(6):
            E = np.r_[F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]
            ln = np.linalg.norm(V[E[:, 0]] - V[E[:, 1]], axis=1)
            short = E[ln < MICRO]
            if not len(short):
                break
            n = len(V)
            _, lab = connected_components(coo_matrix((np.ones(len(short)), (short[:, 0], short[:, 1])), shape=(n, n)),
                                          directed=False)
            cnt = np.bincount(lab)
            sums = np.zeros((lab.max() + 1, 3)); np.add.at(sums, lab, V)
            V = np.where((cnt[lab] > 1)[:, None], (sums / cnt[:, None])[lab], V)
            order = np.argsort(lab, kind="stable"); first = np.r_[True, lab[order][1:] != lab[order][:-1]]
            rep = np.zeros(lab.max() + 1, np.int64); rep[lab[order][first]] = order[first]
            F = rep[lab][F]
            keep = (F[:, 0] != F[:, 1]) & (F[:, 1] != F[:, 2]) & (F[:, 0] != F[:, 2])
            srt = np.sort(F, 1); _, idx, c2 = np.unique(srt, axis=0, return_index=True, return_counts=True)
            dup = np.zeros(len(F), bool); dup[idx[c2 > 1]] = True
            dupall = np.isin(np.arange(len(F)), np.flatnonzero(np.isin(np.unique(srt, axis=0, return_inverse=True)[1].ravel(),
                                                                        np.flatnonzero(c2 > 1))))
            keep &= ~dupall
            F = F[keep]; per = {k: v[keep] for k, v in per.items()}
            print(f"  {nm} pass {it}: {len(short)} micro edges collapsed, {(~keep).sum()} faces removed")
        # 2) vertices a weld would merge although distinct
        key = np.round(V / WELD).astype(np.int64)
        _, inv, cnts = np.unique(key, axis=0, return_inverse=True, return_counts=True)
        inv = inv.ravel()
        clash = cnts[inv] > 1
        if clash.any():
            fn = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]])
            vn = np.zeros_like(V); np.add.at(vn, F.ravel(), np.repeat(fn, 3, axis=0))
            vn /= np.linalg.norm(vn, axis=1, keepdims=True) + 1e-12
            V[clash] -= NUDGE * vn[clash]
            print(f"  {nm}: {int(clash.sum())} coincident vertices nudged {NUDGE} mm apart")
        used = np.unique(F); remap = -np.ones(len(V), np.int64); remap[used] = np.arange(len(used))
        V, F = V[used], remap[F]
        nm1, dg1, _ = welded(V, F)
        nmi, opi = edge_use(F, len(V))
        vol1 = volume(V, F)
        print(f"{nm}: before weld-check {nm0} non-manifold / {dg0} degenerate -> after {nm1} / {dg1}; by index "
              f"non-manifold {nmi}, open {opi}; volume {vol0:.1f} -> {vol1:.1f} mm3 ({100 * (vol1 - vol0) / vol0:+.3f} %)")
        shutil.copy(p, p.with_suffix(".bak.npz"))
        out = dict(z); out["v"] = V; out["f"] = F.astype(z["f"].dtype); out.update(per)
        np.savez(p, **out)


if __name__ == "__main__":
    main()
