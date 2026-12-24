"""pic5.py OUTBASE : the small clip on a rim with the filament end wedged in the new slot, for the picture"""
import sys, numpy as np, manifold3d as m, clip as K
b, s, c = K.solid(K.SIZES["S"][0], 1); al = np.arctan(K.VA / 2); x = K.VX - (K.FIL / np.cos(al) - K.VW) / K.VA
sp = lambda p: m.Manifold.sphere(K.FIL / 2, 24).translate(tuple(map(float, p)))
P = [(x - max(0, -z - .5) ** 2 * .012, K.CY + (K.WAVE * (.5 + .5 * np.cos(2 * np.pi * (z - 6.5) / 11)) if abs(z - 6.5) < 5.5 else 0) + (max(0, z - 13) ** 2 * .022) , z) for z in np.linspace(-9, 24, 80)]
fil = m.Manifold.batch_boolean([m.Manifold.hull(sp(a) + sp(q)) for a, q in zip(P, P[1:])], m.OpType.Add)
V, F, L, o = [], [], [], 0
for g, l in ((b, None), (fil, 3)):
    q = g.to_mesh(); v = np.asarray(q.vert_properties)[:, :3]; f = np.asarray(q.tri_verts); V.append(v); F.append(f + o); L.append(K.colours(q) if l is None else np.full(len(f), l, np.int8)); o += len(v)
V = np.vstack(V); V = np.c_[V[:, 2], V[:, 0], V[:, 1]]; F = np.vstack(F); np.savez(sys.argv[1], v=V[F].reshape(-1, 3), f=np.arange(3 * len(F)).reshape(-1, 3).astype(np.int32), l=np.concatenate(L)); print(V.min(0).round(1), V.max(0).round(1))
