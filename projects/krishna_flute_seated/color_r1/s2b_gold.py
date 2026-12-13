"""krishna color_r1 s2b: object split by SHAPE (PROVEN C6 relief trace, T8 decide once by geometry) on top of s2:
 1. lap / feet / back-waist jewellery under the dhoti top (beads of the long necklaces, flute end, left-hand bangles,
    anklet, back waist bead string): yellow faces whose relief (height above a 1.5 mm-ball grey opening, front and
    back windows at 12 px/mm, tools/relief.py) > REL, components >= 1.5 mm2; grown 4 rings into hidden yellow faces
    (bead undersides) -> GOLD
 2. back panel -> GREEN (stole cloth; s2 default), label noise: skin components < 25 mm2 above z 100 (crown/hair/
    feather texture specks) and green specks < 0.5 mm2 -> longest-border neighbour
 3. feather eye (variant A): the gold ring on the feather -> its filled interior = BLACK centre; variant B (blue)
    is kept as a mask (work/feather_centre.npy) for the B render
out: work/labels_s2b.npy, work/feather_centre.npy, work/s2b.json"""
import sys, json
sys.path.insert(0, __file__.replace("\\", "/").rsplit("/", 1)[0]); sys.path.insert(0, __file__.replace("\\", "/").rsplit("/", 1)[0] + "/tools")
import numpy as np, job, meshops
import relief as RL
from scipy import ndimage as ndi
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
REL = 0.55; ZTOP = 47.0
z = job.load("base.npz"); V = z["v"].astype(float); F = z["f"].astype(np.int64); n = len(F)
L = np.load(job.W / "labels_s2_green.npy").astype(np.int64)
nrm, A = meshops.face_normals_areas(V, F); c = V[F].mean(1)
fa, fb, ev = meshops.face_adjacency(F, len(V))
EL = np.linalg.norm(V[ev[:, 0]] - V[ev[:, 1]], axis=1)
rep = {}


def comps(mask):
    s = mask[fa] & mask[fb]
    nc, cp = connected_components(coo_matrix((np.ones(s.sum()), (fa[s], fb[s])), shape=(n, n)), directed=False)
    return nc, cp


# 1. relief windows
frames = {"front": dict(origin=np.array([0.0, -60.0, 24.0]), right=np.array([1.0, 0, 0]), up=np.array([0, 0, 1.0]), normal=np.array([0, -1.0, 0])),
          "back": dict(origin=np.array([0.0, 60.0, 24.0]), right=np.array([-1.0, 0, 0]), up=np.array([0, 0, 1.0]), normal=np.array([0, 1.0, 0])),
          "left": dict(origin=np.array([60.0, 0.0, 24.0]), right=np.array([0, 1.0, 0]), up=np.array([0, 0, 1.0]), normal=np.array([1.0, 0, 0])),
          "right": dict(origin=np.array([-60.0, 0.0, 24.0]), right=np.array([0, -1.0, 0]), up=np.array([0, 0, 1.0]), normal=np.array([-1.0, 0, 0]))}
relf = np.zeros(n); seen = np.zeros(n, bool)
for nm, fr in frames.items():
    r = RL.relief(V, F, (0.0, 0.0), 26.0, 12, rad=1.5, ball=8.0, h=fr)
    fid = r["g"]["fid"]; ok = (fid >= 0) & np.isfinite(r["rel"])
    np.maximum.at(relf, fid[ok], r["rel"][ok]); seen[fid[ok]] = True
Y = L == job.YELLOW
cand = Y & (c[:, 2] < ZTOP) & (relf > REL)
nc, cp = comps(cand)
ca = np.bincount(cp, weights=A * cand, minlength=nc)
gold = cand & (ca[cp] >= 1.5)
# per component shape: beads/bangles/anklet are compact or chains of round bumps with relief > 0.8 somewhere;
# dhoti fold ridges are long thin crescents with low peak relief (r1 first try: 1,534 mm2 incl. fold streaks)
stats = []
for q in np.unique(cp[gold]):
    j = np.flatnonzero((cp == q) & gold); P = c[j]; w_ = A[j]
    mu = (P * w_[:, None]).sum(0) / w_.sum(); C = ((P - mu).T * w_) @ (P - mu) / w_.sum()
    ev_ = np.sort(np.linalg.eigvalsh(C))[::-1]
    stats.append((int(q), float(w_.sum()), float(np.percentile(relf[j], 90)), float(np.sqrt(ev_[0] / max(ev_[1], 1e-9))), mu))
rep["lap_components"] = [[round(s_[1], 1), round(s_[2], 2), round(s_[3], 1), np.round(s_[4], 1).tolist()] for s_ in sorted(stats, key=lambda t: -t[1])]
bad = [s_[0] for s_ in stats if s_[2] < 0.9 or s_[4][2] < 4.5 or abs(s_[4][0]) > 30 or (s_[3] >= 4 and s_[2] <= 1.3)]
gold &= ~np.isin(cp, bad)
for _ in range(4):                       # bead undersides: hidden yellow faces next to gold
    nb = np.zeros(n, bool); g_ = gold[fa] & ~gold[fb]; nb[fb[g_]] = True; g_ = gold[fb] & ~gold[fa]; nb[fa[g_]] = True
    gold |= nb & Y & ~seen & (c[:, 2] < ZTOP + 2)
