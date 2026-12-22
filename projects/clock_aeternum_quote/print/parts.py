"""Aeternum clock (order 47), PRINTABLE parts at 200 mm.  SHOW PIECE: no movement, no battery, hands fixed at the time of the render (owner 2026-12-23 "just a show piece").  python parts.py  -> parts/*.npz (print pose, z=0) + clock_assembled.npz (for pictures) + checks.
Outlines, heights and lettering come from ../match/clock.py (the approved render); 1 unit = U mm.  z = 0 is the render's dial plane, viewer = +z.
Stack, all glue faces flat:  housing (red, printed front down) | dial + bezel stand on its flat front | red ring lies on the dial, its 4 lobes fill the bezel windows | black lip on the ring's shelf | clear disc 150 x 2 mm on the lip."""
import json, os, sys, time, numpy as np, manifold3d as m3; T0 = time.time()
from scipy.spatial import cKDTree
from matplotlib.textpath import TextPath; from matplotlib.font_manager import FontProperties
M, CS = m3.Manifold, m3.CrossSection; NZ = m3.FillRule.NonZero
H = os.path.dirname(os.path.abspath(__file__)); MT = H + "/../match"; U = 100 / 1.4975
WHITE, BLACK, RED = 0, 1, 2
ZP = -3.34          # housing front plane, as in the render
TD = 2.60; ZD = ZP + TD          # dial plate, its top
GAP = 0.20          # every side joint
RB = 1.202 * U      # inner radius of the bezel
ZS = 6.7            # shelf the black lip stands on
ZG = 9.4; ZR = 10.4 # clear disc seat, lip rim top
RG = 75.2           # clear disc pocket radius (150 mm disc)
WINS = [(20.5, 64.5), (118.5, 159.5), (200.5, 242.5), (297.5, 339.5)]; ACC = [(-15, 15), (69.5, 113.5), (165, 195), (248, 292)]
PINS = [42, 138, 222, 312]; RPIN = 93.4     # the 4th is off the pattern: goes together one way only
cam = json.load(open(MT + "/cam.json")); C = np.array(cam["C"])
def on(P, h): P = np.c_[np.array(P, float), np.zeros(len(P))]; return (C + (P - C) * ((C[2] - h) / C[2]))[:, :2]
def K(L, h): L = np.array(L, float); return on(np.c_[L[:, 0] / 1133.33 - 1, .58 - L[:, 1] / 1133.33], h) * U
def cs(polys): return CS([np.asarray(p, float) for p in polys], NZ)
def poly(P):
    P = np.asarray(P, float); a = np.sum(P[:, 0] * np.roll(P[:, 1], -1) - P[:, 1] * np.roll(P[:, 0], -1)); return cs([P if a > 0 else P[::-1]])
def circ(r, x=0, y=0, n=360): return CS.circle(r, n).translate((x, y))
def ext(c, z0, z1): return M.extrude(c, z1 - z0).translate((0, 0, z0))
def rev(prof, seg=720, a0=0, a1=360): return M.revolve(poly(np.array(prof, float)), seg, a1 - a0).rotate((0, 0, a0))
def union(L): return M.batch_boolean(list(L), m3.OpType.Add)
def smooth_poly(P, keep):
    P = np.array(P, float); n = len(P); out = []
    for i in range(n):
        p1, p2 = P[i], P[(i + 1) % n]; p0 = p1 - (p2 - p1) if i in keep else P[i - 1]; p3 = p2 + (p2 - p1) if (i + 1) % n in keep else P[(i + 2) % n]
        for t in np.linspace(0, 1, 9)[:-1]: out.append(.5 * ((2 * p1) + (p2 - p0) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t + (3 * p1 - p0 - 3 * p2 + p3) * t ** 3))
    return np.array(out)
