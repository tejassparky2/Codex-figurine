"""Per-part paint after the split (fig.py parts; parts carry 'src' = whole face, 'cap' = glue face):
  labels <- the fixed whole (c5: back, palm, bangles) through 'src'; colours that do not belong to the person ->
  nearest allowed label of that part (groom: skin/black/white/brown; bride: skin/black/white/purple/orange/gold/red);
  glue faces take the label of the nearest visible face (one clean colour up to the cut); specks < 0.12 mm2 next to the
  seam (within 1.5 mm) -> neighbour label.  Bride: gold -> PURPLE for printing, 'brush_gold' = the gold faces.
usage: s6_parts.py WHOLE.npz PARTS_DIR"""
import sys; sys.path.insert(0, "scripts")
import numpy as np, meshops
from scipy.spatial import cKDTree
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
W = np.load(sys.argv[1])["l"]; D = sys.argv[2]
ALLOW = {"groom": [0, 1, 2, 3], "bride": [0, 1, 2, 4, 5, 6, 7]}
for nm in ("groom", "bride"):
    z = dict(np.load(f"{D}/{nm}.npz")); V = z["v"]; F = z["f"].astype(np.int64); src = z["src"]; cap = z["cap"].astype(bool)
    L = z["l"].copy(); m = src >= 0; L[m] = W[src[m]]
    c = V[F].mean(1); _, area = meshops.face_normals_areas(V, F); rep = {}
    bad = ~np.isin(L, ALLOW[nm]) & ~cap; rep["foreign_mm2"] = round(float(area[bad].sum()), 2)
    ok = np.flatnonzero(np.isin(L, ALLOW[nm]) & ~cap & ~bad)
    if bad.any(): _, j = cKDTree(c[ok]).query(c[bad]); L[bad] = L[ok[j]]
    vis = np.flatnonzero(~cap); _, j = cKDTree(c[vis]).query(c[cap]); L[cap] = L[vis[j]]
    # seam specks: components of one label among visible faces near the glue boundary
    fa, fb, _ = meshops.face_adjacency(F, len(V)); seamf = np.zeros(len(F), bool)
    e = cap[fa] != cap[fb]; seamf[fa[e]] = True; seamf[fb[e]] = True
    near = np.zeros(len(F), bool); near[np.flatnonzero(~cap)[cKDTree(c[seamf]).query(c[~cap], distance_upper_bound=1.5)[0] < 1.5]] = True
    s = (L[fa] == L[fb]) & ~cap[fa] & ~cap[fb]
    n, cp = connected_components(coo_matrix((np.ones(s.sum()), (fa[s], fb[s])), shape=(len(F), len(F))), directed=False)
    ca = np.bincount(cp, area, n); sp = near & ~cap & (ca[cp] < 0.12); fixed = 0.0
    for _ in range(4):
        if not sp.any(): break
        nb = np.r_[fb[sp[fa] & ~sp[fb] & ~cap[fb]], fa[sp[fb] & ~sp[fa] & ~cap[fa]]]; tg = np.r_[fa[sp[fa] & ~sp[fb] & ~cap[fb]], fb[sp[fb] & ~sp[fa] & ~cap[fa]]]
        L[tg] = L[nb]; fixed += area[np.unique(tg)].sum(); sp[np.unique(tg)] = False
    rep["seam_specks_mm2"] = round(float(fixed), 3)
    if nm == "bride": z["brush_gold"] = L == 6; rep["gold_to_purple_mm2"] = round(float(area[L == 6].sum()), 1); L[L == 6] = 4
    z["l"] = L; np.savez(f"{D}/{nm}.npz", **z)
    a = np.bincount(L[~cap], area[~cap], 8); rep["labels_mm2"] = {i: round(float(a[i]), 1) for i in range(8) if a[i] > 0}
    rep["glue_mm2"] = round(float(area[cap].sum()), 1)
    # glue flatness: RMS distance of glue faces to their best plane, per connected glue piece over 20 mm2
    s2 = cap[fa] & cap[fb]; n2, cp2 = connected_components(coo_matrix((np.ones(s2.sum()), (fa[s2], fb[s2])), shape=(len(F), len(F))), directed=False)
    fl = []
    for k in np.unique(cp2[cap]):
        q = cap & (cp2 == k)
        if area[q].sum() < 20: continue
        P = c[q]; o = (P * area[q, None]).sum(0) / area[q].sum(); w, U = np.linalg.eigh(np.cov((P - o).T, aweights=area[q]))
        d = (P - o) @ U[:, 0]; fl.append({"mm2": round(float(area[q].sum()), 1), "rms_mm": round(float(np.sqrt((d ** 2 * area[q]).sum() / area[q].sum())), 2),
                                           "max_mm": round(float(np.abs(d).max()), 2), "normal": U[:, 0].round(2).tolist()})
    rep["glue_pieces"] = fl
    print(nm, rep, flush=True)
