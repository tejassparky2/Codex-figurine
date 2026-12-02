"""Glue check for the six per-person parts, put together as in the model (= as in the approved art).
For every pair of parts that touch: the glue area (surface of A within 0.3 / 0.6 mm of B), the gap there, and where
it is.  For every part: the flat sole area on the floor and the floor height (all feet must stand on one plane).
usage: python glue_check.py [parts_dir] [--json out.json]
"""
import itertools
import json
import sys
from pathlib import Path

import numpy as np
from scipy.spatial import cKDTree

H = Path(__file__).resolve().parents[1]
NAMES = ["grandpa", "grandma", "dad", "girl", "mom", "boy"]
pdir = H / (sys.argv[1] if len(sys.argv) > 1 and not sys.argv[1].startswith("--") else "parts")
P = {}
for n in NAMES:
    z = np.load(pdir / f"{n}.npz")
    V, F = z["v"].astype(float), z["f"].astype(np.int64)
    a = V[F]
    nrm = np.cross(a[:, 1] - a[:, 0], a[:, 2] - a[:, 0])
    ar = np.linalg.norm(nrm, axis=1) / 2
    P[n] = dict(V=V, F=F, c=a.mean(1), area=ar, n=nrm / (2 * ar[:, None] + 1e-12),
                pts=np.r_[V, a.mean(1)], lo=V.min(0), hi=V.max(0))
floor = min(P[n]["lo"][2] for n in NAMES)
res = {"floor_z": round(float(floor), 3), "parts": {}, "joints": []}
print(f"floor (lowest sole) z = {floor:.3f} mm")
for n in NAMES:
    p = P[n]
    sole = (p["c"][:, 2] < floor + 0.05) & (p["n"][:, 2] < -0.95)
    near = (p["c"][:, 2] < floor + 1.0) & (p["n"][:, 2] < -0.5)
    res["parts"][n] = dict(z_min=round(float(p["lo"][2]), 3), height=round(float(p["hi"][2] - floor), 2),
                           sole_flat_mm2=round(float(p["area"][sole].sum()), 1),
                           underside_mm2=round(float(p["area"][near].sum()), 1))
    print(f"{n:8s} lowest point z {p['lo'][2]:.3f} (vs floor {p['lo'][2] - floor:+.3f}), height {p['hi'][2] - floor:.1f} mm, "
          f"flat sole on the floor {p['area'][sole].sum():.0f} mm2 (of {p['area'][near].sum():.0f} mm2 underside)")
trees = {n: cKDTree(P[n]["pts"]) for n in NAMES}
for a, b in itertools.combinations(NAMES, 2):
    A, B = P[a], P[b]
    if (A["lo"] > B["hi"] + 1).any() or (B["lo"] > A["hi"] + 1).any():
        continue
    for x, y in ((a, b), (b, a)):
        X = P[x]
        cand = np.all((X["c"] > P[y]["lo"] - 1) & (X["c"] < P[y]["hi"] + 1), axis=1)
        idx = np.flatnonzero(cand)
        if not len(idx):
            continue
        d, _ = trees[y].query(X["c"][idx], distance_upper_bound=2.5)
        if x == a:
            dA, iA = d, idx
        else:
            dB, iB = d, idx
    if not np.isfinite(dA).any() and not np.isfinite(dB).any():
        continue
    a03 = float(A["area"][iA[dA <= 0.3]].sum())
    a06 = float(A["area"][iA[dA <= 0.6]].sum())
    b03 = float(B["area"][iB[dB <= 0.3]].sum())
    zone = iA[dA <= 0.6]
    if a06 < 1.0:
        continue
    gap = dA[dA <= 0.6]
    cz = A["c"][zone]
    j = dict(a=a, b=b, area_le_0p3_mm2=round(min(a03, b03), 1), area_le_0p6_mm2=round(a06, 1),
             gap_median_mm=round(float(np.median(gap)), 3), gap_p90_mm=round(float(np.percentile(gap, 90)), 3),
             z_range=[round(float(cz[:, 2].min() - floor), 1), round(float(cz[:, 2].max() - floor), 1)],
             centre=[round(float(v), 1) for v in cz.mean(0)])
    res["joints"].append(j)
    print(f"{a:8s} <-> {b:8s}: glue area {j['area_le_0p3_mm2']:6.1f} mm2 within 0.3 mm, {a06:6.1f} within 0.6 mm; "
          f"gap median {j['gap_median_mm']:.2f} mm (90% {j['gap_p90_mm']:.2f}); height {j['z_range'][0]}-{j['z_range'][1]} mm")
if "--json" in sys.argv:
    json.dump(res, open(sys.argv[sys.argv.index("--json") + 1], "w"), indent=1)
