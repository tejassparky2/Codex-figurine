"""Contact boundaries decided once, as designed objects (docs/WORKFLOW_V2.md S5; owner 2026-12-02: "do how you do
in Blender": every region a designed object with a clean edge, never a texture guess).

There is NO default method: each contact in contacts.json names one.  What is known about each, measured on family
70th round 11 (2026-12-02, the executor's contact_cut.py; circle fixtures went 12 -> 14 of 31):

  "primitive"  A designed 2-D shape laid on the surface in a local frame; the triangles are CUT along its outline, so
               the edge is exact, like a face drawn in Blender.  It is applied to the whole front SHELL (every face
               within shell_mm behind the visible surface under the shape), not only to visible faces: visible-only
               left hidden walls in the old colour and broke the 3-D edge.  With "fit" the shape's place and size are
               measured from the rough piece already there (buckle = rounded rectangle around the largest silver
               piece, minus the opening it encloses).  WORKED: buckle, hairline, brow curve.
  "grow"       A feature spreads over its own raised surface: geodesic growth of at most dist_mm from its present
               faces, never across a concave crease sharper than crease_deg.  WORKED: brows (0.35 mm, 12 deg).
  "proud"      "In front of the base": faces near a seed that stand at least min_height above the surface fitted to
               the surrounding base take the object's colour.  WORKED: a thumb resting on a garment.
  "cut"        Crease-weighted 2-label min-cut in a band between the two object cores, no colour evidence in the
               band.  ONLY where the objects meet in ONE clear crease (a hand going into a pocket).  It FAILED on
               teeth (more ragged), on the buckle (the frame turned black) and on a thumb (painted garment colour):
               sculpts carry many small creases (strands, wrinkles, tooth bumps).

Also measured to fail, and not offered here: a front top-hat relief threshold for small parts on a curved base (the
buckle stands 0.3 mm proud of a belt that drops 4.4 mm across it).
  "refit"      GROW then REFIT: the grown piece is measured and replaced by a designed shape (brow / stroke: a
               tapered band; teeth: one crescent pinned at the mouth corners), cut exactly on the front shell.
               WORKED in round 12: growing alone copied every brow hair and tooth bump (11 fixtures regressed, wiggle
               0.2-0.8); refit brought it to 6.

ORDER (round 12, measured): a designed stroke on a SMOOTH surface is erased by a crease cut that runs after it.
    1. labels, plane cuts
    2. contacts.py apply --stage pre      grow / proud / cut: they only move labels along the sculpt
    3. the job's crease cut, ONCE
    4. contacts.py apply --stage post     primitive / refit: designed shapes, cut exactly; out.npz gets `designed`
    5. contacts.py specks                 the only step after the designs: merges pieces under 1.5 mm2 that are not
                                          designed into their longest-border neighbour
"proud" is for a smooth base only (a thumb on a shirt).  On hair it failed (base misfit 0.65-1.1 mm) and on a
cuff|pocket it painted trousers; for hair|skin edges use a primitive stroke or a refit.

contacts.json
{
  "palette": {"skin": [...], "black": "...", ...},   # optional when the tool gets --names (names in label order
                                                     #   of the job's bare hex list, or JOB.yaml)
  "contacts": [
    {"id": "grandpa.buckle", "method": "primitive", "zone": [x0, x1, y0, y1, z0, z1],
     "at": [x, y, z],                       # a point on the object (the shape's centre unless "fit" moves it)
     "normal": [0, -1, 0],                  # optional; default = the surface normal around `at`
     "right": [1, 0, 0],                    # direction of the shape's +u axis (projected on the surface)
     "shape": {"kind": "frame", "w": 9, "h": 7, "t": 1.4, "corner": 1.0},
     "fit": {"colour": "silver"},           # optional: take centre, w, h, rot (and t for a frame) from the pieces of
                                            #   this colour in the zone ("pick": all | largest | nearest; "min_mm2");
                                            #   keep the zone tight; numbers in "shape" then only fill gaps
     "colour": "silver",                    # painted inside the shape
     "outside": "black", "reach_mm": 1.5,   # optional: this colour within reach_mm outside the outline
     "only": ["black", "silver"],           # optional: only faces now in these colours are touched
     "shell_mm": 1.0},                      # faces this far behind the visible surface are painted too
    {"id": "mom.brow_r", "method": "grow", "zone": [...], "colour": "black", "at": [x, y, z],
     "dist_mm": 0.35, "crease_deg": 12, "over": ["skin"],
     "snap_mm": 1.5},                       # `at` snaps to the nearest face of the colour within this (default 1.5)
    {"id": "girl.thumb", "method": "proud", "zone": [...], "colour": "skin", "at": [x, y, z],
     "radius": 3.0, "base_ring": [4.0, 7.0], "base": ["pink"], "min_height": 0.4, "from": ["pink"]},
    {"id": "grandpa.hand|pocket", "method": "cut", "zone": [...], "a": "skin", "b": "black", "band_mm": 1.5,
     "seeds_a": [[x, y, z]], "seeds_b": [[x, y, z]], "island_mm2": 1.5}
  ]
}
    {"id": "dad.brow_r", "method": "refit", "kind": "brow", "zone": [...], "at": [x, y, z], "colour": "black",
     "outside": "skin", "grow": {"dist_mm": 0.35, "crease_deg": 12, "over": ["skin"]},   # optional grow first
     "reach_mm": 1.5, "join_mm": 3.0,       # join_mm: also take pieces of the colour this near `at` (a broken brow)
     "right": [1, 0, 0]}                    # teeth: `right` must run along the mouth
Shapes (mm, local u/v frame; `rot` in degrees):
  polygon  {points: [[u, v], ...]}  a closed outline (a traced eye opening)
  any shape may carry "clip": {another shape}: only the part inside both is painted (an iris clipped by the lids)
  ellipse  {ru, rv, rot}            rect {w, h, corner, rot}        frame {w, h, t, corner, rot}  (a rect ring)
  crescent {half_w, top, bottom}    teeth: the band between two parabolas pinned at (+-half_w, 0); at u = 0 the
                                    upper edge is at v = top, the lower at v = -bottom
  stroke   {points: [[u, v], ...], w0, w1, w2}   a brow / hairline join: a smooth centre line (cubic through the
                                    points) with width w0 -> w1 (middle) -> w2; `points3d` gives them as model points
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import dijkstra

from . import boundary as B
from .model import colour_index

T_CONCAVE, T_CONVEX = np.deg2rad(12.0), np.deg2rad(30.0)      # as crease_cut.py (family 70th E1)
BIG = 1e9
METHODS = ("primitive", "grow", "proud", "cut", "refit")
SNAP_MM = 1.5              # `at` of a grow snaps to the nearest face of its colour within this distance


def load(path):
    d = json.loads(Path(path).read_text(encoding="utf-8"))
    d.setdefault("contacts", [])
    d.setdefault("palette", {})
    for c in d["contacts"]:
        if c.get("method") not in METHODS:
            raise ValueError(f"contact {c.get('id', '?')}: 'method' must be one of {METHODS} (there is no default)")
    return d


def _zone_ids(V, F, box):
    x0, x1, y0, y1, z0, z1 = map(float, box)
    v0 = V[F[:, 0]]
    pre = np.flatnonzero((v0[:, 0] > x0 - 3) & (v0[:, 0] < x1 + 3) & (v0[:, 1] > y0 - 3) & (v0[:, 1] < y1 + 3)
                         & (v0[:, 2] > z0 - 3) & (v0[:, 2] < z1 + 3))
    c = V[F[pre]].mean(1)
    return pre[(c[:, 0] > x0) & (c[:, 0] < x1) & (c[:, 1] > y0) & (c[:, 1] < y1) & (c[:, 2] > z0) & (c[:, 2] < z1)]


def _idx(names_idx, cols):
    return [names_idx[x] for x in cols if names_idx.get(x) is not None]


# ------------------------------------------------------------------ cut ---
def cut_contact(V, F, L, c, names_idx):
    """Re-decide the a|b boundary inside the zone by one min-cut.  Only for a single clear crease."""
    import maxflow
    ka, kb = names_idx[c["a"]], names_idx[c["b"]]
    ids = _zone_ids(V, F, c["zone"])
    rep = {"id": c["id"], "method": "cut", "changed_faces": 0, "changed_mm2": 0.0}
    sel = ids[np.isin(L[ids], [ka, kb])]
    if not len(sel):
        rep["skipped"] = "no faces of either colour in the zone"
        return L, rep
    topo = B.Topo(V, F, sel)
    Ls = L[sel].astype(np.int64)
    band = float(c.get("band_mm", 1.5))
    diff = Ls[topo.fa] != Ls[topo.fb]
    if not diff.any():
        rep["skipped"] = "the two colours do not touch in the zone"
        return L, rep
    w = np.linalg.norm(topo.cen[topo.fa] - topo.cen[topo.fb], axis=1) + 1e-9
    G = coo_matrix((np.r_[w, w], (np.r_[topo.fa, topo.fb], np.r_[topo.fb, topo.fa])), shape=(topo.nf, topo.nf)).tocsr()
    src = np.unique(np.r_[topo.fa[diff], topo.fb[diff]])
    dist = dijkstra(G, indices=src, min_only=True, limit=band * 1.5)
    free = np.isfinite(dist) & (dist < band)
    cc, ca, _ = B.components(topo, Ls)
    free |= ca[cc] < float(c.get("island_mm2", 1.5))          # a speck must not anchor the boundary
    core_a = ~free & (Ls == ka)
    core_b = ~free & (Ls == kb)
    r_seed = float(c.get("seed_mm", 0.8))
    for key, core, other in (("seeds_a", core_a, core_b), ("seeds_b", core_b, core_a)):
        for sd in c.get(key, []):
            near = np.linalg.norm(topo.cen - np.asarray(sd, float)[None], axis=1) < r_seed
            core |= near
            other &= ~near
    if not core_a.any() or not core_b.any():
        rep["skipped"] = "one side has no core left: band_mm is too wide for this zone (or add seeds)"
        return L, rep
    th, concave = topo.dihedral()
    g = np.where(concave, np.exp(-th / T_CONCAVE), np.exp(-th / T_CONVEX))
    wt = topo.elen * g + 1e-7
    gr = maxflow.Graph[float](topo.nf, len(wt))
    nodes = gr.add_nodes(topo.nf)
    gr.add_edges(topo.fa, topo.fb, wt, wt)
    gr.add_grid_tedges(nodes, np.where(core_a, BIG, 0.0), np.where(core_b, BIG, 0.0))     # source = a
    gr.maxflow()
    new = np.where(gr.get_grid_segments(nodes), kb, ka)
    ch = new != Ls
    before, after = B.raggedness(topo, Ls, ka, kb), B.raggedness(topo, new, ka, kb)
    rep.update(changed_faces=int(ch.sum()), changed_mm2=round(float(topo.area[ch].sum()), 3),
               free_mm2=round(float(topo.area[free].sum()), 2), before=before, after=after)
    if after["wiggle"] > before["wiggle"] and after["ragged"] and not c.get("force"):
        rep["reverted"] = ("the cut made the edge MORE ragged (many small creases here): nothing changed; use a "
                           "primitive, grow or proud for this contact")
        rep.update(changed_faces=0, changed_mm2=0.0)
        return L, rep
    out = L.copy()
    out[sel] = new
    return out, rep


# ------------------------------------------------------------------ grow ---
def grow_contact(V, F, L, c, names_idx):
    """A feature spreads over its own raised surface: up to dist_mm, never across a sharp concave crease."""
    k = names_idx[c["colour"]]
    ids = _zone_ids(V, F, c["zone"])
    rep = {"id": c["id"], "method": "grow", "changed_faces": 0, "changed_mm2": 0.0}
    if not len(ids):
        rep["skipped"] = "no faces in the zone"
        return L, rep
    topo = B.Topo(V, F, ids)
    Ls = L[ids].astype(np.int64)
    feat = Ls == k
    if not feat.any():
        rep["skipped"] = f"no {c['colour']} face in the zone: nothing to grow from (paint a primitive first)"
        return L, rep
    if "at" in c:                                             # only the piece(s) at the given point(s)
        # `at` comes from a circle on a screenshot (good to 1-2 mm) or a landmark: snap it to the nearest face of
        # the feature's colour within snap_mm instead of skipping (family 70th round 12: a moustache was skipped).
        cc, _, _ = B.components(topo, Ls)
        pts = np.asarray(c["at"], float).reshape(-1, 3)
        snap = float(c.get("snap_mm", SNAP_MM))
        fi = np.flatnonzero(feat)
        keep, snapped, missed = set(), [], []
        for p in pts:
            d = np.linalg.norm(topo.cen[fi] - p[None], axis=1)
            j = int(d.argmin())
            if d[j] <= snap:
                keep.add(int(cc[fi[j]]))
                snapped.append(round(float(d[j]), 3))
            else:
                missed.append(round(float(d[j]), 2))
        rep["snapped_mm"] = snapped
        if missed:
            rep["at_missed_mm"] = missed
        feat &= np.isin(cc, list(keep))
        if not feat.any():
            rep["skipped"] = (f"no {c['colour']} face within snap_mm = {snap} mm of `at`; the nearest is "
                              f"{min(missed)} mm away (move `at`, or raise snap_mm if that piece is the feature)")
            return L, rep
    th, concave = topo.dihedral()
    ok = ~(concave & (th > np.deg2rad(float(c.get("crease_deg", 12.0)))))
    w = np.linalg.norm(topo.cen[topo.fa] - topo.cen[topo.fb], axis=1)[ok] + 1e-9
    a_, b_ = topo.fa[ok], topo.fb[ok]
    G = coo_matrix((np.r_[w, w], (np.r_[a_, b_], np.r_[b_, a_])), shape=(topo.nf, topo.nf)).tocsr()
    lim = float(c.get("dist_mm", 0.35))
    dist = dijkstra(G, indices=np.flatnonzero(feat), min_only=True, limit=lim)
    take = np.isfinite(dist) & (dist <= lim) & ~feat
    if c.get("over"):
        take &= np.isin(Ls, _idx(names_idx, c["over"]))
    out = L.copy()
    out[ids[take]] = k
    rep.update(changed_faces=int(take.sum()), changed_mm2=round(float(topo.area[take].sum()), 3))
    return out, rep


# ------------------------------------------------------------------ proud ---
def proud_contact(V, F, L, c, names_idx):
    """'In front of the base': faces near `at` standing min_height above the quadric fitted to the base ring."""
    k = names_idx[c["colour"]]
    ids = _zone_ids(V, F, c["zone"])
    rep = {"id": c["id"], "method": "proud", "changed_faces": 0, "changed_mm2": 0.0}
    if not len(ids):
        rep["skipped"] = "no faces in the zone"
        return L, rep
    at, n, eu, ev = local_frame(V, F, ids, c["at"], c.get("normal"), c.get("right"))
    P = V[F[ids]].astype(np.float64)
    cen = P.mean(1)
    area = 0.5 * np.linalg.norm(np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]), axis=1)
    rel = cen - at[None]
    u, v, h = rel @ eu, rel @ ev, rel @ n
    r = np.hypot(u, v)
    r_in = float(c.get("radius", 3.0))
    lo, hi = c.get("base_ring", [r_in + 1.0, r_in + 4.0])
    Ls = L[ids]
    ring = (r >= lo) & (r <= hi)
    if c.get("base"):
        ring &= np.isin(Ls, _idx(names_idx, c["base"]))
    if ring.sum() < 30:
        rep["skipped"] = "too few base faces in the ring to fit the base surface"
        return L, rep
    A = np.stack([np.ones(ring.sum()), u[ring], v[ring], u[ring] ** 2, u[ring] * v[ring], v[ring] ** 2], 1)
    sw = np.sqrt(area[ring])
    hr = h[ring]
    coef, *_ = np.linalg.lstsq(A * sw[:, None], hr * sw, rcond=None)
    for _ in range(4):                                        # robust refit (Huber): folds, strands and a neighbouring
        res = hr - A @ coef                                   #   object inside the ring must not tilt the base surface
        sig = 1.4826 * np.median(np.abs(res - np.median(res))) + 1e-6
        wr = sw * np.sqrt(np.minimum(1.0, 1.5 * sig / (np.abs(res) + 1e-9)))
        coef, *_ = np.linalg.lstsq(A * wr[:, None], hr * wr, rcond=None)
    base_h = coef[0] + coef[1] * u + coef[2] * v + coef[3] * u * u + coef[4] * u * v + coef[5] * v * v
    take = (r < r_in) & ((h - base_h) >= float(c.get("min_height", 0.4))) & (Ls != k)
    if c.get("from"):
        take &= np.isin(Ls, _idx(names_idx, c["from"]))
    out = L.copy()
    out[ids[take]] = k
    res = h[ring] - base_h[ring]
    resid = float(np.sqrt(np.average(res ** 2, weights=area[ring])))
    mad = float(1.4826 * np.median(np.abs(res - np.median(res))))        # the typical misfit, outliers ignored
    mh = float(c.get("min_height", 0.4))
    rep.update(changed_faces=int(take.sum()), changed_mm2=round(float(area[take].sum()), 3),
               base_fit_rms_mm=round(resid, 3), base_fit_mad_mm=round(mad, 3),
               ring_outlier_share=round(float(area[ring][np.abs(res) > mh].sum() / area[ring].sum()), 3))
    if mad > 0.5 * mh:
        rep["warning"] = (f"the base is not a smooth surface here (typical misfit {mad:.2f} mm vs min_height {mh}): "
                          f"'proud' is the wrong method for this contact; draw it as a primitive (stroke / ellipse "
                          f"with points3d) or raise min_height above {2 * mad:.1f} mm")
    return out, rep


# ------------------------------------------------------------------ primitives ---
def _rot(u, v, deg):
    a = np.deg2rad(deg)
    return u * np.cos(a) + v * np.sin(a), -u * np.sin(a) + v * np.cos(a)


def _sd_round_rect(u, v, w, h, r):
    r = min(r, w / 2, h / 2)
    qx, qy = np.abs(u) - (w / 2 - r), np.abs(v) - (h / 2 - r)
    return np.hypot(np.maximum(qx, 0), np.maximum(qy, 0)) + np.minimum(np.maximum(qx, qy), 0) - r


def _sd_polygon(P, u, v):
    """Signed distance to a closed polygon (negative inside)."""
    u, v = np.asarray(u, float), np.asarray(v, float)
    d2 = np.full(u.shape, np.inf)
    inside = np.zeros(u.shape, bool)
    n = len(P)
    for i in range(n):
        a, b = P[i], P[(i + 1) % n]
        e = b - a
        t = np.clip(((u - a[0]) * e[0] + (v - a[1]) * e[1]) / max(float(e @ e), 1e-12), 0, 1)
        d2 = np.minimum(d2, (u - a[0] - t * e[0]) ** 2 + (v - a[1] - t * e[1]) ** 2)
        cond = (a[1] > v) != (b[1] > v)
        with np.errstate(divide="ignore", invalid="ignore"):
            xi = a[0] + (v - a[1]) * e[0] / (e[1] if e[1] else 1e-12)
        inside ^= cond & (u < xi)
    return np.where(inside, -1.0, 1.0) * np.sqrt(d2)


def shape_field(shape, u, v):
    """Signed field of a shape at local (u, v): negative inside, positive outside, zero on the outline.
    "clip": another shape; the result is the part inside BOTH (an iris clipped by the lids)."""
    if shape.get("clip"):
        own = {k_: v_ for k_, v_ in shape.items() if k_ != "clip"}
        return np.maximum(_shape_field(own, u, v), shape_field(shape["clip"], u, v))
    return _shape_field(shape, u, v)


def _shape_field(shape, u, v):
    k = shape["kind"]
    if k not in ("stroke", "polygon", "band", "lens"):
        u, v = u - shape.get("cu", 0.0), v - shape.get("cv", 0.0)
        if shape.get("rot"):
            u, v = _rot(u, v, shape["rot"])
    if k == "ellipse":
        ru, rv = float(shape["ru"]), float(shape["rv"])
        return (np.hypot(u / ru, v / rv) - 1.0) * min(ru, rv)
    if k == "polygon":                                    # a closed outline (eye opening, teeth opening), mm
        return _sd_polygon(np.asarray(shape["points"], float), u, v)
    if k == "band":                                       # a refitted brow / moustache / hairline stroke
        a_, c_ = np.asarray(shape["axis"], float), np.asarray(shape["centre"], float)
        U = (u - c_[0]) * a_[0] + (v - c_[1]) * a_[1]
        W = -(u - c_[0]) * a_[1] + (v - c_[1]) * a_[0]
        end = np.sqrt(np.clip(np.minimum(U - shape["u0"], shape["u1"] - U) / float(shape.get("taper", 0.35)), 0, 1))
        th = np.clip(np.polyval(shape["tt"], U), shape.get("min_half", 0.12), shape.get("max_half", 1.4)) * end
        return np.abs(W - np.polyval(shape["cc"], U)) - th
    if k == "lens":                                       # a refitted teeth crescent: two curves pinned at the ends
        f = np.maximum(v - np.polyval(shape["top"], u), np.polyval(shape["bottom"], u) - v)
        return np.maximum(f, np.maximum(shape["u0"] - u, u - shape["u1"]))
    if k == "rect":
        return _sd_round_rect(u, v, shape["w"], shape["h"], shape.get("corner", 0.0))
    if k == "frame":
        t = float(shape["t"])
        outer = _sd_round_rect(u, v, shape["w"], shape["h"], shape.get("corner", 0.0))
        inner = _sd_round_rect(u, v, shape["w"] - 2 * t, shape["h"] - 2 * t, max(shape.get("corner", 0.0) - t, 0.0))
        return np.maximum(outer, -inner)
    if k == "crescent":
        hw, top, bot = float(shape["half_w"]), float(shape["top"]), float(shape["bottom"])
        x = np.clip(u / hw, -1.5, 1.5)
        upper = top * (1 - x * x)                       # both edges pinned at (+-half_w, 0)
        lower = -bot * (1 - x * x)
        f = np.maximum(v - upper, lower - v)
        return np.where(np.abs(u) > hw, np.maximum(f, np.abs(u) - hw), f)
    if k == "stroke":
        P = np.asarray(shape["points"], float)
        n = max(len(P) * 24, 48)
        t = np.linspace(0, 1, len(P))
        tt = np.linspace(0, 1, n)
        deg = min(3, len(P) - 1)
        cu = np.polyval(np.polyfit(t, P[:, 0], deg), tt)
        cv = np.polyval(np.polyfit(t, P[:, 1], deg), tt)
        w0, w1, w2 = float(shape["w0"]), float(shape["w1"]), float(shape.get("w2", shape["w0"]))
        half = np.where(tt < 0.5, w0 + (w1 - w0) * (tt / 0.5), w1 + (w2 - w1) * ((tt - 0.5) / 0.5)) / 2
        best = np.full(np.shape(u), np.inf)
        for i in range(n):                              # union of discs along the line = a smooth tapered stroke
            best = np.minimum(best, np.hypot(u - cu[i], v - cv[i]) - half[i])
        return best
    raise ValueError(f"unknown shape kind '{k}'")


def local_frame(V, F, ids, at, normal=None, right=None):
    at = np.asarray(at, float)
    P = V[F[ids]].astype(np.float64)
    n_f = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0])
    cen = P.mean(1)
    if normal is None:
        near = np.linalg.norm(cen - at[None], axis=1) < 2.5
        n = n_f[near].sum(0) if near.any() else n_f.sum(0)
    else:
        n = np.asarray(normal, float)
    n = n / np.linalg.norm(n)
    r = np.asarray(right if right is not None else [1.0, 0.0, 0.0], float)
    eu = r - (r @ n) * n
    if np.linalg.norm(eu) < 1e-6:
        eu = np.cross(n, [0, 0, 1.0])
    eu /= np.linalg.norm(eu)
    ev = np.cross(n, eu)
    return at, n, eu, ev


def front_shell(u, v, d, shell_mm, cell=0.15):
    """Faces within shell_mm behind the visible surface at their (u, v): the front shell, hidden walls included.
    d = height along the frame normal (larger = nearer the viewer)."""
    from scipy.ndimage import maximum_filter
    iu = np.floor((u - u.min()) / cell).astype(int)
    iv = np.floor((v - v.min()) / cell).astype(int)
    front = np.full((iu.max() + 1, iv.max() + 1), -np.inf)
    np.maximum.at(front, (iu, iv), d)
    front = maximum_filter(front, size=3)                 # fills pinholes between small triangles
    return d >= front[iu, iv] - shell_mm


def fit_shape(shape, u, v, piece, hole=None):
    """Take a shape's centre, size and rotation from the rough piece (bool mask over faces with coords u, v)."""
    s = dict(shape)
    pu, pv = u[piece], v[piece]
    cu, cv = float((pu.min() + pu.max()) / 2), float((pv.min() + pv.max()) / 2)
    best = None
    for rot in np.arange(-45.0, 45.1, 1.0):               # the level of the tightest box around the piece
        ru_, rv_ = _rot(pu - cu, pv - cv, rot)
        ext = np.percentile(ru_, [1, 99]), np.percentile(rv_, [1, 99])
        box_area = (ext[0][1] - ext[0][0]) * (ext[1][1] - ext[1][0])
        if best is None or box_area < best[0]:
            best = (box_area, float(rot), ext)
    rot = best[1]
    if abs(rot) < float(s.get("max_rot", 12.0)):          # nearly level: a designed object sits level
        rot = 0.0
        ru_, rv_ = pu - cu, pv - cv
        best = (0.0, 0.0, (np.percentile(ru_, [1, 99]), np.percentile(rv_, [1, 99])))
    (lo_u, hi_u), (lo_v, hi_v) = best[2]
    c_u, c_v = (lo_u + hi_u) / 2, (lo_v + hi_v) / 2
    back = _rot(np.array([c_u]), np.array([c_v]), -rot)
    s.update(cu=cu + float(back[0][0]), cv=cv + float(back[1][0]), rot=rot)
    w, h = float(hi_u - lo_u), float(hi_v - lo_v)
    if s["kind"] == "ellipse":
        s.update(ru=w / 2, rv=h / 2)
    elif s["kind"] in ("rect", "frame"):
        s.update(w=w, h=h)
        s.setdefault("corner", min(w, h) * 0.15)
        if s["kind"] == "frame" and hole is not None and hole.sum() > 10:
            hu, hv = _rot(u[hole] - s["cu"], v[hole] - s["cv"], rot)
            iw = float(np.percentile(hu, 97) - np.percentile(hu, 3))
            ih = float(np.percentile(hv, 97) - np.percentile(hv, 3))
            s["t"] = float(np.clip(((w - iw) + (h - ih)) / 4, 0.4, min(w, h) / 2 - 0.2))
    return s


