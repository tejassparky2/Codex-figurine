"""Object-level leak check (docs/WORKFLOW_V2.md S6; docs/LIVE_JOB_METHODS.md Problem 2).

A speck counter cannot see a whole region in the wrong (but allowed) colour, a missing rim, a brow fused to a hair
lock or a ragged hand-on-trousers edge.  This check knows which OBJECTS must exist and what each should look like.

objects.json
{
  "job": "<job id>",
  "palette": {"skin": ["#DEA485", "#E6BAA8"], "black": "#141414", ...},
  "objects": [
    {"id": "grandpa.brow_r", "colour": "black",
     "zone": [x0, x1, y0, y1, z0, z1],        # mm box the object lives in (padded; drafted by `init`)
     "seeds": [[x, y, z]],                    # one point ON each piece of the object
     "pieces": 1,                             # = len(seeds) unless stated
     "area_mm2": [3.1, 4.7],                  # allowed range (drafted as +-20 % of a good build)
     "must_touch": ["skin"],                  # colours it shares a boundary with (>= TOUCH_MM)
     "must_not_touch": ["silver"],            # colours it must not border (<= NOTOUCH_MM)
     "smooth": ["skin"],                      # neighbours against which its boundary must be smooth
     "contained": true,                       # the object lies wholly inside its zone (false for a hand-drawn tight zone)
     "extra": 0,                              # other big pieces of this colour expected inside the zone
     "specks_ok": 0,                          # specks of this colour tolerated inside the zone
     "extra_ok": false}                       # true: do not judge other pieces / specks of this colour at all
  ],
  "pairs": [{"a": "grandpa.brow_r", "b": "grandpa.brow_l", "area_ratio": [0.8, 1.25], "height_ratio": [0.8, 1.25]}],
  "boundaries": [                             # a contact that is not one object's whole outline
    {"id": "grandpa.hand|trousers", "zone": [...], "colours": ["skin", "black"], "max_islands": 0}
  ]                                           # objects and boundaries may carry "max_wiggle" / "max_rms" overrides
}

Per object the check reports and judges:
  missing   a seed has no face of the object's colour within SEED_TOL mm
  pieces    the seeds fall in the expected number of connected pieces (a split rim = more, a fused pair = fewer)
  extra     other pieces of that colour inside the zone, at least MIN_PIECE mm2 (a broken-off brow end)
  specks    pieces of that colour inside the zone smaller than MIN_PIECE (reported; fail above SPECK_ALLOW)
  area      the object's area inside the allowed range (a flooded object balloons, a lost one shrinks)
  fused     the object reaches the edge of its zone: it has merged with another piece of its colour (brow + hair lock)
  touch     boundary length to each neighbour colour; must_touch / must_not_touch
  ragged    boundary.raggedness against each "smooth" neighbour
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np

from . import boundary as B
from .model import colour_index

MIN_PIECE = 1.5       # mm2: smaller pieces of a colour are specks
SPECK_FLOOR = 0.01    # mm2: numerical dust is ignored
SPECK_ALLOW = 0       # specks of the object's colour allowed inside its zone
SEED_TOL = 1.0        # mm
TOUCH_MM = 1.0        # a "touch" is at least this much shared boundary
NOTOUCH_MM = 0.3


def load(path, names=None):
    """names: colour names from the command line (model.read_names); they fill what the file's palette lacks."""
    from .model import merge_names
    d = json.loads(Path(path).read_text(encoding="utf-8"))
    for k in ("objects", "pairs", "boundaries"):
        d.setdefault(k, [])
    d["palette"] = merge_names(d.get("palette"), names)
    ids = [o["id"] for o in d["objects"]]
    if len(set(ids)) != len(ids):
        raise ValueError("objects.json: duplicate object ids")
    return d


def save(d, path):
    Path(path).write_text(json.dumps(d, indent=1, ensure_ascii=False), encoding="utf-8")


