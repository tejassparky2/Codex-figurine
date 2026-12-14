"""wrong_colour.py: ONE reusable leak / wrong-colour detector for any coloured figurine npz (no per-model code).

Owner 2026-12-14: "reusable leak wrong color detector making each model own script and lot of agent time didn't
worked good".  Generalised from the couple-green-saree clean round (cleanb/islands.py, halo_normal.py, edges_all.py,
r2/step_test.py) and qa_az (islands, strands).  Every finding has an area (mm2), a 3D point, a zoomed LIT close-up
in filament colours, and a PRINTABLE flag (0.4 mm nozzle / 0.16 mm layer bar, owner rule): sub-resolution findings
are listed apart and never fail the run.

Checks (all on the model's own faces, print mm):
  island    same-colour piece < --island-max mm2 enclosed by one colour (share >= 0.6).  printable >= --print-mm2.
            An enclosed LINE (rectangle-equivalent aspect >= --strand-aspect) is reported as a strand.  With a
            texture / --tex-labels, a piece the reference paints the same colour (>= --ref-agree) is DESIGNED (button,
            pupil, bindi): listed, never failing.
  strand    thin pieces (qa_az check_thin, erosion r = --strand-r): printable when >= --strand-w wide and long.
  band      a thin band (stripe, crescent, border) BROKEN by a gap <= --band-gap mm of another colour, or pinched to a
            neck (owner saint r1: hood crescent broken at the stripe).
  halo      a thin rim of colour A lying ON the smooth surface of a big region of colour B (normal within --halo-ang
            deg of the nearest B face and within --halo-h mm of its plane, <= --halo-d mm away), while the rest of A's
            piece turns away (raised jewellery, beads, rims).  Gold rims round necklaces / bangles, skin rims round
            jewellery.  A piece lying flat on B over most of its area is a flat design, not a halo.
  texture   (--tex) label != the TEXTURE snapped to the palette over a contiguous area.  The snap is self-calibrated:
            per label, Lab prototypes = k-means of the texture on faces that carry that label (no hand-tuned colours).
            Tolerance band ONLY around CLAY creases (dihedral of smoothed normals > --crease-ang), never around paint
            edges: a band built from the paint's own edges hides streaks thinner than ~0.7 mm (known escape).
            --tex-labels KEY: the intended labels come from a per-face npz key (an approved labelling, a designed
            layer, a benchmark's tex_l) instead of a texture; pieces are OFFSET / PATCH / RIM (a thin band continuing
            its own colour past the intended edge = halo) / TEETH (a rim much taller than its mean width = sawtooth).
            A model npz carrying `frgb` (per-face texture, auto_colour.py output) needs no --tex.
  jagged    colour boundaries: tooth = deviation from the boundary smoothed at sigma 0.15 mm (edges_all.py);
            printable tooth > --tooth mm; one finding per run of teeth.  Wiggle (rad/mm) per colour pair in the JSON.
  art       (--art PNG, optional) front render vs the approved art snapped to the palette, coarse cells; a contiguous
            disagreement >= --art-min mm2 is a finding (registration by silhouette bounding box).

Declared allow-list: job declared.json {"designed": [{"id", "at": [x,y,z], "radius", "kinds": [...], "reason"}]}
(designed features: nath, sindoor, eye whites ...).  kinds = check names (island, strand, halo, texture, jagged, art)
or the old names (island -> island/strand).  Exit 1 if any PRINTABLE finding is not declared, else 0.

Ground truth (calibration): --truth-after AFTER.npz [--truth-parent parent.npy] = the same model after a fix (owner
hand paint decoded by owner_paint_truth.py, or a clean round).  Faces whose colour changed = true regions; reports
recall (regions with a printable finding touching them) and how many findings land on them.

Gate: a printable finding FAILS only when >= --corroborate checks agree at it or it is >= --big-mm2; hidden ones
(openness < --hidden-open) never fail.  Ranking: severity x openness x FRONT visibility (--front).

Owner circles (--circles FILE):
  * a list [{"name", "at", "radius"}]: is each circle caught (gate / printable / any) and at which rank;
  * a scripts/circles.py file ({"palette", "fixtures": [{"at", "radius", "expect": not / colour / clean_boundary}]}):
    RULE mode, every rule judged by the shared evaluator (pipeline/fixtures.py) on the full model, and which findings
    cover each failing point.  --crop-circles MM runs the checks only near the circles (6.8 M-face meshes).
Benchmark: --findings-json F writes {findings: [{type, fixture, faces, area_mm2, printable}], runtime_s} (one finding
per fault; types island / strand / halo / wrong_region / sawtooth); declared.json entries may carry "faces" (ids).

usage:
  python scripts/qa/wrong_colour.py MODEL.npz OUT_DIR [--job JOB.yaml | --palette skin=#E6BAA8,black=#0E0E10,...]
         [--tex intake/mesh.npz [--tex-xform T.json] | --tex-labels KEY] [--art art.png] [--declared declared.json]
         [--truth-after AFTER.npz [--truth-parent P.npy]] [--circles FILE [--crop-circles 3]]
         [--findings-json F.json] [--top 24] [--no-sheet]
MODEL.npz: v, f, l (per-face label, index into the palette order).  Optional per-face `protect` (bool) = designed.
OUT_DIR/wrong_colour.json (ranked findings), OUT_DIR/sheet.jpg (close-ups), OUT_DIR/overview.jpg.
"""
from __future__ import annotations

import argparse
import json
import math
import sys
import time
from pathlib import Path

import numpy as np
from scipy import sparse
from scipy.ndimage import gaussian_filter1d
from scipy.sparse.csgraph import connected_components
from scipy.spatial import cKDTree

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts")); sys.path.insert(0, str(ROOT))
from qa_az.core import Part, Palette, components  # noqa: E402

KIND_ALIAS = {"band": ("band",), "island": ("island", "strand"), "islands": ("island", "strand"), "strand": ("strand",),
              "halo": ("halo",), "texture": ("texture",), "wrong": ("texture",), "jagged": ("jagged",),
              "art": ("art",), "leak": ("island", "strand", "halo", "band", "texture")}


# ------------------------------------------------------------------------------------------------ inputs
def palette_from(args, n_labels):
    if args.job:
        from pipeline import job as J
        from pipeline import rules as R
        d = J.load(args.job)
        names, hexes = [], []
        for name, spool in (d.get("palette") or {}).items():
            sp = spool["spool"] if isinstance(spool, dict) else spool
            names.append(name)
            hexes.append(R.PREVIEW_HEX.get(sp, R.SHELF.get(sp, "#FF00FF")))
        return Palette(names, hexes)
    return Palette.parse(args.palette, n_labels)


def load_model(path):
    z = np.load(path, allow_pickle=False)
    k = {x.lower(): x for x in z.files}
    V = z[k["v"]].astype(np.float64); F = z[k["f"]].astype(np.int64); L = z[k["l"]].astype(np.int64)
    extra = {x: z[x] for x in z.files if x.lower() not in ("v", "f", "l") and z[x].shape[:1] == (len(F),)}
    return V, F, L, extra


def load_declared(path, fixture=None):
    if not path or not Path(path).exists():
        return []
    d = json.loads(Path(path).read_text(encoding="utf-8"))
    lst = d.get("designed", d.get("declared", [])) if isinstance(d, dict) else d
    out = []
    for e in lst:
        if fixture and e.get("fixture") not in (None, fixture):
            continue
        if "at" not in e and "faces" not in e:
            continue
        kinds = set()
        for k in e.get("kinds", ["leak", "jagged", "art"]):
            kinds |= set(KIND_ALIAS.get(k, (k,)))
        out.append(dict(id=e.get("id", e.get("name", "?")),
                        at=np.asarray(e["at"], float) if "at" in e else None,
                        faces=np.asarray(e["faces"], np.int64) if "faces" in e else None,
                        r=float(e.get("radius", e.get("r", 1.0))), kinds=kinds,
                        reason=e.get("reason", e.get("_why", ""))))
    return out


def declared_for(f, dec):
    """a finding is declared when it lies in a designed entry: by position (at + radius) or, for face-id entries
    (stable within one mesh), when >= half of its faces are the entry's faces."""
    for e in dec:
        if f["check"] not in e["kinds"]:
            continue
        if e["faces"] is not None:
            ff = f.get("_faces")
            if ff is not None and len(ff) and np.isin(ff, e["faces"]).mean() >= 0.5:
                return e["id"]
        elif np.linalg.norm(np.asarray(f["at"]) - e["at"]) <= e["r"] + f.get("radius", 0) * 0.5:
            return e["id"]
    return None


# ------------------------------------------------------------------------------------------------ geometry helpers
def comp_info(P):
    E = P.edges(); fa, fb = E["fa"], E["fb"]
    same = P.L[fa] == P.L[fb]
    nc, comp = components(len(P.F), fa[same], fb[same])
    carea = np.bincount(comp, P.area, nc)
    clab = np.zeros(nc, np.int64); clab[comp] = P.L
    return nc, comp, carea, clab


def edge_len(P, fa, fb):
    E = P.edges()
    return np.linalg.norm(P.V[E["e"][:, 0]] - P.V[E["e"][:, 1]], axis=1)


def group_stats(P, faces, grp, ng):
    """per group: area, centroid, mean normal, radius (max distance to the centroid)."""
    a = np.bincount(grp, P.area[faces], ng)
    c = np.stack([np.bincount(grp, P.cent[faces, k] * P.area[faces], ng) for k in range(3)], 1) / np.maximum(a, 1e-15)[:, None]
    n = np.stack([np.bincount(grp, P.normal[faces, k] * P.area[faces], ng) for k in range(3)], 1)
    n /= np.maximum(np.linalg.norm(n, axis=1), 1e-15)[:, None]
    r = np.zeros(ng); np.maximum.at(r, grp, np.linalg.norm(P.cent[faces] - c[grp], axis=1))
    return a, c, n, r


def smoothed_normals(P, it=2):
    E = P.edges(); fa, fb = E["fa"], E["fb"]
    n = P.normal * P.area[:, None]
    for _ in range(it):
        m = n.copy()
        np.add.at(m, fa, n[fb]); np.add.at(m, fb, n[fa])
        n = m
    return n / np.maximum(np.linalg.norm(n, axis=1), 1e-15)[:, None]


