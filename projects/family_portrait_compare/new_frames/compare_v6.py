"""The one-piece candidates that v6 was compared with (2026-12-03): the v4/v5 pair in one piece, on slicer supports,
(s) standing as worn (the v5 position) and (a) upside down, standing on the brow bar.  Writes one plate per candidate
(dad and mom) for slice6.sh, then gcode_overhang.py and gcode_columns.py judge the G-code.
usage: python compare_v6.py <out_dir>
"""
import sys
from pathlib import Path

import numpy as np

H = Path(__file__).resolve().parent
sys.path.insert(0, str(H.parents[2] / "scripts"))
sys.path.insert(0, str(H))
import mesh3mf  # noqa: E402
from export5 import BLACK, contact, decimate, rot  # noqa: E402

if len(sys.argv) < 2 or sys.argv[1] in ("-h", "--help"):
    print(__doc__)
    sys.exit(0)
out = Path(sys.argv[1])
out.mkdir(parents=True, exist_ok=True)
cands = {"s_standing": [], "a_upside_down": []}
for i, name in enumerate(("dad", "mom")):
    q = np.load(H / f"new4one_{name}.npz")
    r, u, d, p0 = q["r"], q["u"], q["d"], q["p0"]
    V = q["pair_v"].astype(np.float64)
    L = np.c_[(V - p0) @ r, (V - p0) @ d, (V - p0) @ u]
    L, F = decimate(L, q["pair_f"].astype(np.int64))
    for key, flip in (("s_standing", 0.0), ("a_upside_down", np.pi)):
        B = L @ rot([0, 1, 0], flip).T
        best = None
        for deg in np.arange(-20, 20.01, 0.5):              # roll for the largest plate contact, as v4 and v5 did
            P = B @ rot([0, 1, 0], np.radians(deg)).T
            P[:, 2] -= P[:, 2].min()
            c = contact(P, F)
            if best is None or c > best[0]:
                best = (c, deg, P)
        P = best[2]
        P[:, :2] -= (P[:, :2].min(0) + P[:, :2].max(0)) / 2
        print(name, key, "roll", best[1], "plate contact %.1f mm2" % best[0], "size", np.ptp(P, 0).round(1))
        cands[key].append((P + np.array([128.0 + (i - 0.5) * 66.0, 128.0, 0]), F, None))
for key, objs in cands.items():
    mesh3mf.write_bambu_project(out / f"cand_{key}.3mf", objs, [BLACK], name=key)
    print("wrote", out / f"cand_{key}.3mf")
