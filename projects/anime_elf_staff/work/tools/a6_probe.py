"""A6 probe: per-eye face-frame hmap (80 px/mm) of figure_a5.npz, cached to a6/hm_<eye>.npz, + debug images of the
relief (top-hat of h), labels and eyeball (sphere fit to the sclera).  usage (cwd work/): a6_probe.py"""
import sys, json, time, os
from pathlib import Path
import numpy as np
from scipy import ndimage as ndi
ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "projects/seated_sweatshirt_mala/color_r1/tools"))
import hmap  # noqa
from PIL import Image
t0 = time.time(); PPM = int(os.environ.get("PPM", "80")); HALF = 6.5
z = np.load(os.environ.get("IN", "figure_a5.npz"))
V = z["v"].astype(np.float64); F = z["f"].astype(np.int64); L = z["l"].astype(np.int64)
J = json.load(open("a3_color.json"))["face_frame"]; o, eu, ev, en = (np.array(J[k], float) for k in ("o", "right", "up", "normal"))
EJ = json.load(open("a3b_eyes.json"))["eyes"]
c = V[F].mean(1); rel = c - o; A_, B_, H_ = rel @ eu, rel @ ev, rel @ en
for nm, e in EJ.items():
    ic = np.array(e["iris_c_ab"]); out = -1.0 if nm == "eye_L" else 1.0
    ctr = (ic[0] + out * 1.0, ic[1] + 0.3)
    keep = (np.abs(A_ - ctr[0]) < HALF + 1) & (np.abs(B_ - ctr[1]) < HALF + 1) & (H_ > -8)
    G = hmap.grid(V, F, keep, o, eu, ev, en, ab=ctr, half=HALF, ppm=PPM)
    fid = G["fid"]; hit = fid >= 0
    np.savez(f"a6/hm{os.environ.get('TAG', '')}_{nm}.npz", fid=fid, P=G["P"], a=G["a"], b=G["b"], h=G["h"], ctr=np.array(ctr), ppm=PPM, half=HALF)
    print(nm, "W", G["W"], "hit", hit.mean().round(3), f"{time.time()-t0:.0f}s", flush=True)