def crease_faces(P, ang=25.0, it=2):
    """faces on a CLAY crease/step: the smoothed-normal dihedral across one of their edges > ang deg."""
    E = P.edges(); fa, fb = E["fa"], E["fb"]
    sn = smoothed_normals(P, it)
    cosv = (sn[fa] * sn[fb]).sum(1)
    hit = cosv < math.cos(math.radians(ang))
    cf = np.zeros(len(P.F), bool); cf[fa[hit]] = True; cf[fb[hit]] = True
    return cf, sn


def surface_dist_from(P, seed, limit):
    """approximate surface distance (face-centroid graph, ALL labels) from the seed faces, up to limit mm."""
    from scipy.sparse.csgraph import dijkstra
    E = P.edges(); fa, fb = E["fa"], E["fb"]
    n = len(P.F)
    w = np.linalg.norm(P.cent[fa] - P.cent[fb], axis=1) + 1e-9
    G = sparse.coo_matrix((np.r_[w, w], (np.r_[fa, fb], np.r_[fb, fa])), shape=(n, n)).tocsr()
    src = np.flatnonzero(seed)
    if not len(src):
        return np.full(n, np.inf)
    return dijkstra(G, directed=False, indices=src, limit=limit, min_only=True)


def mk(check, kind, at, mm2, printable, sev, normal, faces=None, **extra):
    d = dict(check=check, kind=kind, at=[round(float(x), 3) for x in at], mm2=round(float(mm2), 4),
             printable=bool(printable), severity=round(float(sev), 3),
             normal=[round(float(x), 3) for x in normal])
    d.update({k: (round(float(v), 4) if isinstance(v, (float, np.floating)) else v) for k, v in extra.items()})
    d["_faces"] = faces
    return d


# ------------------------------------------------------------------------------------------------ checks
def check_islands(P, a, ci):
    nc, comp, carea, clab = ci
    small = np.flatnonzero(carea < a.island_max)
    E = P.edges(); fa, fb = E["fa"], E["fb"]
    bd = P.L[fa] != P.L[fb]
    el = edge_len(P, fa, fb)[bd]
    K = int(P.L.max()) + 1
    S = np.zeros((nc, K))
    np.add.at(S, (comp[fa[bd]], P.L[fb[bd]]), el); np.add.at(S, (comp[fb[bd]], P.L[fa[bd]]), el)
    sel = np.isin(comp, small)
    faces = np.flatnonzero(sel)
    u, grp = np.unique(comp[faces], return_inverse=True)
    ar, c, n, r = group_stats(P, faces, grp, len(u))
    out = []
    for i, k in enumerate(u):
        tot = S[k].sum()
        if tot <= 0:
            continue
        m = int(S[k].argmax()); sh = S[k, m] / tot
        if sh < a.island_share:
            continue
        mm2 = float(ar[i])
        if mm2 < a.list_min:
            continue
        # an enclosed LINE is a strand, not a speck: rectangle-equivalent sides from area + perimeter
        w = 2 * mm2 / max(tot, 1e-9)
        hp = tot / 2; disc = max(hp * hp - 4 * mm2, 0.0)
        Lr, Wr = (hp + math.sqrt(disc)) / 2, max((hp - math.sqrt(disc)) / 2, 1e-6)
        if Lr / Wr >= a.strand_aspect and w <= a.strand_wmax:
            # printable like any island (area): a 0.22 mm x 5 mm line was a real fix on the bride (cv1 -> f9j);
            # along the layers a line prints from ~one 0.16 mm layer, so the 0.3 mm strand width bar is not used here
            pr = mm2 >= a.print_mm2
            out.append(mk("strand", f"{P.lname(clab[k])} strand in {P.lname(m)}", c[i], mm2, pr,
                          math.sqrt(mm2) * (1.5 if pr else 0.5) + w, n[i], faces[grp == i], width=w, length=Lr,
                          label=int(clab[k]), around=m, share=round(sh, 2), radius=float(r[i])))
            continue
        pr = mm2 >= a.print_mm2
        sev = math.sqrt(mm2) * (1.5 if pr else 0.5)
        out.append(mk("island", f"{P.lname(clab[k])} island in {P.lname(m)}", c[i], mm2, pr, sev, n[i],
                      faces[grp == i], label=int(clab[k]), around=m, share=round(sh, 2), radius=float(r[i])))
    return out


def check_strands(P, a, ci):
    from qa_az import mesh_checks as MC
    nc, comp, carea, clab = ci
    P._comp = (nc, comp, carea, clab)
    cfg = dict(thin_r=a.strand_r, strand_mm2=a.list_min, strand_len=0.4, neck_piece_mm2=0.25, neck_fail=False,
               island_mm2=a.island_max)
    _, _, fs = MC.check_thin(P, cfg, ())
    out = []
    for f in fs:
        if not f.kind.startswith("strand"):
            continue
        w = float(f.value); mm2 = float(f.extra.get("mm2", 0)); ln = float(f.extra.get("length", 0))
        pr = (w >= a.strand_w) and (mm2 >= a.print_mm2 * 0.5) and ln >= 0.8
        out.append(mk("strand", f.kind, f.at, mm2, pr, math.sqrt(mm2) * (1.5 if pr else 0.5) + w,
                      f.normal or [0, 0, 1], None, width=w, length=ln, label=int(f.extra.get("label", -1)),
                      radius=ln / 2))
    return out


def check_band(P, a, ci):
    """BROKEN BANDS: a thin colour band (stripe, crescent, border) cut by a short gap of another colour, or pinched to
    a notch.  Gap = two pieces of the same colour whose tips face each other across <= --band-gap mm, both pieces
    band-like (median width <= --band-wmax, long) and both pointing along the gap (the band would continue).  Notch =
    qa_az check_thin necks: a band narrowing to under a third of its own width."""
    from qa_az import mesh_checks as MC
    nc, comp, carea, clab = ci
    E = P.edges(); fa, fb = E["fa"], E["fb"]
    bd = P.L[fa] != P.L[fb]
    bfaces = np.unique(np.r_[fa[bd], fb[bd]])
    # band width per piece from the distance to its own boundary (check_thin computed it)
    if not hasattr(P, "_bdist"):
        P._comp = (nc, comp, carea, clab)
        MC.check_thin(P, dict(thin_r=a.strand_r, strand_mm2=a.list_min, strand_len=0.4, neck_piece_mm2=0.25,
                              island_mm2=a.island_max), ())
    bdist = np.where(np.isfinite(P._bdist), P._bdist, 0.0)
    sel = np.flatnonzero(carea >= a.band_min)
    width = np.zeros(nc); length = np.zeros(nc)
    fsel = np.isin(comp, sel)
    # width = 2 x p90 of the boundary distance in the piece (vectorised by sorting)
    ff = np.flatnonzero(fsel); o = np.argsort(comp[ff], kind="stable"); ff = ff[o]
    cs = comp[ff]; st = np.flatnonzero(np.r_[True, cs[1:] != cs[:-1]]); en = np.r_[st[1:], len(cs)]
    for s0, e0 in zip(st, en):
        k = cs[s0]; d = bdist[ff[s0:e0]]
        width[k] = 2 * float(np.percentile(d, 90)); length[k] = carea[k] / max(width[k], 1e-6)
    band = (carea >= a.band_min) & (width > 0) & (width <= a.band_wmax) & (length >= 3 * width)
    out = []
    for X in np.unique(P.L):
        bf = bfaces[(P.L[bfaces] == X) & band[comp[bfaces]]]
        if len(bf) < 2:
            continue
        t = cKDTree(P.cent[bf])
        pairs = t.query_pairs(a.band_gap, output_type="ndarray")
        if not len(pairs):
            continue
        ca_, cb_ = comp[bf[pairs[:, 0]]], comp[bf[pairs[:, 1]]]
        m = ca_ != cb_
        pairs = pairs[m]; ca_, cb_ = ca_[m], cb_[m]
        if not len(pairs):
            continue
        dd = np.linalg.norm(P.cent[bf[pairs[:, 0]]] - P.cent[bf[pairs[:, 1]]], axis=1)
        key = np.minimum(ca_, cb_) * (nc + 1) + np.maximum(ca_, cb_)
        for kk in np.unique(key):
            mm = np.flatnonzero(key == kk); j = mm[dd[mm].argmin()]
            pi, pj = P.cent[bf[pairs[j, 0]]], P.cent[bf[pairs[j, 1]]]
            g = pj - pi; gap = float(np.linalg.norm(g))
            if gap < 1e-6:
                continue
            g /= gap
            # the band would continue across the gap: the gap runs along at least one piece (a stripe meeting a
            # crescent is a T: along the stripe, across the crescent)
            al = []
            for pt, k in ((pi, comp[bf[pairs[j, 0]]]), (pj, comp[bf[pairs[j, 1]]])):
                idx = np.array(P.tree().query_ball_point(pt, 1.5 * max(width[k], 0.6)))
                idx = idx[comp[idx] == k]
                if len(idx) < 5:
                    al.append(0.0); continue
                X_ = P.cent[idx] - P.cent[idx].mean(0)
                ax = np.linalg.svd(X_, full_matrices=False)[2][0]
                al.append(abs(float(ax @ g)))
            if max(al) < a.band_align:
                continue
            mid = (pi + pj) / 2
            idx = np.array(P.tree().query_ball_point(mid, max(gap / 2, 0.1)))
            Y = int(np.bincount(P.L[idx][P.L[idx] != X]).argmax()) if len(idx) and (P.L[idx] != X).any() else -1
            if Y < 0:
                continue
            wmin = float(min(width[comp[bf[pairs[j, 0]]]], width[comp[bf[pairs[j, 1]]]]))
            pr = gap >= a.band_gap_print and wmin >= 0.4
            mm2 = gap * wmin
            out.append(mk("band", f"{P.lname(X)} band broken by {P.lname(Y)}", mid, mm2, pr, (2.0 if pr else 0.5) + gap,
                          P.normal_at(mid), None, gap_mm=gap, band_w=wmin, label=int(X), filler=Y, radius=max(gap, 0.5)))
    # notches inside one band
    cfg = dict(thin_r=a.band_notch_r, strand_mm2=a.list_min, strand_len=0.4, neck_piece_mm2=0.25, neck_fail=True,
               island_mm2=a.island_max)
    saved = getattr(P, "_bdist", None)
    _, _, fs = MC.check_thin(P, cfg, ())
    P._bdist = saved
    for f in fs:
        if not f.kind.startswith("neck"):
            continue
        idx = P.tree().query_ball_point(f.at, 0.3)
        k = int(np.bincount(comp[idx]).argmax()) if idx else -1
        if k < 0 or not band[k] or float(f.value) > width[k] / 3:
            continue
        pr = width[k] >= 0.6
        out.append(mk("band", f"{f.kind} (band {width[k]:.2f} mm pinched to {float(f.value):.2f})", f.at,
                      float(f.value) * width[k], pr, (1.5 if pr else 0.5), f.normal or [0, 0, 1], None,
                      band_w=float(width[k]), neck_w=float(f.value), label=int(clab[k]), radius=0.6))
    return out


