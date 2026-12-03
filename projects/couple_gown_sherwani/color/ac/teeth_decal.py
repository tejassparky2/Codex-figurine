"""Bride's teeth as ONE smooth white crescent at sub-triangle resolution (owner 2026-12-03: "fix ... her ... theeth").
Why: the face-level front redraw (colour_cleanup redraw, sigma 0.3) gave sawtooth spikes and LESS white, because the
mouth triangles are 0.3-0.5 mm; a fold-bounded piece leaks over the lips (no crease: 139-141 mm2 at fold 20-50 deg,
ac/teeth_piece.py).  Here the crescent is drawn in 2-D from the SCULPT (the teeth sit behind the lips: front depth
recess), smoothed, and painted with decal_refine.refine (conforming subdivision, surface unchanged).
usage: teeth_decal.py part_in.npz part_out.npz [--thr 0.12] [--sigma 0.25] [--levels 2] [--design out.png]
Works in the 130 mm part frame (whole-frame window scaled 130/150, z shift from relabel_parts).
"""
import argparse
import sys
from pathlib import Path

import numpy as np
from PIL import Image
from scipy import ndimage as ndi

H = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(H.parents[2] / "scripts"))
import meshops  # noqa: E402
from decal_refine import refine  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("inp"); ap.add_argument("out")
ap.add_argument("--dz", type=float, default=-0.867, help="z shift whole->part (relabel_parts prints it)")
ap.add_argument("--win", type=float, nargs=4, default=[-13.5, -3.5, 95.5, 100.5], help="whole-frame x0 x1 z0 z1")
ap.add_argument("--ppm", type=float, default=100.0)
ap.add_argument("--thr", type=float, default=0.12, help="recess (mm) behind the smoothed lip surface = mouth opening")
ap.add_argument("--big", type=float, default=0.8, help="sigma (mm) of the smooth surface the recess is measured from")
ap.add_argument("--close", type=float, default=1.5, help="bridge width (mm): wider than the mouth opening")
ap.add_argument("--sigma", type=float, default=0.25, help="edge smoothing (mm) of the crescent")
ap.add_argument("--levels", type=int, default=2)
ap.add_argument("--poly", type=float, nargs="+", help="crescent outline x z x z ... in WHOLE-frame mm (drawn on the close-up); replaces the recess search")
ap.add_argument("--design")
ap.add_argument("--dry", action="store_true", help="design image only")
a = ap.parse_args()

S = 130.0 / 150.0
x0, x1, z0, z1 = a.win[0] * S, a.win[1] * S, a.win[2] * S + a.dz, a.win[3] * S + a.dz
z = dict(np.load(a.inp))
V, F, L = z["v"].astype(float), z["f"].astype(np.int64), np.asarray(z["l"]).astype(np.int64)
nrm, area = meshops.face_normals_areas(V, F)
c = V[F].mean(1)
m = 0.6
cand = np.flatnonzero((c[:, 0] > x0 - m) & (c[:, 0] < x1 + m) & (c[:, 2] > z0 - m) & (c[:, 2] < z1 + m) & (nrm[:, 1] < 0.2))
# only the front surface of the face: drop anything far behind the nearest point (back of the head)
cand = cand[c[cand, 1] < c[cand, 1].min() + 6.0]
PPM = a.ppm
Wd, Ht = int(np.ceil((x1 - x0) * PPM)), int(np.ceil((z1 - z0) * PPM))
ID = np.full((Ht, Wd), -1, np.int64)
D = np.full((Ht, Wd), np.inf)
for k in cand:                                      # tiny z-buffer rasteriser, camera looks along +y
    p = V[F[k]]
    px, pz = (p[:, 0] - x0) * PPM, (z1 - p[:, 2]) * PPM
    cmin, cmax = max(int(np.floor(px.min())), 0), min(int(np.ceil(px.max())), Wd - 1)
    rmin, rmax = max(int(np.floor(pz.min())), 0), min(int(np.ceil(pz.max())), Ht - 1)
    if cmin > cmax or rmin > rmax:
        continue
    cc, rr = np.meshgrid(np.arange(cmin, cmax + 1) + 0.5, np.arange(rmin, rmax + 1) + 0.5)
    det = (pz[1] - pz[2]) * (px[0] - px[2]) + (px[2] - px[1]) * (pz[0] - pz[2])
    if abs(det) < 1e-12:
        continue
    w0 = ((pz[1] - pz[2]) * (cc - px[2]) + (px[2] - px[1]) * (rr - pz[2])) / det
    w1 = ((pz[2] - pz[0]) * (cc - px[2]) + (px[0] - px[2]) * (rr - pz[2])) / det
    w2 = 1 - w0 - w1
    ins = (w0 >= -1e-6) & (w1 >= -1e-6) & (w2 >= -1e-6)
    if not ins.any():
        continue
    y = w0 * p[0, 1] + w1 * p[1, 1] + w2 * p[2, 1]
    R, C = (rr[ins] - 0.5).astype(int), (cc[ins] - 0.5).astype(int)
    closer = y[ins] < D[R, C]
    D[R[closer], C[closer]] = y[ins][closer]
    ID[R[closer], C[closer]] = k
