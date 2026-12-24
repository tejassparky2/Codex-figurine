"""key.py : Aeternum keychain from the customer's picture (owner 2026-12-24 "Make this Keychain quick").  Medallion 40 x 4 mm, red loop, ring 32 / 38 mm.
Logo traced from the picture: the medallion flattened by its ellipse, 1 unit = radius of the black circle line (16.3 mm).  Text a little taller and gaps at least 0.5 mm, so a 0.4 nozzle prints it.
v2 (owner: "Just make 1 piece ... just need to look same as Keychain in tbat photo"): ONE print, nothing to put together.  The ring is printed already THROUGH the loop and swings: it lies on the plate, only inside the loop
its underside is 1.2 mm up and bridges over the loop's floor (0.6 mm air).  Hook joint in the ring: twist the ends sideways to open it for keys."""
import numpy as np, manifold3d as m3, os
from matplotlib.textpath import TextPath
from matplotlib.font_manager import FontProperties
H = os.path.dirname(os.path.abspath(__file__)); M, CS = m3.Manifold, m3.CrossSection; NZ = m3.FillRule.NonZero; RJ = m3.JoinType.Round; U = 16.3
def poly(P): P = np.array(P, float); a = np.sum(P[:, 0] * np.roll(P[:, 1], -1) - P[:, 1] * np.roll(P[:, 0], -1)); return CS([P if a > 0 else P[::-1]], NZ)
def add(L): return CS.batch_boolean(list(L), m3.OpType.Add)
def circ(r, x=0, y=0, n=256): return CS.circle(r, n).translate((x, y))
def ext(c, z0, z1): return M.extrude(c, z1 - z0).translate((0, 0, z0))
def union(L): return M.batch_boolean(list(L), m3.OpType.Add)
def line(p, q, r): return CS.batch_hull([circ(r, *p, n=32), circ(r, *q, n=32)])
u = lambda P: [(x * U, y * U) for x, y in P]; GAP, TIP = .5, .22                                # smallest silver gap, half width of a blade tip (mm)
SLANT = np.tan(np.radians(12))
def glyph(ch, w, x0, x1, y0, y1):
    fp = FontProperties(fname=H + f"/../clock_aeternum_quote/match/font/mi{w}.ttf"); P = [p[:-1] if np.allclose(p[0], p[-1]) else p for p in TextPath((0, 0), ch, 100, prop=fp).to_polygons(closed_only=False)]; P = [p for p in P if len(p) > 2]
    P = [np.c_[p[:, 0] - SLANT * p[:, 1], p[:, 1]] for p in P]                                                       # the file is Montserrat Italic: set upright
    a = CS(P, NZ); a = a if a.area() > 0 else CS([p[::-1] for p in P], NZ); b = a.bounds(); return a.translate((-b[0], -b[1])).scale(((x1 - x0) / (b[2] - b[0]), (y1 - y0) / (b[3] - b[1]))).translate((x0, y0))