def split_by_field(V, F, L, f_v, mask, k_in, k_out=None, parent=None):
    """Cut the triangles of `mask` along the zero set of a per-vertex field and paint the inside k_in.

    Conforming: an edge is cut at one point shared by both triangles on it, so the mesh stays watertight and the
    surface is unchanged.  Triangles outside the mask that share a cut edge are split too but keep their colour.
    Returns V, F, L, parent (index of the original face per new face)."""
    V = np.asarray(V); F = np.asarray(F); L = np.asarray(L)
    nf = len(F)
    parent = np.arange(nf) if parent is None else np.asarray(parent)
    s = f_v < 0
    fm = np.flatnonzero(mask)
    tri = F[fm]
    cross_m = (s[tri].any(1)) & (~s[tri].all(1))
    cutf = fm[cross_m]
    if not len(cutf):
        Ln = L.copy()
        Ln[fm[s[tri].all(1)]] = k_in
        if k_out is not None:
            Ln[fm[~s[tri].any(1)]] = k_out
        return V, F, Ln, parent
    e = np.stack([F[cutf][:, [0, 1]], F[cutf][:, [1, 2]], F[cutf][:, [2, 0]]], 1).reshape(-1, 2)
    e = e[s[e[:, 0]] != s[e[:, 1]]]
    e = np.unique(np.sort(e, axis=1), axis=0)
    nv = len(V)
    key = e[:, 0].astype(np.int64) * (nv + 1) + e[:, 1]
    fa_, fb_ = f_v[e[:, 0]], f_v[e[:, 1]]
    t = np.clip(fa_ / (fa_ - fb_), 0.02, 0.98)[:, None]
    newv = V[e[:, 0]] * (1 - t) + V[e[:, 1]] * t
    V2 = np.concatenate([V, newv.astype(V.dtype)])
    order = np.argsort(key)
    key_s = key[order]

    def mid(a, b):
        lo, hi = np.minimum(a, b), np.maximum(a, b)
        k = lo.astype(np.int64) * (nv + 1) + hi
        pos = np.clip(np.searchsorted(key_s, k), 0, len(key_s) - 1)
        return np.where(key_s[pos] == k, nv + order[pos], -1)

    m = (mid(F[:, 0], F[:, 1]), mid(F[:, 1], F[:, 2]), mid(F[:, 2], F[:, 0]))
    ncut = (m[0] >= 0).astype(int) + (m[1] >= 0) + (m[2] >= 0)
    keep = ncut == 0
    outF, outP = [F[keep]], [np.flatnonzero(keep)]
    for rot in range(3):                                  # rotate so each case sees fixed edge positions
        a, b, c = F[:, rot], F[:, (rot + 1) % 3], F[:, (rot + 2) % 3]
        mab, mca = m[rot], m[(rot + 2) % 3]
        one = np.flatnonzero((ncut == 1) & (mab >= 0))    # one cut edge (a-b): two triangles
        if len(one):
            outF += [np.stack([a[one], mab[one], c[one]], 1), np.stack([mab[one], b[one], c[one]], 1)]
            outP += [one, one]
        two = np.flatnonzero((ncut == 2) & (mab >= 0) & (mca >= 0))   # cut edges a-b and c-a: a is alone
        if len(two):
            outF += [np.stack([a[two], mab[two], mca[two]], 1), np.stack([mab[two], b[two], c[two]], 1),
                     np.stack([mab[two], c[two], mca[two]], 1)]
            outP += [two, two, two]
    three = np.flatnonzero(ncut == 3)                     # cannot come from one field; kept for safety
    if len(three):
        a, b, c = F[three, 0], F[three, 1], F[three, 2]
        outF += [np.stack([a, m[0][three], m[2][three]], 1), np.stack([m[0][three], b, m[1][three]], 1),
                 np.stack([m[2][three], m[1][three], c], 1), np.stack([m[0][three], m[1][three], m[2][three]], 1)]
        outP += [three] * 4
    F2 = np.concatenate(outF).astype(F.dtype)
    P2 = np.concatenate(outP)
    L2 = L[P2].copy()
    f2 = np.concatenate([f_v, np.zeros(len(newv))])
    fc = f2[F2].mean(1)                                   # cut vertices sit on the outline (0): the mean has the side
    inm = mask[P2]
    L2[inm & (fc < 0)] = k_in
    if k_out is not None:
        L2[inm & (fc >= 0)] = k_out
    return V2, F2, L2, parent[P2]


