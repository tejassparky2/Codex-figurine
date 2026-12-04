"""Couple round 5 shared data (port of family color_r14/geo.py). The family r14/r15 scripts trace features from the
SCULPT with mm thresholds tuned on family heads; the couple heads are ~1.3x larger (eyes 10 x 7.4 mm vs 7.9 x 5.3),
so every script works on the mesh scaled by 1/SC and finalize scales back."""
import sys, json
from pathlib import Path
import numpy as np
H = Path(__file__).resolve().parent; C = H.parent
SC = 1.3
HEAD_N = True        # eye frames use the head-frame normal (r4 frames), not the gaze of each eyeball
SKIN, BLACK, WHITE, GOLD, PURPLE = range(5)
BROWN, SILVER, LBLUE, RED, TAN, PINK = -11, -12, -13, -14, -15, -16       # family labels the couple does not have
NAMES = ["bride", "groom"]                                                 # whole/person_final.npy: 0 bride, 1 groom
EYES = [("bride_R", None), ("bride_L", None), ("groom_R", None), ("groom_L", None)]   # R = person's right = screen left
START = C / "whole" / "final_r4g.npz"


def load(path=None):
    z = np.load(path or START)
    V = z["v"].astype(np.float64); F = z["f"].astype(np.int64); L = z["l"].astype(np.int16); par = z["parent"].astype(np.int64)
    if path is None or Path(path).resolve() == START.resolve():
        V = V / SC
    return V, F, L, par


def person_of(par):
    return np.load(C / "person.npy")[par].astype(np.int8)


def normals(V, F):
    n = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]])
    a = np.linalg.norm(n, axis=1); return n / np.maximum(a, 1e-12)[:, None], a / 2


def adjacency(F):
    nv = int(F.max()) + 1
    e = np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]])
    key = np.minimum(e[:, 0], e[:, 1]).astype(np.int64) * nv + np.maximum(e[:, 0], e[:, 1])
    fid = np.tile(np.arange(len(F)), 3)
    o = np.argsort(key, kind="stable"); key = key[o]; fid = fid[o]
    same = key[1:] == key[:-1]
    return fid[:-1][same], fid[1:][same]


def components(F, mask):
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components
    idx = np.flatnonzero(mask); sub = F[idx]
    fa, fb = adjacency(sub)
    g = coo_matrix((np.ones(len(fa), bool), (fa, fb)), shape=(len(idx), len(idx)))
    n, lab = connected_components(g, directed=False)
    out = np.full(len(F), -1, np.int64); out[idx] = lab
    return out, n

# r5 eye design from the approved art (couple_v2.png), measured on the art crops:
IRIS_K = 0.50                          # iris diameter = opening height (clipped by both lids, white left and right)
GAZE = {"bride": -0.08, "groom": 0.10}  # iris centre - opening centre, fraction of opening width, + = screen right
CATCH_X = -1                           # catchlight UPPER LEFT on all four eyes (owner, round 4)
LASH = {"bride": 1.0, "groom": 0.75}   # mm (scaled space): bride thick lash, groom a thinner lid line
MIRROR = False                         # own traced outline per eye (mirror-averaging put the bride L iris on her lower lid)
LASH_CLEAN = True
O_CLOSE = 1.0                          # mm (scaled): closes notches in the traced opening (bride L iris lip)
O_HULL = True                          # eye openings are convex almonds: hull removes the sculpt notch
BROW_PEOPLE = ["groom"]                 # bride brow traces leak into her hair (hairline excluded from the height map); her r4g brows are kept
