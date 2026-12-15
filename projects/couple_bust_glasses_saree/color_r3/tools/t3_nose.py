"""r3 item 1: the black patch on his nose beside the left lens.  The frame's nose-side rim lies flush on the nose (no
relief), so the rim is DESIGNED: in a front raster along the head normal, the lens interior I = the non-black
component round the eye (filled); the rim = black within RIM mm of I, RIM = the median rim width measured on the
lens's lower edge (rows below the eye).  Black faces in the nose box farther than RIM + TOL from I -> skin; skin notches inside 0.95 RIM -> black.
usage: t3_nose.py IN.npz FRAMES OUT.npz [--dry]   (env RIM (auto), TOL 0.12; box x -21..-14, y < -8, z 94..99.5)"""
import sys, os, json
import numpy as np
from scipy import ndimage as ndi
from PIL import Image
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[4] / "scripts"))
from face_trace import _ortho_raster  # noqa
TOL = float(os.environ.get("TOL", 0.12)); PPM = 60
fr = json.load(open(sys.argv[2]))["groom"]
o, R, U, N = (np.asarray(fr[k], float) for k in ("origin", "right", "up", "normal"))
z = dict(np.load(sys.argv[1])); V = z["v"].astype(np.float64); F = z["f"].astype(np.int64); L = z["l"].astype(np.int64).copy()
C = V[F].mean(1)
e = np.asarray(fr["eye_l_3d"]); sel = np.linalg.norm(C - e, axis=1) < 12; fids = np.flatnonzero(sel)
hu, hv = 6.5, 6.5
hm, ids = _ortho_raster(V, F[fids], e, R, U, N, hu, hv, PPM)
ok = ids >= 0; lab = np.where(ok, L[fids[np.maximum(ids, 0)]], -1); Hh, Ww = lab.shape
blk = lab == 1
nb, _ = ndi.label(~blk & ok); ci, cj = Hh // 2, Ww // 2
# eye point may sit on the iris (black): nearest non-black pixel
if nb[ci, cj] == 0:
    _, ind = ndi.distance_transform_edt(nb == 0, return_indices=True); ci, cj = ind[0][ci, cj], ind[1][ci, cj]
I = ndi.binary_fill_holes(nb == nb[ci, cj])
dI = ndi.distance_transform_edt(~I) / PPM
# rim width on the lower edge: per column below the eye, black run length starting at I's bottom
rows = np.arange(Hh); wid = []
for j in range(int(Ww * 0.35), int(Ww * 0.75)):
    col = I[:, j]
    if not col.any(): continue
    b = np.flatnonzero(col).max() + 1; run = 0
    while b + run < Hh and blk[b + run, j]: run += 1
    if run: wid.append(run / PPM)
RIM = float(os.environ.get("RIM", np.median(wid))) if wid else 1.2
# box in the image: the nose box projected
box3 = (C[fids][:, 0] > -21) & (C[fids][:, 0] < -14) & (C[fids][:, 1] < -8) & (C[fids][:, 2] > 92) & (C[fids][:, 2] < 99.5)
inbox = ok & box3[np.maximum(ids, 0)]
cut = blk & inbox & (dI > RIM + TOL)
fill = (lab == 0) & inbox & (dI > 0) & (dI <= 0.95 * RIM)      # skin notch inside the designed rim band -> black
# faces: majority of their box pixels
fi = fids[ids[inbox]]; cv = cut[inbox]
uf, inv = np.unique(fi, return_inverse=True); frac = np.bincount(inv.ravel(), cv.ravel(), len(uf)) / np.bincount(inv.ravel(), None, len(uf))
tos = uf[(frac > 0.5) & (L[uf] == 1)]
fv = fill[inbox]; frb = np.bincount(inv.ravel(), fv.ravel(), len(uf)) / np.bincount(inv.ravel(), None, len(uf))
tob = uf[(frb > 0.5) & (L[uf] == 0)]
Ab = 0.5 * np.linalg.norm(np.cross(V[F[tob, 1]] - V[F[tob, 0]], V[F[tob, 2]] - V[F[tob, 0]]), axis=1)
A = 0.5 * np.linalg.norm(np.cross(V[F[tos, 1]] - V[F[tos, 0]], V[F[tos, 2]] - V[F[tos, 0]]), axis=1)
vis = np.full((Hh, Ww, 3), 200, np.uint8); vis[lab == 0] = (230, 186, 168); vis[blk] = (25, 25, 25); vis[lab == 2] = (250, 250, 250)
vis[cut] = (255, 0, 0); vis[fill] = (0, 200, 0); vis[I ^ ndi.binary_erosion(I)] = (0, 160, 255)
Image.fromarray(vis).save(sys.argv[3].replace(".npz", "_nose.png"))
print(json.dumps({"rim_mm": round(RIM, 3), "rim_samples": len(wid), "to_skin_faces": int(len(tos)), "to_skin_mm2": round(float(A.sum()), 3),
                  "to_black_faces": int(len(tob)), "to_black_mm2": round(float(Ab.sum()), 3)}))
if "--dry" not in sys.argv:
    L[tos] = 0; L[tob] = 1; z["l"] = L.astype(z["l"].dtype); np.savez(sys.argv[3], **z)
