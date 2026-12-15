"""k3_probe.py TRACE.pkl OUTPREFIX: per eye, clay (two light directions) and paint in the eye frame with a mm grid
(origin = the eye point; these are the coordinates of the k4 spec)."""
import sys, pickle
from pathlib import Path
import numpy as np, scipy.ndimage as ndi
from PIL import Image, ImageDraw
ROOT = Path(__file__).resolve().parents[4]; sys.path.insert(0, str(ROOT / "scripts"))
import eye_opening as EO
d = pickle.load(open(sys.argv[1], "rb")); Z = 2.0
DD = dict(zip(("l", "r"), EO.iris_discs(d["tr"]["l"], d["tr"]["r"])))
for k, t in d["tr"].items():
    ppm = t["ppm"]; ok = t["ok"]; hm = np.where(ok, t["hm"], np.nanmedian(t["hm"][ok])).astype(float)
    g = ndi.gaussian_filter(hm, 1.5); gy, gx = np.gradient(g); gx *= ppm; gy *= ppm
    lab = np.where(ok, np.asarray(d["L"])[t["fids"][np.maximum(t["ids"], 0)]], 0)
    pal = np.array([(230, 186, 168), (25, 25, 25), (250, 250, 250)] + [(150, 110, 90)] * 30, np.uint8)
    hu, hv = t["frame"]["hu"], t["frame"]["hv"]
    x0, x1 = int((hu - 4.2) * ppm), int((hu + 3.2) * ppm); y0, y1 = int((hv - 2.2) * ppm), int((hv + 1.3) * ppm)
    tiles = [np.stack([np.clip(140 + (gx - 0.2 * gy) * 160, 0, 255).astype(np.uint8)] * 3, -1), np.stack([np.clip(140 + (-gx - 0.2 * gy) * 160, 0, 255).astype(np.uint8)] * 3, -1), pal[lab]]
    out = []
    for a in tiles:
        im = Image.fromarray(a[y0:y1, x0:x1]).resize((int((x1 - x0) * Z), int((y1 - y0) * Z)), Image.LANCZOS); dr = ImageDraw.Draw(im)
        for xm in np.arange(-4, 3.01, 0.25):
            j = ((xm + hu) * ppm - x0) * Z; big = abs(xm * 2 - round(xm * 2)) < 1e-6
            dr.line([j, 0, j, im.height], fill=(255, 0, 0, ) if big else (255, 150, 150), width=1)
            if big: dr.text((j + 2, 2), "%.1f" % xm, fill=(255, 0, 0))
        for ym in np.arange(-1.25, 2.01, 0.25):
            i = ((hv - ym) * ppm - y0) * Z; big = abs(ym * 2 - round(ym * 2)) < 1e-6
            dr.line([0, i, im.width, i], fill=(0, 120, 255) if big else (150, 200, 255), width=1)
            if big: dr.text((2, i + 2), "%.1f" % ym, fill=(0, 120, 255))
        dc = DD[k]; cj = ((dc["cx"] + hu) * ppm - x0) * Z; ci = ((hv - dc["cy"]) * ppm - y0) * Z; r = dc["r"] * ppm * Z
        dr.ellipse([cj - r, ci - r, cj + r, ci + r], outline=(0, 200, 0), width=2)
        out.append(np.asarray(im))
    Image.fromarray(np.concatenate(out, 0)).save(f"{sys.argv[2]}_{k}.png"); print(k, DD[k]["cx"], DD[k]["cy"], DD[k]["r"])