# dhoti = the big yellow components under the dhoti top, minus the relief jewellery; every other yellow face
# (armlet / bangle parts under ZTOP, flute end) = gold, except the back panel (green, s2)
low = Y & (c[:, 2] < ZTOP) & ~gold
nc2, cp2 = comps(low); ca2 = np.bincount(cp2, weights=A * low, minlength=nc2)
dhoti = low & (ca2[cp2] > 300)
panel = np.load(job.W / "panel_mask.npy")
L[Y & ~dhoti & ~panel] = job.GOLD
L[gold] = job.GOLD
rep["dhoti_mm2"] = round(float(A[dhoti].sum()), 1)
# earrings: green texture on the jhumkas (head zone, small green parts not on the stole) -> gold (BRIEF: all jewellery gold)
gm = L == job.GREEN; nc3, cp3 = comps(gm); ca3 = np.bincount(cp3, weights=A * gm, minlength=nc3)
ear = gm & (ca3[cp3] < 60) & (c[:, 2] > 68) & (c[:, 2] < 100)
L[ear] = job.GOLD; rep["earring_green_to_gold_mm2"] = round(float(A[ear].sum()), 2)
# islands < 4 mm2 of gold/yellow whose border is >= 70 % green (panel hem rope dots) -> green, and vice versa small
# green islands inside gold -> gold
for lab_, into in ((job.GOLD, job.GREEN), (job.YELLOW, job.GREEN), (job.GREEN, job.GOLD)):
    m = L == lab_; nc4, cp4 = comps(m); ca4 = np.bincount(cp4, weights=A * m, minlength=nc4)
    d = L[fa] != L[fb]; a_, b_ = fa[d], fb[d]
    bl = np.zeros(nc4); bi = np.zeros(nc4)
    for x_, y_ in ((a_, b_), (b_, a_)):
        k = m[x_]
        np.add.at(bl, cp4[x_[k]], EL[d][k]); np.add.at(bi, cp4[x_[k]], EL[d][k] * (L[y_[k]] == into))
    isl = m & (ca4[cp4] < 4.0) & (bi[cp4] >= 0.7 * np.maximum(bl[cp4], 1e-9))
    L[isl] = into; rep[f"islands_{job.NAMES[lab_]}_to_{job.NAMES[into]}_mm2"] = round(float(A[isl].sum()), 2)
rep["lap_gold_mm2"] = round(float(A[gold].sum()), 1); rep["lap_gold_components"] = int(len(np.unique(cp[cand & (ca[cp] >= 1.5)])))
# 2. label noise
for lab_, zmin, amax in ((job.SKIN, 100.0, 25.0), (job.GREEN, 0.0, 0.5), (job.BLACK, 0.0, 0.3)):
    m = L == lab_; nc, cp = comps(m); ca = np.bincount(cp, weights=A * m, minlength=nc)
    zc = np.zeros(nc); np.maximum.at(zc, cp, c[:, 2] * m)
    sm = m & (ca[cp] < amax) & (zc[cp] > zmin)
    for _ in range(30):
        if not sm.any():
            break
        d = (L[fa] != L[fb]); a_, b_ = fa[d], fb[d]
        rows = np.r_[a_, b_]; nbl = np.r_[L[b_], L[a_]]; w = np.r_[EL[d], EL[d]]
        k = sm[rows] & ~sm[np.r_[b_, a_]]
        M = coo_matrix((w[k], (rows[k], nbl[k])), shape=(n, 8)).toarray()
        got = M.sum(1) > 0
        L[got & sm] = M.argmax(1)[got & sm]; sm &= ~got
    rep[f"noise_{job.NAMES[lab_]}_mm2"] = round(float(A[(L != lab_) & m].sum()), 2)
# 3. feather eye: gold ring on the feather (z > 108, front half) -> fill the hole in an x-z image
fe = (c[:, 2] > 106) & (L == job.GOLD) & (c[:, 0] > -2) & (c[:, 0] < 15) & (c[:, 1] < 2)
PPM = 10
x0, z0 = -2.0, 106.0
img = np.zeros((int(30 * PPM), int(17 * PPM)), bool)
ii = ((c[fe, 2] - z0) * PPM).astype(int); jj = ((c[fe, 0] - x0) * PPM).astype(int)
ok = (ii >= 0) & (ii < img.shape[0]) & (jj >= 0) & (jj < img.shape[1]); img[ii[ok], jj[ok]] = True
img = ndi.binary_closing(img, iterations=3)
hole = ndi.binary_fill_holes(img) & ~img
lb, nl = ndi.label(hole)
cen = np.zeros(n, bool)
if nl:
    sizes = ndi.sum(np.ones_like(lb), lb, np.arange(1, nl + 1)); big = lb == 1 + int(np.argmax(sizes))
    fz = (c[:, 2] > 106) & (c[:, 0] > x0) & (c[:, 0] < x0 + 17) & (c[:, 1] < 2) & (L == job.GREEN) & (nrm[:, 1] < 0.3)
    ii = ((c[:, 2] - z0) * PPM).astype(int); jj = ((c[:, 0] - x0) * PPM).astype(int)
    okk = fz & (ii >= 0) & (ii < img.shape[0]) & (jj >= 0) & (jj < img.shape[1])
    cen[okk] = big[ii[okk], jj[okk]]
np.save(job.W / "feather_centre.npy", cen)
rep["feather_centre_mm2"] = round(float(A[cen].sum()), 2)
rep["feather_centre_xyz"] = np.round(c[cen].mean(0), 2).tolist() if cen.any() else None
L[cen] = job.BLACK
np.save(job.W / "labels_s2b.npy", L.astype(np.int8))
rep["areas_mm2"] = {job.NAMES[k]: round(float(A[L == k].sum()), 1) for k in range(6)}
json.dump(rep, open(job.W / "s2b.json", "w"), indent=1)
print(json.dumps(rep, indent=1))