def primitive_contact(V, F, L, c, names_idx, parent=None):
    ids = _zone_ids(V, F, c["zone"])
    rep = {"id": c["id"], "method": "primitive", "shape": c["shape"]["kind"]}
    if not len(ids):
        rep["skipped"] = "no faces in the zone"
        return V, F, L, parent, rep
    at, n, eu, ev = local_frame(V, F, ids, c["at"], c.get("normal"), c.get("right"))
    P = V[F[ids]].astype(np.float64)
    cen = P.mean(1) - at[None]
    fu, fv, fd = cen @ eu, cen @ ev, cen @ n
    shell = front_shell(fu, fv, fd, float(c.get("shell_mm", 1.0)))
    shape = dict(c["shape"])
    Lz = L[ids]
    if shape["kind"] == "stroke" and "points3d" in shape:
        q = np.asarray(shape["points3d"], float) - at[None]
        shape["points"] = np.stack([q @ eu, q @ ev], 1).tolist()
    if c.get("fit"):
        kf = names_idx.get(c["fit"]["colour"])
        topo = B.Topo(V, F, ids[shell])
        cc, ca, col = B.components(topo, Lz[shell].astype(np.int64))
        d0 = np.linalg.norm(topo.cen - at[None], axis=1)
        cand = np.flatnonzero((col == kf) & (ca >= float(c["fit"].get("min_mm2", 0.5))))
        if not len(cand):
            rep["skipped"] = f"fit: no piece of {c['fit']['colour']} of {c['fit'].get('min_mm2', 0.5)} mm2 or more in the zone"
            return V, F, L, parent, rep
        pick = c["fit"].get("pick", "all")
        if pick == "largest":
            chosen = [cand[ca[cand].argmax()]]
        elif pick == "nearest":
            chosen = [cand[np.array([d0[cc == k_].min() for k_ in cand]).argmin()]]
        else:                                             # "all": a rough object is often in several pieces
            chosen = list(cand)
        piece = np.zeros(len(ids), bool)
        piece[np.flatnonzero(shell)[np.isin(cc, chosen)]] = True
        pu, pv = fu[piece], fv[piece]
        inside = shell & ~piece & (fu > np.percentile(pu, 15)) & (fu < np.percentile(pu, 85)) \
            & (fv > np.percentile(pv, 15)) & (fv < np.percentile(pv, 85))
        shape = fit_shape(shape, fu, fv, piece, inside if shape["kind"] == "frame" else None)
        rep["fitted"] = {k_: (round(v_, 3) if isinstance(v_, float) else v_) for k_, v_ in shape.items() if k_ != "points"}
    vid = np.unique(F[ids])
    rel = V[vid].astype(np.float64) - at[None]
    f_v = np.full(len(V), 1e3)
    f_v[vid] = shape_field(shape, rel @ eu, rel @ ev)
    ok = shell.copy()
    if c.get("only"):
        ok &= np.isin(Lz, _idx(names_idx, c["only"]))
    mask = np.zeros(len(F), bool)
    mask[ids[ok]] = True
    k_in = names_idx[c["colour"]]
    k_out = names_idx[c["outside"]] if c.get("outside") else None
    if k_out is not None:                                # the outside colour only within reach of the outline
        far = np.flatnonzero(mask)[f_v[F[mask]].min(1) > float(c.get("reach_mm", 1.5))]
        mask[far] = False
    nf0 = len(F)
    V2, F2, L2, par = split_by_field(V, F, L, f_v, mask, k_in, k_out, parent)
    P2 = V2[F2].astype(np.float64)
    a2 = 0.5 * np.linalg.norm(np.cross(P2[:, 1] - P2[:, 0], P2[:, 2] - P2[:, 0]), axis=1)
    inz = _zone_ids(V2, F2, c["zone"])
    rep.update(faces_before=nf0, faces_after=int(len(F2)),
               painted_mm2=round(float(a2[inz][L2[inz] == k_in].sum()), 2))
    return V2, F2, L2, par, rep


