import sys, pickle
from pathlib import Path
import numpy as np, scipy.ndimage as ndi
from PIL import Image, ImageDraw
ROOT = Path(__file__).resolve().parents[4]; sys.path.insert(0, str(ROOT / "scripts"))
import eye_opening as EO
d = pickle.load(open(sys.argv[1], "rb")); tiles = []
DD = dict(zip(("l", "r"), EO.iris_discs(d["tr"]["l"], d["tr"]["r"])))
for k, t in d["tr"].items():
    if t is None: print(k, None); continue
    dc = DD[k]; print("  both", {z: (v["score"], round(v["cx"], 2), round(v["cy"], 2), round(v["r"], 2), v["support"], v["arc"]) for z, v in dc["both"].items()}); c = EO.check_iris(t, d["L"], disc=dc)
    print(k, {a: b for a, b in dc.items() if not a.startswith("_") and a != "both"}); print("   ", c)
    img = EO.debug_image(t, d["L"]); W = img.shape[1] // 2
    E = np.stack([dc["_E"] * 255] * 3, -1).astype(np.uint8)
    im = Image.fromarray(np.concatenate([img, E], 1)); dr = ImageDraw.Draw(im)
    cj, ci = dc["cpx"]; r = dc["rpx"]
    for off in (0, W, 2 * W): dr.ellipse([off + cj - r, ci - r, off + cj + r, ci + r], outline=(255, 0, 0), width=2)
    p = EO.painted_iris(t, d["L"])
    if p: dr.ellipse([W + p["cpx"][0] - p["rpx"], p["cpx"][1] - p["rpx"], W + p["cpx"][0] + p["rpx"], p["cpx"][1] + p["rpx"]], outline=(0, 255, 0), width=2)
    O = t["O"]; oc = np.flatnonzero(O.any(0)); orow = np.flatnonzero(O.any(1)); x0, x1, y0, y1 = oc.min() - 100, oc.max() + 100, orow.min() - 100, orow.max() + 100
    tiles.append(np.concatenate([np.asarray(im)[y0:y1, o + x0:o + x1] for o in (0, W, 2 * W)], 1))
h = max(t.shape[0] for t in tiles); w = max(t.shape[1] for t in tiles)
Image.fromarray(np.concatenate([np.pad(t, ((0, h - t.shape[0]), (0, w - t.shape[1]), (0, 0))) for t in tiles], 0)).save(sys.argv[2])