def check_halo(P, a, ci, sn, crease_near):
    nc, comp, carea, clab = ci
    hostc = carea >= a.halo_host
    host = hostc[comp]
    E = P.edges(); fa, fb = E["fa"], E["fb"]
    bd = P.L[fa] != P.L[fb]
    # A faces within halo_d * rounds of a paint boundary (surface distance, any label)
    seed = np.zeros(len(P.F), bool); seed[fa[bd]] = True; seed[fb[bd]] = True
    reach = a.halo_d * a.halo_rounds
    near = surface_dist_from(P, seed, reach + 0.1) <= reach
    cand = np.zeros(len(P.F), bool)
    bestB = -np.ones(len(P.F), np.int64)
    ct = math.cos(math.radians(a.halo_ang))
    labels = np.unique(P.L)
    hostm = {B: host & (P.L == B) for B in labels}
    # grown in rounds from the host side (halo_normal.py): each round's rim joins the host, so a wide rim is followed
    # along the smooth host surface until the sculpt turns away (the raised feature's own wall)
    for rd in range(a.halo_rounds):
        added = 0
        for B in labels:
            hb = np.flatnonzero(hostm[B])
            q = np.flatnonzero(near & (P.L != B) & ~cand)
            if not len(hb) or not len(q):
                continue
            t = cKDTree(P.cent[hb])
            d, j = t.query(P.cent[q], distance_upper_bound=a.halo_d, workers=-1)
            ok = np.isfinite(d)
            q, h = q[ok], hb[j[ok]]
            co = (sn[q] * sn[h]).sum(1)
            off = np.abs(((P.cent[q] - P.cent[h]) * sn[h]).sum(1))
            m = (co >= ct) & (off <= a.halo_h)
            cand[q[m]] = True; bestB[q[m]] = B; hostm[B][q[m]] = True; added += int(m.sum())
        if not added:
            break
    # never call a whole big region a halo of another big region: only A pieces that are not hosts themselves...
    # ...unless the candidate part is a thin rim of a big piece (a bangle rim is part of a big gold piece): keep both,
    # judge by the share of the A piece that lies flat on B.
    same = (P.L[fa] == P.L[fb]) & cand[fa] & cand[fb]
    ng, g = components(len(P.F), fa[same], fb[same])
    faces = np.flatnonzero(cand)
    u, grp = np.unique(g[faces], return_inverse=True)
    ar, c, n, r = group_stats(P, faces, grp, len(u))
    # boundary length of each candidate piece against its B
    gl = np.zeros(len(u))
    idx = -np.ones(len(P.F), np.int64); idx[faces] = grp
    el = edge_len(P, fa, fb)
    for x, y in ((fa, fb), (fb, fa)):
        m = cand[x] & (P.L[y] == bestB[x]) & (P.L[x] != P.L[y])
        np.add.at(gl, idx[x[m]], el[m])
    # inner boundary (piece -> the rest of its own colour) must run along a CLAY crease: a halo is paint between the
    # paint edge and the sculpt edge of the raised feature.  A flat designed border has no crease there.
    inner = np.zeros(len(u)); inner_cr = np.zeros(len(u))
    for x, y in ((fa, fb), (fb, fa)):
        m = cand[x] & ~cand[y] & (P.L[x] == P.L[y])
        np.add.at(inner, idx[x[m]], el[m])
        np.add.at(inner_cr, idx[x[m]], el[m] * (crease_near[x[m]] | crease_near[y[m]]))
    out = []
    for i in range(len(u)):
        mm2 = float(ar[i])
        if mm2 < a.list_min or gl[i] <= 0:
            continue
        ff = faces[grp == i]
        k = comp[ff[0]]
        share = mm2 / max(carea[k], 1e-9)
        if share > a.halo_flat_share:
            continue                                       # the whole piece is flat on B: a flat design / region
        on_cr = inner_cr[i] / max(inner[i], 1e-9)
        if inner[i] > 0 and on_cr < a.halo_crease_share:
            continue                                       # inner edge not on the sculpt: flat border, not a halo
        w = mm2 / gl[i]
        if w < 0.03:
            continue
        pr = (mm2 >= a.print_mm2) and (w >= a.halo_w)
        A_ = int(P.L[ff[0]]); B_ = int(np.bincount(bestB[ff][bestB[ff] >= 0]).argmax())
        sev = math.sqrt(mm2) * (1.5 if pr else 0.5) + 2 * w
        out.append(mk("halo", f"{P.lname(A_)} rim on {P.lname(B_)}", c[i], mm2, pr, sev, n[i], ff, label=A_,
                      host=B_, width=w, length=float(gl[i]), share_of_piece=round(share, 2), inner_on_crease=round(float(on_cr), 2),
                      radius=float(r[i])))
    return out


def icp(src, dst, T0, iters=20, n=40000, trim=1.0):
    """rigid trimmed ICP (point-to-point, Kabsch) of model points onto the texture mesh, from T0.  Parts move after
    the texture was sampled (sole plane cut -> z shift, a person turned, a glue carve); the texture must follow."""
    rng = np.random.default_rng(0)
    S = src[rng.choice(len(src), min(n, len(src)), replace=False)]
    tr = cKDTree(dst)
    T = T0.copy()
    hist = []
    for it in range(iters):
        Q = S @ T[:3, :3].T + T[:3, 3]
        d, j = tr.query(Q, workers=-1)
        lim = max(trim, float(np.percentile(d, 60))) if it < 3 else trim
        m = d < lim
        if m.sum() < 100:
            break
        A, B = Q[m], dst[j[m]]
        ca, cb = A.mean(0), B.mean(0)
        U, _, Vt_ = np.linalg.svd((A - ca).T @ (B - cb))
        Dg = np.diag([1, 1, np.sign(np.linalg.det(Vt_.T @ U.T))])
        R = Vt_.T @ Dg @ U.T
        step = np.eye(4); step[:3, :3] = R; step[:3, 3] = cb - R @ ca
        T = step @ T
        hist.append(float(np.median(d)))
    Q = S @ T[:3, :3].T + T[:3, 3]
    d, _ = tr.query(Q, workers=-1)
    return T, dict(median_before=round(hist[0], 4) if hist else None, median_after=round(float(np.median(d)), 4),
                   p90_after=round(float(np.percentile(d, 90)), 3), translation=np.round(T[:3, 3], 3).tolist())


def tex_per_face(P, a):
    """texture colour per model face from an intake mesh.npz (v, f, rgb per vertex or per face), in model mm."""
    z = np.load(a.tex)
    k = {x.lower(): x for x in z.files}
    Vt = z[k["v"]].astype(np.float64); Ft = z[k["f"]].astype(np.int64)
    rgb = z[k["rgb"]].astype(np.float64)
    T = np.eye(4)
    if a.tex_xform:
        T = np.asarray(json.loads(Path(a.tex_xform).read_text())["matrix"], float)
    if a.tex_icp:
        T, res = icp(P.cent, Vt, T, iters=a.tex_icp)
        a._icp = res
    Q = P.cent @ T[:3, :3].T + T[:3, 3]
    if len(rgb) == len(Vt):
        tv = cKDTree(Vt)
        # face colour = mean of the 4 nearest texture vertices (texture meshes are ~0.07 mm at 200 mm)
        d, j = tv.query(Q, k=4, workers=-1)
        col = rgb[j].mean(1); dist = d[:, 0]
    else:
        ct = Vt[Ft].mean(1)
        d, j = cKDTree(ct).query(Q, workers=-1)
        col = rgb[j]; dist = d
    import colorspace
    lab = colorspace.srgb_to_lab(np.clip(col, 0, 255).astype(np.uint8)).astype(np.float64)
    ok = dist <= a.tex_dist
    return lab, ok, dist


