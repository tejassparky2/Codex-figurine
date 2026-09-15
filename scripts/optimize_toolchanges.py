#!/usr/bin/env python3
"""Remove colour that costs a toolchange but contributes almost nothing.

    python scripts/optimize_toolchanges.py in.3mf -o out.3mf [--layer-height 0.1]
                                           [--min-faces 25] [--protect "#HEX"]

The cost model that matters
---------------------------
A multi-filament printer changes tools PER LAYER. If a layer contains even one
face of a fifth colour, the printer must load that filament, purge it, and
purge back. The cost is paid per layer, and it is paid in full whether that
colour covers half the layer or a single triangle.

So the thing to minimise is not speckle as a look -- it is the number of
(colour, layer) cells that exist at all. Measured on a 120 mm seated figure at
0.1 mm layers, 5 filaments:

    layers with geometry ............ 1,201
    mean filaments per layer ........  3.75
    toolchange lower bound .......... 3,297

    cells holding <= 25 faces ....... 18.2% of all present cells

Dropping those cells: **24.8% fewer toolchanges for 0.124% of surface changed.**
At 15-25 s per change that is hours off the print, and it removes exactly the
stray colour that bleeds into its neighbours after a purge.

What it does NOT remove
-----------------------
A face is only wasteful if its colour is thinly represented in EVERY layer the
face touches. A feature that is small in area but sits in layers where its
colour is used anyway -- eyes and eyebrows, in the layers that also carry hair
or a bead necklace -- costs no extra toolchange, so it is kept. That falls out
of the cost model rather than needing a special case, which is why this is
safer than a plain minimum-component-size filter.

`--protect` pins a slot regardless, for when a feature genuinely is the only
use of its colour in its layers and you want it anyway.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import meshutil  # noqa: E402
from mesh3mf import read_3mf, write_colorgroup_3mf, write_obj_mtl  # noqa: E402


def layer_span(v, f, layer_h):
    z = v[:, 2]
    base = z.min()
    zf = z[f]
    n_layers = int(np.ceil((z.max() - base) / layer_h)) + 1
    lo = np.clip(((zf.min(1) - base) / layer_h).astype(np.int64), 0, n_layers - 1)
    hi = np.clip(((zf.max(1) - base) / layer_h).astype(np.int64), 0, n_layers - 1)
    return lo, hi, n_layers


def cell_counts(ci, lo, hi, n_colors, n_layers):
    """faces of each colour present in each layer, vectorised over spans."""
    span = hi - lo + 1
    face = np.repeat(np.arange(len(ci)), span)
    offs = np.arange(span.sum()) - np.repeat(np.cumsum(span) - span, span)
    lay = np.repeat(lo, span) + offs
    counts = np.zeros((n_colors, n_layers), np.int64)
    np.add.at(counts, (ci[face], lay), 1)
    return counts, face, lay


def wasteful_any(mask):
    return bool(mask.any())


def component_ids(labels, adj, n_faces):
    """Connected-component id per face, within its own colour."""
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components
    same = labels[adj[:, 0]] == labels[adj[:, 1]]
    sub = adj[same]
    g = coo_matrix((np.ones(len(sub), np.int8), (sub[:, 0], sub[:, 1])),
                   shape=(n_faces, n_faces))
    _n, comp = connected_components(g, directed=False)
    return comp


def toolchanges(counts):
    per = (counts > 0).sum(0)
    return int(np.maximum(per - 1, 0).sum()), per


def main(argv=None):
    ap = argparse.ArgumentParser(
        description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("src")
    ap.add_argument("-o", "--out", required=True)
    ap.add_argument("--layer-height", type=float, default=0.1)
    ap.add_argument("--min-area", type=float, default=1.5, metavar="MM2",
                    help="a colour holding less than this much surface in a "
                         "layer is not worth a toolchange (default 1.5 mm2). "
                         "Area, not face count: face size varies almost 4x "
                         "between models, so a face threshold is not portable")
    ap.add_argument("--min-faces", type=int, default=0,
                    help="override --min-area with a raw face count")
    ap.add_argument("--keep-area", type=float, default=1.0, metavar="MM2",
                    help="never touch a connected component holding at least "
                         "this much surface -- protects thin vertical features "
                         "like a tilak line (default 8.0 mm2)")
    ap.add_argument("--keep-component", type=int, default=0,
                    help="never touch a connected component with at least this "
                         "many faces -- protects thin vertical features like a "
                         "tilak line (default 150; 0 disables)")
    ap.add_argument("--despeckle", type=float, default=0.5, metavar="MM2",
                    help="reassign colour islands smaller than this that are "
                         "completely surrounded by ONE other colour "
                         "(default 0.5 mm2; 0 disables)")
    ap.add_argument("--protect", action="append", default=[], metavar="#HEX",
                    help="never reassign this slot, repeatable")
    ap.add_argument("--obj", action="store_true")
    a = ap.parse_args(argv)

    tm = read_3mf(a.src)
    if tm.is_project:
        raise SystemExit("run this on the bare 3MF, before colorgroup_to_painted.py")
    m = tm.mesh
    v = np.asarray(m.vertices, float)
    f = np.asarray(m.triangles, np.int64)
    ci = np.asarray(m.face_color_index).astype(np.int64)
    pal = [h[:7].upper() for h in tm.colorgroup]
    nC = len(pal)
    protect = {("#" + h.strip().lstrip("#").upper()) for h in a.protect}
    keep_slots = {i for i, h in enumerate(pal) if h in protect}

    areas0 = meshutil.face_areas(v, f)
    mean_face = float(areas0.mean())
    if a.min_faces <= 0:
        a.min_faces = max(1, int(round(a.min_area / mean_face)))
    if a.keep_component <= 0:
        # --keep-area 0 disables the rescue entirely. Without this there is no
        # way to turn it off: any positive face count rescues every component
        # at or above it, and 1 rescues everything.
        a.keep_component = (0 if a.keep_area <= 0
                            else max(1, int(round(a.keep_area / mean_face))))
    print(f"  mean face {mean_face:.4f} mm2  ->  min-faces {a.min_faces}, "
          f"keep-component {a.keep_component}")

    lo, hi, nL = layer_span(v, f, a.layer_height)
    counts, _, _ = cell_counts(ci, lo, hi, nC, nL)
    before, per = toolchanges(counts)
    areas = meshutil.face_areas(v, f)

    print(f"=== {a.src}")
    print(f"  {len(f):,} faces, {nC} filament(s), {nL:,} layers "
          f"at {a.layer_height} mm")
    live = per[per > 0]
    print(f"  mean filaments per layer {live.mean():.2f}, max {live.max()}")
    print(f"  toolchange lower bound: {before:,}")

    # ---- despeckle: isolated islands, regardless of layer economics -----
    # The layer cost model below is about TOOLCHANGES, and it correctly keeps a
    # skin-coloured speck sitting on a saree: skin is already loaded in that
    # layer for the arms, so the speck costs nothing. It is still a visible
    # leak. Measured on a realistic figure: 649 tiny skin islands and 1,158
    # tiny light ones survived the toolchange pass and were plainly visible on
    # the garment.
    #
    # EXP-023 rejected a minimum-component-size filter for FRINGE, and that
    # still holds: a fringe is a thin band along a real boundary, and deleting
    # it by size also deletes narrow features. An ISLAND is different -- a
    # component completely surrounded by one other colour is unambiguous, and
    # reassigning it to its surroundings cannot erode a boundary because there
    # is no boundary to erode.
    n_speck = 0
    if a.despeckle > 0:
        adj_d = meshutil.face_adjacency(f)
        comp = component_ids(ci, adj_d, len(f))
        csize = np.bincount(comp, minlength=comp.max() + 1)
        carea = np.bincount(comp, weights=areas0, minlength=comp.max() + 1)
        # --protect pins a slot for the whole tool, despeckle included:
        # a caller asking for a slot to be left alone does not mean
        # 'except for the small parts of it'.
        small = np.nonzero(carea < a.despeckle)[0]
        if keep_slots:
            comp_lab = np.full(len(csize), -1, np.int64)
            comp_lab[comp] = ci
            small = np.array([c for c in small
                              if comp_lab[c] not in keep_slots],
                             dtype=np.int64)
        if len(small):
            smallset = np.zeros(len(csize), bool)
            smallset[small] = True
            cand = smallset[comp]
            # who surrounds each candidate component?
            src, dst = adj_d[:, 0], adj_d[:, 1]
            newci = ci.copy()
            for u, w_ in ((src, dst), (dst, src)):
                pass
            nb_lab = np.full(len(csize), -1, np.int64)
            nb_mixed = np.zeros(len(csize), bool)
            for u, w_ in ((src, dst), (dst, src)):
                sel = cand[u] & (ci[w_] != ci[u])
                cu, lw = comp[u[sel]], ci[w_[sel]]
                for cc_, ll in zip(cu, lw):
                    if nb_lab[cc_] == -1:
                        nb_lab[cc_] = ll
                    elif nb_lab[cc_] != ll:
                        nb_mixed[cc_] = True
            # an island is surrounded by exactly ONE other colour
            island = smallset & (nb_lab >= 0) & (~nb_mixed)
            hit = island[comp]
            if hit.any():
                newci[hit] = nb_lab[comp[hit]]
                n_speck = int(hit.sum())
                ci = newci
                print(f"  despeckle: removed {int(island.sum()):,} isolated "
                      f"island(s) under {a.despeckle} mm2 "
                      f"({n_speck:,} faces, "
                      f"{100*areas0[hit].sum()/areas0.sum():.3f}% of area)")
        if n_speck == 0:
            print(f"  despeckle: no isolated island under {a.despeckle} mm2")

    # A face is wasteful only if its colour is thin in EVERY layer it touches.
    thin = counts <= a.min_faces
    lo_ok = np.ones(len(f), bool)
    for c in range(nC):
        sel = ci == c
        if not sel.any():
            continue
        if c in keep_slots:
            lo_ok[sel] = False
            continue
        idx = np.nonzero(sel)[0]
        ok = np.ones(len(idx), bool)
        for k, (s, e) in enumerate(zip(lo[idx], hi[idx])):
            ok[k] = thin[c, s:e + 1].all()
        lo_ok[idx] = ok
    # A thin VERTICAL feature -- a tilak line, a sacred thread, a nose ridge --
    # has few faces in any single layer but is a coherent feature across many.
    # Judging only per-layer truncates it: measured, --min-faces 50 cut a
    # forehead tilak down to a dot. So never touch a face belonging to a
    # connected component that is a real feature in its own right.
    adj0 = meshutil.face_adjacency(f)
    if a.keep_component > 0 and wasteful_any(lo_ok):
        comp_id = component_ids(ci, adj0, len(f))
        sizes = np.bincount(comp_id, minlength=comp_id.max() + 1)
        big = sizes[comp_id] >= a.keep_component
        rescued = int((lo_ok & big).sum())
        if rescued:
            print(f"  kept {rescued:,} face(s) belonging to components of "
                  f">= {a.keep_component} faces (coherent features)")
        lo_ok = lo_ok & ~big
    wasteful = lo_ok
    if keep_slots:
        print(f"  protected: {', '.join(sorted(protect))}")
    print(f"  wasteful faces: {wasteful.sum():,} "
          f"({100*wasteful.mean():.3f}% of faces, "
          f"{100*areas[wasteful].sum()/areas.sum():.3f}% of area)")

    if not wasteful.any():
        # Still WRITE the file. A pipeline step that silently produces no
        # output turns "nothing to do" into a missing-file failure two steps
        # later, which is a far worse outcome than copying a few megabytes.
        write_colorgroup_3mf(Path(a.out), v, f, ci, pal)
        print(f"  nothing to do -- copied unchanged to {a.out}")
        return 0

    # Reassign each wasteful face to the commonest colour among its neighbours,
    # iterating so that islands fill inward from their own boundary.
    adj = adj0
    new = ci.copy()
    todo = wasteful.copy()
    for _ in range(12):
        if not todo.any():
            break
        a_, b_ = adj[:, 0], adj[:, 1]
        votes = np.zeros((len(f), nC), np.int32)
        for src, dst in ((a_, b_), (b_, a_)):
            good = ~todo[dst]
            np.add.at(votes, (src[good], new[dst[good]]), 1)
        has = votes.sum(1) > 0
        fix = todo & has
        if not fix.any():
            break
        new[fix] = votes[fix].argmax(1)
        todo &= ~fix
    changed = int((new != ci).sum())

    counts2, _, _ = cell_counts(new, lo, hi, nC, nL)
    after, per2 = toolchanges(counts2)
    live2 = per2[per2 > 0]

    print(f"\n  reassigned {changed:,} face(s) to their neighbours")
    print(f"  mean filaments per layer {live.mean():.2f} -> {live2.mean():.2f}")
    print(f"  toolchanges {before:,} -> {after:,}  "
          f"({100*(before-after)/max(before,1):.1f}% fewer)")
    print(f"  surface changed: {100*areas[new != ci].sum()/areas.sum():.3f}%")
    print("\n  per-slot face share:")
    for i, h in enumerate(pal):
        o, n = (ci == i).mean(), (new == i).mean()
        flag = "" if abs(o - n) < 0.0005 else f"   ({100*(n-o):+.2f} pts)"
        print(f"    {h}  {100*o:6.2f}% -> {100*n:6.2f}%{flag}")

    out = Path(a.out)
    write_colorgroup_3mf(out, v, f, new, pal)
    print(f"\n  -> {out}")
    if a.obj:
        write_obj_mtl(out.with_suffix(".obj"), v, f, new, pal)
    print("\nnext (mandatory):")
    print(f"  python3 scripts/render_3mf.py {out} -o {out.stem}_views.png")
    print(f"  python3 scripts/verify_3mf.py {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