def solid(v, f):
    x = M(m3.Mesh(np.asarray(v, np.float32), np.asarray(f, np.uint32)))
    if x.status() != m3.Error.NoError: raise SystemExit(f"open mesh {x.status()}")
    return x if x.volume() > 0 else M(m3.Mesh(np.asarray(v, np.float32), np.asarray(f, np.uint32)[:, ::-1]))
def roof(Up, Lo, G, z0, ze, zr):          # blade with a ridge: outline Up / Lo, ridge G, index 0 = tip; one convex slab per step (hull), then joined
    out = []
    for i in range(len(Up) - 1):
        q = [Up[i], Up[i + 1], Lo[i], Lo[i + 1]]; out.append(M.hull_points(np.array([(x, y, z) for x, y in q for z in (z0, ze)] + [(*G[i], zr), (*G[i + 1], zr)])))
    return union(out)

# ---------------------------------------------------------------- housing (assembled pose)
prof = [(0, ZP / U), (1.485, ZP / U), (1.4935, ZP / U - .008), (1.4935, -.10), (1.486, -.112), (1.483, -.13), (1.493, -.50), (1.484, -.54), (1.470, -.556), (1.452, -.565), (1.318, -.565), (1.306, -.560), (1.300, -.548), (1.300, -.46), (1.290, -.45), (0, -.45)]
housing = rev([(r * U, z * U) for r, z in prof]); ZB = -.45 * U; ZEND = -.565 * U
pinxy = [(RPIN * np.cos(np.radians(a)), RPIN * np.sin(np.radians(a))) for a in PINS]
for x, y in pinxy: housing -= ext(circ(2.65, x, y, 64), ZP - 4, ZP + 1)

# ---------------------------------------------------------------- bezel: the render's height field, closed, plus a floor under the windows
def bezel_shell():
    ss = lambda x: np.clip(x, 0, 1) ** 2 * (3 - 2 * np.clip(x, 0, 1)); HW = .35; RI, RW, RO, RA = 1.202, 1.338, 1.4975, 1.346
    t = [np.arange(-90, 270, .4)] + [np.arange((e + 90) % 360 - 90 - 1.6, (e + 90) % 360 - 90 + 1.6, .03) for q in WINS + ACC for e in q]
    t = np.unique(np.round(np.concatenate(t), 3)); t = t[(t >= -90) & (t < 270)]
    ins = lambda a, q: max(ss((x - q[0] + HW) / (2 * HW)) * ss((q[1] - x + HW) / (2 * HW)) for x in (a - 360, a, a + 360))
    W = np.array([max(ins(a, q) for q in WINS) for a in t]); A = np.array([max(ins(a, q) for q in ACC) for a in t])
    ri = RI + (RW - RI) * W; ro = RO - (RO - RA) * A; th = np.radians(t); u = np.linspace(0, 1, 61); u = .5 - .5 * np.cos(np.pi * u); u = .45 * u + .55 * np.linspace(0, 1, 61)
    rr = ri[:, None] + (ro - ri)[:, None] * u[None]; X = rr * np.cos(th)[:, None]; Y = rr * np.sin(th)[:, None]
    def dens(R):
        P = np.c_[R * np.cos(th), R * np.sin(th)]; P = np.r_[P, P[:1]]; return np.concatenate([a + (b - a) * np.linspace(0, 1, max(2, int(np.linalg.norm(b - a) / .0015) + 1))[:-1, None] for a, b in zip(P, P[1:])])
    near = lambda P: cKDTree(P).query(np.c_[X.ravel(), Y.ravel()])[0].reshape(X.shape)
    d = near(np.concatenate([dens(ri), dens(ro)])); dw = near(np.concatenate([np.c_[RW * np.cos(q), RW * np.sin(q)] for q in (np.radians(np.arange(a + .5, b - .5, .05)) for a, b in WINS)]))
    pr = np.array([(1.19, .146), (1.205, .152), (1.258, .166), (1.30, .160), (1.346, .142), (1.40, .112), (1.45, .076), (1.483, .044), (1.5, .020)]); z = np.mean([np.interp(rr + o, pr[:, 0], pr[:, 1]) for o in np.linspace(-.016, .016, 9)], 0)
    z -= .75 * np.maximum(0, .056 - dw); b = .009; q = np.clip(b - d, 0, b); z -= b - np.sqrt(b * b - q * q)
    n, m = X.shape; v = np.r_[np.c_[X.ravel(), Y.ravel(), z.ravel()] * U, np.c_[X[:, 0] * U, Y[:, 0] * U, 0 * t + ZP], np.c_[X[:, -1] * U, Y[:, -1] * U, 0 * t + ZP]]; b0 = n * m; b1 = b0 + n; f = []
    for a in range(n):
        c = (a + 1) % n
        for g in range(m - 1): f += [(a * m + g, a * m + g + 1, c * m + g + 1), (a * m + g, c * m + g + 1, c * m + g)]
        for q4 in ((b0 + a, a * m, c * m, b0 + c), (a * m + m - 1, b1 + a, b1 + c, c * m + m - 1), (b0 + a, b0 + c, b1 + c, b1 + a)): f += [(q4[0], q4[1], q4[2]), (q4[0], q4[2], q4[3])]
    np.savez(H + '/_bezel_shell.npz', v=v, f=np.array(f)); return solid(v, f)
