"""r1c c3 (row 6): body specks + back waist bead string by PER-BEAD blobs.
1 local majority (shape mask) for gold / yellow / green: a boundary face whose own label holds < OWN of the area within
  RAD mm (centroid KD-tree) and another of the three holds > 0.6 takes that label (2 passes; protected faces fixed).
  Catches the green tongue on the R armlet and gold / yellow flecks that are joined to a big piece (island rules miss them).
2 non-head black specks (z < 70, black piece < 1 mm2) -> the neighbour label with the longest shared edge (anklet fleck).
3 back waist beads: back-view height grid (30 px/mm as r1b f1, now 40), bump = H - grey_opening(H, 0.6 mm), smoothed
  0.08 mm; one blob per LOCAL MAXIMUM (bump > 0.05, 0.5 mm apart) in yellow within 2.6 mm of the green panel;
  the row = robust line z(x) through the maxima (median per 3 mm bin, polyfit 2); keep maxima within 0.6 mm of it;
  each bead = disk of radius 0.42 mm round its maximum & bump > 0.35 x its peak (whole bead or nothing, no threshold
  patchwork); faces seen in the disk + 3 rings of yellow neighbours -> gold.
in work/c2.npz -> work/c3.npz (check/c3_beads.png)"""
import sys, os, json
sys.path.insert(0, __file__.replace("\\", "/").rsplit("/", 1)[0])
import numpy as np, r, meshops
from scipy import ndimage as ndi
from scipy.spatial import cKDTree
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from PIL import Image
OWN, RAD = float(os.environ.get("OWN", 0.15)), float(os.environ.get("RAD", 1.0))
z, V, F, L = r.load(r.WB / "c2.npz"); n = len(F); A = r.job.areas(V, F); c = V[F].mean(1)
P = z["protect"].astype(bool) if "protect" in z else np.zeros(n, bool)
fa, fb, _ = meshops.face_adjacency(F, len(V)); info = {}
# 1 local majority
T3 = np.isin(L, [r.GOLD, r.YELLOW, r.GREEN])
tree = cKDTree(c[T3]); i3 = np.flatnonzero(T3)
for it in range(2):
    d = (L[fa] != L[fb]); bnd = np.zeros(n, bool); bnd[fa[d]] = True; bnd[fb[d]] = True
    cand = np.flatnonzero(bnd & T3 & ~P)
    nb = tree.query_ball_point(c[cand], RAD)
    flip = []
    for f, ii in zip(cand, nb):
        j = i3[ii]; w = np.bincount(L[j], A[j], 6); s = w.sum()
        if s <= 0: continue
        w = w / s; own = w[L[f]]
        if own < OWN:
            k = int(np.argmax(w)); 
            if k != L[f] and w[k] > 0.6: flip.append((f, k))
    if not flip: break
    ff = np.array([x[0] for x in flip]); kk = np.array([x[1] for x in flip])
    for a_, b_ in ((r.GREEN, r.GOLD), (r.GOLD, r.YELLOW), (r.YELLOW, r.GOLD), (r.GOLD, r.GREEN), (r.GREEN, r.YELLOW), (r.YELLOW, r.GREEN)):
        m = (L[ff] == a_) & (kk == b_)
        info[f"maj_{it}_{a_}to{b_}_mm2"] = round(float(A[ff[m]].sum()), 3)
    L[ff] = kk
