"""Front texture close-ups of each face with a mm grid (1 mm light, 2 mm blue, 10 mm red), to place the eye windows."""
import sys
import numpy as np
sys.path.insert(0, "../../../scripts")
import glb_check as g
from PIL import ImageDraw
z = np.load("printable.npz"); V = z["v"]; F = z["f"].astype(np.int64); rgb = z["rgb"].astype(float)
c = V[F].mean(1)
HEADS = {"grandpa": (-85, -45, 100, 135), "grandma": (-42, -5, 92, 125), "dad": (-5, 30, 108, 145),
         "girl": (-5, 22, 52, 80), "boy": (30, 60, 66, 98), "mom": (42, 80, 95, 130)}
for name, (x0, x1, z0, z1) in HEADS.items():
    m = (c[:, 0] > x0 - 2) & (c[:, 0] < x1 + 2) & (c[:, 2] > z0 - 2) & (c[:, 2] < z1 + 2)
    Vf = V[F[m]].reshape(-1, 3); Ff = np.arange(len(Vf)).reshape(-1, 3); Cv = np.repeat(rgb[m], 3, axis=0)
    lo = np.array([x0, -40.0, z0]); hi = np.array([x1, 40.0, z1])
    im = g.render(Vf, Ff, Cv, [0], size=2400, box=(lo, hi))[0].convert("RGB")
    W, H = im.size; ext = hi - lo; cc = (lo + hi) / 2
    r = np.linalg.norm(ext[:2]) / 2 * 1.04; hz = ext[2] / 2 * 1.04
    px = lambda x: W / 2 + (x - cc[0]) * W / (2 * r)
    pz = lambda q: H / 2 - (q - cc[2]) * H / (2 * hz)
    d = ImageDraw.Draw(im)
    for xv in range(int(x0), int(x1) + 1):
        col = (255, 0, 0) if xv % 10 == 0 else ((0, 140, 255) if xv % 2 == 0 else (200, 230, 255))
        d.line([(px(xv), 0), (px(xv), H)], fill=col, width=1)
        if xv % 2 == 0:
            d.text((px(xv) + 2, pz(z1) + 2), str(xv), fill=(255, 0, 0))
    for zv in range(int(z0), int(z1) + 1):
        col = (255, 0, 0) if zv % 10 == 0 else ((0, 140, 255) if zv % 2 == 0 else (200, 230, 255))
        d.line([(0, pz(zv)), (W, pz(zv))], fill=col, width=1)
        if zv % 2 == 0:
            d.text((px(x0) + 2, pz(zv) + 2), str(zv), fill=(255, 0, 0))
    im = im.crop((int(px(x0)), int(pz(z1)), int(px(x1)), int(pz(z0))))
    im.save(f"../renders/eyegrid_{name}.png"); print(name, im.size)
