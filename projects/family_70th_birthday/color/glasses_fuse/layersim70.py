"""Layer simulation of a part around its glasses: what the slicer will see, layer by layer (0.2 mm), on a PX grid.

Columns of upward rays give the solid intervals and the face each interval starts on (the face a support would
touch).  Per slice plane z_k (layer tops at 0.2 k, planes 0.1 mm below):
  * overhang  = solid in layer k farther than STEP mm from any solid in layer k-1 (Orca's 30 deg support threshold:
    0.2 / tan 30 = 0.35 mm), on a glasses face;
  * island    = a connected piece of layer k with nothing under it in layer k-1, on a glasses face.
usage (check):  python layersim70.py <part.npz> <frame_label> [--mask key]
                (glasses = the largest frame-coloured connected piece in the head, or the per-face bool array <key>)
"""
import sys
from pathlib import Path

import numpy as np
from scipy import ndimage, sparse
from scipy.sparse.csgraph import connected_components

H = Path(__file__).resolve().parent
sys.path.insert(0, str(H))
import raycam  # noqa: E402

STEP = 0.2 / np.tan(np.radians(30.0))


def glasses_mask(V, F, L, FL):
    c = V[F].mean(1)
    nrm = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]])
    ar = np.linalg.norm(nrm, axis=1) / 2
    head = c[:, 2] > V[:, 2].max() - 45
    gsel = np.flatnonzero(head & (L == FL))
    Fg = F[gsel]
    e = np.r_[Fg[:, [0, 1]], Fg[:, [1, 2]]]
    nv = len(V)
    _, vlab = connected_components(sparse.coo_matrix((np.ones(len(e)), (e[:, 0], e[:, 1])), shape=(nv, nv)),
                                   directed=False)
    flab = vlab[Fg[:, 0]]
    G = np.zeros(len(F), bool)
    G[gsel[flab == np.bincount(flab, weights=ar[gsel]).argmax()]] = True
    return G


def simulate(V, F, G, px=0.08, margin=3.0, sc=None):
    """Returns dict: xs, ys, zk, O (solid), EZ (z where the interval starts), EF (face it starts on), U (overhang on
    G), D (distance of each solid pixel from layer k-1's solid), isl (list of (z, area, x, y))."""
    sc = sc or raycam.scene_of(V, F)
    c = V[F].mean(1)
    nz = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]])[:, 2]
    lo, hi = c[G].min(0) - margin, c[G].max(0) + margin
    xs = np.arange(lo[0], hi[0], px) + px / 2
    ys = np.arange(lo[1], hi[1], px) + px / 2
    gx, gy = np.meshgrid(xs, ys, indexing="ij")
    z0 = c[G, 2].min() - 1.5
    zk = np.arange(np.ceil(z0 / 0.2) * 0.2, hi[2] + 0.2, 0.2) - 0.1
    z0 -= 1.0
    n = gx.size
    O = np.zeros((len(zk), n), bool)
    EF = np.full((len(zk), n), -1, np.int64)
    EZ = np.full((len(zk), n), np.nan)
    cur = np.c_[gx.ravel(), gy.ravel(), np.full(n, z0)]
    alive = np.ones(n, bool)
    enter = np.full(n, -np.inf)
    ef = np.full(n, -1, np.int64)
    for _ in range(200):
        idx = np.flatnonzero(alive)
        if not len(idx):
            break
        res = sc.run(cur[idx].astype(np.float32), np.repeat([[0, 0, 1.0]], len(idx), 0).astype(np.float32), output=1)
        hit = res["geomID"] >= 0
        alive[idx[~hit]] = False
        ii = idx[hit]
        p = res["primID"].astype(np.int64)[hit]
        zh = cur[ii, 2] + res["tfar"].astype(float)[hit]
        goin = nz[p] < 0
        cl = ii[~goin]
        zc = zh[~goin]
        m = (zk[:, None] > enter[cl][None]) & (zk[:, None] < zc[None])
        O[:, cl] |= m
        EF[:, cl] = np.where(m, ef[cl][None], EF[:, cl])
        EZ[:, cl] = np.where(m, enter[cl][None], EZ[:, cl])
        enter[cl] = np.inf
        op = ii[goin]
        enter[op] = zh[goin]
        ef[op] = p[goin]
        cur[ii, 2] = zh + 1e-4
        alive[ii[zh > hi[2] + 0.3]] = False
    nx, ny = len(xs), len(ys)
    O = O.reshape(len(zk), nx, ny)
    EF = EF.reshape(len(zk), nx, ny)
    EZ = EZ.reshape(len(zk), nx, ny)
    onG = np.zeros_like(O)
    onG[EF >= 0] = G[EF[EF >= 0]]
    U = np.zeros_like(O)
    D = np.zeros(O.shape, np.float32)
    isl = []
    for k in range(1, len(zk)):
        if not (O[k] & onG[k]).any():
            continue
        D[k] = ndimage.distance_transform_edt(~O[k - 1]) * px
        U[k] = O[k] & onG[k] & (D[k] > STEP)
        lab, nl = ndimage.label(O[k], np.ones((3, 3)))
        if nl:
            ov = ndimage.sum(O[k - 1], lab, range(1, nl + 1))
            g_ = ndimage.sum(onG[k], lab, range(1, nl + 1))
            for j in np.flatnonzero((ov == 0) & (g_ > 0)):
                ij = np.argwhere(lab == j + 1)
                isl.append((float(zk[k]), ij.shape[0] * px * px, float(xs[ij[:, 0]].mean()), float(ys[ij[:, 1]].mean())))
    return dict(xs=xs, ys=ys, zk=zk, O=O, EF=EF, EZ=EZ, U=U, D=D, onG=onG, isl=isl, px=px)


def report(S, tag=""):
    U, D, px = S["U"], S["D"], S["px"]
    a = U.sum() * px * px
    a1 = (U & (D > 1.0)).sum() * px * px
    print(f"{tag}overhang on the glasses beyond Orca's 30 deg: {a:.1f} mm2 ({a1:.1f} mm2 more than 1 mm out); "
          f"islands on the glasses: {len(S['isl'])}, {sum(s[1] for s in S['isl']):.2f} mm2")
    for s in sorted(S["isl"], key=lambda s: -s[1])[:12]:
        print(f"   island z {s[0]:.1f}: {s[1]:.2f} mm2 at x {s[2]:.1f} y {s[3]:.1f}")


if __name__ == "__main__":
    z = np.load(sys.argv[1])
    V, F, L = z["v"].astype(float), z["f"].astype(np.int64), z["l"].astype(np.int64)
    if "--mask" in sys.argv:
        G = np.asarray(z[sys.argv[sys.argv.index("--mask") + 1]]).astype(bool)
    else:
        G = glasses_mask(V, F, L, int(sys.argv[2]))
    report(simulate(V, F, G))
