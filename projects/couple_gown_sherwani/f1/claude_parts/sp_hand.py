"""Small parts: a hand (skin limb end) carries no clothing colour.  Clothing-colour pieces on the hand that are
enclosed by the hand's skin (they do not reach the sleeve or the trousers: those continue past the ball's rim) are
texture shadow painted as cloth (owner circles r5.G9 fingers, r5.N6 thumb): they become skin.

Mesh-connected pieces only: a trouser leg behind the fist is a different surface, so a hand piece can never join it
through the image, only through the mesh.  Guards: the piece is fully inside the ball (not cut by its rim), at
least `skin_share` of its border is skin (the rest may be a watch strap / bangle), and it is smaller than max_mm2.
run(d, feat, log) -> d, info"""
import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
import r6


def run(d, feat, log=print):
    V, F, L = d["v"], d["f"], d["l"]
    cen = V[F].mean(1); _, A = r6.normals(V, F)
    sel = r6.ball(V, F, feat["at"], feat.get("r", 9.0), cen) & ~d["cap"]
    idx = np.flatnonzero(sel)
    sub = F[idx]; fa, fb = r6.adjacency(sub)
    Ls = L[idx]
    same = Ls[fa] == Ls[fb]
    g = coo_matrix((np.ones(int(same.sum())), (fa[same], fb[same])), shape=(len(idx), len(idx)))
    n, comp = connected_components(g, directed=False)
    area = np.bincount(comp, A[idx], n)
    # rim: faces of sel with an edge not shared inside sel (the ball's rim, open crop edges)
    nv = int(F.max()) + 1
    e = np.concatenate([sub[:, [0, 1]], sub[:, [1, 2]], sub[:, [2, 0]]]).astype(np.int64)
    key = np.minimum(e[:, 0], e[:, 1]) * nv + np.maximum(e[:, 0], e[:, 1])
    _, inv, cnt = np.unique(key, return_inverse=True, return_counts=True)
    rim = np.unique(np.tile(np.arange(len(idx)), 3)[cnt[inv] == 1])
    open_c = np.zeros(n, bool); open_c[comp[rim]] = True
    lab_of = np.zeros(n, np.int64); lab_of[comp] = Ls
    # border composition per piece
    diff = ~same
    c1 = np.r_[comp[fa[diff]], comp[fb[diff]]]; l2 = np.r_[Ls[fb[diff]], Ls[fa[diff]]]
    skin = feat.get("skin", r6.SKIN)
    bord = np.bincount(c1, minlength=n).astype(float)
    bskin = np.bincount(c1[l2 == skin], minlength=n).astype(float)
    cloth = np.isin(lab_of, feat.get("clothes", [r6.PURPLE]))
    prot = np.bincount(comp, d["protect"][idx].astype(float), n) > 0
    go = cloth & ~open_c & ~prot & (area < feat.get("max_mm2", 80.0)) & (area > feat.get("min_mm2", 0.0)) \
        & (bskin >= feat.get("skin_share", 0.6) * np.maximum(bord, 1))
    ch = go[comp]
    L = L.copy(); L[idx[ch]] = skin
    info = {"pieces": int(go.sum()), "faces": int(ch.sum()), "mm2": round(float(area[go].sum()), 2),
            "piece_mm2": [round(float(a), 2) for a in area[go]],
            "left_open_cloth_mm2": round(float(area[cloth & open_c].sum()), 1)}
    log(f"    hand {feat['id']}: {info}")
    d = dict(d); d["l"] = L
    return d, info
