"""s6: printability of the face marks at 150 mm (coordinator 2026-12-14): per component of white / orange / black on the
head and neck front: area, mean stroke width 2A/P (strips), and the min width = 2 x max inscribed radius of the
front-projected shape at 40 px/mm (distance transform), p10 of the medial-axis width. Bar: >= ~0.8 mm wide,
islands >= 0.5 mm2. usage: s6_marks.py [clean_saint.npz]"""
import sys, json
import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from scipy import ndimage
from skimage.morphology import skeletonize
from skimage.draw import polygon
sys.path[:0] = ["../../../../scripts"]; import meshops, pal
z = np.load(sys.argv[1] if len(sys.argv) > 1 else "clean_saint.npz"); V, F, L = z["v"], z["f"].astype(np.int64), z["l"].astype(int)
c = V[F].mean(1); A = meshops.face_areas(V, F); nrm, _ = meshops.face_normals_areas(V, F)
fa, fb, ev = meshops.face_adjacency(F, len(V)); EL = np.linalg.norm(V[ev[:, 0]] - V[ev[:, 1]], axis=1)
zone = (c[:, 2] > 92) & (c[:, 1] < 6) & (np.abs(c[:, 0]) < 16)
out = []
PPM = 40
for k in (pal.WHITE, pal.ORANGE, pal.BLACK):
    m = (L == k) & zone
    s = m[fa] & m[fb]
    nc, cp = connected_components(coo_matrix((np.ones(s.sum()), (fa[s], fb[s])), shape=(len(F), len(F))), directed=False)
    cp = np.where(m, cp, -1); a = np.bincount(cp[cp >= 0], weights=A[cp >= 0], minlength=nc)
    bd = np.zeros(nc)
    for x, y in ((fa, fb), (fb, fa)):
        kk = (cp[x] >= 0) & (cp[x] != cp[y]); np.add.at(bd, cp[x][kk], EL[kk])
    for j in np.flatnonzero(a > 0.02):
        mm = cp == j; p = c[mm]
        if p[:, 1].mean() > 4 and k != pal.BLACK: continue
        # front projection (x, z) raster of the faces
        T = V[F[mm]][:, :, [0, 2]]; x0, z0 = T[:, :, 0].min() - 1, T[:, :, 1].min() - 1
        W = int((T[:, :, 0].max() - x0 + 1) * PPM) + 2; Hh = int((T[:, :, 1].max() - z0 + 1) * PPM) + 2
        img = np.zeros((Hh, W), bool)
        for t in T:
            rr, cc = polygon((t[:, 1] - z0) * PPM, (t[:, 0] - x0) * PPM, img.shape); img[rr, cc] = True
        img = ndimage.binary_closing(img, iterations=1)
        dt = ndimage.distance_transform_edt(img) / PPM
        sk = skeletonize(img); wsk = 2 * dt[sk]
        out.append({"label": pal.NAMES[k], "area_mm2": round(float(a[j]), 2), "centre": [round(float(v), 1) for v in p.mean(0)],
                    "mean_width_2A_P_mm": round(float(2 * a[j] / max(bd[j], 1e-9)), 2),
                    "max_width_mm": round(float(2 * dt.max()), 2),
                    "skeleton_width_p10_mm": round(float(np.percentile(wsk, 10)), 2) if len(wsk) else None,
                    "skeleton_width_median_mm": round(float(np.median(wsk)), 2) if len(wsk) else None})
out.sort(key=lambda r: (r["label"], -r["area_mm2"]))
for r in out: print(json.dumps(r))
json.dump(out, open("s6_marks.json", "w"), indent=1)
