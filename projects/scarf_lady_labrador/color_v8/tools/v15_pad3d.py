"""v15_pad3d.py IN OUT [--dbg] : brows = the raised sculpted pad found IN 3D (view-free; v5/v14 views mixed in forehead and lid):
per brow box, the sub-mesh is smoothed hard (Taubin, many iterations) and each vertex's relief = (v - v_smooth) . n_smooth; relief is
blurred a little over the surface; the pad = connected region with relief > T that contains the seed; its outline = the T level line,
CUT into the triangles (face_trace.cut_split), so the edge is smooth and on the foot of the pad.  In the box: pad faces black, other
skin/black faces skin (eyes, hair, other colours untouched; faces of the eye masks protected stay).  Pad faces protected."""
import sys, json
from pathlib import Path
import numpy as np
from scipy.sparse import coo_matrix, diags
from scipy.sparse.csgraph import connected_components
ROOT = Path(__file__).resolve().parents[4]; sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]
import face_trace as FT
args = [x for x in sys.argv[1:] if not x.startswith("--")]; DBG = "--dbg" in sys.argv
z = dict(np.load(args[0])); V = z["v"].astype(np.float64); F = z["f"].astype(np.int64); L = z["l"].astype(np.int16)
fa = [k for k in z if k not in ("v", "f", "l") and len(z[k]) == len(F)]; extra = {k: z[k] for k in fa}
# brow: box (x0,x1,z0,z1), seed (x,z) on the pad front, threshold mm, eye boxes excluded (x0,x1,z0,z1)
BROWS = {"R": dict(box=(-44.5, -31.2, 121.0, 127.6), seed=(-37.8, 124.4), T=0.09, eye=(-41.5, -31.5, 118.0, 122.6)),
         "L": dict(box=(-31.8, -19.6, 122.5, 130.6), seed=(-26.2, 127.6), T=0.13, eye=(-30.5, -20.5, 120.0, 125.2))}
def sub_adj(ff, nv):
    e = np.concatenate([ff[:, [0, 1]], ff[:, [1, 2]], ff[:, [2, 0]]]); A = coo_matrix((np.ones(len(e)), (e[:, 0], e[:, 1])), shape=(nv, nv)).tocsr()
    A = ((A + A.T) > 0).astype(float); d = np.asarray(A.sum(1)).ravel(); return diags(1 / np.maximum(d, 1)) @ A
def vnormals(VV, ff):
    n = np.cross(VV[ff[:, 1]] - VV[ff[:, 0]], VV[ff[:, 2]] - VV[ff[:, 0]]); vn = np.zeros_like(VV)
    for k in range(3): np.add.at(vn, ff[:, k], n)
    return vn / np.maximum(np.linalg.norm(vn, axis=1, keepdims=True), 1e-12)
