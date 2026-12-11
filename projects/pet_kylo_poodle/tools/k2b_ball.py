"""Kylo: grow the eyeball patch (work/ball.npy, dihedral < 4 deg) to the whole sculpted opening.  Face frame as in
k3p.  Per eye: convex hull of the patch in the face frame = the opening; a degree-4 depth surface fitted to the
patch = the eyeball; add faces whose centroid is inside the hull, front-facing and within TOL of the surface; keep
the component connected to the patch; fill holes.  -> work/ball2.npy, work/ball2_check.png"""
import sys, json, numpy as np
from matplotlib.path import Path
from scipy.spatial import ConvexHull
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
sys.path.insert(0, r"C:/Users/tejas/Documents/figurines/scripts"); import meshops
TOL = 0.20
z = np.load("intake/mesh.npz"); V = z["v"].astype(float); F = z["f"].astype(np.int64)
ball = np.load("work/ball.npy"); E = json.load(open("work/eyes.json")); names = ["viewer_left", "viewer_right"]
nrm, area = meshops.face_normals_areas(V, F); C = V[F].mean(1)
ic = np.array([E[n]["iris_c"] for n in names]); own = np.argmin(np.linalg.norm(C[:, None] - ic[None], axis=2), 1)
cen = np.array([(area[ball & (own == k), None] * C[ball & (own == k)]).sum(0) / area[ball & (own == k)].sum() for k in range(2)])
fwd = np.array(E[names[0]]["axis"]) + np.array(E[names[1]]["axis"]); fwd /= np.linalg.norm(fwd)
rgt = cen[1] - cen[0]; rgt -= fwd * (rgt @ fwd); rgt /= np.linalg.norm(rgt); up = np.cross(fwd, rgt); up = up if up[2] > 0 else -up
o = cen.mean(0)
def XYD(P): d = P - o; return np.c_[d @ rgt, d @ up, d @ fwd]
def design(q, c):
    x, y = (q[:, 0] - c[0]) / 5, (q[:, 1] - c[1]) / 5
    return np.stack([x ** i * y ** j for i in range(5) for j in range(5 - i)], 1)
new = ball.copy()
ei, ej, _ = meshops.face_adjacency(F, len(V))
for k, n in enumerate(names):
    b = ball & (own == k)
    qv = XYD(V[np.unique(F[b].ravel())])
    c = qv[:, :2].mean(0)
    coef = np.linalg.lstsq(design(qv, c), qv[:, 2], rcond=None)[0]
    res = qv[:, 2] - design(qv, c) @ coef
    hull = ConvexHull(qv[:, :2]); path = Path(qv[hull.vertices, :2])
    cand = (own == k) & (np.linalg.norm(C - cen[k], axis=1) < 8) & (nrm @ fwd > 0.0)
    qc = XYD(C[cand]); inside = path.contains_points(qc[:, :2])
    # all three vertices on the eyeball surface
    vv = XYD(V[F[cand]].reshape(-1, 3)); dev = np.abs(vv[:, 2] - design(vv, c) @ coef).reshape(-1, 3).max(1)
    add = np.where(cand)[0][inside & (dev < TOL)]
    m = b.copy(); m[add] = True
    # component(s) touching the original patch
    keep = m[ei] & m[ej]
    _, cid = connected_components(coo_matrix((np.ones(keep.sum()), (ei[keep], ej[keep])), shape=(len(F), len(F))), directed=False)
    good = np.unique(cid[b]); m &= np.isin(cid, good)
    print(n, "fit residual (patch) p95 %.3f mm; patch %.1f mm2 -> %.1f mm2 (+%d faces)" % (np.percentile(np.abs(res), 95), area[b].sum(), area[m].sum(), int(m.sum() - b.sum())))
    new |= m
# fill holes: non-ball components enclosed by ball (small, < 1 mm2)
nb = ~new; keep = nb[ei] & nb[ej]
_, cid = connected_components(coo_matrix((np.ones(keep.sum()), (ei[keep], ej[keep])), shape=(len(F), len(F))), directed=False)
ca = np.bincount(cid[nb], area[nb], minlength=cid.max() + 1)
small = nb & (ca[cid] < 1.0); new |= small; print("holes filled", int(small.sum()))
np.save("work/ball2.npy", new)
