"""r1d d6: label MODE FILTER on one colour pair inside a zone (print-resolution cleanup: spikes, forks, slivers thinner
than ~2 R flip to the local majority; edges move <= ~R/2).  Area-weighted vote over face centroids within R mm, ITER
times.  Zones:  brows = outer brow parts (head frame 4 < |a| < 13, 0.5 < b < 6.5, h > -8), skin|black, not the hair
body (black piece > 300 mm2), not within 0.6 mm of eye white;  crown = z > 93, gold|black faces within 0.4 mm of a
gold|black edge.   python d6_mode.py IN OUT brows|crown [R] [ITER]"""
import sys, json
sys.path.insert(0, __file__.replace("\\", "/").rsplit("/", 2)[0] + "/color_r1c")
import numpy as np, r, meshops
from scipy.spatial import cKDTree
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
src, dst, zone_name = sys.argv[1], sys.argv[2], sys.argv[3]
R = float(sys.argv[4]) if len(sys.argv) > 4 else 0.2; IT = int(sys.argv[5]) if len(sys.argv) > 5 else 2
z, V, F, L = r.load(src); A = r.job.areas(V, F); c = V[F].mean(1)
fa, fb, _ = meshops.face_adjacency(F, len(V))
if zone_name == "brows":
    pa, pb = r.SKIN, r.BLACK
    a, b, hh = r.abh(c)
    bk = L == r.BLACK; s_ = bk[fa] & bk[fb]
    nc, cp = connected_components(coo_matrix((np.ones(s_.sum()), (fa[s_], fb[s_])), shape=(len(F),) * 2), directed=False)
    hair = bk & (np.bincount(cp, A * bk, nc)[cp] > 300)
    wt = cKDTree(c[L == r.WHITE])
    zone = (np.abs(a) > 4) & (np.abs(a) < 13) & (b > 0.5) & (b < 6.5) & (hh > -8) & np.isin(L, [pa, pb]) & ~hair
    zone[zone] &= wt.query(c[zone], distance_upper_bound=0.6)[0] > 0.6
else:
    pa, pb = r.GOLD, r.BLACK
    d = (L[fa] != L[fb]) & np.isin(L[fa], [pa, pb]) & np.isin(L[fb], [pa, pb])
    eg = np.unique(np.r_[fa[d], fb[d]])
    zone = (c[:, 2] > 93) & np.isin(L, [pa, pb])
    zone[zone] &= cKDTree(c[eg]).query(c[zone], distance_upper_bound=0.4)[0] <= 0.4
idx = np.flatnonzero(zone); sel = np.flatnonzero(np.isin(L, [pa, pb]) & (np.linalg.norm(c - c[idx].mean(0), axis=1) < 1e9))
T = cKDTree(c[sel]); L2 = L.copy(); tot = np.zeros(len(F), bool)
for it in range(IT):
    nb = T.query_ball_point(c[idx], R)
    isb = (L2[sel] == pb).astype(float); w = A[sel]
    fr = np.array([(w[q] * isb[q]).sum() / max(w[q].sum(), 1e-12) for q in nb])
    new = np.where(fr > 0.5, pb, pa)
    ch = new != L2[idx]; L2[idx[ch]] = new[ch]; tot[idx[ch]] = True
    print(f"  iter {it}: {int(ch.sum())} faces flipped")
z["l"] = L2.astype(np.uint8); np.savez(dst, **z)
info = {"zone": zone_name, "R": R, "iter": IT, "zone_faces": int(len(idx)), "flipped_faces": int(tot.sum()),
        f"to_{['skin','black','white','gold','yellow','green'][pb]}_mm2": round(float(A[tot & (L2 == pb)].sum()), 3),
        f"to_{['skin','black','white','gold','yellow','green'][pa]}_mm2": round(float(A[tot & (L2 == pa)].sum()), 3)}
json.dump(info, open(f"work/d6_{zone_name}.json", "w"), indent=1); print(json.dumps(info))
