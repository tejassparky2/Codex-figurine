"""Version 3 print files: each FRONT printed standing up (as worn: the front face is a side wall, glossy like the earlier
r3 print, never on the textured sheet) and each ARM standing on its straight bottom edge.  All six pieces on one plate.
Reports per piece: size, watertight/bodies, plate contact, overhang area, and the glue face at each joint.
usage: python export3.py <out_dir>
"""
import json
import sys
from pathlib import Path

import numpy as np

H = Path(__file__).resolve().parent
ROOT = H.parents[2]
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(H))
import mesh3mf  # noqa: E402
from export import decimate, check  # noqa: E402

out = Path(sys.argv[1])
ONE = "--one" in sys.argv
out.mkdir(parents=True, exist_ok=True)
BLACK = "#0E0E10"


def rot(axis, ang):
    axis = np.asarray(axis, float) / np.linalg.norm(axis)
    K = np.array([[0, -axis[2], axis[1]], [axis[2], 0, -axis[0]], [-axis[1], axis[0], 0]])
    return np.eye(3) + np.sin(ang) * K + (1 - np.cos(ang)) * K @ K


def contact(P, F, tol=0.12):
    n = np.cross(P[F[:, 1]] - P[F[:, 0]], P[F[:, 2]] - P[F[:, 0]])
    a = np.linalg.norm(n, axis=1) / 2
    nz = n[:, 2] / (2 * a + 1e-12)
    zc = P[F].mean(1)[:, 2]
    return float(a[(zc < P[:, 2].min() + tol) & (nz < -0.7)].sum())


def add_posts(P, F):
    """owner 2026-12-02 'its getting too much support': two thin snap-off posts under each arm instead of slicer
    supports.  Stem 1.1-1.3 mm, tip about 0.9 mm wide where it touches the arm, 2.8-3.2 mm foot on the plate.
    The tip must stay printable: at 0.6 mm (radius 0.3) Bambu Studio dropped the last layers of the cone, so the
    G-code post stopped 0.1-0.2 mm under the frame and the frame started in mid-air (G-code check, 2026-12-02)."""
    import manifold3d as mf
    ymin = P[:, 1].min()
    arm = P[:, 1] > ymin + 6.0
    xc = 0.5 * (P[:, 0].min() + P[:, 0].max())
    parts = [mf.Manifold(mf.Mesh(vert_properties=P.astype(np.float32), tri_verts=F.astype(np.uint32)))]
    n = 0
    for side in (P[:, 0] < xc, P[:, 0] >= xc):
        A = P[arm & side]
        if len(A) < 50:
            continue
        ylo, yhi = A[:, 1].min(), A[:, 1].max()
        for y0 in (ylo + 0.45 * (yhi - ylo), yhi - 2.0):
            sl = A[np.abs(A[:, 1] - y0) < 0.3]
            if not len(sl):
                continue
            zb = sl[:, 2].min()
            x0 = sl[sl[:, 2] < zb + 0.2, 0].mean()
            if zb < 1.5:
                continue
            foot = mf.Manifold.cylinder(0.4, 1.6, 1.6, 32)
            stem = mf.Manifold.cylinder(max(zb - 0.7, 0.4), 0.65, 0.65, 24)
            tip = mf.Manifold.cylinder(0.85, 0.65, 0.45, 24).translate([0, 0, zb - 0.7])
            parts.append((foot + stem + tip).translate([x0, y0, 0]))
            n += 1
    out = mf.Manifold.batch_boolean(parts, mf.OpType.Add)
    # then: no island may start in mid-air (Bambu Studio: "object has floating regions").  Slice at Bambu's layers
    # (first 0.2, then 0.12 mm, 0.04 mm grid).  Island with nothing below -> a snap-off post under it.  Island over the
    # model (a tiny downward bump, e.g. inside a lens top) -> shave the bump off up to where it joins supported material.
    import floating
    from scipy import ndimage as ndi
    for _ in range(5):
        mg = out.to_mesh()
        Pm = np.asarray(mg.vert_properties)[:, :3].astype(np.float64)
        Fm = np.asarray(mg.tri_verts).astype(np.int64)
        occ, xs_, ys_, zs_ = floating.occupancy(Pm, Fm, px=0.04)
        isl = []
        for k in range(1, occ.shape[2]):
            lab_, n_ = ndi.label(occ[:, :, k])
            for i in range(1, n_ + 1):
                m_ = lab_ == i
                if not (m_ & occ[:, :, k - 1]).any() and m_.sum() * 0.0016 >= 0.006 and zs_[k] >= 0.3:
                    isl.append((k, m_))
        if not isl:
            break
        sc_ = None
        extra, cut = [], []
        import raycam as rc
        sc_ = rc.scene_of(Pm, Fm)
        for k, m_ in isl:
            ii, jj = np.nonzero(m_)
            x0, y0, z0 = xs_[ii].mean(), ys_[jj].mean(), zs_[k]
            res = sc_.run(np.array([[x0, y0, z0 - 0.1]], np.float32), np.array([[0, 0, -1.0]], np.float32), output=1)
            if res["geomID"][0] < 0:                               # nothing below: post
                zb = z0
                if zb < 1.2:
                    p = mf.Manifold.cylinder(zb + 0.12, 0.55, 0.45, 24) + mf.Manifold.cylinder(0.3, 1.2, 1.2, 24)
                else:
                    p = (mf.Manifold.cylinder(0.4, 1.4, 1.4, 32) + mf.Manifold.cylinder(max(zb - 0.6, 0.4), 0.55, 0.55, 24)
                         + mf.Manifold.cylinder(0.72, 0.55, 0.45, 24).translate([0, 0, zb - 0.6]))
                extra.append(p.translate([x0, y0, 0]))
                n += 1
                continue
            if m_.sum() * 0.0016 < 0.02:
                continue                                            # a speck over the model: leave it
            # over the model: grow the bump upward until it joins material that has support below, then cut it away
            region, S = [], m_
            near = np.hypot(*np.meshgrid(xs_ - x0, ys_ - y0, indexing="ij")) <= 1.2
            for j in range(k, min(k + 10, occ.shape[2] - 1)):
                region.append((j, S))
                lab2, _ = ndi.label(occ[:, :, j + 1])
                ids = np.unique(lab2[ndi.binary_dilation(S, iterations=1) & occ[:, :, j + 1]])
                ids = ids[ids > 0]
                nxt = np.isin(lab2, ids)
                if (nxt & occ[:, :, j] & ~S).any():                 # joined supported material: stop
                    break
                S = nxt & near
            for j, Sj in region:
                a_, b_ = np.nonzero(ndi.binary_dilation(Sj, iterations=1))
                for xi, yi in zip(a_, b_):
                    zlo = zs_[j] - (0.1 if j == 0 else 0.06) - 0.02
                    cut.append(mf.Manifold.cube([0.06, 0.06, 0.16]).translate([xs_[xi] - 0.03, ys_[yi] - 0.03, zlo]))
        if extra:
            out = mf.Manifold.batch_boolean([out] + extra, mf.OpType.Add)
        if cut:
            out = out - mf.Manifold.batch_boolean(cut, mf.OpType.Add)
            parts_ = out.decompose()
            out = max(parts_, key=lambda q: q.volume())
    mg = out.to_mesh()
    return np.asarray(mg.vert_properties)[:, :3].astype(np.float64), np.asarray(mg.tri_verts).astype(np.int64), n


