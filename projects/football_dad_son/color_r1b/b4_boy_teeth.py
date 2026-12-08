"""color_r1b b4 (owner: "... and theeth looks weird"): the boy's mouth was one white crescent over the whole opening, so
white lay on the cavity / gum clay between the rows and on the hidden cavity seen from the side (lumpy white block).
Art (approved crop work/art_boy_mouth.png): an upper row of teeth, a lower row, the mouth interior between them (prints
skin, the palette has no red).  PAINT ON THE CLAY: in the s3 mouth frame (o (27.5,-30,126), a = +x, b = +z, h = -y,
intake) every boy face within 7 mm of o that is white, or skin inside the opening (behind the lip front, h < -0.3), is
WHITE iff its depth h > H_TOOTH (-2.8 mm: upper crowns 0.3-0.7, lower crowns about -2.2, cavity -3.3 to -5,
work/teeth_depth.png) else SKIN; then pieces < 0.25 mm2 take their neighbour colour (no unprintable slivers between
crowns).  Lips, gums, cavity skin.  No clay change (the crowns are already smooth in the grey clay).
usage: b4_boy_teeth.py in.npz out.npz [h_tooth=-2.8]"""
import sys, json, time
sys.path.insert(0, "projects/football_dad_son/color_r1"); sys.path.insert(2, "scripts")
import numpy as np, job, meshops
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components

t0 = time.time()
z = dict(np.load(sys.argv[1])); HT = float(sys.argv[3]) if len(sys.argv) > 3 else -2.8
t = np.radians(-15.0); c_, s_ = np.cos(t), np.sin(t); Rz = np.array([[c_, s_, 0], [-s_, c_, 0], [0, 0, 1]])
V = z["v"].astype(float); F = z["f"].astype(np.int64); L = z["l"].astype(np.int64).copy(); P = z["person"].astype(np.int64)
X = V @ Rz.T + np.array([0, 0, 1.0])
o = np.array([27.5, -30.0, 126.0]); en = np.array([0, -1.0, 0])
c = X[F].mean(1); q = c - o; h = q @ en
near = (P == 1) & (np.linalg.norm(q, axis=1) < 7.0)
L0 = L.copy()
mouth = near & (L == job.WHITE)   # v2: old white only (v1 also took skin in a box and whitened lips + chin, boy_after_v1.png)
# skin inside the opening: only faces whose neighbours include the old white region (the lips' outer skin stays)
HTL = HT + 0.5   # v3: lower row stricter (a jagged white gum band behind the lower crowns at h about -2.5, boy_after_v2.png)
thr = np.where(q[:, 2] > -0.6, HT, HTL)
wh = mouth & (h > thr)   # stays white
sk = mouth & (h <= thr)
L[wh] = job.WHITE; L[sk & (L0 == job.WHITE)] = job.SKIN
# despeckle in the mouth zone: pieces < 0.25 mm2 -> neighbour colour
_, A = meshops.face_normals_areas(X, F); fa, fb, ev = meshops.face_adjacency(F, len(X))
for it in range(2):
    same = L[fa] == L[fb]
    n, comp = connected_components(coo_matrix((np.ones(same.sum()), (fa[same], fb[same])), shape=(len(F), len(F))), directed=False)
    ar = np.bincount(comp, A, n)
    small = near & (ar[comp] < 0.25) & np.isin(L, [job.WHITE, job.SKIN])
    d = ~same & (small[fa] | small[fb])
    W = np.zeros((n, 5)); el = np.linalg.norm(X[ev[:, 0]] - X[ev[:, 1]], axis=1)
    np.add.at(W, (comp[fa[d]], L[fb[d]]), el[d]); np.add.at(W, (comp[fb[d]], L[fa[d]]), el[d])
    ks = np.unique(comp[small])
    for k in ks:
        best = int(np.argmax(W[k]))
        if W[k, best] > 0 and best in (job.WHITE, job.SKIN):
            L[comp == k] = best
z["l"] = L.astype(np.uint8)
np.savez(sys.argv[2], **z)
info = {"white_to_skin_mm2": round(float(A[(L0 == job.WHITE) & (L == job.SKIN)].sum()), 3),
        "skin_to_white_mm2": round(float(A[(L0 == job.SKIN) & (L == job.WHITE)].sum()), 3),
        "white_mm2_after": round(float(A[near & (L == job.WHITE)].sum()), 3), "seconds": round(time.time() - t0, 1)}
print(json.dumps(info)); json.dump(info, open(sys.argv[2].replace(".npz", ".json"), "w"))