def colours_used(contacts):
    used = {c[k] for c in contacts for k in ("a", "b", "colour", "outside") if isinstance(c.get(k), str)}
    used |= {x for c in contacts for k in ("over", "only", "base", "from") for x in (c.get(k) or [])}
    used |= {c["fit"]["colour"] for c in contacts if isinstance(c.get("fit"), dict) and "colour" in c["fit"]}
    return used


def fit_band(u, v, pad=0.0, bin_mm=0.1):
    """A brow / moustache / hairline piece -> one smooth designed band (the approved cap-bust recipe, promoted from
    family 70th face_geo.refit_brow): main axis by PCA, cubic centre line, quadratic half-thickness, tapered ends."""
    m = np.array([u.mean(), v.mean()])
    ev, evec = np.linalg.eigh(np.cov(np.stack([u - m[0], v - m[1]])))
    a = evec[:, 1] * (1 if evec[0, 1] > 0 else -1)
    U = (u - m[0]) * a[0] + (v - m[1]) * a[1]
    W = -(u - m[0]) * a[1] + (v - m[1]) * a[0]
    bin_mm = max(bin_mm, 8.0 * float(np.ptp(U)) / max(len(U), 1))   # coarse meshes: at least ~8 faces per bin
    bins = np.round(U / bin_mm).astype(int)
    ub, top, bot = [], [], []
    for k in np.unique(bins):
        sb = bins == k
        if sb.sum() >= 4:
            ub.append(k * bin_mm); top.append(np.percentile(W[sb], 96)); bot.append(np.percentile(W[sb], 4))
    if len(ub) < 6:
        return None
    ub, top, bot = map(np.array, (ub, top, bot))
    top, bot = top + pad, bot - pad                           # face centres -> face extents (pad = half a face)
    return {"kind": "band", "axis": a.tolist(), "centre": m.tolist(), "u0": float(U.min() - pad),
            "u1": float(U.max() + pad), "cc": np.polyfit(ub, (top + bot) / 2, 3).tolist(),
            "tt": np.polyfit(ub, np.clip((top - bot) / 2, 0.1, None), 2).tolist()}


