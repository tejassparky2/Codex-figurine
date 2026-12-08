"""b16: clay thorns on the boy's curls (owner Orca circles on the forehead hairline: spikes; zoom shows they are Tripo
GEOMETRY, needle-like spikes on the curl undersides and a torn curl tip, painted hair colour -> read as spikes/flecks
on the forehead). Paint cannot fix geometry: spike vertices (distance to their 1-ring average >= U x the ring's mean
edge length) are pulled to the ring average, ITERS passes. Vertex positions only: same triangles, still watertight,
labels unchanged.  usage: b16_thorns.py in.npz out.npz [U=0.75] [ITERS=8]"""
import sys, json
import numpy as np, scipy.sparse as sp
U = float(sys.argv[3]) if len(sys.argv) > 3 else 0.75
IT = int(sys.argv[4]) if len(sys.argv) > 4 else 8
BOX = (5, 35, -42, -20, 143, 152)          # boy fringe, npz frame
z = dict(np.load(sys.argv[1])); V = z["v"].astype(float); F = z["f"].astype(np.int64); nv = len(V)
E = np.r_[F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]
A = sp.coo_matrix((np.ones(len(E)), (E[:, 0], E[:, 1])), shape=(nv, nv)); A = ((A + A.T) > 0).astype(float).tocsr()
deg = np.asarray(A.sum(1)).ravel(); r, c = A.nonzero()
inb = (V[:, 0] > BOX[0]) & (V[:, 0] < BOX[1]) & (V[:, 1] > BOX[2]) & (V[:, 1] < BOX[3]) & (V[:, 2] > BOX[4]) & (V[:, 2] < BOX[5])
V0 = V.copy(); moved = np.zeros(nv, bool)
# pass 2 (after the 1st try: the umbrella test moved 2044 single vertices but the thorns are thin FINS of several
# vertices): Taubin smoothing (lambda 0.5 / mu -0.53, TAUBIN rounds) of every hair vertex in the box, pinned elsewhere.
TAUBIN = int(sys.argv[5]) if len(sys.argv) > 5 else 12
hairv = np.zeros(nv, bool); hairv[F[z["l"] == 1].ravel()] = True
from scipy.spatial import cKDTree
dh, _ = cKDTree(V[inb & hairv]).query(V, distance_upper_bound=0.6)
mx = np.zeros(nv); np.maximum.at(mx, r, np.linalg.norm(V[r] - V[c], axis=1))
hv = inb & (hairv | np.isfinite(dh)) & (mx < 1.0) & (deg > 0)   # never a vertex with a long edge (a 152 mm jump otherwise)     # + the forehead skin within 0.6 mm of the hair (skin fins at the contact)
for it in range(TAUBIN):
    for lam in (0.5, -0.53):
        avg = (A @ V) / np.maximum(deg, 1)[:, None]
        V[hv] += lam * (avg[hv] - V[hv])
moved |= hv
for it in range(IT):
    avg = (A @ V) / np.maximum(deg, 1)[:, None]
    mel = np.bincount(r, weights=np.linalg.norm(V[r] - V[c], axis=1), minlength=nv) / np.maximum(deg, 1)
    u = np.linalg.norm(V - avg, axis=1) / np.maximum(mel, 1e-9)
    s = inb & (u >= U) & (np.linalg.norm(V - avg, axis=1) < 0.4)   # a far ring average = a long edge, not a thorn
    if not s.any():
        break
    V[s] = avg[s]; moved |= s
dm = np.linalg.norm(V - V0, axis=1)
z["v"] = V.astype(z["v"].dtype); np.savez(sys.argv[2], **z)
print(json.dumps({"vertices_moved": int(moved.sum()), "max_move_mm": round(float(dm.max()), 3),
                  "p99_move_mm": round(float(np.percentile(dm[moved], 99)) if moved.any() else 0, 3)}))
