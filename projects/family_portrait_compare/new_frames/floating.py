"""Floating-region check, like Bambu Studio's warning: slice each object of a 3MF into layers (LH mm) on an XY grid
(PX mm), and report every island that starts in mid-air (no material under it in the layer below).
usage: python floating.py file.3mf [--json out.json]
"""
import json
import sys
from pathlib import Path

import numpy as np
from scipy import ndimage

H = Path(__file__).resolve().parent
sys.path.insert(0, str(H.parents[2] / "scripts"))
sys.path.insert(0, str(H))
import mesh3mf  # noqa: E402
import raycam  # noqa: E402

PX, LH, LH0 = 0.08, 0.12, 0.2      # Bambu A1 0.12 High Quality: first layer 0.2, then 0.12


def occupancy(V, F, px=None):
    PX_ = px or PX
    lo, hi = V.min(0), V.max(0)
    xs = np.arange(lo[0] + PX_ / 2, hi[0], PX_)
    ys = np.arange(lo[1] + PX_ / 2, hi[1], PX_)
    zs = np.r_[LH0 / 2, np.arange(LH0 + LH / 2, hi[2], LH)]
    sc = raycam.scene_of(V, F)
    X, Y = np.meshgrid(xs, ys, indexing="ij")
    org = np.c_[X.ravel(), Y.ravel(), np.full(X.size, -1.0)]
    d = np.array([0, 0, 1.0])
    cnt = np.zeros((X.size, len(zs) + 1), np.int16)
    alive = np.ones(X.size, bool)
    t = np.zeros(X.size)
    o = org.copy()
    for _ in range(60):
        idx = np.flatnonzero(alive)
        if not len(idx):
            break
        res = sc.run(o[idx].astype(np.float32), np.repeat(d[None], len(idx), 0).astype(np.float32), output=1)
        h = res["geomID"] >= 0
        alive[idx[~h]] = False
        ih = idx[h]
        t[ih] += res["tfar"][h]
        z = t[ih] - 1.0
        np.add.at(cnt, (ih, np.minimum(np.searchsorted(zs, z), len(zs))), 1)
        t[ih] += 1e-4
        o[ih] = org[ih] + d * t[ih, None]
    occ = (np.cumsum(cnt[:, :len(zs)], 1) % 2 == 1).reshape(len(xs), len(ys), len(zs))
    return occ, xs, ys, zs


def floating(V, F, px=None, dil=1):
    occ, xs, ys, zs = occupancy(V, F, px)
    PX_ = px or PX
    out = []
    for k in range(1, occ.shape[2]):
        lab, n = ndimage.label(occ[:, :, k])
        if not n:
            continue
        below = ndimage.binary_dilation(occ[:, :, k - 1], iterations=dil) if dil else occ[:, :, k - 1]
        for i in range(1, n + 1):
            isl = lab == i
            if not (isl & below).any():
                ii, jj = np.nonzero(isl)
                out.append({"z": float(zs[k]), "x": float(xs[ii].mean()), "y": float(ys[jj].mean()),
                            "area_mm2": float(isl.sum() * PX_ * PX_)})
    return out


if __name__ == "__main__":
    tm = mesh3mf.read_3mf(sys.argv[1])
    allres = {}
    for k, m in enumerate(tm.meshes):
        V = np.asarray(m.vertices, float)
        F = np.asarray(m.triangles, np.int64)
        fl = floating(V, F, px=0.04, dil=0)
        allres[f"object_{k + 1}"] = fl
        print(f"object {k + 1}: {len(fl)} floating island(s)")
        for f in fl:
            print(f"   starts at z={f['z']:.2f} mm, x={f['x']:.1f}, y={f['y']:.1f}, {f['area_mm2']:.2f} mm2")
    if "--json" in sys.argv:
        json.dump(allres, open(sys.argv[sys.argv.index("--json") + 1], "w"), indent=1)
