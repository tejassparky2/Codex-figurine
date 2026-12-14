"""Bride CLEAN contact sheets: per region and view, BEFORE | AFTER | CHANGED (magenta = faces whose colour changed),
lit filament colours.  AFTER may be refined (its `parent` maps faces to BEFORE).  -> color_v8/renders/clean_bride_<region>.jpg
usage: sweep.py before.npz after.npz [region,...] [W=330]"""
import sys
from pathlib import Path
import numpy as np
H = Path(__file__).resolve().parent
sys.path.insert(0, str(H.parents[1]))
import rv
A = np.load(sys.argv[1]); B = np.load(sys.argv[2])
want = sys.argv[3].split(",") if len(sys.argv) > 3 and sys.argv[3] != "all" else None
W = int(sys.argv[4]) if len(sys.argv) > 4 else 330
LA = A["l"].astype(np.int16); LB = B["l"].astype(np.int16)
par = B["parent"] if "parent" in B.files else (np.load(sys.argv[5]) if len(sys.argv) > 5 else (np.arange(len(LB)) if len(LB) == len(LA) else None))
LC = LB.copy()
if par is not None:
    pp = np.where(par >= 0, par, 0); LC[(LB != LA[pp]) | (par < 0)] = 8
H8 = list(rv.HEXPV); H8[3] = "#EFC13A"; H8[0] = "#E6BAA8"
la = rv.Look(A["v"], A["f"], LA, H8); lb = rv.Look(B["v"], B["f"], LB, H8)
R = {
 "face":      ([15.8, -6.5, 174.0], 6.5, [(0, 0), (-35, 0), (35, 0), (-60, 0), (60, 0), (-90, 0), (90, 0), (0, -25), (0, 25)]),
 "eyes":      ([15.8, -6.0, 174.6], 3.6, [(0, 0), (-35, 0), (35, 0), (0, -15), (0, 15)]),
 "mouth_nose":([15.8, -8.0, 170.2], 3.4, [(0, 0), (-35, 0), (35, 0), (-60, 0), (60, 0), (0, -25)]),
 "brows_bindi":([15.8, -6.0, 179.0], 4.8, [(0, 0), (-35, 0), (35, 0), (0, 30)]),
 "hairline":  ([16.5, -1.0, 182.5], 8.0, [(0, 25), (0, 55), (-35, 20), (35, 20), (-90, 10), (90, 10)]),
 "hair_back": ([17.8, 10.0, 172.0], 13.0, [(180, 0), (135, 0), (-135, 0), (90, 0), (-90, 0), (180, 35), (180, -20)]),
 "earR":      ([8.3, 6.9, 165.5], 5.5, [(0, 0), (35, 0), (60, 0), (90, 0), (-35, 0), (180, 0), (0, -25)]),
 "earL":      ([26.1, 4.8, 165.3], 5.5, [(0, 0), (-35, 0), (-60, 0), (-90, 0), (35, 0), (180, 0), (0, -25)]),
 "necklaces": ([17.5, -8.0, 148.0], 11.0, [(0, 0), (-35, 0), (35, 0), (-60, 0), (60, 0), (0, -25), (0, 25)]),
 "neck_blouse":([18.0, 2.0, 152.0], 12.0, [(90, 0), (-90, 0), (180, 0), (135, 0), (-135, 0)]),
 "hand_L":    ([0.6, -13.8, 128.5], 10.0, [(0, 0), (35, 0), (60, 0), (90, 0), (-35, 0), (180, 0), (0, -25), (0, 25)]),
 "hand_R":    ([39.6, -3.7, 121.8], 10.0, [(0, 0), (-35, 0), (-60, 0), (-90, 0), (35, 0), (180, 0), (0, -25), (0, 25)]),
 "hand_front":([24.0, -17.7, 106.0], 9.0, [(0, 0), (-35, 0), (35, 0), (-60, 0), (60, 0), (0, -25), (0, 25)]),
 "waist":     ([20.0, -8.0, 112.0], 16.0, [(0, 0), (-35, 0), (35, 0), (-90, 0), (90, 0), (180, 0)]),
 "saree_front":([16.0, -10.0, 60.0], 34.0, [(0, 0), (-35, 0), (35, 0), (0, -25), (0, 20)]),
 "pallu":     ([30.0, 6.0, 85.0], 38.0, [(-60, 0), (-90, 0), (-135, 0), (180, 0), (135, 0), (90, 0)]),
 "hem_feet":  ([17.0, -6.0, 8.0], 22.0, [(0, 10), (-35, 10), (35, 10), (180, 10), (0, -60), (90, 10), (-90, 10)]),
 "whole":     ([17.0, 0.0, 95.0], 98.0, [(0, 0), (-35, 0), (35, 0), (-90, 0), (90, 0), (180, 0), (-135, 0), (135, 0)]),
}
for name, (c, half, views) in R.items():
    if want and name not in want: continue
    tiles = []
    for (yw, el) in views:
        ia = la.shot(c, half, yw, el, W, mode="lit", ss=2)[0].convert("RGB")
        lb.set_labels(LB); ib = lb.shot(c, half, yw, el, W, mode="lit", ss=2)[0].convert("RGB")
        lb.set_labels(LC); ic = lb.shot(c, half, yw, el, W, mode="lit", ss=2)[0].convert("RGB"); lb.set_labels(LB)
        tiles += [rv.label(ia, f"{name} BEFORE y{yw} e{el}"), rv.label(ib, "AFTER"), rv.label(ic, "changed")]
    rv.grid(tiles, 6 if len(tiles) > 9 else 3).save(H.parents[1] / f"renders/clean_bride_{name}.jpg", quality=88)
    print(name, len(views), "views", flush=True)