def fit_lens(u, v, pad=0.0, bin_mm=0.1):
    """Teeth -> ONE crescent pinned at the mouth corners: quartic top and bottom through the piece's outline."""
    bin_mm = max(bin_mm, 8.0 * float(np.ptp(u)) / max(len(u), 1))
    bins = np.round(u / bin_mm).astype(int)
    ub, top, bot = [], [], []
    for k in np.unique(bins):
        sb = bins == k
        if sb.sum() >= 3:
            ub.append(k * bin_mm); top.append(v[sb].max()); bot.append(v[sb].min())
    if len(ub) < 8:
        return None
    ub, top, bot = map(np.array, (ub, top, bot))
    top, bot = top + pad, bot - pad
    ml, mr = (top[0] + bot[0]) / 2, (top[-1] + bot[-1]) / 2
    e0, e1 = float(u.min() - pad), float(u.max() + pad)
    x = np.r_[e0, ub, e1]
    w = np.r_[50.0, np.ones(len(ub)), 50.0]
    return {"kind": "lens", "u0": e0, "u1": e1,
            "top": np.polyfit(x, np.r_[ml, top, mr], 4, w=w).tolist(),
            "bottom": np.polyfit(x, np.r_[ml, bot, mr], 4, w=w).tolist()}


def refit_contact(V, F, L, c, names_idx, parent=None):
    """GROW then REFIT (family 70th round 12: a grown edge copies every brow hair and tooth bump; 11 fixtures
    regressed, a light smoothing did not help; refitting the grown piece as a designed shape did: 11 -> 6).

    The piece of `colour` at `at` (optionally grown first: "grow": {dist_mm, crease_deg, over}) is measured in the
    local frame and replaced by a designed shape cut exactly along its outline on the front shell: inside = colour,
    outside (within reach_mm) = `outside`.  kind: "brow" / "stroke" -> a tapered band; "teeth" -> a pinned crescent.
    Other pieces of the same colour (hair) are not touched."""
    rep = {"id": c["id"], "method": "refit", "kind": c.get("kind")}
    if c.get("kind") not in ("brow", "stroke", "teeth"):
        raise ValueError(f"contact {c['id']}: refit 'kind' must be brow, stroke or teeth")
    if "outside" not in c:
        raise ValueError(f"contact {c['id']}: refit needs 'outside' (the colour around the feature)")
    if c.get("grow"):
        g = {**c["grow"], "id": c["id"], "zone": c["zone"], "colour": c["colour"], "at": c["at"],
             "snap_mm": c.get("snap_mm", SNAP_MM)}
        L, grep_ = grow_contact(V, F, L, g, names_idx)
        rep["grown_mm2"] = grep_.get("changed_mm2", 0.0)
        if "skipped" in grep_:
            rep["skipped"] = grep_["skipped"]
            return V, F, L, parent, rep
    ids = _zone_ids(V, F, c["zone"])
    if not len(ids):
        rep["skipped"] = "no faces in the zone"
        return V, F, L, parent, rep
    k_in, k_out = names_idx[c["colour"]], names_idx[c["outside"]]
    at, n, eu, ev = local_frame(V, F, ids, c["at"] if np.ndim(c["at"]) == 1 else np.mean(c["at"], 0), c.get("normal"),
                                c.get("right"))
    P = V[F[ids]].astype(np.float64)
    cen = P.mean(1) - at[None]
    fu, fv, fd = cen @ eu, cen @ ev, cen @ n
    shell = front_shell(fu, fv, fd, float(c.get("shell_mm", 1.0)))
    Lz = L[ids].astype(np.int64)
    topo = B.Topo(V, F, ids[shell])
    cc, ca, col = B.components(topo, Lz[shell])
    feat = np.flatnonzero(Lz[shell] == k_in)
    if not len(feat):
        rep["skipped"] = f"no {c['colour']} face on the front shell of the zone"
        return V, F, L, parent, rep
    pts = np.asarray(c["at"], float).reshape(-1, 3)
    keep = set()
    for q in pts:
        dq = np.linalg.norm(topo.cen[feat] - q[None], axis=1)
        if dq.min() <= float(c.get("snap_mm", SNAP_MM)):
            keep.add(int(cc[feat[dq.argmin()]]))
    if not keep:
        rep["skipped"] = f"no {c['colour']} face within snap_mm of `at`"
        return V, F, L, parent, rep
    if c.get("join_mm"):                                      # a rough feature is often in several pieces
        near = np.linalg.norm(topo.cen[feat] - pts.mean(0)[None], axis=1) < float(c["join_mm"])
        big = ca[cc[feat]] > float(c.get("exclude_big_mm2", 25.0))
        keep |= set(map(int, cc[feat[near & ~big]]))
    piece_s = np.isin(cc, list(keep))
    piece = np.zeros(len(ids), bool)
    piece[np.flatnonzero(shell)[piece_s]] = True
    pa = 0.5 * np.linalg.norm(np.cross(P[piece][:, 1] - P[piece][:, 0], P[piece][:, 2] - P[piece][:, 0]), axis=1)
    shape = (fit_lens if c["kind"] == "teeth" else fit_band)(fu[piece], fv[piece], 0.5 * float(np.sqrt(np.median(pa))))
    if shape is None:
        rep["skipped"] = "the piece is too small to fit a shape"
        return V, F, L, parent, rep
    for k_ in ("taper", "min_half", "max_half"):
        if k_ in c:
            shape[k_] = c[k_]
    vid = np.unique(F[ids])
    rel = V[vid].astype(np.float64) - at[None]
    f_v = np.full(len(V), 1e3)
    f_v[vid] = shape_field(shape, rel @ eu, rel @ ev)
    ok = shell & (piece | (Lz == k_out))                      # other pieces of the colour (hair) stay as they are
    mask = np.zeros(len(F), bool)
    mask[ids[ok]] = True
    far = np.flatnonzero(mask)[(f_v[F[mask]].min(1) > float(c.get("reach_mm", 1.5)))]
    far = far[L[far] != k_in]                                 # the old piece is always re-decided, also far out
    mask[far] = False
    a0 = float(0.5 * np.linalg.norm(np.cross(P[piece][:, 1] - P[piece][:, 0], P[piece][:, 2] - P[piece][:, 0]), axis=1).sum())
    nf0 = len(F)
    V2, F2, L2, par = split_by_field(V, F, L, f_v, mask, k_in, k_out, parent)
    inz = _zone_ids(V2, F2, c["zone"])
    P2 = V2[F2[inz]].astype(np.float64)
    a2 = 0.5 * np.linalg.norm(np.cross(P2[:, 1] - P2[:, 0], P2[:, 2] - P2[:, 0]), axis=1)
    inside = f_v_new_inside(V2, F2, inz, at, eu, ev, shape) & (L2[inz] == k_in)
    rep.update(shape=shape["kind"], piece_mm2=round(a0, 2), designed_mm2=round(float(a2[inside].sum()), 2),
               faces_before=nf0, faces_after=int(len(F2)))
    return V2, F2, L2, par, rep


