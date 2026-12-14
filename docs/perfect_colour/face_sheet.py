"""face comparison sheet: texture | accepted | method1 | method2 ... (front view of the face zone).
usage: face_sheet.py CACHE BENCH OUT_DIR fig method1 [method2 ...]"""
import sys, json, numpy as np
from pathlib import Path
sys.path.insert(0, "scripts"); sys.path.insert(0, "scripts/qa"); sys.path.insert(0, ".")
from PIL import Image, ImageDraw
from qa_az import render as RD
import clay_parts as CP
C, B, out, nm = sys.argv[1:5]; methods = sys.argv[5:]
meta = json.load(open(f"{C}/{nm}.json")); P = CP.load_part(f"{C}/{nm}.npz")
z = np.array(json.load(open(f"{B}/zones.json"))[nm]).reshape(3, 2)
c = np.array([z[0].mean(), z[1, 1] - 5, z[2].mean()]); r = (z[0, 1] - z[0, 0]) / 2 * 0.8
E = RD.EmbreeIds(P.V, P.F); ppm = 28
ids, fr = RD.ortho(E, P, RD.view_dir(0, 0), c, r, r, ppm); ok = ids >= 0
tiles = []
img = np.full(ids.shape + (3,), 235, np.uint8)
sh = 0.55 + 0.45 * np.abs(P.normal[ids[ok]] @ fr["d"]); img[ok] = np.clip(P.extra["frgb"][ids[ok]] * sh[:, None], 0, 255)
tiles.append(("texture", img))
Lt = P.L.copy()
tiles.append(("accepted", RD.shade(P, ids, fr, meta["hexes"])))
for m in methods:
    zz = np.load(f"{B}/{m}/{nm}.npz")
    if len(zz["l"]) != len(Lt):
        continue
    P.L = zz["l"].astype(np.int64); tiles.append((m, RD.shade(P, ids, fr, meta["hexes"])))
W_ = sum(t[1].shape[1] for t in tiles); H_ = tiles[0][1].shape[0]
sheet = Image.new("RGB", (W_, H_ + 22), (255, 255, 255)); x = 0; d = ImageDraw.Draw(sheet)
for name, im in tiles:
    sheet.paste(Image.fromarray(im), (x, 22)); d.text((x + 6, 4), name, fill=(0, 0, 0)); x += im.shape[1]
Path(out).mkdir(parents=True, exist_ok=True); sheet.save(f"{out}/{nm}.jpg", quality=90); print(f"{out}/{nm}.jpg", sheet.size)
