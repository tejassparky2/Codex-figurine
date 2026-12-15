"""READY-2 probe: rays straight back (+y) over the feather box; per ray: first hit label + y, feather thickness (exit
y), gap to the next surface behind and its label.  Writes probe.npz + a picture (front label map | gap map)."""
import numpy as np
from embreex import rtcore_scene as rtcs
from embreex.mesh_construction import TriangleMesh
from PIL import Image
z = np.load("color_r1h/work/krishna_r1h.npz"); V, F, L = z["v"].astype(float), z["f"], z["l"]
C = V[F].mean(1)
sel = np.flatnonzero((C[:, 0] > -12) & (C[:, 0] < 24) & (C[:, 2] > 100) & (C[:, 1] < 40))
Fs = F[sel]
s = rtcs.EmbreeScene(); TriangleMesh(s, V.astype(np.float32)[Fs])
R = 0.1; xs = np.arange(-8, 20, R); zs = np.arange(104, 131, R)
X, Z = np.meshgrid(xs, zs); n = X.size
org = np.stack([X.ravel(), np.full(n, -40.0), Z.ravel()], 1).astype(np.float32); dirs = np.tile(np.float32([0, 1, 0]), (n, 1))
hits = []                       # up to 4 hits per ray: (y, face)
cur = org.copy(); alive = np.ones(n, bool)
for k in range(4):
    res = s.run(cur, dirs, output=1); pid = res["primID"]; tf = res["tfar"]
    ok = alive & (pid >= 0)
    y = np.where(ok, cur[:, 1] + tf, np.nan); f = np.where(ok, sel[np.clip(pid, 0, None)], -1)
    hits.append((y, f)); alive = ok
    cur = cur.copy(); cur[:, 1] = np.where(ok, y + 1e-3, cur[:, 1])
Y = np.stack([h[0] for h in hits], 1); Fh = np.stack([h[1] for h in hits], 1)
np.savez_compressed("ready2/probe.npz", X=X, Z=Z, Y=Y, F=Fh)
lab = np.where(Fh[:, 0] >= 0, L[np.clip(Fh[:, 0], 0, None)], 255)
col = np.array([[230, 186, 168], [20, 20, 20], [255, 255, 255], [239, 193, 58], [255, 204, 51], [0, 181, 27]], np.uint8)
img = np.full((n, 3), 128, np.uint8); img[lab < 6] = col[lab[lab < 6]]
img = img.reshape(X.shape + (3,))[::-1]
gap = (Y[:, 2] - Y[:, 1]).reshape(X.shape)[::-1]; th = (Y[:, 1] - Y[:, 0]).reshape(X.shape)[::-1]
g = np.clip(np.nan_to_num(gap, nan=-1) / 15 * 255, 0, 255).astype(np.uint8); g[np.isnan(gap)] = 0
t = np.clip(np.nan_to_num(th, nan=0) / 5 * 255, 0, 255).astype(np.uint8)
Image.fromarray(np.concatenate([img, np.stack([g] * 3, -1), np.stack([t] * 3, -1)], 1)).resize((img.shape[1] * 3 * 2, img.shape[0] * 2), Image.NEAREST).save("ready2/probe.png")
for zz in (110, 112, 115, 118, 121, 124, 127, 129):
    i = int(round((zz - 104) / R)); row = []
    for xx in (-4, -2, 0, 2, 4, 6, 8, 10, 12, 14, 16):
        j = int(round((xx + 8) / R)); q = i * len(xs) + j
        if Fh[q, 0] < 0: row.append("   .   "); continue
        l0 = L[Fh[q, 0]]; l2 = L[Fh[q, 2]] if Fh[q, 2] >= 0 else -1
        row.append(f"{l0}{(Y[q,1]-Y[q,0]):3.1f}/{(Y[q,2]-Y[q,1]) if Fh[q,2]>=0 else -1:4.1f}{l2 if l2>=0 else '-'}")
    print(zz, " ".join(row))
