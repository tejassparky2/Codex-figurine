"""Round 2 paint fixes on the whole bust BEFORE the split (owner 2026-12-15: "fix color leaks and uncolored edges").
Only the named faults are touched (owner rule: change only what was asked):
  1 her blouse back (clay: one fabric surface from the hair down to the hem crease at z ~30.3): brown leak -> orange
    above the hem, skin below it (bare back band), purple on the flat bottom; the skin band under her hair -> orange
  2 small brown leaks on her (crevices, ear, shoulder) -> label of the nearest non-brown face of hers
  3 gold on her palm and hand edge (pressed on his chest; texture glint) -> skin
  4 bangles: skin segments inside the bangle clay parts (r1 bump_gate parts 14, 15, 16, 27) -> nearest non-skin of the part
  5 his nose side at the left lens: black that is not on the frame relief (r1 g1 frame mask), not protected -> skin
usage: s2_fix.py BUST.npz PERSON.npy OUT.npz"""
import sys; sys.path.insert(0, "scripts")
import numpy as np, meshops
from scipy.spatial import cKDTree
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
R1 = "projects/couple_bust_glasses_saree/color_r1/work/"; W2 = "projects/couple_bust_glasses_saree/color_r2/work/"
z = dict(np.load(sys.argv[1])); V = z["v"]; F = z["f"].astype(np.int64); L = z["l"].astype(np.int16).copy(); L0 = L.copy()
P = np.load(sys.argv[2]); prot = z["protect"]
c = V[F].mean(1); nrm, area = meshops.face_normals_areas(V, F); a = np.load(W2 + "adj.npz"); fa, fb = a["fa"], a["fb"]
SKIN, BLACK, WHITE, BROWN, PURPLE, ORANGE, GOLD, RED = range(8); HEM = 30.3; B = P == 1
def comps(m):
    s = m[fa] & m[fb]; n, cp = connected_components(coo_matrix((np.ones(s.sum()), (fa[s], fb[s])), shape=(len(F), len(F))), directed=False)
    return cp, np.bincount(cp[m], area[m], n)
def nearest_fill(bad, ok):
    idx = np.flatnonzero(ok); _, j = cKDTree(c[idx]).query(c[bad]); return L[idx[j]]
rep = {}
# 1 + 2: brown on her
cp, ca = comps(B & (L == BROWN)); big = B & (L == BROWN) & (cp == np.argmax(ca))
bottom = big & (nrm[:, 2] < -0.7) & (c[:, 2] < 1.0)
L[big & ~bottom & (c[:, 2] >= HEM)] = ORANGE; L[big & ~bottom & (c[:, 2] < HEM)] = SKIN; L[bottom] = PURPLE
rep["back_brown_mm2"] = round(float(area[big].sum()), 1); rep["bottom_to_purple_mm2"] = round(float(area[bottom].sum()), 1)
cp, ca = comps(B & (L == SKIN) & (c[:, 2] > 30) & (c[:, 2] < 75) & (c[:, 1] > 0))
k = np.argmax(ca); band = B & (L == SKIN) & (cp == k) & (c[:, 2] > 30) & (c[:, 2] < 75) & (c[:, 1] > 0)
if 150 < ca[k] < 400 and c[band, 0].mean() > 30:
    # grow the band over the rest of that skin strip under her hair (it ran on past y = 0 to the saree edge), above the hem
    zone = B & (L == SKIN) & (c[:, 2] > HEM + 0.3) & (c[:, 2] < 67) & (c[:, 0] > 20)
    cp2, _ = comps(zone | band); band = (zone | band) & np.isin(cp2, np.unique(cp2[band]))
    L[band] = ORANGE; rep["back_skin_band_to_orange_mm2"] = round(float(area[band].sum()), 1)
small = B & (L == BROWN); rep["small_brown_mm2"] = round(float(area[small].sum()), 1)
if small.any(): L[small] = nearest_fill(small, B & (L != BROWN) & ~small)
# 3 gold on her palm / hand edge
cp, ca = comps(B & (L == GOLD)); hand = np.zeros(len(F), bool)
for k in np.unique(cp[B & (L == GOLD)]):
    q = B & (L == GOLD) & (cp == k); m = c[q].mean(0)
    if m[2] > 35 and m[2] < 60 and m[0] < 3 and m[1] > -10: hand |= q
L[hand] = SKIN; rep["palm_gold_to_skin_mm2"] = round(float(area[hand].sum()), 1)
# 4 bangles
part = np.load(R1 + "clay_parts.npz")["part"]; bang = 0.0
for pid in (14, 15, 16, 27):
    q = part == pid; bad = q & (L == SKIN)
    if bad.any(): L[bad] = nearest_fill(bad, q & (L != SKIN)); bang += area[bad].sum()
rep["bangle_skin_fixed_mm2"] = round(float(bang), 1)
# 5 nose side black at his left lens
fr = np.load(R1 + "g1.npz")["frame"]
box = (c[:, 0] > -21) & (c[:, 0] < -14) & (c[:, 1] < -8) & (c[:, 2] > 94) & (c[:, 2] < 99.5)
# REJECTED 2026-12-15 r2: the frame's nose-side rim has no relief, so the g1 frame mask misses it and this turned 16.3 mm2
# of real rim skin (q_f2_nose.jpg).  The nose patch stays OPEN (needs a traced rim line).
nose = np.zeros(len(F), bool); rep["nose_black_to_skin_mm2"] = 0.0
z["l"] = L; z["person"] = P.astype(np.int8); np.savez(sys.argv[3], **z)
ch = L != L0; rep["changed_mm2"] = round(float(area[ch].sum()), 1)
rep["changed_outside_bride_and_nose_mm2"] = round(float(area[ch & (P == 0) & ~box].sum()), 3)
sl = B & (L == ORANGE) & (c[:, 2] > 18) & (c[:, 2] < 29); print("sleeve-hem orange bbox", c[sl].min(0).round(1), c[sl].max(0).round(1))
print(rep)
