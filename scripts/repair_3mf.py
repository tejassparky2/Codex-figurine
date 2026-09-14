#!/usr/bin/env python3
"""Repair the mesh faults a slicer actually complains about, keeping colour.

    python scripts/repair_3mf.py <colored>.3mf [-o <out>.3mf]

Bambu / Orca report three different things and they are NOT equally important:

  * "reversed faces detected"  -- ERROR. Triangle winding disagrees between
    neighbours, so normals point inconsistently. It really does affect
    rendering and slicing. This tool fixes it.
  * "N non-manifold edges"     -- ERROR. Usually duplicate or degenerate
    triangles. This tool removes those.
  * "N open edges"             -- INFO. Sub-nozzle pinholes. EXP-026 measured
    these at orders of magnitude below a 0.4 mm nozzle and concluded chasing
    them never improved a PRINT -- which is still true. But the slicer puts a
    "(Repair)" link next to the Info line, and a client handed such a file will
    click it. So this tool closes the loops too: cheap, and it removes the
    prompt. Pass --keep-open to leave them.

Colour is preserved exactly: a triangle's colour is an index, and flipping a
triangle only swaps two of its vertex indices, so the index rides along. Faces
that are deleted take their colour entry with them. The tool asserts the
face/colour arrays stay in step.

Works on the bare `<m:colorgroup>` 3MF that Stage 4 emits. Run it BEFORE
`colorgroup_to_painted.py`, so the Bambu project is built from a clean mesh.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from mesh3mf import read_3mf, write_colorgroup_3mf  # noqa: E402


def signed_volume(v: np.ndarray, f: np.ndarray) -> float:
    a, b, c = v[f[:, 0]], v[f[:, 1]], v[f[:, 2]]
    return float(np.einsum("ij,ij->i", a, np.cross(b, c)).sum() / 6.0)


def drop_bad_faces(v, f, ci):
    """Degenerate and duplicate triangles -- the usual non-manifold culprits."""
    keep = ~((f[:, 0] == f[:, 1]) | (f[:, 1] == f[:, 2]) | (f[:, 0] == f[:, 2]))
    n_degen = int((~keep).sum())

    a, b, c = v[f[:, 0]], v[f[:, 1]], v[f[:, 2]]
    area = 0.5 * np.linalg.norm(np.cross(b - a, c - a), axis=1)
    zero = (area <= 0.0) & keep
    n_zero = int(zero.sum())
    keep &= ~zero

    f2, ci2 = f[keep], (ci[keep] if ci is not None else None)
    key = np.sort(f2, axis=1)
    _, first = np.unique(key, axis=0, return_index=True)
    dedup = np.zeros(len(f2), bool)
    dedup[first] = True
    n_dup = int((~dedup).sum())

    return (f2[dedup], (ci2[dedup] if ci2 is not None else None),
            n_degen, n_zero, n_dup)


def drop_nonmanifold(v, f, ci):
    """Delete the surplus faces on edges shared by more than two triangles.

    An edge with 3+ faces is a hard error in the slicer and there is no winding
    that makes it consistent. Keeping two faces per edge turns the error into a
    couple of extra OPEN edges, which is only an Info and is auto-repaired on
    import. Error -> Info is the trade worth making; the faces involved are a
    handful out of hundreds of thousands.
    """
    e = np.concatenate([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]])
    face_of = np.tile(np.arange(len(f)), 3)
    key = np.sort(e, axis=1)
    _, inv = np.unique(key, axis=0, return_inverse=True)
    order = np.argsort(inv, kind="stable")
    inv_s, face_s = inv[order], face_of[order]
    starts = np.searchsorted(inv_s, np.arange(inv_s[-1] + 1), side="left")
    ends = np.searchsorted(inv_s, np.arange(inv_s[-1] + 1), side="right")

    doomed = set()
    for lo, hi in zip(starts[(ends - starts) > 2], ends[(ends - starts) > 2]):
        for fi in face_s[lo + 2:hi]:             # keep the first two
            doomed.add(int(fi))
    if not doomed:
        return f, ci, 0
    keep = np.ones(len(f), bool)
    keep[list(doomed)] = False
    return f[keep], (ci[keep] if ci is not None else None), len(doomed)


def close_holes(v, f, ci):
    """Fill boundary loops with fans so nothing is left open.

    EXP-026 says sub-nozzle pinholes are not worth chasing, and that is still
    true of the PRINT -- Bambu auto-repairs them on import. But it also reports
    them, and an "Info: N open edges (Repair)" line on a file you hand a client
    invites them to click Repair on a file that does not need it. Closing a
    handful of 3-4 edge loops is cheap and removes the prompt entirely.

    Each new triangle inherits the colour of the face that owned its boundary
    edge, so the patch is never a different colour from what surrounds it.
    """
    e = np.concatenate([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]])
    owner = np.tile(np.arange(len(f)), 3)
    key = np.sort(e, axis=1)
    _, inv, cnt = np.unique(key, axis=0, return_inverse=True, return_counts=True)
    bnd = cnt[inv] == 1
    if not bnd.any():
        return v, f, ci, 0, 0

    # directed boundary edges, as the owning face traverses them
    be = e[bnd]
    bo = owner[bnd]
    nxt = {}
    own = {}
    for (a, b), o in zip(be, bo):
        nxt[int(a)] = int(b)
        own[int(a)] = int(o)

    existing = set()
    for tri in f:
        a_, b_, c_ = int(tri[0]), int(tri[1]), int(tri[2])
        for u, w_ in ((a_, b_), (b_, c_), (c_, a_)):
            existing.add((u, w_) if u < w_ else (w_, u))

    new_faces, new_ci = [], []
    v_out = list(v)
    seen = set()
    loops = 0
    for start in list(nxt):
        if start in seen:
            continue
        loop, cur = [], start
        while cur in nxt and cur not in seen:
            seen.add(cur)
            loop.append(cur)
            cur = nxt[cur]
            if cur == start:
                break
        if len(loop) < 3:
            continue
        # A fan chord that already exists elsewhere in the mesh would create an
        # edge with three faces -- a hard ERROR, worse than the open edge being
        # fixed. A loop has one valid fan per apex, so try each apex and take
        # the first whose chords are all new; only give up if none is.
        n = len(loop)
        apex = None
        for r in range(n):
            rot = loop[r:] + loop[:r]
            chords = [(rot[0], rot[k]) for k in range(2, n - 1)]
            if not any((min(u, w_), max(u, w_)) in existing for u, w_ in chords):
                apex = rot
                break
        if apex is None:
            # Every diagonal of this loop already exists elsewhere in the mesh
            # (common on a 4-loop whose two diagonals are both real edges), so
            # no fan can close it. Add a vertex at the loop centroid and fan to
            # that instead: brand-new edges, so it cannot go non-manifold.
            centre = len(v_out)
            v_out.append(v[loop].mean(axis=0))
            src = own.get(loop[0], 0)
            for k in range(len(loop)):
                a_, b_ = loop[k], loop[(k + 1) % len(loop)]
                new_faces.append([centre, a_, b_])
                if ci is not None:
                    new_ci.append(ci[src])
            loops += 1
            continue
        loops += 1
        src = own.get(apex[0], own.get(loop[0], 0))
        # fan, wound opposite to the boundary so the patch faces outward
        for k in range(1, n - 1):
            new_faces.append([apex[0], apex[k + 1], apex[k]])
            existing.add((min(apex[0], apex[k + 1]), max(apex[0], apex[k + 1])))
            if ci is not None:
                new_ci.append(ci[src])
    if not new_faces:
        return v, f, ci, 0, 0
    f2 = np.vstack([f, np.array(new_faces, np.int64)])
    ci2 = (None if ci is None
           else np.concatenate([ci, np.array(new_ci, ci.dtype)]))
    return np.asarray(v_out, float), f2, ci2, len(new_faces), loops


def orient(v, f):
    """Make triangle winding consistent, per connected component.

    Propagates orientation across shared edges: if two triangles traverse their
    shared edge in the SAME direction, one of them is wound backwards.
    """
    m = len(f)
    e = np.concatenate([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]])
    face_of = np.tile(np.arange(m), 3)
    forward = e[:, 0] < e[:, 1]                   # direction of traversal
    key = np.sort(e, axis=1)

    _, inv = np.unique(key, axis=0, return_inverse=True)
    order = np.argsort(inv, kind="stable")
    inv_s, face_s, fwd_s = inv[order], face_of[order], forward[order]
    starts = np.searchsorted(inv_s, np.arange(inv_s[-1] + 1), side="left")
    ends = np.searchsorted(inv_s, np.arange(inv_s[-1] + 1), side="right")

    pair = (ends - starts) == 2                   # manifold edges only
    n_nonmanifold = int(((ends - starts) > 2).sum())
    s = starts[pair]
    fa, fb = face_s[s], face_s[s + 1]
    same = fwd_s[s] == fwd_s[s + 1]               # same direction -> disagree

    # adjacency in CSR form
    src = np.concatenate([fa, fb])
    dst = np.concatenate([fb, fa])
    par = np.concatenate([same, same]).astype(np.int8)
    o2 = np.argsort(src, kind="stable")
    src_s, dst_s, par_s = src[o2], dst[o2], par[o2]
    deg = np.bincount(src_s, minlength=m)
    off = np.concatenate([[0], np.cumsum(deg)])

    flip = np.full(m, -1, np.int8)
    conflicts = 0
    comp = np.full(m, -1, np.int32)
    ncomp = 0
    stack = []
    for root in range(m):
        if flip[root] != -1:
            continue
        flip[root] = 0
        comp[root] = ncomp
        stack.append(root)
        while stack:
            cur = stack.pop()
            lo, hi = off[cur], off[cur + 1]
            for k in range(lo, hi):
                nb = dst_s[k]
                want = flip[cur] ^ par_s[k]
                if flip[nb] == -1:
                    flip[nb] = want
                    comp[nb] = ncomp
                    stack.append(nb)
                elif flip[nb] != want:
                    conflicts += 1
        ncomp += 1

    out = f.copy()
    sel = flip == 1
    out[sel] = out[sel][:, [0, 2, 1]]
    return out, int(sel.sum()), n_nonmanifold, conflicts, comp, ncomp


def boundary_edges(f):
    e = np.concatenate([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]])
    key = np.sort(e, axis=1)
    _, cnt = np.unique(key, axis=0, return_counts=True)
    return int((cnt == 1).sum()), int((cnt > 2).sum())


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("src")
    ap.add_argument("-o", "--out", help="default: <src>_repaired.3mf")
    ap.add_argument("--keep-open", action="store_true",
                    help="leave boundary loops open instead of filling them")
    ap.add_argument("--keep-inward", action="store_true",
                    help="do not flip components whose volume comes out negative")
    a = ap.parse_args(argv)

    src = Path(a.src)
    out = Path(a.out) if a.out else src.with_name(src.stem + "_repaired.3mf")

    tm = read_3mf(src)
    if tm.is_project:
        raise SystemExit(
            "this is a Bambu project, not a bare 3MF.\n"
            "Repair the bare coloured 3MF first, THEN run "
            "colorgroup_to_painted.py on the repaired file.")
    m = tm.mesh
    v, f = np.asarray(m.vertices, float), np.asarray(m.triangles, np.int64)
    ci = None if m.face_color_index is None else np.asarray(m.face_color_index)
    pal = list(tm.colorgroup) or ["#CCCCCCFF"]

    print(f"=== {src}")
    ob, onm = boundary_edges(f)
    print(f"  in : {len(v):,} vertices, {len(f):,} faces")
    print(f"       open edges {ob}, non-manifold edges {onm}")

    f, ci, n_degen, n_zero, n_dup = drop_bad_faces(v, f, ci)
    if n_degen or n_zero or n_dup:
        print(f"  removed: {n_degen} degenerate, {n_zero} zero-area, "
              f"{n_dup} duplicate face(s)")
    else:
        print("  removed: nothing -- no degenerate or duplicate faces")

    f, ci, n_nm_dropped = drop_nonmanifold(v, f, ci)
    if n_nm_dropped:
        print(f"  removed: {n_nm_dropped} surplus face(s) on non-manifold edges "
              f"(turns a slicer ERROR into a few open edges)")

    f, n_flip, nm, conflicts, comp, ncomp = orient(v, f)
    print(f"  winding: flipped {n_flip:,} face(s) to agree with their "
          f"neighbours  ({ncomp} shell(s))")
    if conflicts:
        print(f"  !! {conflicts} edge(s) could not be made consistent -- the "
              f"surface is locally non-orientable there")
    if nm:
        print(f"  !! {nm} edge(s) still shared by >2 faces")

    if not a.keep_inward:
        flipped_shells = 0
        for c in range(ncomp):
            sel = comp == c
            if signed_volume(v, f[sel]) < 0:
                idx = np.nonzero(sel)[0]
                f[idx] = f[idx][:, [0, 2, 1]]
                flipped_shells += 1
        if flipped_shells:
            print(f"  volume : flipped {flipped_shells} shell(s) that were "
                  f"inside-out")

    if not a.keep_open:
        v, f, ci, n_fill, n_loops = close_holes(v, f, ci)
        if n_fill:
            print(f"  closed  : {n_loops} boundary loop(s) with {n_fill} new "
                  f"face(s), inheriting the neighbouring colour")
            # The patch faces were created after the winding pass, so they have
            # never been oriented against their neighbours. Re-run it, or the
            # slicer reports "reversed faces detected" on the new triangles --
            # trading the open-edge Info for an ERROR.
            f, n_flip2, _, _, comp, ncomp = orient(v, f)
            print(f"  winding: re-checked after filling, flipped "
                  f"{n_flip2:,} of the new face(s)")
            if not a.keep_inward:
                for c in range(ncomp):
                    sel = comp == c
                    if signed_volume(v, f[sel]) < 0:
                        idx = np.nonzero(sel)[0]
                        f[idx] = f[idx][:, [0, 2, 1]]

    nb, nnm = boundary_edges(f)
    print(f"  out: {len(v):,} vertices, {len(f):,} faces")
    print(f"       open edges {nb}, non-manifold edges {nnm}")
    if nb:
        print(f"       {nb} open edge(s) remain -- these did not form closed "
              f"loops, so there was nothing to fill.")
    else:
        print("       watertight: the slicer has nothing left to report.")

    assert ci is None or len(ci) == len(f), "face/colour arrays fell out of step"
    write_colorgroup_3mf(out, v, f, ci, [h[:7] for h in pal])
    print(f"\n  -> {out}")
    print("\nnext (mandatory):")
    print(f"  python3 scripts/render_3mf.py {out} -o {out.with_suffix('')}_views.png")
    print(f"  python3 scripts/verify_3mf.py {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
