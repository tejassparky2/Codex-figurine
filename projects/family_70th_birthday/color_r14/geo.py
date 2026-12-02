"""Round 14 shared data: mesh, labels, people, normals, eye frames."""
import sys, json
from pathlib import Path
import numpy as np
H = Path(__file__).resolve().parent; JOB = H.parent; C = JOB / "color"
SKIN, BLACK, WHITE, LBLUE, SILVER, BROWN, RED, GOLD, TAN, PINK = range(10)
NAMES = ["grandpa", "grandma", "dad", "girl", "mom", "boy"]
# name, (x, z) of eye centre front view (from eyes_pixar.EYES); R = person's right = screen left
EYES = [("grandpa_R", (-66.5, 116.5)), ("grandpa_L", (-51.5, 116.3)), ("grandma_R", (-30.5, 106.3)), ("grandma_L", (-17.5, 107.0)),
        ("dad_R", (6.0, 117.5)), ("dad_L", (20.3, 119.6)), ("mom_R", (52.0, 107.3)), ("mom_L", (62.8, 109.8)),
        ("girl_R", (3.5, 62.9)), ("girl_L", (14.5, 65.3)), ("boy_R", (37.2, 76.8)), ("boy_L", (46.3, 76.8))]

def load(path=None):
    z = np.load(path or C / "whole" / "final_cut.npz")
    V = z["v"].astype(np.float64); F = z["f"].astype(np.int64); L = z["l"].astype(np.int16); par = z["parent"].astype(np.int64)
    return V, F, L, par

def person_of(par):
    return np.load(C / "person.npy")[par].astype(np.int8)

def normals(V, F):
    n = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]])
    a = np.linalg.norm(n, axis=1); return n / np.maximum(a, 1e-12)[:, None], a / 2


def adjacency(F):
    """pairs (fa, fb) of faces sharing an edge (manifold edges only)."""
    nv = int(F.max()) + 1
    e = np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]])
    key = np.minimum(e[:, 0], e[:, 1]).astype(np.int64) * nv + np.maximum(e[:, 0], e[:, 1])
    fid = np.tile(np.arange(len(F)), 3)
    o = np.argsort(key, kind="stable"); key = key[o]; fid = fid[o]
    same = key[1:] == key[:-1]
    return fid[:-1][same], fid[1:][same]


def components(F, mask):
    """connected components among faces where mask; returns comp id per face (-1 outside), n"""
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components
    idx = np.flatnonzero(mask); sub = F[idx]
    fa, fb = adjacency(sub)
    g = coo_matrix((np.ones(len(fa), bool), (fa, fb)), shape=(len(idx), len(idx)))
    n, lab = connected_components(g, directed=False)
    out = np.full(len(F), -1, np.int64); out[idx] = lab
    return out, n
