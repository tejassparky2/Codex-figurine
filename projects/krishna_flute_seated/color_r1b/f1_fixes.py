"""r1b f1 (row 5): back waist skin notch -> green (skin piece < 60 mm2 under the panel's waistband, bordered only by
green/yellow); back waist bead row -> gold by SHAPE (back-view height map: bumps above a 0.7 mm grey opening > BUMP
mm, yellow, within 2.2 mm of the green panel; = the dhoti's gold bead borders elsewhere); islands: green < 2 mm2 in
gold -> gold, yellow < 1 mm2 in gold -> gold, gold < 1 mm2 in yellow below z 47 (dhoti flecks) -> yellow.
in work/e2.npz -> work/f1.npz"""
import sys, json, os
sys.path.insert(0, __file__.replace("\\", "/").rsplit("/", 1)[0])
import numpy as np, r, meshops
from scipy import ndimage as ndi
from scipy.spatial import cKDTree
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from PIL import Image
BUMP = float(os.environ.get("BUMP", 0.2))
z, V, F, L = r.load(r.WB / "e2.npz"); n = len(F); c = V[F].mean(1); A = r.job.areas(V, F)
fa, fb, _ = meshops.face_adjacency(F, len(V))
info = {}


def comps(L):
    same = L[fa] == L[fb]
    nc, cp = connected_components(coo_matrix((np.ones(same.sum()), (fa[same], fb[same])), shape=(n, n)), directed=False)
    ca = np.bincount(cp, A, nc)
    d = ~same
    nbmask = np.zeros((nc, 6), bool)
    np.logical_or.at(nbmask, (cp[fa[d]], L[fb[d]]), True); np.logical_or.at(nbmask, (cp[fb[d]], L[fa[d]]), True)
    return cp, ca, nbmask


# 1 skin notch
cp, ca, nb = comps(L)
box = (c[:, 1] > 15) & (c[:, 2] > 24) & (c[:, 2] < 34)
ks = np.unique(cp[box & (L == r.SKIN)])
notch = np.zeros(n, bool)
for k in ks:
    if ca[k] < 60 and not nb[k, [0, 1, 2, 3]].any() and nb[k, r.GREEN]:
        notch |= cp == k
L[notch] = r.GREEN; info["notch_to_green_mm2"] = round(float(A[notch].sum()), 2)
# 2 back waist beads
o = np.array([0.0, 40.0, 30.0]); eu = np.array([-1.0, 0, 0]); ev = np.array([0, 0, 1.0]); en = np.array([0, 1.0, 0])
keep = (c[:, 1] > 0) & (c[:, 2] > 18) & (c[:, 2] < 44)
PPM = 30
g = r.hmap.grid(V, F, keep, o, eu, ev, en, ab=(0.0, 0.0), half=24.0, ppm=PPM)
fid = g["fid"]; ok = fid >= 0
idx = ndi.distance_transform_edt(~ok, return_distances=False, return_indices=True)
Hn = np.where(ok, g["h"], np.nan)[tuple(idx)]
bump = Hn - ndi.grey_opening(Hn, footprint=r.disk(0.7 * PPM))
Lim = np.where(ok, L[np.maximum(fid, 0)], -1)
dg = ndi.distance_transform_edt(Lim != r.GREEN) / PPM
bead = ok & (Lim == r.YELLOW) & (bump > BUMP) & (dg < 2.6) & (Hn > np.nanpercentile(Hn[ok], 5))
bead = ndi.binary_opening(bead, iterations=1)
lb, k = ndi.label(bead)
if k:
    sz = ndi.sum(np.ones_like(lb), lb, range(1, k + 1)) / PPM ** 2
    bead = np.isin(lb, 1 + np.flatnonzero((sz > 0.15) & (sz < 4.0)))
pf = np.unique(fid[bead])
pick = np.zeros(n, bool); pick[pf] = True
# grow 3 rings into yellow faces close to the picked bead surfaces (bead flanks the back view does not see)
for _ in range(3):
    gr = np.zeros(n, bool); gr[fa[pick[fb]]] = True; gr[fb[pick[fa]]] = True
    pick |= gr & (L == r.YELLOW) & (c[:, 1] > 8)
if os.environ.get("BEADS", "0") != "1": pick[:] = False   # r1b tries BUMP 0.2 / 0.09: patchy (some beads gold, some yellow): OFF
L[pick] = r.GOLD; info["back_beads_gold_mm2"] = round(float(A[pick].sum()), 2); info["bead_pieces_2d"] = int(len(np.unique(lb[bead])) - 1) if k else 0
img = np.zeros(ok.shape + (3,), np.uint8); img[..., 0] = (np.clip(bump / 0.5, 0, 1) * 255).astype(np.uint8)
img[Lim == r.GREEN, 1] = 120; img[bead] = (255, 255, 0)
Image.fromarray(img).save(r.CK / "f1_beads.png")
# 3 islands
cp, ca, nb = comps(L)
cl = np.zeros(len(ca), np.int64); cl[cp] = L
only = lambda k, lab: nb[k, lab] and nb[k].sum() == 1  # noqa
rules = [(r.GREEN, r.GOLD, 2.0, None), (r.YELLOW, r.GOLD, 1.0, None), (r.GOLD, r.YELLOW, 1.0, 47.0)]
for src, dst, amax, zmax in rules:
    ks = np.flatnonzero((cl == src) & (ca < amax) & nb[:, dst] & (nb.sum(1) == 1))
    m = np.isin(cp, ks)
    if zmax is not None:
        m &= c[:, 2] < zmax
    P = z["protect"].astype(bool) if "protect" in z else np.zeros(n, bool)
    m &= ~P
    L[m] = dst
    info[f"islands_{src}_to_{dst}_mm2"] = round(float(A[m].sum()), 2); info[f"islands_{src}_to_{dst}_n"] = int(len(ks))
z["l"] = L.astype(np.uint8)
np.savez(r.WB / "f1.npz", **z)
json.dump(info, open(r.WB / "f1.json", "w"), indent=1); print(info)