def f_v_new_inside(V, F, ids, at, eu, ev, shape):
    c = V[F[ids]].astype(np.float64).mean(1) - at[None]
    return shape_field(shape, c @ eu, c @ ev) < 0


STAGE = {"grow": "pre", "proud": "pre", "cut": "pre", "primitive": "post", "refit": "post"}


def merge_specks(V, F, L, designed=None, min_mm2=1.5, zone=None, passes=2):
    """The only step allowed after the designs: pieces under min_mm2 that are NOT designed take the colour of the
    neighbour they share the longest border with.  Designed faces (primitive / refit) are never changed and a
    designed catchlight or button is never a speck.  -> (L, merged pieces, merged mm2)."""
    ids = None if zone is None else _zone_ids(V, F, zone)
    topo = B.Topo(V, F, ids)
    sel = np.arange(len(F)) if ids is None else ids
    Ls = L[sel].astype(np.int64)
    des = np.zeros(len(sel), bool) if designed is None else np.asarray(designed, bool)[sel]
    n_m, a_m = 0, 0.0
    for _ in range(passes):
        cc, ca, col = B.components(topo, Ls)
        has_des = np.bincount(cc, weights=des, minlength=len(ca)) > 0
        small = (ca < min_mm2) & ~has_des
        if not small.any():
            break
        e = np.flatnonzero(cc[topo.fa] != cc[topo.fb])
        a_, b_ = cc[topo.fa[e]], cc[topo.fb[e]]
        w = topo.elen[e]
        best = {}
        for x, y, ww in ((a_, b_, w), (b_, a_, w)):
            m = small[x]
            key = x[m].astype(np.int64) * 64 + col[y[m]]
            uq, inv = np.unique(key, return_inverse=True)
            tot = np.bincount(inv, weights=ww[m])
            for kk, t in zip(uq, tot):
                best.setdefault(int(kk // 64), {}).setdefault(int(kk % 64), 0.0)
                best[int(kk // 64)][int(kk % 64)] += float(t)
        newcol = col.copy()
        for comp, d_ in best.items():
            newcol[comp] = max(d_, key=d_.get)
            n_m += 1
            a_m += float(ca[comp])
        Ls = newcol[cc]
    out = L.copy()
    out[sel] = Ls
    return out, n_m, round(a_m, 2)


def apply(model, contacts, only=None, names=None, stage=None):
    """Run every contact in order on a Model.  -> (V, F, L, parent, reports).
    names: colour names -> hex(es) from the command line (model.read_names); the file's own palette wins."""
    from .model import merge_names
    names = merge_names(contacts.get("palette"), names)
    unknown = sorted(colours_used(contacts["contacts"]) - set(names))
    if unknown:
        raise ValueError(f"colour name(s) {unknown} have no hex: add a 'palette' block to the contacts file, or pass "
                         f"--names (names in the label order of --palette, e.g. --names skin,black,white); known: "
                         f"{sorted(names)}")
    idx = {nm: colour_index(model, names, nm) for nm in names}
    V, F, L = model.V, model.F, model.L.copy()
    parent = model.parent if model.parent is not None else np.arange(len(F))
    designed = getattr(model, "designed", None)
    designed = np.zeros(len(F), bool) if designed is None else np.asarray(designed, bool).copy()
    reps = []
    for c in contacts["contacts"]:
        if only and c["id"] not in only:
            continue
        if stage and STAGE[c["method"]] != stage:
            continue
        need = [c[k] for k in ("a", "b", "colour") if k in c]
        if any(idx.get(x) is None for x in need):
            reps.append({"id": c["id"], "method": c["method"], "skipped": "a colour is not in the model's palette"})
            continue
        if c["method"] == "cut":
            L, rep = cut_contact(V, F, L, c, idx)
        elif c["method"] == "grow":
            L, rep = grow_contact(V, F, L, c, idx)
        elif c["method"] == "proud":
            L, rep = proud_contact(V, F, L, c, idx)
        else:
            L0, n0 = L, len(F)
            p0 = np.arange(n0)
            fn = refit_contact if c["method"] == "refit" else primitive_contact
            V, F, L, pidx, rep = fn(V, F, L, c, idx, p0)
            if pidx is None:
                pidx = p0
            if "skipped" not in rep:
                designed = designed[pidx] | (L != L0[pidx]) | _in_shape_zone(V, F, c, L, idx)
            parent = parent[pidx]
        reps.append(rep)
    apply.last_designed = designed          # faces a design painted: the speck merge must not touch them
    return V, F, L, parent, reps


def _in_shape_zone(V, F, c, L, idx):
    """Faces of the contact's own colour inside its zone: what a design just painted (also when the colour was
    already right, so a redrawn feature is protected from the speck merge)."""
    out = np.zeros(len(F), bool)
    ids = _zone_ids(V, F, c["zone"])
    out[ids[L[ids] == idx[c["colour"]]]] = True
    return out
