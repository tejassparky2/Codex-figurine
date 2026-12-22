import sys
import numpy as np
from PIL import Image, ImageDraw
im = Image.open(sys.argv[1]); th0, th1, z0, z1 = map(float, sys.argv[3].split(","))
H = (im.size[1]) // 2
k = int(sys.argv[4]) if len(sys.argv) > 4 else 0   # 0 labels, 1 relief
x0 = int((th0 + 180) / 0.4); x1 = int((th1 + 180) / 0.4); y0 = int((165 - z1) / 0.12); y1 = int((165 - z0) / 0.12)
c = im.crop((x0, k * H + y0, x1, k * H + y1)); s = 3
c = c.resize((c.size[0] * s, c.size[1] * s), Image.NEAREST); d = ImageDraw.Draw(c)
for t in np.arange(np.ceil(th0 / 5) * 5, th1, 5):
    x = (int((t + 180) / 0.4) - x0) * s; d.line((x, 0, x, c.size[1]), fill=(255, 0, 0) if t % 10 == 0 else (255, 160, 160)); d.text((x + 2, 2), f"{t:.0f}", fill=(200, 0, 0))
for zz in np.arange(np.ceil(z0), z1, 1):
    y = (int((165 - zz) / 0.12) - y0) * s; d.line((0, y, 12 if zz % 5 else 30, y), fill=(255, 0, 0)); d.text((32, y - 5), f"{zz:.0f}", fill=(200, 0, 0)) if zz % 2 == 0 else None
c.save(sys.argv[2])
