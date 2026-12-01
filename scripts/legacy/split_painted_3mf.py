#!/usr/bin/env python3
"""Stage 6 -- split an already-painted model so no part exceeds the slot budget.

    # pass 1 -- segment, close, and report what came back
    python3 scripts/split_painted_3mf.py projects/$NAME/models/<painted>.3mf \\
        -o projects/$NAME/models/split

    # pass 2 -- group the parts and write them out (FREE: everything is cached)
    python3 scripts/split_painted_3mf.py projects/$NAME/models/<painted>.3mf \\
        -o projects/$NAME/models/split \\
        --group HEAD=0 --group BODY=1,2,3 --sweep HEAD=1C --sweep BODY=4

This is NOT a colouring tool.  If the model is not coloured yet, go to Stage 4.
If you want fewer colours by merging similar ones, that is a palette change --
re-run colorize_3mf.py with a smaller --palette instead of splitting.

Why it works: Bambu stores paint_color as a per-triangle attribute on the
unmodified mesh, and Tripo's segmentation is a lossless partition rather than a
resample, so a centroid KDTree from part faces back to source faces transfers
the paint at 0.000 mm.  About 97% of faces inherit verbatim; the remaining ~3%
is new interior cap geometry, which takes its nearest neighbour's code and is
never visible.

IDENTIFY THE PARTS BEFORE GROUPING.  Parts are indexed largest-first, so part_0
is USUALLY the head-and-hair mass -- but check rather than assume.  On one model
part_0 was the body and part_1 the head, with a flag and staff coming back as
their own parts.  Pass 1 prints each part's z-range and filament inventory for
exactly this reason; guessing from face count alone will get it wrong.

A SPLIT ONLY PAYS IF A HALF DROPS BELOW THE SLOT COUNT.  It works when a colour
is concentrated in one mass.  On a model whose red/gold/black/blue/skin were
spread across robe, flag and staff, the head came down to 4 but the body stayed
at 5, and no regrouping fixed it.  When that happens the honest answer is that
the model needs a palette change, not a split.  And never reach for a
horizontal cut plane: on one model every plane left 5 colours on one side,
because the hair hung to waist height.  The split has to be semantic.
"""

from __future__ import annotations

import argparse
import hashlib
import sys
from pathlib import Path

import numpy as np
from scipy.spatial import cKDTree

import align
import glbread
import glbwrite
import mesh3mf
import meshutil
from _common import ensure_dir
from tripo import TaskStore, Tripo, model_url


def md5(path: Path) -> str:
    h = hashlib.md5()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def parse_kv_list(specs, what):
    out = {}
    for s in specs or []:
        if "=" not in s:
            sys.exit(f"--{what} needs NAME=value, got {s!r}")
        k, _, v = s.partition("=")
        out.setdefault(k.strip(), []).append(v.strip())
    return out


# --------------------------------------------------------------------------
def segment_and_close(verts, faces, out_dir: Path, granularity: str):
    """mesh/segment then mesh/complete in quick_cap mode. Both cached.

    quick_cap, never ai_completion: ai_completion resamples the entire surface
    and still does not close the parts.  PyMeshFix is a fallback only -- it
    competes on big parts and mangles small ones (it deleted 8,371 faces and
    drifted 5.6 mm on a 66k-face torso where quick_cap drifted 0.0016 mm).
    """
    out_dir.mkdir(parents=True, exist_ok=True)
    closed = out_dir / f"parts_closed_{granularity}.glb"
    if closed.exists() and closed.stat().st_size > 0:
        print(f"  = cached parts: {closed.name} (free)")
        return closed

    store = TaskStore(out_dir / "split_tasks.json")
    t = Tripo(store=store)

    src_glb = out_dir / "for_split.glb"
    if not src_glb.exists():
        glbwrite.write_glb(src_glb, verts, faces)

    print("  segmenting: ~30-40 credits")
    token = t.upload(src_glb)
    seg_id = t.submit_v3("mesh/segment", {
        "input": token,
        "segmentation_granularity": granularity,
        "split_by_connectivity": True,
    }, key=f"segment_{granularity}")
    t.poll_v3(seg_id)

    print("  closing open boundaries (quick_cap)")
    data = t.run_v3("mesh/complete", {
        "input": seg_id,
        "completion_mode": "quick_cap",
    }, key=f"complete_{granularity}")
    t.download(model_url(data), closed)
    return closed


