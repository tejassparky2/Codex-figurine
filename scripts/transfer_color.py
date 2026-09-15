#!/usr/bin/env python3
"""Carry colour from a textured mesh onto a DIFFERENT mesh of the same subject.

A client who already sells a printed figurine has a mesh they trust -- proven
on the plate, the right size, the right detail. What it does not have is a
texture, so nothing can tell a filament where to go. Tripo can generate a
textured model from the reference art, but that is a different mesh: generating
one and printing it would throw away the geometry the client already validated.

So generate the texture donor, then move only the COLOUR across. Every vertex
of the client's mesh keeps its position; it just gains a colour sampled from the
nearest point on the donor surface.

The whole thing rests on alignment, and alignment is not assumed here, it is
searched. The donor arrives Y-up and normalised to a unit box while the client
mesh is Z-up in millimetres, so the up axis is corrected, the scale matched by
height, and then the yaw swept -- the reconstruction's facing direction is
unknown and a figure that is 180 degrees out would transfer a face onto the back
of a head. Both handednesses are tried, because glTF and 3MF disagree. The
winner is whichever gives the lowest nearest-point error, and that error is
REPORTED: if it is a large fraction of the model's size the transfer is not
trustworthy and the report says so rather than writing a confident-looking file.
"""
import argparse
import sys
from pathlib import Path

import numpy as np
from scipy.spatial import cKDTree

sys.path.insert(0, str(Path(__file__).resolve().parent))
from glbread import load_colored  # noqa: E402
from mesh3mf import read_3mf, write_colorgroup_3mf  # noqa: E402


def as_z_up(v, up):
    if up == "y":
        return np.stack([v[:, 0], -v[:, 2], v[:, 1]], 1)
    if up == "z":
        return v.copy()
    raise SystemExit("--donor-up must be y or z")


def rot_z(a):
    c, s = np.cos(a), np.sin(a)
    return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]])


def fit(src, dst_tree, angles, mirror):
    """Best yaw (and optional mirror) by nearest-point RMS on a subsample."""
    best = None
    for mir in ([False, True] if mirror else [False]):
        s = src.copy()
        if mir:
            s[:, 0] = -s[:, 0]
        for a in angles:
            p = s @ rot_z(a).T
            d, _ = dst_tree.query(p, workers=-1)
            rms = float(np.sqrt((d ** 2).mean()))
            if best is None or rms < best[0]:
                best = (rms, a, mir)
    return best


def umeyama(X, Y, with_scale=True):
    """Least-squares similarity transform taking X onto Y (Umeyama 1991)."""
    mx, my = X.mean(0), Y.mean(0)
    Xc, Yc = X - mx, Y - my
    C = Yc.T @ Xc / len(X)
    U, D, Vt = np.linalg.svd(C)
    S = np.eye(3)
    if np.linalg.det(U) * np.linalg.det(Vt) < 0:
        S[2, 2] = -1
    R = U @ S @ Vt
    var = (Xc ** 2).sum() / len(X)
    s = float((D * np.diag(S)).sum() / var) if with_scale else 1.0
    t = my - s * R @ mx
    return s, R, t