def faces_in_box(model, box, cache):
    key = tuple(round(float(v), 3) for v in box)
    if key not in cache:
        x0, x1, y0, y1, z0, z1 = key
        v0 = model.V[model.F[:, 0]]
        pre = np.flatnonzero((v0[:, 0] > x0 - 3) & (v0[:, 0] < x1 + 3) & (v0[:, 1] > y0 - 3) & (v0[:, 1] < y1 + 3)
                             & (v0[:, 2] > z0 - 3) & (v0[:, 2] < z1 + 3))
        c = model.V[model.F[pre]].mean(1)
        ids = pre[(c[:, 0] > x0) & (c[:, 0] < x1) & (c[:, 1] > y0) & (c[:, 1] < y1) & (c[:, 2] > z0) & (c[:, 2] < z1)]
        topo = B.Topo(model.V, model.F, ids) if len(ids) else None
        comp = B.components(topo, model.L[ids].astype(np.int64)) if topo is not None else None
        cache[key] = (ids, topo, comp)
    return cache[key]


def _touch(topo, L, member):
    """Boundary length (mm) from the member faces to each neighbouring colour."""
    a, b = member[topo.fa], member[topo.fb]
    e = a ^ b
    other = np.where(a[e], L[topo.fb[e]], L[topo.fa[e]])
    out = {}
    for k in np.unique(other):
        out[int(k)] = float(topo.elen[e][other == k].sum())
    return out


def check_object(model, o, names, cache):
    out = {"id": o["id"], "colour": o["colour"], "status": "PASS", "problems": []}
    ids, topo, comp = faces_in_box(model, o["zone"], cache)
    if topo is None:
        out.update(status="ABSENT", problems=["no surface in the zone in this file"])
        return out
    L = model.L[ids].astype(np.int64)
    k = colour_index(model, names, o["colour"])
    cc, ca, col = comp
    inv = {v: n for n in names for v in [colour_index(model, names, n)] if v is not None}
    prob = out["problems"]
    seeds = np.asarray(o.get("seeds", []), float).reshape(-1, 3)
    hit = []
    for s in seeds:
        d = np.linalg.norm(topo.cen - s[None], axis=1)
        near = np.flatnonzero((d < SEED_TOL) & (L == k)) if k is not None else np.zeros(0, int)
        if not len(near):
            prob.append(f"missing at seed [{s[0]:.1f}, {s[1]:.1f}, {s[2]:.1f}]")
            continue
        hit.append(int(cc[near[d[near].argmin()]]))
    own = sorted(set(hit))
    want = int(o.get("pieces", len(seeds)))
    out["pieces"] = len(own)
    if hit and len(own) != want and len(prob) == 0:
        prob.append(f"{len(own)} piece(s), expected {want}" + (" (fused)" if len(own) < want else " (split)"))
    member = np.isin(cc, own)
    area = float(topo.area[member].sum())
    nb_all = np.bincount(np.r_[topo.fa, topo.fb], minlength=topo.nf)
    if own and o.get("contained", True) and (member & (nb_all < 3)).any():
        prob.append(f"runs out of its zone: fused with another piece of {o['colour']}")
    out["area_mm2"] = round(area, 2)
    if "area_mm2" in o and own:
        lo, hi = o["area_mm2"]
        if not (lo <= area <= hi):
            prob.append(f"area {area:.1f} mm2 outside [{lo:.1f}, {hi:.1f}]")
    if k is not None:
        others = np.flatnonzero((col == k) & ~np.isin(np.arange(len(ca)), own))
        nb = np.bincount(np.r_[topo.fa, topo.fb], minlength=topo.nf)
        cut = np.zeros(len(ca), bool)
        cut[np.unique(cc[nb < 3])] = True                 # pieces clipped by the zone box are not judged as specks
        big = [int(c) for c in others if ca[c] >= MIN_PIECE]
        specks = [int(c) for c in others if SPECK_FLOOR < ca[c] < MIN_PIECE and not cut[c]]
        out["extra_pieces"] = len(big)
        out["specks"] = len(specks)
        out["specks_mm2"] = round(float(ca[specks].sum()), 3) if specks else 0.0
        if len(big) > int(o.get("extra", 0)) and not o.get("extra_ok", False):
            where = topo.cen[np.flatnonzero(cc == big[0])].mean(0)
            prob.append(f"{len(big)} extra piece(s) of {o['colour']} in the zone, {ca[big].sum():.1f} mm2 "
                        f"(first near [{where[0]:.1f}, {where[1]:.1f}, {where[2]:.1f}])")
        if len(specks) > o.get("specks_ok", SPECK_ALLOW) and not o.get("extra_ok", False):
            prob.append(f"{len(specks)} speck(s) of {o['colour']}, {ca[specks].sum():.2f} mm2")
    if own:
        t = _touch(topo, L, member)
        out["touch_mm"] = {inv.get(c, f"#{c}"): round(v, 2) for c, v in t.items()}
        for nm in o.get("must_touch", []):
            if out["touch_mm"].get(nm, 0.0) < TOUCH_MM:
                prob.append(f"does not touch {nm}")
        for nm in o.get("must_not_touch", []):
            if out["touch_mm"].get(nm, 0.0) > NOTOUCH_MM:
                prob.append(f"touches {nm} for {out['touch_mm'][nm]:.1f} mm")
        out["ragged"] = {}
        Lm = np.where(member, -5, L)                       # the object against each smooth neighbour
        for nm in o.get("smooth", []):
            j = colour_index(model, names, nm)
            if j is None:
                continue
            r = B.raggedness(topo, Lm, -5, j, max_wiggle=o.get("max_wiggle"), max_rms=o.get("max_rms"))
            if r["length_mm"] > 0:
                out["ragged"][nm] = r
                if r["ragged"]:
                    prob.append(f"edge to {nm} ragged (wiggle {r['wiggle']:.2f} rad/mm, rms {r['rms_mm']:.3f} mm over "
                                f"{r['length_mm']:.0f} mm)")
        zc = topo.cen[member]
        out["extent"] = [round(float(v), 2) for v in (zc.max(0) - zc.min(0))]
    if prob:
        out["status"] = "FAIL"
    return out