def outline():
    ss = lambda x: np.clip(x, 0, 1) ** 2 * (3 - 2 * np.clip(x, 0, 1)); HW = .35; t = np.unique(np.round(np.concatenate([np.arange(-90, 270, .4)] + [np.arange((e + 90) % 360 - 90 - 1.6, (e + 90) % 360 - 90 + 1.6, .03) for q in WINS + ACC for e in q]), 3)); t = t[(t >= -90) & (t < 270)]
    ins = lambda a, q: max(ss((x - q[0] + HW) / (2 * HW)) * ss((q[1] - x + HW) / (2 * HW)) for x in (a - 360, a, a + 360))
    ri = np.array([1.202 + .136 * max(ins(a, q) for q in WINS) for a in t]) * U; ro = np.array([1.4975 - .1515 * max(ins(a, q) for q in ACC) for a in t]) * U; th = np.radians(t)
    return poly(np.c_[ro * np.cos(th), ro * np.sin(th)]) - poly(np.c_[ri * np.cos(th), ri * np.sin(th)])
FOOT = outline(); grown = lambda d: ext(FOOT.offset(d, m3.JoinType.Round, 2, 32), ZP - 1, 20)
ann = lambda r0, r1, z0, z1: ext(circ(r1, n=900) - circ(r0, n=900), z0, z1)
RLED = 1.285 * U
bezel = (solid(*[np.load(H + '/_bezel_shell.npz')[k] for k in 'vf']) if os.path.exists(H + '/_bezel_shell.npz') and abs(np.load(H + '/_bezel_shell.npz')['v'][:, 2].min() - ZP) < 1e-3 and '--fresh' not in sys.argv else bezel_shell()) + ann(RB, 1.342 * U, ZP, ZD - .05) + ann(RLED, 1.342 * U, ZP, .052 * U)
for x, y in pinxy: bezel -= ext(circ(2.65, x, y, 64), ZP - 1, ZP + 4)

# ---------------------------------------------------------------- red ring: inner wall + shelf + bead + 4 lobes in the windows
def bead(r0, r1, z0, zt, zb):
    t = np.linspace(0, np.pi, 25); c, r = (r0 + r1) / 2, (r1 - r0) / 2; return [(r0, zb)] + [(r1, zb)] + [(c - r * abs(np.cos(x)) ** .75 * np.sign(np.cos(x)), z0 + (zt - z0) * np.sin(x) ** .75) for x in t][::-1]
