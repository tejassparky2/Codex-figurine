"""Cylindrical label map of one head (owner circles on the SIDES of the face; the front cameras smear there).
Head frame from r4/frames.json; centre = origin - D * normal. theta = atan2(p.right, -p.normal) deg (0 = face front,
+ = person's LEFT = screen right in the front view), h = p.up. Per pixel the outermost face (max radius) wins.
usage: cylmap.py model.npz person out.png [D=12] [TH=130] [H0=-32] [H1=22] [PPD=4]  (PPD px per degree; h at 12 px/mm)
saves out.npz with the face id per pixel."""
import json, sys, numpy as np, cv2
z = np.load(sys.argv[1]); name = sys.argv[2]; out = sys.argv[3]
D = float(sys.argv[4]) if len(sys.argv) > 4 else 12.0; TH = float(sys.argv[5]) if len(sys.argv) > 5 else 130
H0 = float(sys.argv[6]) if len(sys.argv) > 6 else -32; H1 = float(sys.argv[7]) if len(sys.argv) > 7 else 22
PPD = float(sys.argv[8]) if len(sys.argv) > 8 else 3; PPM = 8.0
fr = json.load(open('r4/frames.json'))[name]; o = np.array(fr['origin']); n = np.array(fr['normal']); r = np.array(fr['right']); u = np.array(fr['up'])
c = o - D * n
V = z['v'].astype(float); F = z['f']; L = z['l']
P = V[F].mean(1) - c
x, y, h = P @ r, P @ n, P @ u
rad = np.hypot(x, y); th = np.degrees(np.arctan2(x, y))
sel = (h > H0) & (h < H1) & (np.abs(th) < TH) & (rad < 26)
idx = np.flatnonzero(sel)
W = int(2 * TH * PPD); Hh = int((H1 - H0) * PPM)
px = ((th[idx] + TH) * PPD).astype(int); py = ((H1 - h[idx]) * PPM).astype(int)
ok = (px >= 0) & (px < W) & (py >= 0) & (py < Hh); idx, px, py = idx[ok], px[ok], py[ok]
o_ = np.lexsort((rad[idx], py * W + px))            # last per pixel = max radius
key = (py * W + px)[o_]; last = np.r_[key[1:] != key[:-1], True]
ids = np.full(Hh * W, -1, np.int64); ids[key[last]] = idx[o_][last]; ids = ids.reshape(Hh, W)
from scipy.ndimage import distance_transform_edt as edt
dd, (ir, ic) = edt(ids < 0, return_indices=True); ids = np.where(dd <= 2, ids[ir, ic], -1)
HEX = ['#E6BAA8', '#0E0E10', '#FFFFFF', '#FFCC33', '#854C83']
pal = np.array([[int(hx[i:i + 2], 16) for i in (5, 3, 1)] for hx in HEX], np.uint8)
img = np.full((Hh, W, 3), 245, np.uint8); m = ids >= 0; img[m] = pal[L[ids[m]]]
for t in range(-int(TH) // 10 * 10, int(TH) + 1, 10):
    X = int((t + TH) * PPD); cv2.line(img, (X, 0), (X, 8 if t % 30 else 20), (0, 0, 255), 1)
    if t % 30 == 0: cv2.putText(img, str(t), (X + 2, 30), 0, 0.4, (0, 0, 255), 1)
for hh in range(int(np.ceil(H0)), int(H1) + 1):
    Y = int((H1 - hh) * PPM); cv2.line(img, (0, Y), (6 if hh % 5 else 16, Y), (0, 0, 255), 1)
    if hh % 5 == 0: cv2.putText(img, str(hh), (18, Y + 4), 0, 0.4, (0, 0, 255), 1)
cv2.imwrite(out, img); np.savez(out.rsplit('.', 1)[0] + '_ids.npz', ids=ids, th=th, h=h, rad=rad, TH=TH, H1=H1, PPD=PPD, PPM=PPM)
print(img.shape, 'faces mapped', int(m.sum()))
