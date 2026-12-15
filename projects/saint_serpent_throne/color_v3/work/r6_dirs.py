"""r6: removal-direction search for the hip coil loops. A loop surface face can come off along d only if nothing lies in
front of it along d: render face ids looking ALONG -d (camera on the +d side) and count which loop faces are seen.
loop faces = the loop pieces' outer faces + the coil black still on the saint at z 45-80.  Prints, per loop, the best
directions by covered area."""
import sys, json, glob
import numpy as np
sys.path[:0] = ["tools", "../../../../scripts"]; import rv, pal, meshops
pre = sys.argv[1]
parts = [f"{pre}_saint.npz", f"{pre}_serpent.npz", f"{pre}_pot.npz"] + sorted(glob.glob(f"{pre}_loop*.npz"))
Vs, Fs, Ls, tag = [], [], [], []; off = 0
for p in parts:
    z = np.load(p); f = z["f"].astype(np.int64); cap = z["cap"].astype(bool); v = z["v"]; c = v[f].mean(1)
    if p.endswith("_saint.npz"): t = np.where((z["l"] == pal.BLACK) & ~cap & (c[:, 2] > 45) & (c[:, 2] < 80), np.sign(c[:, 0]).astype(int), 0)
    elif "_loop" in p: t = np.where(~cap, np.sign(c[:, 0]).astype(int), 0)
    else: t = np.zeros(len(f), int)
    t = np.where((t > 0) & (c[:, 0] < 30), 2, t)            # the strip at x 16-30 separate from the right loop
    Vs.append(v); Fs.append(f + off); Ls.append(z["l"].astype(np.int64)); tag.append(t); off += len(v)
V = np.vstack(Vs); F = np.vstack(Fs); L = np.concatenate(Ls); T = np.concatenate(tag)
ar = meshops.face_areas(V, F)
lk = rv.Look(V, F, L, pal.PREVIEW_HEX)
tot = {k: float(ar[T == k].sum()) for k in (-1, 1, 2)}
res = []
for yaw in range(-90, 91, 15):
    for el in (-40, -20, 0, 20, 40, 60):
        ids, _ = lk.ids(np.array([0, 0, 57.0]), 40, yaw, el, 800, 800)
        ids = np.unique(np.asarray(ids).ravel()); ids = ids[(ids >= 0) & (ids < len(F))]
        seen = np.zeros(len(F), bool); seen[ids] = True
        res.append({"yaw": yaw, "el": el, **{str(k): round(float(ar[seen & (T == k)].sum()) / tot[k], 3) for k in (-1, 1, 2)}})
out = {"total_mm2": {str(k): round(v, 1) for k, v in tot.items()}}
for k, nm in ((-1, "left"), (1, "right"), (2, "strip")):
    best = sorted(res, key=lambda r: -r[str(k)])[:4]; out[nm] = [(r["yaw"], r["el"], r[str(k)]) for r in best]
print(json.dumps(out)); json.dump({"best": out, "all": res}, open(f"{pre}_dirs.json", "w"), indent=1)
