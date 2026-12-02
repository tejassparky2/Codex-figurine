"""Measure each pair of glasses on the printed v11 model: facing direction, rim width/depth, gap to the face."""
import sys, json
from pathlib import Path
import numpy as np
from scipy import ndimage
H = Path(__file__).resolve().parent; ROOT = H.parents[2]
sys.path.insert(0, str(ROOT / "scripts")); sys.path.insert(0, str(H))
import raycam
z = np.load(H / "src.npz"); V, F, L = z["v"].astype(float), z["f"].astype(np.int64), z["l"].astype(np.int64)
thick = np.load(ROOT / "projects/family_portrait_compare/strength_v11/thickness.npy")
c = V[F].mean(1)
n = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); a = np.linalg.norm(n, axis=1) / 2; n /= (2 * a[:, None] + 1e-12)
sc = raycam.scene_of(V, F)
BOX = {"dad": (-60, -4, -20, 22, 34, 57), "mom": (-6, 36, -20, 32, 28, 47)}
out = {}
for name, (x0, x1, y0, y1, z0, z1) in BOX.items():
    inb = (c[:, 0] > x0) & (c[:, 0] < x1) & (c[:, 1] > y0) & (c[:, 1] < y1) & (c[:, 2] > z0) & (c[:, 2] < z1)
    G = inb & (L == 1) & (thick < 1.8)
    # forward direction: area-weighted mean normal of G faces that face roughly -y (rim fronts)
    fr = G & (n[:, 1] < -0.6)
    fwd = (n[fr] * a[fr, None]).sum(0); fwd /= np.linalg.norm(fwd)
    # refine: faces within 25 deg of fwd
    for _ in range(3):
        fr = G & (n @ fwd > 0.9); fwd = (n[fr] * a[fr, None]).sum(0); fwd /= np.linalg.norm(fwd)
    d = -fwd                                    # camera looks along d (front -> back)
    yaw = np.degrees(np.arctan2(fwd[0], -fwd[1])); pitch = np.degrees(np.arcsin(fwd[2]))
    cen = (c[fr] * a[fr, None]).sum(0) / a[fr].sum()
    print(f"{name}: forward {fwd.round(3)} yaw {yaw:.1f} pitch {pitch:.1f}  rim-front area {a[fr].sum():.1f} mm2  centre {cen.round(2)}")
    # front view along d, in the glasses frame
    img, prim, depth = raycam.render(V, F, L, ["#E6BAA8", "#0E0E10", "#F1ECE1", "#17254F"], d, cen, 30, 14, 0.05, sc, highlight=G)
    from PIL import Image; Image.fromarray(img).save(H / f"front_{name}.png")
    hitG = (prim >= 0) & G[np.maximum(prim, 0)]
    # second pass: from each frame-first-hit pixel continue the ray: exit of the frame and the next surface (skin)
    dd, r, u = raycam.basis(d)
    Hh, W = prim.shape
    ys, xs = np.nonzero(hitG)
    px = 0.05
    org0 = cen[None] + ((xs + 0.5) * px - 30)[:, None] * r + (14 - (ys + 0.5) * px)[:, None] * u - dd * 300
    t1 = depth[ys, xs]
    def cast(org):
        res = sc.run(org.astype(np.float32), np.repeat(dd[None], len(org), 0).astype(np.float32), output=1)
        return res["geomID"] >= 0, res["tfar"].astype(float), res["primID"].astype(np.int64)
    h2, t2, p2 = cast(org0 + dd * (t1 + 1e-3)[:, None])           # exit of frame
    h3, t3, p3 = cast(org0 + dd * (t1 + t2 + 2e-3)[:, None])      # next surface behind
    depth_f = np.where(h2, t2, np.inf)
    gap = np.where(h3, t3, np.inf)
    standoff = depth_f < 3.0
    print(f"  frame pixels {len(xs)} ({len(xs) * px * px:.1f} mm2 projected); frame depth along view: median {np.median(depth_f[standoff]):.2f} "
          f"p10 {np.percentile(depth_f[standoff], 10):.2f} p90 {np.percentile(depth_f[standoff], 90):.2f}; fused/deep pixels {(~standoff).sum()}")
    g = gap[standoff & h3]
    print(f"  gap frame-back -> next surface: median {np.median(g):.2f}  p10 {np.percentile(g, 10):.2f}  p90 {np.percentile(g, 90):.2f} max {g.max():.1f}; no surface behind {(standoff & ~h3).sum()}")
    nb = L[p3[standoff & h3]]
    print(f"  surface behind labels: {np.bincount(nb, minlength=4)}")
    # rim width: distance transform of the frame mask, ridge values x2
    mask = hitG
    dt = ndimage.distance_transform_edt(mask) * px
    ridge = (dt >= ndimage.maximum_filter(dt, 5) - 1e-9) & mask & (dt > 0.1)
    print(f"  face-on rim width (2x ridge dt): median {2 * np.median(dt[ridge]):.2f}  p10 {2 * np.percentile(dt[ridge], 10):.2f}  p90 {2 * np.percentile(dt[ridge], 90):.2f}")
    gm = np.full(mask.shape, np.nan); gm[ys[standoff & h3], xs[standoff & h3]] = gap[standoff & h3]
    np.save(H / f"gapmap_{name}.npy", gm)
    out[name] = {"fwd": fwd.tolist(), "centre": cen.tolist(), "yaw": yaw, "pitch": pitch}
json.dump(out, open(H / "frames_axes.json", "w"), indent=1)
