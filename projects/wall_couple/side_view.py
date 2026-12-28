"""side_view.py : the fit seen from the side, true to scale: couple with cord, wall and beam; the flat back with the tape; the head on the Y.  -> renders/How-it-fits.jpg (local)"""
import sys, numpy as np; sys.path[:0] = ['scripts', 'projects/wall_couple']; import on_wall as O, quick_render as Q; from PIL import Image, ImageDraw, ImageFont
F_ = lambda n: ImageFont.truetype('C:/Windows/Fonts/segoeuib.ttf', n); INK, RED = '#1B1B1D', '#C8102E'; V, F, L = O.V, O.F, O.L.copy(); L[L == 30] = 6
def slab(lo, hi, l): import trimesh; b = trimesh.creation.box(bounds=[lo, hi]); return b.vertices, b.faces, np.full(len(b.faces), l)
def join(*P):
    v, f, l, n = [], [], [], 0
    for a, b, c in P: v.append(a); f.append(np.asarray(b) + n); l.append(c); n += len(a)
    return np.vstack(v), np.vstack(f), np.concatenate(l)
def pick(x0, x1): c = V[F[:, 0], 0]; m = (c > x0) & (c < x1); u, i = np.unique(F[m], return_inverse=True); return V[u], i.reshape(-1, 3), L[m]
def ortho(P, look, up, mid, half, W, H):       # straight parallel view; returns the picture and a function mm -> pixel
    look, up = np.array(look, float), np.array(up, float); r = np.cross(look, up); mid = np.array(mid, float); S = Q.Studio(*P, O.PAL + ['#3A3D44', '#E9E9E2'] + ['#808080'] * 10, 6); A = np.array([r / (half * W / H), up / half, look / 2000.])
    def cam(c): M = np.eye(4); M[:3, :3] = A; M[:3, 3] = A @ (np.asarray(c, float) - mid); return M, mid - np.asarray(c, float) - look * 1500
    im, k = S.shot(0, None, W, H, cam=cam); im = np.asarray(im).copy(); k = np.asarray(Image.fromarray(k).resize((W, H), 0)); im[k < .5] = 250
    return Image.fromarray(im), lambda p: (W / 2 + (np.array(p, float) - mid) @ r / (half * W / H) * W / 2, H / 2 - (np.array(p, float) - mid) @ up / half * H / 2)
def dim(d, a, b, t, dx, dy, col=RED, n=34): d.line([a, b], fill=col, width=5); [d.ellipse([p[0] - 7, p[1] - 7, p[0] + 7, p[1] + 7], fill=col) for p in (a, b)]; d.text(((a[0] + b[0]) / 2 + dx, (a[1] + b[1]) / 2 + dy), t, font=F_(n), fill=col, anchor='mm')
XC, SEAT = O.XC, O.SEAT; W, H = 1000, 1500
# 1 couple from his side: wall left, room right
c = pick(XC - 120, XC + 120); P = join(c, slab([XC - 60, 0, -560], [XC + 60, 14, 60], 8), slab([XC - 60, -42, 0], [XC + 60, 0, 60], 9)); A, a = ortho(P, (1, 0, 0), (0, 0, 1), (XC, -75, -262), 330, W, H); d = ImageDraw.Draw(A); a_ = O.way['way']['his']; top = np.array(a_['arm_top']) + O.mv
dim(d, a((XC, 0, 32)), a((XC, -42, 32)), 'beam about 42 mm', 215, 0); dim(d, a((XC, 0, top[2] + 90)), a((XC, -32, top[2] + 90)), '3 cm', 110, 0); d.text((a((XC, -60, -190))[0] + 60, a((XC, 0, -150))[1]), '3 mm gold cord,\n36 cm up to the beam', font=F_(32), fill=INK, anchor='lm'); d.text((a((XC, 4, -540))[0] + 40, a((XC, 0, -556))[1]), 'back flat on the wall', font=F_(32), fill=INK, anchor='lm')
# 2 the flat back
w = np.load('projects/wall_couple/color_r1/work/wall.npz'); B, b = ortho((w['v'], w['f'], w['l']), (0, -1, 0), (0, 0, 1), (0, 0, 118), 150, W, H); d = ImageDraw.Draw(B)
for x0, x1, z0, z1 in ((-70, 70, 55.2, 63.6), (-44, -2, 78, 118)): p, q = b((x0, 0, z0)), b((x1, 0, z1)); d.rectangle([min(p[0], q[0]), min(p[1], q[1]), max(p[0], q[0]), max(p[1], q[1])], outline='#00C853', width=8)
p = b((-23, 0, 98)); d.text(p, 'foam tape', font=F_(38), fill='#FFFFFF', anchor='mm'); p = b((0, 0, 59.2)); d.text(p, 'foam tape', font=F_(34), fill=INK, anchor='mm')
# 3 head on the Y, from the right side: wall right
hx, hy = O.hx, O.hy; h = pick(hx - 160, hx - 1); c = h[0][h[1][:, 0]]; m = c[:, 2] > -hy + 95; h = (h[0], h[1][m], h[2][m]); P = join(h, slab([hx - 160, 0, -hy + 80], [hx - 1, 8, -hy + 300], 8)); C, k = ortho(P, (-1, 0, 0), (0, 0, 1), (hx - 90, -28, -hy + 205), 108, W, H); d = ImageDraw.Draw(C)
z = -hy + 128; dim(d, k((hx, 0, z)), k((hx, -33.2, z)), '33 mm', -205, 0, RED, 40)
S = Image.new('RGB', (3 * W + 40, H + 110), 'white'); d = ImageDraw.Draw(S)
for i, (im, t) in enumerate(((A, 'Couple from the side'), (B, 'Couple from behind'), (C, 'Your head on the Y, from the side'))): S.paste(im, (i * (W + 20), 110)); d.text((i * (W + 20) + W // 2, 55), t, font=F_(50), fill=INK, anchor='mm')
S.save('projects/wall_couple/renders/How-it-fits.jpg', quality=93)
