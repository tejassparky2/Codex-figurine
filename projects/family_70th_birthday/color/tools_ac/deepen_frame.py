"""Make glasses rims DEEPER from behind, where they stand free of the face: invisible from the straight front view,
stronger in shipping and at support removal.

Why (owner, 2026-12-03 evening: "i want glasses to be strongest so it survives support remove and shipping"):
grandma's brow-gap glasses (r17) pass the fragile gate with the owner's own supports, but their thinnest rim
sections are 1.75-1.98 mm2 (outer sides, by the hinges) and the outer corners stand free for 5-9 mm. Bending
strength of a rim grows with section^1.5 (and stiffness front-to-back with depth^3), so a rim 1.6 -> 2.6 mm deep is
about 2x as strong. Seen from the front nothing changes: material is added only straight behind the rim's own
front silhouette (eroded by 0.1 mm), never into the lens openings.

How: rays straight back along the LEVEL --front view (with --frame-axis: along the frame's own normal, refined from its
front-facing normals as fragile_fix.fuse_pair does; the 70th grandma's frame faces 14 deg down, so that would show
material above the upper rim in the level view). Where the first hit is the frame (the frame-colour patch connected to --seed), the frame there is thinner
than --max-thick along the ray (a free-standing rim, not a join or an arm), and there is air behind it, the rim is
extended backward to --depth total (or as far as the air allows, keeping --clear off anything behind: skin, lashes,
brows). The fill is meshed (marching cubes) and united with manifold3d keeping face ids (fragile_fix._union), new
faces take the frame label.

Measured (2026-12-03, fragile_gate.py with the sheet-skeleton fix): grandma r17 weakest rim section 1.76 / 1.68 ->
2.70 / 2.58 mm2, longest free stretch 5.5 / 10.0 -> 1.2 / 6.0 mm; boy 1.97 -> 3.6 mm2. Gate a deepened part only
with fragile_gate.py from 2026-12-03 night on: before, a deep rim's sheet-like skeleton read as 5-8x its length.

usage: python deepen_frame.py part.npz out.npz --label 1 --seed X Y Z --box X0 X1 Y0 Y1 Z0 Z1
                              [--front 0 -1 0] [--depth 2.6] [--clear 0.3] [--max-thick 3.0]
  grandma: --label 1 --seed -10.8 -14.2 107.5 --box -41 -6 -18 -11 99 113.5
  boy:     --label 3 --seed 52.14 -24.23 78.63 --box 30 56 -25 -15 72 81.5
"""
import argparse
import sys
from pathlib import Path

import numpy as np
from scipy import ndimage

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / "scripts"))
import fragile_fix as FX  # noqa: E402

ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
ap.add_argument("part", type=Path)
ap.add_argument("out", type=Path)
ap.add_argument("--label", type=int, required=True, help="frame label in the npz")
ap.add_argument("--seed", type=float, nargs=3, required=True, help="a point on the frame (part mm)")
ap.add_argument("--box", type=float, nargs=6, required=True, help="the glasses' front region (part mm)")
ap.add_argument("--front", type=float, nargs=3, default=[0, -1, 0], help="rough direction the face looks")
ap.add_argument("--depth", type=float, default=2.6, help="total rim depth along the view, mm")
ap.add_argument("--clear", type=float, default=0.3, help="keep this far off whatever is behind the rim, mm")
ap.add_argument("--max-thick", type=float, default=3.0, help="only frame thinner than this along the view is a rim")
ap.add_argument("--px", type=float, default=0.05, help="ray spacing, mm")
ap.add_argument("--frame-axis", action="store_true", help="deepen along the frame's own normal instead of the level view "
                "(the 70th grandma's frame faces 14 deg down: material would rise above the upper rim seen level)")
ap.add_argument("--depth-level", type=float, default=0.0, help="other total depth for LEVEL rim stretches (unbroken run along the "
                "eye line >= --level-run): hidden at yaw 0 and +-35, so they may reach the face; upright sides keep --depth "
                "(three men 2026-12-17: 3.2 everywhere looked like goggles at 35 deg)")
ap.add_argument("--level-run", type=float, default=2.0, help="mm of unbroken rim along the eye line that counts as level")
ap.add_argument("--level-ends", type=float, default=3.0, help="keep --depth this near the frame's outer ends, mm")
a = ap.parse_args()

