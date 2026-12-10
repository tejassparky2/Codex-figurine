"""Fit the yaw (model turned about Z at its footprint centre) whose front silhouette matches an image.
usage: fit_view.py image.png|jpg [crop x0 x1] ; prints IoU per degree (top part only when the image is cut at the bottom)."""
import sys, numpy as np
from PIL import Image
from scipy import ndimage as nd
sys.path.insert(0, r"C:\Users\tejas\Documents\figurines\projects\family_70th_birthday\color\glasses_fuse")
import raycam
im = np.asarray(Image.open(sys.argv[1]).convert("RGB")).astype(int)
if len(sys.argv) > 3: im = im[:, int(sys.argv[2]):int(sys.argv[3])]
bg = im[3, 3]; m = np.abs(im - bg).sum(2) > 12; m = nd.binary_fill_holes(nd.binary_opening(m, iterations=2))
lab, n = nd.label(m); m = lab == (np.argmax(np.bincount(lab.ravel())[1:]) + 1)
ys, xs = np.nonzero(m); cut = ys.max() >= im.shape[0] - 3
m = m[ys.min():ys.max()+1, xs.min():xs.max()+1]; H0 = m.shape[0] / m.shape[1]
z = np.load("color_r1g/final_r1i_fuse.npz"); V0, F = z["v"].astype(float), z["f"]
c = V0[F].mean(1); o = c[c[:, 2] < 0.3].mean(0); o[2] = 0
def sil(deg, px=600):
    t = np.radians(deg); R = np.array([[np.cos(t), -np.sin(t), 0], [np.sin(t), np.cos(t), 0], [0, 0, 1]])
    V = (V0 - o) @ R.T + o; sc = raycam.scene_of(V, F)
    s = np.linspace(-80, 80, px); X, Y = np.meshgrid(s, -s)
    org = np.stack([X, np.full_like(X, -300), Y + 65], -1).reshape(-1, 3).astype(np.float32)
    h = sc.run(org, np.tile(np.float32([0, 1, 0]), (len(org), 1)), output=1)["geomID"].reshape(px, px) >= 0
    ys, xs = np.nonzero(h); h = h[ys.min():ys.max()+1, xs.min():xs.max()+1]
    return h[:int(round(H0 * h.shape[1]))] if cut else h
W = 300; a = np.asarray(Image.fromarray(m.astype(np.uint8) * 255).resize((W, int(W * H0)))) > 127
res = []
for d in np.arange(-12, 12.1, 1.0):
    b = np.asarray(Image.fromarray(sil(d).astype(np.uint8) * 255).resize(a.shape[::-1])) > 127
    res.append(((a & b).sum() / (a | b).sum(), d))
print(sys.argv[1], "cut" if cut else "full", " ".join("%+d:%.3f" % (d, i) for i, d in res))
print("BEST yaw %+.0f IoU %.3f" % max(res)[::-1])
