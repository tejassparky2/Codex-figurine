"""e2_band.py IN.npz OUT.npz [WIDTH=0.50]: the upper lash as a band ON THE SURFACE (coordinator, r3m), after m1_membrane.
Seed line = the mesh edge between eyeball and lid along the upper lid line (inner corner -> outer corner) + a short wing
past the outer corner.  d = geodesic distance (Dijkstra on the edges of the non-eyeball faces) to the nearest seed;
band = d < w(seed): w = WIDTH along the lid, rising from a point over the first 1 mm at the inner corner, falling to a
point along the wing.  Points nearer the lower lid line than the upper one (eye frame) never join.  Triangles are cut
along the outline (each crossed edge gets one shared new vertex: watertight).  Old lash black outside the band -> skin."""
import sys
import numpy as np
from matplotlib.path import Path as MP
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import dijkstra
from scipy.spatial import cKDTree
sys.path.insert(0, __file__.rsplit("e2_band.py", 1)[0])
import e0 as m0
WID = float(sys.argv[3]) if len(sys.argv) > 3 else 0.50; SMOOTH = int(sys.argv[4]) if len(sys.argv) > 4 else 12
z = dict(np.load(sys.argv[1])); V = z["v"].astype(np.float64); F = z["f"].astype(np.int64); L = z["l"].astype(np.int64).copy(); C = V[F].mean(1)
U = np.asarray(m0.FR["up"], float); eyes = [np.asarray(m0.FR[f"eye_{k}_3d"], float) for k in ("l", "r")]
blade, which, em, _, _, A = m0.LS.shelf_faces(V, F, L, eyes, U); thin = np.zeros(len(F), bool); thin[blade] = True
PM = np.load(sys.argv[1].replace('.npz', '_patch.npy')); thin = thin | m0.thin_all(em, V, F, C, eyes) | PM      # r6: comb faces (white / skin specks on them) are never eyeball
g = np.full(len(V), 1.0); eyeall = np.zeros(len(F), bool); clear = np.zeros(len(F), bool); rep = []
for k in ("l", "r"):
    E = m0.Eye(k); eye = m0.eyeball(E, V, F, L, C, thin); eyeall |= eye
    xy, zz = E.xyz(C); box = m0.SPEC[k]["regions"][0]["box"]
    reg = ~eye & (xy[:, 0] > box[0]) & (xy[:, 0] < box[1]) & (xy[:, 1] > box[2]) & (xy[:, 1] < box[3]) & (zz > -2.5) & (zz < 3)
    nl = np.zeros(len(F), bool); ri = np.flatnonzero(reg); nl[ri] = (E.t_lash.query(xy[ri])[0] < 0.9) | MP(E.lash).contains_points(xy[ri])
    clear |= reg & (nl | PM) & ((L == 1) | (L == 2))      # r6: old lash black AND white specks off the eyeball -> skin (brows are > 0.9 mm away: checked in the pictures)
    ve = np.zeros(len(V), bool); ve[F[eye].ravel()] = True; vn = np.zeros(len(V), bool); vn[F[reg].ravel()] = True
    vxy, vz = E.xyz(V); bd = np.flatnonzero(ve & vn)
    du, iu = cKDTree(E.upper).query(vxy[bd]); dlo = E.t_lo.query(vxy[bd])[0]; ok = (du < 0.15) & (du < dlo)
    seeds = bd[ok]; s_par = E.s[iu[ok]]; w = WID * np.clip(s_par / 1.0, 0.04, 1.0) * (0.5 + 0.5 * np.clip((E.s[-1] - s_par) / 0.6, 0, 1))   # half width at the outer corner, then the wing
    # wing: surface vertices under the wing axis (front-most within 0.04 mm in the eye frame)
    cand = np.flatnonzero(vn & ~ve); tr = cKDTree(vxy[cand]); ws, ww = [], []
    for j, p in enumerate(E.wing):
        nb = tr.query_ball_point(p, 0.05)
        if nb:
            nb = cand[nb]; ws.append(nb[np.argmax(vz[nb])]); u_ = (j + 1) * 0.02; ww.append(0.5 * WID * (1 - u_ / E.wing_len) + 0.03)
    seeds = np.r_[seeds, ws].astype(np.int64); w = np.r_[w, ww]
    Fr = F[reg]; e = np.concatenate([Fr[:, [0, 1]], Fr[:, [1, 2]], Fr[:, [2, 0]]]); ln = np.linalg.norm(V[e[:, 0]] - V[e[:, 1]], axis=1)
    G = coo_matrix((np.r_[ln, ln], (np.r_[e[:, 0], e[:, 1]], np.r_[e[:, 1], e[:, 0]])), shape=(len(V),) * 2).tocsr()
    G.data = np.minimum(G.data, 1e9)      # duplicate entries are summed by coo: rebuild as min below
    G = coo_matrix((np.r_[ln, ln], (np.r_[e[:, 0], e[:, 1]], np.r_[e[:, 1], e[:, 0]])), shape=(len(V),) * 2); G.sum_duplicates(); G = G.tocsr()
    cntm = coo_matrix((np.ones(2 * len(ln)), (np.r_[e[:, 0], e[:, 1]], np.r_[e[:, 1], e[:, 0]])), shape=(len(V),) * 2); cntm.sum_duplicates(); G.data = G.data / cntm.tocsr().data
    d, pred, src = dijkstra(G, directed=False, indices=seeds, min_only=True, limit=WID + 0.3, return_predecessors=True)
    wmap = dict(zip(seeds.tolist(), w.tolist())); fin = np.flatnonzero(np.isfinite(d))
    g1 = d[fin] - np.array([wmap[int(q)] for q in src[fin]])
    g2 = 0.5 * (E.t_up.query(vxy[fin])[0] - E.t_lo.query(vxy[fin])[0])            # > 0 = nearer the lower lid line
    gg = np.maximum(g1, g2)
    # edge-path distances wobble by a few 0.01 mm: smooth the field over the surface before cutting (seed vertices keep their value)
    from scipy.sparse import diags
    Wn = cntm.tocsr()[fin][:, fin]; Wn.data[:] = 1; Wn = diags(1.0 / np.maximum(np.asarray(Wn.sum(1)).ravel(), 1)) @ Wn
    fixed = np.isin(fin, seeds); g0 = gg.copy()
    for _ in range(SMOOTH):
        gg = Wn @ gg; gg[fixed] = g0[fixed]
    gg[np.abs(gg) < 1e-7] = -1e-7; g[fin] = gg
    rep.append((k, len(seeds), len(ws), round(float(E.s[-1]), 2)))
