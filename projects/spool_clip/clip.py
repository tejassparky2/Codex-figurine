"""clip.py : spool clip that stays on the rim, loaded or not, and locks the loose filament end (owner 2026-12-23: "keep simple and easy", "crave Y3D", "It should fit and stay both when loaded or unloaded").
One flat outline, printed lying on its side: the layers follow the U, so it bends without splitting, and it needs no support.   python clip.py [plate S=1,M=1,L=1 OUT.npz]
x = across the rim (minus = outside of the spool), y = away from the spool centre, z = along the rim.  jaw = gap between the two grip bumps with nothing in it.
LOADED on the U1 (his photo): two spools hang about 10 mm apart, so only 1.8 mm stands above the rim; the filament holder is on the OUTSIDE face, where nothing passes; the part between the rims is thin with
sloped ends, so the running filament slides over it.   Put it on the rim that looks away from the printer.
UNLOADED (v5, owner 2026-12-24 "small one good but Filament not getting locked and coming off"): press the filament end INTO the slot between the paws and the belly, toward the rim.
The slot is a V (it gets narrower toward the rim): the filament wedges itself, whatever the printer makes of the last 0.2 mm, and a small wave in the slot bends it, so it cannot slide lengthwise.
v4 held it with a spring, open to the TOP, and the loose end pulls exactly that way.  To take it out: lift one end out of the slot and peel."""
import sys, numpy as np, manifold3d as m
from pathlib import Path
O = Path(__file__).resolve().parent; W = 13.0; FIL = 1.75; E_PLA = 3000.0; CS = m.CrossSection; J = m.JoinType.Round
LEG, INN, TOP, BUMP, DEEP = 2.0, 1.5, 1.6, .7, 8.5
CY, ROOT, END, FACE = -7.35, -12.4, -19.0, -5.5                      # middle of the slot, top of the letters, lower end, outside face
VX, VW, VA, WAVE = -1.1, 1.5, .14, .3                                 # V slot: bottom (1.1 mm of leg stays), width there, how much wider per mm outward (4 degrees a side: locks itself), wave
PAW = 2.05                                                            # thickness of the paws above the slot
SIZES = {"S": (1.8, 2.0, 2.8), "M": (2.6, 2.8, 3.6), "L": (3.4, 3.6, 4.5)}                        # jaw, thinnest rim, thickest rim


def box(x0, x1, y0, y1): return CS([[(x0, y0), (x1, y0), (x1, y1), (x0, y1)]])
def disc(x, y, r): return CS.circle(r, 96).translate((x, y))
def off(s, d): return s.offset(d, J, 2.0, 64)


def vw(x): return VW + VA * (VX - x)      # width of the slot at x


def slot():      # the V, its mouth opened up at 45 degrees; waved along the filament; both ends flared so nothing sharp marks it
    a, b, e = VX, FACE + .6, FACE - .2; V = CS([[(a, CY - VW / 2), (a, CY + VW / 2), (b, CY + vw(b) / 2), (e, CY + vw(b) / 2 + .7), (e, CY - vw(b) / 2 - .7), (b, CY - vw(b) / 2)]])
    lift = lambda z: np.where(abs(z - W / 2) < 5.5, WAVE * (.5 + .5 * np.cos(2 * np.pi * (z - W / 2) / 11)), 0)
    t = V.extrude(W, 64).warp_batch(lambda p: np.c_[p[:, 0], p[:, 1] + lift(p[:, 2]), p[:, 2]])
    for k in range(5):
        q = off(V, .4 * (1 - k / 5)); t += q.extrude(.2).translate((0, 0, .2 * k)) + q.extrude(.2).translate((0, 0, W - .2 * (k + 1)))
    return t


