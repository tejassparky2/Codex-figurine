#!/usr/bin/env python3
"""Reduce triangle count to the point where the nozzle stops caring.

Tripo returns roughly 1.5 million triangles. Bambu Studio pops its "Simplify
model" dialog above one million, and a mesh that large also slows slicing and
inflates the file. But "smaller" is not the goal -- the goal is to stop paying
for detail the printer physically cannot lay down.

The criterion used here is the NOZZLE, not a round number. A 0.4 mm nozzle
extrudes a bead 0.4 mm wide, so geometry finer than that is averaged away by
the extruder no matter how many triangles describe it. Measured on the statue:
1,488,656 faces at a median edge of 0.288 mm -- already 1.4x finer than the
bead. Halving the face count multiplies edge length by sqrt(2), so the count at
which the median edge MEETS the bead is

    target = faces * (median_edge / nozzle) ** 2

For that mesh: 1,488,656 * (0.288/0.4)^2 = 771,000. Everything discarded above
that number was sub-bead detail; the print is unchanged.

Decimate GEOMETRY, then paint. Doing it the other way round drags colour
boundaries by up to one edge length, which is exactly the leak this pipeline
exists to remove. If the input is already coloured, --remap-colour reassigns
each new face from the nearest original face centroid, and the report states
how far colour actually moved.
"""
import argparse
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from mesh3mf import read_3mf, write_colorgroup_3mf  # noqa: E402


def median_edge(v, f):
    e = np.concatenate([v[f[:, 1]] - v[f[:, 0]],
                        v[f[:, 2]] - v[f[:, 1]],
                        v[f[:, 0]] - v[f[:, 2]]])
    return float(np.median(np.linalg.norm(e, axis=1)))


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("src")
    ap.add_argument("-o", "--out", required=True)
    ap.add_argument("--nozzle", type=float, default=0.4,
                    help="bead width in mm; detail finer than this cannot be "
                         "printed (default 0.4)")
    ap.add_argument("--max-faces", type=int, default=1_000_000,
                    help="hard ceiling -- Bambu Studio warns above 1,000,000")
    ap.add_argument("--min-faces", type=int, default=150_000,
                    help="never go below this many faces, whatever the maths "
                         "says (default 150,000)")
    ap.add_argument("--remap-colour", action="store_true",
                    help="input is already painted: carry per-face colour "
                         "across by nearest original centroid")
    a = ap.parse_args()

    doc = read_3mf(a.src)
    m = doc.mesh
    v, f = np.asarray(m.vertices, float), np.asarray(m.triangles, int)
    tri = None if m.face_color_index is None else np.asarray(m.face_color_index)
    pal = [h[:7] for h in doc.colorgroup] or ["#CCCCCC"]
    print(f"  in: {len(v):,} vertices, {len(f):,} faces")

    me = median_edge(v, f)
    by_nozzle = int(len(f) * (me / a.nozzle) ** 2)
    target = max(a.min_faces, min(by_nozzle, a.max_faces))
    print(f"  median edge {me:.3f} mm against a {a.nozzle} mm nozzle: "
          f"{a.nozzle/me:.2f}x finer than the bead")
    print(f"  sub-bead target {by_nozzle:,} faces; "
          f"ceiling {a.max_faces:,}; floor {a.min_faces:,}")

    if target >= len(f):
        print("  nothing to do: the mesh is already at or below the bead.")
        write_colorgroup_3mf(a.out, v, f,
                             np.zeros(len(f), int) if tri is None else tri,
                             pal)
        return

    import fast_simplification
    nv, nf = fast_simplification.simplify(v.astype(np.float32), f.astype(np.int32),
                                          target_count=target)
    nv, nf = np.asarray(nv, float), np.asarray(nf, int)
    nme = median_edge(nv, nf)
    print(f"  out: {len(nv):,} vertices, {len(nf):,} faces "
          f"({100*(1-len(nf)/len(f)):.1f}% fewer)")
    print(f"  median edge {me:.3f} -> {nme:.3f} mm "
          f"({'at or under' if nme <= a.nozzle*1.05 else 'ABOVE'} the bead)")

    ntri = None
    if tri is not None and a.remap_colour:
        from scipy.spatial import cKDTree
        oc = v[f].mean(1)
        nc = nv[nf].mean(1)
        d, idx = cKDTree(oc).query(nc)
        ntri = np.asarray(tri)[idx]
        print(f"  colour carried across: median centroid move "
              f"{np.median(d):.3f} mm, 99th pct {np.percentile(d, 99):.3f} mm")
    elif tri is not None:
        print("  !! input is painted and --remap-colour was not given; "
              "colour is DROPPED. Decimate the geometry and paint after.")

    write_colorgroup_3mf(a.out, nv, nf,
                         np.zeros(len(nf), int) if ntri is None else ntri, pal)
    print(f"\n  -> {a.out}")
    print("\nnext (mandatory):")
    print(f"  python3 scripts/repair_3mf.py {a.out} -o <final>.3mf")


if __name__ == "__main__":
    main()
