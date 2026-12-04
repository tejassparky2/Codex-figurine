"""cut.split on a real crop: old (work/cut_r6v1.py) vs new.  min new edge, weld-degenerate faces (print_gate's
np.round(V, 4) in this frame and in 3 rotated frames), edge use counts (watertight: every edge used twice inside,
border edges once), area on the negative side.
usage: test_cut.py part.npz X,Y,Z R"""
import sys, time; sys.path.insert(0, "."); sys.path.insert(0, "work")
sys.path.insert(0, r"C:\Users\tejas\Documents\figurines\scripts")
import numpy as np, cut, cut_r6v1
from speed import crop
from scipy.spatial.transform import Rotation as Rot

z = np.load(sys.argv[1]); V, F = z["v"], z["f"]; c = np.array([float(x) for x in sys.argv[2].split(",")])
R = float(sys.argv[3])
cen = V[F].mean(1); Vs, Fs, fid, vid = crop(V, F, c, R, cen)
rng = np.random.default_rng(0)
rots = [np.eye(3)] + [Rot.random(random_state=i).as_matrix() for i in range(3)]


def weld_deg(V2, F2):
    n = 0
    for M in rots:
        q = np.round(V2 @ M.T + 123.456, 4); _, iv = np.unique(q, axis=0, return_inverse=True); iv = iv.ravel()
        Fw = iv[F2]; n = max(n, int(((Fw[:, 0] == Fw[:, 1]) | (Fw[:, 1] == Fw[:, 2]) | (Fw[:, 0] == Fw[:, 2])).sum()))
    return n


for trial in range(4):
    nrm = rng.normal(size=3); nrm /= np.linalg.norm(nrm)
    s = (Vs - c) @ nrm + 0.05 * np.sin(17 * Vs[:, 0] + trial) * np.cos(13 * Vs[:, 2])
    for name, mod in (("old", cut_r6v1), ("new", cut)):
        t0 = time.time()
        out = mod.split(Vs, Fs, s, [np.zeros(len(Fs), np.int8)], **({"return_info": True} if name == "new" else {}))
        dt = time.time() - t0
        V2, F2 = out[0], out[1]
        E = np.stack([np.linalg.norm(V2[F2[:, i]] - V2[F2[:, (i + 1) % 3]], axis=1) for i in range(3)], 1).min(1)
        s2 = np.zeros(len(V2)); s2[:len(Vs)] = s
        neg = s2[F2].mean(1) < 0
        A = 0.5 * np.linalg.norm(np.cross(V2[F2[:, 1]] - V2[F2[:, 0]], V2[F2[:, 2]] - V2[F2[:, 0]]), axis=1)
        e = np.sort(np.concatenate([F2[:, [0, 1]], F2[:, [1, 2]], F2[:, [2, 0]]]), 1)
        _, cnt = np.unique(e[:, 0].astype(np.int64) * len(V2) + e[:, 1], return_counts=True)
        e0 = np.sort(np.concatenate([Fs[:, [0, 1]], Fs[:, [1, 2]], Fs[:, [2, 0]]]), 1)
        _, cnt0 = np.unique(e0[:, 0].astype(np.int64) * len(Vs) + e0[:, 1], return_counts=True)
        print(f"trial {trial} {name}: faces {len(Fs)}->{len(F2)} min edge {E.min():.2e} (<2.5e-4: {(E < 2.5e-4).sum()}) "
              f"weld-degen(max of 4 frames) {weld_deg(V2, F2)}  border edges {int((cnt == 1).sum())} (crop {int((cnt0 == 1).sum())}) "
              f">2-use {int((cnt > 2).sum())}  zero-area {int((A < 1e-12).sum())}  neg area {A[neg].sum():.5f}  {dt:.2f}s"
              + (f"  {out[4]}" if len(out) > 4 else ""))
