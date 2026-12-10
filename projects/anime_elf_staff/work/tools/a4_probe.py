"""A4 probe: owner circles (raised-arm sleeve patch, belt middle) -> 3D points from the art-camera hero (yaw -20),
close-up crops flat + grey.  usage: a4_probe.py figure.npz PFX"""
import sys, json, numpy as np
sys.path.insert(0, __file__.replace("\\", "/").rsplit("/", 1)[0]); import rv
NPZ, PFX = sys.argv[1], sys.argv[2]
fz, sz = np.load(NPZ), np.load("staff_a3b_col.npz")
FV, FF = fz["v"], fz["f"]; FL = fz["l"].astype(np.int16).copy(); FL[FL == 5] = 3
SL = sz["l"].astype(np.int16).copy(); SL[np.isin(sz["kind"], [2, 3])] = 3
AV = np.vstack([FV, sz["v"]]); AF = np.vstack([FF, sz["f"] + len(FV)]); AL = np.r_[FL, SL]
lk = rv.Look(AV, AF, AL)
lo, hi = AV.min(0), AV.max(0); c = (lo + hi) / 2; half = float(hi[2] - lo[2]) / 2 * 1.04
ids, cam = lk.ids(c, half, yaw=-20, elev=0, W=1000, Hh=1800); ids = np.asarray(ids).astype(np.int64)
pts = {"sleeve": (485, 857), "belt": (479, 1077)}
out = {}
for nm, (x, y) in pts.items():
    win = ids[y - 6:y + 7, x - 6:x + 7].ravel(); win = win[(win >= 0) & (win < len(FF))]
    f0 = int(np.bincount(win).argmax()); p = FV[FF[f0]].mean(0); out[nm] = dict(face=f0, p=p.round(2).tolist(), lab=int(FL[f0]))
    tiles = []
    for yw in (-20, -45, 10):
        for mode in ("flat", "grey"):
            im, _ = lk.shot(p, 7 if nm == "sleeve" else 9, yaw=yw, elev=0, W=600, mode=mode); tiles.append(rv.label(im, f"{PFX} {nm} {mode} y{yw}"))
    rv.grid(tiles, 6).save(f"renders/{PFX}_{nm}_close.png")
print(json.dumps(out)); json.dump(out, open(f"{PFX}_probe.json", "w"))
