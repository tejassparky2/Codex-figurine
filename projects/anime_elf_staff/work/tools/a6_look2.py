import sys, json, os, numpy as np
from scipy import ndimage as ndi
from PIL import Image
z = np.load("figure_a5.npz"); L = z["l"].astype(np.int64)
EJ = json.load(open("a3b_eyes.json"))["eyes"]
THR = float(os.environ.get("THR", "0.05"))
for nm in EJ:
    g = np.load(f"a6/hm_{nm}.npz"); fid = g["fid"]; hit = fid >= 0
    th = np.load(f"a6/th_{nm}.npy"); LB = np.where(hit, L[np.clip(fid, 0, None)], -1)
    img = np.stack([np.clip(th / 0.25, 0, 1) * 200 + 30] * 3, -1).astype(np.uint8)
    bk = LB == 1; edge = bk ^ ndi.binary_erosion(bk)
    m = th > THR; e2 = m ^ ndi.binary_erosion(m)
    img[e2] = (255, 0, 0); img[edge] = (0, 120, 255)
    Image.fromarray(img).save(f"renders/a6_probe2_{nm}.png")