def outline(jaw):
    c = jaw + 2 * BUMP                                                                         # c = room for a thick rolled rim edge
    s = box(-LEG, 0, END, TOP) + box(c, c + INN, -10.3, TOP) + box(-LEG, c + INN, 0, TOP)         # outer leg, inner leg (short: clear of the wound filament), bridge
    top = CY + vw(FACE) / 2                                                                    # underside of the paws, on the outside
    s += box(FACE, 0, END, CY) + box(FACE, 0, CY, top + PAW)                                   # belly with the letters, paws
    s = off(off(off(s, .4), -.8), .4)
    s += (disc(-.9, -DEEP, .9 + BUMP) ^ box(-LEG, c, -20, 0)) + (disc(c + .9, -DEEP, .9 + BUMP) ^ box(0, c + INN, -20, 0))      # grip bumps, opposite each other
    s -= CS([[(0, -11), (-1.3, END), (-1.3, END - 1), (0, END - 1)]]) + CS([[(c, -12), (c + .9, -12), (c + .9, -10.4), (c, -9.7)]])      # lead-in
    return s, c


def y3d(dots, cap=4.4, pen=.85, deep=.35):      # "Y3D" cut into the outside face, readable from outside the spool; 1, 2, 3 dots under it = S, M, L
    w, h = 2.15, cap - pen; el = lambda cx, cy, rx, ry, a0, a1: [(cx + rx * np.cos(np.radians(a)), cy + ry * np.sin(np.radians(a))) for a in np.linspace(a0, a1, 25)]
    L = [[[(0, h), (w / 2, .48 * h), (w, h)], [(w / 2, .48 * h), (w / 2, 0)]], [[(.05 * w, h), (.95 * w, h), (.42 * w, .57 * h)] + el(.42 * w, .285 * h, .55 * w, .285 * h, 90, -145)], [[(0, 0), (0, h), (.3 * w, h)] + el(.3 * w, h / 2, .7 * w, h / 2, 90, -90) + [(0, 0)]]]
    g = CS(); step = w + pen + .62; x0 = -(3 * step - .62 - pen) / 2 + pen / 2 - pen / 2
    for i, letter in enumerate(L):
        for line in letter:
            for p, q in zip(line, line[1:]): g += (disc(p[0], p[1], pen / 2) + disc(q[0], q[1], pen / 2)).hull().translate((x0 + i * step, (ROOT + END) / 2 + .15 - h / 2))
    return g.extrude(deep + 1).transform(np.array([[0, 0, 1, FACE - 1], [0, 1, 0, 0], [1, 0, 0, W / 2]], float))


def side(s, x, deep): return s.extrude(deep).transform(np.array([[0, 0, 1, x], [0, 1, 0, 0], [1, 0, 0, W / 2]], float))      # a drawing on the outside face: (z from the middle, y) -> cut from x inwards
def tri(z, y, w, h): return CS([[(z - w / 2, y), (z + w / 2, y), (z, y + h)]])
def ell(z, y, a, b): return CS.circle(1, 48).scale((a, b)).translate((z, y))
def pen(P, w): return CS.batch_boolean([(disc(*p, w / 2) + disc(*q, w / 2)).hull() for p, q in zip(P, P[1:])], m.OpType.Add)


