"""Widen a sideburn band ON THE SURFACE onto the cheek (coordinator 2026-12-05: the gate's autocheck read his right
sideburn, 0.74-0.88 mm wide on its side but 0.38 mm from the front, as a 0.54 mm2 strand; the owner circled that
front-view line before (G1), and the art's beard is solid: widen 0.1-0.15 mm onto the cheek, do not declare).

Geometry (horizontal sections, work/sb_section.py): his right sideburn sits on the corner where the hair mass steps out
~0.3-0.6 mm from the cheek; seen from the front it is at the head's silhouette and the cheek next to it runs straight
forward, edge-on to the front camera.  So the front width only grows while the black climbs the rounded skin corner
(~0.3 mm of surface); beyond that the cheek is edge-on and more black shows only from the side.

widen(): geodesic distance (Dijkstra over skin faces) from the band's border, only on the cheek side (`side` within
60 deg of the step from the border), inside a zone along `up` with smooth ends; cut conformingly at distance g
(cut.split) and the skin inside turns black.
FAILED first (kept out of the chain): growing the band in a FRONT-VIEW image and cutting the view mask into the mesh
(hmap.Proj.apply).  The pixels right of the band are the edge-on cheek, so the mask landed on cheek faces 1-3 mm
forward: a separate black patch with straight cut ends seen from yaw 20-35 (3.2 mm2 on the mesh for 0.86 mm2 in view).

front_widths(): the band's horizontal width per image row seen from a snapview yaw (the run nearest the seed column).
RESULT on his right sideburn (g 0.15 mm, work/try_sb.py): 0.399 mm2 turned black, front width median 0.342 -> 0.342 mm,
strand 0.542 -> 0.518 mm2 (still >= 0.5), small ragged teeth in side views: the front sliver is bounded by the
occlusion (work/sb_bound.py), so this is NOT in the chain; REPORT.md (j).
"""
import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import dijkstra
from scipy.spatial import cKDTree
import r6, cut, hmap, snapview


def _free_protected(V, F, L, P, cand, free_mm):
    """the groom's protect is the r5u WINDOW round each eye; it reaches back to the side of the head, so the cheek by
    his sideburn is protected SKIN 6.4 mm from the nearest designed eye face.  Protected skin faces farther than
    free_mm from every protected non-skin face (the designed eye) may change."""
    free = np.zeros(len(F), bool)
    des = P & (L != r6.SKIN)
    c = cand & P
    if not c.any():
        return free
    cen = V[F].mean(1)
    if des.any():
        dist, _ = cKDTree(cen[des]).query(cen[c], distance_upper_bound=free_mm + 1)
        free[np.flatnonzero(c)[dist > free_mm]] = True
    else:
        free[c] = True
    return free


