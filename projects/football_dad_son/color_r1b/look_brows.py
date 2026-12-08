"""color_r1b MID3: dad brows + sideburns, grey clay vs colour next to the art.  Rows 1-2: art crop + head grey / lit at
yaw 0 / -35 / 35 / -70 / 70.  Rows 3-4: close-ups (brow y0 / y-35, both sideburns y+-70) before vs after, grey + lit.
usage: look_brows.py before.npz after.npz out.png"""
import sys, json
sys.path.insert(0, "projects/football_dad_son/color_r1")
import numpy as np, rv
from PIL import Image
t = np.radians(-15.0); c_, s_ = np.cos(t), np.sin(t); Rz = np.array([[c_, s_, 0], [-s_, c_, 0], [0, 0, 1]])
fr = json.load(open("projects/football_dad_son/color_r1/work/frames.json"))["person1"]
o = np.asarray(fr["origin"]); up = np.asarray(fr["up"]); rt = np.asarray(fr["right"]); nm = np.asarray(fr["normal"])
W = 420
art = Image.open("projects/football_dad_son/approved/football_v1_aurasr4x.jpg").convert("RGB"); Wa, Ha = art.size
a = art.crop((int(Wa * 0.28), int(Ha * 0.04), int(Wa * 0.58), int(Ha * 0.24)))
a = a.resize((W, int(a.size[1] * W / a.size[0]))); _c = Image.new("RGB", (W, W), "white"); _c.paste(a, (0, (W - a.size[1]) // 2)); a = _c


def look(path):
    z = np.load(path); V = z["v"].astype(float) @ Rz.T + np.array([0, 0, 1.0])
    return rv.Look(V, z["f"].astype(np.int64), z["l"].astype(np.int16))


before, after = look(sys.argv[1]), look(sys.argv[2])
rows = []
for mode in ("grey", "lit"):
    rows.append(rv.grid([a.copy()] + [rv.label(after.shot(o + up * 3.0, 13.0, y, 0, W, mode=mode)[0], f"after {mode} y{y}")
                                      for y in (0, -35, 35, -70, 70)], 6))
CL = ((o + up * 2.6 + rt * -6.5, 4.0, 0), (o + up * 2.6 + rt * 6.5, 4.0, 35), (o + rt * -13.5 + up * 5 - nm * 10, 6.0, 70),
      (o + rt * 13.5 + up * 5 - nm * 10, 6.0, -70))
for nmv, lk in (("before", before), ("after", after)):
    tiles = []
    for p, half, y in CL:
        for mode in ("grey", "lit"):
            tiles.append(rv.label(lk.shot(p, half, y, 0, W * 6 // 8, mode=mode)[0], f"{nmv} {mode} y{y}"))
    rows.append(rv.grid(tiles, 8))
im = Image.new("RGB", (max(r.size[0] for r in rows), sum(r.size[1] for r in rows)), "white"); yy = 0
for r in rows:
    im.paste(r, (0, yy)); yy += r.size[1]
im.save(sys.argv[3])