pieces, rep = [], {}
for name in ("dad", "mom"):
    q = np.load(H / (f"new3one_{name}.npz" if ONE else f"new3_{name}.npz"))
    r, u, d, p0 = q["r"], q["u"], q["d"], q["p0"]
    for part in (("pair",) if ONE else ("front", "armL", "armR")):
        V = q[f"{part}_v"].astype(np.float64)
        F = q[f"{part}_f"].astype(np.int64)
        L = np.c_[(V - p0) @ r, (V - p0) @ d, (V - p0) @ u]          # x right, y back, z up (as worn)
        if part in ("front", "pair"):
            best = None
            for deg in np.arange(-20, 20.01, 0.5):                       # roll so the lens bottoms sit on the plate
                P = L @ rot([0, 1, 0], np.radians(deg)).T
                P[:, 2] -= P[:, 2].min()
                c = contact(P, F)
                if best is None or c > best[0]:
                    best = (c, deg, P)
            P = best[2]
            how = f"standing up as worn, rolled {best[1]:+.1f} deg so both lens bottoms touch the plate"
        else:
            a = float(q[f"{part}_slope"])                               # arm line y = a t + b
            P = L @ rot([1, 0, 0], -np.arctan(a)).T                     # arm line horizontal
            P = P[:, [1, 0, 2]]                                         # along the arm -> X
            P[:, 2] -= P[:, 2].min()
            how = "standing on its straight bottom edge, inner (glue) side vertical"
        P[:, :2] -= (P[:, :2].min(0) + P[:, :2].max(0)) / 2
        Pd, Fd = decimate(P, F)
        Pd[:, 2] -= Pd[:, 2].min()
        if part == "pair":
            Pd, Fd, posts = add_posts(Pd, Fd)
            how += f"; {posts} snap-off posts under the arms (supports OFF)"
            # turn 180 deg about Z: the front faces the FRONT of the bed, so Bambu's seam 'back' lands on the inner
            # faces (against the face, in the hair), never on the front of the frame
            Pd[:, :2] = -Pd[:, :2]
            how += "; turned so the front faces the front of the bed"
        info = check(Pd, Fd)
        info["orientation"] = how
        info["plate_contact_mm2"] = round(contact(Pd, Fd), 1)
        rep[f"{name}_{part}"] = info
        pieces.append((f"{name}_{part}", Pd, Fd))
        print(f"{name} {part}: {info['size_mm']} mm, bodies {info['bodies']}, open {info['open_edges']}, "
              f"contact {info['plate_contact_mm2']} mm2, overhang>45 {info['overhang_over45_mm2']} mm2 - {how}")
# layout: fronts in a row, arms in a row below them
objs, x, y = [], 30.0, 120.0
for nm, P, F in pieces:
    if nm.endswith("front") or nm.endswith("pair"):
        w = np.ptp(P[:, 0])
        objs.append((P + np.array([x + w / 2, y, 0]), F, None))
        x += w + 10
arms = [(nm, P, F) for nm, P, F in pieces if not (nm.endswith("front") or nm.endswith("pair"))]
for i, (nm, P, F) in enumerate(arms):                       # arms in two rows of two under the fronts
    x = 30.0 + (i % 2) * 34.0
    y = 140.0 + (i // 2) * 14.0
    w = np.ptp(P[:, 0])
    objs.append((P + np.array([x + w / 2, y, 0]), F, None))
fn = "Family-00025-glasses-v3-onepiece.3mf" if ONE else "Family-00025-glasses-v3-all.3mf"
mesh3mf.write_bambu_project(out / fn, objs, [BLACK], name="glasses-v3")
json.dump(rep, open(out / ("export_v3one_report.json" if ONE else "export_v3_report.json"), "w"), indent=1)
print("wrote", out / fn)
