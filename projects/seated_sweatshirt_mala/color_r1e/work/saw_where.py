import sys
sys.path.insert(0, r"C:\Users\tejas\Documents\figurines\projects\seated_sweatshirt_mala\color_r1")
import numpy as np, job
from scipy.spatial import cKDTree
h = job.head(); o = h["origin"]
z = np.load("final_r1e.npz"); V = z["v"].astype(float); F = z["f"].astype(np.int64); L = z["l"]; K = z["kind"]
zd = np.load(r"..\color_r1d\final_r1d.npz"); Ld = zd["l"][z["orig_r1d"]]
c = V[F].mean(1); tr = cKDTree(c)
for p in ([-0.135, -32.594, 97.43], [-0.06, -32.532, 97.863], [20.064, -30.396, 70.114], [0.151, -32.969, 97.56], [30.015, -28.101, 90.763], [29.998, -28.123, 91.01]):
    q = np.array(p) - o; idx = tr.query_ball_point(p, 0.25)
    print(f"a {q @ h['right']:.2f} b {q @ h['up']:.2f} n {q @ h['normal']:.2f}  kinds {np.unique(K[idx]).tolist()} r1e labels {np.bincount(L[idx], minlength=4).tolist()} changed {int((L[idx] != Ld[idx]).sum())}")
