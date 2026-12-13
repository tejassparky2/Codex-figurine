"""slicer-free as-printed PROXY (to rank variants that were not sliced): slice the tilted print mesh at every layer
mid-height (0.16 mm), keep the black wall runs (connected black triangle/plane segments, joined through shared mesh
edges) and call a run that is shorter than one line width (0.42 mm) LOST.  survival_proxy = black wall length in
runs >= 0.42 mm / all black wall length, per zone (lash, brow, hairline).  Validated against the real G-code check
(m6_gcode.py) on the sliced objects before it is used on the others.
usage: m6_proxy.py OUT.json NAME_print.npz ..."""
import sys, json
from pathlib import Path
import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components

outp = sys.argv[1]
res = {}
ZN = {4: "lash", 2: "brow", 3: "hairline"}
for p in sys.argv[2:]:
    z = np.load(p)
    V, F, L, Z = z["v"], z["f"].astype(np.int64), z["l"].astype(int), z["zone"].astype(int)
    E = np.r_[F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]; Es = np.sort(E, 1)
    ue, einv = np.unique(Es, axis=0, return_inverse=True)
    fe = einv.reshape(3, -1).T                     # face -> its 3 edge ids
    zf = V[F][:, :, 2]
    tot = {k: 0.0 for k in ZN.values()}; kept = {k: 0.0 for k in ZN.values()}; nlost = {k: 0 for k in ZN.values()}
    for zz in np.arange(0.08, V[:, 2].max(), 0.16):
        m = (zf.min(1) < zz) & (zf.max(1) > zz) & (L == 1) & np.isin(Z, list(ZN))
        idx = np.flatnonzero(m)
        if len(idx) == 0:
            continue
        # crossing edges of each face (2 of 3) and the crossing points
        segs_e = []; segs_p = []
        for k in range(3):
            a = F[idx, k]; b = F[idx, (k + 1) % 3]
            za, zb = V[a, 2], V[b, 2]
            cr = (za - zz) * (zb - zz) < 0
            t = np.where(cr, (zz - za) / np.where(cr, zb - za, 1), 0)
            P = V[a] + (V[b] - V[a]) * t[:, None]
            segs_e.append(np.where(cr, fe[idx, k], -1)); segs_p.append(np.where(cr[:, None], P, np.nan))
        se = np.stack(segs_e, 1); sp = np.stack(segs_p, 1)
        ok = (se >= 0).sum(1) == 2
        idx, se, sp = idx[ok], se[ok], sp[ok]
        e2 = np.sort(se, 1)[:, 1:]                 # the two crossed edges (drop the -1)
        e2 = np.where(se >= 0, se, -1); e2 = np.sort(e2, 1)[:, 1:]
        pp = sp[~np.isnan(sp).any(2)].reshape(-1, 2, 3)
        ln = np.linalg.norm(pp[:, 0] - pp[:, 1], axis=1)
        # union segments sharing an edge
        n = len(idx)
        ids = np.r_[e2[:, 0], e2[:, 1]]; seg = np.r_[np.arange(n), np.arange(n)]
        o = np.argsort(ids); ids, seg = ids[o], seg[o]
        same = ids[1:] == ids[:-1]
        g = coo_matrix((np.ones(same.sum()), (seg[:-1][same], seg[1:][same])), shape=(n, n))
        nc, lab = connected_components(g, directed=False)
        clen = np.bincount(lab, weights=ln, minlength=nc)
        zone_s = Z[idx]
        for zc, zn in ZN.items():
            mz = zone_s == zc
            if not mz.any():
                continue
            tot[zn] += ln[mz].sum() * 0.16
            good = clen[lab] >= 0.42
            kept[zn] += ln[mz & good].sum() * 0.16
            nlost[zn] += len(np.unique(lab[mz & ~good]))
    res[Path(p).stem.replace("_print", "")] = {zn: dict(black_wall_mm2=round(tot[zn], 3), survival_proxy=round(kept[zn] / max(tot[zn], 1e-9), 3),
                                                     lost_runs=nlost[zn]) for zn in ZN.values()}
    print(Path(p).stem, res[Path(p).stem.replace("_print", "")])
json.dump(res, open(outp, "w"), indent=1)
