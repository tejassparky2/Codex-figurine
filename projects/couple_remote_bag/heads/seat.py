"""seat.py : spring seats of the wobble heads (order 61), v3 of 29 Dec 2026 ~22:30.
Owner: "make sure the spring goes in perfectly and it wobbles and it won't come out" / "The previous one didn't hold correctly through i heated spring and put in it" / "Super glue holds this srping well?"
-> neither heat nor glue on the thin smooth wire is trusted any more: the last ring of the spring is LOCKED under a small plastic disc, and only plastic is glued to plastic.
SPRING measured on his photos: 9.5 mm wide, wire 0.55, 21.3 long, one ring every 4.8 mm, last ring closed.
HOLDER: flat seat with a 0.65 mm deep track for the last ring, a middle and a rim round it.  DISC 11.2 x 1.0 mm with a 120 degree notch: slides in between the last two rings from the side (the wire goes up through the
notch), glued on middle and rim.
NECK = holder of the body: its own skin-coloured piece with an off-centre stem, glued into the collar (0.15 mm gap), seam at the neckline; its rim stands round the spring and hides it.  PLUG = holder of the head.
Both are printed with the seat up.  zt = seat height of the neck; the plug seat is FREE above it."""
import math
import manifold3d as mf
SEATS = {'w': (-21.0, 1.2, 75.0, 5.0), 'm': (27.3, 5.0, 97.0, 6.0)}          # x, y, seat height, well depth (her, him)
M = mf.Manifold; mf.set_circular_segments(128)
GO, GI, DEEP, FREE, RECESS, NECK, POCK, GAP, PLUG, PD = 10.2, 7.8, .65, 20.3, 11.6, 13.4, 17.0, .20, 3.4, 13.0; DISC, DTH = 11.2, 1.0
cyl = lambda d, h, z=0, d2=None: M.cylinder(h, d / 2, (d if d2 is None else d2) / 2).translate((0, 0, z))


def groove(z, up):                                     # the flat track for the last ring, open at z
    return cyl(GO, DEEP, z - .01) - cyl(GI, 3, z - 1) if up else cyl(GO, DEEP + .01, z - DEEP) - cyl(GI, 3, z - DEEP - 1)


def disc():                                            # lock disc, lying flat; notch of 120 degrees for the rising wire, open to the edge
    n = [(0, 0)] + [(9 * math.cos(math.radians(q)), 9 * math.sin(math.radians(q))) for q in range(-60, 61, 6)]; w = M.extrude(mf.CrossSection([n]), 3).translate((0, 0, -1)); return cyl(DISC, DTH) - (w - cyl(2 * 3.7, 5, -2))


def neck(x, y, z0, zt, foot=None, sink=0.):            # neck from z0; the spring seat zt lies `sink` mm below its rim, so the rim hides the spring; foot = (z, dia): thinner start inside the body
    n = cyl(NECK, zt + sink - z0, z0)
    if foot: n = cyl(foot[1], z0 - foot[0] + .01, foot[0], NECK) + n
    g = groove(zt, False) + ((cyl(RECESS, sink + 1, zt - .001) + cyl(RECESS, .5, zt + sink - .5, RECESS + .8)) if sink else M()); return n.translate((x, y, 0)), g.translate((x, y, 0))


def _one(m):                                           # parts that only touch leave a skin of zero thickness (29 Dec: the plug hole was closed): everything must be one piece
    assert len(m.decompose()) == 1, [round(q.volume(), 1) for q in m.decompose()]; return m


def pocket(x, y, zm, zt):                              # hole in the head: wide mouth at zm so the head can lean, plug seat 13.4 mm, cone roof (prints without support)
    c = zt + FREE; s = c + PLUG - 1.5; h = PD + 2 * GAP; k = (POCK - h) / 2; return _one(cyl(20.5, c - k - zm, zm, POCK) + cyl(POCK, k + .02, c - k - .02, h) + cyl(h, s - c + .04, c - .02) + cyl(h, h / 2 - 1, s - .02, 2.) + cyl(20.5, 6.02, zm - 6)).translate((x, y, 0))


def plug(x=0, y=0, zt=-FREE):                          # as it sits in the head: seat looks down
    c = zt + FREE; d = PD; return (cyl(d, PLUG - 1.5, c) + cyl(d, 1.5, c + PLUG - 1.501, d - 3) - groove(c, True)).translate((x, y, 0))


def collar(x, y, zt, sink):                            # thin black ring inside the head that reaches 0.8 mm below the neck rim: closes the view on the spring where jaw or ear end higher
    c = zt + FREE; k = (POCK - PD - 2 * GAP) / 2; z = zt + sink - .8; return (cyl(19.2, c - k - z, z) - cyl(16.8, 40, z - 5)).translate((x, y, 0))


FOOT = {'w': (70.0, 9.5, -1.5), 'm': (84.0, 12.0, -.7)}        # shoulder height, stem diameter, stem moved to the front (fits only one way round); 4.2 mm cone, 5 mm stem


def neck_shape(k, g=0., up=0.):                        # g = gap for the hole in the body
    x, y, zt, sink = SEATS[k]; z, d, o = FOOT[k]; disc = lambda r, h, dy=0: M.cylinder(.01, r).translate((0, dy, h)); s = d / 2 + g
    return (cyl(NECK + 2 * g, zt + sink - z + up, z) + M.batch_hull([disc(NECK / 2 + g, z), disc(s, z - 4.2, o)]) + cyl(2 * s, 5.01 + 2 * g, z - 9.2 - 2 * g).translate((0, o, 0))).translate((x, y, 0))


def neck_part(k): x, y, zt, sink = SEATS[k]; return neck_shape(k) - neck(x, y, zt - 5, zt, sink=sink)[1]
