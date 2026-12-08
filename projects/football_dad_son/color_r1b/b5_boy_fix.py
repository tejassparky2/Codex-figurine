"""color_r1b b5 (coordinator review of r1b_boy_fringe_teeth.png), replaces b4; input = b3 output (work/fringe1.npz).
1 FRINGE: the curl squiggles were still raised in skin on the forehead (b3 Taubin barely moved them, p50 0.09 mm).
  Fit the forehead as a height field y = f(x, z) (intake; the boy looks along -y): robust cubic least squares on the
  boy's skin vertices in the forehead box (x 13..41, z from the sunglasses top + 1 mm to 156, front-facing), refit 4x
  dropping points raised above the fit by > 0.03 mm.  Every skin-only vertex in the band (sunglasses top + 3 mm up to
  the curls) is moved onto the fit: y += w (f - y) where it is raised (f - y < 0 means behind? no: front = -y, raised =
  y < f), w = smoothstep ramps 0 -> 1 over 0.4 mm from the vertices touching black (curl ends keep their crease) and
  over 1 mm above the band bottom.  Vertex moves only.
2-4 TEETH (white only on crown clay, cavity / gums / lips skin): in the s3 mouth frame (o (27.5,-30,126), h = -y),
  front height map Hf (80 px/mm) of the mouth.  Old white faces stay white iff h >= Hf - 1.0 (within 1 mm behind the
  front-most surface: crown faces, not the palate or the cavity floor seen from below) and h > thr (upper row
  b > -0.6: -2.8, lower row: -2.3); else skin.  The lower crown clay (vertices of lower white faces only) is Taubin-
  smoothed 20x; white pieces < 0.5 mm2 -> skin (flakes at the mouth corners), skin pieces < 0.25 mm2 inside white ->
  white; then csmooth sigma 0.25 along the white|skin chain in the mouth (no spikes).
usage: b5_boy_fix.py beard3.npz out.npz   (v2: input = before b3; the fringe step replaces b3)"""
import sys, json, time
sys.path.insert(0, "projects/football_dad_son/color_r1"); sys.path.insert(0, "projects/football_dad_son/color_r1/face")
sys.path.insert(1, "projects/couple_gown_sherwani/color_r7"); sys.path.insert(2, "scripts")
import numpy as np, job, hmap, csmooth, meshops
from scipy.sparse import coo_matrix, diags
from scipy.sparse.csgraph import connected_components
from scipy.spatial import cKDTree

