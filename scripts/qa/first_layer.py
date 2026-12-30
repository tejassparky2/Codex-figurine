"""first_layer.py plate_1.gcode [...] : what really holds a print on the plate.  Boy's arm x2 on the A1 (2026-12-22): brim 5 mm was SET, the slicer drew none, the part itself put 1 mm2 on the plate and the
24.6 mm tall arms stood on thin supports: they came loose.  Prints mm2 and box per kind of line in layer 1, and WARN (exit 1) when the part + brim hold less than 20 mm2 under a part taller than 12 mm.
Fix that worked in the slicer: lie it on its hidden side (projects/family_four_heart/ready/a1_arm2/lie.py), brim 8 mm really drawn (look for the Brim line here), slow walls (sturdy.py).
Clock stand (failed 3 times on the A1, 2026-12-24) had passed this check: long 8 mm rods, NO brim, and a 1.2 mm bevel on the plate side, so the edge of layers 2-5 was printed in the air, curled and was torn off.  Now also WARN: "edge hangs" (outer wall of two or more of layers 2-5 slowed to overhang speed on over 40 % of its length) and "thin and long without a brim"."""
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


def hanging(path):
    """layers 2..5: share of the outer wall that the slicer slowed down as overhang (edge printed over nothing)"""
    typ, lay, f = "", 0, 0.; S = collections.defaultdict(collections.Counter); fast = collections.Counter()      # fast[layer] = quickest line of ANY kind: a whole layer that is slow = a tiny part cooling down, not an edge in the air (tail lights of the white SUV, 30 Dec 2026)
    for l in open(path, errors="ignore"):
        if l.startswith(("; CHANGE_LAYER", ";LAYER_CHANGE")): lay += 1
        elif l.startswith(("; FEATURE:", ";TYPE:")): typ = l.split(":")[1].strip()
        elif l.startswith("G1") and lay <= 25 and typ.lower() in ("outer wall", "overhang wall"):
            m = {k: float(v) for k, v in re.findall(r"([XYEF])(-?[\d.]+)", l.split(";")[0])}; f = m.get("F", f)
            if m.get("E", 0) > 0 and ("X" in m or "Y" in m): S[lay][round(f / 60)] += m["E"]
        elif l.startswith("G1") and lay <= 25 and " F" in l: f = float(re.search(r"F([\d.]+)", l).group(1))
        if l.startswith("G1") and lay <= 25 and " E" in l and "E-" not in l and ("X" in l or "Y" in l) and typ.lower() not in ("", "custom", "prime tower"): fast[lay] = max(fast[lay], f / 60)
        if lay > 25: break
    top = max((v for c in S.values() for v in c), default=0); return {k: sum(e for v, e in S[k].items() if v < .4 * top) / max(sum(S[k].values()), 1e-9) for k in range(2, 6) if S[k] and fast[k] >= .4 * top}


def main():
    bad = 0
    for p in sys.argv[1:]:
        A, B, top = read(p); own = sum(v for k, v in A.items() if "upport" not in k and "tower" not in k.lower()); w = own < 20 and top > 12; bad |= w
        H = hanging(p); h = sum(v > .4 for v in H.values()) >= 2; n = [v for k, v in A.items() if k.lower().endswith("wall") or "surface" in k.lower() or "infill" in k.lower()]; ow = next((v for k, v in A.items() if k.lower() == "outer wall"), 0); ob = next((B[k] for k in B if k.lower() == "outer wall"), [0] * 4); t = not any(k.lower() == "brim" for k in A) and ow / .45 / max(sum(n), 1) > .15 and max(ob[2] - ob[0], ob[3] - ob[1]) > 80; bad |= h or t
        print(p); [print(f"  {k:18s} {v:7.1f} mm2  box {[round(q, 1) for q in B[k]]}") for k, v in A.items()]
        print(f"  height {top:.1f} mm, part + brim {own:.1f} mm2, all {sum(A.values()):.1f} mm2 -> " + ("WARN: almost nothing but support holds it: lie it down, or a brim / raft that is really drawn" if w else "ok"))
        if h: print("  WARN: the edge hangs in the air on layers 2-5 " + str({k: f"{100 * v:.0f} %" for k, v in H.items()}) + ": it curls and the nozzle tears the part off. No bevel on the plate side (0.25 mm at most)")
        if t: print("  WARN: long thin part without a brim: brim 6 mm, away from the rim of the plate")
    sys.exit(int(bad))


if __name__ == "__main__": main()
