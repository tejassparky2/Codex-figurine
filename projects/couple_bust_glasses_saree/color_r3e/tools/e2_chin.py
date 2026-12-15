"""r3e item 5: the skin bay under the groom's lower lip at the right mouth corner (r3d open row) -> black.
Front raster (owner camera) round the bay; per column the first black row below the lip = the beard's top edge, which
elsewhere sits on the lower-lip crease; robust quadratic of that edge over the columns = the lip line; columns whose edge
dips more than DIP mm below the line are the bay: skin between the line (+0.03 mm) and the edge -> black.  Faces by
pixel majority + centroid projection (within DTOL of the visible surface).
usage: e2_chin.py IN.npz OUT.npz X,Y,Z(point on the image plane)  [view dir yaw deg]"""
import sys, os, json, math
from pathlib import Path
import numpy as np
from scipy import ndimage as ndi
from PIL import Image
ROOT = Path(__file__).resolve().parents[4]; sys.path.insert(0, str(ROOT / "scripts"))
from face_trace import _ortho_raster  # noqa: E402
E = lambda k, d: float(os.environ.get(k, d))  # noqa: E731
PPM, DIP, DTOL = 100, E("DIP", 0.2), E("DTOL", 0.3)
z = dict(np.load(sys.argv[1])); V = z["v"].astype(float); F = z["f"].astype(np.int64); L = z["l"].astype(np.int64).copy()
C = V[F].mean(1)
p = np.array([float(t) for t in sys.argv[3].split(",")]); a = math.radians(float(sys.argv[4]) if len(sys.argv) > 4 else 13.2)
d = np.array([math.sin(a), math.cos(a), 0.0])
# surface point: face centroid nearest the view ray, frontmost
q = C - p; t = q @ d; perp = np.linalg.norm(q - t[:, None] * d, axis=1)
cand = np.flatnonzero(perp < 0.15); s0 = C[cand[np.argmin(t[cand])]]
R = np.array([1.0, 0, 0]); U = np.array([0, 0, 1.0]); N = np.array([0, -1.0, 0])
hu, hv = 4.5, 2.0; cen = s0 + 0.9 * U - E("SHIFT", 2.5) * R
sel = np.flatnonzero(np.linalg.norm(C - cen, axis=1) < 5.0)
hm, ids = _ortho_raster(V, F[sel], cen, R, U, N, hu, hv, PPM); ok = ids >= 0; Hh, Ww = ids.shape
fid = np.where(ok, sel[np.maximum(ids, 0)], -1); lab = np.where(ok, L[np.maximum(fid, 0)], -1)
first = np.full(Ww, -1)
for j in range(Ww):
    r_ = np.flatnonzero(lab[:, j] == 1)
    if len(r_) and (lab[:r_[0], j] == 0).sum() > 0.4 * PPM:
        first[j] = r_[0]
jj = np.flatnonzero(first >= 0); m = np.ones(len(jj), bool)
for _ in range(5):
    cf = np.polyfit(jj[m], first[jj][m], int(E("DEG", 1))); res = first[jj] - np.polyval(cf, jj)
    m = (res < 0.04 * PPM) & (res > -0.3 * PPM)   # the bay is below the line: trim it (asymmetric)
line = np.polyval(cf, np.arange(Ww))
bay = np.zeros((Hh, Ww), bool)
for j in jj:
    if first[j] - line[j] > DIP * PPM:
        r0 = int(math.ceil(line[j] + 0.03 * PPM)); bay[r0:first[j], j] = True
bay &= (lab == 0)
lb, n = ndi.label(bay)
if n:
    ar = ndi.sum(np.ones_like(lb), lb, range(1, n + 1)); bay = lb == 1 + int(np.argmax(ar))
w = ok & bay; uf = np.unique(fid[w])
A = 0.5 * np.linalg.norm(np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]), axis=1)
# visible faces: majority
inv = np.searchsorted(uf, fid[ok]); hitc = np.zeros(len(uf)); cnt = np.zeros(len(uf))
okk = np.isin(fid[ok], uf); np.add.at(cnt, inv[okk], 1); np.add.at(hitc, inv[okk], bay[ok][okk])
tob = uf[(hitc / np.maximum(cnt, 1) > 0.5) & (L[uf] == 0)]
# hidden faces by projection
qq = C[sel] - cen; pj = ((qq @ R + hu) * PPM).astype(int); pi = ((hv - qq @ U) * PPM).astype(int)
inb = (pj >= 0) & (pj < Ww) & (pi >= 0) & (pi < Hh)
s2, pj, pi, qq = sel[inb], pj[inb], pi[inb], qq[inb]
hid = bay[pi, pj] & ok[pi, pj] & ((qq @ N) > hm[pi, pj] - DTOL) & (L[s2] == 0)
tob = np.union1d(tob, s2[hid])
L[tob] = 1
z["l"] = L.astype(z["l"].dtype); np.savez(sys.argv[2], **z)
vis = np.full((Hh, Ww, 3), 200, np.uint8); vis[lab == 0] = (230, 186, 168); vis[lab == 1] = (25, 25, 25); vis[lab == 2] = (250, 250, 250)
v2 = vis.copy(); v2[bay] = (255, 0, 0)
for j in range(Ww):
    r = int(round(line[j]))
    if 0 <= r < Hh: v2[r, j] = (0, 220, 255)
Image.fromarray(np.concatenate([vis, v2], 1)).save(sys.argv[2].replace(".npz", "_chin.png"))
info = {"surface_point": np.round(s0, 2).tolist(), "bay_px_mm2": round(float(bay.sum() / PPM ** 2), 3),
        "skin_to_black_mm2": round(float(A[tob].sum()), 3), "faces": int(len(tob))}
json.dump(info, open(sys.argv[2] + ".json", "w")); print(info)