def check_boundary(model, b, names, cache):
    out = {"id": b["id"], "status": "PASS", "problems": [], "kind": "boundary"}
    ids, topo, comp = faces_in_box(model, b["zone"], cache)
    if topo is None:
        out.update(status="ABSENT", problems=["no surface in the zone in this file"])
        return out
    L = model.L[ids].astype(np.int64)
    a_, b_ = (colour_index(model, names, c) for c in b["colours"])
    if a_ is None or b_ is None:
        out.update(status="FAIL", problems=["a colour of this boundary is not in the file's palette"])
        return out
    r = B.raggedness(topo, L, a_, b_, max_wiggle=b.get("max_wiggle"), max_rms=b.get("max_rms"))
    out["ragged"] = r
    cc, ca, col = comp
    nb = np.bincount(np.r_[topo.fa, topo.fb], minlength=topo.nf)
    cut = np.zeros(len(ca), bool)
    cut[np.unique(cc[nb < 3])] = True
    isl = np.flatnonzero(np.isin(col, [a_, b_]) & (ca < MIN_PIECE) & (ca > SPECK_FLOOR) & ~cut)
    out["islands"] = int(len(isl))
    if r["length_mm"] < TOUCH_MM:
        out["problems"].append(f"{b['colours'][0]} and {b['colours'][1]} do not touch here")
    if r["ragged"]:
        out["problems"].append(f"ragged (wiggle {r['wiggle']:.2f} rad/mm, rms {r['rms_mm']:.3f} mm, "
                               f"{r['fragments']} fragments over {r['length_mm']:.0f} mm)")
    if len(isl) > b.get("max_islands", 0):
        out["problems"].append(f"{len(isl)} island(s), {ca[isl].sum():.2f} mm2")
    if out["problems"]:
        out["status"] = "FAIL"
    return out


