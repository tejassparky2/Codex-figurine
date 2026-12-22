"""Aeternum clock, SHOW PIECE with the fewest glued parts (owner 2026-12-23: "it's just a show piece", "Try minimum parts to glue"):
ONE print = red body + white bezel + dial + logo + lettering + rings + black lip, standing on its flat back, everything on the front grows upward (no support);
hands = ONE red piece, glued on a square pin and on two hidden posts.  Shapes come from parts.py (= the approved render).
python onepiece.py -> one/clock_{white,black,red}.npz, one/hands.npz, clock_assembled.npz"""
import io, contextlib, os, numpy as np, manifold3d as m3
with contextlib.redirect_stdout(io.StringIO()):
    from parts import *
ZH = ZD + 3.9; ZLB = 8.2     # underside of the hands; the lip is black from here up
RED_H = 12.0; Z0 = ZP - RED_H      # thickness of the red body: 12 mm (owner 2026-12-23 "dont need this much space ... just a show piece"); the render's 34.4 mm was room for a movement.  12 keeps the dial on a layer edge (0.2 + n x 0.16)
body = rev([(0, Z0), (1.459 * U, Z0), (1.459 * U + 1.9, Z0 + 1.9), (1.483 * U, -.13 * U), (1.486 * U, -.112 * U), (1.4935 * U, -.10 * U), (1.4935 * U, ZP), (0, ZP)])
solid_bezel = bezel_full = (solid(*[np.load(H + "/_bezel_shell.npz")[k] for k in "vf"]) + ann(RLED, 1.342 * U, ZP, .052 * U))          # no holes, no floor: the red lobes stand on the red body
# red around the white: drawn a little too big, then cut by the white itself = no gap, no overlap
r_in = rev([(R0, ZD), (RB + .5, ZD), (RB + .5, ZS), (R0 + (RS - R0) * (ZLB / hz), ZLB), (R0, 0)][:0] or [(R0, ZD), (RI1 + 1, ZD), (RI1 + 1, ZLB), (min(RS, R0 + (RS - R0) * ZLB / hz), ZLB), (R0 + (RS - R0) * .98, hz * .98), (R0, 0)])
r_b1 = rev(bead(RI1, RB + .02, .135 * U, .172 * U, ZD)); r_b2 = rev([(RB - 1.5, ZP), (RLED + .02, ZP), (RLED + .02, 3), (RB - 1.5, 3)]) + rev(bead(1.214 * U, RLED + .02, .07 * U, .116 * U, ZP))
acc = []
aq = ap.copy(); aq[:3, 0] = 1.340 * U
for d, drop, _ in cutters:
    q = aq.copy(); q[1:-1, 1] -= drop; q[0, 1] = q[-1, 1] = ZP; cut = ext(FOOT.offset(d, m3.JoinType.Round, 2, 32), ZP - 1, 20) if d else solid_bezel
    acc += [rev(q, 720, a - 2, b + 2) - cut for a, b in ACC]
accent1 = union(acc)
lip1 = rev([(RS - .02, ZLB), (RI1 + .3, ZLB), (RI1 + .3, ZR - .2), (RI1, ZR), (RG, ZR), (RG, ZG), (RS + .3, ZG), (RS - .02, ZG - .3)])
disc = ext(circ(1.24 * U, n=900), ZP, ZD)                       # white plate, reaches under the red ring
white = (disc - rev([(RB - .0, ZP - 1), (RB + 9, ZP - 1), (RB + 9, 20), (RB, 20)])) + solid_bezel
# hidden posts under the hands: red, on the red logo, where the hand covers them
hh = hand([(508,227),(800,372),(1050,502),(1205,618),(1250,711)], [(508,228),(700,386),(960,600),(1060,645),(1250,712)], [(507,227.5),(760,380),(1005,556),(1085,618),(1250,711.5)], .075, 1.2, 2.2, 5.4, 2.8, 1.9)
mh = hand([(2084,18),(1700,214),(1180,478),(1040,535),(1000,588),(912,706)], [(2084,20),(1700,264),(1212,606),(1150,655),(1030,684),(912,707)], [(2084,19),(1700,238),(1170,536),(1085,592),(1020,634),(912,706.5)], .115, 1.2, 2.6, 5.4, 2.8, 1.9)
hands = (hh + mh) - ext(CS.square((SQ + .3, SQ + .3), True), -1, 1.9)
under = hands.slice(.3)                  # outline of the hands at their underside
posts = CS(); found = []
for lo_, hi_, ang, on_logo in ((14, 34, 145.3, True), (20, 60, 30.1, False)):      # as far out as the hand still hides a 2.4 mm post
    best = None
    for r in np.arange(lo_, hi_, .5):
        for off in np.arange(-2.5, 2.6, .25):
            x = r * np.cos(np.radians(ang)) - off * np.sin(np.radians(ang)); y = r * np.sin(np.radians(ang)) + off * np.cos(np.radians(ang)); c = circ(1.6, x, y, 32)
            if (c - under).area() < .02 and (not on_logo or (c - red2).area() < .05) and (best is None or r > best[0]): best = (r, x, y)
    if best: found.append(best); posts = posts + circ(1.2, best[1], best[2], 48)
