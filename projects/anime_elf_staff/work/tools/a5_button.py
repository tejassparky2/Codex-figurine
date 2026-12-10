"""A5 circle 5: shoulder button gold by SHAPE (PROVEN C6), not texture. The sculpted button (outer ring + dome) was
measured straight on (view along its normal N, a5 radial depth profile: dome to r 1.2, ring plateau 1.35-1.95, wall
foot ~2.3 mm). Cylinder cut |(p-C) x N| = R (conforming), button disc (r < R, w > -WMIN) -> gold; texture gold in
r < RZ outside the disc -> white.  usage (cwd work/): a5_button.py in.npz out.npz [R RZ]"""
import sys, json, numpy as np
from pathlib import Path
ROOT = Path(__file__).resolve().parents[4]; sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / "scripts"))
from pipeline import conforming_cut as CC
IN, OUT = sys.argv[1], sys.argv[2]
R = float(sys.argv[3]) if len(sys.argv) > 3 else 2.25
RZ = float(sys.argv[4]) if len(sys.argv) > 4 else 4.0
C = np.array([16.111, -2.195, 76.038]); N = np.array([0.987, 0.025, 0.159]); N /= np.linalg.norm(N)
WMIN = 2.0
z = dict(np.load(IN)); V = z["v"].astype(float); F = z["f"].astype(np.int64); L = z["l"].astype(np.int64)
def loc(p):
    q = p - C; w = q @ N; r = np.linalg.norm(q - np.outer(w, N), axis=1); return r, w
rv_, wv = loc(V)
sv = np.where((rv_ < R + 1.0) & (wv > -WMIN - 0.5) & (wv < 0.5), rv_ - R, np.nan)
pid = np.arange(len(F))
V2, F2, arrs, ncut = CC.split(V, F, sv, [L, pid]); L2, pid = arrs
c2 = V2[F2].mean(1); ar2 = np.linalg.norm(np.cross(V2[F2[:, 1]] - V2[F2[:, 0]], V2[F2[:, 2]] - V2[F2[:, 0]]), axis=1) / 2
r2, w2 = loc(c2)
zone = (r2 < RZ) & (w2 > -WMIN - 0.5) & (w2 < 0.5)
was_gold = zone & (L2 == 3)
L2[was_gold] = 2
btn = (r2 < R) & (w2 > -WMIN) & (w2 < 0.5)
L2[btn] = 3
E = np.sort(np.r_[F2[:, [0, 1]], F2[:, [1, 2]], F2[:, [2, 0]]], 1); _, cnt = np.unique(E, axis=0, return_counts=True)
info = dict(centre=C.tolist(), normal=N.round(3).tolist(), R=R, rz=RZ, cut_faces=int(ncut),
            old_gold_in_zone_mm2=round(float(ar2[was_gold].sum()), 2), button_mm2=round(float(ar2[btn].sum()), 2),
            white_to_gold_mm2=round(float(ar2[btn & ~was_gold].sum()), 2), gold_to_white_mm2=round(float(ar2[was_gold & ~btn].sum()), 2),
            edges_not2=int((cnt != 2).sum()), faces=int(len(F2)))
print(json.dumps(info))
out = {k: z[k] for k in z}
for k in ("rgb", "parent", "kind", "protect"):
    if k in z and len(z[k]) == len(F):
        out[k] = z[k][pid]
out.update(v=V2.astype(np.float32), f=F2.astype(np.int32), l=L2.astype(np.int16))
np.savez(OUT, **out); json.dump(info, open("a5_button.json", "w"), indent=1)
