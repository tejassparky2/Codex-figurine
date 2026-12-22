"""h0: baseline head crops (color_v8 current labels) + art registration check images.
usage: h0_setup.py [src.npz]   (default color_v8/work/final_p.npz)"""
import sys, json, shutil, time, os
import numpy as np
from PIL import Image
sys.path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parent))
import common as C

src = sys.argv[1] if len(sys.argv) > 1 else str(C.V8 / "work/final_p.npz")
info = {"src": src, "mtime": time.ctime(os.path.getmtime(src))}
for who in ("groom", "bride"):
    t0 = time.time()
    d = C.crop(src, who, C.X / f"base/{who}.npz")
    info[who] = dict(faces=len(d["f"]), verts=len(d["v"]), crop_s=round(time.time() - t0, 1),
                     labels=np.bincount(d["l"], minlength=6).tolist())
    lk = C.look(d)
    lab, ids, cam = C.label_image(lk, d, who)
    H, W = lab.shape
    rgb, R = C.art_warp(who, cam, W, H)
    cls = C.art_lab_classes(rgb)
    rois = C.feature_rois(R, lab.shape, C.PPM_FRONT)
    im = Image.fromarray(C.cls_to_rgb(lab))
    over = np.asarray(im).copy()
    for nm, m in (("brow", rois["brow"]), ("hair", rois["hair"]), ("lips", rois["lips"]), ("eyes", rois["eyes_roi"])):
        edge = m ^ __import__("scipy").ndimage.binary_erosion(m, iterations=2)
        over[edge] = (255, 0, 255)
    for p in R[np.isfinite(R).all(1)]:
        x, y = int(p[0]), int(p[1])
        if 0 <= x < W and 0 <= y < H:
            over[max(y - 1, 0):y + 2, max(x - 1, 0):x + 2] = (0, 160, 255)
    Image.fromarray(np.concatenate([rgb, C.cls_to_rgb(cls), over], 1)).save(C.X / f"base/art_reg_{who}.png")
    print(who, info[who], flush=True)
json.dump(info, open(C.X / "base/info.json", "w"), indent=1)
