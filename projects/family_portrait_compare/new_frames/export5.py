"""Version 5 print file (2026-12-02, after v4 spaghettied on the Bambu A1).
v4 stood each one-piece pair on 16 thin snap-off posts (G-code cross-section 0.65-1.2 mm2, up to 7 mm tall): the posts
were knocked over and the arms then printed in mid-air.  v5 keeps the v4 pair (same mesh, same standing orientation,
front never on the sheet) and replaces every post by ONE solid support wall under each arm + hinge block:
  - the wall follows the underside of the arm with a GAP (peels off like slicer support), 1.0 mm wide at the top,
    2.2 mm wide lower down, on a 0.44 mm foot plate about 7 mm wide (large plate contact);
  - a few fused teeth (0.9 mm) tie the arm to the wall so it cannot lift, and so nothing starts in mid-air.
usage: python export5.py <out_dir> [--copies 2]
"""
import json
import sys
from pathlib import Path

import numpy as np
from scipy import ndimage as ndi

H = Path(__file__).resolve().parent
ROOT = H.parents[2]
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(H))
import manifold3d as mf  # noqa: E402
import mesh3mf  # noqa: E402
import raycam as rc  # noqa: E402
import floating  # noqa: E402

_src = (H / "export.py").read_text(encoding="utf-8").splitlines()
_a = next(i for i, l in enumerate(_src) if l.startswith("TARGET_FACES"))
_b = next(i for i, l in enumerate(_src) if i > _a and l.startswith(("wd =", "for name", "objs")) and not l.startswith("def"))
exec(chr(10).join(_src[_a:_b]))

out = Path(sys.argv[1])
out.mkdir(parents=True, exist_ok=True)
COPIES = int(sys.argv[sys.argv.index("--copies") + 1]) if "--copies" in sys.argv else 1
BLACK = "#0E0E10"
G = 0.1            # support grid, mm
GAP = 0.16         # air between the wall top and the arm
FOOT_T = 0.44      # foot plate: first layer 0.2 + two 0.12 layers
TOOTH_R = 0.45
TOOTH_EVERY = 4.0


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


def man(P, F):
    return mf.Manifold(mf.Mesh(vert_properties=P.astype(np.float32), tri_verts=F.astype(np.uint32)))


def arr(m):
    g = m.to_mesh()
    return np.asarray(g.vert_properties)[:, :3].astype(np.float64), np.asarray(g.tri_verts).astype(np.int64)


def boxes(mask, xs, ys, z0, z1):
    """one box per run of equal-height True cells along y"""
    out_ = []
    z1 = np.broadcast_to(z1, mask.shape)
    for i in range(mask.shape[0]):
        col = mask[i]
        if not col.any():
            continue
        j = 0
        while j < len(col):
            if not col[j]:
                j += 1
                continue
            k = j
            zt = z1[i, j]
            while k + 1 < len(col) and col[k + 1] and abs(z1[i, k + 1] - zt) < 1e-6:
                k += 1
            if zt - z0 > 0.02:
                # 0.01 mm overlap so neighbouring boxes fuse into one body
                out_.append(mf.Manifold.cube([G + 0.01, (k - j + 1) * G + 0.01, zt - z0])
                            .translate([xs[i] - G / 2, ys[j] - G / 2, z0]))
            j = k + 1
    return out_


