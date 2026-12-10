"""r1g g7: black areas per feature r1f vs r1g, and where labels changed (by r1f kind). out: work/g7_areas.json"""
import sys, json
from pathlib import Path
HG = Path(__file__).resolve().parent
sys.path.insert(0, str(HG.parent / "color_r1")); import numpy as np, job, meshops  # noqa: E401,E402
h = job.head(); o, eu = h["origin"], h["right"]
def stats(p):
    z = np.load(p); V = z["v"].astype(float); F = z["f"].astype(np.int64); L = z["l"]; K = z["kind"]
    A = meshops.face_areas(V, F); a = (V[F].mean(1) - o) @ eu; bk = L == 1
    return {"brow_img_left": round(float(A[bk & (K == 2) & (a < 0)].sum()), 2), "brow_img_right": round(float(A[bk & (K == 2) & (a > 0)].sum()), 2),
            "moustache": round(float(A[bk & (K == 3)].sum()), 2)}, z, A, L, K
sf, zf, Af, Lf, Kf = stats(HG.parent / "color_r1f/final_r1f.npz"); sg, zg, Ag, Lg, Kg = stats(HG / "final_r1g.npz")
src = zg["orig_r1f"]; chg = Lg != Lf[src]; kk = Kf[src]
out = {"r1f_black_mm2": sf, "r1g_black_mm2": sg,
       "changed_mm2_by_r1f_kind": {int(k): round(float(Ag[chg & (kk == k)].sum()), 3) for k in np.unique(kk[chg])},
       "eyes_kind1_changed_mm2": round(float(Ag[chg & (kk == 1)].sum()), 4),
       "label_changes": {f"{a}->{b}": round(float(Ag[chg & (Lf[src] == a) & (Lg == b)].sum()), 3) for a in range(4) for b in range(4)
                         if a != b and (chg & (Lf[src] == a) & (Lg == b)).any()}}
json.dump(out, open(HG / "work/g7_areas.json", "w"), indent=1); print(json.dumps(out))
