"""Kylo s4: merge colour islands < MIN mm2 into the surrounding colour (crease_snap.merge_islands), report what is left.
in work/final_s3.npz -> work/final.npz"""
import sys, numpy as np
sys.path.insert(0, r"C:/Users/tejas/Documents/figurines/scripts"); import meshops
from crease_snap import merge_islands
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
MIN = float(sys.argv[1]) if len(sys.argv) > 1 else 0.5
z = np.load(sys.argv[2] if len(sys.argv) > 2 else "work/final_s3.npz"); V = z["v"].astype(float); F = z["f"].astype(np.int64); L = z["l"].astype(np.int64)
nrm, area = meshops.face_normals_areas(V, F)
ei, ej, ev = meshops.face_adjacency(F, len(V)); elen = np.linalg.norm(V[ev[:, 0]] - V[ev[:, 1]], axis=1)
def islands(L):
    same = L[ei] == L[ej]; n = len(F)
    _, cid = connected_components(coo_matrix((np.ones(same.sum()), (ei[same], ej[same])), shape=(n, n)), directed=False)
    ca = np.bincount(cid, area); cl = np.zeros(cid.max() + 1, int); cl[cid] = L
    return ca, cl
ca, cl = islands(L)
for k, nm in enumerate(["coat", "black", "white"]):
    a = ca[cl == k]; print("before", nm, "islands", len(a), "small<0.5:", int((a < MIN).sum()), "largest", round(a.max(), 1))
L2 = merge_islands(L, ei, ej, elen, area, MIN)
ca, cl = islands(L2)
for k, nm in enumerate(["coat", "black", "white"]):
    a = ca[cl == k]; print("after ", nm, "pieces", len(a), "areas", np.sort(a)[::-1][:8].round(1).tolist())
np.savez(sys.argv[3] if len(sys.argv) > 3 else "work/final.npz", v=z["v"], f=z["f"], l=L2.astype(np.int8), parent=z["parent"])
