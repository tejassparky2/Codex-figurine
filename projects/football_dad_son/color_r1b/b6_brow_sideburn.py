"""color_r1b b6 (coordinator MID3, owner r1b "all hairs ... follow clay"): RAISE the dad's brow and sideburn clay under
the black, same method as the soul patch (b1): a plateau along the vertex normal over exactly the black shape, smoothstep
falloff over 0.3 mm inside the black edge (the black | skin edge = foot of the new clay step), gentle strand grooves
along the hair direction.  Vertex moves only (watertight, manifold).
Face frame = color_r1/work/frames.json person1 (a right, b up, h toward the viewer; intake coordinates).
BROWS: the two dad black components with b 1.5..4 and |a| 3..11 (approved shapes, paint unchanged).  Raise RAISE mm,
  grooves 0.04 mm x cos(2 pi b / 0.4 mm) (hair runs along a).
SIDEBURNS / TEMPLE HAIR: the hair cap was painted flat on smooth clay in front of the ears.  Region = hair-cap faces
  within 5 mm of the cap's FRONT black|skin edge (edge faces with h > -14, b -5..14, |a| > 6), b -5..13.  First C5 csmooth
  (sigma 0.3) along that edge, then the raise: full RAISE from 0.3 mm inside the edge; the inner side (3..5 mm from the
  edge, inside the black) and the top (b 11..13, into the sculpted hair) fade to 0 so no step shows inside the black.
  Grooves 0.05 mm x cos(2 pi h / 0.5 mm) (hair runs down).
usage: b6_brow_sideburn.py in_turned.npz out.npz [raise=0.3] [groove_side=0.03] [groove_brow=0.03]"""
import sys, json, time
sys.path.insert(0, "projects/football_dad_son/color_r1"); sys.path.insert(0, "projects/football_dad_son/color_r1/face")
sys.path.insert(1, "projects/couple_gown_sherwani/color_r7"); sys.path.insert(2, "scripts")
import numpy as np, job, ffcam, csmooth, meshops
from scipy.sparse.csgraph import connected_components
from scipy.sparse import coo_matrix
from scipy.spatial import cKDTree

t0 = time.time()
z = dict(np.load(sys.argv[1])); RAISE = float(sys.argv[3]) if len(sys.argv) > 3 else 0.3
GS = float(sys.argv[4]) if len(sys.argv) > 4 else 0.03; GB = float(sys.argv[5]) if len(sys.argv) > 5 else 0.03
t = np.radians(-15.0); c_, s_ = np.cos(t), np.sin(t); Rz = np.array([[c_, s_, 0], [-s_, c_, 0], [0, 0, 1]])
toI = lambda X: X @ Rz.T + np.array([0, 0, 1.0])          # noqa
fromI = lambda X: (X - np.array([0, 0, 1.0])) @ Rz         # noqa
o, eu, ev, en, _ = ffcam.frame("person1")
info = {}


def frame(V, F):
    X = toI(V.astype(float)); c = X[F].mean(1); q = c - o
    return X, c, q @ eu, q @ ev, q @ en


def ss(x):
    x = np.clip(x, 0, 1); return x * x * (3 - 2 * x)


# ---------------- 1 csmooth the sideburn front edge ----------------
V = z["v"]; F = z["f"].astype(np.int64); L = z["l"].astype(np.int64); P = z["person"].astype(np.int64); nf0 = len(F)
X, c, a, b, h = frame(V, F)
cap = (P == 0) & (L == job.BLACK) & (np.linalg.norm(c - o, axis=1) < 32)
fa, fb, _ = meshops.face_adjacency(F, len(X))
s = cap[fa] & cap[fb]
n, comp = connected_components(coo_matrix((np.ones(s.sum()), (fa[s], fb[s])), shape=(nf0, nf0)), directed=False)
_, A = meshops.face_normals_areas(X, F)
ar = np.bincount(comp[cap], A[cap], n)
main = cap & (comp == np.argmax(ar))


def front_edge(L, P, main, a, b, h, fa, fb):
    bd = (main[fa] & (L[fb] == job.SKIN) & (P[fb] == 0)) | (main[fb] & (L[fa] == job.SKIN) & (P[fa] == 0))
    bf = np.unique(np.r_[fa[bd], fb[bd]])
    return bf[(h[bf] > -14) & (b[bf] > -5) & (b[bf] < 14) & (np.abs(a[bf]) > 6)]


bf = front_edge(L, P, main, a, b, h, fa, fb)
d_, _ = cKDTree(c[bf]).query(c, k=1, distance_upper_bound=2.0)
may = (P == 0) & np.isin(L, [job.SKIN, job.BLACK]) & (d_ < 1.0) & (b > -5) & (b < 13)
d = dict(v=V.astype(float), f=F, l=L, cap=z["cap"].astype(bool) if "cap" in z else np.zeros(nf0, bool),
         protect=z["protect"].astype(bool), src=np.arange(nf0))
d, inf = csmooth.smooth_line(d, may, job.BLACK, job.SKIN, sigma=0.3, min_len=2.0, name="dad_sideburn", artefact=0.2,
                             speck=0.05, keep_prot=False, fixed=d["protect"] & ~may)
info["sideburn_csmooth"] = {k: v for k, v in inf.items() if k != "chains"}
src = d["src"]
for k in list(z):
    if k not in ("v", "f", "l", "protect", "cap") and np.ndim(z[k]) >= 1 and len(z[k]) == nf0:
        z[k] = z[k][src]
