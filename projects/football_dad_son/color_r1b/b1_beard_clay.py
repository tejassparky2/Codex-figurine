"""color_r1b b1 (owner r1b: "all hairs beard all to follow clay and clay edited correctly"): the dad's beard CLAY made
the photo shape, then black painted on that clay.  Face frame = color_r1/work/frames.json person1 (intake; a right,
b up from the eye midpoint).
Photo shape Mp (approved/football_v1_aurasr4x.jpg, model chin 0.74 x the art's lip-to-chin):
  soul patch wedge from right under the lower lip (b -16.05, half-width 2.4) to a 1.05 neck at b -17.9, concave
  shoulders into the goatee; goatee top line b(|a|) = -19.5 / -19.3 / -18.9 / -18.3 at |a| = 2.8 / 4 / 5.5 / 7.4;
  goatee ends at the chin corners |a| <= 7.4; below the top line down to the sculpted goatee bottom.
CLAY: (1) every dad skin/black vertex OUTSIDE Mp in the chin + jaw zone (|a| < 12.5, -26 < b < -15.9) is Taubin-
  smoothed (lambda 0.6 / mu -0.62, N iterations; vertices touching other colours fixed): the sculpted strands above the
  photo top line and the jaw wisps go flat into the skin;  (2) the soul patch (old clay: smooth skin + a small tuft) is
  RAISED along the vertex normal by RAISE mm with a smoothstep falloff over 0.3 mm from the patch edge and vertical
  strand texture 0.07 mm x sin(2 pi a / 0.45 mm).  Vertex moves only (watertight, manifold).
PAINT: black = dad front faces inside Mp that are in the patch, in the old goatee black, or between the old goatee top
  and the photo top line (the sculpted strand strip, now inside the shape); black outside Mp in the zone -> skin; then
  C5 csmooth (sigma 0.3) along that black|skin chain = the clay step.
usage: b1_beard_clay.py in_turned.npz out.npz [iters=150] [raise=0.35]"""
import sys, json, time
sys.path.insert(0, "projects/football_dad_son/color_r1"); sys.path.insert(0, "projects/football_dad_son/color_r1/face")
sys.path.insert(1, "projects/couple_gown_sherwani/color_r7"); sys.path.insert(2, "scripts")
import numpy as np, job, hmap, ffcam, csmooth
from scipy import ndimage as ndi
from scipy.sparse import coo_matrix, diags
from scipy.spatial import cKDTree

t0 = time.time()
z = dict(np.load(sys.argv[1])); ITER = int(sys.argv[3]) if len(sys.argv) > 3 else 150
RAISE = float(sys.argv[4]) if len(sys.argv) > 4 else 0.35
t = np.radians(-15.0); c_, s_ = np.cos(t), np.sin(t); Rz = np.array([[c_, s_, 0], [-s_, c_, 0], [0, 0, 1]])
V = z["v"].astype(float); F = z["f"].astype(np.int64); L = z["l"].astype(np.int64).copy(); nf0 = len(F)
P = z["person"].astype(np.int64); prot = z["protect"].astype(bool)
o, eu, ev, en, _ = ffcam.frame("person1")
toI = lambda X: X @ Rz.T + np.array([0, 0, 1.0])          # noqa
fromI = lambda X: (X - np.array([0, 0, 1.0])) @ Rz         # noqa
Vi = toI(V)
# ---- photo shape (raster 40 px/mm) ----
PPM = 40; A0, A1, B0, B1 = -16.5, 16.5, -30.5, -14.0
Wd, Hd = int((A1 - A0) * PPM), int((B1 - B0) * PPM)
AA, BB = np.meshgrid(A0 + (np.arange(Wd) + 0.5) / PPM, B1 - (np.arange(Hd) + 0.5) / PPM)
TOP = -16.05
wk_b = np.array([-20.3, -19.9, -19.5, -19.1, -18.6, -17.9, -17.3, -16.6, TOP])
wk_w = np.array([5.2, 4.0, 2.8, 1.8, 1.25, 1.05, 1.5, 2.1, 2.4])
patch = (BB <= TOP) & (BB >= -20.3) & (np.abs(AA) <= np.interp(BB, wk_b, wk_w))
patch = ndi.gaussian_filter(patch.astype(float), 0.2 * PPM) > 0.5
TLA, TLB = [0, 2.8, 4.0, 5.5, 7.4], [-19.5, -19.5, -19.3, -18.9, -18.3]
topline = np.interp(np.abs(AA), TLA, TLB)
goat = (np.abs(AA) <= 7.4) & (BB <= topline)
Mp = (patch | goat) & (BB <= TOP)
Mp = ndi.gaussian_filter(Mp.astype(float), 0.15 * PPM) > 0.5
sdP = (ndi.distance_transform_edt(~patch) - ndi.distance_transform_edt(patch)) / PPM   # mm, < 0 inside the patch


