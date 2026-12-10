"""A5 circle 4 (cuff): segment the cuff by its sculpt. relief (couple_green_saree relief.py, band-pass height above a
Laplacian-smoothed copy) on faces within RZ mm of the cuff; grooves = relief < -G; connected components of the rest;
debug render of components + relief.  usage (cwd work/): a5_cuff_seg.py in.npz [G ITERS]"""
import sys, json, numpy as np
sys.path.insert(0, __file__.replace("\\", "/").rsplit("/", 1)[0]); import rv
sys.path.insert(0, r"C:/Users/tejas/Documents/figurines/projects/couple_green_saree/color_r1/work"); import relief as RL
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
IN = sys.argv[1]; G = float(sys.argv[2]) if len(sys.argv) > 2 else 0.05; IT = int(sys.argv[3]) if len(sys.argv) > 3 else 30
RZ = 9.0
z = np.load(IN); V = z["v"].astype(float); F = z["f"].astype(np.int64); L = z["l"].astype(np.int16)
P = np.array(json.load(open("a5_points.json"))["cuff"]["p"])
c = V[F].mean(1); zone = np.linalg.norm(c - P, axis=1) < RZ
out = RL.relief(V, F, zone, IT)
rel = out[0] if isinstance(out, tuple) else out
fr = np.nanmean(rel[F], 1)
groove = zone & (fr < -G)
keep = zone & ~groove
ids = np.flatnonzero(keep); n = len(ids)
vf = coo_matrix((np.ones(3 * n), (F[ids].ravel(), np.repeat(np.arange(n), 3))), shape=(len(V), n)).tocsr()
_, cl = connected_components(vf.T @ vf, directed=False)
ar = np.linalg.norm(np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]), axis=1) / 2
a = np.bincount(cl, ar[ids]); order = np.argsort(-a)
print("components", len(a), "top areas", a[order[:15]].round(1).tolist())
comp = np.full(len(F), -1); comp[ids] = cl
np.savez("a5_cuff_seg.npz", comp=comp, fr=fr, zone=zone, groove=groove)
# debug: colour top components 7..10 + 0..5 cycling
DL = np.full(len(F), 6, np.int16)
pal = [7, 8, 9, 10, 3, 5, 0, 1]
for r_, k in enumerate(order[:24]):
    DL[ids[cl == k]] = pal[r_ % len(pal)]
DL[groove] = 1; DL[~zone] = L[~zone]
lk = rv.Look(V, F, DL)
t = []
for y in (-10, -60, 40):
    t.append(rv.label(lk.shot(P, 7, yaw=y, W=520, mode="flat")[0], f"seg y{y}"))
L2 = L.copy(); L2[L2 == 5] = 3; lk.set_labels(L2)
t.append(rv.label(lk.shot(P, 7, yaw=-10, W=520, mode="flat")[0], "A4 y-10"))
rv.grid(t, 4).save("renders/a5dbg_cuff_seg.png")
info = [dict(rank=r_, comp=int(k), mm2=round(float(a[k]), 2), labs={int(q): round(float(ar[ids[cl == k]][L[ids[cl == k]] == q].sum()), 1) for q in np.unique(L[ids[cl == k]])}) for r_, k in enumerate(order[:24])]
json.dump(info, open("a5_cuff_seg.json", "w"), indent=0)
for d in info: print(d)