def check_texture(P, a, ci, crease, lab, ok):
    """label vs texture snapped to self-calibrated per-label prototypes, or vs given intended labels (--tex-labels:
    an earlier approved labelling, a designed layer, a benchmark's tex_l)."""
    K = int(P.L.max()) + 1
    tl = getattr(a, "_tex_l", None)
    if tl is not None:
        P._ref = tl; P._ref_ok = ok
        return _texture_pieces(P, a, ok & (tl != P.L) & ~crease, tl, np.full(len(P.F), 99.0))
    feat = lab.copy(); feat[:, 0] *= a.luma
    rng = np.random.default_rng(0)
    protos, plab = [], []
    # prototypes from faces carrying each label away from (paint) boundaries; >= 3 mm2 pieces only
    nc, comp, carea, clab = ci
    big = carea[comp] >= 3.0
    for k in range(K):
        m = np.flatnonzero(ok & big & (P.L == k))
        if len(m) < 50:
            continue
        X = feat[m[rng.choice(len(m), min(len(m), 20000), replace=False)]]
        cen = X[rng.choice(len(X), min(a.protos, len(X)), replace=False)]
        for _ in range(12):                                         # k-means
            dd = ((X[:, None] - cen[None]) ** 2).sum(2); j = dd.argmin(1)
            cen = np.array([X[j == q].mean(0) if (j == q).sum() > 20 else cen[q] for q in range(len(cen))])
        cnt = np.bincount(j, minlength=len(cen))
        for q in range(len(cen)):
            if cnt[q] >= 0.08 * len(X):                              # drop minority clusters (the paint errors)
                protos.append(cen[q]); plab.append(k)
    protos = np.array(protos); plab = np.array(plab)
    D = np.sqrt(((feat[:, None] - protos[None]) ** 2).sum(2))
    best = plab[D.argmin(1)]
    dbest = D.min(1)
    down = np.full(len(P.F), np.inf)
    for k in np.unique(plab):
        mk_ = P.L == k
        down[mk_] = D[mk_][:, plab == k].min(1)
    margin = down - dbest
    # reference for designed-piece checks: the texture's label where it is sure (2nd-nearest label >= margin away)
    ul = np.unique(plab)
    Dl = np.stack([D[:, plab == k].min(1) for k in ul], 1)
    Ds = np.sort(Dl, 1)
    P._ref = best; P._ref_ok = ok & ~crease & ((Ds[:, 1] - Ds[:, 0]) >= a.tex_margin if len(ul) > 1 else ok)
    dis = ok & (best != P.L) & (margin >= a.tex_margin) & ~crease
    if "protect" in P.extra:
        dis &= ~P.extra["protect"].astype(bool)
    E = P.edges(); fa, fb = E["fa"], E["fb"]
    # MIXED TEXELS: the texture blurs two neighbouring paints into a third colour (red + green -> brown ~ skin).  A
    # face is excused only when its texture lies INSIDE the blend of its own colour and a colour painted within
    # --blend-r mm (0.1 < t < 0.9) AND snaps to a THIRD colour.  Not a paint-edge band: a streak of X inside Y with
    # pure-Y texture is never excused (the texture is not a blend, and it snaps to the neighbour Y itself).
    bdm = P.L[fa] != P.L[fb]
    bf = np.r_[fa[bdm], fb[bdm]]; bo = np.r_[P.L[fb[bdm]], P.L[fa[bdm]]]
    q = np.flatnonzero(dis)
    excused = 0
    if len(q) and len(bf):
        bt = cKDTree(P.cent[bf])
        dd, jj = bt.query(P.cent[q], k=12, distance_upper_bound=a.blend_r, workers=-1)
        proto_of = {k: protos[plab == k] for k in np.unique(plab)}
        exc = np.zeros(len(q), bool)
        for col in range(jj.shape[1]):
            okc = np.isfinite(dd[:, col])
            if not okc.any():
                continue
            Z = np.full(len(q), -1); Z[okc] = bo[jj[okc, col]]
            for x in np.unique(P.L[q]):
                for z in np.unique(Z[Z >= 0]):
                    if x == z or x not in proto_of or z not in proto_of:
                        continue
                    sel = (P.L[q] == x) & (Z == z) & (best[q] != z) & ~exc
                    if not sel.any():
                        continue
                    fq = feat[q[sel]]
                    bestd = np.full(len(fq), np.inf); bt_ = np.zeros(len(fq))
                    for p1 in proto_of[x]:
                        for p2 in proto_of[z]:
                            dv = p2 - p1; tt = np.clip(((fq - p1) @ dv) / max(dv @ dv, 1e-9), 0, 1)
                            dist = np.linalg.norm(fq - (p1 + tt[:, None] * dv), axis=1)
                            better = dist < bestd; bestd[better] = dist[better]; bt_[better] = tt[better]
                    ex = (bt_ > 0.1) & (bt_ < 0.9) & (bestd < dbest[q[sel]])
                    idx_ = np.flatnonzero(sel); exc[idx_[ex]] = True
        dis[q[exc]] = False; excused = int(exc.sum())
    out, info = _texture_pieces(P, a, dis, best, margin)
    info.update(prototypes={P.lname(k): int((plab == k).sum()) for k in np.unique(plab)},
                crease_band_faces=int(crease.sum()), blend_excused_faces=excused)
    return out, info


def tl_mode(a):
    return getattr(a, "_tex_l", None)


def _texture_pieces(P, a, dis, best, margin):
    """wrong-colour faces -> pieces: OFFSET (a band along a paint edge with the texture's colour), RIM (a thin band
    that continues its own colour past the intended edge = a halo measured against the intended labels) or PATCH."""
    if "protect" in P.extra:
        dis = dis & ~P.extra["protect"].astype(bool)
    E = P.edges(); fa, fb = E["fa"], E["fb"]
    edge_tree = None
    if tl_mode(a) is not None:
        ie = E["e"][best[fa] != best[fb]]
        if len(ie):
            tt = np.linspace(0, 1, 6)[None, :, None]
            edge_tree = cKDTree((P.V[ie[:, 0]][:, None] * (1 - tt) + P.V[ie[:, 1]][:, None] * tt).reshape(-1, 3))
    same = dis[fa] & dis[fb] & (best[fa] == best[fb]) & (P.L[fa] == P.L[fb])
    ng, g = components(len(P.F), fa[same], fb[same])
    faces = np.flatnonzero(dis)
    u, grp = np.unique(g[faces], return_inverse=True)
    ar, c, n, r = group_stats(P, faces, grp, len(u))
    keep = np.flatnonzero(ar >= a.list_min)
    out = []
    for i in keep:
        ff = faces[grp == i]
        mm2 = float(ar[i])
        # width ~ area / half the perimeter of the piece
        per = np.zeros(1)
        inn = np.zeros(len(P.F), bool); inn[ff] = True
        m = inn[fa] ^ inn[fb]
        elx = np.linalg.norm(P.V[E["e"][m, 0]] - P.V[E["e"][m, 1]], axis=1)
        el = elx.sum()
        w = 2 * mm2 / max(el, 1e-9)
        L_ = int(P.L[ff[0]]); T_ = int(best[ff[0]])
        # OFFSET = a band along a paint edge with the texture's colour (the paint edge sits beside the texture edge:
        # blur / registration within ~0.6 mm is normal); PATCH / STREAK = wrong colour inside its own colour
        oth = np.where(inn[fa[m]], fb[m], fa[m])
        adj = float(elx[P.L[oth] == T_].sum() / max(el, 1e-9))
        own = float(elx[(P.L[oth] == L_) & ~dis[oth]].sum() / max(el, 1e-9))   # border with its own colour, kept
        sub = base = "offset" if adj >= a.tex_offset_share else "patch"
        h = None
        if own >= a.rim_own and w <= a.rim_w and mm2 >= 4 * w * w:
            sub = "rim"
            if edge_tree is not None:        # intended edge known: a COMB (teeth) is much taller than its mean width
                vv = np.unique(P.F[ff])
                h = float(edge_tree.query(P.V[vv], workers=-1)[0].max())
                if h >= a.teeth_ratio * w:
                    sub = "teeth"
        # a texture edge drifts ~0.6 mm (blur, registration): offsets need --tex-offset-w; given labels are exact
        pr = mm2 >= a.print_mm2 and w >= (a.tex_offset_w if base == "offset" and tl_mode(a) is None else a.tex_w)
        if tl_mode(a) is not None and sub == "rim":
            pr = mm2 >= a.print_mm2 and w >= a.halo_w           # a rim IS a halo: same width bar as check_halo
        if sub == "teeth":
            pr = h > a.tooth                                     # same tooth bar as check_jagged
        sev = math.sqrt(mm2) * (1.5 if pr else 0.5) * (1 + min(float(np.median(margin[ff])), 40) / 40)
        out.append(mk("texture", f"{P.lname(L_)} where texture is {P.lname(T_)} ({sub})", c[i], mm2, pr, sev, n[i], ff,
                      label=L_, texture=T_, width=w, margin=float(np.median(margin[ff])), radius=float(r[i]),
                      subtype=sub, beside_texture_colour=round(adj, 2), tooth_mm=h))
    return out, dict(disagree_mm2=round(float(P.area[dis].sum()), 2))


def check_jagged(P, a):
    import edge_sawtooth as ES
    from pipeline import boundary as B
    ids = np.arange(len(P.F))
    topo = B.Topo(P.V, P.F, ids)
    out, pairs = [], {}
    labs = np.unique(P.L)
    for i, la in enumerate(labs):
        for lb in labs[i + 1:]:
            eid = B.pair_edges(topo, P.L, la, lb)
            if not len(eid):
                continue
            tot = 0.0; turn = 0.0; spots = []
            for ch in B._chains(topo.ev[eid], topo.V):
                Pc = topo.V[ch]; closed = len(ch) > 3 and ch[0] == ch[-1]
                Q, ln = ES.resample(Pc, closed)
                if ln < 0.3:
                    continue
                tot += ln
                R = Q[::5]
                if len(R) > 2:
                    dd = np.diff(R, axis=0); dd /= np.maximum(np.linalg.norm(dd, axis=1), 1e-12)[:, None]
                    turn += float(np.arccos(np.clip((dd[1:] * dd[:-1]).sum(1), -1, 1)).sum())
                G = gaussian_filter1d(Q, 0.15 / ES.STEP, axis=0, mode="wrap" if closed else "nearest")
                dev = np.linalg.norm(Q - G, axis=1)
                if not closed:
                    dev[:3] = 0; dev[-3:] = 0
                bad = np.flatnonzero(dev > a.tooth_list)
                if not len(bad):
                    continue
                # one finding per RUN of teeth (gaps < --tooth-gap mm along the edge); its faces are the faces
                # between the drawn edge and its smoothed course (what a smooth edge would repaint)
                cut = np.flatnonzero(np.diff(bad) * ES.STEP > a.tooth_gap)
                for run in np.split(bad, cut + 1):
                    j = run[np.argmax(dev[run])]
                    tt = np.linspace(0.0, 1.0, 6)[None, :, None]
                    S = (Q[run][:, None] * (1 - tt) + G[run][:, None] * tt).reshape(-1, 3)
                    dd_, jj_ = P.tree().query(S, distance_upper_bound=0.15, workers=-1)
                    ff = np.unique(jj_[np.isfinite(dd_)])
                    spots.append((Q[j], float(dev[j]), ff, len(run) * ES.STEP))
            pairs[f"{P.lname(la)}|{P.lname(lb)}"] = dict(edge_mm=round(tot, 1), wiggle_rad_mm=round(turn / max(tot, 1e-9), 3),
                                                        teeth_printable=sum(s[1] > a.tooth for s in spots),
                                                        teeth_listed=len(spots))
            for q, dv, ff, runl in spots:
                pr = dv > a.tooth
                mm2 = float(P.area[ff].sum()) if len(ff) else dv * dv
                out.append(mk("jagged", f"tooth on {P.lname(la)}|{P.lname(lb)}", q, mm2, pr,
                              (dv / a.tooth) * (1.5 if pr else 0.5), P.normal_at(q), ff if len(ff) else None,
                              tooth_mm=dv, run_mm=round(runl, 2), radius=max(0.3, runl / 2)))
    return out, pairs