def supports(P, F):
    """P: the pair as printed BEFORE the 180 deg turn (front at low y, arms toward +y).  Returns the support
    manifolds (wall + foot + teeth per arm) and a report."""
    sc = rc.scene_of(P, F)
    lo, hi = P.min(0), P.max(0)
    xs = np.arange(lo[0] - 5, hi[0] + 5, G)
    ys = np.arange(lo[1] - 5, hi[1] + 5, G)
    X, Y = np.meshgrid(xs, ys, indexing="ij")
    res = sc.run(np.c_[X.ravel(), Y.ravel(), np.full(X.size, -1.0)].astype(np.float32),
                 np.repeat(np.array([[0, 0, 1.0]], np.float32), X.size, 0), output=1)
    hit = (res["geomID"] >= 0).reshape(X.shape)
    zb = np.where(hit, res["tfar"].reshape(X.shape) - 1.0, np.inf)       # lowest surface of the model per column
    ycut = lo[1] + YCUT                                                  # behind the front: arms and hinge blocks
    zone = hit & (Y > ycut) & (zb > 0.9)
    lab, n = ndi.label(zone)
    walls, rep = [], []
    low = hit & (zb < 1.6)                                               # model near the plate: keep clear of it
    near_low = ndi.binary_dilation(low, iterations=int(0.9 / G))
    for i in range(1, n + 1):
        m = lab == i
        if m.sum() * G * G < 8:
            continue
        core = ndi.binary_erosion(m, iterations=int(round(0.6 / G)))     # 1.0 mm wide under a 2.2 mm arm
        core = ndi.binary_opening(core, iterations=2)
        if not core.any():
            continue
        # top of the wall: the underside of the arm minus the gap, snapped DOWN to a layer top (0.2, then 0.12 steps)
        zmin = ndi.minimum_filter(np.where(m, zb, 1e9), size=3)
        top = zmin - GAP
        top = 0.2 + np.floor((top - 0.2) / 0.12 + 1e-6) * 0.12
        top = np.where(core, top, 0)
        # lower, wider tier: +0.6 mm each side, 1.3 mm below the top
        wide = ndi.binary_dilation(core, iterations=int(round(0.6 / G))) & ~near_low
        top_w = ndi.grey_dilation(top, size=(13, 13)) - 1.32
        wide &= (top_w > FOOT_T + 0.2) & (~hit | (zb > top_w + 0.8))
        foot = ndi.binary_dilation(core, iterations=int(round(3.0 / G))) & ~near_low & (~hit | (zb > 1.6))
        foot = ndi.binary_opening(foot, iterations=3)
        parts = boxes(foot, xs, ys, 0.0, FOOT_T) + boxes(wide, xs, ys, 0.0, np.where(wide, top_w, 0)) \
            + boxes(core, xs, ys, 0.0, top)
        # teeth: fused pins from the wall top up into the arm, on the centre line of the wall: one at the lowest
        # point (where the arm starts printing) and one every TOOTH_EVERY mm
        ii, jj = np.nonzero(core)
        teeth = []
        j_lowest = int(jj[np.argmin(zb[ii, jj])])
        js = sorted(set([j_lowest] + list(range(jj.min() + 8, jj.max() - 4, int(TOOTH_EVERY / G))) + [int(jj.max()) - 6]))
        for j in js:
            sel = ii[jj == j]
            if not len(sel):
                continue
            ic = int(round(sel.mean()))
            if not core[ic, j]:
                ic = int(sel[np.argmin(np.abs(sel - ic))])
            zt, za = float(top[ic, j]), float(zb[ic, j])
            parts.append(mf.Manifold.cylinder(za - zt + 0.6, TOOTH_R + 0.1, TOOTH_R, 20)
                         .translate([xs[ic], ys[j], zt - 0.3]))
            teeth.append((round(float(xs[ic]), 2), round(float(ys[j]), 2), round(za, 2)))
        w = mf.Manifold.batch_boolean(parts, mf.OpType.Add)
        walls.append(w)
        rep.append({"wall_height_mm": round(float(top[core].max()), 2),
                    "wall_length_mm": round(float(np.ptp(ys[jj])), 1),
                    "wall_top_mm2": round(float(core.sum() * G * G), 1),
                    "wall_base_mm2": round(float((wide | core).sum() * G * G), 1),
                    "foot_mm2": round(float((foot | wide | core).sum() * G * G), 1),
                    "bodies": len(w.decompose()),
                    "teeth": len(teeth), "tooth_contact_mm2_each": round(float(np.pi * TOOTH_R ** 2), 2)})
    return walls, rep


YCUT = 5.0
if __name__ == "__main__":
    pieces, rep = [], {}
    for name in ("dad", "mom"):
        q = np.load(H / f"new4one_{name}.npz")
        r, u, d, p0 = q["r"], q["u"], q["d"], q["p0"]
        V = q["pair_v"].astype(np.float64)
        F = q["pair_f"].astype(np.int64)
        L = np.c_[(V - p0) @ r, (V - p0) @ d, (V - p0) @ u]          # x right, y back, z up (as worn)
        best = None
        for deg in np.arange(-20, 20.01, 0.5):                       # same roll rule as v4: lens bottoms on the plate
            P = L @ rot([0, 1, 0], np.radians(deg)).T
            P[:, 2] -= P[:, 2].min()
            c = contact(P, F)
            if best is None or c > best[0]:
                best = (c, deg, P)
        P = best[2]
        P[:, :2] -= (P[:, :2].min(0) + P[:, :2].max(0)) / 2
        Pd, Fd = decimate(P, F)
        Pd[:, 2] -= Pd[:, 2].min()
        walls, wrep = supports(Pd, Fd)
        pair = man(Pd, Fd)
        allm = mf.Manifold.batch_boolean([pair] + walls, mf.OpType.Add)
        Pa, Fa = arr(allm)
        Pa[:, :2] = -Pa[:, :2]                                       # front faces the front of the bed (seam at back)
        info = check(Pa, Fa)
        info["pair_volume_mm3"] = round(float(pair.volume()), 1)
        info["support_volume_mm3"] = round(float(sum(w.volume() for w in walls)), 1)
        info["orientation"] = (f"standing up as worn, rolled {best[1]:+.1f} deg so both lens bottoms touch the plate; "
                               "one solid support wall under each arm (supports OFF); front faces the front of the bed")
        info["plate_contact_mm2"] = round(contact(Pa, Fa), 1)
        info["walls"] = wrep
        fl = floating.floating(Pa, Fa, px=0.04, dil=0)
        info["floating_islands"] = [f for f in fl if f["area_mm2"] >= 0.006]
        rep[name] = info
        pieces.append((name, Pa, Fa))
        np.savez_compressed(out / f"_v5_{name}.npz", v=Pa, f=Fa, pv=-Pd * np.array([1, 1, -1]), pf=Fd)
        print(name, json.dumps(info, indent=1))
    # layout: one row per copy, dad left, mom right; 14 mm between objects (brims 5 mm each)
    objs, y = [], 128.0 - (COPIES - 1) * 24.0
    for c in range(COPIES):
        x = 128.0 - (sum(np.ptp(P[:, 0]) for _, P, _ in pieces) + 14.0) / 2
        for nm, P, F in pieces:
            w = np.ptp(P[:, 0])
            objs.append((P - np.array([P[:, 0].min(), 0, 0]) + np.array([x, y, 0]), F, None))
            x += w + 14.0
        y += 48.0
    fn = f"Family-00025-glasses-v5-{'2sets' if COPIES == 2 else '1set'}.3mf"
    mesh3mf.write_bambu_project(out / fn, objs, [BLACK], name="glasses-v5")
    json.dump(rep, open(out / f"export_v5_report_{COPIES}.json", "w"), indent=1)
    print("wrote", out / fn)
