"""r1b T0: clay ROUGHNESS map of the face (strand relief of hair / brows / beard / lashes; Tripo skin is smooth):
R = gauss(|H - gauss(H, S1)|, S2).  -> work/face_rough.npz, check/face_rough.png (R | r1 labels)"""
import sys, os
sys.path.insert(0, __file__.replace("\\", "/").rsplit("/", 1)[0])
import numpy as np, r
from scipy import ndimage as ndi
from PIL import Image
S1 = float(os.environ.get("S1", 0.12)); S2 = float(os.environ.get("S2", 0.25))
d = dict(np.load(r.WB / "face_relief.npz")); H = d["h"]; ok = d["fid"] >= 0; PPM = 40
Hf = np.where(ok, H, np.nan)
# fill nan by nearest for filtering
idx = ndi.distance_transform_edt(~ok, return_distances=False, return_indices=True)
Hn = Hf[tuple(idx)]
hp = np.abs(Hn - ndi.gaussian_filter(Hn, S1 * PPM))
R = ndi.gaussian_filter(hp, S2 * PPM); R[~ok] = 0
# depth jumps (occlusion edges) are not strands
gy, gx = np.gradient(ndi.gaussian_filter(Hn, 1.0)); jump = np.hypot(gx, gy) * PPM > 2.5
R[ndi.binary_dilation(jump, iterations=6)] = 0
np.savez_compressed(r.WB / "face_rough.npz", R=R, ok=ok)
print("R p50/90/99 skin-ish", np.percentile(R[ok], [50, 75, 90, 99]))
im = (np.clip(R / np.percentile(R[ok], 97), 0, 1) * 255).astype(np.uint8)
lab = np.array(Image.open(r.CK / "face_relief.png"))[:, 1200:]
Image.fromarray(np.concatenate([np.stack([im] * 3, -1), lab], 1)).save(r.CK / "face_rough.png")
