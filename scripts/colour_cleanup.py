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
        sel = (L == pc["from"]) & in_box(c, pc["box"]) & ~prot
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

    C = {}
    for sm in cfg.get("smooth", []):
        zone = in_box(c, sm["box"])
        if "person" in sm:
            zone &= P == sm["person"]
        for eb in sm.get("exclude_boxes", []):
            zone &= ~in_box(c, eb)
        before = L.copy()
        pr = prot & ~zone if sm.get("unprotect") else prot     # unprotect: inside a drawn window, only `labels` move
        if sm.get("protect_design"):                           # inside the window, lock only the DRAWN pixels
            pr = (prot & ~zone) | (zone & design_faces(cfg, Path(a.config).parent, c, nrm))
        for i, r in enumerate(sm.get("radii", [0.9, 0.3])):
            L = smooth_mm(V, F, L, r, pr, may_change=zone, labels_only=sm["labels"],
                          voters=sm.get("voters", 0.25) if i == 0 else 1.0, cache=C, log=lambda *_: None)
        print(f"smooth {sm.get('name', '')}: {area[L != before].sum():.1f} mm2 changed")

    sp = cfg.get("specks", {})
    face_sel = np.zeros(n, bool)
    for b in sp.get("face_boxes", []):
        face_sel |= in_box(c, b)
    L = despeck(L, P, area, fa, fb, EL, sp.get("mm2", 0.6), face_sel, sp.get("face_mm2", 1.5), prot, n_lab, print)

    z["l"] = L.astype(np.asarray(z["l"]).dtype)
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