t0 = time.time()
z = dict(np.load(sys.argv[1]))
t = np.radians(-15.0); c_, s_ = np.cos(t), np.sin(t); Rz = np.array([[c_, s_, 0], [-s_, c_, 0], [0, 0, 1]])
V = z["v"].astype(float); F = z["f"].astype(np.int64); L = z["l"].astype(np.int64).copy(); nf0 = len(F)
P = z["person"].astype(np.int64); prot = z["protect"].astype(bool)
X = V @ Rz.T + np.array([0, 0, 1.0])
info = {}
# ---------------- 1 fringe (v2) ----------------
# v1 (cubic fit + raised-only moves, front-facing only) fitted BEHIND the forehead (606 of 5631 points kept) and tore
# the strands into shards at their fixed roots (renders/fringe_grey_v5.png).  v2: the forehead base is the
# morphological OPENING of the front height map (removes raised features narrower than 1.2 mm, keeps the forehead
# shape), smoothed 0.3 mm; every skin-only vertex in the band (any normal) standing in front of the base by > 0.02 mm
# goes onto it along the view axis (w ramps 0 -> 1 over 0.6 mm from vertices touching black and over 1 mm above the
# band bottom), then 10 Taubin passes on the moved vertices relax the collapsed strand faces.
from scipy import ndimage as ndi
skinB = (P == 1) & (L == job.SKIN)
vskin = np.zeros(len(X), bool); vskin[F[skinB].ravel()] = True
vother = np.zeros(len(X), bool); vother[F[~skinB].ravel()] = True
cF = X[F].mean(1)
glass = (P == 1) & (L == job.BLACK) & (cF[:, 2] < 143.5) & (cF[:, 2] > 130) & (np.abs(cF[:, 0] - 26.4) < 14) & (cF[:, 1] < -25)
gtop = float(np.percentile(X[F[glass]].reshape(-1, 3)[:, 2], 99.5))
of = np.array([26.4, -31.0, 149.0]); fu = np.array([1.0, 0, 0]); fv_ = np.array([0, 0, 1.0]); fe = np.array([0, -1.0, 0])
nearB = (P == 1) & (np.linalg.norm(cF - of, axis=1) < 22)
gf = hmap.grid(X, F, nearB, of, fu, fv_, fe, ab=(0.0, 0.0), half=10.0, ppm=40)
Hh = gf["h"]; okh = np.isfinite(Hh)
ii = ndi.distance_transform_edt(~okh, return_distances=False, return_indices=True); Hfill = Hh[tuple(ii)]
base = ndi.gaussian_filter(ndi.grey_opening(Hfill, size=(48, 48)), 0.3 * 40)
hv = (X - of) @ fe
bv = hmap.sample(base, gf, X, np.nan)
band = vskin & ~vother & (np.abs(X[:, 0] - 26.4) < 14) & (X[:, 2] > gtop + 1.2) & (X[:, 2] < 158) & (X[:, 1] < -15) & np.isfinite(bv)
tr = cKDTree(X[vother & (np.abs(X[:, 0] - 26.4) < 16) & (X[:, 2] > gtop)])
dh, _ = tr.query(X, k=1, distance_upper_bound=3.0)
w1 = np.clip(dh / 1.0, 0, 1); w2 = np.clip((X[:, 2] - (gtop + 1.2)) / 0.8, 0, 1)   # v3: the lowest squiggles sit 1.5-3.5 mm above the rim
w = w1 * w1 * (3 - 2 * w1) * (w2 * w2 * (3 - 2 * w2))
mvv = band & (hv > bv + 0.02)
X0 = X.copy()
X[mvv] -= fe * (w[mvv] * (hv[mvv] - bv[mvv]))[:, None]
E_ = np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]); E_ = np.concatenate([E_, E_[:, ::-1]])
Adj_ = coo_matrix((np.ones(len(E_)), (E_[:, 0], E_[:, 1])), shape=(len(X), len(X))).tocsr(); Adj_.data[:] = 1
Wm_ = diags(1 / np.maximum(np.asarray(Adj_.sum(1)).ravel(), 1)) @ Adj_
# v3 (fringe_grey_v6: thin crease lines left where the strands collapsed): 40 rounds of a Laplacian step (0.5, scaled
# by w) on every band vertex near the base, each followed by re-projection of raised vertices onto the base.
ridx = np.flatnonzero(band & (w > 0) & (mvv | (np.abs(hv - bv) < 0.15)))
wr = w[ridx][:, None]
for _ in range(40):
    M = Wm_ @ X
    X[ridx] += 0.5 * wr * (M[ridx] - X[ridx])
    hr = (X[ridx] - of) @ fe; br = hmap.sample(base, gf, X[ridx], np.nan)
    up_ = np.isfinite(br) & (hr > br)
    X[ridx[up_]] -= fe * (w[ridx[up_]] * (hr[up_] - br[up_]))[:, None]
mvd = np.linalg.norm(X - X0, axis=1)
info["fringe"] = {"sunglasses_top_z": round(gtop, 2), "moved_vertices": int(mvv.sum()),
                  "move_mm_p50_p99_max": np.percentile(mvd[mvv], [50, 99, 100]).round(3).tolist() if mvv.any() else None}
# ---------------- 2-4 teeth ----------------
o = np.array([27.5, -30.0, 126.0]); eu = np.array([1.0, 0, 0]); ev = np.array([0, 0, 1.0]); en = np.array([0, -1.0, 0])
# v3c: clay fins at the +u mouth corner (corner_v6.png: a thin flap below the last upper crown and a curled rim behind
# it, both carried white paint): 30 Taubin rounds on the boy's vertices in a 0.9 x 0.8 mm box there shrink the fins.
qv = X - o
fin = (P[0] == P[0]) & (np.abs(qv[:, 0] - 3.4) < 0.9) & (np.abs(qv[:, 2] - 0.9) < 0.8) & (qv @ en > -3.0) & (qv @ en < 1.5)
vb_ = np.zeros(len(X), bool); vb_[F[P == 1].ravel()] = True
fidx = np.flatnonzero(fin & vb_)
Xf0 = X.copy()
for _ in range(30):
    for lam in (0.6, -0.62):
        M = Wm_ @ X
        X[fidx] += lam * (M[fidx] - X[fidx])