def check_art(P, a, E):
    """front view (looking along +y) vs the art snapped to the palette; coarse cells of --art-cell mm."""
    from PIL import Image
    from qa_az import render as RD
    import colorspace
    d = RD.view_dir(0, 0)
    lo, hi = P.V.min(0), P.V.max(0)
    ctr = (lo + hi) / 2
    hw, hh = (hi[0] - lo[0]) / 2 + 1, (hi[2] - lo[2]) / 2 + 1
    ppm = a.art_ppm
    ids, fr = RD.ortho(E, P, d, ctr, hw, hh, ppm)
    fg = ids >= 0
    lab_img = np.where(fg, P.L[np.clip(ids, 0, None)], -1)
    art = np.asarray(Image.open(a.art).convert("RGB")).astype(np.float64)
    # art silhouette: pixels far from the corner background colour
    bg = np.median(np.r_[art[:8, :8].reshape(-1, 3), art[:8, -8:].reshape(-1, 3)], 0)
    am = np.linalg.norm(art - bg, axis=2) > 30
    ys, xs = np.nonzero(am); ys2, xs2 = np.nonzero(fg)
    # bbox registration art -> render
    sx = (xs2.max() - xs2.min()) / max(xs.max() - xs.min(), 1); sy = (ys2.max() - ys2.min()) / max(ys.max() - ys.min(), 1)
    s = (sx + sy) / 2
    H, W = ids.shape
    yy, xx = np.mgrid[0:H, 0:W]
    ax = ((xx - xs2.min()) / s + xs.min()).astype(int); ay = ((yy - ys2.min()) / s + ys.min()).astype(int)
    inb = (ax >= 0) & (ax < art.shape[1]) & (ay >= 0) & (ay < art.shape[0])
    arr = np.zeros((H, W, 3)); arr[inb] = art[ay[inb], ax[inb]]
    alab = colorspace.srgb_to_lab(arr.clip(0, 255).astype(np.uint8).reshape(-1, 3)).reshape(H, W, 3).astype(float)
    # palette prototypes from the model's own front pixels: mean art Lab per label where the render shows it
    K = int(P.L.max()) + 1
    pro = np.full((K, 3), np.nan)
    for k in range(K):
        m = fg & inb & (lab_img == k)
        if m.sum() > 50:
            pro[k] = np.median(alab[m], 0)
    okp = ~np.isnan(pro[:, 0])
    Dd = np.sqrt(((alab[..., None, :] - np.where(okp[:, None], pro, 1e9)[None, None]) ** 2).sum(-1))
    snap = Dd.argmin(-1)
    cell = max(1, int(round(a.art_cell * ppm)))
    bad = fg & inb & am[np.clip(ay, 0, art.shape[0] - 1), np.clip(ax, 0, art.shape[1] - 1)] & (snap != lab_img)
    from scipy import ndimage as ndi
    frac = ndi.uniform_filter(bad.astype(float), cell)
    badc = frac > 0.6
    lab_, n = ndi.label(badc)
    out = []
    for i in range(1, n + 1):
        m = lab_ == i
        mm2 = m.sum() / ppm ** 2
        if mm2 < a.art_min:
            continue
        y0, x0 = np.argwhere(m).mean(0).astype(int)
        f = ids[y0, x0]
        if f < 0:
            continue
        L_ = int(np.bincount(lab_img[m][lab_img[m] >= 0]).argmax()); T_ = int(np.bincount(snap[m]).argmax())
        out.append(mk("art", f"{P.lname(L_)} where the art is {P.lname(T_)}", P.cent[f], mm2, True,
                      math.sqrt(mm2), P.normal[f], None, label=L_, art=T_, radius=math.sqrt(mm2 / math.pi)))
    return out


def openness(P, E, findings, a):
    """share of the outward hemisphere that sees each finding (rays from a few of its faces).  A printable finding no
    ray reaches (inside a fold, between the feet, under the hem) is HIDDEN: listed, not failing (print-resolution bar:
    what nobody can see does not count)."""
    rng = np.random.default_rng(1)
    dirs = rng.normal(size=(96, 3)); dirs /= np.linalg.norm(dirs, axis=1, keepdims=True)
    front = np.asarray([float(x) for x in a.front.split(",")]); front /= np.linalg.norm(front)
    for f in findings:
        ff = f["_faces"]
        if ff is not None and len(ff):
            pick = ff[rng.choice(len(ff), min(6, len(ff)), replace=False)]
            pts = P.cent[pick]; nr = P.normal[pick]
        else:
            pts = np.asarray([f["at"]], float); nr = np.asarray([f["normal"]], float)
        org, dd = [], []
        for p_, n_ in zip(pts, nr):
            dv = dirs[(dirs @ n_) > 0.05]
            org.append(np.repeat((p_ + n_ * 0.03)[None], len(dv), 0)); dd.append(dv)
        org = np.concatenate(org); dd = np.concatenate(dd)
        prim, dist = E.cast(org, dd)
        esc = ~np.isfinite(dist)
        op = float(np.mean(esc))
        f["openness"] = round(op, 3)
        # FRONT visibility: escaping rays within 60 deg of the viewer at the front (figures face -y): the hero and
        # the owner's review are front views, so front faults rank first
        fr = (dd @ front) > 0.5
        f["front"] = round(float(esc[fr].mean()) if fr.any() else 0.0, 3)
        if f["printable"] and op < a.hidden_open:
            f["printable"] = False; f["hidden"] = True


def ml_features(P, findings, pal, tex_lab, a):
    """scripts/ml ranker features: detector numbers + clay at the finding + learned colour disagreement (texture)."""
    from ml import colour_model as CM
    from ml import fault_ranker as FR
    from ml import features as FT
    cpath = Path(a.ml_colour) if a.ml_colour else CM.MODEL_DIR / "colour_lgbm.txt"
    Pcol = None
    if tex_lab is not None and cpath.exists():
        style = a.ml_style
        if not style and a.job:
            from pipeline import job as J
            style = J.load(a.job).get("style", "pixar")
        ctx = CM.Ctx(P.V, P.F, None, list(pal.hexes), lab=tex_lab, log=lambda m: None, style=style or "pixar")
        Pcol = CM.predict_ctx(CM.load(cpath)["booster"], ctx)
        G = ctx.G
    else:
        G = FT.face_features(FT.Mesh(P.V, P.F), np.zeros((len(P.F), 3)), log=lambda m: None)
        G[:, [FT.FACE_NAMES.index("L_sd06"), FT.FACE_NAMES.index("C_sd06")]] = np.nan
    return FR.finding_matrix(findings, P.area, G, Pcol, P.L)


# ------------------------------------------------------------------------------------------------ truth / scoring
def truth_regions(P, after, parent_path=None):
    z = np.load(after)
    La = z["l"].astype(np.int64)
    if parent_path:
        par = np.load(parent_path).astype(np.int64)
    elif "parent" in z.files:
        par = z["parent"].astype(np.int64)
    elif len(La) == len(P.F):
        par = np.arange(len(La))
    else:                               # same surface, faces split (conforming cuts): child -> nearest centroid
        Va_ = z["v"].astype(float); Fa_ = z["f"].astype(np.int64)
        d_, par = P.tree().query(Va_[Fa_].mean(1), workers=-1)
        par = np.where(d_ <= 0.2, par, -1)
    ch = np.zeros(len(P.F), bool)
    va = np.flatnonzero(par >= 0)
    # a before-face changed when any of its after-children has another label (weighted by child area)
    Va = z["v"].astype(float); Fa = z["f"].astype(np.int64)
    ar = 0.5 * np.linalg.norm(np.cross(Va[Fa[:, 1]] - Va[Fa[:, 0]], Va[Fa[:, 2]] - Va[Fa[:, 0]]), axis=1)
    diff = np.zeros(len(P.F)); tot = np.zeros(len(P.F))
    np.add.at(tot, par[va], ar[va]); np.add.at(diff, par[va], ar[va] * (La[va] != P.L[par[va]]))
    ch = diff >= 0.3 * np.maximum(tot, 1e-15)
    E = P.edges(); fa, fb = E["fa"], E["fb"]
    m = ch[fa] & ch[fb]
    nc, comp = components(len(P.F), fa[m], fb[m])
    faces = np.flatnonzero(ch)
    u, inv = np.unique(comp[faces], return_inverse=True)
    # merge pieces within 0.3 mm into one region
    pr = cKDTree(P.cent[faces]).query_pairs(0.3, output_type="ndarray")
    nr, rl = components(len(u), inv[pr[:, 0]], inv[pr[:, 1]]) if len(pr) else (len(u), np.arange(len(u)))
    reg = rl[inv]
    ar_, c, n, r = group_stats(P, faces, reg, nr)
    regs = []
    for i in range(nr):
        ff = faces[reg == i]
        regs.append(dict(id=i, at=c[i].round(3).tolist(), mm2=round(float(ar_[i]), 4), radius=round(float(r[i]), 3),
                         faces=ff, frm=int(np.bincount(P.L[ff]).argmax())))
    return regs, ch


