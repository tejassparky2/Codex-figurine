"""Round 2 check: what leakfix.py changed (mm2 per colour move) and before | after close-ups of the owner's circles.
in: whole/final.npz, whole/final_r2s.npz -> ac/cmp_heads.jpg, ac/cmp_torso.jpg, ac/cmp_feet.jpg
"""
import subprocess
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

H = Path(__file__).resolve().parent
sys.path.insert(0, str(H.parents[2] / "scripts"))
import meshops  # noqa: E402

NAMES = ["skin", "black", "white", "gold", "purple"]
a, b = np.load(H / "whole" / "final.npz"), np.load(H / "whole" / "final_r2s.npz")
V, F = a["v"].astype(float), a["f"].astype(np.int64)
la, lb = np.asarray(a["l"]).astype(int), np.asarray(b["l"]).astype(int)
_, area = meshops.face_normals_areas(V, F)
ch = la != lb
print(f"changed {area[ch].sum():.1f} mm2 ({int(ch.sum()):,} faces)")
for i in range(5):
    for j in range(5):
        s = (la == i) & (lb == j) & ch
        if s.any() and area[s].sum() > 1:
            print(f"  {NAMES[i]:>6} -> {NAMES[j]:<6} {area[s].sum():8.1f} mm2")
VIEWS = {"heads": ([-32, 52, 92, 132], 22), "torso": ([-36, 60, 35, 95], 12), "feet": ([-10, 60, 0, 22], 16)}
PY = sys.executable
for nm, (bx, ppm) in VIEWS.items():
    outs = []
    for tag, mesh in (("before", "final.npz"), ("after", "final_r2s.npz")):
        o = H / "ac" / f"{nm}_{tag}.png"
        subprocess.run([PY, str(H / "render_lab.py"), str(H / "whole" / mesh), "-", str(o), "--box", *map(str, bx),
                        "--ppm", str(ppm)], check=True, capture_output=True)
        im = Image.open(o).convert("RGB"); ImageDraw.Draw(im).text((10, 10), tag.upper(), fill=(200, 0, 0))
        outs.append(im)
    w, h = outs[0].size
    sheet = Image.new("RGB", (w, 2 * h + 10), "white")
    sheet.paste(outs[0], (0, 0)); sheet.paste(outs[1], (0, h + 10))
    sheet.save(H / "ac" / f"cmp_{nm}.jpg", quality=90)
    print("wrote", H / "ac" / f"cmp_{nm}.jpg")
