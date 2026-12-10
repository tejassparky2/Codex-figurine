import sys, json, os, numpy as np
from scipy import ndimage as ndi
from PIL import Image
z = np.load("figure_a5.npz"); L = z["l"].astype(np.int64)
EJ = json.load(open("a3b_eyes.json"))["eyes"]
R = float(os.environ.get("R", "0.7"))
for nm in EJ:
    g = np.load(f"a6/hm_{nm}.npz"); PPM = int(g["ppm"]); fid = g["fid"]; hit = fid >= 0
    h = np.where(hit, g["h"], np.nan); hf = np.where(hit, h, np.nanmin(h))
    r = max(int(R * PPM), 1); yy, xx = np.mgrid[-r:r + 1, -r:r + 1]; fp = xx ** 2 + yy ** 2 <= r * r
    # opening with a disk on a subsampled grid for speed
    s = 4; hs = hf[::s, ::s]; rs = max(int(R * PPM / s), 1); yy, xx = np.mgrid[-rs:rs + 1, -rs:rs + 1]; fps = xx ** 2 + yy ** 2 <= rs * rs
    op = ndi.grey_opening(hs, footprint=fps)
    op = ndi.zoom(op, s, order=1)[:hf.shape[0], :hf.shape[1]]
    th = hf - op
    LB = np.where(hit, L[np.clip(fid, 0, None)], -1)
    img = np.stack([np.clip(th / 0.3, 0, 1) * 255] * 3, -1).astype(np.uint8)
    img[LB == 1] = (img[LB == 1] * 0.5 + np.array([0, 0, 120])).astype(np.uint8)
    Image.fromarray(img).save(f"renders/a6_probe_th_{nm}.png")
    np.save(f"a6/th_{nm}.npy", th.astype(np.float32))
    # shaded grey of h for reference
    gy, gx = np.gradient(hf); sh = np.clip(0.6 + (gx - gy) * 20, 0, 1)
    Image.fromarray((sh * 255).astype(np.uint8)).save(f"renders/a6_probe_shade_{nm}.png")
    print(nm, np.percentile(th[hit], [50, 90, 99]).round(3))
