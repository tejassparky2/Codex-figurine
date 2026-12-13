"""r1c c7 (copy of color_r1b/k3_white.py on work/krishna_r1c.npz). r1b k3: white fragments < 0.15 mm2 left by the eye cuts (22 pieces, 0.34 mm2 in all) -> the neighbour label they
share most edges with.  in/out work/krishna_r1c.npz"""
import sys, json
sys.path.insert(0, __file__.replace("\\", "/").rsplit("/", 1)[0])
import numpy as np, r, meshops
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
z, V, F, L = r.load(r.WB / "krishna_r1c.npz"); n = len(F); A = r.job.areas(V, F)
fa, fb, _ = meshops.face_adjacency(F, len(V)); same = L[fa] == L[fb]
nc, cp = connected_components(coo_matrix((np.ones(same.sum()), (fa[same], fb[same])), shape=(n, n)), directed=False)
ca = np.bincount(cp, A, nc); cl = np.zeros(nc, np.int64); cl[cp] = L
d = ~same; cnt = np.zeros((nc, 6)); np.add.at(cnt, (cp[fa[d]], L[fb[d]]), 1); np.add.at(cnt, (cp[fb[d]], L[fa[d]]), 1)
sel = (cl == r.WHITE) & (ca < 0.15) & (cnt.sum(1) > 0)
m = sel[cp]; L[m] = np.argmax(cnt, 1)[cp[m]]
z["l"] = L.astype(np.uint8); np.savez(r.WB / "krishna_r1c.npz", **z)
info = {"white_fragments": int(sel.sum()), "mm2": round(float(A[m].sum()), 3)}; json.dump(info, open(r.WB / "c7.json", "w")); print(info)
