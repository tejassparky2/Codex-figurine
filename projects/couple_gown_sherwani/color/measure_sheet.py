"""Inward wall thickness of skin faces: dupatta lining (a thin sheet) vs arm (a tube).  A ray goes inward (-normal) from
the face centre in 0.2 mm steps; it hits the far wall when the nearest face centre is within 0.25 mm and faces the
other way.  Prints the thickness at the owner's circled strips and on the arms.  in: whole/final_r2s.npz"""
import sys
from pathlib import Path

import numpy as np
from scipy.spatial import cKDTree

H = Path(__file__).resolve().parent
sys.path.insert(0, str(H.parents[2] / "scripts"))
import meshops  # noqa: E402

z = np.load(H / "whole" / "final_r2s.npz")
V, F, L = z["v"].astype(float), z["f"].astype(np.int64), np.asarray(z["l"]).astype(int)
P = np.load(H / "person_r2.npy").astype(int)[np.asarray(z["parent"])]
nrm, area = meshops.face_normals_areas(V, F)
c = V[F].mean(1)
reg = (P == 0) & (c[:, 2] > 35) & (c[:, 2] < 92) & (c[:, 0] > -42) & (c[:, 0] < 22)
tree = cKDTree(c[reg]); ridx = np.flatnonzero(reg)


def thickness(sel, dmax=6.0, step=0.2):
    q = np.flatnonzero(sel)
    out = np.full(len(q), np.inf)
    for d in np.arange(step, dmax + 1e-9, step):
        todo = ~np.isfinite(out)
        if not todo.any():
            break
        p = c[q[todo]] - nrm[q[todo]] * d
        dist, j = tree.query(p)
        f2 = ridx[j]
        hit = (dist < 0.25) & ((nrm[f2] * nrm[q[todo]]).sum(1) < -0.3)
        o = out[todo]; o[hit] = d; out[todo] = o
    return q, out


if __name__ == "__main__":
    skin = reg & (L == 0)
    q, t = thickness(skin)
    spots = {"left strip (dupatta?)": (-29, -24.5, 60, 88), "right strip": (4.5, 8.5, 72, 86),
             "left upper arm": (-24, -18, 70, 85), "left forearm": (-20, -12, 62, 70), "right forearm": (5, 13, 80, 86),
             "left hand": (-16, -8, 48, 56)}
    cq = c[q]
    for nm, (x0, x1, z0, z1) in spots.items():
        m = (cq[:, 0] > x0) & (cq[:, 0] < x1) & (cq[:, 2] > z0) & (cq[:, 2] < z1) & (cq[:, 1] < 0)
        tt = t[m]
        print(f"{nm:24s} {m.sum():6d} faces {area[q[m]].sum():6.1f} mm2  thickness: "
              f"<1.5 {np.mean(tt < 1.5):.0%}  <2.5 {np.mean(tt < 2.5):.0%}  median {np.median(tt):.2f}")
    np.save(H / "ac" / "skin_thickness.npy", np.c_[q, t])
