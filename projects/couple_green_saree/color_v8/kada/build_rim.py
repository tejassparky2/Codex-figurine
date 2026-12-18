"""Gold rim v4 for the groom's front wrist line (owner 2026-12-19, circled v3: "It looks off": a flat bar taller than the cuff,
standing apart from it). v4 follows the CUFF, not the wrist: inner outline = the printed cuff's own outer outline (groom part
sections at its hand end) + CLR, constant THK, rounded (half-round) edges, the same height as the cuff, open at the back
against his kurta. It overlaps the cuff end by OVL and covers the line + ~1 mm of the hand: it reads as the cuff's rim.
usage: build_rim.py [OVL OUT THK CLR]"""
import sys, numpy as np
from scipy import ndimage as ndi
from skimage.measure import marching_cubes
from skimage.draw import line as dline
a = [float(x) for x in sys.argv[1:]] + [None] * 4
OVL = a[0] if a[0] is not None else 0.7; OUT = a[1] if a[1] is not None else 1.0
THK = a[2] if a[2] is not None else 0.8; CLR = a[3] if a[3] is not None else 0.15
XEND = -10.2                          # cuff hand-side edge (x -10.0..-10.5 round the arm)
X0, X1 = XEND - OVL, XEND + OUT
YCLOSE, YEND, SEED = -12.6, -13.1, (-15.0, 131.0)
C = np.array([-11.63, -16.38, 129.27]); G = 0.025; H = 10.0
R = "../ready/"; parts = [np.load(R + "glasses/g_D.npz"), np.load(R + "final/bride_face3e.npz")]
ay = np.arange(C[1] - H, C[1] + H + 1e-9, G); az = np.arange(C[2] - H, C[2] + H + 1e-9, G); N = len(ay)
def iy(y): return np.clip(np.round((np.asarray(y) - ay[0]) / G).astype(int), 0, N - 1)
def iz(z): return np.clip(np.round((np.asarray(z) - az[0]) / G).astype(int), 0, N - 1)
Yg, Zg = np.meshgrid(ay, az, indexing="ij")
def section(z, x):
    img = np.zeros((N, N), bool); V = z["v"].astype(float); F = z["f"].astype(np.int64)[~z["cap"].astype(bool)]
    F = F[np.linalg.norm(V[F].mean(1)[:, 1:] - C[1:], axis=1) < H]; d = V[:, 0] - x; s = np.sign(d[F]); F = F[(s.min(1) < 0) & (s.max(1) > 0)]
    for f in F:
        q = []
        for i, j in ((0, 1), (1, 2), (2, 0)):
            if (d[f[i]] < 0) != (d[f[j]] < 0):
                p = V[f[i]] + (V[f[j]] - V[f[i]]) * (d[f[i]] / (d[f[i]] - d[f[j]])); q.append((p[1], p[2]))
        if len(q) == 2:
            rr, cc = dline(iy(q[0][0]), iz(q[0][1]), iy(q[1][0]), iz(q[1][1])); img[rr, cc] = True
    return img
def fillc(img):
    img2 = img.copy(); img2[iy(YCLOSE), iz(C[2] - 7):iz(C[2] + 7)] = True
    fill = ndi.binary_fill_holes(ndi.binary_dilation(img2, iterations=1)); lab, _ = ndi.label(fill)
    l0 = lab[iy(SEED[0]), iz(SEED[1])]; return (lab == l0) & (Yg <= YCLOSE + 0.05) if l0 else np.zeros_like(img)
def disk(r):
    g = np.mgrid[-int(r / G):int(r / G) + 1, -int(r / G):int(r / G) + 1]; return (g[0] ** 2 + g[1] ** 2) <= (r / G) ** 2
def smooth(m, s=4): return ndi.gaussian_filter(m.astype(np.float32), s) > 0.5
# 1) the cuff's own outline is OPEN at the bottom (the hand fills its hollow: dbg_rim.png), so the inside is the union of cuff end + hand
Cf = np.zeros((N, N), bool)
# 2) everything inside the rim's own x range (cuff end + hand) must stay inside the rim
Wr = np.zeros((N, N), bool)
for x in np.arange(X0, X1 + 0.001, 0.05):
    c = fillc(section(parts[0], x) | section(parts[1], x))      # both parts in ONE image: the cuff is open where the hand fills it
    if c.sum() * G * G < 120: Wr |= c
    else: print(f"  x {x:.2f}: not closed ({c.sum() * G * G:.0f} mm2)")
Wr = ndi.binary_opening(Wr, structure=disk(0.6))
In = ndi.binary_closing(np.pad(Wr, 200), structure=disk(2.0))[200:-200, 200:-200]   # smooth outline
Ic = smooth(ndi.binary_dilation(In, structure=disk(CLR)), 6)
O = smooth(ndi.binary_dilation(Ic, structure=disk(THK)), 8)
ZLO, ZHI = 124.3, 134.4   # inside the printed cuff's height (123.7..134.8) so it never shows above/below it
band = O & ~Ic & (Yg <= YEND) & (Zg >= ZLO) & (Zg <= ZHI)
band = ndi.binary_opening(band, structure=disk(0.3)); lab, nl = ndi.label(band)
band = lab == (1 + int(np.argmax(ndi.sum(band, lab, range(1, nl + 1)))))
print(f"inside (cuff+hand) z {az[In.any(0)].min():.2f}..{az[In.any(0)].max():.2f}")
nt = int(round((X1 - X0) / G)); pad = 12
vol = np.zeros((nt + 2 * pad, N, N), np.float32); vol[pad:pad + nt] = band
vol = ndi.gaussian_filter(vol, (9.0, 5.0, 5.0))                 # half-round edges (~0.2 mm), like the cuff's ridges
vv, ff, _, _ = marching_cubes(vol, 0.5, spacing=(G, G, G)); ff = ff[:, ::-1]
xx = vv[:, 0] - pad * G + X0; yy = vv[:, 1] + ay[0]; zz = vv[:, 2] + az[0]
world = np.stack([xx, yy, zz], 1)
np.savez("rim_world.npz", v=world, f=ff, l=np.full(len(ff), 3, np.int16))
np.savez("rim_print.npz", v=np.stack([yy - yy.min(), zz - zz.min(), xx - xx.min()], 1), f=ff[:, ::-1], l=np.full(len(ff), 3, np.int16))
e = world.max(0) - world.min(0); print(f"rim {len(ff)} faces, {e[0]:.2f} along arm x {e[1]:.2f} x {e[2]:.2f} mm (z {world[:,2].min():.2f}..{world[:,2].max():.2f}), THK {THK} CLR {CLR}")
Vn = np.vstack([z["v"].astype(float) for z in parts]); m = (Vn[:, 0] > X0) & (Vn[:, 0] < X1) & (np.abs(Vn[:, 1] - C[1]) < H) & (np.abs(Vn[:, 2] - C[2]) < H)
print("figure vertices inside the rim:", int(band[iy(Vn[m, 1]), iz(Vn[m, 2])].sum()))
