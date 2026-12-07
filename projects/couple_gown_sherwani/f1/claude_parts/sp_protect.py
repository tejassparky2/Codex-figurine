"""Mask of the faces the small-parts stage decided, for later boundary passes (combine, 2026-12-05).

Codex's crease_cut.py moves skin|black and gold|other boundaries onto sculpt creases. Run after small_parts.py it
re-cut the watch rim (r5.S6 gold 88 % -> 65 %) and the left necklace (r6.B5 clean -> 2 fragments). This writes a
per-face boolean .npy for crease_cut.py --protect: faces of the small-parts output whose label differs from the
nearest face of its input, grown by --grow mm (centroid distance). Optionally OR-ed with an existing mask (the
forehead mask), same face order. Only the crease cut reads it: the npz `protect` array is not changed, so autocheck
still sees these faces.

usage: sp_protect.py PRE.npz POST.npz OUT.npy [--grow 0.6] [--or other.npy]
"""
import argparse
import numpy as np
from scipy.spatial import cKDTree


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("pre"); ap.add_argument("post"); ap.add_argument("out")
    ap.add_argument("--grow", type=float, default=0.6)
    ap.add_argument("--or", dest="other")
    a = ap.parse_args(argv)
    A, B = np.load(a.pre), np.load(a.post)
    ca = A["v"][A["f"]].mean(1); cb = B["v"][B["f"]].mean(1)
    _, j = cKDTree(ca).query(cb, workers=-1)
    changed = B["l"] != A["l"][j]
    m = changed.copy()
    if changed.any() and a.grow > 0:
        near = cKDTree(cb[changed]).query(cb, distance_upper_bound=a.grow, workers=-1)[0]
        m |= np.isfinite(near)
    if a.other:
        o = np.load(a.other).astype(bool)
        assert len(o) == len(m), "masks must have the same face order"
        m |= o
    np.save(a.out, m)
    print(f"{a.post}: {int(changed.sum()):,} faces changed by small parts, {int(m.sum()):,} protected "
          f"(grow {a.grow} mm{', OR ' + a.other if a.other else ''})")


if __name__ == "__main__":
    main()