# ---- logo (units of the circle line)
blade = poly(u([(-.885, -.105), (-.5, .047), (-.08, .213), (.2, .337), (.5, .455), (.71, .527), (.4, .352), (.2, .232), (.0, .135), (-.1, .113), (-.5, .0)])) + line(*u([(-.875, -.1), (-.6, .003)]), TIP) + line(*u([(.70, .52), (.5, .43)]), TIP)
keep = blade.offset(GAP, RJ)
low = poly(u([(-.735, -.1), (-.09, .083), (-.03, .03), (-.13, -.045), (-.17, -.02)])) + line(*u([(-.725, -.095), (-.5, -.045)]), TIP)
upA = poly(u([(-.79, .05), (-.2, .335), (-.12, .36), (-.12, .285), (-.25, .243), (-.5, .145)])) + line(*u([(-.78, .055), (-.6, .135)]), TIP)
upB = poly(u([(-.63, .168), (-.285, .372), (-.24, .357), (-.45, .254)])) + line(*u([(-.62, .175), (-.27, .358)]), TIP)
O = circ(.335 * U, .1 * U, .205 * U) - circ(.225 * U, .1 * U, .205 * U)
cutL = poly(u([(-.5, .243 - .25 * .39), (-.25, .243), (0, .34), (-.02, .0), (-.09, .083), (-.5, -.04)]))             # the O is open on the left, where the blades come in
ring_ = (O - cutL) ; logo = add([blade, (add([ring_, low, upA]) - keep), upB - upA.offset(GAP * .9, RJ) - O.offset(GAP, RJ)])
logo = logo.offset(.1, RJ).offset(-.28, RJ).offset(.18, RJ)                              # no nibs, no needle ends
Y0, Y1 = -.402, -.177; big = [glyph(c, 700, a * U, b * U, Y0 * U, Y1 * U) for c, a, b in (("A", -.80, -.590), ("E", -.565, -.42), ("T", -.40, -.235), ("E", -.21, -.065), ("R", -.035, .135), ("N", .165, .335), ("U", .37, .535), ("M", .57, .79))]
y0, y1 = -.622, -.472; small = [glyph(c, 700, a * U, b * U, y0 * U, y1 * U) for c, a, b in (("R", -.475, -.355), ("A", -.315, -.17), ("C", -.115, .005), ("I", .068, .103), ("N", .16, .285), ("G", .345, .47))]
ym = (y0 + y1) / 2; dash = [line((s * .555 * U, ym * U), (s * .68 * U, ym * U), .26) for s in (-1, 1)]
circle = circ(16.6, n=360) - circ(16.0, n=360); ink = add([logo, *big, *small, *dash, circle])
# ---- medallion + loop
R, T, LW, YC = 20.0, 4.0, 6.5, 22.0                                                          # loop: 6.5 mm wide (owner "The loop seems so big": was 9 x 8.8 x 7.5 mm); ring centre line at YC inside it
HY0, HY1, FLOOR, HTOP, WALL = -2.0, 2.35, .6, 4.9, 1.2                                         # hole in the loop: 4.35 x 4.3 mm
def disc(r, z1, c0=.25, c1=.5): return M.revolve(poly([(0, 0), (r - c0, 0), (r, c0), (r, z1 - c1), (r - c1, z1), (0, z1)]), 360)
sect = lambda ang, r0, r1, w: poly([(r * np.cos(t), r * np.sin(t)) for r, tt in ((r0, 1), (r1, -1)) for t in np.radians(ang) + tt * np.linspace(w / 2 / 19, -w / 2 / 19, 9)])
notch = add([sect(a, 17.35, 23, 5.0) for a in (160, 20, -40, -90, -140)]); body = disc(R, T) - ext(notch, 2.4, 9)
ya, yb = YC + HY0, YC + HY1; ym_ = (ya + yb) / 2; ho = (yb - ya) / 2
hol2 = (poly([(ya, FLOOR), (yb, FLOOR), (yb, 3.4), (ya, 3.4)]) + CS.circle(1, 96).scale((ho, HTOP - 3.4)).translate((ym_, 3.4))).offset(-.5, RJ).offset(.5, RJ)      # (y, z), arched roof
tube = (hol2.offset(WALL, RJ) + poly([(ya, 0), (yb, 0), (yb, 2), (ya, 2)]) + poly([(17.6, 0), (ya + .3, 0), (ya + .3, 4.6), (ya - .8, 4.6), (18.2, 4.0), (17.6, 4.0)])) ^ poly([(10, 0), (40, 0), (40, 20), (10, 20)])
tube = tube + poly([(yb, 0), (yb + .7, 0), (yb + WALL, .5), (yb + WALL, 3), (yb, 3)])
X = lambda c, w: M.extrude(c, w).transform(np.array([[0, 0, 1, -w / 2], [1, 0, 0, 0], [0, 1, 0, 0]], float))
hole = X(hol2, LW + 2); loop = X(tube, LW)
foot = ext(poly([(-2.0, 19.1), (2.0, 19.1), (3.6, 14.0), (-3.6, 14.0)]), .8, 3.2); loopz = M.cube((LW, 14, 12)).translate((-LW / 2, 18.7, 0))
red = ((loop ^ loopz) + foot) - hole; silver = body - red - hole; black = (ext(ink, T - .6, T) + (ext(notch ^ circ(R), 2.0, 2.4) ^ disc(R, T))) - red - hole; silver = silver - black
# ---- ring: radial 16 .. 19, 3.6 high, hook joint at 62 deg (opens), the same hook without gap at -48 deg (black and red locked)
R0, R1, HR = 16.0, 19.0, 3.6; XB = 5.6; YB = (np.sqrt(R1 ** 2 - XB ** 2) + np.sqrt(R0 ** 2 - XB ** 2)) / 2; YR = YC + YB; ZUP, SUP = 1.2, 4.3;      # the ring is straight for 11 mm at the loop: a curved line sags in the air, a straight one bridges
RM = 17.5; PLAY = .16
def hook(z, gap, side):          # region belonging to the part on the +s side (side 1) or the -s side, near a joint; (r - R0, s) -> polygon
    w = .45 * max(0, 1 - abs(z - HR / 2) / .9); P = [(4.5, -2.6), (.95 + w, -2.6), (.85 + w, -1.2), (1.3 + w, -1.3), (1.3 + w, 1.3), (1.75 + w, 1.2), (1.85 + w, 2.6), (-1.5, 2.6)]
    far = 14.0; c = poly(P + [(-1.5, far), (4.5, far)]); return c.offset(-gap / 2, m3.JoinType.Miter)
def bend(c, a0): return CS([np.c_[(R0 + p[:, 0]) * np.cos(np.radians(a0) + p[:, 1] / RM), (R0 + p[:, 0]) * np.sin(np.radians(a0) + p[:, 1] / RM)] for p in dense(c)], NZ)
def dense(c):
    o = []
    for p in c.to_polygons():
        q = []
        for a, b in zip(p, np.roll(p, -1, 0)): n = max(1, int(np.hypot(*(b - a)) / .5)); q += [a + (b - a) * k / n for k in range(n)]
        o.append(np.array(q))
    return o