print("hidden posts (r, x, y):", [tuple(round(float(q), 1) for q in b) for b in found])
HANDS_ON = True      # hands printed on the clock (owner 2026-12-23 "Can't the hand directly print on clock why seperate?"): solid down to the dial, no support, nothing to glue
def on_dial(Up, Lo, G, h, e, r): piv = K([(1062, 611)], h)[0]; Up, Lo, G = (K(q, h) - piv for q in (Up, Lo, G)); return roof(Up, Lo, G, ZD, ZD + e, ZD + r)
fixed = on_dial([(508,227),(800,372),(1050,502),(1205,618),(1250,711)], [(508,228),(700,386),(960,600),(1060,645),(1250,712)], [(507,227.5),(760,380),(1005,556),(1085,618),(1250,711.5)], .075, 2.72, 3.68) + on_dial([(2084,18),(1700,214),(1180,478),(1040,535),(1000,588),(912,706)], [(2084,20),(1700,264),(1212,606),(1150,655),(1030,684),(912,707)], [(2084,19),(1700,238),(1170,536),(1085,592),(1020,634),(912,706.5)], .115, 3.04, 4.16) + ext(circ(5.4, n=96), ZD, ZD + 4.16) + M.batch_hull([ext(circ(5.4, n=96), ZD + 4.15, ZD + 4.16), ext(circ(4.9, n=96), ZD + 4.63, ZD + 4.64)])
boss = ext(circ(4.2, n=96), ZD - .3, ZH) + ext(CS.square((SQ, SQ), True), ZD - .3, ZH + 1.7)
black = ext(black2, ZD, ZD + HF) + ext(circ(7.9, n=128), ZD, ZD + HF) + (blade - ext(circ(200), ZD - 9, ZD)) + lip1 - ext(circ(4.2, n=96), ZD - .3, 99)
if HANDS_ON: black = black + (ext(circ(4.3, n=96), ZD, ZD + HF)) - fixed
logo1 = ext(red2, ZD, ZD + HL) + ext(redt2, ZD, ZD + HF)
red = union([body, r_in, r_b1 - lip1, r_b2, accent1]) - white - black
if HANDS_ON: red = red + (logo1 - black) + fixed
else: red = red + (logo1 - black) + (ext(posts, ZD, ZH)) + boss - (black - boss); white = white - boss
bits = lambda x: sorted((round(k.volume(), 2) for k in x.decompose()), reverse=True)

if __name__ == "__main__":
    os.makedirs(H + "/one", exist_ok=True)
    print("overlap", [round((a ^ b).volume(), 3) for a, b in ((white, black), (white, red), (black, red))], " volume cm3 white/black/red/hands", [round(x.volume() / 1000, 1) for x in (white, black, red, hands)])
    for n, x in (("white", white), ("red", red)): print(n, "separate bits mm3", bits(x)[:12])
    whole = union([white, black, red]); print("whole clock: pieces", len(whole.decompose()), " size", np.round(np.array(whole.bounding_box()).reshape(2, 3).ptp(0) if hasattr(np.ndarray, "ptp") else np.ptp(np.array(whole.bounding_box()).reshape(2, 3), axis=0), 1), " smallest bits", bits(whole)[-3:])
    def arr(x): q = x.to_mesh(); return np.array(q.vert_properties[:, :3], np.float64), np.array(q.tri_verts, np.int32)
    for n, x in (("clock_white", white), ("clock_black", black), ("clock_red", red)): v, f = arr(x); np.savez(f"{H}/one/{n}.npz", v=v - [0, 0, Z0], f=f, l=np.zeros(len(f), np.int8))
    v, f = arr(hands); np.savez(H + "/one/hands.npz", v=v, f=f, l=np.zeros(len(f), np.int8))
    hz_ = fixed if HANDS_ON else hands.translate((0, 0, ZH)); print("hands (volume shared with the clock = printed on it): overlap with the clock", round((hz_ ^ whole).volume(), 3), " gap to logo/letters", round(hz_.min_gap(whole - boss - ext(posts, ZD, 99), 5), 2), "mm, to the clear disc", round(ZG - hz_.bounding_box()[5], 2), "mm")
    import sys; sys.path.insert(0, H); from shade import sharp
    V, F, L, o = [], [], [], 0
    for x, c in ((white, WHITE), (black, BLACK), (red, RED)) + (() if HANDS_ON else ((hz_, RED),)): v, f = sharp(*arr(x)); V.append(v); F.append(f + o); L.append(np.full(len(f), c, np.int8)); o += len(v)
    v = np.vstack(V); np.savez(H + "/clock_assembled.npz", v=np.c_[v[:, 0], -v[:, 2], v[:, 1] + 100], f=np.vstack(F), l=np.concatenate(L)); print(f"{time.time() - T0:.0f} s")
