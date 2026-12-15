"""tseg 6: stray seam colours on the hybrid -> the part's own nearest colour, with what the owner would see of it (yaw 0/+-35/
+-60, el 0/15).  saint: black below z 105 and brown are strays; cobra: skin, red, gold are strays.  Lists the connected patches
(>= 1 mm2) with centre, area and seen area.  Writes tseghp_{saint,cobra,pot}.npz + tseg_strays.json"""
import sys, json
import numpy as np
from scipy.spatial import cKDTree
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
sys.path[:0] = ["..", "../tools", "../../../../../scripts"]; import rv, pal, meshops
Z = {k: dict(np.load(f"tsegh_{k}.npz")) for k in ("saint", "cobra", "pot")}; V, F, L, src, idx = [], [], [], [], []; off = 0
for k, nm in enumerate(Z):
    z = Z[nm]; f = z["f"].astype(np.int64); keep = np.flatnonzero(~z["cap"].astype(bool)); V.append(z["v"]); F.append(f[keep] + off); L.append(z["l"].astype(np.int64)[keep]); src.append(np.full(len(keep), k)); idx.append(keep); off += len(z["v"])
V = np.vstack(V); F = np.vstack(F); L = np.concatenate(L); src = np.concatenate(src); idx = np.concatenate(idx); lk = rv.Look(V, F, L, pal.PREVIEW_HEX); seen = np.zeros(len(F), bool); c0 = np.array([0, 0, 75.0])
for el in (0, 15):
    for yaw in (0, 35, -35, 60, -60):
        ids = np.asarray(lk.ids(c0, 80, yaw, el, 900, 1300)[0]).ravel(); ids = ids[(ids >= 0) & (ids < len(F))]; seen[ids] = True
rep = {}
for k, nm in enumerate(Z):
    z = Z[nm]; v = z["v"]; f = z["f"].astype(np.int64); l = z["l"].astype(np.int64); cap = z["cap"].astype(bool); c = v[f].mean(1); a = meshops.face_areas(v, f); s_ = np.zeros(len(f), bool); s_[idx[(src == k) & seen]] = True
    st = {"saint": (l == pal.BROWN) | ((l == pal.BLACK) & (c[:, 2] < 105)) | (l == pal.GOLD), "cobra": np.isin(l, [pal.SKIN, pal.RED, pal.GOLD]), "pot": np.zeros(len(l), bool)}[nm]; good = ~cap & ~st
    if nm == "saint": good &= l != pal.BLACK
    o = l.copy(); m = st & ~cap
    if st.any(): l[st] = l[good][cKDTree(c[good]).query(c[st], workers=-1)[1]]
    q = np.flatnonzero(m); pl = []
    if len(q):
        e = np.r_[f[q][:, [0, 1]], f[q][:, [1, 2]]]; cl = connected_components(coo_matrix((np.ones(len(e)), (e[:, 0], e[:, 1])), shape=(len(v), len(v))), directed=False)[1][f[q, 0]]
        for u in np.unique(cl):
            w = q[cl == u]
            if a[w].sum() >= 1: pl.append([pal.NAMES[int(np.bincount(o[w]).argmax())], round(float(a[w].sum()), 1), round(float(a[w][s_[w]].sum()), 1), np.round(np.average(c[w], axis=0, weights=a[w]), 1).tolist()])
    rep[nm] = {"stray_mm2": {pal.NAMES[x]: [round(float(a[m & (o == x)].sum()), 1), "seen", round(float(a[m & (o == x) & s_].sum()), 1)] for x in np.unique(o[m])}, "patches [colour, mm2, seen mm2, centre]": sorted(pl, key=lambda p: -p[1])[:14],
               "outer_colours_mm2": {pal.NAMES[x]: round(float(a[~cap & (l == x)].sum()), 1) for x in np.unique(l[~cap])}}
    z["l"] = l.astype(np.int8); np.savez(f"tseghp_{nm}.npz", **z)
print(json.dumps(rep)); json.dump(rep, open("tseg_strays.json", "w"), indent=1)
