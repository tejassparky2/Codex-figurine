"""Ear flaps of the bust bride: skin < 3.2 mm thick (ray through the mesh along -normal).  Left from b4 (before any earring
strengthening), right from b14.  Saves ear_check/flap_left.npy, flap_right.npy (points) for a8_copy_jhumka.py."""
import numpy as np, trimesh
W = "projects/couple_bust_glasses_saree/ready/"
def thin(path, C0, r=9):
    b = np.load(W + path); v, f, l = b["v"], b["f"], b["l"]; g = b["brush_gold"].astype(bool); c = v[f].mean(1)
    k = np.flatnonzero((l == 0) & ~g & (np.linalg.norm(c - C0, axis=1) < r)); sub = np.flatnonzero(np.linalg.norm(c - C0, axis=1) < r + 6)
    T = trimesh.Trimesh(v, f[sub], process=False); n = np.cross(v[f[k, 1]] - v[f[k, 0]], v[f[k, 2]] - v[f[k, 0]]); n /= np.linalg.norm(n, axis=1)[:, None]
    o = c[k] - n * 0.02; loc, ri, _ = T.ray.intersects_location(o, -n, multiple_hits=False); d = np.full(len(k), 99.); d[ri] = np.linalg.norm(loc - o[ri], axis=1)
    return c[k][d < 3.2]
L = thin("work/b4.npz", np.array([31.4, -21.5, 84.])); R = thin("work/b14.npz", np.array([17.5, 1.0, 84.]))
np.save(W + "ear_check/flap_left.npy", L); np.save(W + "ear_check/flap_right.npy", R)
for n, p in (("left", L), ("right", R)): print(n, len(p), "lobe tip", p[np.argmin(p[:, 2])].round(2), "z", p[:, 2].min().round(1), p[:, 2].max().round(1))