info["corner_fin_smooth"] = {"vertices": int(len(fidx)), "move_mm_max": round(float(np.linalg.norm(X - Xf0, axis=1).max()), 3)}
c = X[F].mean(1); q = c - o; h = q @ en; b = q @ ev
near = (P == 1) & (np.linalg.norm(q, axis=1) < 7.0)
g = hmap.grid(X, F, near, o, eu, ev, en, ab=(0.0, -0.5), half=6.0, ppm=80)
Hf = hmap.sample(np.where(np.isfinite(g["h"]), g["h"], -99), g, c, -99)
W0 = near & (L == job.WHITE)
thr = np.where(b > -0.6, -2.8, -2.3)
crown = W0 & (h >= Hf - 1.0) & (h > thr)
L[W0 & ~crown] = job.SKIN
# lower crown clay smoothing
low = crown & (b <= -0.6)
vlow = np.zeros(len(X), bool); vlow[F[low].ravel()] = True
vnw = np.zeros(len(X), bool); vnw[F[~crown].ravel()] = True
lidx = np.flatnonzero(vlow & ~vnw)
E = np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]); E = np.concatenate([E, E[:, ::-1]])
Adj = coo_matrix((np.ones(len(E)), (E[:, 0], E[:, 1])), shape=(len(X), len(X))).tocsr(); Adj.data[:] = 1
Wm = diags(1 / np.maximum(np.asarray(Adj.sum(1)).ravel(), 1)) @ Adj
X1 = X.copy()
for _ in range(20):
    for lam in (0.6, -0.62):
        M = Wm @ X
        X[lidx] += lam * (M[lidx] - X[lidx])
info["lower_crown_smooth"] = {"vertices": int(len(lidx)), "move_mm_max": round(float(np.linalg.norm(X - X1, axis=1).max()), 3)}
# v3 (boy_after_v5.png: tongue blob white behind the lower row, white spike / curled flake on the skin at the +u
# corner): white = flood fill from crown seeds that never crosses a CONCAVE crease edge (dihedral > 25 deg, the crown |
# lip / gum / tongue clay edge), limited to faces within 0.15 mm of crown0, and in the lower row only up to the crown
# tops (b <= btop(u) + 0.12, btop from the front 0.45 mm of the row): the tongue rising behind the crowns is skin.
cr0 = crown.copy()
L[near & (L == job.WHITE)] = job.SKIN
N_, A = meshops.face_normals_areas(X, F); fa, fb, ev_ = meshops.face_adjacency(F, len(X))
c = X[F].mean(1); q = c - o; h = q @ en; b = q @ ev; u = q @ eu
cosd = np.einsum("ij,ij->i", N_[fa], N_[fb]).clip(-1, 1)
conc = np.einsum("ij,ij->i", c[fb] - c[fa], N_[fa]) > 0
crease = conc & (cosd < np.cos(np.radians(25)))
same = cr0[fa] & cr0[fb]
ncmp, cmp_ = connected_components(coo_matrix((np.ones(same.sum()), (fa[same], fb[same])), shape=(nf0, nf0)), directed=False)
ar0 = np.bincount(cmp_[cr0], A[cr0], ncmp)
lowc = np.zeros(ncmp, bool)
for k in np.flatnonzero(ar0 > 1.0):
    lowc[k] = np.median(b[cr0 & (cmp_ == k)]) < -0.6
okb = np.ones(nf0, bool)
lowm = cr0 & lowc[cmp_]
ub = np.floor(u / 0.25).astype(int)
for k in np.unique(ub[lowm]):
    m = lowm & (ub == k)
    hm = h[m].max(); fr = m & (h > hm - 0.45)
    okb[m & (b > b[fr].max() + 0.12)] = False
