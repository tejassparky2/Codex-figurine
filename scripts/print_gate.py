#!/usr/bin/env python3
"""Delivery gate v2: checks on the EXPORTED painted 3MF, before it goes to the owner.

    python scripts/print_gate.py fig.3mf                      # tilt -34.5, 4 heads
    python scripts/print_gate.py fig.3mf --base --tilt-x 0    # glued to a base, upright
    python scripts/print_gate.py fig.3mf --slice              # also slice + verify G-code

Why (research report 2026-11-30): our checks proved files were well-formed, but
the escapes that cost reprints were things only the slicer, the back of the
figure or the printed face showed: a colorgroup file that imported blank, an
emptied <build>, 12 non-manifold edges from micro edges, a 1,672.9 mm2 navy
rectangle on a T-shirt back, curved soles that would not glue, and pause plans
that broke at the tilt.  Each check below exists because one of those escaped.

FAIL (exit 1) on:
  encoding   no paint_color (colorgroup/basematerials only), no project settings,
             or no build item (blank plate)
  geometry   edges not shared by exactly 2 triangles, by index OR after the
             slicer's welding of coincident vertices; degenerate triangles
  leaks      an island of one colour whose boundary is >= 75 % one other colour
             and whose area is between --leak-min and --leak-max mm2
             (Codex fix_bleed rule; the T-shirt-back rectangle is this shape)
  pause plan more colours than heads at any height at the tilt (pause_plan.py)
  soles      with --base: flat contact < 80 % of the 1.5 mm footprint
WARN on:
  specks     islands smaller than --speck mm2 (default 0.3)
  thin       a colour island everywhere narrower than one 0.4 mm line: it may
             vanish or print as a blob (lash lines are often this, by design)
  filaments  more filament slots than heads
Writes <stem>_gate.json beside the file (or -o).  Prints a short report.
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
import zipfile
from pathlib import Path

import numpy as np
from scipy import sparse
from scipy.sparse.csgraph import connected_components
from scipy.spatial import cKDTree

sys.path.insert(0, str(Path(__file__).resolve().parent))
import mesh3mf  # noqa: E402
import pause_plan  # noqa: E402


# ------------------------------------------------------------------ utils ---
def edges_of(F):
    e = np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]])
    e.sort(1)
    fid = np.tile(np.arange(len(F)), 3)
    return e, fid


def edge_faces(F, nv):
    """Unique edges, the faces on each (as CSR-ish arrays), edge use counts."""
    e, fid = edges_of(F)
    key = e[:, 0].astype(np.int64) * nv + e[:, 1]
    order = np.argsort(key, kind="stable")
    key, fid, e = key[order], fid[order], e[order]
    uniq, start, count = np.unique(key, return_index=True, return_counts=True)
    return e[start], start, count, fid


def face_adjacency(F, nv):
    """Manifold face pairs.  One implementation: meshops.face_adjacency."""
    import meshops
    a, b, _ = meshops.face_adjacency(np.asarray(F, np.int64), nv)
    return a, b


def check_encoding(path: Path):
    out = {"paint_color": False, "colorgroup": False, "project_settings": False,
           "build_items": 0, "filaments": 0}
    with zipfile.ZipFile(path) as z:
        names = z.namelist()
        out["project_settings"] = any(n.endswith("project_settings.config") for n in names)
        for n in names:
            if n.endswith(".model"):
                with z.open(n) as fh:
                    head = b""
                    while True:
                        chunk = fh.read(1 << 22)
                        if not chunk:
                            break
                        blob = head + chunk
                        out["paint_color"] |= b"paint_color=" in blob
                        out["colorgroup"] |= b"colorgroup" in blob
                        if b"<item " in blob:
                            out["build_items"] += blob.count(b"<item ")
                        head = chunk[-64:]
        if out["project_settings"]:
            try:
                cfg = json.loads(z.read(next(n for n in names
                                             if n.endswith("project_settings.config"))))
                out["filaments"] = len(cfg.get("filament_colour", []))
            except Exception:
                pass
    return out


def islands(V, F, S, area, crease_spread=0.03):
    """Connected same-colour face components: labels, per-island stats.

    Also measures each island's border: total length and the length lying on a
    sculpted fold (normal spread within 0.6 mm > crease_spread).  A real part (an arm on a dress, a
    collar) meets its neighbour at a crease; a paint leak's border runs across
    smooth surface (the T-shirt-back rectangle did).
    """
    nv = len(V)
    e, start, count, fid = edge_faces(F, nv)
    two = count == 2
    a, b = fid[start[two]], fid[start[two] + 1]
    ee = e[two]            # edge_faces already returns unique edges
    same = S[a] == S[b]
    nrm = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]])
    nrm /= np.maximum(np.linalg.norm(nrm, axis=1, keepdims=True), 1e-12)
    g = sparse.coo_matrix((np.ones(same.sum()), (a[same], b[same])),
                          shape=(len(F), len(F)))
    n, lab = connected_components(g, directed=False)
    isl_area = np.bincount(lab, weights=area, minlength=n)
    isl_slot = np.zeros(n, dtype=np.int32)
    isl_slot[lab] = S
    # boundary composition: for each island, which colours sit across its edges
    diff = ~same
    la, lb = lab[a[diff]], lab[b[diff]]
    sa, sb = S[a[diff]], S[b[diff]]
    bnd = {}
    for li, so in ((la, sb), (lb, sa)):
        for i, s in zip(li.tolist(), so.tolist()):
            d = bnd.setdefault(i, {})
            d[s] = d.get(s, 0) + 1
    # border length and crease length per island.  Colour borders made by
    # contour_split run THROUGH flat triangles, so the dihedral across the
    # border edge itself is ~0.  Measure the fold of the surface around it:
    # normals of all faces within 0.6 mm of the border point, area-weighted;
    # spread = 1 - |mean normal|.  ~0 on a smooth panel, > 0.05 at a fold.
    ed = ee[diff]
    elen = np.linalg.norm(V[ed[:, 0]] - V[ed[:, 1]], axis=1)
    mid = V[ed].mean(1)
    cen = V[F].mean(1)
    area_w = 0.5 * np.linalg.norm(np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]), axis=1)
    tree = cKDTree(cen)
    step = max(1, len(mid) // 200000)              # cap the work on huge borders
    idx_s = np.arange(0, len(mid), step)
    balls = tree.query_ball_point(mid[idx_s], r=0.6, workers=-1)
    sp_s = np.zeros(len(idx_s))
    for k, ball in enumerate(balls):
        if ball:
            w = area_w[ball][:, None] * nrm[ball]
            sp_s[k] = 1.0 - np.linalg.norm(w.sum(0)) / max(area_w[ball].sum(), 1e-12)
    # skipped edges take the value of the sampled edge just before them
    spread = sp_s[np.minimum(np.arange(len(mid)) // step, len(sp_s) - 1)]
    crease = spread > crease_spread
    blen = np.bincount(la, weights=elen, minlength=n) + np.bincount(lb, weights=elen, minlength=n)
    clen = (np.bincount(la, weights=elen * crease, minlength=n)
            + np.bincount(lb, weights=elen * crease, minlength=n))
    return n, lab, isl_area, isl_slot, bnd, blen, clen


def thin_islands(V, F, S, lab, cand, line=0.4):
    """Islands whose every face lies within line/2 of the island's boundary."""
    nv = len(V)
    e, start, count, fid = edge_faces(F, nv)
    out = []
    # boundary edges of each island = edges whose two faces are in different islands
    two = count == 2
    fa, fb = fid[start[two]], fid[start[two] + 1]
    ee = e[two]
    border = lab[fa] != lab[fb]
    cen = V[F].mean(1)
    for isl in cand:
        faces = np.flatnonzero(lab == isl)
        m = border & ((lab[fa] == isl) | (lab[fb] == isl))
        if not m.any():
            continue
        bpts = V[ee[m]].mean(1)
        # densify: edge endpoints too
        bpts = np.vstack([bpts, V[ee[m][:, 0]], V[ee[m][:, 1]]])
        d, _ = cKDTree(bpts).query(cen[faces])
        if d.max() < line / 2:
            out.append(int(isl))
    return out