z.update(v=d["v"].astype(np.float32), f=d["f"].astype(np.int32), l=d["l"].astype(np.uint8), protect=d["protect"])
if "cap" in z:
    z["cap"] = d["cap"]
# ---------------- 2 regions on the new mesh ----------------
V = z["v"]; F = z["f"].astype(np.int64); L = z["l"].astype(np.int64); P = z["person"].astype(np.int64); nf = len(F)
X, c, a, b, h = frame(V, F)
_, A = meshops.face_normals_areas(X, F)
fa, fb, _ = meshops.face_adjacency(F, len(X))
cap = (P == 0) & (L == job.BLACK) & (np.linalg.norm(c - o, axis=1) < 32)
s = cap[fa] & cap[fb]
n, comp = connected_components(coo_matrix((np.ones(s.sum()), (fa[s], fb[s])), shape=(nf, nf)), directed=False)
ar = np.bincount(comp[cap], A[cap], n)
main = cap & (comp == np.argmax(ar))
brow = np.zeros(nf, bool)
for k in np.flatnonzero(ar > 5):
    m = cap & (comp == k)
    if 1.5 < np.median(b[m]) < 4.0 and 3 < abs(np.median(a[m])) < 11:
        brow |= m
bf = front_edge(L, P, main, a, b, h, fa, fb)
dE, _ = cKDTree(c[bf]).query(c, k=1, distance_upper_bound=6.0)
side = main & (dE < 5.0) & (b > -5) & (b < 13)
info["brow_mm2"] = round(float(A[brow].sum()), 2); info["sideburn_region_mm2"] = round(float(A[side].sum()), 2)
# ---------------- 3 raise ----------------
fn = np.cross(X[F[:, 1]] - X[F[:, 0]], X[F[:, 2]] - X[F[:, 0]])
vn = np.zeros_like(X)
for k in range(3):
    np.add.at(vn, F[:, k], fn)
vn /= np.maximum(np.linalg.norm(vn, axis=1, keepdims=True), 1e-12)
qv = X - o; va, vb, vh = qv @ eu, qv @ ev, qv @ en
disp = np.zeros(len(X))
for nm, reg in (("brow", brow), ("side", side)):
    vin = np.zeros(len(X), bool); vin[F[reg].ravel()] = True
    vout = np.zeros(len(X), bool); vout[F[~reg].ravel()] = True
    edge_v = vin & vout
    if nm == "side":       # only the black|skin edge is a step; the inner / top region boundary fades (inside the black)
        vsk = np.zeros(len(X), bool); vsk[F[(L == job.SKIN) & (P == 0)].ravel()] = True
        step_v = edge_v & vsk
    else:
        step_v = edge_v
    ds, _ = cKDTree(X[step_v]).query(X, k=1, distance_upper_bound=8.0)
    w = ss(ds / 0.3)
    if nm == "side":
        dE_v, _ = cKDTree(X[step_v]).query(X, k=1, distance_upper_bound=8.0)
        w = w * ss((5.0 - dE_v) / 2.0) * ss((13.0 - vb) / 2.0)
        gro = GS * np.cos(2 * np.pi * vh / 0.6)
    else:
        gro = GB * np.cos(2 * np.pi * vb / 0.45)
    w = np.where(vin & ~edge_v, w, 0.0)
    dd = w * (RAISE + gro * ss(ds / 0.5))
    disp = np.maximum(disp, dd)
    info[f"{nm}_vertices_raised"] = int((dd > 1e-4).sum())
# v2 (hair6 v1: 0.05 mm grooves on the coarse cap triangles read as crumpled facets): the displacement field is
# Laplacian-smoothed 6x over the raised vertices (step-edge vertices stay 0)
from scipy.sparse import diags
E = np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]); E = np.concatenate([E, E[:, ::-1]])
Adj = coo_matrix((np.ones(len(E)), (E[:, 0], E[:, 1])), shape=(len(X), len(X))).tocsr(); Adj.data[:] = 1
Wm = diags(1 / np.maximum(np.asarray(Adj.sum(1)).ravel(), 1)) @ Adj
ridx = np.flatnonzero(disp > 1e-4)
for _ in range(6):
    disp[ridx] = 0.5 * disp[ridx] + 0.5 * (Wm @ disp)[ridx]
# side region: interior-boundary vertices (black|black) also move (the fade makes them ~0 at the 5 mm / b 13 limit)
X1 = X + vn * disp[:, None]
# self-intersection proxy: moved vertices vs nearby static faces
moved = disp > 1e-6
fst = ~moved[F].any(1) & (np.linalg.norm(c - o, axis=1) < 34)
Fs = F[fst]; cen = X1[Fs].mean(1)
fnn = np.cross(X1[Fs[:, 1]] - X1[Fs[:, 0]], X1[Fs[:, 2]] - X1[Fs[:, 0]]); fnn /= np.maximum(np.linalg.norm(fnn, axis=1, keepdims=True), 1e-12)
dist, j = cKDTree(cen).query(X1[moved], k=1)
sd = ((X1[moved] - cen[j]) * fnn[j]).sum(1)
info["risky_vertices"] = int(((dist < 0.25) & (sd < -0.02)).sum())
info["raise_mm"] = RAISE; info["disp_max"] = round(float(disp.max()), 3)
z["v"] = fromI(X1).astype(np.float32)
np.savez(sys.argv[2], **z)
info["faces"] = int(nf); info["seconds"] = round(time.time() - t0, 1)
print(json.dumps(info, default=str)); json.dump(info, open(sys.argv[2].replace(".npz", ".json"), "w"), indent=1, default=str)
