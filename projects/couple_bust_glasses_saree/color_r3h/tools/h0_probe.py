"""r3h probe: groom mouth / beard window in the hero front camera (world yaw 0): labels, lit clay, roughness.
usage: h0_probe.py IN.npz OUTPREFIX [PPM]"""
import sys
from pathlib import Path
import numpy as np
from scipy import ndimage as ndi
from PIL import Image
ROOT = Path(__file__).resolve().parents[4]; sys.path.insert(0, str(ROOT / "scripts"))
from face_trace import _ortho_raster  # noqa: E402
z = np.load(sys.argv[1]); V = z["v"].astype(float); F = z["f"].astype(np.int64); L = z["l"].astype(np.int64)
PPM = int(sys.argv[3]) if len(sys.argv) > 3 else 40
C = V[F].mean(1)
cen = np.array([-14.0, -12.0, 86.0]); hu, hv = 20.0, 12.0   # window x -34..6, z 74..98
R = np.array([1.0, 0, 0]); U = np.array([0, 0, 1.0]); N = np.array([0, -1.0, 0])
sel = np.flatnonzero((np.abs(C[:, 0] - cen[0]) < hu + 1) & (np.abs(C[:, 2] - cen[2]) < hv + 1) & (C[:, 1] < 12))
hm, ids = _ortho_raster(V, F[sel], cen, R, U, N, hu, hv, PPM); ok = ids >= 0
fid = np.where(ok, sel[np.maximum(ids, 0)], -1); lab = np.where(ok, L[np.maximum(fid, 0)], -1)
pal = np.array([(230, 186, 168), (25, 25, 25), (250, 250, 250), (141, 73, 49), (133, 76, 131), (214, 120, 66), (239, 193, 58), (187, 29, 17)], np.uint8)
vis = np.full(lab.shape + (3,), 200, np.uint8); vis[ok] = pal[lab[ok]]
_, ind = ndi.distance_transform_edt(~ok, return_indices=True); hmf = np.where(ok, hm, hm[ind[0], ind[1]])
gy, gx = np.gradient(ndi.gaussian_filter(hmf, 0.03 * PPM)); gx *= PPM; gy *= PPM
nrm = np.stack([-gx, gy, np.ones_like(gx)], -1); nrm /= np.linalg.norm(nrm, axis=-1, keepdims=True)
lt = np.array([-0.35, 0.45, 0.82]); sh = np.clip(nrm @ lt, 0, 1)
clay = np.stack([(60 + 180 * sh).astype(np.uint8)] * 3, -1)
dog = ndi.gaussian_filter(hmf, 0.03 * PPM) - ndi.gaussian_filter(hmf, 0.15 * PPM)
rough = np.sqrt(ndi.uniform_filter(dog ** 2, max(3, int(0.3 * PPM))))
rr = np.stack([np.clip(rough / 0.05 * 255, 0, 255).astype(np.uint8)] * 3, -1)
# grid every 2 mm
for im in (vis, clay):
    for k in range(0, int(2 * hu) + 1, 2): im[:, min(k * PPM, im.shape[1] - 1)] = im[:, min(k * PPM, im.shape[1] - 1)] // 2 + 60
    for k in range(0, int(2 * hv) + 1, 2): im[min(k * PPM, im.shape[0] - 1), :] = im[min(k * PPM, im.shape[0] - 1), :] // 2 + 60
Image.fromarray(np.concatenate([vis, clay], 1)).save(sys.argv[2] + "_lab_clay.png")
Image.fromarray(rr).save(sys.argv[2] + "_rough.png")
np.savez_compressed(sys.argv[2] + "_ras.npz", hm=hm.astype(np.float32), fid=fid.astype(np.int32), lab=lab.astype(np.int8), rough=rough.astype(np.float32), sel=sel)
print(lab.shape, "x0", cen[0] - hu, "ztop", cen[2] + hv)
