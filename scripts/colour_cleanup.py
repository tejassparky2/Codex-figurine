#!/usr/bin/env python3
"""The colour cleanup that worked, as ONE shared step (owner, 2026-12-03: "save it when it worked so we apply what
worked for other models").  Family 70th rounds 13-14 (regularize_job.py, r13_targeted.py, r13_finish.py) and the
couple gown + sherwani round 2 (leakfix.py) were the same steps written as job code; this is them, driven by a job
file, so every new model gets them by default.  Model numbers live in the job's cleanup.json, never here (RULES 8.4).

Steps, in this order (each one optional, from the job file):
  1. moves         forced label / person moves in boxes (a gold patch on a trouser, a shoe toe given to the wrong
                   person).  {"box": [x0,x1,y0,y1,z0,z1], "person": p, "from": [labels], "to": label,
                   "to_person": q, "tex_below": L (texture mean < L only)}
  1b. spots        one autocheck finding fixed in place: faces of `from` within r mm of `at` take `to`.
                   {"at": [x, y, z], "from", "to", "person", "r" (0.8)}.  RENDER FIRST: strands on small designed
                   round features (buttons seen at an angle) are false positives (couple r2: buttons went half purple),
                   and a finding's point can sit on a neighbouring object (a sleeve above a hand went skin).
  1c. grow         thicken a thin designed line: faces of `into` within mm of `label`, in the box, take `label`
                   (the Pixar thick upper lash).  {"box", "person", "label", "into": [..], "mm"}
  2. crease_cuts   two-label graph cut whose boundary prefers sculpted creases: where two objects share a texture
                   tone (skin arm on a skin-tone gown), the colour edge moves onto the concave crease between them.
                   Unary = area of a face that changes, pairwise = lam * edge length * crease weight (concave
                   exp(-(ang/25)^2), convex exp(-(ang/60)^2), the label.py weights).  {"person", "labels": [a, b],
                   "box", "lam" (3), "keep": [{"label", "box"}] (faces that may not change, e.g. bangles)}
  2b. pieces       label `from` cut into pieces at sharp folds (fold_deg 40); pieces holding a seed point take
                   `to`: a sheet in the same tone as the skin it touches (cape lining next to an arm).
                   {"person", "box", "from", "to", "fold_deg", "seeds": [[x, y, z], ...]}
  3. smooth        smooth_mm (3D-ball majority, isotropic in mm) per zone: hairlines, beard edges, teeth.
                   {"name", "person", "box", "labels": [a, b], "radii": [0.9, 0.3], "voters": 0.25,
                   "exclude_boxes": [[...]]}.  Designed features in protect are never changed.
  3b. redraw       a zone redrawn as the front camera sees it: per-label Gaussian blur in the image plane, holes
                   filled, specks dropped, only the N biggest pieces kept, strokes drawn first (see redraw()).  The
                   beard, the teeth crescent and the lash line (couple r3).
  3c. smooth_after smooth passes after the redraw, for the sides and undersides the front camera cannot see;
                   "protect_redrawn": true keeps the redrawn front faces as anchors.
  3d. catchlights  one round catchlight per eye: white near the centre but outside r -> black, black inside r ->
                   white.  {"centre_xz": [x, z], "r", "within", "person"}
  4. specks        patches < mm2 (inside face_boxes < face_mm2) take the longest-border neighbour; patches that
                   touch a protect box are left alone.
Protect: "protect_boxes" [[x0,x1,z0,z1], ...] (front-projected, y ignored) and/or "protect_win_file" (a decal args
file whose --win entries are the drawn-eye windows; "protect_win_count" limits how many).
Boxes: 6 numbers = x0 x1 y0 y1 z0 z1; 4 numbers = x0 x1 z0 z1 (any y).

    python scripts/colour_cleanup.py in.npz out.npz --config cleanup.json --person person.npy
        [--rgb printable.npz] [--person-out person_out.npy] [--check palette.json]

in.npz: v, f, l (+ parent: the person map and --rgb are then indexed through it, the way fig.py soles/parts read it).
--check runs scripts/autocheck.py on the result (six views) and writes <out>.autocheck.json: a cleanup is not done
until it has been measured (memory auto-check-before-sending).
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path

import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import meshops  # noqa: E402
from regularize_labels import smooth_mm  # noqa: E402


def in_box(c, b):
    x, y, z = c.T
    if len(b) == 4:
        return (x > b[0]) & (x < b[1]) & (z > b[2]) & (z < b[3])
    return (x > b[0]) & (x < b[1]) & (y > b[2]) & (y < b[3]) & (z > b[4]) & (z < b[5])


def crease_weights(V, F, nrm, c, fa, fb, ev):
    EL = np.linalg.norm(V[ev[:, 0]] - V[ev[:, 1]], axis=1)
    ang = np.degrees(np.arccos(np.clip(np.einsum("ij,ij->i", nrm[fa], nrm[fb]), -1, 1)))
    convex = np.einsum("ij,ij->i", c[fb] - c[fa], nrm[fa]) < 0
    return EL, EL * np.where(convex, np.exp(-(ang / 60.0) ** 2), np.exp(-(ang / 25.0) ** 2))


def crease_cut(L, P, area, fa, fb, w, sel, a, b, lam):
    """2-label min cut on the faces in sel (labels a/b now); the rest are fixed and pay w at their border."""
    import maxflow
    idx = np.flatnonzero(sel)
    if not len(idx):
        return L
    m = np.full(len(L), -1); m[idx] = np.arange(len(idx))
    g = maxflow.Graph[float](len(idx), 4 * len(idx)); g.add_nodes(len(idx))
    to_b = np.where(L[idx] == a, area[idx], 0.0)          # cost of ending b (sink side) when it is a now
    to_a = np.where(L[idx] == b, area[idx], 0.0)          # cost of ending a (source side) when it is b now
    wl = lam * w
    both = (m[fa] >= 0) & (m[fb] >= 0)
    g.add_edges(m[fa[both]], m[fb[both]], wl[both], wl[both])
    for u, v in ((fa, fb), (fb, fa)):
        k = (m[u] >= 0) & (m[v] < 0) & (P[u] == P[v])
        nb = L[v[k]]
        np.add.at(to_a, m[u[k]], np.where(nb == b, wl[k], 0.0))   # free face a next to a fixed b face
        np.add.at(to_b, m[u[k]], np.where(nb == a, wl[k], 0.0))   # free face b next to a fixed a face
    g.add_grid_tedges(np.arange(len(idx)), to_b, to_a)
    g.maxflow()
    seg = g.get_grid_segments(np.arange(len(idx)))       # True = sink = b
    out = L.copy(); out[idx] = np.where(seg, b, a)
    return out


def design_faces(cfg, root, c, nrm):
    """Faces that a front-camera design map (decal class image, -1 = not drawn) draws: front-facing, centre on a
    drawn pixel.  cfg["design"] = {"cls": path, "frame": [X0, Z1, PPM]} (eyes_pixar camera: col = (x-X0)*PPM,
    row = (Z1-z)*PPM)."""
    d = cfg["design"]
    cls = np.load(root / d["cls"])
    x0, z1, ppm = d["frame"]
    col = np.round((c[:, 0] - x0) * ppm).astype(int)
    row = np.round((z1 - c[:, 2]) * ppm).astype(int)
    ok = (col >= 0) & (col < cls.shape[1]) & (row >= 0) & (row < cls.shape[0]) & (nrm[:, 1] < -0.2)
    out = np.zeros(len(c), bool)
    out[ok] = cls[row[ok], col[ok]] >= 0
    return out


def _fill_from_nearest(img, bad, ok):
    """pixels in `bad` take the value of the nearest pixel in `ok`."""
    from scipy import ndimage as ndi
    if not bad.any() or not ok.any():
        return img
    _, (ri, ci) = ndi.distance_transform_edt(~ok, return_indices=True)
    out = img.copy()
    out[bad] = img[ri[bad], ci[bad]]
    return out


def redraw(c, nrm, L, P, prot, rd, log):
    """Redraw a zone the way the FRONT camera sees it (couple r3, owner: "fix his beard and her eyes and theeth"):
    the visible front faces are rasterised (centre splat, z-buffer on y, gaps filled from the nearest pixel), each
    label of `labels` is blurred with a Gaussian of sigma_mm (normalised over the editable pixels, so a collar or a
    lip outside `labels` does not pull), the pixel takes the strongest label, holes < hole_mm2 are filled, pieces
    < min_mm2 dropped, only the `keep_largest` biggest pieces of a label kept (teeth = ONE crescent), and the faces
    read the result back at their centre.  A 3D ball smooth cannot do this: it smooths in mm along a sculpted,
    grooved beard (normals jump, voters drop out) and leaves the texture's whisker sawtooth.
    {"name", "box": [x0,x1,z0,z1], "person", "labels": [a, b, ..], "sigma_mm": 0.6, "ppm": 20,
     "zones": [{"box": [x0,x1,z0,z1], "sigma_mm": s}] (a smaller sigma for thin parts: moustache, lash),
     "strokes": [{"pts": [[x, z], ...], "width_mm": w, "label": k, "closed": false, "fill": false}] (drawn BEFORE
     the blur: join a chin patch to the beard, close a lash gap), "hole_mm2": 1.0, "min_mm2": 0.6,
     "keep_largest": {"label": n}, "ny_max": -0.2 (front-facing), "depth_tol": 0.35, "unprotect": false}
    Returns (L, faces drawn)."""
    import cv2
    from scipy import ndimage as ndi
    x0, x1, z0, z1 = rd["box"]
    ppm = float(rd.get("ppm", 20.0))
    W, H = int(np.ceil((x1 - x0) * ppm)) + 1, int(np.ceil((z1 - z0) * ppm)) + 1
    labs = np.asarray(rd["labels"])
    front = in_box(c, [x0, x1, z0, z1]) & (nrm[:, 1] < rd.get("ny_max", -0.2))
    idx = np.flatnonzero(front)
    col = np.clip(((c[idx, 0] - x0) * ppm).astype(np.int64), 0, W - 1)
    row = np.clip(((z1 - c[idx, 2]) * ppm).astype(np.int64), 0, H - 1)
    flat = row * W + col
    ymin = np.full(W * H, np.inf)
    np.minimum.at(ymin, flat, c[idx, 1])
    ymin = ndi.minimum_filter(ymin.reshape(H, W), size=3)
    vis = c[idx, 1] <= ymin[row, col] + rd.get("depth_tol", 0.35)
    idx, row, col, flat = idx[vis], row[vis], col[vis], flat[vis]
    order = np.argsort(-c[idx, 1])                       # front-most written last
    img = np.full(W * H, -1, np.int64); img[flat[order]] = L[idx[order]]
    pim = np.full(W * H, -1, np.int64); pim[flat[order]] = P[idx[order]]
    img, pim = img.reshape(H, W), pim.reshape(H, W)
    hit = img >= 0
    d = ndi.distance_transform_edt(~hit)
    gap = ~hit & (d <= 3)
    img = _fill_from_nearest(img, gap, hit); pim = _fill_from_nearest(pim, gap, hit)
    edit = np.isin(img, labs)
    if "person" in rd:
        edit &= pim == rd["person"]
    new = img.copy()
    for st in rd.get("strokes", []):
        m = np.zeros((H, W), np.uint8)
        pts = np.round([[(x - x0) * ppm, (z1 - z) * ppm] for x, z in st["pts"]]).astype(np.int32)
        if st.get("fill"):
            cv2.fillPoly(m, [pts], 1, lineType=cv2.LINE_8)
        else:
            cv2.polylines(m, [pts], bool(st.get("closed")), 1, max(1, int(round(st["width_mm"] * ppm))),
                          lineType=cv2.LINE_8)
        new[(m > 0) & edit] = st["label"]
    sig = np.full((H, W), float(rd.get("sigma_mm", 0.6)))
    for zn in rd.get("zones", []):
        bx0, bx1, bz0, bz1 = zn["box"]
        r0, r1 = int((z1 - bz1) * ppm), int((z1 - bz0) * ppm) + 1
        c0, c1 = int((bx0 - x0) * ppm), int((bx1 - x0) * ppm) + 1
        sig[max(r0, 0):r1, max(c0, 0):c1] = zn["sigma_mm"]
    out = new.copy()
    den_cache = {}
    for s in np.unique(sig):
        if s not in den_cache:
            den_cache[s] = ndi.gaussian_filter(edit.astype(float), s * ppm) + 1e-9
        score = np.stack([ndi.gaussian_filter(((new == k) & edit).astype(float), s * ppm) / den_cache[s]
                          for k in labs])
        pick = labs[score.argmax(0)]
        m = edit & (sig == s)
        out[m] = pick[m]
    px = ppm * ppm
    for k in labs:                                       # holes of other labels inside k
        m = out == k
        h = ndi.binary_fill_holes(m) & ~m & edit
        cc, nk = ndi.label(h)
        if nk:
            sz = ndi.sum(h, cc, range(1, nk + 1))
            out[np.isin(cc, 1 + np.flatnonzero(sz < rd.get("hole_mm2", 1.0) * px))] = k
    keep_n = {int(k): int(v) for k, v in rd.get("keep_largest", {}).items()}
    for k in labs:                                       # small pieces, extra pieces
        m = (out == k) & edit
        cc, nk = ndi.label(m)
        if not nk:
            continue
        sz = ndi.sum(m, cc, range(1, nk + 1))
        drop = sz < rd.get("min_mm2", 0.6) * px
        if int(k) in keep_n:
            drop[np.argsort(-sz)[keep_n[int(k)]:]] = True
        bad = np.isin(cc, 1 + np.flatnonzero(drop))
        out = _fill_from_nearest(out, bad, edit & ~bad & (out != k))
    tgt = edit[row, col] & np.isin(L[idx], labs)
    if "person" in rd:
        tgt &= P[idx] == rd["person"]
    if not rd.get("unprotect"):
        tgt &= ~prot[idx]
    f = idx[tgt]
    before = L[f].copy()
    L = L.copy(); L[f] = out[row[tgt], col[tgt]]
    log(f"redraw {rd.get('name', '')}: {len(f):,} front faces, {int((L[f] != before).sum()):,} changed")
    drawn = np.zeros(len(L), bool); drawn[f] = True
    return L, drawn


def despeck(L, P, area, fa, fb, EL, mm2, face_sel, face_mm2, keep, n_lab, log):
    n = len(L)
    for it in range(4):
        same = (L[fa] == L[fb]) & (P[fa] == P[fb])
        nc, comp = connected_components(coo_matrix((np.ones(same.sum()), (fa[same], fb[same])), shape=(n, n)),
                                        directed=False)
        ca = np.bincount(comp, weights=area, minlength=nc)
        inface = np.zeros(nc, bool); np.logical_or.at(inface, comp, face_sel)
        kept = np.zeros(nc, bool); np.logical_or.at(kept, comp, keep)
        sel = ((ca < mm2) | (inface & (ca < face_mm2))) & ~kept
        d = (L[fa] != L[fb]) & (P[fa] == P[fb]); a_, b_ = fa[d], fb[d]
        rows = np.r_[comp[a_], comp[b_]]; nb = np.r_[L[b_], L[a_]]; ln = np.r_[EL[d], EL[d]]; k = sel[rows]
        M = coo_matrix((ln[k], (rows[k], nb[k])), shape=(nc, n_lab)).toarray()
        take = sel[comp] & (M[comp].sum(1) > 0)
        L = L.copy(); L[take] = M.argmax(1)[comp][take]
        log(f"specks pass {it + 1}: {int(sel.sum())} patches, {area[take].sum():.2f} mm2")
        if not take.any():
            break
    return L


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("inp"); ap.add_argument("out")
    ap.add_argument("--config", required=True)
    ap.add_argument("--person", required=True)
    ap.add_argument("--rgb", help="npz with per-face `rgb` (the mesh `parent` points into), for tex_below moves")
    ap.add_argument("--person-out", help="write the person map after person moves (same indexing as --person)")
    ap.add_argument("--check", help="palette json: run autocheck.py on the result, report next to it")
    ap.add_argument("--fast-smooth", action="store_true", help="use a bounded compiled ball vote for smooth passes")
    a = ap.parse_args(argv)
    cfg = json.loads(Path(a.config).read_text())
    z = dict(np.load(a.inp))
    V, F = np.asarray(z["v"], float), np.asarray(z["f"], np.int64)
    L = np.asarray(z["l"]).astype(np.int64)
    n = len(F)
    person0 = np.load(a.person).astype(int)
    par = np.asarray(z["parent"]).astype(np.int64) if "parent" in z and len(person0) != n else np.arange(n)
    if int(par.max()) + 1 < 0.98 * len(person0) or len(person0) <= int(par.max()):
        raise SystemExit(f"{a.person}: {len(person0)} entries do not match the mesh (or its `parent`)")
    P = person0[par].copy()
    nrm, area = meshops.face_normals_areas(V, F)
    c = V[F].mean(1)
    fa, fb, ev = meshops.face_adjacency(F, len(V))
    EL, w = crease_weights(V, F, nrm, c, fa, fb, ev)
    n_lab = int(max(L.max() + 1, cfg.get("n_labels", 0)))
    L0 = L.copy()

    prot = np.zeros(n, bool)
    boxes = [list(b) for b in cfg.get("protect_boxes", [])]
    if cfg.get("protect_win_file"):
        args = (Path(a.config).parent / cfg["protect_win_file"]).read_text().split()
        wins = [list(map(float, args[i + 1:i + 5])) for i, t in enumerate(args) if t == "--win"]
        boxes += wins[:cfg.get("protect_win_count", len(wins))]
    for b in boxes:
        prot |= in_box(c, b)
    print(f"protected: {prot.sum():,} faces in {len(boxes)} boxes")

    tex = None
    for mv in cfg.get("moves", []):
        sel = in_box(c, mv["box"])
        if "person" in mv:
            sel &= P == mv["person"]
        if "from" in mv:
            sel &= np.isin(L, mv["from"])
        if "tex_below" in mv:
            if tex is None:
                if not a.rgb:
                    raise SystemExit("a move uses tex_below: pass --rgb")
                tex = np.load(a.rgb)["rgb"].astype(float).mean(1)[par]
            sel &= tex < mv["tex_below"]
        sel &= ~prot
        if "to" in mv:
            L[sel] = mv["to"]
        if "to_person" in mv:
            P[sel] = mv["to_person"]
            person0[par[sel]] = mv["to_person"]
        print(f"move {mv.get('name', '')}: {area[sel].sum():.1f} mm2 ({int(sel.sum())} faces)")

    for cc in cfg.get("crease_cuts", []):
        a_, b_ = cc["labels"]
        sel = (P == cc["person"]) & np.isin(L, [a_, b_]) & in_box(c, cc["box"]) & ~prot
        for k in cc.get("keep", []):
            sel &= ~(in_box(c, k["box"]) & (L == k["label"]))
        before = L.copy()
        L = crease_cut(L, P, area, fa, fb, w, sel, a_, b_, cc.get("lam", 3.0))
        print(f"crease cut {cc.get('name', '')} (lam {cc.get('lam', 3.0)}): {a_}->{b_} "
              f"{area[(before == a_) & (L == b_)].sum():.1f} mm2, {b_}->{a_} {area[(before == b_) & (L == a_)].sum():.1f} mm2")

    for pc in cfg.get("pieces", []):
        # label `from` in the zone, cut into pieces at sharp folds (dihedral > fold_deg); the pieces that hold one of
        # the seed points take `to`.  Couple r2: the cape lining (same texture tone as skin, art = cape colour) came
        # off the arms as its own two pieces at 40 deg, 807 + 277 mm2.
        # `from` may be a list: the couple's teeth surface (skin + white, art = all white) is ONE piece inside the lip
        # crease, so it is taken whole whatever the texture painted on it.
        fr = pc["from"] if isinstance(pc["from"], list) else [pc["from"]]
        sel = np.isin(L, fr) & in_box(c, pc["box"]) & ~prot
        if "person" in pc:
            sel &= P == pc["person"]
        ang = np.degrees(np.arccos(np.clip(np.einsum("ij,ij->i", nrm[fa], nrm[fb]), -1, 1)))
        keep = sel[fa] & sel[fb] & (ang < pc.get("fold_deg", 40.0))
        _, comp = connected_components(coo_matrix((np.ones(keep.sum()), (fa[keep], fb[keep])), shape=(n, n)),
                                       directed=False)
        idx = np.flatnonzero(sel)
        from scipy.spatial import cKDTree
        t = cKDTree(c[idx])
        for s in pc["seeds"]:
            d, j = t.query(s)
            if d > pc.get("seed_tol_mm", 1.0):
                print(f"pieces {pc.get('name', '')}: seed {s} is {d:.2f} mm from any `from` face: skipped")
                continue
            m = sel & (comp == comp[idx[j]])
            L[m] = pc["to"]
            print(f"pieces {pc.get('name', '')}: seed {s} -> {area[m].sum():.1f} mm2 to label {pc['to']}")

    for sp_ in cfg.get("spots", []):
        # one autocheck finding fixed where it is: faces of `from` within r mm of `at` take `to` (the finding says
        # which colour is the strand / island and which surrounds it).
        sel = (np.linalg.norm(c - np.asarray(sp_["at"]), axis=1) < sp_.get("r", 0.8)) & (L == sp_["from"]) & ~prot
        if "person" in sp_:
            sel &= P == sp_["person"]
        L[sel] = sp_["to"]
        print(f"spot {sp_.get('name', sp_['at'])}: {area[sel].sum():.2f} mm2")

    for gr in cfg.get("grow", []):
        # thicken a thin designed line (the Pixar upper lash, RULES 4.9 "thick upper lash"): faces of `into` within
        # `mm` of a `label` face, in the box, take `label`.  Couple r2: his upper lash read as strands at 0.5 mm2.
        from scipy.spatial import cKDTree
        zone = in_box(c, gr["box"])
        if "person" in gr:
            zone &= P == gr["person"]
        src = zone & (L == gr["label"])
        cand = zone & np.isin(L, gr["into"])
        if src.any() and cand.any():
            d, _ = cKDTree(c[src]).query(c[cand], distance_upper_bound=gr["mm"])
            hit = np.flatnonzero(cand)[np.isfinite(d)]
            L[hit] = gr["label"]
            print(f"grow {gr.get('name', '')}: {area[hit].sum():.2f} mm2")

    C = {"area": area, "fa": fa, "fb": fb, "cen": c, "nrm": nrm, "adj": True} if a.fast_smooth else {}
    drawn = np.zeros(n, bool)

    def smooth_pass(L, sm):
        zone = in_box(c, sm["box"])
        if "person" in sm:
            zone &= P == sm["person"]
        for eb in sm.get("exclude_boxes", []):
            zone &= ~in_box(c, eb)
        before = L.copy()
        pr = prot & ~zone if sm.get("unprotect") else prot     # unprotect: inside a drawn window, only `labels` move
        if sm.get("protect_design"):                           # inside the window, lock only the DRAWN pixels
            pr = (prot & ~zone) | (zone & design_faces(cfg, Path(a.config).parent, c, nrm))
        if sm.get("protect_redrawn"):                          # the front faces a redraw set are anchors
            pr = pr | drawn
        for i, r in enumerate(sm.get("radii", [0.9, 0.3])):
            L = smooth_mm(V, F, L, r, pr, may_change=zone, labels_only=sm["labels"],
                          voters=sm.get("voters", 0.25) if i == 0 else 1.0, cache=C,
                          log=print if a.fast_smooth else (lambda *_: None), compiled=a.fast_smooth)
        print(f"smooth {sm.get('name', '')}: {area[L != before].sum():.1f} mm2 changed")
        return L

    for sm in cfg.get("smooth", []):
        L = smooth_pass(L, sm)

    for rd in cfg.get("redraw", []):
        L, d_ = redraw(c, nrm, L, P, prot, rd, print)
        drawn |= d_

    for sm in cfg.get("smooth_after", []):                     # sides and undersides, after a front redraw
        L = smooth_pass(L, sm)

    for cl in cfg.get("catchlights", []):
        # a round catchlight: white within `within` mm of the centre (front projection, x-z) but outside r -> black
        # (a mirrored eye left a white arc running from the dot down through the iris, couple r2), and black inside
        # r -> white, so the dot is one clean disc.
        d2 = np.hypot(c[:, 0] - cl["centre_xz"][0], c[:, 2] - cl["centre_xz"][1])
        sel = (nrm[:, 1] < -0.2) & (d2 < cl.get("within", 2.0))
        if "person" in cl:
            sel &= P == cl["person"]
        out_ = sel & (d2 >= cl["r"]) & (L == 2)
        in_ = sel & (d2 < cl["r"]) & (L == 1)
        L[out_] = 1
        L[in_] = 2
        print(f"catchlight {cl.get('name', '')}: {area[out_].sum():.2f} mm2 white->black, "
              f"{area[in_].sum():.2f} mm2 black->white")

    sp = cfg.get("specks", {})
    face_sel = np.zeros(n, bool)
    for b in sp.get("face_boxes", []):
        face_sel |= in_box(c, b)
    L = despeck(L, P, area, fa, fb, EL, sp.get("mm2", 0.6), face_sel, sp.get("face_mm2", 1.5), prot, n_lab, print)

    z["l"] = L.astype(np.asarray(z["l"]).dtype)
    if cfg.get("contour_split"):
        z = contour_split_zones(z, c, cfg["contour_split"], print)
    np.savez(a.out, **z)
    if a.person_out:
        np.save(a.person_out, person0.astype(np.int8))
    print(f"wrote {a.out}: {area[L != L0].sum():.1f} mm2 changed; per label (mm2):",
          {i: round(float(area[L == i].sum())) for i in range(n_lab)})
    if a.check:
        rep = Path(a.out).with_suffix(".autocheck.json")
        r = subprocess.run([sys.executable, str(HERE / "autocheck.py"), a.out, "--palette", a.check, "--report", str(rep),
                            "--kinds", "island,strand,jaggy,contact"], capture_output=True, text=True)
        print("autocheck:", (r.stdout.strip().splitlines() or ["(no output)"])[-2:], "->", rep)
    return 0


if __name__ == "__main__":
    sys.exit(main())