z = dict(np.load(a.part))
V, F, L = z["v"].astype(np.float64), z["f"].astype(np.int64), z["l"].astype(np.int64)
extra = {k: np.asarray(v) for k, v in z.items() if k not in ("v", "f", "l") and np.asarray(v).shape[:1] == (len(F),)}
c = V[F].mean(1)
nrm = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]])
ar = np.linalg.norm(nrm, axis=1) / 2
nrm /= 2 * ar[:, None] + 1e-12
b = np.asarray(a.box, float).reshape(3, 2)
inbox = ((c >= b[:, 0]) & (c <= b[:, 1])).all(1)

# the frame: the frame-colour patch (shared edges) that holds the face nearest the seed
seed = int(np.argmin(np.where(L == a.label, np.linalg.norm(c - a.seed, axis=1), np.inf)))
vis = FX._vis_of(V, F, L, a.label, np.array([seed]), a.front)
frame = vis["frame"]
print(f"frame patch: {int(frame.sum()):,} faces (seed face {seed} at {np.round(c[seed], 2).tolist()})")

fwd = np.asarray(a.front, float) / np.linalg.norm(a.front)
for _ in range(4):
    sel = inbox & frame & (nrm @ fwd > 0.9)
    if not sel.any():
        break
    fwd = (nrm[sel] * ar[sel, None]).sum(0)
    fwd /= np.linalg.norm(fwd)
d = -fwd
if not a.frame_axis:                    # default: straight back along the LEVEL front view, so nothing added can show there
    d = -np.asarray(a.front, float); d[2] = 0.0; d /= np.linalg.norm(d)
up = np.array([0, 0, 1.0]) - d[2] * d
up /= np.linalg.norm(up)
r = np.cross(d, up)
print(f"deepen along {np.round(d, 3).tolist()} (frame normal {np.round(-fwd, 3).tolist()})")

sc = vis["scene"]


def cast(org, dd):
    res = sc.run(org.astype(np.float32), np.repeat(np.asarray(dd, np.float32)[None], len(org), 0), output=1)
    return res["geomID"] >= 0, res["tfar"].astype(float), res["primID"].astype(np.int64)


P = c[inbox & frame]
cen = P.mean(0)
HW = float(np.abs((P - cen) @ r).max()) + 2.0
HH = float(np.abs((P - cen) @ up).max()) + 2.0
W, H = int(2 * HW / a.px), int(2 * HH / a.px)
gx, gy = np.meshgrid((np.arange(W) + 0.5) * a.px - HW, HH - (np.arange(H) + 0.5) * a.px)
org = cen[None] + gx.reshape(-1, 1) * r + gy.reshape(-1, 1) * up - d * 60
h1, t1, p1 = cast(org, d)
h2, t2, _ = cast(org + d * (t1 + 1e-3)[:, None], d)
h3, t3, _ = cast(org + d * (t1 + t2 + 2e-3)[:, None], d)
ex = np.where(h1 & h2, t2, np.inf)
gp = np.where(h1 & h2 & h3, t3, np.inf)
onf = h1 & frame[np.maximum(p1, 0)] & inbox[np.maximum(p1, 0)]
rim = (onf & (ex < a.max_thick)).reshape(H, W)
rim = ndimage.binary_erosion(rim, iterations=2)                       # stay 0.1 mm inside the front silhouette
DEP = np.full((H, W), a.depth)
if a.depth_level > 0:
    n_ = int(a.level_run / a.px); ang = max((-20, -15, -10, -5, 0, 5, 10, 15, 20), key=lambda q: ndimage.binary_opening(
        ndimage.rotate(rim.astype(np.uint8), q, order=0) > 0, np.ones((1, n_))).sum())      # the eye line of a tipped head
    lv = ndimage.binary_opening(ndimage.rotate(rim.astype(np.uint8), ang, order=0) > 0, np.ones((1, n_)))
    back = ndimage.rotate(lv.astype(np.uint8), -ang, order=0); o0, o1 = (back.shape[0] - H) // 2, (back.shape[1] - W) // 2
    lv = (back[o0:o0 + H, o1:o1 + W] > 0) & rim
    lv = ndimage.binary_opening(lv, np.ones((3, int(1.0 / a.px))))
    xs_ = np.nonzero(rim.any(0))[0]; lv[:, :xs_[0] + int(a.level_ends / a.px)] = lv[:, xs_[-1] - int(a.level_ends / a.px):] = False  # outer corners stay slim
    g_ = lambda q, s_: ndimage.gaussian_filter(np.where(rim, q, 0.0), s_) / np.maximum(ndimage.gaussian_filter(rim.astype(float), s_), 1e-6)
    w_ = g_(lv.astype(float), 0.5 / a.px)                                  # blend, no steps or slats at the ends
    DEP = a.depth + (a.depth_level - a.depth) * np.clip(2 * w_ - 0.5, 0, 1)
    print(f"level rim {lv.sum() * a.px ** 2:.1f} of {rim.sum() * a.px ** 2:.1f} mm2 (eye line {ang} deg) may go {a.depth_level} mm deep")
