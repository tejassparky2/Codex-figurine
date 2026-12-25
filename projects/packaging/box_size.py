"""box_size.py WIDTH DEPTH HEIGHT (mm, figurine WITH its base) [--pad 25] : the smallest brown box that is sold with room for foam on every side, and the weight the courier will charge.
Owner 2026-12-25: "Why give box accordingly to figurine size not same box for all size big boxes increases courier cost drastically".  Without numbers: the table of our usual pieces.
Couriers charge the bigger of real weight and L x B x H (cm) / 5000 (most Indian couriers; 4000-4750 at some), in 0.5 kg steps.  The box may lie on any side: the figurine still stands, so its height goes along one box edge."""
import argparse, itertools, math
STOCK = [((8, 6, 6), 32), ((9, 7, 6), 39), ((8, 7, 7), 42), ((9, 7, 7), 42), ((8, 8, 8), 47), ((10, 7, 7), 47), ((8, 8, 9), 53), ((9, 8, 8), 53), ((10, 8, 8), 52), ((9, 9, 9), 60), ((10, 10, 10), 77)]      # inches inside, Rs a piece with GST (upack.in, 3 ply brown, 2026-12-25)
OURS = {"One person, 130 mm": (75, 75, 144), "Saint, 130 mm, no base": (93, 58, 130), "One person, 150 mm": (75, 75, 164), "Hugging couple, 150 mm": (105, 81, 164), "Family of 4, 150 mm": (120, 77, 164), "Krishna, 130 mm": (117, 106, 144), "Bust, 130 mm": (130, 130, 144), "Coder man, 150 mm": (142, 142, 163), "Scarf lady with dog, 150 mm": (185, 134, 164), "Kick girl, 180 mm": (191, 181, 194)}
def best(item, pad):
    for box, rs in sorted(STOCK, key=lambda b: (b[0][0] * b[0][1] * b[0][2], b[1])):
        for p in set(itertools.permutations(box)):
            room = [(b * 25.4 - i) / 2 for b, i in zip(p, item)]
            if min(room) >= pad: return box, rs, min(room)
def charge(box, div=5000): v = math.prod(b * 2.54 + .7 for b in box) / div; return v, math.ceil(v * 2 - 1e-9) / 2      # outside = inside + 2 walls
if __name__ == "__main__":
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); a.add_argument("size", nargs="*", type=float); a.add_argument("--pad", type=float, default=25); a = a.parse_args()
    for n, s in ({"yours": tuple(a.size)} if a.size else OURS).items():
        r = best(s, a.pad)
        if not r: print(f"{n:30} {s}: none in stock, ask for a custom size"); continue
        v, c = charge(r[0]); print(f"{n:30} {str(s):16} box {'x'.join(map(str, r[0])):9} Rs {r[1]:3}  foam {r[2]:4.0f} mm+  volume weight {v:.2f} -> {c} kg")
    for b in ((9, 9, 9), (10, 10, 10)): print("for comparison", b, "%.2f -> %.1f kg" % charge(b))
