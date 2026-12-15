"""tseg 2: carry the r9b colours (pupils fixed, seat rim, film recolour) onto the Tripo segmentation faces.  For each seg
face centre: the closest r9b OUTER triangle (saint + part 1 + pot, glue faces excluded; candidates = 12 nearest centres,
exact point-triangle distance).  Faces with no r9b surface within 0.05 mm (inside the old union: contact faces between
the shells) take the nearest r5 face label.  Then per part: weld, open boundary (length, loops, where).
out: tseg/tseg_{saint,cobra,pot}_open.npz (v, f, l, d) + tseg/labels.json"""
import sys, json, time
import numpy as np
from scipy.spatial import cKDTree
sys.path[:0] = ["..", "../../../../../scripts"]; import meshops, pal
t0 = time.time()
S = np.load("seg_raw.npz"); V = S["v"]; F = S["f"].astype(np.int64); P = S["part"]; C = V[F].mean(1)
Vs, Fs, Ls = [], [], []; off = 0
for fn in ("../r9bg_saint.npz", "../r9bg_part1.npz", "../r9bg_pot.npz"):
    z = np.load(fn); f = z["f"].astype(np.int64); cap = z["cap"].astype(bool) | (z["newcap"].astype(bool) if "newcap" in z.files else False)
    Vs.append(z["v"]); Fs.append(f[~cap] + off); Ls.append(z["l"].astype(np.int64)[~cap]); off += len(z["v"])
V9 = np.vstack(Vs); F9 = np.vstack(Fs); L9 = np.concatenate(Ls); T = V9[F9]
def pt_tri(p, a, b, c):   # closest distance point-triangle (Ericson), vectorised
    ab = b - a; ac = c - a; ap = p - a
    d1 = (ab * ap).sum(-1); d2 = (ac * ap).sum(-1)
    bp = p - b; d3 = (ab * bp).sum(-1); d4 = (ac * bp).sum(-1)
    cp = p - c; d5 = (ab * cp).sum(-1); d6 = (ac * cp).sum(-1)
    va = d3 * d6 - d5 * d4; vb = d5 * d2 - d1 * d6; vc = d1 * d4 - d3 * d2
    den = np.where(np.abs(va + vb + vc) < 1e-30, 1e-30, va + vb + vc); v = vb / den; w = vc / den
    q = a + ab * v[..., None] + ac * w[..., None]
    # outside regions: fall back to the nearest of the 3 edges
    def seg(p, a, b):
        t = np.clip(((p - a) * (b - a)).sum(-1) / np.maximum(((b - a) ** 2).sum(-1), 1e-30), 0, 1); return a + (b - a) * t[..., None]
    inside = (va >= 0) & (vb >= 0) & (vc >= 0)
    qe = [seg(p, a, b), seg(p, b, c), seg(p, c, a)]
    de = np.stack([np.linalg.norm(p - x, axis=-1) for x in qe], -1).min(-1)
    return np.where(inside, np.linalg.norm(p - q, axis=-1), de)
tree = cKDTree(T.mean(1)); K = 12
lab = np.full(len(F), -1, np.int64); dist = np.full(len(F), np.inf)
for s in range(0, len(F), 200000):
    p = C[s:s + 200000]; _, ii = tree.query(p, k=K, workers=-1)
    d = pt_tri(p[:, None, :], T[ii, 0], T[ii, 1], T[ii, 2]); j = d.argmin(1)
    dist[s:s + 200000] = d[np.arange(len(p)), j]; lab[s:s + 200000] = L9[ii[np.arange(len(p)), j]]
far = dist > 0.05
Vr, Fr, Lr = [], [], []; off = 0
for fn in ("../r5_saint.npz", "../r5_serpent.npz", "../r5_pot.npz", "../r5_base.npz"):
    z = np.load(fn); Vr.append(z["v"]); Fr.append(z["f"].astype(np.int64) + off); Lr.append(z["l"].astype(np.int64)); off += len(z["v"])
Cr = np.vstack(Vr)[np.vstack(Fr)].mean(1); Lr = np.concatenate(Lr)
lab[far] = Lr[cKDTree(Cr).query(C[far], workers=-1)[1]]
A = meshops.face_areas(V, F)
rep = {"faces": int(len(F)), "from_r9b_mm2": round(float(A[~far].sum()), 1), "from_r5_mm2": round(float(A[far].sum()), 1), "sec_label": round(time.time() - t0, 1)}
NAMES = {0: "pot", 1: "saint", 2: "cobra"}
for k, nm in NAMES.items():
    m = P == k; v, f, inv, _ = meshops.weld(V, F[m], decimals=4)
    l = lab[m]
    e = np.sort(np.r_[f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]], 1); key = e[:, 0] * (len(v) + 1) + e[:, 1]
    u, cnt = np.unique(key, return_counts=True); bk = u[cnt == 1]
    be = np.c_[bk // (len(v) + 1), bk % (len(v) + 1)]
    blen = float(np.linalg.norm(v[be[:, 0]] - v[be[:, 1]], axis=1).sum())
    # loops = connected components of the boundary edge graph
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components
    nb = len(be); g = coo_matrix((np.ones(nb), (be[:, 0], be[:, 1])), shape=(len(v), len(v)))
    ncomp, cl = connected_components(g, directed=False); used = np.unique(be.ravel()); cid = cl[be[:, 0]]
    loops = []
    for q in np.unique(cid):
        ee = be[cid == q]; pts = v[np.unique(ee.ravel())]; L_ = float(np.linalg.norm(v[ee[:, 0]] - v[ee[:, 1]], axis=1).sum())
        loops.append([round(L_, 1), np.round(pts.mean(0), 1).tolist(), np.round(pts.min(0), 1).tolist(), np.round(pts.max(0), 1).tolist()])
    loops.sort(key=lambda r: -r[0])
    a = meshops.face_areas(v, f)
    rep[nm] = {"faces": int(len(f)), "open_edges": int(nb), "open_boundary_mm": round(blen, 1), "loops": len(loops), "top_loops_len_centre_min_max": loops[:8],
               "colours_mm2": {pal.NAMES[q]: round(float(a[l == q].sum()), 1) for q in np.unique(l)}}
    np.savez(f"tseg_{nm}_open.npz", v=v, f=f.astype(np.int32), l=l.astype(np.int8), d=dist[m].astype(np.float32))
rep["sec"] = round(time.time() - t0, 1)
print(json.dumps(rep, indent=1)); json.dump(rep, open("labels.json", "w"), indent=1)
