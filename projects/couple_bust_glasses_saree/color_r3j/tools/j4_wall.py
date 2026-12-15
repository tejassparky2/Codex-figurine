"""hair-wall faces of qa/face_gate (face_features.wall_faces) drawn on the clay crease map in her face frame. usage: IN OUT win ppm"""
import sys, json
from pathlib import Path
import numpy as np
from scipy import ndimage as ndi
from scipy.spatial import cKDTree
from PIL import Image, ImageDraw
sys.path.insert(0, str(Path(__file__).parent)); import j1_probe as j
V, F, L = j.load(sys.argv[1]); win = [float(t) for t in sys.argv[3].split(",")]; ppm = int(sys.argv[4])
C = V[F].mean(1); n = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); A = .5 * np.linalg.norm(n, axis=1)
cam = j.cam_of("bride"); o, R, U = (np.asarray(cam[k], float) for k in ("origin", "right", "up")); q = C - o
m = np.flatnonzero((np.abs(q @ R - .5 * (win[0] + win[1])) < 9) & (np.abs(q @ U - .5 * (win[2] + win[3])) < 10) & (q @ np.asarray(cam["normal"]) > -8)); t = cKDTree(C[m])
sk = m[L[m] == 0]; hd = cKDTree(C[m[L[m] == 1]]).query(C[sk], workers=-1)[0]; sk = sk[hd < 1.2]
# 1.2 mm-smoothed normals: area normals binned in 0.15 mm voxels, then summed over the voxels within 1.2 mm
vk = np.floor(C[m] / .15).astype(np.int64); _, vi = np.unique(vk, axis=0, return_inverse=True); vi = vi.ravel(); nv = vi.max() + 1
vn = np.stack([np.bincount(vi, n[m, a], nv) for a in range(3)], 1); vc = np.stack([np.bincount(vi, C[m, a], nv) for a in range(3)], 1) / np.bincount(vi, minlength=nv)[:, None]
svo = vi[np.searchsorted(m, sk)]; uq, iv = np.unique(svo, return_inverse=True); nn = cKDTree(vc).query_ball_point(vc[uq], 1.2, workers=-1)
sm = np.array([vn[x].sum(0) for x in nn])[iv]; sm /= np.linalg.norm(sm, axis=1, keepdims=True)
nu = n[sk] / np.maximum(np.linalg.norm(n[sk], axis=1, keepdims=True), 1e-12); dev = np.degrees(np.arccos(np.clip((sm * nu).sum(1), -1, 1)))
w = np.zeros(len(F), bool); w[sk[dev > 18]] = True; print("wall-like skin mm2 (no connectivity)", A[w].sum().round(3))
hm, fid, lab, vis, clay = j.probe(V, F, L, cam, win, ppm); ok = np.isfinite(hm); _, ind = ndi.distance_transform_edt(~ok, return_indices=True); h = hm[ind[0], ind[1]]
g = np.clip(128 - ndi.gaussian_laplace(h, .06 * ppm) * ppm * ppm * 10, 0, 255).astype(np.uint8); im = np.stack([g] * 3, -1)
a = im.copy(); W = w[np.maximum(fid, 0)] & (fid >= 0); a[W] = (.4 * a[W] + .6 * np.array([60, 120, 255])).astype(np.uint8)
for im_ in (a, im):
    e = lab == 1; im_[e & ~ndi.binary_erosion(e)] = (255, 40, 40)
out = []
for x in (vis, a, im):
    p = Image.fromarray(x); d = ImageDraw.Draw(p)
    for s in np.arange(np.ceil(win[0]), win[1]): d.line([((s - win[0]) * ppm, 0), ((s - win[0]) * ppm, p.height)], fill=(150, 150, 220)); d.text(((s - win[0]) * ppm + 2, 2), f"{s:g}", fill=(0, 0, 255))
    for s in np.arange(np.ceil(win[2]), win[3]): d.line([(0, (win[3] - s) * ppm), (p.width, (win[3] - s) * ppm)], fill=(150, 150, 220)); d.text((2, (win[3] - s) * ppm), f"{s:g}", fill=(0, 0, 255))
    out.append(p)
O = Image.new("RGB", (sum(p.width for p in out), out[0].height)); x = 0
for p in out: O.paste(p, (x, 0)); x += p.width
O.save(sys.argv[2]); print(O.size)
