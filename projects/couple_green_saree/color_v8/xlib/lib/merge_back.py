"""paste edited head crops back into the whole model (the adoption step).
The crop keeps `src` (whole-model face of every crop face, carried through every cut).  The edits never move an
original vertex, so the crop's original vertices weld to the whole mesh by exact coordinates; cut vertices are new.
Checks: every crop-border vertex is an original vertex (no cut reached the crop border); open edges of the result
== open edges of the input; per-face arrays person/tparent follow src.
usage: merge_back.py WHOLE.npz OUT.npz CROP.npz [CROP.npz ...]"""
import sys
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parent))
import common as C

whole, outp, crops = sys.argv[1], sys.argv[2], sys.argv[3:]
W = dict(np.load(whole))
V = W["v"].astype(np.float64); F = W["f"].astype(np.int64)
keep = np.ones(len(F), bool)
addV, addF, addA = [], [], {k: [] for k in W if k not in ("v", "f") and len(W[k]) == len(F)}
nv = len(V)
from scipy.spatial import cKDTree
tree = cKDTree(V)
oe0 = len(C.open_edge_faces(F, len(V))) if hasattr(C, "open_edge_faces") else None
for cp in crops:
    c = dict(np.load(cp))
    cv, cf, src = c["v"], c["f"].astype(np.int64), c["src"].astype(np.int64)
    # crop() kept the source vertices as V[unique(F[src faces])] in that order and every cut APPENDS its new vertices,
    # so crop vertex i < n0 is whole vertex uv[i] (exact, also where the whole mesh has coincident vertex copies)
    uv = np.unique(F[np.unique(src)])
    n0 = len(uv)
    j = np.full(len(cv), -1, np.int64)
    if n0 <= len(cv) and np.abs(cv[:n0] - V[uv]).max() < 1e-6:
        j[:n0] = uv
    else:
        sys.exit("crop vertices do not match the whole model (different source version?): refuse to merge")
    orig = j >= 0
    # crop border vertices must be original
    fa, fb, e = C.face_adj(cf, len(cv))
    E = np.r_[cf[:, [0, 1]], cf[:, [1, 2]], cf[:, [2, 0]]]; Es = np.sort(E, 1)
    u, cnt = np.unique(Es, axis=0, return_counts=True)
    bv = np.unique(u[cnt == 1].ravel())
    bad = int((~orig[bv]).sum())
    print(Path(cp).name, "faces", len(cf), "orig verts", int(orig.sum()), "new verts", int((~orig).sum()),
          "border verts", len(bv), "border verts not original", bad)
    if bad:
        sys.exit("a cut reached the crop border: refuse to merge")
    keep[np.unique(src)] = False
    vmap = np.where(orig, j, -1)
    newi = np.flatnonzero(~orig)
    vmap[newi] = nv + np.arange(len(newi)); nv += len(newi)
    addV.append(cv[newi]); addF.append(vmap[cf])
    for k in addA:
        if k == "l":
            addA[k].append(c["l"].astype(W[k].dtype))
        elif k == "protect" and "protect" in c:
            addA[k].append(c["protect"].astype(W[k].dtype))
        else:
            addA[k].append(W[k][src])
V2 = np.r_[V, *addV].astype(W["v"].dtype)
F2 = np.r_[F[keep], *addF].astype(W["f"].dtype)
out = dict(v=V2, f=F2)
for k in addA:
    out[k] = np.r_[W[k][keep], *addA[k]]
# unused original vertices are kept (indices stay valid); report open edges before / after
def open_edges(Fx):
    E = np.sort(np.r_[Fx[:, [0, 1]], Fx[:, [1, 2]], Fx[:, [2, 0]]], 1)
    _, cnt = np.unique(E, axis=0, return_counts=True)
    return int((cnt == 1).sum()), int((cnt > 2).sum())
print("open/nonmanifold edges before", open_edges(F), "after", open_edges(F2.astype(np.int64)))
print("faces", len(F), "->", len(F2), "labels", np.bincount(out["l"]).tolist())
np.savez_compressed(outp, **out)
print("wrote", outp)