def kitten():      # a kitten that holds the yarn (owner: "more creative cool cute lovely but should be easy to use and reliable", then "multi colur"): returns ears (body), black drawing, pink drawing, plain cuts
    ears = side(tri(-3.7, TOP - .4, 4.9, 2.45) + tri(3.7, TOP - .4, 4.9, 2.45), -LEG, LEG)                                  # 45 degree sides: print without support, slide past anything
    eyes = ell(-2.75, -.55, 1.3, 1.5) + ell(2.75, -.55, 1.3, 1.5) - disc(-2.3, .1, .55) - disc(3.2, .1, .55) - disc(-3.25, -1.25, .3) - disc(2.25, -1.25, .3)      # big dark eyes, two bright spots each
    line = pen([(0, -2.6), (0, -3.05), (-.55, -3.45), (-1.15, -3.1)], .5) + pen([(0, -3.05), (.55, -3.45), (1.15, -3.1)], .5)      # mouth
    for s_ in (-1, 1): line += pen([(s_ * 4.6, -.95), (s_ * 5.75, -.7)], .5)                                                # whiskers
    pink = CS([[(0, -2.75), (.8, -1.95), (-.8, -1.95)]]) + ell(-4.55, -2.45, 1.0, .6) + ell(4.55, -2.45, 1.0, .6)          # nose, blushing cheeks
    pink += tri(-3.7, TOP - .1, 2.5, 1.25) + tri(3.7, TOP - .1, 2.5, 1.25)                                                # inside of the ears
    pt = CY + vw(FACE) / 2 + PAW                                                                                         # top of the paws
    hug = CS([[(-.45, pt - .85), (.45, pt - .85), (1.6, pt + .3), (-1.6, pt + .3)]])                                      # gap between the paws, 45 degrees: prints without support; the jaw under it stays whole
    hug += CS([[(-8, pt - 1.3), (-6.3, pt - 1.3), (-4.7, pt + .3), (-8, pt + .3)]]) + CS([[(6.3, pt - 1.3), (8, pt - 1.3), (8, pt + .3), (4.7, pt + .3)]])
    toes = m.Manifold.batch_boolean([m.Manifold.hull_points([(FACE + dx, y, W / 2 + z + dz) for dx, dz in ((-.1, -.45), (-.1, .45), (.4, 0)) for y in (pt - 1.45, pt + .2)]) for z in (-3.85, -2.7, 2.7, 3.85)], m.OpType.Add)
    hy = -10.35; heart = (disc(-.65, hy, .76) + disc(.65, hy, .76)) + (disc(-.65, hy, .76) + disc(.65, hy, .76) + disc(0, hy - 1.5, .2)).hull() - CS([[(0, hy + .1), (.65, hy + 1.1), (-.65, hy + 1.1)]])
    chin = m.Manifold.batch_boolean([m.Manifold.hull_points([(x, END + d, z) for x in (-9, 3) for d, z in ((-1, e - s_), (2.2, e - s_), (2.2, e), (0, e + 2.2 * s_), (-1, e + 2.2 * s_))]) for e, s_ in ((0, 1), (W, -1))], m.OpType.Add)
    D = .3                                                                                                              # colour sits 0.3 mm deep: a clean edge, and the thin spring stays strong
    return ears, side(eyes + line, -LEG - 1, 1 + D), side(pink, -LEG - 1, 1 + D) + side(heart, FACE - 1, 1.2), side(hug, -9, 9 - LEG - .75) + toes + chin


IDS = {}                    # which cutter made a wall -> its colour: 0 body, 1 black, 2 pink
def colours(q):             # one colour per triangle, from the cutter that left it: exact edges, nothing to paint by hand
    l = np.zeros(len(q.tri_verts), np.int8); R = np.asarray(q.run_index) // 3
    for i, k in enumerate(np.asarray(q.run_original_id)): l[R[i]:R[i + 1]] = IDS.get(int(k), 0)
    return l


def solid(jaw, size=0):
    s, c = outline(jaw); t = off(s, -.25)                                                                      # first and last 0.3 mm a little smaller: no squashed foot in the slot
    b = t.extrude(.3) + s.extrude(W - .6).translate((0, 0, .3)) + t.extrude(.3).translate((0, 0, W - .3))
    for z0, d in ((0, 1), (W, -1)):                                                                          # sloped ends on the inner leg and the top: the running filament slides over
        for a, n in (((c + .5, -12), (1, 0)), ((c + INN, .8), (0, 1))):
            P = [(c + .5, z0), (c + INN + .02, z0 + d * 2.6), (c + INN + 2, z0 + d * 2.6), (c + INN + 2, z0 - d), (c + .5, z0 - d)] if n[0] else [(.8, z0), (TOP + .02, z0 + d * 2.2), (TOP + 2, z0 + d * 2.2), (TOP + 2, z0 - d), (.8, z0 - d)]
            pts = [(p, y, z) for p, z in P for y in (-13., 3.)] if n[0] else [(x, p, z) for p, z in P for x in (0., c + 4)]
            b -= m.Manifold.hull_points(pts)
    b -= slot()
    if size: ears, black, pink, cut = kitten(); BLACK, PINK = (black + y3d(size)).as_original(), pink.as_original(); IDS[BLACK.original_id()] = 1; IDS[PINK.original_id()] = 2; b = b + ears - cut - BLACK - PINK; b -= m.Manifold.batch_boolean([m.Manifold.cylinder(3, .5, .5, 24).rotate((0, 90, 0)).translate((c + INN - .4, -3 - 1.7 * k, W / 2)) for k in range(size)], m.OpType.Add)      # size dots on the inner leg
    return b, s, c


