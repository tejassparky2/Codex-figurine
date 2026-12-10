"""A19 checks on staff pieces A/B: (1) ray wall thickness (< 0.8 mm), clustered, with axial t and radius;
(2) colour islands < MIN_MM2 (gold flecks on the red ribbons, red flecks on gold) -> optionally fixed to the
surrounding colour.  usage: a19_check.py staff_a19.npz [--fix OUT.npz]"""
import sys, numpy as np, trimesh
import scipy.sparse as sp
from scipy.sparse.csgraph import connected_components
from trimesh.ray.ray_pyembree import RayMeshIntersector
C0 = np.array([-12.70355488, -20.50539084, 90.17552636]); AX = np.array([-0.09700185, -0.13020093, 0.98673115]); AX /= np.linalg.norm(AX)
MIN_MM2 = 1.0
z = dict(np.load(sys.argv[1])); fix = "--fix" in sys.argv
for P in "AB":
    V, F, L = z[P + "_v"], z[P + "_f"], z[P + "_l"].copy()
    me = trimesh.Trimesh(V, F, process=False); c = me.triangles_center; n = me.face_normals; ar = me.area_faces
    t = (c - C0) @ AX; r = np.linalg.norm((c - C0) - np.outer(t, AX), axis=1)
    # (1) thickness
    o = c - n * 1e-4; ri = RayMeshIntersector(me)
    loc, ir, _ = ri.intersects_location(o, -n, multiple_hits=False)
    th = np.full(len(F), 99.0); th[ir] = np.linalg.norm(loc - o[ir], axis=1)
    thin = np.where((th < 0.8) & (ar > 1e-6))[0]
    print(f"{P}: faces {len(F)}, under 0.8 mm: {len(thin)} faces, {ar[thin].sum():.2f} mm2")
    if len(thin):
        bins = np.round(t[thin] / 2) * 2
        for b in np.unique(bins):
            k = thin[bins == b]
            print(f"   t {b:+5.0f} (z~{(C0 + AX * b)[2]:.0f}): {len(k):5d} faces {ar[k].sum():6.2f} mm2, min {th[k].min():.2f} mm, "
                  f"r {np.median(r[k]):.1f}, gold {np.mean(L[k] == 3) * 100:.0f}%")
    # (2) colour islands
    adj = me.face_adjacency; same = L[adj[:, 0]] == L[adj[:, 1]]
    A = sp.coo_matrix((np.ones(same.sum()), (adj[same, 0], adj[same, 1])), shape=(len(F), len(F)))
    nc, comp = connected_components(A, directed=False)
    area = np.bincount(comp, ar, nc); lab = np.zeros(nc, int); lab[comp] = L
    small = np.where(area < MIN_MM2)[0]
    print(f"{P}: colour regions {nc}, islands < {MIN_MM2} mm2: {len(small)} ({area[small].sum():.2f} mm2)")
    for s in small[np.argsort(-area[small])][:8]:
        k = comp == s
        print(f"   {'gold' if lab[s] == 3 else 'red'} island {area[s]:.3f} mm2 at t {np.median(t[k]):+.1f} r {np.median(r[k]):.1f}")
    if fix and len(small):
        for s in small:
            k = np.where(comp == s)[0]
            nb = adj[np.isin(adj[:, 0], k) ^ np.isin(adj[:, 1], k)].ravel()
            nb = nb[~np.isin(nb, k)]
            if len(nb):
                L[k] = np.bincount(L[nb]).argmax()
        z[P + "_l"] = L
if fix:
    out = sys.argv[sys.argv.index("--fix") + 1]; np.savez_compressed(out, **z); print("wrote", out)
