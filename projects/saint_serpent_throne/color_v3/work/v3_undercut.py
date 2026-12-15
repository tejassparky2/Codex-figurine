"""v3 locator for the saint|serpent undercut (glue_fit --slide FAILED: 2073 mm3 after 2 mm along the best axis +y).
Column test along +y on a 1 mm (x, z) grid: a column where saint surface lies BEHIND the front-most serpent surface by
> 0.5 mm holds saint material behind serpent material (the serpent cannot slide back off it). Reports the area and
where. usage: v3_undercut.py SAINT.npz SERPENT.npz"""
import sys, json, numpy as np
a, b = np.load(sys.argv[1]), np.load(sys.argv[2])
ca = a["v"][a["f"]].mean(1); cb = b["v"][b["f"]].mean(1)
def bins(c): return np.floor(c[:, 0]).astype(int) + 100, np.floor(c[:, 2]).astype(int)
ia, ja = bins(ca); ib, jb = bins(cb)
SA = np.full((201, 160), -1e9); np.maximum.at(SA, (ia, ja), ca[:, 1])     # rear-most saint y per column
SB = np.full((201, 160), 1e9); np.minimum.at(SB, (ib, jb), cb[:, 1])       # front-most serpent y per column
bad = (SA > SB + 0.5) & (SA > -1e8) & (SB < 1e8)
ii, jj = np.nonzero(bad)
rep = {"blocked_columns_mm2": int(bad.sum()), "x_range": [int(ii.min()) - 100, int(ii.max()) - 100] if len(ii) else None,
       "z_range": [int(jj.min()), int(jj.max())] if len(jj) else None,
       "by_z_band_mm2": {f"{z0}-{z0+20}": int(((jj >= z0) & (jj < z0 + 20)).sum()) for z0 in range(0, 160, 20)},
       "by_x_side_mm2": {"x<-20": int((ii - 100 < -20).sum()), "|x|<=20": int((np.abs(ii - 100) <= 20).sum()), "x>20": int((ii - 100 > 20).sum())},
       "depth_p50_p95_mm": [round(float(np.percentile((SA - SB)[bad], 50)), 2), round(float(np.percentile((SA - SB)[bad], 95)), 2)] if bad.any() else None}
print(json.dumps(rep)); json.dump(rep, open("v3_undercut.json", "w"), indent=1)
