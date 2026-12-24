"""sect.py OUT.png : cross sections of the small clip (middle and near the end) with a 1.75 mm filament where it wedges"""
import sys, numpy as np, manifold3d as m
from PIL import Image, ImageDraw
import clip as K
b, s, c = K.solid(*[K.SIZES["S"][0], 1]); S = 34; W, H = 460, 830; im = Image.new("RGB", (W * 3, H), "white"); d = ImageDraw.Draw(im)
R = b.rotate((0, 0, 0))
for i, z in enumerate((1.6, K.W / 2, 11.4)):
    q = b.slice(z); f = lambda p: (i * W + (p[0] + 6.6) * S, (2.8 + 1.0 - p[1]) * S)
    for p in sorted(q.to_polygons(), key=lambda a: -abs(np.sum(a[:, 0] * np.roll(a[:, 1], 1) - a[:, 1] * np.roll(a[:, 0], 1)))):
        ar = np.sum(np.roll(p[:, 0], 1) * p[:, 1] - p[:, 0] * np.roll(p[:, 1], 1)); d.polygon([f(a) for a in p], fill="#de902a" if ar > 0 else "white", outline="black")
    lift = K.WAVE if i == 1 else 0; al = np.arctan(K.VA / 2); x = K.VX - (K.FIL / np.cos(al) - K.VW) / K.VA; y = K.CY + (K.WAVE if i == 1 else 0) + (-.0 if i == 1 else 0)
    a = f((x - K.FIL / 2, y + K.FIL / 2)); e = f((x + K.FIL / 2, y - K.FIL / 2)); d.ellipse([*a, *e], fill="#c02020"); d.rectangle([*f((.35, .0)), *f((2.75, -13))], fill="#cfe2ff"); d.text((i * W + 10, 8), f"z {z:.1f} mm", fill="black")
im.save(sys.argv[1])