R0 = 1.073 * U; RS = 1.1085 * U; RI1 = 1.146 * U; RO1 = RB - GAP; hz = .118 * U
wall = [(R0, ZD), (RI1 + 1, ZD), (RI1 + 1, ZS), (R0 + (RS - R0) * (ZS / hz), ZS), (R0, 0)]
ring = rev(wall) + rev(bead(RI1, RO1, .135 * U, .172 * U, ZD))
lob = []; r1 = RLED - GAP
for a, b in WINS: lob.append(rev([(RO1 - 1.5, ZD), (r1, ZD), (r1, 3), (RO1 - 1.5, 3)], 720, a - 2, b + 2) + rev(bead(1.214 * U, r1, .07 * U, .116 * U, ZD), 720, a - 2, b + 2))
lob = [union(lob) - grown(GAP)]
ring = union([ring] + lob)

# ---------------------------------------------------------------- 4 red accents in the outer notches, rounded ends
accents = []
ap = np.array([(1.349, 0), (1.349, .104), (1.355, .1095), (1.38, .106), (1.42, .088), (1.450, .062), (1.464, .038), (1.467, .018), (1.467, 0)]) * U
cutters = []
for d in np.linspace(0, .5, 9): cutters.append((d, .5 - np.sqrt(max(0, .25 - (.5 - d) ** 2)), grown(GAP + d)))
for a, b in ACC:
    parts = []
    for d, drop, cut in cutters: q = ap.copy(); q[1:-1, 1] -= drop; q[0, 1] = q[-1, 1] = ZP; parts.append(rev(q, 720, a - 2, b + 2) - cut)
    x = union(parts); accents.append(max(x.decompose(), key=lambda k: k.volume()))

# ---------------------------------------------------------------- black lip: carries the clear disc
lip = rev([(1.1085 * U + .05, ZS), (RI1 - GAP, ZS), (RI1 - GAP, ZR - .3), (RI1 - GAP - .3, ZR), (RG, ZR), (RG, ZG), (1.1085 * U + .35, ZG), (1.1085 * U + .05, ZG - .3)])