rep = {}; BLUR = int(next((x.split('=')[1] for x in sys.argv if x.startswith('--blur=')), 12)); ITERS = int(next((x.split('=')[1] for x in sys.argv if x.startswith('--iters=')), 300))
for nm, b in BROWS.items():
    x0, x1, z0, z1 = b["box"]; M = 2.0
    C = V[F].mean(1)
    big = (C[:, 0] > x0 - M) & (C[:, 0] < x1 + M) & (C[:, 2] > z0 - M) & (C[:, 2] < z1 + M) & (C[:, 1] < -22)
    fs = np.nonzero(big)[0]; vs, inv = np.unique(F[fs], return_inverse=True); ff = inv.reshape(-1, 3); P = V[vs]
    W = sub_adj(ff, len(vs)); Ps = P.copy()
    bnd = np.zeros(len(vs), bool)    # keep the crop border still (it has one-sided neighbours)
    Cv = P; bnd = ~((Cv[:, 0] > x0 - M + 0.3) & (Cv[:, 0] < x1 + M - 0.3) & (Cv[:, 2] > z0 - M + 0.3) & (Cv[:, 2] < z1 + M - 0.3))
    for it in range(ITERS):                                 # plain Laplacian: removes the pad, keeps the broad face shape
        D = W @ Ps - Ps; D[bnd] = 0; Ps = Ps + 0.5 * D
    ns = vnormals(Ps, ff)
    if (ns[:, 1] < 0).mean() < 0.5: ns = -ns                     # outward = towards the viewer (-y) on the face
    rel = ((P - Ps) * ns).sum(1)
    print(nm, "relief pct 5/50/95/99", np.percentile(rel, [5, 50, 95, 99]).round(3))
    for it in range(BLUR): rel = 0.5 * rel + 0.5 * (W @ rel)  # blur along the surface (noise near the low level made spiky ends)
    fld = rel - b["T"]
    inb = (P[:, 0] > x0) & (P[:, 0] < x1) & (P[:, 2] > z0) & (P[:, 2] < z1)
    ex0, ex1, ez0, ez1 = b["eye"]; ineye = (P[:, 0] > ex0) & (P[:, 0] < ex1) & (P[:, 2] > ez0) & (P[:, 2] < ez1)
    # pad component through the seed (vertices with fld > 0 inside the box)
    pos = (fld > 0) & inb & ~ineye; e = np.concatenate([ff[:, [0, 1]], ff[:, [1, 2]], ff[:, [2, 0]]]); e = e[pos[e[:, 0]] & pos[e[:, 1]]]
    n, lab = connected_components(coo_matrix((np.ones(len(e)), (e[:, 0], e[:, 1])), shape=(len(vs),) * 2), directed=False)
    sx, sz = b["seed"]; cand = np.nonzero(pos)[0]; sd = cand[np.argmin(np.hypot(P[cand, 0] - sx, P[cand, 2] - sz) + 0.2 * (P[cand, 1] - P[cand, 1].min()))]
    padv = pos & (lab == lab[sd])
    # grow to the FOOT of the pad: rings through vertices with relief > T_LOW (walls), at most GROW mm from the core
    TL = b.get("TL", 0.03); low = (rel > TL) & inb & ~ineye
    from scipy.spatial import cKDTree
    dcore = cKDTree(P[padv]).query(P, distance_upper_bound=1.0)[0]
    grown = padv | (low & (dcore < b.get("GROW", 0.25)))
    eg = np.concatenate([ff[:, [0, 1]], ff[:, [1, 2]], ff[:, [2, 0]]]); eg = eg[grown[eg[:, 0]] & grown[eg[:, 1]]]
    ng, lg = connected_components(coo_matrix((np.ones(len(eg)), (eg[:, 0], eg[:, 1])), shape=(len(vs),) * 2), directed=False)
    grown &= np.isin(lg, np.unique(lg[padv]))
    # close: k rings out then k rings in (fills notches on the pad top, rounds spikes), inside the box only
    Wb = (W > 0).astype(np.int8); K = 3; g = grown.copy()
    for it in range(K): g = (g | ((Wb @ g.astype(np.int8)) > 0)) & inb & ~ineye
    for it in range(K): g = g & ~((Wb @ (~g).astype(np.int8)) > 0)
    grown = grown | g
    # open: k rings in then out (drops 1-2 ring spikes)
    g = grown.copy()
    for it in range(2): g = g & ~((Wb @ (~g).astype(np.int8)) > 0)
    for it in range(2): g = (g | ((Wb @ g.astype(np.int8)) > 0)) & grown
    grown = g
    fld = np.where(grown, np.where(rel - TL > 0, rel - TL, 0.005), np.minimum(rel - TL, -0.005))   # smooth level inside, forced only where the set was edited
    padv = grown
    # field for the cut: only round the pad component (other raised bits = skin side), only inside the box
    full = np.full(len(V), np.nan); g = fld.copy()
    g[~inb | ineye] = np.nan; full[vs] = g
    arrs = [L] + [extra[k] for k in fa]
    V, F, arrs, ncut = FT.cut_split(V, F, full, arrs); L = arrs[0]; [extra.__setitem__(k, a) for k, a in zip(fa, arrs[1:])]
    # label faces in the box by the field at their vertices (mean sign); field on new verts = 0 -> use the other verts
    fullv = np.full(len(V), np.nan); fullv[:len(full)] = full; fullv[len(full):] = 0.0
    C = V[F].mean(1); fb = np.nonzero((C[:, 0] > x0) & (C[:, 0] < x1) & (C[:, 2] > z0) & (C[:, 2] < z1) & (C[:, 1] < -22) &
                                     ~((C[:, 0] > ex0) & (C[:, 0] < ex1) & (C[:, 2] > ez0) & (C[:, 2] < ez1)))[0]
    fv = fullv[F[fb]]; ok = np.isfinite(fv).all(1); fb = fb[ok]; fv = fv[ok]
    s = np.where(np.abs(fv) < 1e-12, np.nan, fv); val = np.nanmean(s, 1); val = np.nan_to_num(val, nan=0.0)
    pr = extra.get("protect", np.zeros(len(F), bool)).astype(bool)
    # guards: (1) the traced eyes (protected faces in the eye boxes), (2) hair = black pieces that reach the crop border
    EB = {"R": (-42.5, -30.5, 118.0, 124.0), "L": (-31.5, -19.5, 120.0, 126.3)}
    eyeg = np.zeros(len(F), bool)
    for (a0, a1, c0, c1) in EB.values(): eyeg |= (C[:, 0] > a0) & (C[:, 0] < a1) & (C[:, 2] > c0) & (C[:, 2] < c1) & (C[:, 1] < -22) & pr
    cr = np.nonzero((C[:, 0] > x0 - M) & (C[:, 0] < x1 + M) & (C[:, 2] > z0 - M) & (C[:, 2] < z1 + M) & (C[:, 1] < -22) & (L == 1))[0]
    lo = -np.ones(len(F), np.int64); lo[cr] = np.arange(len(cr))
    ee = np.concatenate([F[cr][:, [0, 1]], F[cr][:, [1, 2]], F[cr][:, [2, 0]]]); ee.sort(1); fi = np.tile(np.arange(len(cr)), 3)
    key = ee[:, 0] * (len(V) + 1) + ee[:, 1]; o = np.argsort(key); k2 = key[o]; sm = np.nonzero(k2[1:] == k2[:-1])[0]
    nb, lb = connected_components(coo_matrix((np.ones(len(sm)), (fi[o][sm], fi[o][sm + 1])), shape=(len(cr),) * 2), directed=False)
    Cc = C[cr]; edge = ~((Cc[:, 0] > x0 - M + 0.3) & (Cc[:, 0] < x1 + M - 0.3) & (Cc[:, 2] > z0 - M + 0.3) & (Cc[:, 2] < z1 + M - 0.3))
    hairc = np.bincount(lb, edge.astype(float), nb) > 0; hair = np.zeros(len(F), bool); hair[cr[hairc[lb]]] = True
    tgt = fb[np.isin(L[fb], [0, 1]) & ~eyeg[fb] & ~hair[fb]]
    newl = (np.nan_to_num(np.nanmean(np.where(np.abs(fullv[F[tgt]]) < 1e-12, np.nan, fullv[F[tgt]]), 1), nan=-1) > 0).astype(np.int16)
    A = np.linalg.norm(np.cross(V[F[tgt, 1]] - V[F[tgt, 0]], V[F[tgt, 2]] - V[F[tgt, 0]]), axis=1) / 2
    L[tgt] = newl; pr[tgt[newl == 1]] = True; extra["protect"] = pr
    rep[nm] = dict(cut=int(ncut), pad_mm2=round(float(A[newl == 1].sum()), 2), skin_mm2=round(float(A[newl == 0].sum()), 2))
print(json.dumps(rep))
np.savez(args[1], v=V.astype(np.float32), f=F.astype(np.int32), l=L, **extra)
