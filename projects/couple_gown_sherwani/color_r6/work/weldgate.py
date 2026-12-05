"""print_gate's geometry check on a working npz, in the gate's own frame and frame-free.
- gate frame: the rigid transform npz -> exported 3MF (tilt -45 + plate offset), fitted once from the r6 export and
  the npz it was made from (same vertex order), saved in work/gate_frame_<part>.npz; then np.round(V, 4) welding,
  degenerate faces and non-manifold edges exactly as print_gate.py lines 254-262.
- frame-free: shortest edge and vertex pairs closer than 1.8e-4 mm (> sqrt(3) * 1e-4: no 0.1 um weld cell can hold
  two vertices farther apart than that, in any frame).
usage: weldgate.py part.npz [part.npz ...]"""
import sys, time
from pathlib import Path
import numpy as np
from scipy.spatial import cKDTree
sys.path.insert(0, r"C:\Users\tejas\Documents\figurines\scripts")

HERE = Path(__file__).resolve().parent
EXP = HERE.parents[1] / "models/parts_r6"


def frame(part):
    fp = HERE / f"gate_frame_{part}.npz"
    if fp.is_file():
        z = np.load(fp); return z["R"], z["t"]
    import pause_plan
    V3, F3, _, _ = pause_plan.load_painted(EXP / f"couple_gown_sherwani-{part}-U1.3mf")
    z = np.load(HERE / f"v1/out_{part}.npz"); V0 = z["v"].astype(np.float64)
    assert len(V3) == len(V0) and (F3 == z["f"]).all()
    a, b = V0 - V0.mean(0), V3 - V3.mean(0)
    U, S, Wt = np.linalg.svd(a.T @ b); D = np.diag([1, 1, np.sign(np.linalg.det(U @ Wt))])
    R = (U @ D @ Wt).T; t = V3.mean(0) - V0.mean(0) @ R.T
    err = np.abs(V0 @ R.T + t - V3).max()
    print(f"  fitted gate frame for {part}: max error {err:.2e} mm")
    np.savez(fp, R=R, t=t)
    return R, t


def edge_faces(F, nv):
    e = np.sort(np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]), 1)
    _, cnt = np.unique(e[:, 0].astype(np.int64) * nv + e[:, 1], return_counts=True)
    return cnt


for zf in sys.argv[1:]:
    t0 = time.time()
    part = "groom" if "groom" in Path(zf).name else "bride"
    z = np.load(zf); V, F = z["v"].astype(np.float64), z["f"].astype(np.int64)
    R, t = frame(part)
    q = np.round(V @ R.T + t, 4)
    _, inv = np.unique(q, axis=0, return_inverse=True); inv = inv.ravel(); Fw = inv[F]
    deg = (Fw[:, 0] == Fw[:, 1]) | (Fw[:, 1] == Fw[:, 2]) | (Fw[:, 0] == Fw[:, 2])
    nm_w = int((edge_faces(Fw[~deg], int(inv.max()) + 1) != 2).sum())
    nm_i = int((edge_faces(F, len(V)) != 2).sum())
    E = np.stack([np.linalg.norm(V[F[:, i]] - V[F[:, (i + 1) % 3]], axis=1) for i in range(3)], 1).min(1)
    pairs = cKDTree(V).query_pairs(1.8e-4, output_type="ndarray")
    print(f"{zf}: faces {len(F):,}  gate frame: degenerate after weld {int(deg.sum())}, non-manifold after weld {nm_w}, "
          f"by index {nm_i}  |  frame-free: min edge {E.min():.2e} mm, faces with an edge < 1.8e-4: {int((E < 1.8e-4).sum())}, "
          f"vertex pairs < 1.8e-4: {len(pairs)}  ({time.time() - t0:.1f} s)")
    if deg.any():
        cen = V[F[deg]].mean(1)
        for c in cen[:12]:
            print("    at", np.round(c, 3).tolist())
