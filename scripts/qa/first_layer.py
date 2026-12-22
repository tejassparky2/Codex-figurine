"""first_layer.py plate_1.gcode [...] : what really holds a print on the plate.  Boy's arm x2 on the A1 (2026-12-22): brim 5 mm was SET, the slicer drew none, the part itself put 1 mm2 on the plate and the
24.6 mm tall arms stood on thin supports: they came loose.  Prints mm2 and box per kind of line in layer 1, and WARN (exit 1) when the part + brim hold less than 20 mm2 under a part taller than 12 mm.
Fix that worked in the slicer: lie it on its hidden side (projects/family_four_heart/ready/a1_arm2/lie.py), brim 8 mm really drawn (look for the Brim line here), slow walls (sturdy.py)."""
import collections, re, sys
import numpy as np


def read(path):
    typ, lay, x, y, top = "", 0, 0., 0., 0.; A = collections.defaultdict(float); B = {}
    for l in open(path, errors="ignore"):
        if l.startswith(("; CHANGE_LAYER", ";LAYER_CHANGE")): lay += 1
        elif l.startswith(("; Z_HEIGHT:", ";Z:")): top = max(top, float(l.split(":")[1]))
        elif l.startswith(("; FEATURE:", ";TYPE:")): typ = l.split(":")[1].strip()
        elif l.startswith("G1") and lay <= 1:
            m = {k: float(v) for k, v in re.findall(r"([XYE])(-?[\d.]+)", l.split(";")[0])}; nx, ny = m.get("X", x), m.get("Y", y)
            if m.get("E", 0) > 0 and lay == 1 and typ and typ != "Custom": A[typ] += np.hypot(nx - x, ny - y) * .45; b = B.setdefault(typ, [9e9, 9e9, -9e9, -9e9]); B[typ] = [min(b[0], x, nx), min(b[1], y, ny), max(b[2], x, nx), max(b[3], y, ny)]
            x, y = nx, ny
    return A, B, top


def main():
    bad = 0
    for p in sys.argv[1:]:
        A, B, top = read(p); own = sum(v for k, v in A.items() if "upport" not in k and "tower" not in k.lower()); w = own < 20 and top > 12; bad |= w
        print(p); [print(f"  {k:18s} {v:7.1f} mm2  box {[round(q, 1) for q in B[k]]}") for k, v in A.items()]
        print(f"  height {top:.1f} mm, part + brim {own:.1f} mm2, all {sum(A.values()):.1f} mm2 -> " + ("WARN: almost nothing but support holds it: lie it down, or a brim / raft that is really drawn" if w else "ok"))
    sys.exit(int(bad))


if __name__ == "__main__": main()