# ---------------------------------------------------------------- dial: white plate, raised logo, marks, lettering
C1 = [(1540,243),(1490,180),(1420,120),(1335,70),(1250,41),(1165,30),(1080,38),(990,75),(910,130),(842,210),(800,285),(778,358),(710,395),(100,768),(250,708),(500,600),(800,482),(870,455),(905,432),(915,395),(938,348),(978,293),(1030,246),(1090,215),(1150,203),(1212,212),(1280,245),(1335,283),(1385,315)]
L2 = [(225,978),(500,885),(760,800),(905,748),(935,810),(975,865),(1030,918),(1090,951),(1160,967),(1235,961),(1318,938),(1280,985),(1230,1025),(1165,1062),(1105,1082),(1050,1080),(980,1057),(910,1012),(850,957),(805,904),(760,906),(550,932)]
R3 = [(1605,400),(1622,470),(1628,560),(1618,660),(1590,760),(1545,850),(1480,930),(1400,1000),(1305,1054),(1205,1088),(1280,1043),(1340,990),(1390,928),(1430,850),(1458,770),(1472,680),(1472,580),(1460,495)]
S4 = [(318,556),(440,492),(560,422),(645,386),(655,390),(560,444),(450,506)]; F5 = [(730,568),(758,527),(792,504),(850,494),(960,500),(960,540),(850,528),(800,540)]
HL, HF, HE, HRG = 1.6, .64, 1.0, 2.2     # logo, flat marks + letters, black blade edge / ridge above the dial
hub = circ(8.0, n=128); PB = 6.3; HP = 3.9; nib = CS.square((1.9, 3), True).translate((0, -PB))      # black post: base radius, height; nib = goes in one way
red2 = CS.batch_boolean([poly(K(smooth_poly(P, kp), h)) for P, kp, h in ((C1,{0,11,12,13,14,17,18,28},.03),(L2,{0,1,2,3,10,14,19,20,21},.03),(R3,{0,9,17},.03),(S4,{0,3,4},.02),(F5,{0,4,5},.03))], m3.OpType.Add)
BU, BL, BG = K([(15,965),(400,780),(700,640),(880,555),(1060,560)],.03), K([(15,966),(250,893),(600,792),(920,700),(1060,662)],.03), K([(15,965.5),(330,838),(650,715),(900,627),(1060,605)],.05)
blade = roof(BU, BL, BG, ZD - .3, ZD + HE, ZD + HRG) - ext(hub, ZD - 1, ZD + 9); blade2 = poly(np.r_[BU, BL[::-1]])
red2 = red2 - blade2.offset(.02, m3.JoinType.Miter) - hub
def boxs(cx, cy, L, W, a): c, s = np.cos(a), np.sin(a); return poly([(cx + x * c - y * s, cy + x * s + y * c) for x, y in ((-L/2,-W/2),(L/2,-W/2),(L/2,W/2),(-L/2,W/2))])
ink = [boxs(U * np.cos(t), U * np.sin(t), .076 * U, .0205 * U, t) for t in np.radians(90 - 30 * np.arange(12))]
ink += [boxs(U * (.004 + .497 * np.cos(t)), U * (.090 + .529 * np.sin(t)), .050 * U, .0145 * U, t) for k, t in enumerate(np.radians(90 - 30 * np.arange(12))) if k not in (2, 8, 9, 10)]
X = lambda p: (p - 900) / 782.6 * U
def glyph(s, w, x0=None, x1=None, y0=0, y1=1, capH=None, space=0.0):      # text into the box x0..x1, y0..y1 (mm)
    fp = FontProperties(fname=f"{MT}/font/mi{w}.ttf"); out = []; pen = 0; adv = lambda q: TextPath((0, 0), q + "H", 100, prop=fp).get_extents().x0
    for ch in s:
        if ch == " ": pen += 27 + space; continue
        P = [p[:-1] if np.allclose(p[0], p[-1]) else p for p in TextPath((0, 0), ch, 100, prop=fp).to_polygons(closed_only=False)]; P = [p + (pen, 0) for p in P if len(p) > 2]
        a = CS([p for p in P], NZ); a = a if a.area() > 0 else CS([p[::-1] for p in P], NZ); out.append(a); b = a.bounds(); pen = b[2] + 9 + space
    a = CS.batch_boolean(out, m3.OpType.Add); b = a.bounds(); cap = TextPath((0, 0), "H", 100, prop=fp).get_extents().height; sx = (x1 - x0) / (b[2] - b[0]); sy = (y1 - y0) / cap
    return a.translate((-b[0], 0)).scale((sx, sy)).translate((x0, y0)), sx / sy
Y = lambda y: y * U
ink.append(poly([(x * U, y * U) for x, y in [(-.623,-.597),(-.5486,-.492),(-.5156,-.492),(-.4735,-.597),(-.5145,-.597),(-.5375,-.524),(-.590,-.597)]]))
for ch, x0, x1 in (("E",556,645),("T",673,760),("E",775,864),("R",885,980),("N",1006,1110),("U",1145,1250),("M",1258,1384)): ink.append(glyph(ch, 700, X(x0), X(x1), Y(-.597), Y(-.492))[0])
RY = (-.716, -.650); racing = [glyph(ch, 700, X((x0 + x1) / 2 - (x1 - x0) * k / 2), X((x0 + x1) / 2 + (x1 - x0) * k / 2), Y(RY[0]), Y(RY[1]))[0] for k in (1.18,) for ch, x0, x1 in (("R",627,680),("A",730,778),("C",836,880),("I",935,956),("N",1010,1060),("G",1118,1165))]
ym = sum(RY) / 2; lines = [poly([(X(380), Y(ym) - .12), (X(380), Y(ym) + .12), (X(588), Y(ym) + .5), (X(588), Y(ym) - .5)]), poly([(X(1415), Y(ym) - .12), (X(1415), Y(ym) + .12), (X(1208), Y(ym) + .5), (X(1208), Y(ym) - .5)])]
tag, asp = glyph("FOREVER IN MOTION.", 700, X(900 - 336), X(900 + 336), Y(-.829), Y(-.766), space=1.5); tag = tag.offset(.06, m3.JoinType.Round); ink.append(tag)
black2 = CS.batch_boolean(ink, m3.OpType.Add); redt2 = CS.batch_boolean(racing + lines, m3.OpType.Add); collar = circ(7.9, n=128) - circ(PB + .2, n=128) - nib.offset(.15, m3.JoinType.Miter)
plate = ext(circ(RB - GAP, n=900), ZP, ZD); lo = ZD - .3      # raised parts reach 0.3 mm into the plate
d_red = union([ext(red2, lo, ZD + HL), ext(redt2, lo, ZD + HF)]); d_blk = union([ext(black2, lo, ZD + HF), ext(collar, lo, ZD + HF), blade]) - d_red