ok = ID >= 0
Df = np.where(ok, D, np.nanmax(np.where(ok, D, np.nan)))
# recess = how far behind a smooth surface spanning the lips; the smooth surface is taken from the
# nearer (lip) points only: grey closing lifts it over the mouth gap
near = ndi.grey_closing(-Df, size=int(a.close * PPM))      # fills the mouth valley: the lips bridge the gap
near = ndi.gaussian_filter(-near, a.big * PPM)
rec = Df - near
lab = np.where(ok, L[np.maximum(ID, 0)], -1)
mouth = ndi.binary_fill_holes(ok & (rec > a.thr)) & np.isin(lab, [0, 2])      # the groove ring around the teeth, filled
if a.poly:
    from PIL import ImageDraw
    pts = np.array(a.poly).reshape(-1, 2)
    pc = [((x * S - x0) * PPM, (z1 - (zz * S + a.dz)) * PPM) for x, zz in pts]
    pim = Image.new("L", (Wd, Ht), 0); ImageDraw.Draw(pim).polygon(pc, fill=1)
    mouth = np.array(pim, bool)
cc_, k = ndi.label(mouth)
if not k:
    raise SystemExit("no recess found: lower --thr")
# the crescent = the recess component holding the most painted teeth white
score = ndi.sum((lab == 2).astype(float), cc_, range(1, k + 1)) + 1e-3 * ndi.sum(mouth, cc_, range(1, k + 1))
teeth = cc_ == 1 + int(np.argmax(score))
teeth = ndi.binary_fill_holes(teeth)
teeth = ndi.gaussian_filter(teeth.astype(float), a.sigma * PPM) > 0.5
teeth = ndi.binary_fill_holes(teeth)
edit = ok & np.isin(lab, [0, 2])
cls = np.where(edit, np.where(teeth, 2, 0), -1)
print(f"window part x {x0:.2f}..{x1:.2f} z {z0:.2f}..{z1:.2f}, {len(cand)} faces rasterised; "
      f"white now {(lab == 2).sum() / PPM**2:.2f} mm2, crescent {teeth.sum() / PPM**2:.2f} mm2 (front)")
