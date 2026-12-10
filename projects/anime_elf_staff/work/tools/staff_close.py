"""staff close-ups before | after: grey sculpt + flat classes, designed faces in blue on the after grey row"""
import sys, json, numpy as np
sys.path.insert(0, __file__.replace("\\", "/").rsplit("/", 1)[0]); import rv
from PIL import Image
G = json.load(open("staff_geo.json")); m = np.array(G["m"]); d = np.array(G["d"])
rows = []
for name in ("raw150.npz", "strong_a1.npz"):
    z = np.load(name); V, F, L = z["v"], z["f"], z["l"]
    lk = rv.Look(V, F, L)
    g = np.full(len(F), 6, np.int16)
    if "kind" in z.files: g[z["kind"] > 0] = 7
    lk2 = rv.Look(V, F, g)
    tiles = []
    for lab_, look, mode in (("flat", lk, "lit"), ("grey", lk2, "lit")):
        for (tt, half, yaw, el) in ((70, 13, 0, 0), (70, 13, 90, 0), (30, 13, 0, 0), (30, 13, 90, 0), (-30, 14, 0, 0), (-30, 14, -90, 0), (5, 30, 45, 15)):
            p = m + tt * d
            im, _ = look.shot(p, half, yaw, el, 300, mode=mode); tiles.append(rv.label(im, f"{name[:6]} {lab_} t{tt} y{yaw}"))
    rows.append(rv.grid(tiles, 7))
out = Image.new("RGB", (rows[0].width, rows[0].height * 2), (255, 255, 255)); out.paste(rows[0], (0, 0)); out.paste(rows[1], (0, rows[0].height))
out.save("renders/staff_before_after.png"); print("ok")