def score_truth(P, findings, regs, ch, a):
    fmask_by = []
    tree = P.tree()
    for f in findings:
        if f["_faces"] is not None:
            ff = f["_faces"]
        else:
            ff = np.array(tree.query_ball_point(f["at"], max(0.3, f.get("radius", 0.3))), np.int64)
        fmask_by.append(ff)
    reg_of = -np.ones(len(P.F), np.int64)
    for r in regs:
        reg_of[r["faces"]] = r["id"]
    # grow region membership by 0.5 mm so a finding beside the repaint counts (the owner paints a bit wide)
    hit_regs_pr, hit_regs_any, hit_regs_gate = set(), set(), set()
    on_truth = []
    for f, ff in zip(findings, fmask_by):
        if f["_faces"] is not None and len(ff):
            # the finding overlaps a region: >= 0.05 mm2 or >= 20 % of the finding's own area
            rid = reg_of[ff]; m = rid >= 0
            ov = np.bincount(rid[m], P.area[ff[m]], len(regs)) if m.any() else np.zeros(len(regs))
            tot = P.area[ff].sum()
            rr = set(np.flatnonzero((ov >= 0.05) | (ov >= 0.2 * tot)).tolist())
        else:
            idx = tree.query_ball_point(f["at"], max(0.5, f.get("radius", 0.3)))
            rr = set(reg_of[idx][reg_of[idx] >= 0].tolist()) if idx else set()
        f["truth_regions"] = sorted(rr)
        on_truth.append(bool(rr))
        if rr:
            hit_regs_any |= rr
            if f["printable"]:
                hit_regs_pr |= rr
            if f.get("gate") and not f.get("declared"):
                hit_regs_gate |= rr
    big = [r for r in regs if r["mm2"] >= a.truth_min]
    rows = []
    for r in sorted(regs, key=lambda r: -r["mm2"]):
        rows.append(dict(id=r["id"], at=r["at"], mm2=r["mm2"], from_label=P.lname(r["frm"]),
                         caught_printable=r["id"] in hit_regs_pr, caught_any=r["id"] in hit_regs_any,
                         by=sorted({f["check"] for f in findings if r["id"] in f.get("truth_regions", [])})))
    npr = sum(f["printable"] for f in findings)
    pr_on = sum(f["printable"] and t for f, t in zip(findings, on_truth))
    return dict(regions=len(regs), regions_ge_min=len(big), truth_min_mm2=a.truth_min,
                truth_mm2=round(float(P.area[ch].sum()), 2),
                recall_gate=f"{sum(r['id'] in hit_regs_gate for r in big)}/{len(big)}",
                recall_gate_area=round(sum(r['mm2'] for r in big if r['id'] in hit_regs_gate) / max(sum(r['mm2'] for r in big), 1e-9), 3),
                gate_findings=sum(1 for f in findings if f.get("gate") and not f.get("declared")),
                gate_on_truth=sum(1 for f, t in zip(findings, on_truth) if t and f.get("gate") and not f.get("declared")),
                recall_printable=f"{sum(r['id'] in hit_regs_pr for r in big)}/{len(big)}",
                recall_any=f"{sum(r['id'] in hit_regs_any for r in big)}/{len(big)}",
                recall_printable_area=round(sum(r['mm2'] for r in big if r['id'] in hit_regs_pr) / max(sum(r['mm2'] for r in big), 1e-9), 3),
                printable_findings=npr, printable_on_truth=pr_on,
                precision_printable=round(pr_on / max(npr, 1), 3), rows=rows)