def check(models, manifest):
    """-> (rows, n_fail).  With several files (per-person parts) an object is judged where it is present."""
    names = manifest["palette"]
    rows, by_id = [], {}
    for item, fn in [(o, check_object) for o in manifest["objects"]] + [(b, check_boundary) for b in manifest["boundaries"]]:
        res = []
        for m, cache in models:
            r = fn(m, item, names, cache)
            r["file"] = m.source
            res.append(r)
        present = [r for r in res if r["status"] != "ABSENT"]
        if not present:
            row = {"id": item["id"], "status": "FAIL", "problems": ["ABSENT in every file given"]}
        else:
            bad = [r for r in present if r["status"] == "FAIL"]
            row = bad[0] if bad else present[0]
        rows.append(row)
        by_id[item["id"]] = row
    for p in manifest["pairs"]:
        a, b = by_id.get(p["a"]), by_id.get(p["b"])
        row = {"id": f"{p['a']} ~ {p['b']}", "status": "PASS", "problems": [], "kind": "pair"}
        if not a or not b or "area_mm2" not in a or "area_mm2" not in b or not a["area_mm2"] or not b["area_mm2"]:
            row.update(status="FAIL", problems=["one side is missing"])
        else:
            ra = a["area_mm2"] / b["area_mm2"]
            lo, hi = p.get("area_ratio", [0.8, 1.25])
            row["area_ratio"] = round(ra, 3)
            if not (lo <= ra <= hi):
                row["problems"].append(f"area ratio {ra:.2f} outside [{lo}, {hi}]")
            if "height_ratio" in p and a.get("extent") and b.get("extent") and b["extent"][2] > 0:
                rh = a["extent"][2] / b["extent"][2]
                row["height_ratio"] = round(rh, 3)
                lo, hi = p["height_ratio"]
                if not (lo <= rh <= hi):
                    row["problems"].append(f"height ratio {rh:.2f} outside [{lo}, {hi}]")
            if row["problems"]:
                row["status"] = "FAIL"
        rows.append(row)
    return rows, sum(r["status"] == "FAIL" for r in rows)


def undeclared(model, manifest, min_area=None, limit=40):
    """Pieces of colour that no object in the manifest claims: a NEW region, i.e. a whole patch in a wrong colour
    (texture left on the back of a head, a white wedge on a sleeve).  Uses the whole face adjacency (about 1.5 GB
    of RAM on 6 M faces; per-person part files are much smaller).  -> rows"""
    from scipy.spatial import cKDTree
    names = manifest["palette"]
    min_area = float(min_area if min_area is not None else manifest.get("min_area", 3.0))
    topo = B.Topo(model.V, model.F)
    L = model.L.astype(np.int64)
    cc, ca, col = B.components(topo, L)
    inv = {v: n for n in names for v in [colour_index(model, names, n)] if v is not None}
    claimed = np.zeros(len(ca), bool)
    seeds, cols = [], []
    for o in manifest["objects"]:
        k = colour_index(model, names, o["colour"])
        for sd in o.get("seeds", []):
            seeds.append(sd)
            cols.append(-1 if k is None else k)
    if seeds:
        big = np.flatnonzero(ca[cc] >= min_area)                    # only faces of big pieces can be claimed
        tree = cKDTree(topo.cen[big])
        for sd, k in zip(seeds, cols):
            near = np.asarray(tree.query_ball_point(sd, SEED_TOL), int)
            if len(near):
                f = big[near]
                f = f[L[f] == k]
                claimed[np.unique(cc[f])] = True
    rows = []
    for c in np.argsort(-ca):
        if ca[c] < min_area:
            break
        if claimed[c]:
            continue
        P = topo.cen[cc == c]
        where = P[np.linalg.norm(P - P.mean(0)[None], axis=1).argmin()]
        cname = inv.get(int(col[c]), "colour %d" % col[c])
        rows.append({"id": f"undeclared {cname} piece", "status": "FAIL",
                     "kind": "undeclared", "area_mm2": round(float(ca[c]), 2),
                     "at": [round(float(v), 2) for v in where], "file": model.source,
                     "problems": [f"{ca[c]:.1f} mm2 of {cname} at [{where[0]:.1f}, {where[1]:.1f}, "
                                  f"{where[2]:.1f}] belongs to no object in the manifest"]})
        if len(rows) >= limit:
            break
    return rows