add = np.minimum(DEP - ex.reshape(H, W), gp.reshape(H, W) - a.clear)
if a.depth_level > 0:                                                      # an even back surface
    add = np.where(rim & np.isfinite(add), np.minimum(g_(np.where(np.isfinite(add), add, 0), 0.25 / a.px), gp.reshape(H, W) - a.clear), np.nan)              # how much deeper, keeping clear of what is behind
grow = rim & np.isfinite(add) & (add > 0.08)
print(f"rim seen from the front {rim.sum() * a.px ** 2:.1f} mm2; deepened over {grow.sum() * a.px ** 2:.1f} mm2, "
      f"median +{np.median(add[grow]) if grow.any() else 0:.2f} mm (depth {np.median(ex.reshape(H, W)[grow]) if grow.any() else 0:.2f} "
      f"-> {np.median((ex.reshape(H, W) + add)[grow]) if grow.any() else 0:.2f} mm)")
if not grow.any():
    sys.exit("nothing to deepen")

# voxel fill in the (r, up, d) frame: from 0.25 mm inside the rim's back to the new back
VX = FX.VX
ys, xs = np.nonzero(grow)
T1 = t1.reshape(H, W)[ys, xs]
EX = ex.reshape(H, W)[ys, xs]
AD = add[ys, xs]
s0 = T1 + EX - 0.25
s1 = T1 + EX + AD
pos0 = org.reshape(H, W, 3)[ys, xs]
loc = lambda p: np.c_[(p - cen) @ r, (p - cen) @ up, (p - cen) @ d]
A0 = loc(pos0 + d * s0[:, None]); A1 = loc(pos0 + d * s1[:, None])
lo = np.minimum(A0, A1).min(0) - 3 * VX
hi = np.maximum(A0, A1).max(0) + 3 * VX
shape = np.ceil((hi - lo) / VX).astype(int) + 1
fill = np.zeros(shape, bool)
nstep = np.ceil((s1 - s0) / VX).astype(int) + 1
for k in range(int(nstep.max())):
    tt = np.minimum(s0 + k * VX, s1)
    q = np.floor((loc(pos0 + d * tt[:, None]) - lo) / VX).astype(int)
    fill[q[:, 0], q[:, 1], q[:, 2]] = True
fill = ndimage.binary_closing(fill, iterations=1) | fill
origin = cen + lo[0] * r + lo[1] * up + lo[2] * d
Wv, ff = FX._mesh_fill(fill, origin, (r, up, d))
log = print
V2, F2, L2, ex2 = FX._union(V, F, L, extra, Wv, ff, a.label, log)
area =lambda V_, F_, m: float((np.linalg.norm(np.cross(V_[F_[m, 1]] - V_[F_[m, 0]], V_[F_[m, 2]] - V_[F_[m, 0]]), axis=1) / 2).sum())
print(f"frame-colour area {area(V, F, L == a.label):.1f} -> {area(V2, F2, L2 == a.label):.1f} mm2")
out = {"v": V2.astype(z["v"].dtype), "f": F2.astype(z["f"].dtype), "l": L2.astype(z["l"].dtype)}
out.update(ex2)
np.savez(a.out, **out)
print(f"wrote {a.out}: {len(F2):,} faces")
