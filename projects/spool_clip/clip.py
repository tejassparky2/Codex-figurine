"""clip.py : spool clip that stays on the rim and locks the loose filament end (owner 2026-12-23).
One flat outline, printed lying on its side: the layers follow the U, so it bends without splitting, and it needs no support.   python clip.py
x = across the rim (minus = outside of the spool), y = away from the spool centre, extruded along the rim.  jaw = gap between the two grip bumps with nothing in it.
The filament mouth looks to the OUTSIDE of the spool: while printing, the running filament between the two rims can never fall into it."""
import numpy as np, manifold3d as m
from pathlib import Path
O = Path(__file__).resolve().parent; W = 12.0; FIL = 1.75; E_PLA = 3000.0; CS = m.CrossSection; J = m.JoinType.Round
LEG, BUMP, DEEP, HOLE, MOUTH, ARM, CX, CY = 1.8, .7, 8.5, 1.85, 1.5, 1.05, -.75, 2.95
SIZES = {"S": (1.8, 2.0, 2.8), "M": (2.6, 2.8, 3.6), "L": (3.4, 3.6, 4.5)}      # jaw, thinnest rim, thickest rim


def box(x0, x1, y0, y1): return CS([[(x0, y0), (x1, y0), (x1, y1), (x0, y1)]])
def disc(x, y, r): return CS.circle(r, 96).translate((x, y))
def off(s, d): return s.offset(d, J, 2.0, 64)


def outline(jaw, notches=0):
    c = jaw + 2 * BUMP; x0 = CX - 1.75; top = CY + .25 + ARM                                                          # c = room for a thick rolled rim edge
    s = box(-LEG, 0, -12.5, 2.3) + box(c, c + LEG, -10.8, 2.3) + box(x0, c + LEG, 0, 2.3)                              # outer leg, inner leg (short: clear of the wound filament), bridge
    s += box(c, c + LEG, 0, top) + box(CX, c + LEG, CY + .25, top) + (disc(CX, CY, HOLE / 2 + 1.15) ^ box(x0, c + LEG, 0, 9))      # post, spring arm, ring round the filament
    s = off(off(off(s, .5), -1.0), .5)                                                                               # soft corners in and out
    s += (disc(-.9, -DEEP, .9 + BUMP) ^ box(-LEG, c, -20, 0)) + (disc(c + .9, -DEEP, .9 + BUMP) ^ box(0, c + LEG, -20, 0))      # grip bumps, opposite each other
    s -= CS([[(0, -10.6), (-.9, -12.6), (-.9, -14), (0, -14)]]) + CS([[(c, -14), (c + .9, -14), (c + .9, -10.9), (c, -9.9)]])     # lead-in
    s -= disc(CX, CY, HOLE / 2) + box(CX - 9, CX, CY - MOUTH / 2, CY + MOUTH / 2) + box(CX, c + .6, CY - .25, CY + .25)      # filament hole, mouth, slot that lets the arm bend
    s -= CS([[(CX - 1.05, CY + MOUTH / 2), (CX - 3.2, CY + MOUTH / 2 + 1.5), (CX - 3.2, CY - MOUTH / 2 - 1.5), (CX - 1.05, CY - MOUTH / 2)]])      # funnel
    for k in range(notches): s -= disc(-LEG - .25, -3.2 - 1.6 * k, .6)                                                 # 1, 2, 3 grooves on the back = S, M, L
    return s, c


def solid(jaw, notches=0):
    s, c = outline(jaw, notches); t = off(s, -.25)                                                                    # first and last 0.3 mm a little smaller: no squashed foot in the slot
    return t.extrude(.3) + s.extrude(W - .6).translate((0, 0, .3)) + t.extrude(.3).translate((0, 0, W - .3)), s, c


def foot(s, w=3.0):          # own brim, one layer, only AROUND the clip: the slicer's brim fills the jaw and the filament mouth and is fiddly to pick out
    h = off(s, -.25).hull(); return (off(h, w) - off(h, -.05)).extrude(.2)     # touches the clip by 0.05 mm only: holds it down, peels off by hand


def numbers(jaw, lo, hi):
    L = DEEP + 1.1; k = 3 * E_PLA * (W * LEG ** 3 / 12) / L ** 3; d = [(t - jaw) / 2 for t in (lo, hi)]; La = jaw + 2 * BUMP + .6 - CX; q = FIL - MOUTH
    return f"grip {k * d[0]:.0f}-{k * d[1]:.0f} N, bend at most {150 * LEG * d[1] / L ** 2:.1f} %; filament snaps in with about {3 * E_PLA * (W * ARM ** 3 / 12) / La ** 3 * q:.0f} N, bend {150 * ARM * q / La ** 2:.1f} %"


if __name__ == "__main__":
    for i, (n, (jaw, lo, hi)) in enumerate(SIZES.items(), 1):
        b, s, c = solid(jaw, i); q = b.to_mesh(); v = np.asarray(q.vert_properties)[:, :3]; t = np.asarray(q.tri_verts); g = (b + foot(s)).to_mesh(); vg = np.asarray(g.vert_properties)[:, :3]; tg = np.asarray(g.tri_verts); np.savez(O / f"plate_{n}.npz", v=vg, f=tg.astype(np.int32)); np.savez(O / f"clip_{n}.npz", v=v, f=t.astype(np.int32), l=np.zeros(len(t), np.int8))
        print(f"{n}: rims {lo}-{hi} mm | {np.ptp(v, 0).round(1)} mm, {b.volume() * 1.24e-3:.2f} g, bodies {len(b.decompose())}, {b.status()} | {numbers(jaw, lo, hi)}")
    import sys                                                                                                       # plate: clip.py plate S=2,M=2,L=2 OUT.npz
    if len(sys.argv) > 3 and sys.argv[1] == "plate":
        V, F, k, o = [], [], 0, 0; todo = [n for q in sys.argv[2].split(",") for n in [q.split("=")[0]] * int(q.split("=")[1])]; col = int(np.ceil(np.sqrt(len(todo) * 1.6)))
        for n in todo:
            z = np.load(O / f"plate_{n}.npz"); v = z["v"].copy(); v[:, :2] -= (v[:, :2].min(0) + v[:, :2].max(0)) / 2; v[:, :2] += ((k % col) * 20., (k // col) * 28.); V.append(v); F.append(z["f"] + o); o += len(v); k += 1
        V = np.vstack(V); F = np.vstack(F).astype(np.int32); np.savez(sys.argv[3], v=V, f=F, l=np.zeros(len(F), np.int8)); print("plate", todo, np.ptp(V, 0).round(0))
