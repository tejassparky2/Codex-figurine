"""r1g g3: black faces that project into the front-visible skin patch of the lips + the upper-lip strip under the
moustache (mouth columns, inside the corners by IN mm) are hidden from the front (lip-edge ridge under the moustache
overhang, kept r1e black by the cut) -> skin,
so no ragged skin/black flecks under the moustache; the moustache ends on its own bottom edge.
python g3_strip.py IN.npz D.npy OUT.npz   (D = g1 design mask, same grid: centre (0,-9), half 17, 40 px/mm)"""
import sys, os, json
sys.path.insert(0, __file__.replace("\\", "/").rsplit("/", 2)[0] + "/color_r1c")
import numpy as np, r
from scipy import ndimage as ndi
PPM, IN = 40, float(os.environ.get("IN", 0.4))
src, dp, dst = sys.argv[1], sys.argv[2], sys.argv[3]
z, V, F, L = r.load(src); D = np.load(dp); C = V[F].mean(1); a, b, hh = r.abh(C)
keep = (np.abs(a) < 22) & (b > -30) & (b < 8) & (hh > -12)
g = r.hmap.grid(V, F, keep, r.O, r.EU, r.EV, r.EN, ab=(0.0, -9.0), half=17.0, ppm=PPM)
fid = g["fid"]; ok = fid >= 0; Wp = g["W"]; Lim = np.where(ok, L[np.maximum(fid, 0)], -1)
Acol = np.nanmean(np.where(np.isfinite(g["a"]), g["a"], np.nan), 0); Brow = np.nanmean(np.where(np.isfinite(g["b"]), g["b"], np.nan), 1)
mc = 0.5 * (np.array(r.MI["mouth"]["left_uv"]) + np.array(r.MI["mouth"]["right_uv"])) * r.SC
j0 = int(np.nanargmin(np.abs(Acol - mc[0]))); i0 = int(np.nanargmin(np.abs(Brow - (mc[1] - 1.0))))
lb, _ = ndi.label(Lim == r.SKIN); patch = lb == lb[i0, j0]
cols = np.flatnonzero(patch.any(0)); ca, cb = cols.min() + int(IN * PPM), cols.max() - int(IN * PPM)
strip = patch.copy(); strip[:, :ca] = False; strip[:, cb + 1:] = False   # the skin lips + the upper-lip strip (one skin patch from the front)
vis = r.vis_faces(V, F, g, ZT=0.35, ndot=-0.2)
x, y = r.hmap.to_px(g, C); xi = np.clip(np.round(x).astype(int), 0, Wp - 1); yi = np.clip(np.round(y).astype(int), 0, Wp - 1)
inb = (x >= 0) & (y >= 0) & (x < Wp) & (y < Wp)
sel = inb & strip[yi, xi] & (L == r.BLACK) & (hh > -8)
A = r.job.areas(V, F); L2 = L.copy(); L2[sel] = r.SKIN; z["l"] = L2.astype(np.uint8)
np.savez(dst, **z)
print(json.dumps({"strip_mm2_2d": round(float(strip.sum()) / PPM ** 2, 2), "black_to_skin_faces": int(sel.sum()), "mm2": round(float(A[sel].sum()), 3),
                  "of_which_hidden": int((sel & ~vis).sum())}))
