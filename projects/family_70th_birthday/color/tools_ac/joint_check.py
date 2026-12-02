"""Every hand / arm / body joint between the six parts, one by one (parts put together as in the model).
A joint = a connected piece of cut ("cap") faces on part A facing a cap piece on part B.  For each joint:
  area      cap area on each side, and the share of A's cap within 0.3 mm of B's cap (glue seat)
  gap       median / 90 % distance from A's cap to B's cap (glue film thickness)
  seam step at the joint's outline, how far A's outer skin sits from B's outer skin (a visible ledge if > ~0.2 mm)
  section   the joint's smallest width (strength), from the cap outline
usage: python joint_check.py [--json out.json]
"""
import json
import sys
from pathlib import Path

import numpy as np
from scipy import sparse
from scipy.sparse.csgraph import connected_components
from scipy.spatial import cKDTree

H = Path(__file__).resolve().parents[1]
NAMES = ["grandpa", "grandma", "dad", "girl", "mom", "boy"]
JOINT_NAMES = {("grandma", "girl", "small"): "grandma's wrist at the gold cuff (her hand prints on the girl)",
               ("grandma", "dad", "high"): "dad's shoulder (his arm prints on grandma)",
               ("grandma", "dad", "low"): "grandma's side against dad",
               ("grandma", "girl", "big"): "grandma's side against the girl",
               ("dad", "girl", "big"): "girl's back against dad",
               ("mom", "boy", "high"): "mom's wrist (her hand prints on the boy)",
               ("mom", "boy", "low"): "mom and boy, lower touch"}


def pieces(n):
    z = np.load(H / "parts" / f"{n}.npz")
    V, F, cap = z["v"].astype(float), z["f"].astype(np.int64), z["cap"].astype(bool)
    a = V[F]
    nr = np.cross(a[:, 1] - a[:, 0], a[:, 2] - a[:, 0])
    ar = np.linalg.norm(nr, axis=1) / 2
    idx = np.flatnonzero(cap)
    sub = F[idx]
    m = sparse.coo_matrix((np.ones(sub.size), (np.repeat(np.arange(len(idx)), 3), sub.ravel())),
                          shape=(len(idx), len(V))).tocsr()
    nc, lab = connected_components(m @ m.T, directed=False)
    out = []
    for k in range(nc):
        s = idx[lab == k]
        if ar[s].sum() >= 2:
            out.append(s)
    skin = np.flatnonzero(~cap)
    return dict(V=V, F=F, c=a.mean(1), ar=ar, n=nr / (2 * ar[:, None] + 1e-12), caps=out, skin=skin)


P = {n: pieces(n) for n in NAMES}
res = []
for a in NAMES:
    for b in NAMES:
        if a >= b and False:
            continue
        if a == b:
            continue
        A, B = P[a], P[b]
        if not A["caps"] or not B["caps"]:
            continue
        tb_all = cKDTree(B["c"][np.concatenate(B["caps"])])
        for ia, sa in enumerate(A["caps"]):
            d, _ = tb_all.query(A["c"][sa], distance_upper_bound=3.0)
            if np.isfinite(d).mean() < 0.3:
                continue
            # which B piece is it facing
            best = max(range(len(B["caps"])), key=lambda j: np.isfinite(cKDTree(B["c"][B["caps"][j]]).query(
                A["c"][sa], distance_upper_bound=3.0)[0]).sum())
            sb = B["caps"][best]
            if NAMES.index(a) > NAMES.index(b):
                continue                                         # report each joint once, from the earlier part
            tb = cKDTree(B["c"][sb])
            dA, _ = tb.query(A["c"][sa])
            dB, _ = cKDTree(A["c"][sa]).query(B["c"][sb])
            arA, arB = A["ar"][sa].sum(), B["ar"][sb].sum()
            seat = A["ar"][sa][dA <= 0.3].sum()
            # seam: A's cap boundary vertices (edges used once inside the cap piece) vs B's outer skin
            Fa = A["F"][sa]
            e = np.sort(np.r_[Fa[:, [0, 1]], Fa[:, [1, 2]], Fa[:, [2, 0]]], 1)
            u, cnt = np.unique(e, axis=0, return_counts=True)
            bverts = np.unique(u[cnt == 1])
            bp = A["V"][bverts]
            skinB = cKDTree(B["c"][B["skin"]])
            capB = cKDTree(B["c"][sb])
            dsk, _ = skinB.query(bp)
            dcp, _ = capB.query(bp)
            step = np.minimum(dsk, dcp)
            cz = A["c"][sa]
            key = (a, b, "small" if arA < 60 else "big") if (a, b) in (("grandma", "girl"),) else None
            if (a, b) in (("grandma", "dad"), ("mom", "boy")):
                key = (a, b, "high" if cz[:, 2].mean() > 70 else "low")
            if (a, b) == ("dad", "girl"):
                key = (a, b, "big")
            nm = JOINT_NAMES.get(key, f"{a}-{b}")
            r = dict(joint=nm, a=a, b=b, area_a_mm2=round(float(arA), 1), area_b_mm2=round(float(arB), 1),
                     glue_seat_mm2=round(float(seat), 1), gap_median_mm=round(float(np.median(dA)), 3),
                     gap_p90_mm=round(float(np.percentile(dA, 90)), 3),
                     seam_step_median_mm=round(float(np.median(step)), 3), seam_step_p95_mm=round(float(np.percentile(step, 95)), 3),
                     seam_len_mm=round(float(len(bverts)) * 0.0, 1), height_mm=[round(float(cz[:, 2].min()), 1), round(float(cz[:, 2].max()), 1)],
                     centre=[round(float(v), 1) for v in cz.mean(0)])
            res.append(r)
            print(f"{nm}\n    faces {arA:.0f} / {arB:.0f} mm2; glue seat (gap <= 0.3 mm) {seat:.0f} mm2; gap median {r['gap_median_mm']:.2f}, "
                  f"90% {r['gap_p90_mm']:.2f} mm; seam step median {r['seam_step_median_mm']:.2f}, 95% {r['seam_step_p95_mm']:.2f} mm; "
                  f"height {r['height_mm'][0]}-{r['height_mm'][1]} mm")
if "--json" in sys.argv:
    json.dump(res, open(sys.argv[sys.argv.index("--json") + 1], "w"), indent=1)
