"""Unwrap labels round the neck axis (x 0.4, y 0): theta -110..110 deg across, z 64..98 down. Debug view.
usage: unwrap_labels.py out.png labels.npy [labels2.npy]   (mesh printable.npz; two label files stack vertically)"""
import sys, numpy as np
from PIL import Image, ImageDraw
p = np.load('printable.npz'); V, F = p['v'], p['f']; c = V[F].mean(1)
th = np.degrees(np.arctan2(c[:, 0] - 0.4, -c[:, 1])); r = np.hypot(c[:, 0] - 0.4, c[:, 1])
T0, T1, Z0, Z1, S = -110, 110, 64, 98, 6
sel = (c[:, 2] > Z0) & (c[:, 2] < Z1) & (np.abs(th) < 110)
W, H = (T1 - T0)*S, (Z1 - Z0)*S*3//2
px = ((th[sel] - T0)*S).astype(int).clip(0, W - 1); py = ((Z1 - c[sel, 2])*S*3/2).astype(int).clip(0, H - 1)
o = np.argsort(r[sel]); PAL = np.array([[200,160,130],[15,15,15],[245,245,245],[75,83,32],[255,204,51],[255,255,255]], 'u1')
ims = []
for f in sys.argv[2:]:
    L = np.load(f).astype(int); img = np.full((H, W), 5); img[py[o], px[o]] = L[sel][o]
    im = Image.fromarray(PAL[img]); d = ImageDraw.Draw(im)
    for t in range(-90, 91, 30): x = (t - T0)*S; d.line([(x, 0), (x, H)], fill=(255, 0, 0)); d.text((x + 2, 2), str(t), fill=(255, 0, 0))
    for zz in range(66, 98, 4): y = int((Z1 - zz)*S*3/2); d.line([(0, y), (W, y)], fill=(0, 120, 255)); d.text((2, y + 2), str(zz), fill=(0, 120, 255))
    d.text((W - 200, H - 14), f, fill=(255, 0, 0)); ims.append(im)
out = Image.new('RGB', (W, H*len(ims) + 10*(len(ims) - 1)), 'white')
for i, im in enumerate(ims): out.paste(im, (0, i*(H + 10)))
out.save(sys.argv[1])
