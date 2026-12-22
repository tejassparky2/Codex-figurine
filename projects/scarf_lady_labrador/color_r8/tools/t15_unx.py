"""t15_unx.py REF.npz MESH.npz OUT.npz : undo NEW self-crossings made by a clay move (r8d, after t12_rim.py).  Finds crossing face pairs
among the moved faces (t14_selfx.py method) in MESH and in REF; every crossing in MESH farther than 0.3 mm from any REF crossing is new:
its vertices + 2 rings go back to the REF place, smoothly (weight 0 at the crossing to 1 at 0.4 mm).  Repeats up to 4 times."""
import sys, os, subprocess, numpy as np
from scipy.spatial import cKDTree
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
A = np.load(sys.argv[1]); z = dict(np.load(sys.argv[2])); V0 = A["v"]; F = z["f"].astype(np.int64); V = z["v"].copy()
def crossings(Vr, Vm):
    np.savez(OUTT + "_a.npz", v=Vr, f=F); np.savez(OUTT + "_b.npz", v=Vm, f=F)
    env = dict(os.environ, XOUT=OUTT + "_x.npy"); subprocess.run([sys.executable, os.path.join(HERE, "t14_selfx.py"), OUTT + "_a.npz", OUTT + "_b.npz"], env=env, capture_output=True)
    return np.load(OUTT + "_x.npy")
OUTT = sys.argv[3] + "_tmp"
ref_x = crossings(V, V0); ref_pts = V0[F[ref_x]].mean(1) if len(ref_x) else np.zeros((0, 3)); tr = cKDTree(ref_pts) if len(ref_pts) else None
for it in range(4):
    x = crossings(V0, V); pts = V[F[x]].mean(1)
    new = x if tr is None else x[tr.query(pts)[0] > 0.3]
    print("pass", it, "crossing faces", len(x), "new", len(new))
    if not len(new): break
    c = V[F[new]].reshape(-1, 3); d = cKDTree(c).query(V, distance_upper_bound=0.4)[0]; w = np.clip(np.where(np.isfinite(d), d, 1.0) / 0.4, 0, 1)
    mv = np.linalg.norm(V - V0, axis=1) > 0; V[mv] = V0[mv] + w[mv, None] * (V[mv] - V0[mv])
for f in ("_a.npz", "_b.npz", "_x.npy"):
    if os.path.exists(OUTT + f): os.remove(OUTT + f)
z["v"] = V; np.savez(sys.argv[3], **z)
