"""front label render with a mm grid: grid.py mesh.npz out.png x0 x1 z0 z1 ppm step"""
import sys, subprocess
import numpy as np
from PIL import Image, ImageDraw
m, out = sys.argv[1], sys.argv[2]; x0, x1, z0, z1, ppm, st = map(float, sys.argv[3:9])
subprocess.run([sys.executable, "render_lab.py", m, "-", out, "--box", str(x0), str(x1), str(z0), str(z1), "--ppm", str(ppm)], check=True, capture_output=True)
im = Image.open(out).convert("RGB"); d = ImageDraw.Draw(im)
x = np.ceil(x0 / st) * st
while x < x1:
    px = (x - x0) * ppm; d.line([(px, 0), (px, im.size[1])], fill=(0, 160, 255) if abs(x - round(x)) < 1e-6 else (150, 210, 255)); d.text((px + 2, 2), f"{x:g}", fill=(0, 90, 200)); x += st
zz = np.ceil(z0 / st) * st
while zz < z1:
    py = (z1 - zz) * ppm; d.line([(0, py), (im.size[0], py)], fill=(0, 160, 255) if abs(zz - round(zz)) < 1e-6 else (150, 210, 255)); d.text((2, py + 2), f"{zz:g}", fill=(0, 90, 200)); zz += st
im.save(out)
