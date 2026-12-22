"""degenerate-after-weld faces: in an exported 3MF (print_gate's own weld) and short edges in npz stages.
usage: degen.py 3mf part.npz   |   degen.py --npz dir1 dir2 ... --part groom"""
import sys, time; sys.path.insert(0, r"C:\Users\tejas\Documents\figurines\scripts")
import numpy as np
a = sys.argv
def weld_deg(V, F, dec=4):
    q = np.round(V, dec); _, inv = np.unique(q, axis=0, return_inverse=True); inv = inv.ravel(); Fw = inv[F]
    return np.flatnonzero((Fw[:, 0] == Fw[:, 1]) | (Fw[:, 1] == Fw[:, 2]) | (Fw[:, 0] == Fw[:, 2]))
def short(V, F, t):
    e = np.stack([np.linalg.norm(V[F[:, i]] - V[F[:, (i + 1) % 3]], axis=1) for i in range(3)], 1)
    return e.min(1)
if a[1] == "--npz":
    part = a[a.index("--part") + 1]; dirs = a[2:a.index("--part")]
    for d in dirs:
        z = np.load(f"{d}/{part}.npz"); V, F = z["v"], z["f"]; m = short(V, F, 0)
        print(f"{d:28s} faces {len(F):8d}  min edge {m.min():.2e}  <1e-5 {(m<1e-5).sum():5d} <1e-4 {(m<1e-4).sum():5d} <2e-4 {(m<2e-4).sum():5d} <1e-3 {(m<1e-3).sum():6d}  weld4 {len(weld_deg(V,F))}")
else:
    import pause_plan
    t = time.time(); V, F, S, hexes = pause_plan.load_painted(a[1]); dg = weld_deg(V, F)
    z = np.load(a[2]); V0, F0 = z["v"], z["f"]; assert len(F0) == len(F)
    print(len(dg), "degenerate faces", f"{time.time()-t:.1f} s")
    m = short(V0, F0, 0); cen = V0[F0].mean(1)
    same = (np.sort(F0, 1) == np.sort(F, 1)).all() if F.max() == F0.max() else "?"
    print("same face order/index:", same)
    for i in dg: print(i, np.round(cen[i], 3), f"min edge npz {m[i]:.2e}", "l", z["l"][i])
