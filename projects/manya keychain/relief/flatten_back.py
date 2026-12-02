"""Flatten a Tripo relief's back onto the plate plane, and scale it to width.

Tripo models these keychains as fully double-sided: the back of the head is
modelled with hair, and the lettering is reverse-embossed into the back of the
plate. The real object is flat-backed, and a domed back cannot lie on the bed --
it rests on the hair and needs support under the whole part.

Rather than clip and re-cap the mesh (which needs the cut cross-section
triangulated, and can fail on a self-intersecting outline), every vertex behind
the plane is PROJECTED onto it. Topology is untouched, so a watertight mesh
stays watertight by construction, and the back becomes exactly planar.

The plane is found, not guessed: it is the depth slab holding the most
back-facing area, which is the plate's own back face.

    python flatten_back.py in.3mf -o out.3mf --width 70
"""
from __future__ import annotations
import argparse, sys
import numpy as np
sys.path.insert(0, "scripts")
import mesh3mf
from mesh3mf import read_3mf


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("model")
    ap.add_argument("-o", "--out", required=True)
    ap.add_argument("--width", type=float, default=70.0,
                    help="finished width across the lettering, mm")
    ap.add_argument("--axes", default="1,2,0",
                    help="source axes mapped to (width, height, depth); entries may "
                         "be negated, e.g. \"-2,1,0\". Must be a ROTATION: a bare "
                         "swap like 2,1,0 is a reflection (det -1), which turns every "
                         "normal inward and mirrors the art. Checked below.")
    ap.add_argument("--bins", type=int, default=60)
    ap.add_argument("--flip-depth", action="store_true",
                    help="the front faces -depth in the source frame. Applied as a "
                         "180 deg rotation about the width axis, NOT a sign flip on "
                         "one axis -- that is a reflection and would mirror the art.")
    a = ap.parse_args()

    doc = read_3mf(a.model)
    v = np.asarray(doc.mesh.vertices, float)
    f = np.asarray(doc.mesh.triangles, int)
    fci = doc.mesh.face_color_index
    if fci is None:                       # raw Tripo geometry: flat grey, no slots
        ci = np.zeros(len(f), np.int32)
        pal = doc.colorgroup or ["#666666"]
    else:
        ci = np.asarray(fci).astype(np.int32)
        pal = doc.colorgroup
    spec = [x.strip() for x in a.axes.split(",")]
    perm = [abs(int(x)) for x in spec]
    sign = np.array([-1.0 if x.lstrip().startswith("-") else 1.0 for x in spec])
    M = np.zeros((3, 3))
    for i, (j, sg) in enumerate(zip(perm, sign)):
        M[i, j] = sg
    det = np.linalg.det(M)
    if det < 0:
        raise SystemExit(
            ("--axes %s has determinant %.0f: that is a REFLECTION, not a "
             "rotation. It would invert every face normal and mirror the "
             "art. Negate one entry to make it proper, e.g. -%s,%s,%s."
             % (a.axes, det, spec[0], spec[1], spec[2])))
    v = (v[:, perm] * sign)
    if a.flip_depth:
        v[:, 1] *= -1.0
        v[:, 2] *= -1.0          # 180 deg about width: det +1, winding still valid
        print("  flipped: rotated 180 deg about the width axis")
    v -= v.min(0)
    print("  %d faces; source bbox %.2f x %.2f x %.2f" % ((len(f),) + tuple(v.max(0))))

    # --- find the plate's back plane: the depth slab with the most -Z area ---
    p = v[f]
    n = np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0])
    area = np.linalg.norm(n, axis=1) / 2.0
    ln = np.linalg.norm(n, axis=1); ln[ln == 0] = 1; n /= ln[:, None]
    Z = v[:, 2].max()
    back = n[:, 2] < -0.6
    cz = p[:, :, 2].mean(1)
    hist, edges = np.histogram(cz[back], bins=a.bins, range=(0, Z), weights=area[back])
    k = int(hist.argmax())
    z_cut = 0.5 * (edges[k] + edges[k + 1])
    print("  plate back plane at z = %.3f  (%.1f%% of depth), holding %.0f of %.0f back-facing area"
          % (z_cut, 100 * z_cut / Z, hist[k], area[back].sum()))

    behind = v[:, 2] < z_cut
    print("  projecting %d of %d vertices (%.1f%%) forward onto it"
          % (behind.sum(), len(v), 100 * behind.mean()))
    v[behind, 2] = z_cut
    v[:, 2] -= z_cut

    # --- scale to the finished width ----------------------------------------
    s = a.width / v[:, 0].max()
    v *= s
    print("  scale x%.5f  ->  %.2f x %.2f x %.2f mm" % ((s,) + tuple(v.max(0))))

    # Faces that were entirely behind the plane are now exactly in it. The ones
    # that stood perpendicular to it collapse to zero area; they carry no
    # geometry and no slicer segment, but they are reported here rather than
    # silently left, because they are the one cost of this approach.
    p = v[f]
    na = np.linalg.norm(np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0]), axis=1) / 2.0
    print("  degenerate faces after projection: %d (%.3f%%)"
          % ((na <= 1e-12).sum(), 100 * (na <= 1e-12).mean()))

    v = v[:, [0, 1, 2]]
    mesh3mf.write_colorgroup_3mf(a.out, v, f, ci, pal)
    print("  -> %s" % a.out)


if __name__ == "__main__":
    main()
