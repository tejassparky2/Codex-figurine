"""r3d item 1 (owner: "Where is men eyebrows"): the groom's brows, painted black on the sculpted brow (glasses hidden).
Front raster in the groom face frame over the brow band (eye level + B0 .. B1 mm), PPM 40.  Brow = the dark texture
(Tripo texture of bust_r1, luminance < LUM) on the sculpted strand ridges, made solid and smooth: Gaussian (G mm) of the
dark mask > 0.45, closing CL mm, holes filled, pieces < AMIN mm2 dropped, the two largest kept (one per side), signed
distance smoothed (SIG mm).  Faces take the majority of their pixels; only skin faces turn black; the glasses never change.
usage: d1_brows.py IN.npz FRAMES.json GLASSES.npy OUT.npz"""
import sys, os, json
from pathlib import Path
import numpy as np
from scipy import ndimage as ndi
from PIL import Image
ROOT = Path(__file__).resolve().parents[4]; sys.path.insert(0, str(ROOT / "scripts"))
from face_trace import _ortho_raster  # noqa: E402
E = lambda k, d: float(os.environ.get(k, d))  # noqa: E731
LUM, G, CL, AMIN, SIG, B0, B1, PPM = E("LUM", 65), E("G", 0.12), E("CL", 0.3), E("AMIN", 1.5), E("SIG", 0.1), E("B0", 0.8), E("B1", 6.5), 40
z = dict(np.load(sys.argv[1])); fr = json.load(open(sys.argv[2]))["groom"]; gl = np.load(sys.argv[3]).astype(bool)
V = z["v"].astype(float); F = z["f"].astype(np.int64); L = z["l"].astype(np.int64).copy(); C = V[F].mean(1)
o, R, U, N = (np.asarray(fr[k], float) for k in ("origin", "right", "up", "normal")); D = fr["interocular_mm"]
frgb = np.load(str(ROOT / "projects/couple_bust_glasses_saree/color_r1/work/bust_r1.npz"))["frgb"][np.maximum(z["src"], 0)].astype(float)
lum = frgb[:, :3] @ np.array([0.299, 0.587, 0.114])
q = C - o
sel = ~gl & (q @ U > B0 - 0.5) & (q @ U < B1 + 0.5) & (np.abs(q @ R) < 0.85 * D) & (q @ N > -8)
fids = np.flatnonzero(sel)
cen = o + U * 0.5 * (B0 + B1); hu, hv = 0.85 * D, 0.5 * (B1 - B0)
hm, ids = _ortho_raster(V, F[fids], cen, R, U, N, hu, hv, PPM); ok = ids >= 0
fid = np.where(ok, fids[np.maximum(ids, 0)], -1)
lab = np.where(ok, L[np.maximum(fid, 0)], -1)
dark = ok & (lum[np.maximum(fid, 0)] < LUM) & np.isin(lab, [0, 1])
m = ndi.gaussian_filter(dark.astype(float), G * PPM) > 0.45
r = max(1, int(round(CL * PPM)))
st = ndi.generate_binary_structure(2, 1)
m = ndi.binary_closing(m, st, iterations=r)
m = ndi.binary_fill_holes(m)
lb, n = ndi.label(m)
if n:
    ar = ndi.sum(np.ones_like(lb), lb, range(1, n + 1)) / PPM ** 2
    keep = [i + 1 for i in np.argsort(-ar)[:2] if ar[i] >= AMIN]
    m = np.isin(lb, keep)
sd = ndi.distance_transform_edt(~m) - ndi.distance_transform_edt(m)
m = (ndi.gaussian_filter(sd.astype(float), SIG * PPM) <= 0) & ok
# faces: centroid projected into the raster (strand-groove faces hidden from the front included), kept when within
# DTOL mm behind the visible surface at that pixel (not the lid or socket far behind); only skin -> black
DTOL = E("DTOL", 0.8)
qq = C[fids] - cen
pj = np.clip(((qq @ R + hu) * PPM).astype(int), 0, ids.shape[1] - 1); pi = np.clip(((hv - qq @ U) * PPM).astype(int), 0, ids.shape[0] - 1)
dep = qq @ N
inm = m[pi, pj] & ok[pi, pj] & (dep > hm[pi, pj] - DTOL)
tob = fids[inm & (L[fids] == 0)]
A = 0.5 * np.linalg.norm(np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]), axis=1)
L[tob] = 1
z["l"] = L.astype(z["l"].dtype); np.savez(sys.argv[4], **z)
info = {"brow_pixels_mm2": round(float(m.sum() / PPM ** 2), 2), "skin_to_black_mm2": round(float(A[tob].sum()), 3),
        "pieces": int(len(keep)) if n else 0}
vis = np.full(lab.shape + (3,), 200, np.uint8); vis[lab == 0] = (230, 186, 168); vis[lab == 1] = (25, 25, 25)
vd = vis.copy(); vd[m] = (25, 25, 25); vt = np.stack([np.clip(lum[np.maximum(fid, 0)], 0, 255).astype(np.uint8)] * 3, -1)
Image.fromarray(np.concatenate([vt, vis, vd], 0)).save(sys.argv[4].replace(".npz", "_brows.png"))
json.dump(info, open(sys.argv[4] + ".json", "w"), indent=1); print(json.dumps(info))
