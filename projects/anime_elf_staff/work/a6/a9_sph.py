import sys, json, numpy as np
sys.argv = ["x"]; exec(open("tools/a9_clay.py").read().split("DATA = {}")[0])
for nm, e in EJ.items():
    out = -1.0 if nm == "eye_L" else 1.0; ic = np.array(e["iris_c_ab"], float); Ri = float(e["iris_r"])
    ctr = (ic[0] + out * 0.8, ic[1] + 0.5); half = 8.0
    g, hit, Hm, AA, BB, LB = grid_of(ctr, half); P = g["P"]; rr = np.hypot(AA - ic[0], BB - ic[1])
    for name, sel0 in (("white", hit & (LB == WH) & (rr < 6.5) & (rr > Ri - 0.3)), ("white+iris", hit & np.isin(LB, [WH, BK]) & (rr < Ri + 1.5)), ("iris", hit & (rr < Ri - 0.3))):
        sel = sel0; rows = []
        for tol in (0.3, 0.2, 0.12, 0.08, 0.08):
            cs, rs = fit_sphere(P[sel]); res = np.where(hit, np.linalg.norm(np.nan_to_num(P) - cs, axis=2) - rs, 9.0)
            sel = hit & (np.abs(res) < tol) & (rr < 6.5); rows.append(f"{rs:.2f}/{int(sel.sum())}")
        r0 = np.where(sel0, res, np.nan)
        print(nm, name, rows, "c_ab", np.round([(cs - o) @ eu, (cs - o) @ ev, (cs - o) @ en], 2), "|res| med on white", np.round(np.nanmedian(np.abs(np.where(hit & (LB == WH) & (rr < 6.5), res, np.nan))), 3))
from PIL import Image
tiles = []
DATA = {}; exec(open("tools/a9_clay.py").read().split("DATA = {}")[1].split("def eye_masks")[0].replace("log(nm", "print(nm"))
for nm in EJ:
    d = DATA[nm]; g = d["g"]; P = g["P"]; res = np.where(d["hit"], np.linalg.norm(np.nan_to_num(P) - d["cs"], axis=2) - d["rs"], 0)
    im = np.clip(128 + res * 300, 0, 255).astype(np.uint8); im = np.stack([im] * 3, -1); im[d["O"] ^ ndi.binary_erosion(d["O"])] = [255, 0, 0]
    tiles.append(Image.fromarray(im))
Image.fromarray(np.hstack([np.asarray(t) for t in tiles])).save("a6/a9_dbg_res.png")