def flip(c): return CS([p[::-1] * (1, -1) for p in c.to_polygons()], NZ)
A_OPEN, A_FIX = 62.0, -48.0; ringR, ringB = [], []; prof = lambda z: (.25 - z if z < .25 else .45 - (HR - z) if z > HR - .45 else 0)
for k in range(int(round(HR / .2))):
    zc = (k + .5) * .2; ch = max(0, prof(zc)); g = .28 * max(0, 1 - abs(zc - HR / 2) / .35); an = circ(R1 - ch - g, n=360) - circ(R0 + ch, n=360); bar = poly([(-XB, -YB - 1.5 + ch + g), (XB, -YB - 1.5 + ch + g), (XB, -YB + 1.5 - ch), (-XB, -YB + 1.5 - ch)])
    an = ((an - poly([(-XB, -25), (XB, -25), (XB, -8), (-XB, -8)])) + bar.offset(.02)).offset(.6, RJ).offset(-1.2, RJ).offset(.6, RJ)
    mid = poly([(0, 0)] + [(30 * np.cos(t), 30 * np.sin(t)) for t in np.radians(np.linspace(A_FIX + 15, A_OPEN - 15, 40))])                      # plain red part between the joints
    fix = bend(hook(zc, 0, 1), A_FIX)                                                         # red grows from the fixed joint upward in angle
    opn = bend(flip(hook(zc, 0, 1)), A_OPEN)                                                 # and reaches the open joint from below
    redz = add([mid, fix, opn]) ^ an
    # the gap: a band of PLAY along the open joint only
    e = hook(zc, 0, 1); band = bend(flip(e.offset(PLAY / 2, m3.JoinType.Miter) - e.offset(-PLAY / 2, m3.JoinType.Miter)), A_OPEN) ^ bend(poly([(-1, -4), (4, -4), (4, 4), (-1, 4)]), A_OPEN)
    lift = SUP + max(0, (ZUP - zc)) if zc < ZUP else 0                                            # inside the loop the ring starts at ZUP, 45 degree ends
    if lift: an = an - poly([(-lift, -25), (lift, -25), (lift, -8), (-lift, -8)])
    ringR.append(ext((redz ^ an) - band, k * .2, (k + 1) * .2)); ringB.append(ext(an - redz - band, k * .2, (k + 1) * .2))
rr, rb = union(ringR).translate((0, YR, 0)), union(ringB).translate((0, YR, 0))
def arr(x): q = x.to_mesh(); return np.array(q.vert_properties[:, :3], float), np.array(q.tri_verts, np.int32)
if __name__ == "__main__":
    for n, p in (("silver", silver), ("black", black), ("red", red), ("ringred", rr), ("ringblack", rb)): v, f = arr(p); np.savez(f"{H}/w/k_{n}.npz", v=v, f=f); print(n, len(p.decompose()), "pieces", round(p.volume()), "mm3", np.ptp(v, 0).round(2))
    print("overlap", [round((a ^ b).volume(), 3) for a, b in ((silver, black), (silver, red), (black, red), (rr, rb))]); rg = rr + rb; bd = silver + black + red
    from scipy.spatial import cKDTree                                                         # min_gap() takes minutes on meshes like these
    near = M.cube((26, 16, 9), False).translate((-13, 16, -.5)); rn, bn = rg ^ near, bd ^ near; pr, pb = (arr(q.refine_to_length(.25))[0] for q in (rn, bn)); pr = pr[abs(pr[:, 0]) < 11]; g_, k_ = cKDTree(pb).query(pr); i_ = g_.argmin()
    print("ring against the rest: touch", round((rg ^ bd).volume(), 3), "| smallest air", round(float(g_[i_]), 2), "mm at", pr[i_].round(1))
    ax = np.array([0, YC + .1, 2.5]); big_ = M.cylinder(11, 23, 23, 180); bd2 = bd                    # does the ring swing?  turned about the loop, moved a little if it needs to
    for a in (15, 30, 45, 60, 90, 120, 150, 175):
        q = rg.translate(tuple(-ax)).rotate((a, 0, 0)).translate(tuple(ax)); o = []
        for dy, dz in ((0, 0), (0, .4), (.4, 0), (.4, .4), (-.4, 0), (.8, .4), (.8, 0), (0, .8), (.4, -.4), (-.4, .4), (0, -.4), (.8, .8)):
            o.append((round((q.translate((0, dy, dz)) ^ bd2).volume(), 2), dy, dz))
            if o[-1][0] < .02: break
        print("swing", a, "deg: overlap", *min(o))
    from PIL import Image, ImageDraw
    S = 38; im = Image.new("RGB", (1640, 1640), "#8C979D"); d = ImageDraw.Draw(im)
    for p in sorted(ink.to_polygons(), key=lambda a: -abs(np.sum(a[:, 0] * np.roll(a[:, 1], 1) - a[:, 1] * np.roll(a[:, 0], 1)))): ar = np.sum(p[:, 0] * np.roll(p[:, 1], -1) - p[:, 1] * np.roll(p[:, 0], -1)); d.polygon([(820 + x * S, 820 - y * S) for x, y in p], fill="#0E0E10" if ar > 0 else "#8C979D")
    im.resize((820, 820)).save(H + "/w/logo.png")
