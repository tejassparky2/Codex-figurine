"""Gold rim v5 (owner 2026-12-19, circled v4 top and side: "Looks half cut just follow his cloths gold round"). v4 was clipped to a
height box, so its top looked cut off. v5 follows the printed gold CUFF RING itself, all the way round: inner outline = the cuff's own
outer outline (its gold faces projected along the arm, hollow filled) + CLR, constant THK, half-round edges, open only where the
cuff itself ends against his kurta. It sits over the cuff's hand-side end (overlap OVL) and reaches OUT mm over the line.
usage: build_rim2.py [OVL OUT THK CLR]"""
import sys, numpy as np
from scipy import ndimage as ndi
from scipy import sparse
from scipy.sparse.csgraph import connected_components
from skimage.measure import marching_cubes
from skimage.draw import polygon
a = [float(x) for x in sys.argv[1:]] + [None] * 4
OVL = a[0] if a[0] is not None else 0.6; OUT = a[1] if a[1] is not None else 0.6
THK = a[2] if a[2] is not None else 0.7; CLR = a[3] if a[3] is not None else 0.12
XEND = -10.2; X0, X1 = XEND - OVL, XEND + OUT
C = np.array([-11.63, -16.38, 129.27]); G = 0.025; H = 10.0
R = "../ready/"; Gd = np.load(R + "glasses/g_D.npz"); Bd = np.load(R + "final/bride_face3e.npz")
ay = np.arange(C[1] - H, C[1] + H + 1e-9, G); az = np.arange(C[2] - H, C[2] + H + 1e-9, G); N = len(ay)
def iy(y): return np.clip(np.round((np.asarray(y) - ay[0]) / G).astype(int), 0, N - 1)
def iz(z): return np.clip(np.round((np.asarray(z) - az[0]) / G).astype(int), 0, N - 1)
Yg, Zg = np.meshgrid(ay, az, indexing="ij")
def disk(r):
    g = np.mgrid[-int(r / G):int(r / G) + 1, -int(r / G):int(r / G) + 1]; return (g[0] ** 2 + g[1] ** 2) <= (r / G) ** 2
def smooth(m, s=4): return ndi.gaussian_filter(m.astype(np.float32), s) > 0.5
# the cuff ring = the big gold component round the wrist (groom part)
V = Gd["v"].astype(float); F = Gd["f"].astype(np.int64); L = Gd["l"]; cap = Gd["cap"].astype(bool); fc = V[F].mean(1)
m = np.flatnonzero((L == 3) & ~cap & (np.linalg.norm(fc - C, axis=1) < 8) & (fc[:, 2] < 135.5))
sub = F[m]; A = sparse.coo_matrix((np.ones(sub.size), (np.repeat(np.arange(len(m)), 3), sub.ravel())), shape=(len(m), len(V))).tocsr()
lab = connected_components(A @ A.T, directed=False)[1]; cuff = m[lab == np.bincount(lab).argmax()]
img = np.zeros((N, N), bool)
for f in F[cuff]:                                     # project every cuff triangle along the arm (x)
    rr, cc = polygon(iy(V[f, 1]), iz(V[f, 2]), (N, N)); img[rr, cc] = True
    img[iy(V[f, 1]), iz(V[f, 2])] = True
img = ndi.binary_closing(img, structure=disk(0.5)); YB = ay[img.any(1)].max() - 0.4
colz = az[img[iy(YB - 0.5)]]; img[iy(YB - 1.0):iy(YB) + 1, iz(colz.min()):iz(colz.max()) + 1] = True   # bar only between the two arm ends              # the cuff is a C open against his kurta: close it there so the hollow fills
cuffm = ndi.binary_fill_holes(img) & (Yg <= YB)
yb = ay[cuffm.any(1)].max(); print(f"cuff outline y {ay[cuffm.any(1)].min():.2f}..{yb:.2f} z {az[cuffm.any(0)].min():.2f}..{az[cuffm.any(0)].max():.2f}")
Ic = smooth(ndi.binary_dilation(cuffm, structure=disk(CLR)), 6); O = smooth(ndi.binary_dilation(Ic, structure=disk(THK)), 8)
band = O & ~Ic & (Yg <= yb - 0.45) & ~((Yg > -14.3) & (Zg > 134.6))   # top-back tip stops before the top of his hand (hidden)
band = band & ~((Yg > -16.2) & (Zg < 126.0))   # no hook round the bottom-back tip (hidden against his kurta)                       # open only where the cuff itself ends (against his kurta)
lab2, nl = ndi.label(band); band = lab2 == (1 + int(np.argmax(ndi.sum(band, lab2, range(1, nl + 1)))))
nt = int(round((X1 - X0) / G)); pad = 12
vol = np.zeros((nt + 2 * pad, N, N), np.float32); vol[pad:pad + nt] = band
vol = ndi.gaussian_filter(vol, (8.0, 4.0, 4.0))
vv, ff, _, _ = marching_cubes(vol, 0.5, spacing=(G, G, G)); ff = ff[:, ::-1]
xx = vv[:, 0] - pad * G + X0; yy = vv[:, 1] + ay[0]; zz = vv[:, 2] + az[0]
world = np.stack([xx, yy, zz], 1)
np.savez("rim2_world.npz", v=world, f=ff, l=np.full(len(ff), 3, np.int16))
np.savez("rim2_print.npz", v=np.stack([yy - yy.min(), zz - zz.min(), xx - xx.min()], 1), f=ff[:, ::-1], l=np.full(len(ff), 3, np.int16))
e = world.max(0) - world.min(0); print(f"rim {len(ff)} faces, {e[0]:.2f} along arm x {e[1]:.2f} x {e[2]:.2f} mm, THK {THK} CLR {CLR}, x {X0:.2f}..{X1:.2f}")
for nm, z in (("groom", Gd), ("bride/hand", Bd)):
    Vn = z["v"].astype(float); mm = (Vn[:, 0] > X0) & (Vn[:, 0] < X1) & (np.abs(Vn[:, 1] - C[1]) < H) & (np.abs(Vn[:, 2] - C[2]) < H)
    ins = band[iy(Vn[mm, 1]), iz(Vn[mm, 2])]; print(f"{nm} vertices inside the rim: {int(ins.sum())}", Vn[mm][ins].round(2)[:5] if ins.any() else "")
