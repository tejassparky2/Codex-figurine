"""r6 small fixes on the saint (labels only, then edge_cut on the eyes):
 1 red specks: red components < 1.5 mm2 whose border is mostly skin -> skin (the lap fingertip speck, r5 open row)
 2 pupils: each pupil = axis-aligned ellipse fitted (front projection x,z) to the black|white border of the pupil, with
   the points INSIDE the first fit dropped (the R pupil had a straight vertical cut: those border points lie inside);
   faces of the eye (black or white, front facing) inside the ellipse -> black, outside -> white.
usage: r6_fix.py IN.npz OUT.npz      (keys carried: cap, newcap)"""
import sys, json
import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
sys.path[:0] = ["../../../../scripts"]
import meshops, pal
z = np.load(sys.argv[1]); V = z["v"].astype(float); F = z["f"].astype(np.int64); L = z["l"].astype(np.int64).copy()
cap = z["cap"].astype(bool); rep = {}
c = V[F].mean(1); nrm, ar = meshops.face_normals_areas(V, F)
fa, fb, ev = meshops.face_adjacency(F, len(V)); n = len(F)
# 1 red specks
red = (L == pal.RED) & ~cap
s = red[fa] & red[fb]
nc, cp = connected_components(coo_matrix((np.ones(s.sum()), (fa[s], fb[s])), shape=(n, n)), directed=False)
carea = np.bincount(cp, weights=ar * red, minlength=nc)
small = red & (carea[cp] < 1.5)
bd = (small[fa] != small[fb])
inner = np.where(small[fa], fa, fb)[bd]; outer = np.where(small[fa], fb, fa)[bd]
skin_b = np.bincount(cp[inner], weights=(L[outer] == pal.SKIN).astype(float), minlength=nc)
all_b = np.bincount(cp[inner], minlength=nc).astype(float)
go = small & (skin_b[cp] > 0.6 * np.maximum(all_b[cp], 1))
rep["red_specks_to_skin"] = {"comps": int(len(np.unique(cp[go]))), "mm2": round(float(ar[go].sum()), 3),
                             "where": [np.round(c[cp == k].mean(0), 1).tolist() for k in np.unique(cp[go])][:10]}
L[go] = pal.SKIN
# 2 pupils
eye = ~cap & np.isin(L, [pal.BLACK, pal.WHITE]) & (np.abs(c[:, 0]) < 10) & (c[:, 2] > 112) & (c[:, 2] < 122) & (c[:, 1] < -4) & (nrm[:, 1] < -0.2)
rep["pupils"] = []
for side in (-1, 1):
    e = eye & (side * c[:, 0] > 0.5)
    blk = e & (L == pal.BLACK)
    # the pupil = the biggest black component in this eye
    s2 = blk[fa] & blk[fb]
    nc2, cp2 = connected_components(coo_matrix((np.ones(s2.sum()), (fa[s2], fb[s2])), shape=(n, n)), directed=False)
    a2 = np.bincount(cp2, weights=ar * blk, minlength=nc2); k = int(np.argmax(a2)); pu = blk & (cp2 == k)
    b = (pu[fa] & e[fb] & (L[fb] == pal.WHITE)) | (pu[fb] & e[fa] & (L[fa] == pal.WHITE))
    pts = np.unique(np.r_[fa[b & pu[fa]], fb[b & pu[fb]]]); P = c[pts][:, [0, 2]]
    keep = np.ones(len(P), bool)
    for it in range(4):
        x, y = P[keep, 0], P[keep, 1]
        A = np.c_[x * x, y * y, x, y]; sol = np.linalg.lstsq(A, np.ones(len(x)), rcond=None)[0]
        Aa, Bb, Cc, Dd = sol; cx, cy = -Cc / (2 * Aa), -Dd / (2 * Bb); G = 1 + Cc * Cc / (4 * Aa) + Dd * Dd / (4 * Bb)
        ra, rb = np.sqrt(G / Aa), np.sqrt(G / Bb)
        rr = np.sqrt(((P[:, 0] - cx) / ra) ** 2 + ((P[:, 1] - cy) / rb) ** 2)
        keep = rr > 0.93                                 # drop border points inside the ellipse (the straight cut)
    if side < 0: RA, RB = ra, rb                         # the x<0 pupil is round: its radii are the reference
    else:                                                # x>0 pupil: straight cut on its inner side -> mirror the x<0 radii,
        xo = np.sort(P[:, 0])[-5:].mean(); ra, rb = RA, RB; cx = xo - ra * 0.97   # centre from its round OUTER side
    q = np.sqrt(((c[:, 0] - cx) / ra) ** 2 + ((c[:, 2] - cy) / rb) ** 2)
    inside = e & (q < 1.0)
    # never paint outside the existing eye opening: only faces of this eye's black/white region near the pupil
    near = e & (q < 1.6)
    tob = near & inside & (L == pal.WHITE); tow = near & ~inside & (L == pal.BLACK) & (cp2 == k)
    L[tob] = pal.BLACK; L[tow] = pal.WHITE
    rep["pupils"].append({"side": "x<0" if side < 0 else "x>0", "centre_xz": [round(cx, 3), round(cy, 3)], "radii": [round(ra, 3), round(rb, 3)],
                          "border_pts": int(len(P)), "dropped_inside": int((~keep).sum()), "white_to_black_mm2": round(float(ar[tob].sum()), 3),
                          "black_to_white_mm2": round(float(ar[tow].sum()), 3)})
out = {k: z[k] for k in z.files}; out["l"] = L.astype(np.int8)
np.savez(sys.argv[2], **out); print(json.dumps(rep)); json.dump(rep, open("r6_fix.json", "w"), indent=1)
