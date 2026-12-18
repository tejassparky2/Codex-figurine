"""v3 (owner: "See all photo ... give me perfect fit which slides and goes in correctly with no look change from front"):
outer edge = the cuff outline AND the hand's own outline just past the cuff end (flush with both, nothing stands proud),
inner = the hand stub inside the cuff mouth + clearance; sizes in 0.08 mm steps (printed at 0.08 layers: 0.2 first + n x 0.08).
Gap measured on the owner photos against the 2.7 mm gold band: 0.4-0.8 mm, widest mid-height.
Skin shims for the groom's front wrist gap (owner 2026-12-19: "glue and put small fix size skin colored plastic inside by printing it").
A flat C-shaped skin piece that fills the gap between the gold cuff's hand-side end and the hand: outer = the cuff's own outer outline
(minus EDGE so no skin shows outside the gold), inner = the hand's outline at the cuff end (+CLR), open at the back against the kurta.
Thicknesses T (mm, along the arm): the real gap is uneven, so the owner pushes in the one that fits and trims. usage: build_shim.py [EDGE CLR]"""
import sys, numpy as np
from scipy import ndimage as ndi
from scipy import sparse
from scipy.sparse.csgraph import connected_components
from skimage.measure import marching_cubes
from skimage.draw import polygon, line as dline
a = [float(x) for x in sys.argv[1:3]] + [None] * 2
EDGE = a[0] if a[0] is not None else 0.25; CLR = a[1] if a[1] is not None else 0.1
TS = tuple(float(t) for t in (sys.argv[3].split(',') if len(sys.argv) > 3 else (0.5, 1.0, 1.5)))
TAPER = float(sys.argv[4]) if len(sys.argv) > 4 else 0.0   # thinner by TAPER at 1.5 mm in from the outer edge: wedges tight; XEND = -10.2
XEND = -10.2
C = np.array([-11.63, -16.38, 129.27]); G = 0.025; H = 10.0; YCLOSE, SEED = -12.6, (-15.0, 131.0)
R = "../ready/"; Gd = np.load(R + "glasses/g_D.npz"); Bd = np.load(R + "final/bride_face3e.npz")
ay = np.arange(C[1] - H, C[1] + H + 1e-9, G); az = np.arange(C[2] - H, C[2] + H + 1e-9, G); N = len(ay)
def iy(y): return np.clip(np.round((np.asarray(y) - ay[0]) / G).astype(int), 0, N - 1)
def iz(z): return np.clip(np.round((np.asarray(z) - az[0]) / G).astype(int), 0, N - 1)
Yg, Zg = np.meshgrid(ay, az, indexing="ij")
def disk(r):
    g = np.mgrid[-int(r / G):int(r / G) + 1, -int(r / G):int(r / G) + 1]; return (g[0] ** 2 + g[1] ** 2) <= (r / G) ** 2
def smooth(m, s=4): return ndi.gaussian_filter(m.astype(np.float32), s) > 0.5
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
# cuff outer outline (as build_rim2)
V = Gd["v"].astype(float); F = Gd["f"].astype(np.int64); L = Gd["l"]; cap = Gd["cap"].astype(bool); fc = V[F].mean(1)
m = np.flatnonzero((L == 3) & ~cap & (np.linalg.norm(fc - C, axis=1) < 8) & (fc[:, 2] < 135.5))
sub = F[m]; A = sparse.coo_matrix((np.ones(sub.size), (np.repeat(np.arange(len(m)), 3), sub.ravel())), shape=(len(m), len(V))).tocsr()
lab = connected_components(A @ A.T, directed=False)[1]; cuff = m[lab == np.bincount(lab).argmax()]
img = np.zeros((N, N), bool)
for f in F[cuff]:
    rr, cc = polygon(iy(V[f, 1]), iz(V[f, 2]), (N, N)); img[rr, cc] = True
