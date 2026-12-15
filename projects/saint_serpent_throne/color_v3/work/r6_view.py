"""r6: option views with the glue seam drawn in cyan (outer faces within 0.45 mm of the rim of the NEW cut faces).
usage: r6_view.py OUT.jpg TITLE part.npz [part.npz ...]   -> tiles yaw 0, +35, -35, +90, -90, 180 (+ hip close-ups)
also usable as a module: tiles(parts, title) -> list of images"""
import sys
import numpy as np
from scipy.spatial import cKDTree
sys.path.insert(0, "tools"); import rv, pal
CYAN, MAG = 10, 9
def load(paths, seam=True):
    Vs, Fs, Ls = [], [], []; off = 0
    for p in paths:
        z = np.load(p); v = z["v"].astype(float); f = z["f"].astype(np.int64); l = z["l"].astype(np.int64).copy()
        cap = z["cap"].astype(bool); nc = z["newcap"].astype(bool) if "newcap" in z.files else cap
        keep = ~cap                                    # glue faces are inside the assembly
        if seam and nc.any():
            rim = np.intersect1d(np.unique(f[nc]), np.unique(f[~cap]))
            if len(rim):
                c = v[f].mean(1); d = cKDTree(v[rim]).query(c[keep], distance_upper_bound=0.45, workers=-1)[0]
                lk = l[keep]; lk[d < 0.45] = CYAN; l[keep] = lk
        Vs.append(v); Fs.append(f[keep] + off); Ls.append(l[keep]); off += len(v)
    return np.vstack(Vs), np.vstack(Fs), np.concatenate(Ls)
def tiles(paths, title, W=360, extra=True):
    V, F, L = load(paths)
    lk = rv.Look(V, F, L, pal.PREVIEW_HEX); c = (V.min(0) + V.max(0)) / 2; h = 77
    t = [rv.label(lk.shot(c, h, y, 0, W, mode="lit", Hh=int(W * 1.45))[0], f"{title} yaw {y}") for y in (0, 35, -35, 90, -90, 180)]
    if extra:
        t += [rv.label(lk.shot(np.array([s * 40, 0, 57.0]), 20, y, 10, W, mode="lit")[0], f"{title} {'R' if s > 0 else 'L'} hip yaw {y}")
              for s, y in ((1, 35), (1, 90), (-1, -35), (-1, -90))]
    return t
if __name__ == "__main__":
    t = tiles(sys.argv[3:], sys.argv[2]); rv.grid(t, 5).save(sys.argv[1], quality=85); print("wrote", sys.argv[1])
