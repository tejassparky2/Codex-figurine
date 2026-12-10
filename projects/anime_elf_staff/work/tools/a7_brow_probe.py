"""A7 brows probe: face-frame hmaps (60 px/mm) around both brows of figure_a7.npz + relief (h - grey_opening R mm) debug."""
import sys, json, os
from pathlib import Path
import numpy as np
from scipy import ndimage as ndi
ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / "scripts")); sys.path.insert(0, str(ROOT / "projects/seated_sweatshirt_mala/color_r1/tools"))
import hmap
from PIL import Image
E = lambda k, d: float(os.environ.get(k, d))
z = np.load(os.environ.get("IN", "figure_a7.npz")); V = z["v"].astype(float); F = z["f"].astype(np.int64); L = z["l"].astype(np.int64)
J = json.load(open("a3_color.json"))["face_frame"]; o, eu, ev, en = (np.array(J[k], float) for k in ("o", "right", "up", "normal"))
c = V[F].mean(1); rel = c - o; A_, B_, H_ = rel @ eu, rel @ ev, rel @ en
PPM = 60; R = E("R", "1.5")
for nm, ctr, half in (("brow_L", (-4.5, 7.3), 4.5), ("brow_R", (6.5, 7.0), 5.0)):
    keep = (np.abs(A_ - ctr[0]) < half + 1) & (np.abs(B_ - ctr[1]) < half + 1) & (H_ > -8)
    G = hmap.grid(V, F, keep, o, eu, ev, en, ab=ctr, half=half, ppm=PPM)
    fid = G["fid"]; hit = fid >= 0; W = G["W"]
    hf = np.where(hit, G["h"], np.nanmin(np.where(hit, G["h"], np.nan)))
    s = 3; rs = max(int(R * PPM / s), 1); yy, xx = np.mgrid[-rs:rs + 1, -rs:rs + 1]
    op = ndi.zoom(ndi.grey_opening(hf[::s, ::s], footprint=xx ** 2 + yy ** 2 <= rs * rs), s, order=1)[:W, :W]
    th = hf - op; LB = np.where(hit, L[np.clip(fid, 0, None)], -1)
    np.savez(f"a6/{nm}_hm.npz", fid=fid, P=G["P"], h=G["h"], th=th, ctr=np.array(ctr), half=half, ppm=PPM)
    gy, gx = np.gradient(hf * PPM); sh = np.clip(0.62 + (gx - gy) * 0.35, 0, 1)
    img = np.stack([sh * 255] * 3, -1).astype(np.uint8)
    wh = LB == 2; img[wh] = (img[wh] * 0.6 + np.array([0, 0, 100])).astype(np.uint8)
    for t, col in ((0.05, (255, 0, 0)), (0.15, (0, 200, 0))):
        m = th > t; img[m ^ ndi.binary_erosion(m)] = col
    Image.fromarray(img).save(f"a6/{nm}_dbg.png"); print(nm, W, np.percentile(th[hit], [50, 90, 99]).round(3))