def sweep_codes(verts, faces, codes: np.ndarray, targets: set[str]):
    """Reassign stray paint codes to their nearest neighbour of another code.

    Effectively mandatory: segmentation boundaries drag a little of the
    neighbour's colour across (5,810 black hair faces once landed on a body).
    Without sweeping, the part still demands that filament for 1% of its faces
    and the whole exercise fails.
    """
    stray = np.isin(codes, list(targets))
    if not stray.any():
        return codes, 0
    keep = ~stray
    if not keep.any():
        return codes, 0
    cent = meshutil.face_centroids(verts, faces)
    tree = cKDTree(cent[keep])
    _d, idx = tree.query(cent[stray], k=1, workers=-1)
    out = codes.copy()
    out[stray] = codes[keep][idx]
    return out, int(stray.sum())


def combine(meshes):
    """Concatenate (verts, faces, codes) triples into one mesh."""
    V, F, C = [], [], []
    off = 0
    for v, f, c in meshes:
        V.append(v)
        F.append(f + off)
        C.append(c)
        off += len(v)
    return np.vstack(V), np.vstack(F), np.concatenate(C)


# --------------------------------------------------------------------------
def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("model", help="a PAINTED Bambu project 3MF")
    ap.add_argument("-o", "--out", required=True, help="output directory")
    ap.add_argument("--granularity", default="simple",
                    choices=["simple", "balanced", "detailed"])
    ap.add_argument("--group", dest="groups", action="append", default=[],
                    metavar="NAME=idx,idx",
                    help="group part indices under a name (repeatable)")
    ap.add_argument("--sweep", dest="sweeps", action="append", default=[],
                    metavar="NAME=code",
                    help="reassign a stray paint code inside a group "
                         "(repeatable; you almost always need this)")
    ap.add_argument("--remap", dest="remaps", action="append", default=[],
                    metavar="OLD=NEW", help="remap a paint code (rarely wanted)")
    ap.add_argument("--drop-detached", type=float, default=0.0,
                    metavar="MM",
                    help="drop connected components whose bounding box is "
                         "smaller than MM")
    ap.add_argument("--single-file", action="store_true",
                    help="one 3MF holding every group as its own object, laid "
                         "out side by side and each sitting on z=0")
    a = ap.parse_args(argv)

    src = Path(a.model)
    if not src.exists():
        sys.exit(f"no such file: {src}")
    out_dir = ensure_dir(a.out)

    src_md5_before = md5(src)
    tm = mesh3mf.read_3mf(src)

    # -- hard stop on bare input -------------------------------------------
    if (not tm.is_project) or tm.obj_entry == tm.build_entry:
        sys.exit(
            f"\n{src.name} is a BARE 3MF, not a Bambu project.\n"
            f"Its mesh and its <build> items live in the same file, so swapping\n"
            f"the mesh would leave the output with an empty <build/> and Bambu\n"
            f"would open it on a blank plate with 'no geometry data'.\n\n"
            f"Convert it first:\n"
            f"  python3 scripts/colorgroup_to_painted.py {src} \\\n"
            f"      -o {src.with_name(src.stem + '_painted.3mf')}\n")

    m = tm.mesh
    if m.paint_codes is None:
        sys.exit(f"{src.name} carries no paint_color attributes -- there is "
                 f"nothing to split. Colour it in Stage 4 first.")

    codes = np.array([c.upper() if c else "" for c in m.paint_codes], dtype=object)
    palette = tm.filament_colour
    print(f"split_painted_3mf: {src.name}")
    print(f"  {len(m.vertices):,} vertices, {len(m.triangles):,} faces")
    print(f"  filament palette read from Metadata/project_settings.config "
          f"(never rank-matched):")
    for i, hx in enumerate(palette):
        code = mesh3mf.PAINT_CODES[i] if i < len(mesh3mf.PAINT_CODES) else "?"
        n = int((codes == code).sum()) + (int((codes == "").sum()) if i == 0 else 0)
        print(f"    slot {i+1}  {hx}  code {code:>3}  "
              f"{100.0*n/len(codes):6.2f}% of faces")

    for spec in a.remaps:
        old, _, new = spec.partition("=")
        codes[codes == old.strip().upper()] = new.strip().upper()
        print(f"  --remap {old}->{new} applied")

    # -- segment + close ----------------------------------------------------
    closed = segment_and_close(m.vertices, m.triangles, out_dir, a.granularity)
    parts = glbread.load_parts(closed)
    print(f"  {len(parts)} part(s) returned")

    all_pv = np.vstack([p[1] for p in parts])
    xform, stats = align.make_transform(m.vertices, all_pv)

    src_cent = meshutil.face_centroids(m.vertices, m.triangles)
    tree = cKDTree(src_cent)
    tol = max(0.5, 3.0 * stats["mean_mm"] + 1e-6)

    part_data = []
    for i, (nm, pv, pf) in enumerate(parts):
        pv_mm = xform(pv)
        if len(pf) == 0:
            continue
        if a.drop_detached > 0:
            ext = pv_mm.max(axis=0) - pv_mm.min(axis=0)
            if ext.max() < a.drop_detached:
                print(f"  part {i}: dropped (extent {ext.max():.1f} mm "
                      f"< --drop-detached {a.drop_detached})")
                continue
        cent = meshutil.face_centroids(pv_mm, pf)
        d, idx = tree.query(cent, k=1, workers=-1)
        pcodes = codes[idx]
        caps = int((d > tol).sum())
        part_data.append({
            "index": i, "name": nm, "verts": pv_mm, "faces": pf,
            "codes": pcodes, "caps": caps,
        })

    # -- pass 1 report ------------------------------------------------------
    print("\n  parts (index, faces, z-range mm, cap faces invented, filaments):")
    for p in part_data:
        z = p["verts"][:, 2]
        uniq = sorted(set(p["codes"].tolist()))
        inv = ", ".join(
            f"{(c or '(none)')}:{100.0*float((p['codes']==c).mean()):.1f}%"
            for c in uniq)
        print(f"    {p['index']:3d}  {len(p['faces']):8,}  "
              f"z {z.min():6.1f}-{z.max():6.1f}  caps {p['caps']:6,}  "
              f"[{len(uniq)} filament(s)] {inv}")

    if not a.groups:
        print("\n  PASS 1 complete. Nothing written.")
        print("  Read the z-ranges above to identify which blob is the head --")
        print("  do not assume part_0. Then run pass 2 (free, all cached):")
        idxs = ",".join(str(p["index"]) for p in part_data[1:]) or "1"
        print(f"\n  python3 scripts/split_painted_3mf.py {src} -o {out_dir} \\")
        print(f"      --group HEAD={part_data[0]['index'] if part_data else 0} "
              f"--group BODY={idxs} \\")
        print(f"      --sweep HEAD=<stray code> --sweep BODY=<stray code>")
        assert md5(src) == src_md5_before
        print(f"\n  source md5 unchanged: {src_md5_before}")
        return 0

    # -- pass 2: group, sweep, write ---------------------------------------
    by_index = {p["index"]: p for p in part_data}
    groups = {}
    for spec in a.groups:
        name, _, idxs = spec.partition("=")
        name = name.strip()
        sel = []
        for tok in idxs.split(","):
            tok = tok.strip()
            if not tok:
                continue
            if int(tok) not in by_index:
                sys.exit(f"--group {name}: part {tok} does not exist")
            sel.append(by_index[int(tok)])
        if not sel:
            sys.exit(f"--group {name}: no parts")
        groups[name] = sel

    missing = set(by_index) - {p["index"] for g in groups.values() for p in g}
    if missing:
        print(f"\n  !! parts {sorted(missing)} are in no group and will be "
              f"DROPPED from the output")

    sweeps = parse_kv_list(a.sweeps, "sweep")
    if not sweeps:
        print("\n  !! no --sweep given. Segmentation boundaries drag a little "
              "of the neighbour's\n     colour across, and an unswept stray "
              "keeps the part on the full palette.\n     Check the inventory "
              "above and sweep anything at a fraction of a percent.")

    built = []
    print()
    for name, members in groups.items():
        V, F, C = combine([(p["verts"], p["faces"], p["codes"]) for p in members])
        targets = {s.strip().upper() for s in sweeps.get(name, [])}
        if targets:
            C, n_swept = sweep_codes(V, F, C, targets)
            print(f"  {name}: swept {n_swept:,} faces out of "
                  f"{sorted(targets)}")
        uniq = sorted(set(C.tolist()))
        slots = []
        for c in uniq:
            s = (mesh3mf.PAINT_CODES.index(c) + 1
                 if c in mesh3mf.PAINT_CODES else 1)
            slots.append(s)
        rep = meshutil.topology_report(V, F)
        caps = sum(p["caps"] for p in members)
        print(f"  {name}: {len(V):,} vertices, {len(F):,} faces, "
              f"{len(uniq)} filament(s) -> slots {sorted(set(slots))}, "
              f"bodies={rep['body_count']}, watertight={rep['is_watertight']}, "
              f"caps={caps:,}")
        built.append((name, V, F, list(C)))

    # -- write --------------------------------------------------------------
    if a.single_file:
        objects, offsets = [], []
        x = 0.0
        for name, V, F, C in built:
            Vt = V.copy()
            Vt[:, 2] -= Vt[:, 2].min()          # sit on z=0
            Vt[:, 0] -= (Vt[:, 0].max() + Vt[:, 0].min()) / 2.0
            Vt[:, 1] -= (Vt[:, 1].max() + Vt[:, 1].min()) / 2.0
            w = Vt[:, 0].max() - Vt[:, 0].min()
            Vt[:, 0] += x + w / 2.0
            x += w + 15.0
            objects.append((Vt, F, C))
            offsets.append((0.0, 0.0))
        dest = Path(out_dir) / f"{src.stem}_split.3mf"
        mesh3mf.replace_object_mesh(src, dest, objects, filament_hex=palette,
                                    offsets=offsets, name=src.stem)
        print(f"\n  -> {dest}  ({len(objects)} objects on one plate)")
        outputs = [dest]
    else:
        outputs = []
        for name, V, F, C in built:
            dest = Path(out_dir) / f"{src.stem}_{name}.3mf"
            mesh3mf.replace_object_mesh(src, dest, [(V, F, C)],
                                        filament_hex=palette, name=name)
            print(f"  -> {dest}")
            outputs.append(dest)
        print("\n  parts keep the source coordinate frame, so loading all of "
              "them\n  reassembles the model exactly.")

    after = md5(src)
    print(f"\n  source md5 before {src_md5_before}")
    print(f"  source md5 after  {after}  "
          f"{'UNCHANGED' if after == src_md5_before else '** MODIFIED **'}")
    if after != src_md5_before:
        print("  !! the client's painted file was modified. That file contains "
              "hand-cleanup that cannot be regenerated.")
        return 1

    print("\nnext (mandatory):")
    print("  python3 scripts/verify_3mf.py " + " ".join(str(o) for o in outputs))
    return 0


if __name__ == "__main__":
    sys.exit(main())
