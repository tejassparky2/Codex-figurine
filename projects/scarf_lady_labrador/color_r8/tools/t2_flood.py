"""t2_flood.py IN.npz OUT.npz [ANG=28] [REACH=0.7] : "every sculpted tooth white" (owner r7b: "Even theeth has skin color in it").
The smooth band under her upper teeth (sculpted lower teeth) is skin on her left half.  Flood from the teeth: skin faces that share an edge with
white teeth faces and face UP (view m: yaw 0 elev -10; the upper lip's inner edge faces down, so it is never a seed), grown across edges whose
dihedral angle is < ANG deg (the crease where the lower lip's outer surface starts is the first sharp edge), at most REACH mm from the seed
teeth edge, inside the mouth box.  Skin -> white.  r8 TRIED first (t1_band.py, kept): the up-facing run per column in one view = white
spikes hanging on the lip (renders: work/mouth_t1.jpg)."""
import sys, numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
sys.path[:0] = ["C:/Users/tejas/Documents/figurines", "C:/Users/tejas/Documents/figurines/scripts"]
from qa_az import render as RD
ANG = float(sys.argv[3]) if len(sys.argv) > 3 else 28.0; REACH = float(sys.argv[4]) if len(sys.argv) > 4 else 0.7
z = dict(np.load(sys.argv[1])); V = z["v"]; F = z["f"].astype(np.int64); L = z["l"].copy()
C = V[F].mean(1); box = (C[:, 0] > -35.5) & (C[:, 0] < -22.5) & (C[:, 1] > -40) & (C[:, 1] < -30) & (C[:, 2] > 110.5) & (C[:, 2] < 116.5)
idx = np.flatnonzero(box); Fi = F[idx]
n = np.cross(V[Fi[:, 1]] - V[Fi[:, 0]], V[Fi[:, 2]] - V[Fi[:, 0]]); A = 0.5 * np.linalg.norm(n, axis=1); n /= np.maximum(2 * A, 1e-12)[:, None]
d, s, u = RD.basis(RD.view_dir(0, -10)); upn = n @ u
e = np.concatenate([Fi[:, [0, 1]], Fi[:, [1, 2]], Fi[:, [2, 0]]]); e.sort(1); fi = np.tile(np.arange(len(idx)), 3)
key = e[:, 0] * (len(V) + 1) + e[:, 1]; o = np.argsort(key); ks = key[o]; same = np.flatnonzero(ks[1:] == ks[:-1])
a, b = fi[o[same]], fi[o[same + 1]]; Li = L[idx]
cosd = (n[a] * n[b]).sum(1); smooth = cosd > np.cos(np.radians(ANG))
seed = np.zeros(len(idx), bool)
m = (Li[a] == 2) & (Li[b] == 0); seed[b[m]] = True; m = (Li[b] == 2) & (Li[a] == 0); seed[a[m]] = True
seed &= upn > 0.05
seedP = C[idx[seed]]
from scipy.spatial import cKDTree
grow = seed.copy(); sk = Li == 0
for it in range(400):
    m1 = smooth & sk[a] & sk[b] & (grow[a] ^ grow[b])
    new = np.zeros(len(idx), bool); new[a[m1 & ~grow[a]]] = True; new[b[m1 & ~grow[b]]] = True
    if len(seedP):
        nn_ = np.flatnonzero(new); dd = cKDTree(seedP).query(C[idx[nn_]])[0]; new[nn_[dd > REACH]] = False
    new &= ~grow
    if not new.any(): break
    grow |= new
ch = idx[grow]
print(f"seeds {seed.sum()} faces {A[seed].sum():.3f} mm2; flood -> {len(ch)} faces {A[grow].sum():.3f} mm2 (iterations {it})")
L[ch] = 2; z["l"] = L; np.savez(sys.argv[2], **z)
