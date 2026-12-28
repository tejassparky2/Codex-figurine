"""box_size.py [WIDTH DEPTH HEIGHT] [--foam 15] : the brown box for an order.  mm, figurine WITH its base.  Without numbers: our table solo / couple / family, one box for 13 + 15 cm and one for 18 + 20 cm (owner 2026-12-25).
Owner: "Why give box accordingly to figurine size not same box for all size big boxes increases courier cost drastically" / "I want seperate for solo 13,15 and solo 18,20 Same for couples family all and we reduce base as much as possible and we need to save on courier".
Owner 2026-12-26: "boxes should be almost fit with figurine with only 3-5cm space fod bubble rap" -> 3 to 5 cm room in all per direction = 15 mm or more on every side (was 24).
Prices of the smallest pack a piece, GST in: 8x4x4 Flipkart (25), 9x6x4.5 SecureShip (10), 10x5x5 / 8.5x7x6 / 11x8x7 Pethiyan (25), the rest Upack.
Couriers charge the bigger of real weight and L x B x H (cm, outside) / 5000 (some 4000-4750), in 0.5 kg steps: first the lowest step, then the price, then the most foam.
Body sizes = our printed figurines standing upright, at 150 mm: solo 47 x 47 to 58 x 59, couples 93 x 63 and 106 x 83, family of 3-4 120 x 77.  Base = never wider or deeper than the body, 14 mm under the shoes."""
import argparse, itertools, math
STOCK = {(8, 4, 4): 14, (7.83, 3.86, 3.86): 30, (9, 6, 4.5): 18, (11, 8, 7): 18, (8.5, 7, 6): 15, (8, 5, 4): 25, (8, 5, 5): 26, (9, 5, 4): 27, (9, 5, 5): 30, (10, 5, 5): 12, (12, 5, 5): 36, (8, 6, 6): 32, (9, 6, 5): 32, (9, 6, 6): 34, (10, 6, 5): 36, (10, 6, 6): 36, (11, 6, 6): 41, (12, 6, 5): 41, (12, 6, 6): 40, (9, 7, 5): 39, (9, 7, 6): 39, (10, 7, 5): 41, (8, 7, 7): 42, (9, 7, 7): 42, (10, 7, 7): 47, (11, 7, 7): 50, (12, 7, 7): 53,
         (10, 8, 6): 46, (11, 8, 6): 53, (12, 8, 6): 55, (8, 8, 8): 47, (8, 8, 9): 53, (9, 8, 8): 53, (10, 8, 7): 53, (10, 8, 8): 52, (12, 8, 7): 59, (11, 9, 6): 59, (9, 9, 9): 60, (10, 10, 10): 77}      # (7.83, 3.86, 3.86) = Upack's BLACK 8x4x4, 2.1 mm board, 0.5 kg; inches inside : Rs a piece, GST in (upack.in, 3 ply brown, looked up 2026-12-25)
BODY = {"Solo": (58, 59), "Couple": (106, 83), "Family of 3-4": (120, 77)}
def item(kind, cm): w, d = BODY[kind]; k = cm / 15; return round(w * k), round(d * k), cm * 10 + 14
def step(box, div=5000): l, w, h = sorted(box, reverse=True); v = (l * 2.54 + .64) * (w * 2.54 + .64) * (h * 2.54 + 1.28) / div; return v, math.ceil(v * 2 - 1e-9) / 2      # 3.2 mm board: 2 walls in length and width, 4 in height (double flaps); brown 8x4x4 = 0.52 -> 1 kg
def fit(box, it): return max(min((b * 25.4 - i) / 2 for b, i in zip(p, it)) for p in itertools.permutations(box))
def best(it, foam, div=5000):
    ok = [(step(b, div)[1], step(b, 4500)[1], rs, -fit(b, it), b) for b, rs in STOCK.items() if fit(b, it) >= foam]; return min(ok) if ok else None
def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); a.add_argument("size", nargs="*", type=float); a.add_argument("--foam", type=float, default=15.); a = a.parse_args(); say = lambda n, it: (lambda r: print(f"{n:24} {str(it):16}" + (f" box {"x".join(map(str, r[4])):9} Rs {r[2]:3} foam {-r[3]:.0f} mm  {step(r[4])[0]:.2f} -> {r[0]} kg  (/4500: {r[1]} kg)" if r else " no stock box")))(best(it, a.foam))
    if a.size: return say("yours", tuple(a.size))
    for k in BODY:
        for cms in ((13, 15), (18, 20)):
            say(f"{k} {cms[0]} + {cms[1]} cm", item(k, cms[1])); say(f"   only {cms[0]} cm", item(k, cms[0]))
if __name__ == "__main__": main()
