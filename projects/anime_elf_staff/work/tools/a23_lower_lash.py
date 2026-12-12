"""Lower lash line: paint the inner part of each eye's thin lower black line white, keeping the SAME kept length on
both eyes (owner 2026-12-12: "remove the black lashes replace it with white after the line i marked", "Both lower eyes
lashes should be same length").  Front face-frame camera 1800x900 (half 13 mm); owner marks at pixel x 490 (eye_L
image-left) and 1215 (eye_R).  usage: a23_lower_lash.py src.npz dst.npz [--keep MM]"""
import sys, json, numpy as np
sys.path.insert(0, "tools"); import rv
from scipy import ndimage as ndi
from skimage.morphology import skeletonize, disk, binary_opening
J = json.load(open("a3_color.json"))["face_frame"]; o, eu, ev, en = (np.array(J[k], float) for k in ("o", "right", "up", "normal"))
Y0 = float(np.degrees(np.arctan2(-en[0], -en[1]))); p = o - 0.4 * ev
src, dst = sys.argv[1:3]; keep_mm = float(sys.argv[sys.argv.index("--keep") + 1]) if "--keep" in sys.argv else None
z = dict(np.load(src)); V = z["v"].astype(float); F = z["f"]; L = z["l"].copy(); C = V[F].mean(1)
lk = rv.Look(z["v"], F, L.astype(np.int16)); cam = rv.cam_at(p, 13.0, Y0, 0, 1800, 900)
ids = np.asarray(lk.ids(p, 13.0, Y0, 0, 1800, Hh=900)[0]); ok = ids >= 0
lab = np.full(ids.shape, -1); lab[ok] = L[ids[ok]]
B = lab == 1
zb = np.full(ids.shape, np.inf); zb[ok] = cam.project(C[ids[ok]])[:, 2]
thick = ndi.binary_dilation(binary_opening(B, disk(9)), disk(3))
thin = B & ~thick
yy, xx = np.mgrid[0:900, 0:1800]
mmpx = 26.0 / 900
EYES = {"L": dict(c=(615, 440), box=(380, 700, 470, 640), cut=490), "R": dict(c=(1185, 465), box=(1090, 1340, 520, 640), cut=1215)}
white = np.zeros_like(B); info = {}
for k, e in EYES.items():
    x0, x1, y0, y1 = e["box"]; cx, cy = e["c"]
    m = thin & (xx >= x0) & (xx <= x1) & (yy >= y0) & (yy <= y1) & ((xx - cx) ** 2 + (yy - cy) ** 2 > 118 ** 2)
    lb, n = ndi.label(m); sizes = ndi.sum(m, lb, range(1, n + 1)); comp = lb == (1 + int(np.argmax(sizes)))
    sk = skeletonize(comp); sy, sx = np.nonzero(sk)
    # order the skeleton from the inner tip (closest to the nose = max x for L, min x for R)
    tip = np.argmax(sx) if k == "L" else np.argmin(sx)
    from scipy.sparse.csgraph import dijkstra
    from scipy.sparse import coo_matrix
    idx = -np.ones(sk.shape, int); idx[sy, sx] = np.arange(len(sx)); I, Jn, W = [], [], []
    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1):
            if dy == dx == 0: continue
            ny, nx = sy + dy, sx + dx; v = (ny >= 0) & (ny < 900) & (nx >= 0) & (nx < 1800)
            j = np.full(len(sx), -1); j[v] = idx[ny[v], nx[v]]; g = j >= 0
            I += list(np.flatnonzero(g)); Jn += list(j[g]); W += [np.hypot(dx, dy)] * int(g.sum())
    G = coo_matrix((W, (I, Jn)), shape=(len(sx), len(sx))).tocsr(); s = dijkstra(G, indices=tip); fin = np.isfinite(s)
    Lt = s[fin].max(); scut = s[fin][np.argmin(np.abs(sx[fin] - e["cut"]))]
    info[k] = dict(sx=sx[fin], sy=sy[fin], s=s[fin], Lt=Lt, scut=scut, comp=comp)
    print(f"eye {k}: thin lower line {Lt * mmpx:.2f} mm, owner mark at {scut * mmpx:.2f} mm from the inner tip -> kept {(Lt - scut) * mmpx:.2f} mm")
K = keep_mm / mmpx if keep_mm else np.mean([d["Lt"] - d["scut"] for d in info.values()])
print(f"kept length on both eyes: {K * mmpx:.2f} mm")
for k, d in info.items():
    sstar = d["Lt"] - K; cy_, cx_ = np.nonzero(d["comp"])
    from scipy.spatial import cKDTree
    near = cKDTree(np.c_[d["sx"], d["sy"]]).query(np.c_[cx_, cy_])[1]
    w = d["s"][near] < sstar; white[cy_[w], cx_[w]] = True
white = ndi.binary_dilation(white, disk(3)) & B & ~thick
# every black face (visible or hidden by a few microns) whose centroid projects into the white mask at the visible depth
cand = np.flatnonzero(L == 1); P = cam.project(C[cand]); px = np.round(P[:, 0]).astype(int); py = np.round(P[:, 1]).astype(int)
v = (px >= 0) & (px < 1800) & (py >= 0) & (py < 900); cand, px, py, dz = cand[v], px[v], py[v], P[v, 2]
sel = cand[white[py, px] & (np.abs(dz - zb[py, px]) < 0.2)]
sel = np.union1d(sel, ids[white & ok])
sel = sel[L[sel] == 1]; L[sel] = 2
A = V[F[sel]]; area = 0.5 * np.linalg.norm(np.cross(A[:, 1] - A[:, 0], A[:, 2] - A[:, 0]), axis=1).sum()
print(f"black -> white: {len(sel)} faces, {area:.2f} mm2"); z["l"] = L; np.savez(dst, **z)
