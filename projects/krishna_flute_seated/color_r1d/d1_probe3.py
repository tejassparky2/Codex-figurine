import sys
sys.path.insert(0, "../color_r1c"); import r
import numpy as np
from scipy import ndimage as ndi
from PIL import Image
d = np.load("work/probe.npz"); rel = d["rel"]; fid = d["fid"]; A = d["A"]; B = d["B"]
z, V, F, L = r.load("work/d0.npz")
ok = fid >= 0; Lim = np.where(ok, L[np.maximum(fid, 0)], -1)
mc = 0.5 * (np.array(r.MI["mouth"]["left_uv"]) * r.SC + np.array(r.MI["mouth"]["right_uv"]) * r.SC)
print("mouth centre ab", mc, "width", np.linalg.norm(np.array(r.MI["mouth"]["left_uv"]) - np.array(r.MI["mouth"]["right_uv"])) * r.SC)
sk = Lim == 0; bk = Lim == 1
lb, k = ndi.label(sk)
# the patch = skin component containing the point just below the mouth centre
Af = np.where(np.isfinite(A), A, 1e9); Bf = np.where(np.isfinite(B), B, 1e9)
j = int(np.argmin(np.abs(np.nanmean(np.where(ok, A, np.nan), 0) - mc[0]))); i = int(np.argmin(np.abs(Bf[:, j] - (mc[1] - 1.0))))
pid = lb[i, j]; patch = lb == pid; print("patch mm2", patch.sum() / 1600, "px", i, j)
np.save("work/patch.npy", patch)
sub = (slice(650, 1150), slice(300, 900))
hp = rel - ndi.gaussian_filter(rel, 1.0 * 40)
tiles = []
for s in (-0.05, 0.0, 0.05):
    im = np.stack([(np.clip((hp + 0.3) / 0.6, 0, 1) * 255).astype(np.uint8)] * 3, -1)
    m = patch & (hp > s); im[m] = (im[m] * 0.5 + np.array([0, 160, 0]) * 0.5).astype(np.uint8)
    e = patch ^ ndi.binary_erosion(patch, iterations=2); im[e] = (255, 0, 0)
    tiles.append(im[sub])
Image.fromarray(np.concatenate(tiles, 1)).save("check/probe_lip.png")