def foot(s, w=3.0):          # own brim, one layer, only AROUND the clip: the slicer's brim fills the jaw and the filament mouth and is fiddly to pick out
    h = off(s, -.25).hull(); return (off(h, w) - off(h, -.05)).extrude(.2)     # touches the clip by 0.05 mm only: holds it down, peels off by hand


def numbers(jaw, lo, hi):
    y = np.linspace(0, DEEP, 4000); lev = (DEEP - y) ** 2; pb, pt_ = CY + vw(FACE) / 2, CY + vw(FACE) / 2 + PAW; t = np.where(-y > pt_, LEG, np.where(-y > CY + VW / 2, -FACE, np.where(-y > CY - VW / 2, -VX, -FACE)))
    ko = E_PLA * W / 12 / np.trapezoid(lev / t ** 3, y); ki = E_PLA * W / 12 / np.trapezoid(lev / INN ** 3, y); ks = ko * ki / (ko + ki); d = [a - jaw for a in (lo, hi)]
    mu, al, push = .3, np.arctan(VA / 2), 20.; N = push / (2 * (np.sin(al) + mu * np.cos(al))); I = np.pi * FIL ** 4 / 64; Fb = 48 * E_PLA * I * WAVE / 11 ** 3
    seat = VX - (FIL / np.cos(al) - VW) / VA
    return (f"grip {ks * d[0]:.0f}-{ks * d[1]:.0f} N (v4: same formula, leg {LEG} mm all the way, {E_PLA * W / 12 / np.trapezoid(lev / LEG ** 3, y):.0f} against {ko:.0f} N/mm); filament sits at x {seat:.2f}, slot mouth {FACE}; pressed in with {push:.0f} N it slides lengthwise only above about "
            f"{2 * mu * N + 2 * mu * Fb:.0f} N (V {2 * mu * N:.0f} + wave {2 * mu * Fb:.0f}), pulls straight out with about {2 * N * (mu * np.cos(al) - np.sin(al)) + 2 * mu * Fb:.0f} N; bends the filament {6 * WAVE * FIL / 11 ** 2 * 100:.1f} %")


if __name__ == "__main__":
    for i, (n, (jaw, lo, hi)) in enumerate(SIZES.items(), 1):
        b, s, c = solid(jaw, i); q = b.to_mesh(); v = np.asarray(q.vert_properties)[:, :3]; t = np.asarray(q.tri_verts); np.savez(O / f"clip_{n}.npz", v=v, f=t.astype(np.int32), l=colours(q)); g = (b + foot(s)).to_mesh(); np.savez(O / f"plate_{n}.npz", v=np.asarray(g.vert_properties)[:, :3], f=np.asarray(g.tri_verts).astype(np.int32), l=colours(g))
        print(f"{n}: rims {lo}-{hi} mm | {np.ptp(v, 0).round(1)} mm, {b.volume() * 1.24e-3:.2f} g, bodies {len(b.decompose())}, {b.status()} | {numbers(jaw, lo, hi)}")
    if len(sys.argv) > 3 and sys.argv[1] == "plate":
        V, F, C, k, o = [], [], [], 0, 0; todo = [n for q in sys.argv[2].split(",") for n in [q.split("=")[0]] * int(q.split("=")[1])]; col = int(np.ceil(np.sqrt(len(todo) * 1.6)))
        for n in todo:
            z = np.load(O / f"plate_{n}.npz"); v = z["v"].copy(); v[:, :2] -= (v[:, :2].min(0) + v[:, :2].max(0)) / 2; v[:, :2] += ((k % col) * 20., (k // col) * 28.); V.append(v); F.append(z["f"] + o); C.append(z["l"]); o += len(v); k += 1
        V = np.vstack(V); F = np.vstack(F).astype(np.int32); np.savez(sys.argv[3], v=V, f=F, l=np.concatenate(C)); print("plate", todo, np.ptp(V, 0).round(0))