# 2 non-head black specks
same = L[fa] == L[fb]
nc, cp = connected_components(coo_matrix((np.ones(same.sum()), (fa[same], fb[same])), shape=(n, n)), directed=False)
ca = np.bincount(cp, A, nc); cl = np.zeros(nc, np.int64); cl[cp] = L
cz = np.bincount(cp, A * c[:, 2], nc) / np.maximum(ca, 1e-12)
el = np.linalg.norm(V[F[fa, 0]] - V[F[fa, 1]], axis=1)  # approx shared-edge length proxy
d = ~same; w6 = np.zeros((nc, 6)); np.add.at(w6, (cp[fa[d]], L[fb[d]]), el[d]); np.add.at(w6, (cp[fb[d]], L[fa[d]]), el[d])
sel = (cl == r.BLACK) & (ca < 1.0) & (cz < 70) & (w6.sum(1) > 0)
m = sel[cp] & ~P; L[m] = np.argmax(w6, 1)[cp[m]]
info["black_specks_low_n"] = int(sel.sum()); info["black_specks_low_mm2"] = round(float(A[m].sum()), 3)
# 3 back waist beads
o = np.array([0.0, 40.0, 30.0]); eu = np.array([-1.0, 0, 0]); ev = np.array([0, 0, 1.0]); en = np.array([0, 1.0, 0])
keep = (c[:, 1] > 0) & (c[:, 2] > 18) & (c[:, 2] < 44)
PPM = 40
g = r.hmap.grid(V, F, keep, o, eu, ev, en, ab=(0.0, 0.0), half=24.0, ppm=PPM)
fid = g["fid"]; ok = fid >= 0
idx = ndi.distance_transform_edt(~ok, return_distances=False, return_indices=True)
Hn = np.where(ok, g["h"], np.nan)[tuple(idx)]
bump = ndi.gaussian_filter(Hn - ndi.grey_opening(Hn, footprint=r.disk(0.6 * PPM)), 0.08 * PPM)
Lim = np.where(ok, L[np.maximum(fid, 0)], -1)
dg = ndi.distance_transform_edt(Lim != r.GREEN) / PPM
cand = ok & (Lim == r.YELLOW) & (dg < 2.6) & (bump > 0.05)
mx = (bump == ndi.maximum_filter(bump, footprint=r.disk(0.5 * PPM))) & cand
ys, xs = np.nonzero(mx)
beads = []
# r1c try 1 (polyfit row through 3 mm bins): the dhoti-fold maxima pulled the fit off, 6 of ~25 beads kept.
# try 2: a bead = a ROUND blob (bump > 0.5 x its peak, area 0.12-1.2 mm2, fill of its bbox > 0.55) whose distance to
# the green panel is within 0.45 mm of the median of the round blobs (one string hugging the panel's lower edge)
cnd = []
for (y0, x0) in zip(ys, xs):
    y1, y2 = max(0, y0 - 30), y0 + 31; x1, x2 = max(0, x0 - 30), x0 + 31
    sub = bump[y1:y2, x1:x2] > 0.5 * bump[y0, x0]
    lb_, _ = ndi.label(sub); blob = lb_ == lb_[y0 - y1, x0 - x1]
    ar = blob.sum() / PPM ** 2
    rr_, cc_ = np.nonzero(blob); fill = blob.sum() / max((np.ptp(rr_) + 1) * (np.ptp(cc_) + 1), 1)
    if 0.12 < ar < 1.2 and fill > 0.55 and bump[y0, x0] > 0.08:
        cnd.append((y0, x0, dg[y0, x0]))
if len(cnd) >= 5:
    dm = float(np.median([x[2] for x in cnd]))
    beads = [(y0, x0) for (y0, x0, dd) in cnd if abs(dd - dm) < 0.45]
    info["bead_dist_to_green_mm"] = round(dm, 3); info["round_blobs"] = len(cnd)
yy, xx = np.mgrid[:ok.shape[0], :ok.shape[1]]
bead = np.zeros_like(ok)
for (y0, x0) in beads:
    y1, y2 = max(0, y0 - 30), y0 + 31; x1, x2 = max(0, x0 - 30), x0 + 31
    sub = (np.hypot(yy[y1:y2, x1:x2] - y0, xx[y1:y2, x1:x2] - x0) <= 0.42 * PPM) & (bump[y1:y2, x1:x2] > 0.35 * bump[y0, x0])
    bead[y1:y2, x1:x2] |= sub
bead &= ok & (Lim == r.YELLOW)
pick = np.zeros(n, bool); pick[np.unique(fid[bead])] = True
for _ in range(3):
    gr = np.zeros(n, bool); gr[fa[pick[fb]]] = True; gr[fb[pick[fa]]] = True
    pick |= gr & (L == r.YELLOW) & (c[:, 1] > 8)
pick &= ~P
DO = os.environ.get("BEADS", "1") == "1"
if DO: L[pick] = r.GOLD
info.update({"beads_n": len(beads), "beads_gold_mm2": round(float(A[pick].sum()), 2), "beads_applied": DO})
img = np.zeros(ok.shape + (3,), np.uint8); img[..., 0] = (np.clip(bump / 0.4, 0, 1) * 255).astype(np.uint8)
img[Lim == r.GREEN, 1] = 120; img[bead] = (255, 255, 0)
for (y0, x0) in beads: img[max(0, y0 - 2):y0 + 3, max(0, x0 - 2):x0 + 3] = (0, 0, 255)
Image.fromarray(img).save(r.CK / "c3_beads.png")
z["l"] = L.astype(np.uint8); np.savez(r.WB / "c3.npz", **z)
json.dump(info, open(r.WB / "c3.json", "w"), indent=1); print(json.dumps(info))
