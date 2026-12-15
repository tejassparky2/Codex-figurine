"""tseg 4: stray seam colours -> the part's own nearest colour (like r7_post).  Palettes: saint skin/orange/red/white/black/
brown (black = eyes, hair; brown = the seat block Tripo put on him), cobra black/orange/white/brown, pot gold.  Counts how
much of the recoloured area is seen from the owner's views (yaw 0/+-35/+-60, el 0/15, 900x1300) in the assembled model.
Writes tseg_{saint,cobra,pot}p.npz + tseg_post.json; variant saint 'noseat' labels brown -> nearest saint colour for the
PLAN only (estimate of moving the seat block to the cobra part)."""
import sys, json
import numpy as np
from scipy.spatial import cKDTree
sys.path[:0] = ["..", "../tools", "../../../../../scripts"]; import rv, pal, meshops
PAL = {"saint": [pal.SKIN, pal.ORANGE, pal.RED, pal.WHITE, pal.BLACK, pal.BROWN], "cobra": [pal.BLACK, pal.ORANGE, pal.WHITE, pal.BROWN], "pot": [pal.GOLD]}
Z = {k: dict(np.load(f"tseg_{k}.npz")) for k in PAL}
V, F, L, src, idx = [], [], [], [], []; off = 0
for k, nm in enumerate(PAL):
    z = Z[nm]; f = z["f"].astype(np.int64); cap = z["cap"].astype(bool); keep = np.flatnonzero(~cap)
    V.append(z["v"]); F.append(f[keep] + off); L.append(z["l"].astype(np.int64)[keep]); src.append(np.full(len(keep), k)); idx.append(keep); off += len(z["v"])
V = np.vstack(V); F = np.vstack(F); L = np.concatenate(L); src = np.concatenate(src); idx = np.concatenate(idx)
lk = rv.Look(V, F, L, pal.PREVIEW_HEX); c0 = np.array([0.0, 0.0, 75.0]); seen = np.zeros(len(F), bool)
for el in (0, 15):
    for yaw in (0, 35, -35, 60, -60):
        ids, _ = lk.ids(c0, 80, yaw, el, 900, 1300); ids = np.asarray(ids).ravel(); ids = ids[(ids >= 0) & (ids < len(F))]; seen[ids] = True
rep = {}
for k, nm in enumerate(PAL):
    z = Z[nm]; v = z["v"]; f = z["f"].astype(np.int64); l = z["l"].astype(np.int64); cap = z["cap"].astype(bool); c = v[f].mean(1); a = meshops.face_areas(v, f)
    s_ = np.zeros(len(f), bool); s_[idx[(src == k) & seen]] = True
    stray = ~np.isin(l, PAL[nm]); good = ~cap & ~stray
    l[stray] = l[good][cKDTree(c[good]).query(c[stray], workers=-1)[1]]
    orig = z["l"].astype(np.int64); m = stray & ~cap
    rep[nm] = {"stray_outer_mm2": {pal.NAMES[q]: round(float(a[m & (orig == q)].sum()), 2) for q in np.unique(orig[m])},
               "stray_seen_front_mm2": {pal.NAMES[q]: round(float(a[m & s_ & (orig == q)].sum()), 2) for q in np.unique(orig[m])},
               "became": {pal.NAMES[q]: round(float(a[m & (l == q)].sum()), 2) for q in np.unique(l[m])},
               "outer_colours_mm2": {pal.NAMES[q]: round(float(a[~cap & (l == q)].sum()), 1) for q in np.unique(l[~cap])}}
    z["l"] = l.astype(np.int8); np.savez(f"tseg_{nm}p.npz", **z)
    if nm == "saint":
        l2 = l.copy(); b = (l2 == pal.BROWN); g2 = ~cap & ~b; l2[b] = l2[g2][cKDTree(c[g2]).query(c[b], workers=-1)[1]]
        rep["seat_block_brown_mm2"] = {"outer": round(float(a[~cap & b].sum()), 1), "seen_front": round(float(a[~cap & b & s_].sum()), 1), "z_range": np.round(np.percentile(c[b & ~cap, 2], [0, 100]), 1).tolist()}
        z2 = dict(z); z2["l"] = l2.astype(np.int8); np.savez("tseg_saint_noseat_planonly.npz", **z2)
print(json.dumps(rep, indent=1)); json.dump(rep, open("tseg_post.json", "w"), indent=1)