# ------------------------------------------------------------------------------------------------ pictures
def sheets(P, findings, out, a, E):
    from PIL import Image, ImageDraw
    from qa_az import render as RD
    hexes = P.pal.hexes
    tiles = []
    for i, f in enumerate(findings[:a.top]):
        half = float(np.clip(1.6 * max(f.get("radius", 0.5), 0.6), 1.2, 6.0))
        n = np.asarray(f["normal"], float)
        if not np.isfinite(n).all() or np.linalg.norm(n) < 0.5:
            n = np.array([0, -1.0, 0])
        d = -n / np.linalg.norm(n)
        row = []
        for hf, mark in ((half, True), (half * 3.5, False)):
            ppm = 300 / (2 * hf)
            ids, fr = RD.ortho(E, P, d, f["at"], hf, hf, ppm)
            img = RD.shade(P, ids, fr, hexes)
            if mark and f["_faces"] is not None and len(f["_faces"]):
                sel = np.zeros(len(P.F), bool); sel[f["_faces"]] = True
                m = (ids >= 0) & sel[np.clip(ids, 0, None)]
                from scipy import ndimage as ndi
                edge = ndi.binary_dilation(m, iterations=2) & ~m
                img[edge] = (255, 0, 255)
            im = Image.fromarray(img).resize((300, 300))
            dr = ImageDraw.Draw(im)
            if not mark:
                c = 150; rr = max(6, int(150 * half / hf))
                dr.ellipse([c - rr, c - rr, c + rr, c + rr], outline=(255, 0, 255), width=2)
            row.append(im)
        t = Image.new("RGB", (600, 340), (255, 255, 255))
        t.paste(row[0], (0, 40)); t.paste(row[1], (300, 40))
        dr = ImageDraw.Draw(t)
        tag = "GATE" if f.get("gate") else ("review" if f["printable"] else ("hidden" if f.get("hidden") else "sub-res"))
        dr.text((4, 2), f"#{i + 1} {f['check']} {tag} {f['mm2']:.2f} mm2  {f['kind']}"[:95], fill=(0, 0, 0))
        tr = "  TRUTH " + str(f["truth_regions"][:3]) if f.get("truth_regions") else ""
        dr.text((4, 18), f"at {f['at']}  {'DECLARED ' + f['declared'] if f.get('declared') else ''}{tr}"[:95], fill=(90, 0, 90))
        tiles.append(t)
    if tiles:
        cols = 3
        rows = math.ceil(len(tiles) / cols)
        sheet = Image.new("RGB", (600 * cols, 340 * rows), (255, 255, 255))
        for i, t in enumerate(tiles):
            sheet.paste(t, ((i % cols) * 600, (i // cols) * 340))
        sheet.save(out / "sheet.jpg", quality=88)
    # overview: 4 sides with printable findings marked
    lo, hi = P.V.min(0), P.V.max(0); ctr = (lo + hi) / 2
    half = float(max(hi - lo) / 2 + 2)
    ims = []
    for yaw in (0, 90, 180, -90):
        d = RD.view_dir(yaw, 0)
        ppm = 700 / (2 * half)
        ids, fr = RD.ortho(E, P, d, ctr, half, half, ppm)
        img = RD.shade(P, ids, fr, hexes)
        im = Image.fromarray(img); dr = ImageDraw.Draw(im)
        for i, f in enumerate(findings):
            if not f.get("gate") or f.get("declared"):
                continue
            if float(np.dot(np.asarray(f["normal"]), d)) > 0.2:
                continue
            x, y = RD.project(fr, np.asarray(f["at"]))[0]
            rr = 5 + 2 * math.sqrt(f["mm2"])
            dr.ellipse([x - rr, y - rr, x + rr, y + rr], outline=(255, 0, 255), width=2)
            if i < a.top:
                dr.text((x + rr, y - rr), str(i + 1), fill=(160, 0, 160))
        ims.append(im)
    ov = Image.new("RGB", (sum(i.width for i in ims), max(i.height for i in ims)), (255, 255, 255))
    x = 0
    for im in ims:
        ov.paste(im, (x, 0)); x += im.width
    ov.save(out / "overview.jpg", quality=88)


# ------------------------------------------------------------------------------------------------ main
def circle_points(fx):
    return [np.asarray(fx["at"], float)] + [np.asarray(q, float) for q in fx.get("more_at", [])]


def is_rule_circles(cj):
    return isinstance(cj, dict) and any(isinstance(f, dict) and "expect" in f for f in cj.get("fixtures", []))


def rule_circles(full, P, findings, a):
    """owner circles with an `expect` rule (scripts/circles.py / pipeline/fixtures.py: not X, colour X,
    clean_boundary A,B[+allow], max_islands): every rule judged by THE SHARED evaluator on the full model, plus which
    of our findings cover each failing point (a fail no finding covers = the detector misses that class)."""
    from pipeline import fixtures as FX
    from pipeline import model as MD
    d = FX.load(a.circles)
    V, F, L, parent = full
    m = MD.Model(np.asarray(V, np.float32), np.asarray(F, np.int32), np.asarray(L, np.int16),
                 [h.upper() for h in P.pal.hexes], None, parent, str(a.model))
    rows, _ = FX.check([m], d)
    byid = {fx["id"]: fx for fx in d["fixtures"]}
    cnt = dict(PASS=0, FAIL=0, todo=0)
    for r in rows:
        fx = byid[r["id"]]
        if r["kind"] == "todo":
            r["status"] = "todo"; cnt["todo"] += 1; continue
        cnt[r["status"]] = cnt.get(r["status"], 0) + 1
        if r["status"] != "FAIL":
            continue
        rad = float(fx["radius"])
        cov = []
        for f in findings:
            pts = [np.asarray(f["at"], float)]
            if f.get("_faces") is not None and len(f["_faces"]):
                ff = f["_faces"]; pts = P.cent[ff[:: max(1, len(ff) // 200)]]
            if any(np.min(np.linalg.norm(np.atleast_2d(pts) - q, axis=1)) <= rad for q in circle_points(fx)):
                cov.append(f)
        r["covered_by"] = sorted({f["check"] for f in cov})
        r["covered_gate"] = sorted({f["check"] for f in cov if f.get("gate") and not f.get("declared")})
        r["covered_printable"] = sorted({f["check"] for f in cov if f["printable"]})
    fails = [r for r in rows if r["status"] == "FAIL"]
    summ = dict(rules=len(rows) - cnt["todo"], passed=cnt["PASS"], failed=cnt["FAIL"], todo=cnt["todo"],
                absent=cnt.get("ABSENT", 0),
                failed_covered_any=sum(bool(r["covered_by"]) for r in fails),
                failed_covered_printable=sum(bool(r["covered_printable"]) for r in fails),
                failed_covered_gate=sum(bool(r["covered_gate"]) for r in fails),
                fail_reasons={})
    for r in fails:
        k = r["detail"].split(":")[0].split(" (")[0]
        k = ("ragged" if "ragged" in r["detail"] else "colour missing" if "not present" in r["detail"]
             else "other colours" if "other colours" in r["detail"] else "islands" if "island" in r["detail"]
             else "not touching" if "do not touch" in r["detail"] else k)
        summ["fail_reasons"][k] = summ["fail_reasons"].get(k, 0) + 1
    print(f"  RULE circles: {summ['passed']} pass / {summ['failed']} fail of {summ['rules']} rules "
          f"({summ['todo']} todo); fails covered by a finding: any {summ['failed_covered_any']}, printable "
          f"{summ['failed_covered_printable']}, gate {summ['failed_covered_gate']}; reasons {summ['fail_reasons']}",
          flush=True)
    return dict(summary=summ, rows=rows)


BENCH_TYPE = {"island": "island", "strand": "strand", "halo": "halo", "jagged": "sawtooth", "band": "wrong_region"}
BENCH_PRI = {"island": 0, "strand": 1, "texture": 2, "halo": 3, "jagged": 4, "band": 5}


def bench_findings(P, findings, fixture):
    """one finding per fault in the shared benchmark schema: findings that share >= 30 % of their faces with a more
    specific one (island > strand > texture piece > halo > sawtooth run > band) merge into it; declared ones and
    designed pieces (texture agrees) are not faults."""
    owner = -np.ones(len(P.F), np.int64)
    kept = []
    cand = [f for f in findings if f.get("_faces") is not None and len(f["_faces"]) and not f.get("declared")
            and not f.get("ref_agrees")]
    cand.sort(key=lambda f: (BENCH_PRI.get(f["check"], 9), not f["printable"], -f["mm2"]))
    for f in cand:
        ff = np.asarray(f["_faces"], np.int64)
        o = owner[ff]
        if (o >= 0).mean() >= 0.3:
            continue
        t = BENCH_TYPE.get(f["check"])
        if f["check"] == "texture":
            t = {"rim": "halo", "teeth": "sawtooth"}.get(f.get("subtype"), "wrong_region")
        if t is None:
            continue
        ff = ff[o < 0]
        owner[ff] = len(kept)
        kept.append(dict(type=t, fixture=fixture, faces=[int(x) for x in ff], area_mm2=float(P.area[ff].sum()),
                         printable=bool(f["printable"]), check=f["check"], kind=f["kind"]))
    return kept


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("model"); ap.add_argument("out")
    ap.add_argument("--job"); ap.add_argument("--palette")
    ap.add_argument("--tex", help="intake mesh.npz with texture rgb (per vertex or face), same mm frame or --tex-xform")
    ap.add_argument("--tex-xform", help='JSON {"matrix": 4x4} model mm -> texture-mesh mm')
    ap.add_argument("--tex-dist", type=float, default=0.6, help="no texture verdict farther than this from the tex mesh")
    ap.add_argument("--tex-icp", type=int, default=20, help="rigid ICP iterations onto the texture mesh (0 = off)")
    ap.add_argument("--art"); ap.add_argument("--art-ppm", type=float, default=4.0); ap.add_argument("--art-cell", type=float, default=2.0)
    ap.add_argument("--art-min", type=float, default=8.0)
    ap.add_argument("--declared"); ap.add_argument("--checks", default="island,strand,halo,band,texture,jagged,art")
    ap.add_argument("--print-mm2", type=float, default=0.5, help="printable area bar (0.4 mm nozzle)")
    ap.add_argument("--list-min", type=float, default=0.05, help="smaller findings are not listed at all")
    ap.add_argument("--island-max", type=float, default=8.0); ap.add_argument("--island-share", type=float, default=0.6)
    ap.add_argument("--strand-r", type=float, default=0.25); ap.add_argument("--strand-w", type=float, default=0.3)
    ap.add_argument("--halo-d", type=float, default=0.8); ap.add_argument("--halo-ang", type=float, default=20.0)
    ap.add_argument("--halo-h", type=float, default=0.10); ap.add_argument("--halo-host", type=float, default=20.0)
    ap.add_argument("--halo-w", type=float, default=0.35); ap.add_argument("--halo-flat-share", type=float, default=0.6)
    ap.add_argument("--halo-crease-share", type=float, default=0.5, help="share of the rim's inner edge on a clay crease")
    ap.add_argument("--halo-crease-band", type=float, default=0.15)
    ap.add_argument("--halo-rounds", type=int, default=3)
    ap.add_argument("--band-gap", type=float, default=1.0, help="max gap (mm) that breaks a band")
    ap.add_argument("--band-gap-print", type=float, default=0.25); ap.add_argument("--band-wmax", type=float, default=3.2)
    ap.add_argument("--band-min", type=float, default=0.5); ap.add_argument("--band-align", type=float, default=0.5)
    ap.add_argument("--band-notch-r", type=float, default=0.12)
    ap.add_argument("--crease-ang", type=float, default=25.0); ap.add_argument("--crease-band", type=float, default=0.3)
    ap.add_argument("--tex-margin", type=float, default=10.0); ap.add_argument("--tex-w", type=float, default=0.25)
    ap.add_argument("--tex-offset-w", type=float, default=0.6, help="an edge offset vs the texture prints/shows above this")
    ap.add_argument("--tex-offset-share", type=float, default=0.35)
    ap.add_argument("--tex-labels", help="intended labels per face instead of a texture: KEY in the model npz, or FILE.npz:KEY")
    ap.add_argument("--rim-own", type=float, default=0.3, help="texture piece = RIM (halo) when >= this share of its "
                    "border is its own kept colour ...")
    ap.add_argument("--rim-w", type=float, default=0.8, help="... and it is a band no wider than this (mm)")
    ap.add_argument("--tooth-gap", type=float, default=1.0, help="teeth closer than this along an edge = one run")
    ap.add_argument("--teeth-ratio", type=float, default=1.7, help="rim taller than this x its mean width = teeth")
    ap.add_argument("--strand-aspect", type=float, default=3.0, help="enclosed piece this many times longer than wide = strand")
    ap.add_argument("--strand-wmax", type=float, default=0.8)
    ap.add_argument("--ref-agree", type=float, default=0.7, help="island / strand whose faces agree with the texture "
                    "(or --tex-labels) this much is designed: listed, not printable")
    ap.add_argument("--findings-json", help="also write the findings in the shared benchmark schema "
                    "{findings: [{type, fixture, faces, area_mm2, printable}], runtime_s}")
    ap.add_argument("--fixture", help="name written as 'fixture' (default: the model file stem)")
    ap.add_argument("--blend-r", type=float, default=0.6, help="mixed-texel test: paints within this distance")
    ap.add_argument("--luma", type=float, default=0.5); ap.add_argument("--protos", type=int, default=3)
    ap.add_argument("--tooth", type=float, default=0.12); ap.add_argument("--tooth-list", type=float, default=0.06)
    ap.add_argument("--truth-after"); ap.add_argument("--truth-parent"); ap.add_argument("--truth-min", type=float, default=0.25)
    ap.add_argument("--corroborate", type=int, default=2, help="checks that must agree for a printable finding to fail")
    ap.add_argument("--big-mm2", type=float, default=20.0, help="printable findings this big fail without agreement")
    ap.add_argument("--hidden-open", type=float, default=0.08, help="openness below this = hidden, not failing")
    ap.add_argument("--crop-circles", type=float, help="MM: check only faces within circle radius + MM (big meshes)")
    ap.add_argument("--front", default="0,-1,0", help="direction from the model to the front viewer (ranking)")
    ap.add_argument("--circles", help='owner circles JSON [{"name", "at": [x,y,z], "radius"}]: caught or not')
    ap.add_argument("--top", type=int, default=24); ap.add_argument("--no-sheet", action="store_true")
    ap.add_argument("--ml", nargs="?", const="default", help="LEARNED fault ranking (scripts/ml/fault_ranker.py; default "
                    "model scripts/ml/models/fault_lgbm.txt, or a path): findings sorted by P(real fault), gate = P >= the "
                    "model's threshold.  Off by default until it wins on hold-out")
    ap.add_argument("--ml-colour", help="colour model for the ranker's texture-disagreement features (default "
                    "scripts/ml/models/colour_lgbm.txt when it exists; needs a texture)")
    ap.add_argument("--ml-dump", help="FILE.npz: ranker feature rows + truth labels per finding (training data)")
    ap.add_argument("--ml-style", help="pixar | semi_real | statue | anime (default: JOB.yaml style, else pixar)")
    a = ap.parse_args(argv)
    t0 = time.time()
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    V, F, L, extra = load_model(a.model)
    full = (V, F, L, extra.get("parent"))
    cj = json.loads(Path(a.circles).read_text(encoding="utf-8")) if a.circles else None
    rim = None
    if a.crop_circles and cj is not None:
        # big meshes: run the checks only on faces near the circles; findings touching the crop rim are dropped
        fxs = cj.get("fixtures", cj) if isinstance(cj, dict) else cj
        pts = np.array([q for fx in fxs for q in circle_points(fx)]); rads = np.array(
            [float(fx.get("radius", 1.5)) for fx in fxs for _ in circle_points(fx)])
        C0 = np.zeros((len(F), 3), np.float32)
        for k in range(3):
            C0 += V[F[:, k]].astype(np.float32) / 3
        slack = np.full(len(F), -np.inf, np.float32)
        for q, rr in zip(pts.astype(np.float32), rads):           # memory-light: one pass per circle point
            np.maximum(slack, (rr + a.crop_circles) - np.sqrt(((C0 - q) ** 2).sum(1)), out=slack)
        sel = slack >= 0
        rimf = slack[sel] < 0.6
        vi, Fs = np.unique(F[sel], return_inverse=True)
        V, F, L = V[vi], Fs.reshape(-1, 3), L[sel]
        extra = {k: v[sel] for k, v in extra.items()}
        rim = rimf
        print(f"  crop: {int(sel.sum())} of {len(sel)} faces within radius + {a.crop_circles} mm of the circles", flush=True)
        del C0, slack
    pal = palette_from(a, int(L.max()) + 1)
    P = Part(V, F, L, pal, extra, Path(a.model).stem)
    checks = set(a.checks.split(","))
    timing = {}
    ci = comp_info(P)
    findings = []
    info = {}

    def run(name, fn):
        if name not in checks:
            return
        t = time.time()
        r = fn()
        if isinstance(r, tuple):
            r, inf = r
            info[name] = inf
        findings.extend(r)
        timing[name] = round(time.time() - t, 1)
        print(f"  {name:8s} {len(r):5d} findings ({sum(f['printable'] for f in r)} printable)  {timing[name]} s", flush=True)

    print(f"{a.model}: {len(F)} faces, palette {pal.names}", flush=True)
    crease, sn = crease_faces(P, a.crease_ang)
    if a.crease_band > 0:
        near_crease = surface_dist_from(P, crease, a.crease_band + 0.05) <= a.crease_band
    else:
        near_crease = crease
    run("island", lambda: check_islands(P, a, ci))
    run("strand", lambda: check_strands(P, a, ci))
    cr_h = surface_dist_from(P, crease, a.halo_crease_band + 0.05) <= a.halo_crease_band
    run("halo", lambda: check_halo(P, a, ci, sn, cr_h))
    run("band", lambda: check_band(P, a, ci))
    a._tex_l = None
    if a.tex_labels:
        src, key = None, a.tex_labels
        if ":" in a.tex_labels and a.tex_labels.rsplit(":", 1)[0].lower().endswith(".npz"):
            src, key = a.tex_labels.rsplit(":", 1)
        a._tex_l = (np.load(src)[key] if src else P.extra[key]).astype(np.int64)
        if len(a._tex_l) != len(P.F):
            raise SystemExit("--tex-labels: not one label per face")
    own_tex = "frgb" in P.extra and not a.tex
    tex_lab = None
    if a._tex_l is not None and "texture" in checks:
        ok_ = ~P.extra["cap"].astype(bool) if "cap" in P.extra else np.ones(len(P.F), bool)
        run("texture", lambda: check_texture(P, a, ci, np.zeros(len(P.F), bool), None, ok_))   # exact: no crease band
    elif (a.tex or own_tex) and "texture" in checks:
        if own_tex:                     # the model carries its texture per face (auto_colour.py output, fid parts)
            import colorspace
            fr = np.asarray(P.extra["frgb"], np.float64)
            lab = colorspace.srgb_to_lab(np.clip(fr, 0, 255).astype(np.uint8)).astype(np.float64)
            ok = np.ones(len(P.F), bool)
            if "fid" in P.extra:
                ok = np.asarray(P.extra["fid"]) >= 0
            if "cap" in P.extra:
                ok &= ~np.asarray(P.extra["cap"]).astype(bool)
            dist = np.zeros(len(P.F))
        else:
            lab, ok, dist = tex_per_face(P, a)
        tex_lab = lab
        info["tex_coverage"] = round(float(ok.mean()), 3)
        info["tex_dist_median_mm"] = round(float(np.median(dist)), 4)
        info["tex_icp"] = getattr(a, "_icp", None)
        print("  texture registration", info["tex_icp"], "coverage", info["tex_coverage"], flush=True)
        run("texture", lambda: check_texture(P, a, ci, near_crease, lab, ok))
    run("jagged", lambda: check_jagged(P, a))
    # DESIGNED PIECES: an island / strand whose faces the texture (or --tex-labels) also paints that colour is a
    # designed dot or line (button, bindi, pupil), not a leak: listed for review, never failing
    if getattr(P, "_ref", None) is not None:
        nd = 0
        for f in findings:
            if f["check"] not in ("island", "strand") or f["_faces"] is None:
                continue
            ff = np.asarray(f["_faces"]); rk = P._ref_ok[ff]
            if P.area[ff[rk]].sum() < 0.5 * P.area[ff].sum():
                continue
            ag = P.area[ff[rk & (P._ref[ff] == P.L[ff])]].sum() / max(P.area[ff[rk]].sum(), 1e-12)
            f["ref_agree"] = round(float(ag), 2)
            if ag >= a.ref_agree:
                f["ref_agrees"] = True; f["printable"] = False; f["kind"] += " (texture agrees: designed?)"; nd += 1
        info["designed_by_texture"] = nd
    if rim is not None:                  # pieces cut by the crop are not islands / strands / bands
        rf = np.flatnonzero(rim)
        findings[:] = [f for f in findings if f.get("_faces") is None or not np.isin(f["_faces"], rf).any()]
    E = None
    from qa_az.render import EmbreeIds
    E = EmbreeIds(P.V, P.F)
    if a.art and "art" in checks:
        run("art", lambda: check_art(P, a, E))
    if E is None:
        from qa_az.render import EmbreeIds
        E = EmbreeIds(P.V, P.F)
    t = time.time()
    openness(P, E, findings, a)
    timing["visibility"] = round(time.time() - t, 1)
    # corroboration: a printable finding counts for the gate when another check (any level) agrees within 0.8 mm, or
    # when it is big.  Calibration (groom owner paint, bride cv1 -> f9j, bride clean): same recall, ~30 % fewer
    # findings on the clean model.  Uncorroborated printable findings stay in the list as "review".
    if findings:
        Pt = np.array([f["at"] for f in findings]); chk = np.array([f["check"] for f in findings])
        tr_ = cKDTree(Pt)
        for f in findings:
            idx = tr_.query_ball_point(f["at"], max(0.8, 0.7 * f.get("radius", 0.3)))
            f["checks_agree"] = int(len(set(chk[idx])))
            f["gate"] = bool(f["printable"] and (f["checks_agree"] >= a.corroborate or f["mm2"] >= a.big_mm2))
    dec = load_declared(a.declared, a.fixture or Path(a.model).stem)
    for f in findings:
        f["declared"] = declared_for(f, dec) if dec else None
    ml_X = None
    if a.ml or a.ml_dump:
        t = time.time()
        ml_X = ml_features(P, findings, pal, tex_lab, a)
        for i, f in enumerate(findings):
            f["_mlrow"] = i
        timing["ml_features"] = round(time.time() - t, 1)
    if a.ml:
        from ml import fault_ranker as FR
        mdl = FR.load(None if a.ml == "default" else a.ml)
        sc = FR.score(mdl, ml_X); thr = float(mdl.get("threshold", 0.5))
        for f, v in zip(findings, sc):
            f["ml_score"] = round(float(v), 4); f["gate_rule"] = f.get("gate", False)
            f["gate"] = bool(v >= thr and not f.get("hidden"))
        info["ml_ranker"] = dict(model=mdl["path"], threshold=thr)
        findings.sort(key=lambda f: (bool(f["declared"]), -f["ml_score"]))
    else:
        findings.sort(key=lambda f: (not (f.get("gate") and not f["declared"]), not (f["printable"] and not f["declared"]),
                                     -f["severity"] * (0.5 + f.get("openness", 0.5)) * (0.5 + f.get("front", 0.5))))
    truth = None
    if a.truth_after:
        regs, ch = truth_regions(P, a.truth_after, a.truth_parent)
        truth = score_truth(P, findings, regs, ch, a)
        print(f"  truth: {truth['regions_ge_min']} regions >= {a.truth_min} mm2 ({truth['truth_mm2']} mm2 changed): "
              f"recall GATE {truth['recall_gate']} (area {truth['recall_gate_area']}; gate findings {truth['gate_findings']}, "
              f"{truth['gate_on_truth']} on truth), printable {truth['recall_printable']} (area {truth['recall_printable_area']}), any {truth['recall_any']}; "
              f"printable findings {truth['printable_findings']}, on truth {truth['printable_on_truth']}", flush=True)
    if a.ml_dump:
        order = [f["_mlrow"] for f in findings]
        np.savez(a.ml_dump, X=ml_X[order], y=np.array([bool(f.get("truth_regions")) for f in findings]),
                 mm2=np.array([f["mm2"] for f in findings]), gate=np.array([bool(f.get("gate")) for f in findings]),
                 printable=np.array([bool(f["printable"]) for f in findings]),
                 declared=np.array([bool(f.get("declared")) for f in findings]),
                 at=np.array([f["at"] for f in findings], float).reshape(-1, 3),
                 check=np.array([f["check"] for f in findings]),
                 regs=np.array(json.dumps([f.get("truth_regions", []) for f in findings])),
                 truth=np.array(json.dumps([dict(id=r["id"], mm2=r["mm2"], at=r["at"]) for r in truth["rows"]] if truth else [])))
    circles = None
    rules = None
    if cj is not None and is_rule_circles(cj):
        rules = rule_circles(full, P, findings, a)
    elif cj is not None:
        cj = cj.get("circles", cj.get("fixtures", cj)) if isinstance(cj, dict) else cj
        circles = []
        for c in cj:
            at = np.asarray(c["at"], float); r = float(c.get("radius", c.get("r", 1.5)))
            near = [f for f in findings if np.linalg.norm(np.asarray(f["at"]) - at) <= r + 0.5 * f.get("radius", 0.3)
                    or (f["_faces"] is not None and len(f["_faces"]) and
                        np.min(np.linalg.norm(P.cent[f["_faces"][:: max(1, len(f["_faces"]) // 400)]] - at, axis=1)) <= r)]
            G = [f for f in findings if f.get("gate") and not f.get("declared")]
            rk = [i + 1 for i, f in enumerate(G) if any(f is g for g in near)]
            circles.append(dict(name=c.get("name", "?"), at=at.tolist(), radius=r, gate_rank=rk[:3], gate_n=len(G),
                                gate=sorted({f["check"] for f in near if f.get("gate") and not f.get("declared")}),
                                printable=sorted({f["check"] for f in near if f["printable"]}),
                                any=sorted({f["check"] for f in near}),
                                kinds=[f["kind"] for f in sorted(near, key=lambda f: -f["severity"])[:4]]))
            print(f"  circle {circles[-1]['name']}: gate {circles[-1]['gate']} rank {rk[:3]}/{len(G)} printable {circles[-1]['printable']} "
                  f"any {circles[-1]['any']}", flush=True)
    if not a.no_sheet:
        sheets(P, findings, out, a, E)
    bad = [f for f in findings if f.get("gate") and not f["declared"]]
    summ = {}
    for f in findings:
        s = summ.setdefault(f["check"], dict(printable=0, printable_mm2=0.0, sub_res=0, declared=0))
        if f["declared"]:
            s["declared"] += 1
        elif f.get("hidden"):
            s["hidden"] = s.get("hidden", 0) + 1
        elif f["printable"]:
            s["printable"] += 1; s["printable_mm2"] = round(s["printable_mm2"] + f["mm2"], 3)
            s["gate"] = s.get("gate", 0) + int(bool(f.get("gate")))
        else:
            s["sub_res"] += 1
    rep = dict(model=str(a.model), faces=len(F), palette=dict(zip(pal.names, pal.hexes)), summary=summ,
               verdict="FAIL" if bad else "PASS", undeclared_printable=len(bad), info=info, timing_s=timing,
               runtime_s=round(time.time() - t0, 1), truth=truth, circles=circles, rule_circles=rules,
               findings=[{k: v for k, v in f.items() if k not in ("_faces", "_mlrow")} for f in findings])
    (out / "wrong_colour.json").write_text(json.dumps(rep, indent=1, default=float))
    if a.findings_json:
        bf = bench_findings(P, findings, a.fixture or Path(a.model).stem)
        Path(a.findings_json).write_text(json.dumps(dict(findings=bf, runtime_s=round(time.time() - t0, 2),
                                                         detector="figurines scripts/qa/wrong_colour.py"), indent=0))
    print(f"  summary {json.dumps(summ)}")
    print(f"{rep['verdict']}: {len(bad)} undeclared printable findings; {round(time.time() - t0, 1)} s -> {out}")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
