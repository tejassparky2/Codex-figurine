"""light_mesh.py IN.npz OUT.npz TARGET_FACES [--keep x0,x1,y0,y1,z0,z1 ...] : fewer triangles away from colour edges for the print file (quadric collapse on far faces only), then corners closer than 3 um pushed apart so the 3MF's rounded numbers never coincide.
Colour edges (.35 mm), --keep boxes and the bottom stay untouched.  l, cap, brush_gold are carried over (nearest).  From birthday_dad_three_men d1_light + d2_jitter."""
import argparse, time, numpy as np, pymeshlab as pm
from scipy.spatial import cKDTree
p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); p.add_argument("a"); p.add_argument("out"); p.add_argument("target", type=int); p.add_argument("--keep", action="append", default=[]); a = p.parse_args(); t = time.time(); z = np.load(a.a); V, F, L = z["v"].astype(float), z["f"].astype(np.int64), z["l"].astype(int); n = len(F); ar = lambda V, F: np.linalg.norm(np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]), axis=1) / 2
ed = lambda F: np.sort(np.r_[F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]], 1); c = V[F].mean(1); G = z["brush_gold"].astype(int) if "brush_gold" in z.files else np.zeros(n, int); K = L * 2 + G
e = ed(F); o = np.lexsort((e[:, 1], e[:, 0])); fi = np.tile(np.arange(n), 3)[o]; A, B = fi[::2], fi[1::2]; bd = K[A] != K[B]; mid = (V[e[o][::2][bd, 0]] + V[e[o][::2][bd, 1]]) / 2; d, _ = cKDTree(mid).query(c, distance_upper_bound=1., workers=-1); sel = (d > .35) & (c[:, 2] > V[:, 2].min() + .05)
for b in a.keep: x = [float(q) for q in b.split(",")]; sel &= ~((c[:, 0] > x[0]) & (c[:, 0] < x[1]) & (c[:, 1] > x[2]) & (c[:, 1] < x[3]) & (c[:, 2] > x[4]) & (c[:, 2] < x[5]))
print("far from edges", sel.sum(), "of", n)
if n > a.target:
    ms = pm.MeshSet(); ms.add_mesh(pm.Mesh(vertex_matrix=V, face_matrix=F.astype(np.int32), f_scalar_array=sel.astype(float))); ms.compute_selection_by_scalar_per_face(minq=.5, maxq=2.)
    ms.meshing_decimation_quadric_edge_collapse(targetfacenum=max(1000, int(sel.sum() - (n - a.target))), selected=True, preservenormal=True, preservetopology=True, optimalplacement=True, planarquadric=True, planarweight=1e-4, qualitythr=.3, autoclean=False); m = ms.current_mesh(); V2, F2 = m.vertex_matrix(), m.face_matrix().astype(np.int64)
else: V2, F2 = V.copy(), F
j = cKDTree(c).query(V2[F2].mean(1), workers=-1)[1]; rg = np.random.default_rng(1); z0 = V2[:, 2].min()
for k in range(40):                                     # any two corners that close, joined by an edge or not (booleans leave doubles on glue faces)
    b = cKDTree(V2).query_pairs(.003, output_type="ndarray")
    if not len(b): break
    i = np.unique(b[:, 0]); s = rg.normal(size=(len(i), 3)); s *= .006 / np.linalg.norm(s, axis=1)[:, None]; s[V2[i, 2] < z0 + .05, 2] = 0; V2[i] += s
print("jitter passes", k); u, k = np.unique(ed(F2), axis=0, return_counts=True); print("faces", len(F2), "bad edges", int((k != 2).sum()), "area by colour", np.bincount(L, ar(V, F)).round(1), np.bincount(L[j], ar(V2, F2)).round(1), "tiny", int((ar(V2, F2) < 1e-9).sum()))
dd = cKDTree(V).query(V2[rg.choice(len(V2), 60000)], workers=-1)[0]; print("corner moved p99 %.3f mm" % np.percentile(dd, 99), round(time.time() - t), "s"); np.savez(a.out, v=V2, f=F2.astype(np.int32), l=L[j].astype(np.int16), **{k: z[k][j] for k in ("cap", "brush_gold") if k in z.files})
