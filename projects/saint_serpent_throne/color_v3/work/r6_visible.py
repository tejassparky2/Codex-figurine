"""r6: which coil-black faces left on the saint side are visible at all? (assembly saint + serpent + loops + pot, face-id
renders from yaw -90..90 step 15 at elevation -15, 0, 20, 45, 70, and yaw 120..240 at 0/30)"""
import sys, json, glob
import numpy as np
sys.path.insert(0, "tools"); import rv, pal
pre = sys.argv[1]
parts = [f"{pre}_saint.npz", f"{pre}_serpent.npz", f"{pre}_pot.npz"] + sorted(glob.glob(f"{pre}_loop*.npz"))
Vs, Fs, Ls = [], [], []; off = 0; ns = None
for p in parts:
    z = np.load(p); cap = z["cap"].astype(bool); f = z["f"].astype(np.int64)
    if ns is None:
        sv = z["v"]; sf = f; sl = z["l"].astype(np.int64); scap = cap; ns = len(f)
    Vs.append(z["v"]); Fs.append(f + off); Ls.append(z["l"].astype(np.int64)); off += len(z["v"])
V = np.vstack(Vs); F = np.vstack(Fs); L = np.concatenate(Ls)
lk = rv.Look(V, F, L, pal.PREVIEW_HEX); c = (V.min(0) + V.max(0)) / 2
seen = np.zeros(len(F), np.int32)
views = [(y, e) for y in range(-90, 91, 15) for e in (-15, 0, 20, 45, 70)] + [(y, e) for y in range(120, 241, 30) for e in (0, 30)]
for y, e in views:
    ids, _ = lk.ids(c, 80, y, e, 900, 1300)
    ids = np.asarray(ids).ravel(); ids = ids[(ids >= 0) & (ids < len(F))]
    np.add.at(seen, ids, 1)
sc = sv[sf].mean(1)
blk = (sl == pal.BLACK) & ~scap & (sc[:, 2] < 108)
sys.path.insert(0, "../../../../scripts"); import meshops
ar = meshops.face_areas(sv, sf)
vis = blk & (seen[:ns] > 0)
rep = {"saint_black_mm2": round(float(ar[blk].sum()), 1), "visible_mm2": round(float(ar[vis].sum()), 1), "hidden_mm2": round(float(ar[blk & ~vis].sum()), 1),
       "visible_in_front_views_mm2": None}
np.save(f"{pre}_saint_seen.npy", seen[:ns])
print(json.dumps(rep))
