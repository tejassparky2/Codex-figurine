"""Side-view masks of the temple arms (looking at each arm from outside the head)."""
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
    res = sc.run(org.astype(np.float32), np.repeat(d[None], len(org), 0).astype(np.float32), output=1)
    return res["geomID"] >= 0, res["tfar"].astype(float), res["primID"].astype(np.int64)
for name in ("dad", "mom"):
    m = np.load(H / f"maps_{name}.npz")
    r, u, d, cen = m["r"], m["u"], m["d"], m["cen"]
    M = m["M"]; Hh, W = M.shape
    # frame extent in the front view
    ys, xs = np.nonzero(M)
    lab, nl = ndimage.label(M); sz = ndimage.sum(M, lab, range(1, nl + 1)); main = lab == 1 + np.argmax(sz)
    ys, xs = np.nonzero(main)
    X = (xs + 0.5) * PX - float(m["hw"]); Y = float(m["hh"]) - (ys + 0.5) * PX
    front_t = np.nanmedian(m["front"][main])
    print(f"{name}: frame x {X.min():.1f}..{X.max():.1f} ({X.max() - X.min():.1f} mm wide), y {Y.min():.1f}..{Y.max():.1f} ({Y.max() - Y.min():.1f} tall); front depth spread p2-p98 "
          f"{np.nanpercentile(m['front'][main], 2):.2f}..{np.nanpercentile(m['front'][main], 98):.2f}")
    p0 = cen - d * 60 + d * front_t          # point on the frame front plane at the centre
    res = {}
    for side, sgn in (("minus_r", -1), ("plus_r", +1)):
        look = -sgn * r                      # camera outside on the sgn side, looking inward
        x_edge = X.max() if sgn > 0 else X.min()
        # side image axes: horizontal = depth t behind the front plane (0..36), vertical = u (y -10..+10 around frame centre)
        T = np.arange(-2, 36, PX) + PX / 2; Yv = np.arange(10, -10, -PX) - PX / 2
        gt, gy = np.meshgrid(T, Yv)
        org = p0[None] + gt.reshape(-1, 1) * d + gy.reshape(-1, 1) * u + r * (sgn * (abs(x_edge) + 25))
        h1, t1, p1 = cast(org, look)
        blk = h1 & (L[np.maximum(p1, 0)] == 1)
        h2, t2, _ = cast(org + look * (t1 + 1e-3)[:, None], look)
        h3, t3, p3 = cast(org + look * (t1 + t2 + 2e-3)[:, None], look)
        ex = np.where(h1 & h2, t2, np.inf); gp = np.where(h1 & h2 & h3, t3, np.inf)
        S = (blk & (ex < 3.0) & (gp > 0.15)).reshape(gt.shape)
        lab, nl = ndimage.label(S); sz = ndimage.sum(S, lab, range(1, nl + 1))
        # temple = the big component; report its t-extent and thickness
        k = 1 + np.argmax(sz); TM = lab == k
        yy, tt = np.nonzero(TM)
        lat = (25 + abs(x_edge)) - t1.reshape(gt.shape)       # lateral position from frame centre (|x|) of the outer face
        print(f"  {side}: comps {nl}, biggest {sz.max() * PX * PX:.1f} mm2; temple t {T[tt.min()]:.1f}..{T[tt.max()]:.1f} mm behind front; "
              f"y {Yv[yy.max()]:.1f}..{Yv[yy.min()]:.1f}; lateral |x| of outer face {np.median(lat[TM]):.1f} (range {lat[TM].min():.1f}..{lat[TM].max():.1f}); "
              f"thickness (exit) median {np.median(ex.reshape(gt.shape)[TM]):.2f}; gap to head median {np.median(gp.reshape(gt.shape)[TM][np.isfinite(gp.reshape(gt.shape)[TM])]):.2f}")
        img = np.full(gt.shape + (3,), 235, np.uint8)
        img[h1.reshape(gt.shape)] = 180
        img[blk.reshape(gt.shape)] = 60
        img[S] = (255, 140, 0); img[TM] = (255, 0, 0)
        Image.fromarray(img).save(H / f"side_{name}_{side}.png")
        np.savez(H / f"side_{name}_{side}.npz", S=S, TM=TM, t1=t1.reshape(gt.shape), ex=ex.reshape(gt.shape), gp=gp.reshape(gt.shape),
                 h1=h1.reshape(gt.shape), blk=blk.reshape(gt.shape), T=T, Yv=Yv, p0=p0, sgn=sgn, x_edge=x_edge,
                 headl=(L[np.maximum(p3, 0)]).reshape(gt.shape))
