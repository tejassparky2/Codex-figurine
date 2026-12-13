"""r1b: clay masks in the face grid (40 px/mm, centre (0,-3), half 15) from the strand ROUGHNESS of the clay:
R = gauss(|H - gauss(H, 0.12)|, S2) (Tripo skin is smooth; brows / beard / moustache / lashes are strand relief).
hand = pixels whose depth is > 1.5 mm in front of the mirrored face (the fist on the image-left jaw).
-> work/masks.npz (R, hand, beard, brows, a, b) + check/masks.png"""
import sys, os
sys.path.insert(0, __file__.replace("\\", "/").rsplit("/", 1)[0])
import numpy as np, r
from scipy import ndimage as ndi
from PIL import Image
S2 = float(os.environ.get("S2", 0.4)); TB = float(os.environ.get("TB", 0.016)); TW = float(os.environ.get("TW", 0.02))
PPM = 40
d = dict(np.load(r.WB / "face_relief.npz")); H = d["h"]; fid = d["fid"]; ok = fid >= 0; A = d["a"]; B = d["b"]
idx = ndi.distance_transform_edt(~ok, return_distances=False, return_indices=True)
Hn = np.where(ok, H, np.nan)[tuple(idx)]
hp = np.abs(Hn - ndi.gaussian_filter(Hn, 0.12 * PPM))
gy, gx = np.gradient(ndi.gaussian_filter(Hn, 1.0)); jump = np.hypot(gx, gy) * PPM > 6
hp[ndi.binary_dilation(jump, iterations=2)] = 0
R = ndi.gaussian_filter(hp, S2 * PPM); R[~ok] = 0
# hand: depth vs the mirrored face (a -> -a)
Hm = Hn[:, ::-1]
hand = ok & (np.nanmean(A, 0)[None, :] < -4) & (Hn - Hm > 1.5) & (B < -3)
hand = ndi.binary_opening(hand, iterations=4); hand = ndi.binary_dilation(hand, iterations=int(0.3 * PPM))
z, V, F, L = r.load(r.R1 / "work/krishna_r1.npz")
Lim = np.where(ok, L[np.maximum(fid, 0)], -1)
mi = r.MI; sc = r.SC
mL = np.array(mi["mouth"]["left_uv"]) * sc; mR = np.array(mi["mouth"]["right_uv"]) * sc
nose_b = float(np.array(mi.get("nose", {}).get("tip_uv", [0, -6.5]))[1] * sc) if "nose" in mi else -6.5
print("mouth", mL, mR, "nose", nose_b)
np.savez_compressed(r.WB / "masks_raw.npz", R=R, hand=hand, A=A, B=B, ok=ok, Lim=Lim)
im = (np.clip(R / 0.05, 0, 1) * 255).astype(np.uint8)
rgb = np.stack([im] * 3, -1); rgb[hand] = (rgb[hand] * 0.5 + np.array([0, 0, 120])).astype(np.uint8)
t = R > TB; rgb2 = np.zeros_like(rgb); rgb2[t] = (255, 255, 255); rgb2[t & (Lim == 1)] = (255, 80, 80); rgb2[~t & (Lim == 1)] = (60, 60, 200)
Image.fromarray(np.concatenate([rgb, rgb2], 1)).save(r.CK / "masks_raw.png")