# ---------------------------------------------------------------- hands, glued on a black post with a square pin (angles come right by themselves)
SQ = 3.6
def hand(Up, Lo, G, h, th_e, th_r, rh, hubh, blind):
    piv = K([(1062, 611)], h)[0]; Up, Lo, G = (K(q, h) - piv for q in (Up, Lo, G)); b = roof(Up, Lo, G, 0, th_e, th_r) + ext(circ(rh, n=96), 0, hubh - .5) + M.batch_hull([ext(circ(rh, n=96), hubh - .51, hubh - .5), ext(circ(rh - .5, n=96), hubh - .01, hubh)])
    return b - ext(CS.square((SQ + .3, SQ + .3), True), -1, blind if blind else 9)
hour = hand([(508,227),(800,372),(1050,502),(1205,618),(1250,711)], [(508,228),(700,386),(960,600),(1060,645),(1250,712)], [(507,227.5),(760,380),(1005,556),(1085,618),(1250,711.5)], .075, 1.0, 1.9, 5.4, 2.4, 0)
minute = hand([(2084,18),(1700,214),(1180,478),(1040,535),(1000,588),(912,706)], [(2084,20),(1700,264),(1212,606),(1150,655),(1030,684),(912,707)], [(2084,19),(1700,238),(1170,536),(1085,592),(1020,634),(912,706.5)], .115, 1.0, 2.2, 4.6, 2.6, 1.6)
pin = ext(circ(2.5, n=64), 0, 7.4); post = ext(circ(PB, n=128), 0, HP) + ext(nib ^ circ(7.6, n=128), 0, .6) + ext(CS.square((SQ, SQ), True), 0, HP + 2.4 + 1.4)
ZH = ZD + HP; ZM = ZH + 2.4      # undersides of the hands

