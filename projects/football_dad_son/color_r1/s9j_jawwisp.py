"""color_r1 s9j: thin black wisps along the dad's jaw beyond the goatee's outer ends (yaw +-35, check6/beard_vs_art3.png;
already there before s9i, from the texture labels).  Art: the goatee ends at the chin corners.  Black pieces of the dad
with |a| > 6.9 and -27 < b < -12 in his face frame (below the sideburns), smaller than 3 mm2 and not protected -> skin.
usage: s9j_jawwisp.py in.npz out.npz [turn=-15]"""
import sys, json
sys.path.insert(0, "projects/football_dad_son/color_r1"); sys.path.insert(0, "projects/football_dad_son/color_r1/face")
sys.path.insert(2, "scripts")
import numpy as np, job, ffcam, meshops
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
z = dict(np.load(sys.argv[1])); turn = float(sys.argv[3]) if len(sys.argv) > 3 else -15.0
c_, s_ = np.cos(np.radians(turn)), np.sin(np.radians(turn)); Rz = np.array([[c_, s_, 0], [-s_, c_, 0], [0, 0, 1]])
V = z["v"].astype(float); F = z["f"].astype(np.int64); L = z["l"].astype(np.int64).copy(); P = z["person"]; pr = z["protect"].astype(bool)
Vi = V @ Rz.T + np.array([0, 0, 1.0]); o, eu, ev, en, _ = ffcam.frame("person1")
c = Vi[F].mean(1); q = c - o; ca, cb = q @ eu, q @ ev
_, A = meshops.face_normals_areas(V, F); fa, fb, _ = meshops.face_adjacency(F, len(V))
same = L[fa] == L[fb]
n, comp = connected_components(coo_matrix((np.ones(same.sum()), (fa[same], fb[same])), shape=(len(F), len(F))), directed=False)
ar = np.bincount(comp, A, n)
zone = (P == 0) & (L == job.BLACK) & (np.abs(ca) > 6.9) & (cb < -12) & (cb > -27) & (np.linalg.norm(q, axis=1) < 32) & ~pr
# v1 (pieces < 3 mm2) found none: the wisps are thin arms of the goatee piece itself -> every dad black face out there
m = (P == 0) & (L == job.BLACK) & ((ca < -7.0) | (ca > 7.5)) & (cb < -15) & (cb > -27) & (np.linalg.norm(q, axis=1) < 32) & ~pr
ks = []
L[m] = job.SKIN; z["l"] = L.astype(np.uint8); np.savez(sys.argv[2], **z)
info = {"pieces": int(len(ks)), "faces": int(m.sum()), "mm2": round(float(A[m].sum()), 3)}
print(json.dumps(info)); json.dump(info, open(sys.argv[2].replace(".npz", ".json"), "w"))
