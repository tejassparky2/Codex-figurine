"""Kylo s3: smooth eye edges. Refine the eyeballs (decal_refine.refine, 1 level, conforming), then conforming cuts
(pipeline/conforming_cut.split) along: iris circle, catchlight circle (both round along the eye axis), and the rim's
outer edge (RIM mm from the eyeball boundary). Catchlight at +0.42R right / +0.42R up as seen from the front
(art: upper right in both eyes; RULES 4.9), radius 0.30 R.  in work/lab_s2.npy + work/eyes.json -> work/final_s3.npz"""
import json, sys, numpy as np
from scipy.spatial import cKDTree
sys.path.insert(0, r"C:/Users/tejas/Documents/figurines/scripts"); sys.path.insert(0, r"C:/Users/tejas/Documents/figurines")
import decal_refine, meshops
from pipeline import conforming_cut as CC
RIM = 0.5
INNER = 0.3
IRIS_SCALE = 0.9      # texture iris area includes the dark rim; art shows a white crescent in both eyes
z = np.load("intake/mesh.npz"); V = z["v"].astype(float); F = z["f"].astype(np.int64)
lab = np.load("work/lab_s2.npy").astype(np.int64); E = json.load(open("work/eyes.json"))
C = V[F].mean(1)
RIGHT = np.array([-1.0, 0, 0]); UP = np.array([0, 0, 1.0])     # screen right = -x (front camera at -y)
eyes = []
for name, e in E.items():
    nax = np.array(e["axis"]); ic = np.array(e["iris_c"]); ir = e["iris_r"] * IRIS_SCALE
    def proj(t): t = t - nax * (t @ nax); return t / np.linalg.norm(t)
    hc = ic + 0.42 * ir * proj(RIGHT) + 0.42 * ir * proj(UP)
    eyes.append(dict(nax=nax, ic=ic, ir=ir, hc=hc, cen=np.array(e["iris_c"])))
# eyeball faces = white/black faces within 6 mm of an iris centre that are not the rim: recompute from lab_s2 + geometry
ball = np.load("work/ball.npy")
# refine the balls once
par = np.arange(len(F))
V2, F2, l2, p2 = decal_refine.refine(V, F, lab, par, ball.copy())
V2 = np.asarray(V2, float); F2 = np.asarray(F2, np.int64); l2 = np.asarray(l2); p2 = np.asarray(p2)
ballf = ball[p2]
print("refined:", len(F), "->", len(F2))
def planar(P, q, nax):
    d = P - q; return np.linalg.norm(d - np.outer(d @ nax, nax), axis=1)
inball_v = np.zeros(len(V2), bool); inball_v[F2[ballf].ravel()] = True
pid = np.arange(len(F2)); arrs = [l2, p2, ballf.astype(np.int8), pid]
for key in ("iris", "catch"):
    s = np.full(len(V2), np.nan)
    for e in eyes:
        m = inball_v & (np.linalg.norm(V2 - e["ic"], axis=1) < 6.5)
        if key == "iris": s[m] = planar(V2[m], e["ic"], e["nax"]) - e["ir"]
        else: s[m] = planar(V2[m], e["hc"], e["nax"]) - 0.30 * e["ir"]
    V2, F2, arrs, ncut = CC.split(V2, F2, s, arrs)
    inball_v = np.r_[inball_v, np.zeros(len(V2) - len(inball_v), bool)]
    bf = arrs[2].astype(bool); inball_v[F2[bf].ravel()] = True
    print("cut", key, ncut)
# rim outer edge: distance from the eyeball boundary vertices
bf = arrs[2].astype(bool)
a = meshops.face_adjacency(F2, len(V2)); ei, ej = a[0], a[1]
x = bf[ei] != bf[ej]
bverts = np.unique(np.intersect1d(F2[ei[x]].ravel(), F2[ej[x]].ravel()))
tree = cKDTree(V2[bverts])
s = np.full(len(V2), np.nan)
for e in eyes:
    m = (np.linalg.norm(V2 - e["ic"], axis=1) < 9) & ~np.isin(np.arange(len(V2)), F2[bf].ravel())
    d, _ = tree.query(V2[m]); s[m] = d - RIM
V2, F2, arrs, ncut = CC.split(V2, F2, s, arrs); print("cut rim", ncut)
# inner rim: INNER mm onto the eyeball, a smooth offset of the jagged ball edge (rounds the triangle teeth)
bf = arrs[2].astype(bool); inb = np.zeros(len(V2), bool); inb[F2[bf].ravel()] = True
s = np.full(len(V2), np.nan); d, _ = tree.query(V2[inb]); s[inb] = d - INNER
V2, F2, arrs, ncut = CC.split(V2, F2, s, arrs); print("cut inner rim", ncut)
l3, p3, b3, _ = arrs; b3 = b3.astype(bool)
# relabel the eye zone from the fields at face centroids
Cf = V2[F2].mean(1); L = l3.copy()
near_any = np.zeros(len(F2), bool)
for e in eyes:
    near = np.linalg.norm(Cf - e["ic"], axis=1) < 9; near_any |= near
    bb = b3 & near
    L[bb] = 2
    L[bb & (planar(Cf, e["ic"], e["nax"]) < e["ir"])] = 1
    L[bb & (planar(Cf, e["hc"], e["nax"]) < 0.30 * e["ir"])] = 2
    db, _ = tree.query(Cf[bb]); bi = np.where(bb)[0]; L[bi[db < INNER]] = 1
dd, _ = tree.query(Cf[near_any & ~b3]); idx = np.where(near_any & ~b3)[0]
L[idx] = np.where(dd < RIM, 1, np.where(L[idx] == 1, 0, L[idx]))
L[idx[(dd >= RIM) & (L[idx] == 2)]] = 0
print("open edges", meshops.open_edge_count(F2, len(V2)), "faces", len(F2))
np.savez("work/final_s3.npz", v=V2.astype(np.float32), f=F2.astype(np.int32), l=L.astype(np.int8), parent=p3.astype(np.int32))