def pix(a, b):
    x = np.clip(((a - A0) * PPM).astype(int), 0, Wd - 1); y = np.clip(((B1 - b) * PPM).astype(int), 0, Hd - 1)
    return y, x


def look(img, a, b):
    y, x = pix(a, b)
    return img[y, x] & (a > A0) & (a < A1) & (b > B0) & (b < B1)


def sd_at(a, b):
    y, x = pix(a, b)
    return np.where((a > A0) & (a < A1) & (b > B0) & (b < B1), sdP[y, x], 9.0)


# ---- vertex sets ----
qv = Vi - o; va, vb = qv @ eu, qv @ ev
dadf = (P == 0) & np.isin(L, [job.SKIN, job.BLACK])
vdad = np.zeros(len(V), bool); vdad[F[dadf].ravel()] = True
vbad = np.zeros(len(V), bool); vbad[F[~dadf].ravel()] = True
vprot = np.zeros(len(V), bool); vprot[F[prot].ravel()] = True
zone_v = vdad & ~vbad & ~vprot & (np.abs(va) < 16) & (vb > -29) & (vb < -15.9) & (np.linalg.norm(qv, axis=1) < 38)   # v2: wider (jaw specks left at |a| > 12.5, beard_clay_v1.png)
flat_v = zone_v & ~look(Mp, va, vb)
# ---- (1) Taubin smoothing of the outside-shape clay ----
E = np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]); E = np.concatenate([E, E[:, ::-1]])
Adj = coo_matrix((np.ones(len(E)), (E[:, 0], E[:, 1])), shape=(len(V), len(V))).tocsr(); Adj.data[:] = 1
deg = np.asarray(Adj.sum(1)).ravel(); Wm = diags(1 / np.maximum(deg, 1)) @ Adj
X = Vi.copy(); idx = np.flatnonzero(flat_v)
for it in range(ITER):
    for lam in (0.6, -0.62):
        M = Wm @ X
        X[idx] += lam * (M[idx] - X[idx])
mv1 = np.linalg.norm(X - Vi, axis=1)
# ---- (2) raise the soul patch ----
fn = np.cross(X[F[:, 1]] - X[F[:, 0]], X[F[:, 2]] - X[F[:, 0]])
vn = np.zeros_like(X)
for k in range(3):
    np.add.at(vn, F[:, k], fn)