def widen(d, seed, g=0.15, zone=(-1.8, 1.8), ends=0.5, side=(1, -1, 0), up=(0, 0, 1), rad=3.5, free_mm=2.0,
          min_cos=0.5, log=print):
    V, F, L = d["v"], d["f"], d["l"]
    P, cap = d["protect"], d["cap"]
    seed = np.asarray(seed, float); up = np.asarray(up, float); up /= np.linalg.norm(up)
    side = np.asarray(side, float); side /= np.linalg.norm(side)
    cen = V[F].mean(1)
    sel = r6.ball(V, F, seed, rad, cen)
    skin = sel & (L == r6.SKIN) & ~cap
    free = _free_protected(V, F, L, P, skin, free_mm)
    may = skin & (~P | free)
    # the band = the black component (inside sel) holding the black face nearest the seed
    blk = sel & (L == r6.BLACK)
    comp, _ = r6.components(F, blk)
    ib = np.flatnonzero(blk)
    band = comp == comp[ib[np.argmin(np.linalg.norm(cen[ib] - seed, axis=1))]]
    # sources = vertices shared by band faces and changeable skin faces
    inb = np.zeros(len(V), bool); inb[F[band]] = True
    ins = np.zeros(len(V), bool); ins[F[may]] = True
    src = np.flatnonzero(inb & ins)
    # graph over the changeable skin faces' edges
    fm = F[may]
    e = np.concatenate([fm[:, [0, 1]], fm[:, [1, 2]], fm[:, [2, 0]]]).astype(np.int64)
    e = np.unique(np.sort(e, 1), axis=0)
    w = np.linalg.norm(V[e[:, 0]] - V[e[:, 1]], axis=1)
    vs = np.unique(e); loc = np.full(len(V), -1, np.int64); loc[vs] = np.arange(len(vs))
    G = coo_matrix((w, (loc[e[:, 0]], loc[e[:, 1]])), shape=(len(vs), len(vs))).tocsr()
    srcl = loc[src]
    dist, _, srcs = dijkstra(G, directed=False, indices=srcl, min_only=True, limit=g * 3 + 0.05,
                             return_predecessors=True)
    reach = np.isfinite(dist)
    q = np.where(srcs >= 0, srcs, 0)
    step = V[vs] - V[vs[q]]
    sl = np.linalg.norm(step, axis=1)
    okdir = (sl < 1e-9) | ((step @ side) >= min_cos * sl)
    u = (V[vs] - seed) @ up
    t = np.clip(np.minimum(u - zone[0], zone[1] - u) / ends, 0, 1)
    wgt = t * t * (3 - 2 * t)                                          # smoothstep ends
    s = np.full(len(V), np.nan)
    sv = np.where(reach & okdir, dist - g * wgt, 1.0)
    s[vs] = sv
    s[vs[(sv >= 0) & (wgt <= 0)]] = 1.0
    V2, F2, arr, _ = cut.split(V, F, s, [L, cap, d["src"], P, may])
    L2, cap2, src2, prot2, may2 = arr
    s2 = np.full(len(V2), np.nan); s2[:len(V)] = s; s2[len(V):] = 0.0
    sf = s2[F2]
    newb = may2 & np.isfinite(sf).all(1) & (sf.mean(1) < 0) & (L2 == r6.SKIN)
    L2 = L2.copy(); L2[newb] = r6.BLACK
    _, A = r6.normals(V2, F2)
    info = dict(g=g, sources=int(len(src)), faces_black=int(newb.sum()), mesh_mm2=round(float(A[newb].sum()), 3),
                of_protected=int((newb & prot2).sum()), faces_added=int(len(F2) - len(F)))
    log(f"    sideburn widen: {info}")
    d = dict(d); d.update(v=V2, f=F2, l=L2, cap=cap2, src=src2, protect=prot2)
    return d, info


def front_widths(d, seed, yaw=0.0, zone=(-1.8, 1.8), half=2.5, ppm=120):
    """per image row in the zone: horizontal length (mm) of the black run nearest the seed column, seen from yaw."""
    V, F, L = d["v"], d["f"], d["l"]
    seed = np.asarray(seed, float)
    pr = hmap.Proj(V, F, seed, snapview.view_dir(yaw), [0, 0, 1], half, ppm, r6.ball(V, F, seed, 2 * half))
    lab = np.where(pr.ids >= 0, L[np.maximum(pr.ids, 0)], -1)
    B = lab == r6.BLACK
    sx, sy, _ = pr.pix(seed[None]); sx, sy = float(sx[0]), float(sy[0])
    out = []
    for y in range(max(0, int(sy - zone[1] * ppm)), min(pr.W, int(sy - zone[0] * ppm) + 1)):
        xs = np.flatnonzero(B[y])
        if not len(xs):
            out.append(0.0); continue
        runs = np.split(xs, np.flatnonzero(np.diff(xs) > 1) + 1)
        r = min(runs, key=lambda r: abs((r[0] + r[-1]) / 2 - sx))
        out.append((r[-1] - r[0] + 1) / ppm)
    return np.array(out)
