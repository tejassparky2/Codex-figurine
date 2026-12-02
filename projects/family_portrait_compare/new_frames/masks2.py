"""Clean front mask + both temple side masks per pair, in the glasses' own frame (x=r right, y=u up, t=d depth)."""
import sys, json
from pathlib import Path
import numpy as np
from scipy import ndimage
from PIL import Image
H = Path(__file__).resolve().parent; ROOT = H.parents[2]
sys.path.insert(0, str(ROOT / "scripts")); sys.path.insert(0, str(H))
import raycam
z = np.load(H / "src.npz"); V, F, L = z["v"].astype(float), z["f"].astype(np.int64), z["l"].astype(np.int64)
sc = raycam.scene_of(V, F)
PX = 0.05
def cast(org, d):
    res = sc.run(org.astype(np.float32), np.repeat(np.asarray(d, np.float32)[None], len(org), 0), output=1)
    return res["geomID"] >= 0, res["tfar"].astype(float), res["primID"].astype(np.int64)
def three(org, d):
    h1, t1, p1 = cast(org, d)
    h2, t2, p2 = cast(org + d * (t1 + 1e-3)[:, None], d)
    h3, t3, p3 = cast(org + d * (t1 + t2 + 2e-3)[:, None], d)
    return h1, t1, p1, h1 & h2, np.where(h1 & h2, t2, np.inf), h1 & h2 & h3, np.where(h1 & h2 & h3, t3, np.inf), p3
for name in ("dad", "mom"):
    m = np.load(H / f"maps_{name}.npz")
    r, u, d, cen = m["r"], m["u"], m["d"], m["cen"]
    M0 = m["M"]; front = m["front"]
    lab, nl = ndimage.label(M0); sz = ndimage.sum(M0, lab, range(1, nl + 1))
    big = lab == 1 + np.argmax(sz)
    fmed = np.nanmedian(front[big])
    M = M0 & (np.abs(front - fmed) < 4.0)
    lab, nl = ndimage.label(M); sz = ndimage.sum(M, lab, range(1, nl + 1))
    M = lab == 1 + np.argmax(sz)
    # fill small holes (hinge ends seen end-on) but not the lens openings
    holes = ndimage.binary_fill_holes(M) & ~M
    hl, nh = ndimage.label(holes); hs = ndimage.sum(holes, hl, range(1, nh + 1)) * PX * PX
    M = M | np.isin(hl, 1 + np.flatnonzero(hs < 6.0))
    Hh, W = M.shape
    ys, xs = np.nonzero(M)
    X = (xs + 0.5) * PX - float(m["hw"]); Y = float(m["hh"]) - (ys + 0.5) * PX
    # local origin: frame front plane at the median front depth
    p0 = cen - d * 60 + d * fmed
    tf = front - fmed; tb = m["back"] - fmed; ts = m["skin"] - fmed
    print(f"{name}: frame x {X.min():.2f}..{X.max():.2f} ({X.max() - X.min():.1f} wide)  y {Y.min():.2f}..{Y.max():.2f} ({Y.max() - Y.min():.1f} tall); "
          f"area {M.sum() * PX * PX:.1f} mm2; front t p1..p99 {np.nanpercentile(tf[M], 1):.2f}..{np.nanpercentile(tf[M], 99):.2f}")
    out = dict(M=M, tf=tf, tb=tb, ts=ts, p0=p0, r=r, u=u, d=d, px=PX, hw=float(m["hw"]), hh=float(m["hh"]))
    for side, sgn in (("L", -1), ("R", +1)):
        x_edge = X.max() if sgn > 0 else X.min()
        look = -sgn * r
        T = np.arange(-1, 32, PX) + PX / 2; Yv = np.arange(Y.max() + 3, Y.min() - 3, -PX) - PX / 2
        gt, gy = np.meshgrid(T, Yv)
        start = abs(x_edge) + 3.0
        org = p0[None] + gt.reshape(-1, 1) * d + gy.reshape(-1, 1) * u + r * (sgn * start)
        # is the ray origin outside every body?  (odd hits along +look to far away = inside)
        h1, t1, p1, h2, ex, h3, gp, p3 = three(org, look)
        blk = h1 & (L[np.maximum(p1, 0)] == 1)
        S = (blk & (ex < 3.0) & (gp > 0.15)).reshape(gt.shape)
        xo = (start - t1).reshape(gt.shape)                  # |x| of the outer face of what was hit
        S &= np.abs(xo - abs(x_edge)) < 4.0
        lab, nl = ndimage.label(S); sz = ndimage.sum(S, lab, range(1, nl + 1)) * PX * PX
        TM = np.isin(lab, 1 + np.flatnonzero(sz > 3.0))
        yy, tt = np.nonzero(TM)
        exm = ex.reshape(gt.shape); gpm = gp.reshape(gt.shape)
        print(f"  temple {side}: {TM.sum() * PX * PX:.1f} mm2, t {T[tt.min()]:.1f}..{T[tt.max()]:.1f}, y {Yv[yy.max()]:.1f}..{Yv[yy.min()]:.1f}, "
              f"outer |x| {np.median(xo[TM]):.2f} [{xo[TM].min():.2f},{xo[TM].max():.2f}], thick med {np.median(exm[TM]):.2f}, "
              f"gap to head med {np.median(gpm[TM][np.isfinite(gpm[TM])]):.2f}")
        img = np.full(gt.shape + (3,), 235, np.uint8); img[h1.reshape(gt.shape)] = 170; img[blk.reshape(gt.shape)] = 60; img[TM] = (255, 0, 0)
        Image.fromarray(img).save(H / f"temple_{name}_{side}.png")
        out.update({f"{side}_TM": TM, f"{side}_xo": xo, f"{side}_ex": exm, f"{side}_gp": gpm, f"{side}_T": T, f"{side}_Y": Yv, f"{side}_xedge": x_edge})
    np.savez(H / f"masks2_{name}.npz", **out)
    img = np.full(M.shape + (3,), 235, np.uint8); img[M] = 0
    Image.fromarray(img).save(H / f"front2_{name}.png")
