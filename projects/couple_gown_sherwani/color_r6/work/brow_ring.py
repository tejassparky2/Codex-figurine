"""prototype: brow outline = region enclosed by the foot crease ring"""
import sys, numpy as np, cv2
from pathlib import Path
from scipy import ndimage as ndi
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import r6, hmap
from s_brows2 import BROWS, PPM
out = []
for part in ("bride", "groom"):
    d = r6.load(Path(f"work/st_b56/{part}.npz")); V, F, L = d["v"], d["f"], d["l"]; cen = V[F].mean(1); N, ar = r6.normals(V, F)
    fixed = r6.design_fixed(V, F, d["protect"], 0.4, cen)
    for nm, (p, c, rb, half) in BROWS.items():
        if p != part: continue
        sel = r6.ball(V, F, c, half * 2.2, cen)
        near = r6.ball(V, F, c, rb, cen) & (L == r6.BLACK) & ~fixed
        n = (N[near] * ar[near, None]).sum(0); n /= np.linalg.norm(n)
        pr = hmap.Proj(V, F, c, n, [0, 0, 1], half, PPM, sel)
        ok = pr.ids >= 0; fid = np.maximum(pr.ids, 0); seed = ok & near[fid]
        cr = hmap.crease(pr.H, PPM, 0.04); cr = cv2.GaussianBlur(np.clip(np.nan_to_num(cr), 0, 10).astype(np.float32), (0, 0), 1.5)
        np.save(f"work/ring_{nm}_cr.npy", cr); np.save(f"work/ring_{nm}_seed.npy", seed)
        row = []
        for thr in (0.5, 1.0, 2.0):
            R = cr > thr
            fh = ndi.binary_fill_holes(R | ~ok)
            lb, k = ndi.label(fh & ok)
            core = ndi.binary_erosion(seed, iterations=10)
            ov = ndi.sum(core, lb, range(1, k + 1)); j = 1 + int(np.argmax(ov))
            comp = lb == j
            print(nm, thr, "fill comp mm2", round(comp.sum() / PPM**2, 2), "seed mm2", round(seed.sum() / PPM**2, 2))
            im = hmap.vis(cr, 0, 4); hmap.contour(im, seed, (255, 120, 0)); hmap.contour(im, comp, (0, 0, 255))
            row.append(cv2.resize(im, (400, 400)))
        out.append(np.concatenate(row, 1))
cv2.imwrite("work/q_ring.jpg", np.concatenate(out, 0))