# v3d: upper row: white only within 1.0 mm behind the row front at that u (corner_v6: the back wall of the last +u
# crown showed as a downward white spike from the front and a curled white hook at yaw -35)
upm = cr0 & ~lowc[cmp_]
for k in np.unique(ub[upm]):
    m = upm & (ub == k)
    okb[m & (h < h[m].max() - 1.0)] = False
info["upper_deep_cut_mm2"] = round(float(A[upm & ~okb].sum()), 3)
tcr = cKDTree(c[cr0])
dcr, _ = tcr.query(c, k=1, distance_upper_bound=0.3)
allow = cr0 & okb      # v3b: no growth (growing 0.15 mm onto the gums gave sawtooth edges, corner_v6.png)
tnw = cKDTree(c[near & ~cr0])
dnw, _ = tnw.query(c, k=1, distance_upper_bound=1.0)
seed = cr0 & okb & (dnw > 0.2)
pas = allow[fa] & allow[fb] & ~crease
ncc, cc = connected_components(coo_matrix((np.ones(pas.sum()), (fa[pas], fb[pas])), shape=(nf0, nf0)), directed=False)
good = np.zeros(ncc, bool); good[cc[seed]] = True
white = allow & good[cc]
# v3c: opening r 0.12 mm (Euclid on face centroids) drops white spikes and curled flakes thinner than ~0.25 mm
# (corner_v6.png: spike down the skin column and a flake behind the last +u crown)
tn = cKDTree(c[near & ~white]); dn_, _ = tn.query(c, k=1, distance_upper_bound=0.5)
ero = white & (dn_ > 0.12)
te = cKDTree(c[ero]); de_, _ = te.query(c, k=1, distance_upper_bound=0.5)
white_o = white & (de_ <= 0.14)
info["opening_removed_mm2"] = round(float(A[white & ~white_o].sum()), 3)
white = white_o
L[white] = job.WHITE
info["teeth_v3"] = {"crease_edges_in_mouth": int((crease & near[fa]).sum()), "crown0_mm2": round(float(A[cr0].sum()), 2),
                    "tongue_cut_mm2": round(float(A[cr0 & ~okb].sum()), 2), "white_mm2": round(float(A[white].sum()), 2),
                    "added_mm2": round(float(A[white & ~cr0].sum()), 3), "removed_mm2": round(float(A[cr0 & ~white].sum()), 3)}
# despeckle
for lab_from, lab_to, lim in ((job.WHITE, job.SKIN, 0.5), (job.SKIN, job.WHITE, 0.25)):
    same = L[fa] == L[fb]
    n, comp = connected_components(coo_matrix((np.ones(same.sum()), (fa[same], fb[same])), shape=(nf0, nf0)), directed=False)
    ar = np.bincount(comp, A, n)
    cand = near & (L == lab_from) & (ar[comp] < lim)
    if lab_from == job.SKIN:          # only skin pieces fully inside white
        d = ~same
        Wn = np.zeros((n, 5)); np.add.at(Wn, (comp[fa[d]], L[fb[d]]), 1); np.add.at(Wn, (comp[fb[d]], L[fa[d]]), 1)
        cand &= (Wn[comp, job.WHITE] > 0) & (Wn[comp].sum(1) == Wn[comp, job.WHITE])
    L[cand] = lab_to
    info[f"despeckle_{lab_from}_to_{lab_to}_mm2"] = round(float(A[cand].sum()), 3)
d = dict(v=(X - np.array([0, 0, 1.0])) @ Rz, f=F, l=L, cap=z["cap"].astype(bool) if "cap" in z else np.zeros(nf0, bool),
         protect=prot, src=np.arange(nf0))
d, inf = csmooth.smooth_line(d, near, job.WHITE, job.SKIN, sigma=0.25, min_len=1.0, name="boy_teeth", artefact=0.15,
                             speck=0.05, keep_prot=False, fixed=prot & ~near)   # the mouth faces are protected (s3c): v1 found no chain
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
print(json.dumps(info, default=str)); json.dump(info, open(sys.argv[2].replace(".npz", ".json"), "w"), indent=1, default=str)