if a.design:
    pal = {-1: (200, 200, 210), 0: (230, 186, 168), 1: (20, 20, 20), 2: (250, 250, 250), 3: (255, 204, 51), 4: (133, 76, 131)}
    im0 = np.zeros(lab.shape + (3,), np.uint8)
    for kk, col in pal.items():
        im0[lab == kk] = col
    rv = np.clip((rec - rec[ok].min()) / max(np.ptp(rec[ok]), 1e-6) * 255, 0, 255).astype(np.uint8)
    im1 = np.stack([rv] * 3, -1); im1[mouth] = (im1[mouth] * 0.5 + np.array([0, 120, 255]) * 0.5).astype(np.uint8)
    im2 = np.zeros_like(im0)
    for kk, col in pal.items():
        im2[cls == kk] = col
    Image.fromarray(np.vstack([im0, im1, im2])).resize((Wd * 2, Ht * 6 // 1)).save(a.design)
    np.savez(Path(a.design).with_suffix(".npz"), D=Df, ok=ok, lab=lab, ID=ID)
if a.dry:
    sys.exit()

# paint: refine visible faces in the window, then each sub-face takes the class at its centroid if the camera sees
# its own source face there (decal_refine rule)
own = np.arange(len(F))
seen = np.zeros(len(F), bool); seen[ID[ok]] = True
v2, f2, l2, src = V, F, L, own
for _ in range(a.levels):
    cen = v2[f2].mean(1)
    sel = seen[src] & (cen[:, 0] >= x0) & (cen[:, 0] <= x1) & (cen[:, 2] >= z0) & (cen[:, 2] <= z1)
    v2, f2, l2, src = refine(v2, f2, l2, src, sel)
cen = v2[f2].mean(1)
col = np.floor((cen[:, 0] - x0) * PPM).astype(int); row = np.floor((z1 - cen[:, 2]) * PPM).astype(int)
inb = (col >= 0) & (col < Wd) & (row >= 0) & (row < Ht)
hit = np.zeros(len(f2), bool)
hit[inb] = (ID[row[inb], col[inb]] == src[inb]) & (cls[row[inb], col[inb]] >= 0)
new = l2.copy(); new[hit] = cls[row[hit], col[hit]]
# islands under 0.1 mm2 in the window (edge-on sub-faces the camera misses: skin streaks in the white) take the label
# they share the longest border with (decal_refine rule)
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
_, arf = meshops.face_normals_areas(v2, f2)
fa, fb, ev = meshops.face_adjacency(f2, len(v2))
EL = np.linalg.norm(v2[ev[:, 0]] - v2[ev[:, 1]], axis=1)
inw = (cen[:, 0] >= x0) & (cen[:, 0] <= x1) & (cen[:, 2] >= z0) & (cen[:, 2] <= z1)
K = int(new.max()) + 1
for _ in range(6):
    same = new[fa] == new[fb]
    nc, cc2 = connected_components(coo_matrix((np.ones(same.sum()), (fa[same], fb[same])), shape=(len(f2),) * 2), directed=False)
    small = (np.bincount(cc2, weights=arf, minlength=nc) < 0.1) & (np.bincount(cc2, weights=inw.astype(float), minlength=nc) > 0)
    if not small.any():
        break
    d = ~same
    B = coo_matrix((np.r_[EL[d], EL[d]], (np.r_[cc2[fa[d]], cc2[fb[d]]], np.r_[new[fb[d]], new[fa[d]]])), shape=(nc, K)).toarray()
    chg = small[cc2]
    new[chg] = B.argmax(1)[cc2[chg]]
    print(f"islands: {chg.sum()} sub-faces merged")
area0 = area.sum(); area1 = meshops.face_normals_areas(v2, f2)[1].sum()
assert meshops.open_edge_count(f2, len(v2)) == 0, "open edges"
assert abs(area1 - area0) / area0 < 1e-9, "area changed"
out = {k: (np.asarray(val)[src] if np.asarray(val).shape[:1] == (len(F),) and k not in ("v",) else val) for k, val in z.items()}
out["v"], out["f"], out["l"] = v2.astype(z["v"].dtype), f2.astype(z["f"].dtype), new.astype(np.asarray(z["l"]).dtype)
np.savez(a.out, **out)
_, ar2 = meshops.face_normals_areas(v2, f2)
print(f"teeth decal: {len(F):,} -> {len(f2):,} faces, {hit.sum():,} sub-faces painted, white {ar2[new == 2].sum() - area[L == 2].sum():+.2f} mm2, "
      f"skin {ar2[new == 0].sum() - area[L == 0].sum():+.2f} mm2; watertight, area unchanged")
