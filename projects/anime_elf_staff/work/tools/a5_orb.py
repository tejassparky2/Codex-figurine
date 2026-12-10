"""A5 circle 1: staff orb all RED (art). Sphere fit on the orb (kind 0 red faces near the circled point), conforming
cut at |p-c| = R + TOL, then every kind-0 face inside it -> red (5). The crescent (kind 2/3) and the gold holder stay.
usage (cwd work/): a5_orb.py staff_a3b_col.npz staff_a5.npz"""
import sys, json, numpy as np
from pathlib import Path
ROOT = Path(__file__).resolve().parents[4]; sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / "scripts"))
from pipeline import conforming_cut as CC
IN, OUT = sys.argv[1], sys.argv[2]; TOL = float(sys.argv[3]) if len(sys.argv) > 3 else 0.12
z = dict(np.load(IN)); V = z["v"].astype(float); F = z["f"].astype(np.int64); L = z["l"].astype(np.int64); K = z["kind"].astype(np.int64)
P0 = np.array(json.load(open("a5_points.json"))["orb"]["p"])
c = V[F].mean(1)
sel = (L == 5) & (K == 0) & (np.linalg.norm(c - P0, axis=1) < 8)
X = c[sel]
for it in range(4):                       # algebraic sphere fit, then trim outliers
    A = np.c_[2 * X, np.ones(len(X))]; b = (X ** 2).sum(1)
    s, *_ = np.linalg.lstsq(A, b, rcond=None); cen = s[:3]; R = np.sqrt(s[3] + cen @ cen)
    res = np.linalg.norm(X - cen, axis=1) - R
    X = X[np.abs(res) < max(3 * np.std(res), 0.05)]
res_all = np.linalg.norm(c[sel] - cen, axis=1) - R
ar = np.linalg.norm(np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]), axis=1) / 2
on = (K == 0) & (np.abs(np.linalg.norm(c - cen, axis=1) - R) < TOL)
gold_on = on & (L == 3)
print("sphere", cen.round(3), round(R, 3), "res p50/p95", np.percentile(np.abs(res_all), [50, 95]).round(3), "gold on sphere mm2", round(float(ar[gold_on].sum()), 2))
dv = np.linalg.norm(V - cen, axis=1)
sv = np.where(np.abs(dv - R) < 1.0, dv - (R + TOL), np.nan)
pid = np.arange(len(F))
arrs = [L, K, pid]
V2, F2, arrs, ncut = CC.split(V, F, sv, arrs); L2, K2, pid = arrs
c2 = V2[F2].mean(1); d2 = np.linalg.norm(c2 - cen, axis=1)
ar2 = np.linalg.norm(np.cross(V2[F2[:, 1]] - V2[F2[:, 0]], V2[F2[:, 2]] - V2[F2[:, 0]]), axis=1) / 2
m = (K2 == 0) & (d2 < R + TOL) & (L2 == 3)
L2[m] = 5
# open-edge check
E = np.sort(np.r_[F2[:, [0, 1]], F2[:, [1, 2]], F2[:, [2, 0]]], 1); _, cnt = np.unique(E, axis=0, return_counts=True)
info = dict(centre=cen.round(3).tolist(), R=round(float(R), 3), fit_res_p95=round(float(np.percentile(np.abs(res_all), 95)), 3), tol=TOL,
            cut_faces=int(ncut), gold_to_red_mm2=round(float(ar2[m].sum()), 2), edges_not2=int((cnt != 2).sum()),
            faces=int(len(F2)), orb_red_mm2=round(float(ar2[(K2 == 0) & (d2 < R + TOL) & (L2 == 5)].sum()), 1), sphere_area=round(float(4 * np.pi * R * R), 1))
print(json.dumps(info))
out = {k: z[k] for k in z}
out.update(v=V2.astype(np.float32), f=F2.astype(np.int32), l=L2.astype(np.int16), kind=K2.astype(np.int8), rgb=z["rgb"][pid], parent=z["parent"][pid])
np.savez(OUT, **out); json.dump(info, open("a5_orb.json", "w"), indent=1)
