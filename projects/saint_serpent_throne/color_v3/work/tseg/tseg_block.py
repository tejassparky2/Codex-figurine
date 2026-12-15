"""tseg: what stands in the saint's way, from the OUTER surfaces only (independent of the hidden fill).  Saint leaves along d:
per 0.4 mm column along d, the cobra blocks where its front-most outer face is ahead of the saint's rear-most outer face by
> 0.5 mm (mm2 of column section).  usage: tseg_block.py OUT.json"""
import sys, json, numpy as np
P = {}
for n in ("saint", "cobra"):
    z = np.load(f"tseg_{n}_open.npz"); P[n] = z["v"][z["f"].astype(np.int64)].mean(1)
G = 0.4; rep = {}
for nm, d in {"forward": (0, -1, 0), "up 20 + forward": (0, -np.cos(.349), np.sin(.349)), "up 45 + forward": (0, -1, 1), "up 70 + forward": (0, -np.cos(1.222), np.sin(1.222)), "up": (0, 0, 1)}.items():
    d = np.array(d, float); d /= np.linalg.norm(d); e = np.array([1.0, 0, 0]); w = np.cross(d, e); B = {}
    for n, c in P.items(): B[n] = (np.floor((c @ e + 90) / G).astype(int), np.floor((c @ w + 200) / G).astype(int), c @ d)
    N = (500, 1100); lo = np.full(N, np.inf); hi = np.full(N, -np.inf)
    np.minimum.at(lo, B["saint"][:2], B["saint"][2]); np.maximum.at(hi, B["cobra"][:2], B["cobra"][2])
    bad = hi > lo + 0.5; i, k, s = B["cobra"]; m = bad[i, k] & (s > lo[i, k] + 0.5); c = P["cobra"][m]
    H, ed = np.histogram(c[:, 2], bins=[-1, 8, 28, 44, 71, 105, 151])
    rep[nm] = {"blocked_mm2": round(float(bad.sum() * G * G), 1), "cobra_faces_share_by_z": dict(zip(["base<8", "seat 8-28", "28-44", "loops 44-71", "71-105", "hood>105"], np.round(H / max(1, m.sum()), 2).tolist()))}
print(json.dumps(rep, indent=0)); json.dump(rep, open(sys.argv[1], "w"), indent=1)