def summary(model):
    """Manifest-free scoreboard of one coloured model, for before/after comparisons across jobs and versions:
    islands (pieces under MIN_PIECE) per colour, and length-weighted raggedness over every colour pair.
    Needs the whole face adjacency (about 0.25 GB of RAM per million faces)."""
    topo = B.Topo(model.V, model.F)
    L = model.L.astype(np.int64)
    cc, ca, col = B.components(topo, L)
    hexes = model.hexes or [f"#{k}" for k in range(int(L.max()) + 1)]
    out = {"file": model.source, "faces": int(model.nf), "area_mm2": round(float(topo.area.sum()), 1), "colours": {},
           "pairs": {}}
    isl_n = isl_a = 0
    for k in np.unique(L):
        small = (col == k) & (ca < MIN_PIECE) & (ca > SPECK_FLOOR)
        out["colours"][hexes[k] if k < len(hexes) else str(k)] = {
            "share_pct": round(100 * float(topo.area[L == k].sum() / topo.area.sum()), 2),
            "pieces": int(((col == k) & (ca >= MIN_PIECE)).sum()),
            "islands": int(small.sum()), "islands_mm2": round(float(ca[small].sum()), 2)}
        isl_n += int(small.sum())
        isl_a += float(ca[small].sum())
    ks = [int(k) for k in np.unique(L)]
    tot = wsum = rsum = frag = 0.0
    rag_len = 0.0
    for i in range(len(ks)):
        for j in range(i + 1, len(ks)):
            r = B.raggedness(topo, L, ks[i], ks[j])
            if r["length_mm"] < 5:
                continue
            out["pairs"][f"{hexes[ks[i]]}|{hexes[ks[j]]}"] = r
            m = r["length_mm"] - r["fragment_mm"] if "fragment_mm" in r else r["length_mm"]
            tot += r["length_mm"]
            wsum += r["wiggle"] * m
            rsum += r["rms_mm"] * m
            frag += r.get("fragment_mm", 0.0)
            rag_len += r["length_mm"] if r["ragged"] else 0.0
    out["total"] = {"islands": isl_n, "islands_mm2": round(isl_a, 2), "boundary_mm": round(tot, 1),
                    "wiggle": round(wsum / max(tot - frag, 1e-9), 3), "rms_mm": round(rsum / max(tot - frag, 1e-9), 4),
                    "fragment_pct": round(100 * frag / max(tot, 1e-9), 2),
                    "ragged_pair_pct": round(100 * rag_len / max(tot, 1e-9), 1)}
    return out


def draft(model, names, min_area=3.0, pad=1.5, zone=None, tol=0.2):
    """A first objects.json from a GOOD build: one object per connected piece of colour of at least `min_area` mm2.

    The draft is a starting point to edit: rename the ids, merge the pieces that are one object (two lenses of one
    frame are one piece already; two brows are two objects and one pair), delete what is not worth guarding, and
    review must_touch / smooth.  An outline that is already above boundary.RAGGED in this build gets
    "max_wiggle" = 1.25 x its value (and "ragged_in_draft"), so the check guards against it getting worse; delete
    "max_wiggle" to demand a designed edge.  It needs the whole face adjacency: about 1.5 GB of RAM on a 6 M-face model
    (limit it with `zone`)."""
    if zone is not None:
        ids, topo, comp = faces_in_box(model, zone, {})
    else:
        ids = np.arange(model.nf)
        topo = B.Topo(model.V, model.F)
        comp = B.components(topo, model.L.astype(np.int64))
    L = model.L[ids].astype(np.int64)
    cc, ca, col = comp
    inv = {v: n for n in names for v in [colour_index(model, names, n)] if v is not None}
    objs = []
    count = {}
    nbz = np.bincount(np.r_[topo.fa, topo.fb], minlength=topo.nf)
    cut_by_zone = np.zeros(len(ca), bool)
    cut_by_zone[np.unique(cc[nbz < 3])] = True
    for c in np.argsort(-ca):
        if ca[c] < min_area:
            break
        if int(col[c]) not in inv:
            continue
        member = cc == c
        P = topo.cen[member]
        seed = P[np.linalg.norm(P - P.mean(0)[None], axis=1).argmin()]
        lo, hi = P.min(0) - pad, P.max(0) + pad
        t = _touch(topo, L, member)
        touch = [inv[k] for k, v in sorted(t.items(), key=lambda kv: -kv[1]) if k in inv and v >= max(TOUCH_MM, 2.0)]
        nm = inv[int(col[c])]
        count[nm] = count.get(nm, 0) + 1
        big = bool(ca[c] >= 400)
        o = {"id": f"{nm}-{count[nm]:02d}", "colour": nm,
             "zone": [round(float(v), 2) for v in (lo[0], hi[0], lo[1], hi[1], lo[2], hi[2])],
             "seeds": [[round(float(v), 2) for v in seed]], "pieces": 1,
             "must_touch": touch, "must_not_touch": [], "smooth": [] if big else touch}
        # what the SAME check sees in this build becomes the expectation, so the draft passes on its own build
        r = check_object(model, {**o, "extra_ok": True, "contained": False}, names, {})
        area = float(r.get("area_mm2") or ca[c])
        o["area_mm2"] = [round(area * (1 - tol), 2), round(area * (1 + tol), 2)]
        if zone is not None and cut_by_zone[c]:
            o["contained"] = False                # clipped by the draft zone: cannot judge "fused" on it
        if big:
            o["extra_ok"] = True                  # a whole garment / all the skin: pieces are judged on the small objects
        else:
            o["extra"] = int(r.get("extra_pieces", 0))
            o["specks_ok"] = int(r.get("specks", 0))
            worst = max([v["wiggle"] for v in r.get("ragged", {}).values()] + [0.0])
            if worst > B.RAGGED["wiggle"]:        # already above the absolute limit: guard against getting worse
                o["max_wiggle"] = round(worst * 1.25, 3)
                o["ragged_in_draft"] = round(worst, 3)
        objs.append(o)
    return objs


