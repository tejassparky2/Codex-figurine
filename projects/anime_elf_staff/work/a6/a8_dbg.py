import sys, json, numpy as np
from pathlib import Path
from scipy import ndimage as ndi
from PIL import Image
ROOT = Path("C:/Users/tejas/Documents/figurines")
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / "scripts")); sys.path.insert(0, str(ROOT / "projects/seated_sweatshirt_mala/color_r1/tools"))
import hmap
z = np.load("figure_a8.npz"); V = z["v"].astype(float); F = z["f"].astype(np.int64); lb = z["l"].astype(int)
J = json.load(open("a3_color.json"))["face_frame"]; o, eu, ev, en = (np.array(J[k], float) for k in ("o", "right", "up", "normal"))
EJ = json.load(open("a3b_eyes.json"))["eyes"]; tiles = []
for nm, e in EJ.items():
    out = -1.0 if nm == "eye_L" else 1.0; ic = np.array(e["iris_c_ab"]); ctr = (ic[0] + out * 0.8, ic[1] + 0.5); half = 8.0; PPM = 60
    rl = V[F].mean(1) - o; A_, B_, H_ = rl @ eu, rl @ ev, rl @ en
    keep = (np.abs(A_ - ctr[0]) < half + 1.5) & (np.abs(B_ - ctr[1]) < half + 1.5) & (H_ > -8)
    g = hmap.grid(V, F, keep, o, eu, ev, en, ab=ctr, half=half, ppm=PPM); fid = g["fid"]; hit = fid >= 0; W = g["W"]
    hf = np.where(hit, g["h"], np.nanmin(np.where(hit, g["h"], np.nan))); LB = np.where(hit, lb[np.clip(fid, 0, None)], -1)
    for R in (0.7, 1.4):
        s = 2; rs = max(int(R * PPM / s), 1); yy, xx = np.mgrid[-rs:rs + 1, -rs:rs + 1]
        base = ndi.zoom(ndi.grey_opening(hf[::s, ::s], footprint=xx ** 2 + yy ** 2 <= rs * rs), s, order=1)[:W, :W]
        th = hf - base
        img = np.zeros((W, W, 3), np.uint8)
        img[...] = (np.clip(th / 0.3, 0, 1) * 255).astype(np.uint8)[..., None]
        img[LB == 1] = (img[LB == 1] * 0.3 + np.array([255, 0, 0]) * 0.7).astype(np.uint8)
        img[LB == 2] = (img[LB == 2] * 0.5 + np.array([0, 0, 255]) * 0.5).astype(np.uint8)
        c = (th > 0.05) & (LB == 0); img[c] = (img[c] * 0.5 + np.array([0, 255, 0]) * 0.5).astype(np.uint8)
        tiles.append(Image.fromarray(img))
im = Image.new("RGB", (W * 4, W)); [im.paste(t, (W * i, 0)) for i, t in enumerate(tiles)]; im.save("a6/a8_dbg_relief.png"); print("ok")
