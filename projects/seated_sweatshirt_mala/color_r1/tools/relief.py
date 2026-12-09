"""Face-frame relief (internal + used by s4): height map h(a, b) of the front-most surface in a window, base = grey
opening with a ball-shaped footprint (radius RAD mm, ball radius BALL mm), relief = h - base.
  relief(V, F, ab, half, ppm, rad, ball, keep) -> dict(g, h, base, rel)
  python tools/relief.py mesh.npz out.png a b half ppm rad ball"""
import sys
sys.path.insert(0, __file__.replace("\\", "/").rsplit("/", 2)[0])
import numpy as np, job, hmap
from scipy import ndimage as ndi
COARSE = 15


def relief(V, F, ab, half, ppm, rad=1.5, ball=8.0, keep=None, h=None):
    h = h or job.head()
    keep = np.ones(len(F), bool) if keep is None else keep
    g = hmap.grid(V, F, keep, h["origin"], h["right"], h["up"], h["normal"], ab=ab, half=half, ppm=ppm)
    H = np.where(g["fid"] >= 0, g["h"], np.nan)
    Hf = np.where(np.isfinite(H), H, np.nanmin(H) - 5)
    # the opening runs on a coarse copy (COARSE px/mm; a 151 px ball footprint at 50 px/mm took minutes), then the
    # base is interpolated back to the fine grid
    f = max(1, int(round(ppm / COARSE))); pc = ppm / f
    Hc = Hf[::f, ::f]
    r = int(round(rad * pc)); yy, xx = np.mgrid[-r:r + 1, -r:r + 1] / pc
    inside = xx ** 2 + yy ** 2 <= rad ** 2
    st = np.where(inside, np.sqrt(np.maximum(ball ** 2 - xx ** 2 - yy ** 2, 0)) - ball, 0.0)
    bc = ndi.grey_opening(Hc, footprint=inside, structure=st)
    base = ndi.zoom(bc, (H.shape[0] / bc.shape[0], H.shape[1] / bc.shape[1]), order=1)[:H.shape[0], :H.shape[1]]
    return {"g": g, "h": H, "base": base, "rel": H - base}


if __name__ == "__main__":
    from PIL import Image
    a = sys.argv[1:]
    z = np.load(a[0]); V = z["v"].astype(float); F = z["f"].astype(np.int64)
    ab = (float(a[2]), float(a[3])); half, ppm, rad, ball = float(a[4]), int(a[5]), float(a[6]), float(a[7])
    r = relief(V, F, ab, half, ppm, rad, ball)
    rel = np.nan_to_num(r["rel"], nan=0)
    im = (np.clip(rel / 0.8, 0, 1) * 255).astype(np.uint8)
    g = r["g"]; fid = g["fid"]; ok = fid >= 0
    t = np.full(fid.shape + (3,), 245, np.uint8); t[ok] = z["rgb"][fid[ok]]
    out = np.concatenate([np.stack([im] * 3, -1), t], 1)
    Image.fromarray(out).save(a[1])
    print("relief p50/p95/p99", np.nanpercentile(r["rel"], [50, 95, 99]))