# ------------------------------------------------------------------ holes seen through another object ---
def view_holes(model, names, hole=("skin",), surround=("black",), views=(0, 90, 180, 270), ppm=12.0,
               min_mm2=0.15, max_mm2=8.0, depth_mm=0.5):
    """A patch of one colour seen THROUGH a gap in another object (skin through a gap in the hair mesh).

    In 3D the patch belongs to a big piece behind (the neck, the scalp), so island rules never see it (family 70th
    round 12).  Here it is found the way the owner sees it: in a view, a small region of a `hole` colour, ringed by a
    `surround` colour, lying at least depth_mm BEHIND that ring.  -> list of {colour, through, at, mm2, depth_mm, view}."""
    from scipy import ndimage as ndi
    from . import intake as IN
    hk = {colour_index(model, names, n): n for n in hole}
    sk = {colour_index(model, names, n): n for n in surround}
    hk.pop(None, None); sk.pop(None, None)
    if not hk or not sk:
        return []
    o = IN.Ortho(model.V, model.F, np.zeros((len(model.V), 3), np.uint8))
    lo, hi = model.V.min(0).astype(float), model.V.max(0).astype(float)
    out = []
    for az in views:
        m, fr = IN.world_view(o, lo, hi, az, ppm, ("height",))
        ids, h = m["ids"], m["height"]
        lab = np.where(ids >= 0, model.L[np.maximum(ids, 0)], -1)
        for k, nm in hk.items():
            comp, n = ndi.label(lab == k)
            if not n:
                continue
            area = ndi.sum(np.ones_like(comp), comp, range(1, n + 1)) / ppm ** 2
            objs = ndi.find_objects(comp)
            for i in np.flatnonzero((area >= min_mm2) & (area <= max_mm2)) + 1:
                sl = objs[i - 1]
                sl = tuple(slice(max(a.start - 4, 0), a.stop + 4) for a in sl)
                cm = comp[sl] == i
                ring = ndi.binary_dilation(cm, iterations=2) & ~cm
                rl = lab[sl][ring]
                if not len(rl):
                    continue
                vals, cnt = np.unique(rl, return_counts=True)
                top = int(vals[cnt.argmax()])
                if top not in sk or cnt.max() < 0.8 * len(rl):
                    continue
                step = float(np.nanmedian(h[sl][ring & (lab[sl] == top)]) - np.nanmedian(h[sl][cm]))
                if step < depth_mm:
                    continue
                ys, xs = np.nonzero(cm)
                py, px = ys.mean() + sl[0].start, xs.mean() + sl[1].start
                at = IN.px_to_world([px], [py], [float(np.nanmedian(h[sl][cm]))], fr, ppm)[0]
                out.append({"colour": nm, "through": sk[top], "at": [round(float(x), 2) for x in at],
                            "mm2": round(float(area[i - 1]), 2), "depth_mm": round(step, 2), "view": int(az)})
    return out
