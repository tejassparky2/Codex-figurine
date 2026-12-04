"""Front close-ups of both heads along the r4 head-frame normal (what the art shows).
usage: view.py model.npz out.png [scaled=1]   (scaled=1: mesh in the 1/SC space of r5)"""
import json, math, sys, numpy as np, cv2
import geo, rt
from pipeline.camera import Camera
src, out = sys.argv[1], sys.argv[2]; scaled = (sys.argv[3] if len(sys.argv) > 3 else "1") == "1"
z = np.load(src); V = z["v"].astype(np.float64) * (geo.SC if scaled else 1.0)
sc = rt.Scene(V=V, F=z["f"], L=z["l"])
fr = json.load(open(geo.C / "r4" / "frames.json")); tiles = []
VIEWS = {"face": (("bride", 15.0, -4.0), ("groom", 16.0, -4.0)), "eyes": (("bride", 8.0, 1.0), ("groom", 8.0, 0.5)), "mouth": (("bride", 5.0, -9.7), ("groom", 7.0, -9.0))}
for name, half, dz in VIEWS[sys.argv[4] if len(sys.argv) > 4 else "face"]:
    f = fr[name]; o = np.array(f["origin"]); n = np.array(f["normal"]); u = np.array(f["up"]); r = np.array(f["right"])
    tgt = o + u * dz; d = -n; dist = 400.0; fov = 2 * math.atan(half / dist)
    cam = Camera((tgt - d * dist).tolist(), d.tolist(), r.tolist(), u.tolist(), fov, 900, 900, near=dist - 60, far=dist + 60)
    img = cv2.cvtColor(sc.R.colour(cam, lit=True), cv2.COLOR_RGB2BGR); tiles.append(rt.label(img, name))
cv2.imwrite(out, np.concatenate(tiles, 1))
if len(sys.argv) > 4 and sys.argv[4] == "eyes":       # per-eye tiles centred on each traced eye
    E = json.load(open("eye_frames.json")); tiles = []
    for nm, _ in geo.EYES:
        e = E[nm]; tgt = np.array(e["c"]) * geo.SC; d = -np.array(e["n"]); r = np.array(e["r"]); u = np.array(e["u"])
        half = 5.5; dist = 400.0
        cam = Camera((tgt - d * dist).tolist(), d.tolist(), r.tolist(), u.tolist(), 2 * math.atan(half / dist), 700, 700, near=dist - 60, far=dist + 60)
        tiles.append(rt.label(cv2.cvtColor(sc.R.colour(cam, lit=True), cv2.COLOR_RGB2BGR), nm))
    cv2.imwrite(out, np.concatenate(tiles, 1))