def icp(src, dst_tree, iters=40, reject=0.25, verbose=True):
    """Refine a coarse fit. Point-to-point, trimmed, with scale.

    The coarse pass only finds yaw and a height scale, which left 1.46 mm RMS
    between the two meshes -- 30-50% of the size of an eye feature, so the eyes
    transferred as noise. Proper registration solves all six rigid degrees of
    freedom plus scale, and trims the worst correspondences each round so that
    genuinely different regions (a feather the donor shaped differently) cannot
    drag the fit.
    """
    S, R, T = 1.0, np.eye(3), np.zeros(3)
    cur = src.copy()
    prev = None
    for k in range(iters):
        d, idx = dst_tree.query(cur, workers=-1)
        keep = d <= np.quantile(d, 1.0 - reject)
        s_, R_, t_ = umeyama(cur[keep], dst_tree.data[idx[keep]])
        cur = (s_ * (R_ @ cur.T).T) + t_
        S = s_ * S
        R = R_ @ R
        T = s_ * (R_ @ T) + t_
        rms = float(np.sqrt((d[keep] ** 2).mean()))
        if verbose and (k < 3 or k % 10 == 9):
            print(f"      icp {k+1:3d}: trimmed RMS {rms:.3f} mm")
        if prev is not None and abs(prev - rms) < 1e-4:
            break
        prev = rms
    return S, R, T, rms


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("target", help="the mesh to colour (3MF)")
    ap.add_argument("--donor", required=True, help="textured GLB to sample from")
    ap.add_argument("-o", "--out", required=True)
    ap.add_argument("--palette", help="quantise to these colours (comma hex); "
                                      "omit to write the sampled colours raw")
    ap.add_argument("--knn", type=int, default=8,
                    help="donor points averaged per target face "
                         "(default 8; 1 reproduces the old "
                         "single-nearest behaviour)")
    ap.add_argument("--smooth", type=float, default=10.0,
                    help="ICM boundary regularisation strength "
                         "(default 10; 0 disables)")
    ap.add_argument("--icp", type=int, default=40,
                    help="ICP refinement iterations after the "
                         "coarse fit (default 40; 0 disables)")
    ap.add_argument("--reject", type=float, default=0.25,
                    help="fraction of worst correspondences "
                         "trimmed each ICP round (default 0.25)")
    ap.add_argument("--donor-up", default="y", choices=["y", "z"])
    ap.add_argument("--no-mirror", action="store_true")
    ap.add_argument("--coarse", type=int, default=72,
                    help="yaw steps in the coarse sweep (default 72 = 5 deg)")
    ap.add_argument("--sample", type=int, default=30000,
                    help="points used while searching (default 30,000)")
    a = ap.parse_args()

    doc = read_3mf(a.target)
    tv = np.asarray(doc.mesh.vertices, float)
    tf = np.asarray(doc.mesh.triangles, int)
    print(f"  target: {len(tv):,} verts, {len(tf):,} faces, "
          f"{np.ptp(tv[:,0]):.1f} x {np.ptp(tv[:,1]):.1f} x {np.ptp(tv[:,2]):.1f} mm")

    dv, df, dcol = load_colored(a.donor)[:3]
    dv = np.asarray(dv, float)
    dcol = np.asarray(dcol, float)
    dcol = dcol * 255 if dcol.max() <= 1.0001 else dcol
    dv = as_z_up(dv, a.donor_up)

    # match height, then put both bases at z=0 and centre them in XY
    scale = np.ptp(tv[:, 2]) / max(np.ptp(dv[:, 2]), 1e-9)
    dv *= scale
    dv[:, 0] -= dv[:, 0].mean(); dv[:, 1] -= dv[:, 1].mean()
    dv[:, 2] -= dv[:, 2].min()
    tc = tv.copy()
    cx, cy = tc[:, 0].mean(), tc[:, 1].mean()
    tc[:, 0] -= cx; tc[:, 1] -= cy; tc[:, 2] -= tc[:, 2].min()
    print(f"  donor scaled by {scale:,.1f}x to match height")

    tree = cKDTree(tc)
    rng = np.random.default_rng(0)
    sub = dv[rng.choice(len(dv), min(a.sample, len(dv)), replace=False)]
    rms, ang, mir = fit(sub, tree, np.linspace(0, 2*np.pi, a.coarse, endpoint=False),
                        not a.no_mirror)
    fine = np.linspace(ang - np.pi/a.coarse, ang + np.pi/a.coarse, 21)
    rms, ang, mir = fit(sub, tree, fine, False) if not mir else \
                    fit(np.stack([-sub[:,0], sub[:,1], sub[:,2]], 1), tree, fine, False)
    print(f"  best alignment: yaw {np.degrees(ang):6.1f} deg, "
          f"mirror {'YES' if mir else 'no'}, RMS {rms:.2f} mm "
          f"({100*rms/np.ptp(tv[:,2]):.1f}% of height)")
    if rms > 0.06 * np.ptp(tv[:, 2]):
        print("  !! POOR ALIGNMENT -- the two meshes are not the same shape.")
        print("     Colour will smear across boundaries. Do not trust this file.")

    if mir:
        dv[:, 0] = -dv[:, 0]
    dv = dv @ rot_z(ang).T

    if a.icp > 0:
        print(f"  refining with ICP ({a.icp} iterations, trimming the worst "
              f"{100*a.reject:.0f}% of correspondences each round)")
        sub2 = dv[rng.choice(len(dv), min(a.sample * 3, len(dv)),
                             replace=False)]
        S_, R_, T_, rms2 = icp(sub2, tree, a.icp, a.reject)
        dv = (S_ * (R_ @ dv.T).T) + T_
        d3, _ = tree.query(dv[rng.choice(len(dv), min(a.sample, len(dv)),
                                         replace=False)], workers=-1)
        full = float(np.sqrt((d3 ** 2).mean()))
        print(f"  after ICP: RMS {full:.2f} mm "
              f"({100*full/np.ptp(tv[:,2]):.1f}% of height), "
              f"was {rms:.2f} mm")
        rms = full
        if rms > 0.06 * np.ptp(tv[:, 2]):
            print("  !! still poor -- treat the result as unreliable")

    # Vote, do not sample. One nearest donor vertex per face was the first
    # attempt and it is wrong wherever it matters: the two meshes differ by
    # ~1.5% of height, so near a colour boundary the single nearest vertex is a
    # coin flip and every edge comes out ragged. Measured on the first run, 787
    # colour regions of which 622 were under 1 mm^2 -- speckle all along the
    # hairline, the eyes and the jewellery. Averaging the k nearest donor
    # points, weighted by 1/distance, makes a boundary face agree with its
    # surroundings instead of with one arbitrary vertex.
    cen = tc[tf].mean(1)
    dtree = cKDTree(dv)
    dist, idx = dtree.query(cen, k=a.knn, workers=-1)
    if a.knn == 1:
        dist, idx = dist[:, None], idx[:, None]
    w = 1.0 / np.maximum(dist, 1e-6)
    w /= w.sum(1, keepdims=True)
    col = (dcol[idx] * w[:, :, None]).sum(1)
    print(f"  transferred: {a.knn} nearest donor points per face, "
          f"median gap {np.median(dist[:,0]):.2f} mm, "
          f"95th pct {np.percentile(dist[:,0],95):.2f} mm")

    if a.palette:
        pal = [h.strip() for h in a.palette.split(",") if h.strip()]
        rgb = np.array([[int(h.lstrip('#')[i:i+2], 16) for i in (0,2,4)]
                        for h in pal], float)
        from palette_from_input import to_lab
        d2 = np.linalg.norm(to_lab(col)[:, None, :] - to_lab(rgb)[None], axis=2)
        ci = d2.argmin(1)
        if a.smooth > 0:
            # Iterated Conditional Modes. Each face pays the Lab distance to
            # the slot it takes, plus `smooth` for every neighbour it disagrees
            # with. A face sitting on a real boundary keeps its colour because
            # the data term dominates; a lone speck surrounded by one colour
            # cannot pay for its neighbours and flips. This is boundary
            # regularisation, not blurring -- no face moves geometrically.
            from collections import defaultdict as _dd
            eg = _dd(list)
            for p_, q_ in ((0, 1), (1, 2), (2, 0)):
                kk = np.sort(tf[:, [p_, q_]], axis=1)
                for j, (pp, qq) in enumerate(kk):
                    eg[(pp, qq)].append(j)
            nbr = [[] for _ in range(len(tf))]
            for val in eg.values():
                if len(val) == 2:
                    nbr[val[0]].append(val[1])
                    nbr[val[1]].append(val[0])
            nbr = [np.array(x, int) for x in nbr]
            for it in range(12):
                moved = 0
                for j in range(len(tf)):
                    n = nbr[j]
                    if not len(n):
                        continue
                    cost = d2[j].copy()
                    cnt = np.bincount(ci[n], minlength=len(rgb))
                    cost += a.smooth * (len(n) - cnt)
                    b = int(cost.argmin())
                    if b != ci[j]:
                        ci[j] = b
                        moved += 1
                if moved == 0:
                    break
            print(f"  --smooth {a.smooth}: settled after {it + 1} pass(es)")
        p0, p1, p2 = tv[tf[:,0]], tv[tf[:,1]], tv[tf[:,2]]
        ar = 0.5*np.linalg.norm(np.cross(p1-p0, p2-p0), axis=1)
        print("\n  per-slot coverage")
        for i, h in enumerate(pal):
            print(f"     {h}  {100*ar[ci==i].sum()/ar.sum():6.2f}% of area")
        write_colorgroup_3mf(a.out, tv, tf, ci, pal)
    else:
        uniq, ci = np.unique((col // 8 * 8).astype(int), axis=0,
                             return_inverse=True)
        pal = ["#%02X%02X%02X" % tuple(c) for c in uniq]
        print(f"  {len(pal):,} distinct colours (raw)")
        write_colorgroup_3mf(a.out, tv, tf, ci, pal)
    print(f"\n  -> {a.out}")


if __name__ == "__main__":
    main()