# ---- cut every triangle crossed by g = 0 on the edges of non-eyeball faces
ne = F[~eyeall]; e = np.sort(np.concatenate([ne[:, [0, 1]], ne[:, [1, 2]], ne[:, [2, 0]]]), 1); e = np.unique(e, axis=0)
e = e[(g[e[:, 0]] < 0) != (g[e[:, 1]] < 0)]; t = g[e[:, 0]] / (g[e[:, 0]] - g[e[:, 1]])
newv = V[e[:, 0]] + (V[e[:, 1]] - V[e[:, 0]]) * t[:, None]; nid = len(V) + np.arange(len(e)); emap = {(int(a), int(b)): int(i) for (a, b), i in zip(e, nid)}
hasv = np.zeros(len(V), bool); hasv[e.ravel()] = True; cf = np.flatnonzero(hasv[F].any(1)); newF, par, drop = [], [], []
for fi in cf:
    a, b, c = (int(x) for x in F[fi]); m = [emap.get((min(p, q), max(p, q))) for p, q in ((a, b), (b, c), (c, a))]; n = sum(x is not None for x in m)
    if n == 0: continue
    drop.append(fi)
    if n == 1:
        i = [x is not None for x in m].index(True); p, q, r = [(a, b, c), (b, c, a), (c, a, b)][i]; x = m[i]; newF += [(p, x, r), (x, q, r)]; par += [fi, fi]
    else:
        i = [x is None for x in m].index(True); p, q, r = [(c, a, b), (a, b, c), (b, c, a)][i]      # p = the vertex opposite the uncut edge (q, r)
        mm = {0: (m[2], m[1]), 1: (m[0], m[2]), 2: (m[1], m[0])}[i]; xpq, xrp = mm                     # points on p-q and on r-p
        newF += [(p, xpq, xrp), (xpq, q, r), (xpq, r, xrp)]; par += [fi, fi, fi]
keepf = np.ones(len(F), bool); keepf[drop] = False; par = np.asarray(par, np.int64); order = np.r_[np.flatnonzero(keepf), par]
F2 = np.vstack([F[keepf], np.asarray(newF, np.int64).reshape(-1, 3)]); V2 = np.vstack([V, newv]); g2v = np.r_[g, np.zeros(len(newv))]
L2 = L[order]; eye2 = eyeall[order]; L2[clear[order]] = 0
band = ~eye2 & (g2v[F2].mean(1) < 0); L2[band] = 1
T = V2[F2]; A2 = 0.5 * np.linalg.norm(np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]), axis=1)
for q in z:
    if q not in ("v", "f", "l") and len(z[q]) == len(F): z[q] = z[q][order]
z["v"] = V2.astype(z["v"].dtype); z["f"] = F2.astype(z["f"].dtype); z["l"] = L2.astype(z["l"].dtype); np.savez(sys.argv[2], **z)
ed = np.sort(np.concatenate([F2[:, [0, 1]], F2[:, [1, 2]], F2[:, [2, 0]]]), 1); _, cnt = np.unique(ed[:, 0] * (len(V2) + 1) + ed[:, 1], return_counts=True)
print("seeds (eye, n, wing n, lid line mm):", rep, "| cut edges", len(e), "faces", len(F), "->", len(F2), "| band mm2", round(float(A2[band].sum()), 2),
      "| old lash black -> skin mm2", round(float(A2[clear[order] & ~band].sum()), 2), "| bad edges", int((cnt != 2).sum()), "| eyeball faces relabelled", int((L2[eye2] != L[order][eye2]).sum()))
