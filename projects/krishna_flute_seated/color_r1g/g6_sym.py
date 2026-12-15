"""r1g g6: the moustache seen along the HEAD frame front (camera = -EN, image rolled so EV is up; the head is rolled
~14 deg in the pose), centred on the face midline a = MID: r1g | the same image mirrored | overlay (black in one only:
red = this side only, blue = mirror only).  python g6_sym.py MESH OUT.png"""
import sys, math, json
sys.path.insert(0, __file__.replace("\\", "/").rsplit("/", 2)[0] + "/color_r1c")
import numpy as np, r, rv
from PIL import Image
MID = 0.51
z = np.load(sys.argv[1]); lk = rv.Look(z["v"].astype(float), z["f"].astype(np.int64), z["l"].astype(np.int16))
d = -r.EN; yaw = math.degrees(math.atan2(d[0], d[1])); el = -math.degrees(math.asin(d[2]))
s = np.cross(d, [0, 0, 1.0]); s /= np.linalg.norm(s); u = np.cross(s, d)
roll = math.degrees(math.atan2(float(r.EV @ s), float(r.EV @ u)))
p = r.O + r.EU * MID - r.EV * 12.0
W = 900; img, _ = lk.shot(p, 11.0, yaw, el, W, mode="lit", Hh=W)
img = img.convert("RGB").rotate(roll, resample=Image.BICUBIC, center=(W / 2, W / 2), fillcolor=(255, 255, 255))
fl, _ = lk.shot(p, 11.0, yaw, el, W, mode="flat", Hh=W)
fl = np.asarray(fl.convert("RGB").rotate(roll, resample=Image.NEAREST, center=(W / 2, W / 2), fillcolor=(255, 255, 255))).astype(int)
blk = fl.sum(-1) < 120; mir = blk[:, ::-1]
ov = np.full(fl.shape, 255, np.uint8); ov[blk & mir] = (40, 40, 40); ov[blk & ~mir] = (230, 30, 30); ov[~blk & mir] = (30, 80, 230)
band = np.zeros_like(blk); band[int(W * 0.25):int(W * 0.62), :] = True               # moustache rows (nose .. lip)
st = {"yaw": round(yaw, 2), "el": round(el, 2), "roll_deg": round(roll, 2),
      "moustache_rows_black_px": int((blk & band).sum()), "asym_px_this_only": int((blk & ~mir & band).sum()), "asym_px_mirror_only": int((~blk & mir & band).sum())}
st["asym_share"] = round((st["asym_px_this_only"] + st["asym_px_mirror_only"]) / max(1, 2 * st["moustache_rows_black_px"]), 3)
tiles = [rv.label(img, "r1g head-frame front (roll corrected)"), rv.label(img.transpose(Image.FLIP_LEFT_RIGHT), "mirrored"),
         rv.label(Image.fromarray(ov), "black: both sides; red/blue: one side only")]
rv.grid(tiles, 3).convert("RGB").save(sys.argv[2]); print(json.dumps(st))
