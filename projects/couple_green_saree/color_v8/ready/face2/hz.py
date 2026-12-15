"""hz.py: lit filament-colour close-ups of several npz (each its own mesh) side by side, same camera.
usage: hz.py OUT.jpg CX,CY,CZ HW,HH PPM "yaw:pitch;yaw:pitch" name=a.npz name=b.npz ...  (one row per view)"""
import sys
from pathlib import Path
import numpy as np
ROOT = Path(r"C:/Users/tejas/Documents/figurines")
for p in ("scripts", "", "scripts/qa", "scripts/auto"):
    sys.path.insert(0, str(ROOT / p))
from PIL import Image, ImageDraw
import clay_parts as CP
from qa_az import render as RD
HEX = ["#E6BAA8", "#0E0E10", "#FFFFFF", "#EFC13A", "#00B51B", "#BB1D11"]
out, c, hw, ppm, views = sys.argv[1], np.array([float(x) for x in sys.argv[2].split(",")]), [float(x) for x in sys.argv[3].split(",")], float(sys.argv[4]), sys.argv[5]
meshes = []; meshes_paths = {}
for s in sys.argv[6:]:
    n, p = s.split("=", 1); meshes_paths[n] = p; P = CP.load_part(p); meshes.append((n, P, RD.EmbreeIds(P.V, P.F)))
rows = []
for v in views.split(";"):
    yaw, pitch = [float(x) for x in v.split(":")]
    d = RD.view_dir(yaw, pitch); tiles = []
    for n, P, E in meshes:
        ids, fr = RD.ortho(E, P, d, c, hw[0], hw[1], ppm)
        if n == "clay":
            Lk = P.L; P.L = np.zeros(len(P.F), np.int64); im = RD.shade(P, ids, fr, ["#B8B8B8"]); P.L = Lk
        elif n == "tex":
            z = np.load(meshes_paths[n]); rgb = z["frgb"].astype(float); ok = ids >= 0
            im = np.full(ids.shape + (3,), 238, np.uint8); im[ok] = np.clip(rgb[ids[ok]] * (0.6 + 0.4 * np.abs(P.normal[ids[ok]] @ fr["d"]))[:, None], 0, 255)
        else:
            im = RD.shade(P, ids, fr, HEX)
        tiles.append((f"{n} yaw {yaw:+.0f} pitch {pitch:+.0f} {ppm:.0f} px/mm", im))
    W_ = sum(t[1].shape[1] for t in tiles) + 6 * (len(tiles) - 1); H_ = tiles[0][1].shape[0]
    st = Image.new("RGB", (W_, H_ + 22), (255, 255, 255)); dr = ImageDraw.Draw(st); x = 0
    for n, im in tiles:
        st.paste(Image.fromarray(im), (x, 22)); dr.text((x + 4, 4), n, fill=(0, 0, 0)); x += im.shape[1] + 6
    rows.append(st)
sh = Image.new("RGB", (max(r.width for r in rows), sum(r.height for r in rows)), (255, 255, 255)); y = 0
for r in rows:
    sh.paste(r, (0, y)); y += r.height
sh.save(out, quality=92); print(out, sh.size)
