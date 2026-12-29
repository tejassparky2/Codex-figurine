"""seat.py : spring seats of the wobble heads (order 61).  Owner 29 Dec 2026: "make sure the spring goes in perfectly and it wobbles and it won't come out".
Ring groove 10.0 / 7.6 mm, 3.5 mm deep = the size he tested (warm the spring end 2-3 s, press in, + super glue).
NECK (owner's idea 29 Dec: a holder on both sides): the whole neck is its own skin-coloured piece with an off-centre stem, glued into the collar (0.15 mm gap), so the seam lies at the neckline. It is printed standing, groove up.
NECK: 13.4 mm, goes up INTO the head; the groove lies in a small well in its top (guides the spring, hides it) (body is printed standing, so the groove prints exactly like the test).
HEAD: the groove is NOT printed inside the head (it would hang upside down over support).  It sits in a separate round PLUG, printed lying flat with the groove up; the spring goes into the plug in the open hand,
then the plug is super-glued into the pocket (0.2 mm gap all round, 45 degree cone stops it at the right depth).  zt = neck top, plug face = zt + 15 (free spring)."""
import math
import manifold3d as mf
SEATS = {'w': (-21.0, 1.2, 75.0, 5.0), 'm': (27.3, 5.0, 97.0, 6.0)}          # x, y, seat height, well depth (her, him)
M = mf.Manifold; mf.set_circular_segments(128)
GO, GI, DEEP, FREE, RECESS, NECK, POCK, GAP, PLUG, PD = 10.0, 7.6, 3.5, 15.0, 11.6, 13.4, 17.0, .20, 6.0, 13.0
cyl = lambda d, h, z=0, d2=None: M.cylinder(h, d / 2, (d if d2 is None else d2) / 2).translate((0, 0, z))


def groove(z, up):                                     # ring groove opening at z, small lead-in; its bottom 1.1 mm is wider than its mouth (10.8 / 6.8): glue and melted plastic set there like a foot, the spring cannot be pulled out
    b = z + DEEP - 1.1 if up else z - DEEP; f = cyl(GO + .8, 1.1, b) - cyl(GI - .8, 3, b - 1)
    return f + _ring(z, up)


def _ring(z, up):
    if up: return cyl(GO, DEEP, z - .01) - cyl(GI, DEEP + 1, z - .5) + (cyl(GO + .8, .4, z - .01, GO) - cyl(GI, .6, z - .1))
    return cyl(GO, DEEP + .01, z - DEEP) - cyl(GI, DEEP + 1, z - DEEP - .5) + (cyl(GO, .41, z - .4, GO + .8) - cyl(GI, .6, z - .5))


def neck(x, y, z0, zt, foot=None, sink=0.):            # neck from z0; the spring seat zt lies `sink` mm below its rim, so the rim hides the spring; foot = (z, dia): thinner start inside the body
    n = cyl(NECK, zt + sink - z0, z0)
    if foot: n = cyl(foot[1], z0 - foot[0] + .01, foot[0], NECK) + n
    g = groove(zt, False) + ((cyl(RECESS, sink + 1, zt - .001) + cyl(RECESS, .5, zt + sink - .5, RECESS + .8)) if sink else M()); return n.translate((x, y, 0)), g.translate((x, y, 0))


def pocket(x, y, zm, zt):                              # hole in the head: wide mouth at zm so the head can lean, plug seat 13.4 mm, cone roof (prints without support)
    c = zt + FREE; s = c + PLUG - 1.5; h = PD + 2 * GAP; k = (POCK - h) / 2; return (cyl(20.5, c - k - zm, zm, POCK) + cyl(POCK, k + .001, c - k - .001, h) + cyl(h, s - c + .001, c) + cyl(h, h / 2 - 1, s - .001, 2.) + cyl(20.5, 6, zm - 6)).translate((x, y, 0))


def plug(x=0, y=0, zt=-FREE):                          # as it sits in the head: groove looks down; 3 holes from behind: see that the wire is right down, drop super glue on it
    c = zt + FREE; d = PD; return (cyl(d, PLUG - 1.5, c) + cyl(d, 1.5, c + PLUG - 1.501, d - 3) - groove(c, True) - M.batch_boolean([cyl(1.6, 9, c + 1).translate((4.4 * math.cos(k * 2.0944), 4.4 * math.sin(k * 2.0944), 0)) for k in range(3)], mf.OpType.Add)).translate((x, y, 0))


def collar(x, y, zt, sink):                            # thin black ring inside the head that reaches 0.8 mm below the neck rim: closes the view on the spring where jaw or ear end higher
    c = zt + FREE; k = (POCK - PD - 2 * GAP) / 2; z = zt + sink - .8; return (cyl(19.2, c - k - z, z) - cyl(16.8, 40, z - 5)).translate((x, y, 0))


FOOT = {'w': (70.0, 8.0, -1.5), 'm': (84.0, 12.0, -.7)}        # shoulder height, stem diameter, stem moved to the front (fits only one way round); 4.2 mm cone, 5 mm stem


def neck_shape(k, g=0., up=0.):                        # g = gap for the hole in the body
    x, y, zt, sink = SEATS[k]; z, d, o = FOOT[k]; disc = lambda r, h, dy=0: M.cylinder(.01, r).translate((0, dy, h)); s = d / 2 + g
    return (cyl(NECK + 2 * g, zt + sink - z + up, z) + M.batch_hull([disc(NECK / 2 + g, z), disc(s, z - 4.2, o)]) + cyl(2 * s, 5.01 + 2 * g, z - 9.2 - 2 * g).translate((0, o, 0))).translate((x, y, 0))


def neck_part(k): x, y, zt, sink = SEATS[k]; return neck_shape(k) - neck(x, y, zt - 5, zt, sink=sink)[1]
