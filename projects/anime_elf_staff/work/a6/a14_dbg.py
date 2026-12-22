import sys, json, numpy as np
from pathlib import Path
ROOT = Path("../../..").resolve(); sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / "scripts")); sys.path.insert(0, str(ROOT / "projects/seated_sweatshirt_mala/color_r1/tools"))
import hmap
from scipy import ndimage as ndi
from PIL import Image
z = np.load("figure_a13.npz"); V = z["v"].astype(float); F = z["f"].astype(np.int64); lb = z["l"]
J = json.load(open("a3_color.json"))["face_frame"]; o, eu, ev, en = (np.array(J[k], float) for k in ("o", "right", "up", "normal"))
e = json.load(open("a3b_eyes.json"))["eyes"]["eye_R"]; ic = np.array(e["iris_c_ab"]); S = json.load(open("a9_spheres.json"))["eye_R"]
PPM = 60; ctr = (ic[0] - 1.5, ic[1] - 2.0); half = 4.0
rl = V[F].mean(1) - o; keep = (np.abs(rl @ eu - ctr[0]) < half + 1.5) & (np.abs(rl @ ev - ctr[1]) < half + 1.5) & (rl @ en > -8)
g = hmap.grid(V, F, keep, o, eu, ev, en, ab=ctr, half=half, ppm=PPM); hit = g["fid"] >= 0
hf = np.where(hit, g["h"], np.nanmin(np.where(hit, g["h"], np.nan))); LB = np.where(hit, lb[np.clip(g["fid"], 0, None)], -1)
res = np.linalg.norm(np.nan_to_num(g["P"]) - np.array(S["c"]), axis=2) - S["r"]
hs = ndi.gaussian_filter(hf, 0.06 * PPM); lap = ndi.laplace(hs) * PPM ** 2
def img(x, lo, hi):
    a = np.clip((x - lo) / (hi - lo), 0, 1); rgb = np.stack([a, a, a], -1)
    rgb[LB == 1] = rgb[LB == 1] * .5 + np.array([0, 0, .5]); rgb[LB == 2] = rgb[LB == 2] * .5 + np.array([.5, .5, 0]); return Image.fromarray((rgb * 255).astype(np.uint8)).resize((480, 480))
ims = [img(res, -0.2, 1.2), img(lap, -8, 8), img(hs, np.percentile(hs, 2), np.percentile(hs, 98))]
W = Image.new("RGB", (1440, 480)); [W.paste(im, (480 * k, 0)) for k, im in enumerate(ims)]; W.save("a6/a14_dbg_R.png")
print("res at skin pct", np.percentile(res[hit & (LB == 0)], [5, 25, 50]))
