"""c3_glasses.py IN OUT: (1) the glasses frame by GEOMETRY, not texture (owner r1 circles: bridge bar skin, hinge ends mixed):
faces in the glasses box whose ray straight inwards (-normal) leaves the mesh within THICK mm are a thin tube (rims, bridge, nose pads,
arms) -> grey; faces facing the inside of a tube (thickness measured the same way) too.  Ears and hair locks are outside the box / thicker.
(2) black specks < 0.6 mm2 inside the eye designs (protected) that are not the iris or lash -> the colour round them (white)."""
import sys
from pathlib import Path
import numpy as np
from scipy.sparse import coo_matrix; from scipy.sparse.csgraph import connected_components
ROOT = Path(__file__).resolve().parents[4]; sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]
from qa_az import render as RD
THICK = 1.4; BOX = (-19.5, 19.5, -32, 2, 113.5, 126.5); GREY = 3
z = dict(np.load(sys.argv[1])); V = z["v"].astype(np.float64); F = z["f"].astype(np.int64); L = z["l"].astype(np.int64); pr = z["protect"].astype(bool)
C = V[F].mean(1); n = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); A = np.linalg.norm(n, axis=1) / 2; n /= np.maximum(2 * A, 1e-12)[:, None]
x0, x1, y0, y1, z0, z1 = BOX
inb = np.flatnonzero((C[:, 0] > x0) & (C[:, 0] < x1) & (C[:, 1] > y0) & (C[:, 1] < y1) & (C[:, 2] > z0) & (C[:, 2] < z1))
E = RD.EmbreeIds(V, F)
org = C[inb] - n[inb] * 1e-3; prim, dist = E.cast(org, -n[inb])
th = np.where(prim >= 0, dist, 99.0)
tube = inb[(th < THICK) & ~pr[inb]]
before = np.bincount(L[tube], minlength=8)
L[tube] = GREY
print("frame faces", len(tube), "were (skin,black,white,grey,...)", before[:7].tolist())
# eye-white specks
fa = np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]); fa.sort(1); ix = np.tile(np.arange(len(F)), 3)
k = fa[:, 0] * len(V) + fa[:, 1]; o = np.argsort(k, kind="stable"); s = k[o]; e = np.where(s[1:] == s[:-1])[0]; a, b = ix[o][e], ix[o][e + 1]
ln = np.linalg.norm(V[fa[o][e][:, 0]] - V[fa[o][e][:, 1]], axis=1)
m = L[a] == L[b]; nc, cc = connected_components(coo_matrix((np.ones(m.sum()), (a[m], b[m])), shape=(len(F),) * 2), directed=False)
ar = np.bincount(cc, A); allp = np.bincount(cc, (~pr).astype(float)) == 0; lc = np.zeros(nc, int); lc[cc] = L
q = L[a] != L[b]; B = np.zeros((nc, 8)); np.add.at(B, (cc[a[q]], L[b[q]]), ln[q]); np.add.at(B, (cc[b[q]], L[a[q]]), ln[q])
sp = (lc == 1) & (ar < 2.0) & (B[:, 2] > 0.5 * B.sum(1))
L[sp[cc]] = 2; print("eye-white specks -> white", int(sp.sum()), "pieces", round(float(ar[sp].sum()), 3), "mm2")
z["l"] = L.astype(np.int16); np.savez(sys.argv[2], **z)
