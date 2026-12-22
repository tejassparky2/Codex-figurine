import sys, json
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "color_r1"))
import numpy as np, job
sys.path.insert(0, str(job.H / "tools"))
import hmap
from scipy import ndimage as ndi
from PIL import Image
z = np.load(Path(__file__).resolve().parent / "c1_brows.npz")
V = z["v"].astype(float); F = z["f"].astype(np.int64); K = z["kind"]
h = job.head(); o, eu, ev, en = h["origin"], h["right"], h["up"], h["normal"]
SC = job.s0()["scale"]; mi = json.load(open(job.JOBD / "intake/measure.json"))["heads"]["person1"]
mL = np.array(mi["mouth"]["left_uv"]) * SC; mR = np.array(mi["mouth"]["right_uv"]) * SC; mc = (mL + mR) / 2
PPM = 50
g = hmap.grid(V, F, np.ones(len(F), bool), o, eu, ev, en, ab=(mc[0], mc[1] + 1.5), half=8.0, ppm=PPM)
ok = g["fid"] >= 0; H = np.where(ok, g["h"], np.nanmin(g["h"][ok]))
for s_ in (0.03, 0.05):
    lap = ndi.gaussian_laplace(H, s_ * PPM) * PPM ** 2
    for sE in (0.2, 0.35):
        E = ndi.gaussian_filter(np.abs(lap), sE * PPM)
        pad = ok & (K[np.maximum(g["fid"], 0)] == 3)
        ring = ok & ndi.binary_dilation(pad, iterations=int(1.5 * PPM)) & ~ndi.binary_dilation(pad, iterations=int(0.5 * PPM))
        print(s_, sE, "pad p10/50", np.percentile(E[pad], [10, 50]).round(2), "ring p50/90", np.percentile(E[ring], [50, 90]).round(2))
        if s_ == 0.03 and sE == 0.2:
            im = np.clip(E / np.percentile(E[pad], 90) * 255, 0, 255).astype(np.uint8)
            Image.fromarray(im[::2, ::2]).save(Path(__file__).resolve().parent / "m_energy.png")