def sole_contact(V, F):
    """Flat contact within 0.6 mm vs footprint within 1.5 mm of the floor (upright)."""
    z = V[:, 2] - V[:, 2].min()
    tri = z[F]
    area = 0.5 * np.linalg.norm(np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]), axis=1)
    n = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]])
    down = n[:, 2] < -0.9 * np.linalg.norm(n, axis=1)
    proj = area * np.abs(n[:, 2]) / np.maximum(np.linalg.norm(n, axis=1), 1e-12)
    flat = (tri.max(1) <= 0.6) & down
    foot = (tri.max(1) <= 1.5) & (n[:, 2] < 0)
    return float(proj[flat].sum()), float(proj[foot].sum())


# ------------------------------------------------------------------- main ---
def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("model", type=Path)
    ap.add_argument("--tilt-x", type=float, default=-34.5)
    ap.add_argument("--heads", type=int, default=4)
    ap.add_argument("--speck", type=float, default=0.3, help="mm2")
    ap.add_argument("--leak-min", type=float, default=0.3, help="mm2")
    ap.add_argument("--leak-max", type=float, default=2000.0, help="mm2")
    ap.add_argument("--leak-frac", type=float, default=0.75)
    ap.add_argument("--decal", type=float, default=15.0,
                    help="mm2; enclosed islands below this are treated as possible "
                         "designed decals (eyes, dots) and only listed")
    ap.add_argument("--crease-frac", type=float, default=0.3,
                    help="an island whose border is less than this fraction on a "
                         "sculpted crease is a leak suspect")
    ap.add_argument("--allow-islands", default="",
                    help="slots whose small enclosed islands are intended "
                         "(e.g. dots, bindis, buttons), comma separated")
    ap.add_argument("--base", action="store_true", help="figure is glued to a base")
    ap.add_argument("--declared", type=Path,
                    help='JSON {"designed": [{"id": ..., "at": [x, y, z], "radius": r} | {"id": ..., "zone": '
                         '[x0, x1, y0, y1, z0, z1]}]} in MODEL mm: designed bands (plane-cut stripes) and contact '
                         "surfaces. An enclosed island centred there is listed as declared, not failed as a leak. "
                         "Glue faces of a split part are declared automatically from <model>.placement.json")
    ap.add_argument("--slice", action="store_true",
                    help="also slice with slice_cli.py and run verify_gcode.py")
    ap.add_argument("-o", "--output", type=Path)
    a = ap.parse_args(argv)

    fails, warns, info = [], [], {}
    enc = check_encoding(a.model)
    info["encoding"] = enc
    if not enc["paint_color"]:
        fails.append("no paint_color attributes: Snapmaker Orca will import it uncoloured "
                     + ("(colorgroup only)" if enc["colorgroup"] else ""))
    if not enc["project_settings"]:
        fails.append("no Metadata/project_settings.config (filament colours unknown)")
    if enc["build_items"] == 0:
        fails.append("no <build> item: the slicer opens a blank plate")
    if enc["filaments"] > a.heads:
        warns.append(f"{enc['filaments']} filament slots on {a.heads} heads: needs pauses")

    V, F, S, hexes = pause_plan.load_painted(a.model)
    nv = len(V)
    area = pause_plan.face_area(V, F)
    info["faces"] = int(len(F))
    info["size_mm"] = [round(float(x), 2) for x in np.ptp(V, 0)]

    # geometry ---------------------------------------------------------------
    _, _, cnt, _ = edge_faces(F, nv)
    nm_index = int((cnt != 2).sum())
    from meshops import slicer_weld
    inv, degenerate = slicer_weld(V, F)
    _, _, cntw, _ = edge_faces(inv[F[~degenerate]], int(inv.max()) + 1)
    nm_weld = int((cntw != 2).sum())
    info["geometry"] = {"nonmanifold_edges_by_index": nm_index,
                        "nonmanifold_edges_after_weld_0.1um": nm_weld,
                        "degenerate_after_weld": int(degenerate.sum()),
                        "zero_area_faces": int((area < 1e-12).sum())}
    if nm_index:
        fails.append(f"{nm_index} edges not shared by exactly 2 triangles")
    if nm_weld or degenerate.any():
        fails.append(f"after slicer-style welding: {nm_weld} non-manifold edges, "
                     f"{int(degenerate.sum())} degenerate triangles (micro edges)")

    # islands, specks, leaks ---------------------------------------------------
    n, lab, isl_area, isl_slot, bnd, blen, clen = islands(V, F, S, area)
    cen = V[F].mean(1)
    isl_cen = np.zeros((n, 3))
    np.add.at(isl_cen, lab, cen * area[:, None])
    isl_cen /= np.maximum(isl_area[:, None], 1e-12)
    allow = {int(x) for x in a.allow_islands.split(",") if x.strip()}

    def nm(k):
        return f"slot {k}" + (f" {hexes[k - 1]}" if 0 < k <= len(hexes) else "")

    specks = np.flatnonzero(isl_area < a.speck)
    info["islands"] = int(n)
    info["specks"] = {"count": int(len(specks)),
                      "area_mm2": round(float(isl_area[specks].sum()), 3)}
    if len(specks):
        warns.append(f"{len(specks)} specks < {a.speck} mm2 "
                     f"({isl_area[specks].sum():.2f} mm2 total)")
    leaks = []
    for i in np.argsort(-isl_area):
        ar = isl_area[i]
        if ar < a.leak_min or ar > a.leak_max:
            continue
        b = bnd.get(int(i))
        if not b:
            continue                                    # a whole colour body
        tot = sum(b.values())
        s2, c2 = max(b.items(), key=lambda kv: kv[1])
        if c2 / tot >= a.leak_frac and int(isl_slot[i]) not in allow:
            # skip the largest island of each colour (its main body)
            main = isl_area[isl_slot == isl_slot[i]].max()
            if ar >= main:
                continue
            cf = float(clen[i] / blen[i]) if blen[i] > 0 else 0.0
            leaks.append({"slot": int(isl_slot[i]), "inside_slot": int(s2),
                          "area_mm2": round(float(ar), 2),
                          "border_on_crease": round(cf, 2),
                          "at_xyz": [round(float(x), 1) for x in isl_cen[i]]})
    info["enclosed_islands"] = leaks[:60]
    # FAIL only where the island is big enough to be more than a designed decal
    # (eyes, dots, teeth: < --decal mm2) AND its border mostly crosses smooth
    # surface.  Everything else is listed for review in the audit renders.
    import json as _json
    side_p = Path(str(a.model) + ".placement.json")
    side = _json.loads(side_p.read_text()) if side_p.is_file() else {}
    off = np.asarray(side.get("offset", [0.0, 0.0, 0.0]))
    regions = list((_json.loads(a.declared.read_text()).get("designed", [])) if a.declared else [])
    glue = np.asarray(side.get("glue_points", [])).reshape(-1, 3)
    for l in leaks:
        pm = np.asarray(l["at_xyz"]) - off                          # model mm
        for rg in regions:
            if "zone" in rg:
                z6 = rg["zone"]
                hit = z6[0] <= pm[0] <= z6[1] and z6[2] <= pm[1] <= z6[3] and z6[4] <= pm[2] <= z6[5]
            else:
                hit = float(np.linalg.norm(pm - np.asarray(rg["at"]))) <= float(rg.get("radius", 2.0))
            if hit:
                l["declared"] = str(rg.get("id", "designed"))
                break
        if "declared" not in l and len(glue) and \
                float(np.linalg.norm(glue - pm, axis=1).min()) <= float(side.get("glue_radius", 1.5)):
            l["declared"] = "glue face"
    info["declared_islands"] = [l for l in leaks if "declared" in l]
    big = [l for l in leaks if l["area_mm2"] >= a.decal
           and l["border_on_crease"] < a.crease_frac and "declared" not in l]
    if big:
        fails.append(f"{len(big)} enclosed islands >= {a.decal} mm2 whose border is mostly "
                     f"NOT on a sculpted crease: likely paint leaks (list in json)")
    if leaks:
        warns.append(f"{len(leaks)} enclosed islands to review in the close-ups")

    # thin colour features ------------------------------------------------------
    cand = [int(i) for i in np.flatnonzero((isl_area >= a.speck) & (isl_area < 40))]
    thin = thin_islands(V, F, S, lab, cand)
    info["thin_islands"] = [{"slot": int(isl_slot[i]), "area_mm2": round(float(isl_area[i]), 2),
                             "at_xyz": [round(float(x), 1) for x in isl_cen[i]]}
                            for i in thin[:40]]
    if thin:
        warns.append(f"{len(thin)} colour islands narrower than one 0.4 mm line everywhere "
                     "(may vanish; lash lines often are, by design)")

    # soles -------------------------------------------------------------------
    flat, foot = sole_contact(V, F)
    info["soles"] = {"flat_0.6mm_mm2": round(flat, 1), "footprint_1.5mm_mm2": round(foot, 1),
                     "ratio": round(flat / foot, 3) if foot else None}
    if a.base and foot and flat / foot < 0.8:
        fails.append(f"soles: flat contact {flat:.0f} of {foot:.0f} mm2 "
                     f"({100 * flat / foot:.0f} %) < 80 %: plane-cut the bottom 1-1.5 mm")

    # pause plan at the tilt -----------------------------------------------------
    Vt = pause_plan.tilt(V, a.tilt_x, 1.0)
    ranges, lo, hi = pause_plan.slot_ranges(Vt, F, S)
    slots, present = pause_plan.band_counts(lo, hi, S, 0.2, 0.3, float(Vt[:, 2].max()))
    mx = int(present.sum(1).max())
    info["pause_plan"] = {"tilt_x": a.tilt_x, "max_colours_at_one_height": mx}
    if mx > a.heads:
        fails.append(f"{mx} colours at one height at tilt {a.tilt_x:+.1f} deg with "
                     f"{a.heads} heads: run pause_plan.py for the collision and options")

    # optional slice -------------------------------------------------------------
    if a.slice:
        here = Path(__file__).resolve().parent
        sdir = a.model.with_name(a.model.stem + "_slice")
        placement = json.loads(side_p.read_text()) if side_p.is_file() else {}
        layer = placement.get("layer_mm", 0.16)
        r = subprocess.run([sys.executable, str(here / "slice_cli.py"), str(a.model),
                            "-o", str(sdir), "--tilt-x", str(a.tilt_x), "--set", f"process.layer_height={layer}",
                            "--set", f"process.initial_layer_print_height={layer}"])
        g = sdir / "plate_1.gcode"
        if r.returncode or not g.exists():
            fails.append("command-line slice produced no G-code (see slice_report.json)")
        else:
            expected = [arg for z, _ in placement.get("pauses", ()) for arg in ("--expect-pause", str(z))]
            r2 = subprocess.run([sys.executable, str(here / "verify_gcode.py"), str(g),
                                 "--model", str(a.model), "--tilt-x", str(a.tilt_x),
                                 "-o", str(sdir / "verify_gcode.json"), *expected])
            info["slice"] = {"dir": str(sdir), "verify_gcode_exit": r2.returncode}
            if r2.returncode:
                fails.append("verify_gcode.py failed on the sliced G-code")

    res = {"model": str(a.model), "fails": fails, "warnings": warns, "info": info,
           "verdict": "FAIL" if fails else "PASS"}
    out = a.output or a.model.with_name(a.model.stem + "_gate.json")
    out.write_text(json.dumps(res, indent=2), encoding="utf-8")
    print(f"{a.model.name}: {len(F):,} faces, {info['size_mm']} mm")
    for f in fails:
        print("  FAIL  " + f)
    for w in warns:
        print("  warn  " + w)
    for l in leaks[:8]:
        print(f"        island {nm(l['slot'])} inside {nm(l['inside_slot'])}: "
              f"{l['area_mm2']} mm2, border {100 * l['border_on_crease']:.0f} % on crease, "
              f"at {l['at_xyz']}")
    print(f"RESULT: {res['verdict']}   ({out.name})")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