img = ndi.binary_closing(img, structure=disk(0.5)); YB = ay[img.any(1)].max() - 0.4
colz = az[img[iy(YB - 0.5)]]; img[iy(YB - 1.0):iy(YB) + 1, iz(colz.min()):iz(colz.max()) + 1] = True
cuffm = ndi.binary_fill_holes(img) & (Yg <= YB)
# hand stub inside the cuff mouth (inner edge) and the hand just past the cuff end (outer edge, flush)
def hand_at(xs):
    h = np.zeros((N, N), bool)
    for x in xs:
        c = fillc(section(Bd, x))
        if 0 < c.sum() * G * G < 120: h |= c
    return ndi.binary_opening(h, structure=disk(0.3))
stub = hand_at(np.arange(XEND - 0.6, XEND + 0.01, 0.1))
flare = hand_at(np.arange(XEND + 0.2, XEND + 0.61, 0.1))
flare = ndi.binary_closing(np.pad(flare, 100), structure=disk(1.0))[100:-100, 100:-100]
print(f"stub {stub.sum() * G * G:.1f} mm2, flare {flare.sum() * G * G:.1f} mm2, cuff {cuffm.sum() * G * G:.1f} mm2")
outer = smooth(ndi.binary_erosion(cuffm & flare, structure=disk(EDGE)), 6)
DEPTH = 1.2   # the hand stub inside the cuff is not a closed shape in the model (it shares the cuff wall), so the filler is a band
             # DEPTH mm in from the flush outer edge: it only has to fill the slot you see, and nothing deep can block it
ring = outer & ~smooth(ndi.binary_erosion(outer, structure=disk(DEPTH)), 4)
YOPEN = ay[outer.any(1)].max() - DEPTH - 0.15   # open the back so it slides over the wrist from the front
ring &= Yg <= YOPEN; print(f'open at the back from y {YOPEN:.2f}')
ring = ndi.binary_opening(ring, structure=disk(0.25)); lab2, nl = ndi.label(ring)
ring = lab2 == (1 + int(np.argmax(ndi.sum(ring, lab2, range(1, nl + 1)))))
w = ndi.distance_transform_edt(ring) * G; print(f"ring width max {2 * w.max():.2f} mm")
cuffm = outer   # taper measured from the outer (visible) edge
yy0, zz0 = ay[ring.any(1)], az[ring.any(0)]
print(f"shim outline {np.ptp(yy0):.2f} x {np.ptp(zz0):.2f} mm, wall {ring.sum() * G * G:.1f} mm2")
np.save("shim3_ring.npy", ring)
dout = ndi.distance_transform_edt(ring) * G                    # mm in from the ring's edge
dcuff = ndi.distance_transform_edt(cuffm) * G                   # mm in from the cuff's outer outline
for T in TS:
    th = np.where(ring, T - TAPER * np.clip(dcuff / 1.5, 0, 1), 0.0)
    nt = int(round(T / G)) + 1; pad = 6
    xs = (np.arange(nt + 2 * pad) - pad + 0.5) * G
    vol = (xs[:, None, None] >= 0) & (xs[:, None, None] <= th[None])
    vol = ndi.gaussian_filter(vol.astype(np.float32), (1.0, 1.5, 1.5))
    vv, ff, _, _ = marching_cubes(vol, 0.5, spacing=(G, G, G)); ff = ff[:, ::-1]
    xx = vv[:, 0] - pad * G + XEND; yy = vv[:, 1] + ay[0]; zz = vv[:, 2] + az[0]
    np.savez(f"shim3_{T:.2f}_world.npz", v=np.stack([xx, yy, zz], 1), f=ff, l=np.zeros(len(ff), np.int16))
    np.savez(f"shim3_{T:.2f}_print.npz", v=np.stack([yy - yy.min(), zz - zz.min(), xx - xx.min()], 1), f=ff[:, ::-1], l=np.zeros(len(ff), np.int16))
    print(f"T {T}: {len(ff)} faces, thickness outer {T} inner {T - TAPER:.2f}")