vn /= np.maximum(np.linalg.norm(vn, axis=1, keepdims=True), 1e-12)
sd = sd_at(va, vb)
pv = vdad & ~vbad & ~vprot & (sd < 0) & (vb < TOP) & (np.linalg.norm(qv, axis=1) < 32) & ((vn @ en) > 0.3)
fall = np.clip(-sd / 0.3, 0, 1); fall = fall * fall * (3 - 2 * fall)
disp = np.where(pv, RAISE * fall + 0.07 * np.sin(2 * np.pi * va / 0.45) * fall, 0.0)
X[pv] += vn[pv] * disp[pv, None]
# ---- self-intersection proxy: raised vertices vs nearby faces that did not move ----
moved = np.linalg.norm(X - Vi, axis=1) > 1e-6
fst = ~moved[F].any(1)
near_static = fst & (np.linalg.norm(X[F].mean(1) - o, axis=1) < 32)
Fs = F[near_static]; cen = X[Fs].mean(1)
fnn = np.cross(X[Fs[:, 1]] - X[Fs[:, 0]], X[Fs[:, 2]] - X[Fs[:, 0]]); fnn /= np.maximum(np.linalg.norm(fnn, axis=1, keepdims=True), 1e-12)
dist, j = cKDTree(cen).query(X[pv], k=1)
side = ((X[pv] - cen[j]) * fnn[j]).sum(1)
risky = int(((dist < 0.25) & (side < -0.02)).sum())
Vnew = fromI(X)
# ---- paint ----
c = X[F].mean(1); qf = c - o; ca, cb, ch = qf @ eu, qf @ ev, qf @ en
near = (P == 0) & (np.linalg.norm(qf, axis=1) < 38) & (cb < -14) & (cb > -30) & (np.abs(ca) < 16)
g = hmap.grid(X, F, near, o, eu, ev, en, ab=(0.0, -20.0), half=8.0, ppm=60)
hm = hmap.sample(np.where(np.isfinite(g["h"]), g["h"], -99), g, c, -99)
front = near & (ch >= hm - 0.6)
inMp = look(Mp, ca, cb); inpatch = sd_at(ca, cb) < 0
oldgoat = (L == job.BLACK) & near & (cb < -17.8)          # the old goatee (not the old under-lip dot)
ab_top = np.full(Wd, -99.0)
xs = np.clip(((ca[oldgoat] - A0) * PPM).astype(int), 0, Wd - 1); np.maximum.at(ab_top, xs, cb[oldgoat])
xcol = np.clip(((ca - A0) * PPM).astype(int), 0, Wd - 1)
tl = np.interp(np.abs(ca), TLA, TLB)
strip = (np.abs(ca) <= 7.4) & (cb <= tl) & (cb >= ab_top[xcol] - 0.3)
black = near & front & inMp & (inpatch | oldgoat | strip) & ~prot
zonef = near & (cb < -15.9) & (np.abs(ca) < 16) & np.isin(L, [job.SKIN, job.BLACK]) & ~prot
Lb = L.copy()
Lb[zonef & (L == job.BLACK) & ~inMp & ~((np.abs(ca) <= 7.4) & (cb < -21))] = job.SKIN
Lb[zonef & (L == job.BLACK) & inMp & (cb > -17.8) & ~inpatch] = job.SKIN
Lb[black] = job.BLACK
T = X[F]; Ar = 0.5 * np.linalg.norm(np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]), axis=1)
info = {"flatten_vertices": int(flat_v.sum()),
        "flatten_move_mm_p50_p99_max": np.percentile(mv1[flat_v], [50, 99, 100]).round(3).tolist() if flat_v.any() else None,
        "patch_vertices": int(pv.sum()), "raise_mm": RAISE, "risky_patch_vertices": risky,
        "black_new_mm2": round(float(Ar[(Lb == job.BLACK) & (L != job.BLACK)].sum()), 3),
        "black_removed_mm2": round(float(Ar[(Lb != job.BLACK) & (L == job.BLACK)].sum()), 3)}
d = dict(v=Vnew, f=F, l=Lb, cap=z["cap"].astype(bool) if "cap" in z else np.zeros(nf0, bool), protect=prot,
         src=np.arange(nf0))
d, inf = csmooth.smooth_line(d, zonef | black, job.BLACK, job.SKIN, sigma=0.3, min_len=2.0, name="dad_beard_clay",
                             artefact=0.3, speck=0.05)
info["csmooth"] = {k: v for k, v in inf.items() if k != "chains"}
src = d["src"]
for k in list(z):
    if k not in ("v", "f", "l", "protect", "cap") and np.ndim(z[k]) >= 1 and len(z[k]) == nf0:
        z[k] = z[k][src]
z.update(v=d["v"].astype(np.float32), f=d["f"].astype(np.int32), l=d["l"].astype(np.uint8), protect=d["protect"])
if "cap" in z:
    z["cap"] = d["cap"]
np.savez(sys.argv[2], **z)
info["faces"] = int(len(d["f"])); info["seconds"] = round(time.time() - t0, 1)
print(json.dumps(info, default=str))
json.dump(info, open(sys.argv[2].replace(".npz", ".json"), "w"), indent=1, default=str)