if __name__ == "__main__":
    os.makedirs(H + "/parts", exist_ok=True)
    def arr(x): q = x.to_mesh(); return np.array(q.vert_properties[:, :3], np.float64), np.array(q.tri_verts, np.int32)
    def pack(L):
        V, F, Q, o = [], [], [], 0
        for x, c in L: v, f = arr(x); V.append(v); F.append(f + o); Q.append(np.full(len(f), c, np.int8)); o += len(v)
        return np.vstack(V), np.vstack(F), np.concatenate(Q)
    def save(n, L, pal=None):
        v, f, l = pack(L); v = v - [(v[:, 0].max() + v[:, 0].min()) / 2, (v[:, 1].max() + v[:, 1].min()) / 2, v[:, 2].min()]; np.savez(f"{H}/parts/{n}.npz", v=v, f=f, l=l); print(f"{n:22s} {np.ptp(v, axis=0).round(1)} mm  {sum(x.volume() for x, _ in L) / 1000:6.1f} cm3  pieces {sum(len(x.decompose()) for x, _ in L)}")
    save("1_housing", [(housing.rotate((180, 0, 0)), 0)]); save("3_bezel", [(bezel.rotate((0, 0, 180)), 0)]); save("5_lip", [(lip, 0), (post.translate((0, 0, ZS)), 0)])     # turned: the seam lands at 6 o'clock, behind an accent
    # dial: one closed body per colour; the plate keeps the pockets so that nothing overlaps
    A = [plate.as_original(), d_blk.as_original(), d_red.as_original()]; q = union(A).to_mesh(); ids = {x.original_id(): c for x, c in zip(A, (WHITE, BLACK, RED))}; v = np.array(q.vert_properties[:, :3], float); f = np.array(q.tri_verts, np.int32); l = np.zeros(len(f), np.int8); ri = np.array(q.run_index) // 3
    for k, o in enumerate(q.run_original_id): l[ri[k]:ri[k + 1]] = ids[o]
    np.savez(H + "/parts/4_dial.npz", v=v - [0, 0, ZP], f=f, l=l); print("4_dial", np.ptp(v, axis=0).round(1), "mm  faces white/black/red", np.bincount(l), " cm3", round(union(A).volume() / 1000, 1))
    small = [ring.translate((0, 0, -ZD)).rotate((0, 0, 180))]                    # everything red and small lies inside the ring
    for i, a in enumerate(accents): small.append(a.rotate((0, 0, 90 - np.mean(ACC[i]))).translate((0, -1.41 * U + 47 - 13 * i, -ZP)))
    small += [minute.rotate((0, 0, -30)).translate((-24, -13, 0)), hour.rotate((0, 0, -145.3)).translate((-24, -30, 0))] + [pin.translate((30 + 9 * (i % 2), -30 - 9 * (i // 2), 0)) for i in range(4)]
    save("2_red_small", [(x, 0) for x in small]); print("smallest gap between the red pieces on the plate", round(min(cKDTree(arr(small[i])[0][:, :2]).query(arr(small[j])[0][:, :2])[0].min() for i in range(len(small)) for j in range(i)), 2))
    asm = [(housing, RED), (plate - d_red - d_blk, WHITE), (d_blk, BLACK), (d_red, RED), (bezel, WHITE), (ring, RED), (lip, BLACK), (hour.translate((0, 0, ZH)), RED), (minute.translate((0, 0, ZM)), RED), (post.translate((0, 0, ZD)), BLACK)] + [(a, RED) for a in accents]
    v, f, l = pack(asm)
    from shade import sharp
    v, f = sharp(v, f); np.savez(H + "/clock_assembled.npz", v=np.c_[v[:, 0], -v[:, 2], v[:, 1] + 100], f=f, l=l)     # stands upright, front = -y
    names = ["housing", "dial", "black", "red", "bezel", "ring", "lip", "hour", "minute", "post"] + [f"accent{i}" for i in range(4)]
    print("tagline width/height stretch", round(asp, 2)); print("overlap mm3 (must be 0):", {f"{names[i]}/{names[j]}": round(o, 2) for i in range(len(asm)) for j in range(i) if (o := (asm[i][0] ^ asm[j][0]).volume()) > .05})
    for n, c in (("tagline", tag), ("RACING", CS.batch_boolean(racing, m3.OpType.Add)), ("all black", black2), ("logo", red2)):
        a = c.area(); print(f"stroke {n:9s}", {w: f"{100 * c.offset(-w / 2, m3.JoinType.Round).offset(w / 2, m3.JoinType.Round).area() / a:.0f}%" for w in (.45, .6, .7, .8, .9)})
    print(f"{time.time() - T0:.0f} s"); print(f"room from dial to clear disc {ZG - ZD:.2f} mm; joints: dial/bezel {RB - (RB - GAP):.2f}, ring/bezel {GAP}, lip/ring {GAP}")
