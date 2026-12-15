"""r1d d6: SPIKE filter on one colour pair inside a zone: a face whose perimeter is > 50 % shared with the other
label of the pair flips (needles, forks, one-triangle teeth and flecks hanging off an edge; a face on a smooth edge
shares <= 1/3 and never moves).  ITER passes.  Zones as d6_mode.py (brows = outer brow parts, skin|black;
crown = z > 93, gold|black near the edge).   python d6_spike.py IN OUT brows|crown [ITER]"""
import sys, json
sys.path.insert(0, __file__.replace("\\", "/").rsplit("/", 2)[0] + "/color_r1c")
import numpy as np, r, meshops
from scipy.spatial import cKDTree
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
src, dst, zone_name = sys.argv[1], sys.argv[2], sys.argv[3]; IT = int(sys.argv[4]) if len(sys.argv) > 4 else 4
z, V, F, L = r.load(src); A = r.job.areas(V, F); c = V[F].mean(1)
fa, fb, ev = meshops.face_adjacency(F, len(V))
el = np.linalg.norm(V[ev[:, 0]] - V[ev[:, 1]], axis=1) if ev is not None and np.ndim(ev) == 2 else None
if el is None:
    raise SystemExit("face_adjacency gave no edge vertices")
per = np.linalg.norm(V[F[:, 0]] - V[F[:, 1]], axis=1) + np.linalg.norm(V[F[:, 1]] - V[F[:, 2]], axis=1) + np.linalg.norm(V[F[:, 2]] - V[F[:, 0]], axis=1)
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
    zone = (c[:, 2] > 93) & np.isin(L, [pa, pb])
L2 = L.copy(); tot = np.zeros(len(F), bool)
for it in range(IT):
    other = np.where(L2 == pa, pb, pa)
    sh = np.zeros(len(F))
    m1 = L2[fb] == other[fa]; np.add.at(sh, fa[m1], el[m1])
    m2 = L2[fa] == other[fb]; np.add.at(sh, fb[m2], el[m2])
    flip = zone & (sh > 0.5 * per)
    if not flip.any():
        break
    L2[flip] = other[flip]; tot |= flip
    print(f"  pass {it}: {int(flip.sum())} faces flipped")
z["l"] = L2.astype(np.uint8); np.savez(dst, **z)
N = ["skin", "black", "white", "gold", "yellow", "green"]
info = {"zone": zone_name, "passes": IT, "zone_faces": int(zone.sum()), "flipped_faces": int(tot.sum()),
        f"to_{N[pb]}_mm2": round(float(A[tot & (L2 == pb)].sum()), 3), f"to_{N[pa]}_mm2": round(float(A[tot & (L2 == pa)].sum()), 3)}
json.dump(info, open(f"work/d6_{zone_name}.json", "w"), indent=1); print(json.dumps(info))
