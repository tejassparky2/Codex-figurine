"""tseg2: front invariance.  Label images of the assembly tseg vs tseg2 at yaw 0,+-35,+-60 x el 0,25; changed pixels by colour pair, split into
the coil black (orange->black, z<78), and the rest; of the rest, pixels that survive a 2x2 opening (wider than one 0.1 mm pixel line).  usage: A.. B.. OUT.json"""
import sys, json
import numpy as np
from scipy import ndimage
sys.path[:0] = [".", "tools", "../../../../scripts"]; import rv, pal
def asm(paths):
    V, F, L, C = [], [], [], []; off = 0
    for p in paths:
        z = np.load(p); V.append(z["v"]); F.append(z["f"].astype(np.int64) + off); L.append(z["l"].astype(np.int64)); C.append(z["cap"].astype(bool)); off += len(z["v"])
    return np.vstack(V), np.vstack(F), np.concatenate(L), np.concatenate(C)
A, B = asm(sys.argv[1:4]), asm(sys.argv[4:7]); c = (A[0].min(0) + A[0].max(0)) / 2; la, lb = (rv.Look(X[0], X[1], X[2], pal.PREVIEW_HEX) for X in (A, B)); rep = {}; keep = {}
N = lambda a: pal.NAMES[a] if a >= 0 else "bg"
for el in (0, 25):
    for yaw in (0, 35, -35, 60, -60):
        ia, ib = (np.asarray(l.ids(c, 80, yaw, el, 1100, 1600)[0]) for l in (la, lb)); ca, cb = (np.where(i >= 0, X[2][np.clip(i, 0, len(X[1]) - 1)], -1) for i, X in ((ia, A), (ib, B)))
        d = ca != cb; cen = np.full(ib.shape + (3,), np.nan); o = ib >= 0; cen[o] = B[0][B[1][ib[o]]].mean(1); black = d & (ca == pal.ORANGE) & (cb == pal.BLACK) & (cen[..., 2] < 78); r = d & ~black; th = ndimage.binary_opening(r, np.ones((2, 2))); lab, n = ndimage.label(r); sz = np.bincount(lab.ravel())[1:] if n else np.zeros(1)
        q, k = np.unique(np.stack([ca[r], cb[r]]), axis=1, return_counts=True) if r.any() else (np.zeros((2, 0), int), [])
        glue_a = int((A[3][np.clip(ia, 0, None)] & (ia >= 0)).sum()); glue_b = int((B[3][np.clip(ib, 0, None)] & (ib >= 0)).sum())
        rep[f"yaw{yaw}_el{el}"] = {"coil_black_px": int(black.sum()), "other_px": int(r.sum()), "other_wider_than_1px": int(th.sum()), "largest_spot_px": int(sz.max()), "object_px": int(o.sum()), "pairs": sorted(((f"{N(a)}>{N(b)}", int(t)) for (a, b), t in zip(q.T, k)), key=lambda t: -t[1])[:6], "glue_face_px tseg/tseg2": [glue_a, glue_b],
            "where": np.round(cen[th & o][:: max(1, int((th & o).sum()) // 5)], 1).tolist()[:6]}; print(yaw, el, json.dumps(rep[f"yaw{yaw}_el{el}"]), flush=True); keep[f"y{yaw}_e{el}"] = np.where(black, 1, np.where(r, 2, 0)).astype(np.uint8)
np.savez_compressed(sys.argv[7].replace(".json", "_masks.npz"), **keep); json.dump(rep, open(sys.argv[7], "w"), indent=1)
