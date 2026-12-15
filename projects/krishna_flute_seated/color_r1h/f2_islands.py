"""r1f f2: small paint islands (< MAXA mm2 (default 2.0), one host label all round, not in the lips/mouth box) INSIDE THE BEARD BOX only (lower face below the
nose): black in skin -> skin, skin in black -> black.  Faces the front design grid could not see (grazing jaw sides,
moustache underside) keep r1e labels and leave specks; this cleans them without touching eyes, brows or hair.
python f2_islands.py IN.npz OUT.npz [MAXA]"""
import sys, json
sys.path.insert(0, __file__.replace("\\", "/").rsplit("/", 2)[0] + "/color_r1c")
import numpy as np, r, meshops
N_ = {0: 'skin', 1: 'black'}
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
src, dst = sys.argv[1], sys.argv[2]; MAXA = float(sys.argv[3]) if len(sys.argv) > 3 else 2.0
z, V, F, L = r.load(src); A = r.job.areas(V, F); C = V[F].mean(1); a, b, h = r.abh(C)
box = (np.abs(a) < 20) & (b < -5.5) & (b > -30) & (h > -14)
fa, fb, _ = meshops.face_adjacency(F, len(V))
same = L[fa] == L[fb]
nc, cp = connected_components(coo_matrix((np.ones(same.sum()), (fa[same], fb[same])), shape=(len(F),) * 2), directed=False)
ca = np.bincount(cp, A, nc); inb = np.bincount(cp, box.astype(float), nc) == np.bincount(cp, minlength=nc)
d = ~same
pairs = np.unique(np.r_[np.c_[cp[fa[d]], L[fb[d]]], np.c_[cp[fb[d]], L[fa[d]]]], axis=0)
nh = np.bincount(pairs[:, 0], minlength=nc); host = np.full(nc, -1); host[pairs[:, 0]] = pairs[:, 1]
lab = np.zeros(nc, int); lab[cp] = L
mo = np.zeros(len(F), bool); mo[:] = (np.abs(a - 0.74) < 7.5) & (b > -14.0) & (b < -9.0)   # lips + mouth line: never
inm = np.bincount(cp, mo.astype(float), nc) > 0
import os
if os.environ.get("MOUTH_BLACK_ONLY"):          # r1g: only black specks in skin INSIDE the lips/mouth box (left by the strip fix)
    isl = (ca < MAXA) & (nh == 1) & inm & (lab == r.BLACK) & (host == r.SKIN)
else:
    isl = (ca < MAXA) & (nh == 1) & inb & ~inm & np.isin(lab, [r.SKIN, r.BLACK]) & np.isin(host, [r.SKIN, r.BLACK])
cen = np.c_[np.bincount(cp, a * A, nc), np.bincount(cp, b * A, nc)] / np.maximum(ca, 1e-9)[:, None]
ch = isl[cp]
out = {"black_in_skin": [int((isl & (lab == r.BLACK)).sum()), round(float(ca[isl & (lab == r.BLACK)].sum()), 3)],
       "skin_in_black": [int((isl & (lab == r.SKIN)).sum()), round(float(ca[isl & (lab == r.SKIN)].sum()), 3)]}
big = isl & (ca > 0.6)
out["over_0.6mm2_at_ab"] = [[round(float(cen[k, 0]), 1), round(float(cen[k, 1]), 1), N_[lab[k]], round(float(ca[k]), 2)] for k in np.flatnonzero(big)]
L2 = L.copy(); L2[ch] = host[cp[ch]]; z["l"] = L2.astype(np.uint8); np.savez(dst, **z); print(json.dumps(out))
