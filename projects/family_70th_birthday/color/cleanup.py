"""Family 70th: colour-leak clean-up on the printable labels (owner 2026-12-01: "so many color leaks, fix them all").
in: labels.npy, person.npy  ->  out: labels_clean.npy (+ a report)

1. Each person keeps only their own colours: a face of a colour that person does not wear joins the neighbouring
   colour it shares the longest border with (red specks in the girl's hair, red near the boy's ear...).
2. Ragged borders: the one-hot colour field is smoothed on the surface, one person at a time (no voting across a
   contact), 14 one-ring passes on clothes (~0.6 mm) and 5 on heads (~0.35 mm); every face takes the strongest
   colour.  Protected (kept exactly): eye windows (redrawn by eyes_pixar.py), glasses (grandparents' black and the
   boy's light blue on the head), grandpa's buttons, belt and buckle.
3. Rules from the art: the girl's shoes are pink (skin below z 9 -> pink); grandma's gold stays on the kurta
   (gold below the hem band's lower edge -> white trousers).
4. Specks: islands under 3 mm2 (outside the protected set) join the neighbour colour with the longest border.
"""
import sys
from pathlib import Path

import numpy as np
from scipy.sparse import coo_matrix, diags
from scipy.sparse.csgraph import connected_components

H = Path(__file__).resolve().parent
sys.path.insert(0, str(H.parents[2] / "scripts"))
import meshops  # noqa: E402

N = ["skin", "black", "white", "lblue", "silver", "brown", "red", "gold", "tan", "pink"]
SKIN, BLACK, WHITE, LBLUE, SILVER, BROWN, RED, GOLD, TAN, PINK = range(10)
OWN = {0: [SKIN, BLACK, WHITE, LBLUE, SILVER], 1: [SKIN, BLACK, WHITE, SILVER, RED, GOLD], 2: [SKIN, BLACK, WHITE, TAN],
       3: [SKIN, BLACK, WHITE, BROWN, PINK], 4: [SKIN, BLACK, WHITE, BROWN, RED], 5: [SKIN, BLACK, WHITE, LBLUE, TAN]}
NECK = {0: 100.0, 1: 92.0, 2: 104.0, 3: 52.0, 4: 92.0, 5: 64.0}      # above: head (light smoothing)

z = np.load(H / "printable.npz"); V, F = z["v"], z["f"].astype(np.int64)
lab = np.load(H / ("labels_art.npy" if (H / "labels_art.npy").exists() else "labels.npy")).astype(int)   # art_front.py output
person = np.load(H / "person.npy").astype(int)
c = V[F].mean(1); x, y, zz = c.T
_, area = meshops.face_normals_areas(V, F)
fa, fb, ev = meshops.face_adjacency(F, len(V)); EL = np.linalg.norm(V[ev[:, 0]] - V[ev[:, 1]], axis=1)
sp = person[fa] == person[fb]
n = len(F); K = 10
head = zz > np.array([NECK[p] for p in range(6)])[person]
args = (H / "views" / "eye_args.txt").read_text().split()
wins = [tuple(map(float, args[i + 1:i + 5])) for i, a in enumerate(args) if a == "--win"]
prot = np.zeros(n, bool)
for x0, x1, z0, z1 in wins:
    prot |= (x >= x0) & (x <= x1) & (zz >= z0) & (zz <= z1)
prot |= head & np.isin(person, [0, 1]) & (lab == BLACK)               # grandparents' glasses
prot |= head & (person == 5) & (lab == LBLUE)                          # boy's glasses
prot |= (person == 0) & ~head & (zz > 50) & np.isin(lab, [BLACK, SILVER])   # grandpa's buttons, belt, buckle
prot |= (person == 1) & (zz > 65) & (lab == GOLD)                      # grandma's collar placket
# brows: thin dark arcs just above each eye; smoothing and crease snap would eat them (girl, mom)
sys.path.insert(0, str(H))
import eyes_pixar as EP  # noqa: E402
for _nm, (ex, ez), (hx, hz), _ in EP.EYES:
    prot |= (np.abs(x - ex) < hx + 0.3) & (zz > ez + hz - 0.5) & (zz < ez + hz + 4.5) & (y < -3) & np.isin(lab, [BLACK, BROWN])


def border_vote(L, mask, allowed=None):
    """faces in mask take the neighbour colour (same person) with the longest shared border."""
    d = sp & (L[fa] != L[fb])
    rows = np.r_[fa[d], fb[d]]; nb = np.r_[L[fb[d]], L[fa[d]]]; ln = np.r_[EL[d], EL[d]]
    k = mask[rows]
    if allowed is not None:
        k &= allowed[rows, nb]
    M = coo_matrix((ln[k], (rows[k], nb[k])), shape=(n, K)).toarray()
    ok = mask & (M.sum(1) > 0)
    out = L.copy(); out[ok] = M[ok].argmax(1)
    return out, int(ok.sum())


allowed = np.zeros((n, K), bool)
for p, cols in OWN.items():
    allowed[np.ix_(person == p, cols)] = True
# 1. own colours only
for it in range(30):
    bad = ~allowed[np.arange(n), lab]
    if not bad.any():
        break
    lab, moved = border_vote(lab, bad, allowed)
    if it == 0:
        print(f"1. colours a person does not wear: {bad.sum()} faces ({area[bad].sum():.1f} mm2)")
    if not moved:
        break
# 2. smooth the borders, one person at a time
W = coo_matrix((np.ones(2 * sp.sum()), (np.r_[fa[sp], fb[sp]], np.r_[fb[sp], fa[sp]])), shape=(n, n)).tocsr()
W = W + diags(np.ones(n)); W = diags(1.0 / np.asarray(W.sum(1)).ravel()) @ W
X0 = np.zeros((n, K)); X0[np.arange(n), lab] = 1.0
X = X0.copy(); Xh = None
for it in range(24):
    X = W @ X
    X[prot] = X0[prot]
    if it == 4:
        Xh = X.copy()
Xs = np.where(head[:, None], Xh, X)
Xs[~allowed] = -1
new = Xs.argmax(1)
new[prot] = lab[prot]
print(f"2. border smoothing: {(new != lab).sum()} faces changed ({area[new != lab].sum():.1f} mm2)")
lab = new
# 3. rules from the art
# mom's top: clean horizontal stripes where her red/white top is (above the trousers), widths from her own labels
mt = (person == 4) & np.isin(lab, [RED, WHITE]) & (zz > 58.5) & (zz < 92)
zb = np.arange(58.5, 92.0, 0.1)
idx = np.clip(((zz[mt] - 58.5) / 0.1).astype(int), 0, len(zb) - 1)
red_a = np.bincount(idx, weights=area[mt] * (lab[mt] == RED), minlength=len(zb))
all_a = np.bincount(idx, weights=area[mt], minlength=len(zb))
from scipy.ndimage import gaussian_filter1d
fr = gaussian_filter1d(red_a, 2.5) / np.maximum(gaussian_filter1d(all_a, 2.5), 1e-9)
band = fr > 0.5
runs, st = [], 0
for i in range(1, len(band) + 1):                      # merge bands thinner than 0.8 mm into their neighbours
    if i == len(band) or band[i] != band[st]:
        runs.append([st, i, band[st]]); st = i
changed = True
while changed:
    changed = False
    for j, (a0, a1, v) in enumerate(runs):
        if (a1 - a0) * 0.1 < 0.8 and len(runs) > 1:
            runs[j][2] = runs[j - 1][2] if j > 0 else runs[j + 1][2]; changed = True
    merged = [runs[0]]
    for r in runs[1:]:
        if r[2] == merged[-1][2]:
            merged[-1][1] = r[1]
        else:
            merged.append(r)
    runs = merged
for a0, a1, v in runs:
    band[a0:a1] = v
newc = np.where(band[idx], RED, WHITE)
print(f"3. mom's top: {len(runs)} straight bands, {(newc != lab[mt]).sum()} faces changed")
lab[np.flatnonzero(mt)] = newc
m = (person == 3) & (zz < 9) & (lab == SKIN)
print(f"3. girl's shoes: {m.sum()} skin faces ({area[m].sum():.1f} mm2) -> pink"); lab[m] = PINK
g = (person == 1) & (lab == GOLD) & (zz < 30)
d = sp & (((lab[fa] == GOLD) & (lab[fb] == RED)) | ((lab[fa] == RED) & (lab[fb] == GOLD))) & (person[fa] == 1)
top = np.median(np.r_[zz[fa[d]], zz[fb[d]]][np.r_[zz[fa[d]], zz[fb[d]]] < 30])
dw = sp & (((lab[fa] == GOLD) & (lab[fb] == WHITE)) | ((lab[fa] == WHITE) & (lab[fb] == GOLD))) & (person[fa] == 1)
zw = np.r_[zz[fa[dw]], zz[fb[dw]]]; zw = zw[zw < 30]
low = np.percentile(zw, 60) if len(zw) else 0
# straight top edge for the hem band
kurta = (person == 1) & np.isin(lab, [RED, GOLD]) & (zz > top - 3) & (zz < top + 3)
lab[kurta] = np.where(zz[kurta] < top, GOLD, RED)
# gold on the trousers just under the kurta: the rim's underside faces point down (they stay gold); sideways-facing
# gold lower than the rim is trouser cloth that the texture bled onto
nrm_, _ = meshops.face_normals_areas(V, F)
gm = person == 1
rim = gm & (lab == GOLD) & (zz < top) & (nrm_[:, 2] < -0.7)
z_rim = np.percentile(zz[rim], 25)
m = gm & (lab == GOLD) & (nrm_[:, 2] > -0.5) & (zz < z_rim - 0.2)
print(f"   grandma's hem: straight top at z {top:.2f}; rim at z {z_rim:.2f}; gold on the trousers below -> white: {m.sum()} faces "
      f"({area[m].sum():.1f} mm2)"); lab[m] = WHITE
# leaks found in the zoomed audit (2026-12-01)
same0 = sp & (lab[fa] == lab[fb])
n0, cc0 = connected_components(coo_matrix((np.ones(same0.sum()), (fa[same0], fb[same0])), shape=(n, n)), directed=False)
ca0 = np.bincount(cc0, weights=area, minlength=n0)
cx0 = np.bincount(cc0, weights=x * area, minlength=n0) / np.maximum(ca0, 1e-9)
cz0 = np.bincount(cc0, weights=zz * area, minlength=n0) / np.maximum(ca0, 1e-9)
k = (person == 2) & (lab == SKIN) & (cx0[cc0] > -30) & (cx0[cc0] < -10) & (cz0[cc0] > 82) & (cz0[cc0] < 98) & (ca0[cc0] < 100)
print(f"   dad's sleeve over grandma: skin strips -> white: {area[k].sum():.1f} mm2"); lab[k] = WHITE
okc = np.zeros((n, K), bool); okc[:, [SKIN, LBLUE]] = True
k = (person == 0) & (lab == BLACK) & (((zz > 79) & (zz < 96) & (y > -9)) | ((zz > 91.5) & (zz < 100)))
lab, _ = border_vote(lab, k, okc); print(f"   grandpa's collar opening: black -> skin/blue: {area[k].sum():.1f} mm2")
eyewin = np.zeros(n, bool)
for x0, x1, z0, z1 in wins:
    eyewin |= (x >= x0) & (x <= x1) & (zz >= z0) & (zz <= z1)
okc = np.zeros((n, K), bool); okc[:, [SKIN, SILVER]] = True
k = (person == 1) & (lab == WHITE) & (zz > 30) & ~eyewin
for _ in range(4):
    lab, _ = border_vote(lab, k & (lab == WHITE), okc)
print(f"   grandma: white outside eyes and trousers -> skin/silver: {area[k].sum():.1f} mm2")
k = np.isin(person, [3, 5]) & head & (lab == WHITE) & ~eyewin & (zz > np.where(person == 5, 70.0, 56.0))
print(f"   boy/girl: white on the face outside the eyes -> skin: {area[k].sum():.1f} mm2"); lab[k] = SKIN
# 4. specks
for it in range(6):
    same = sp & (lab[fa] == lab[fb])
    nc, cc = connected_components(coo_matrix((np.ones(same.sum()), (fa[same], fb[same])), shape=(n, n)), directed=False)
    ca = np.bincount(cc, weights=area, minlength=nc)
    pc = np.bincount(cc, weights=prot.astype(float), minlength=nc) > 0
    small = (ca < 5.0) & ~pc
    mask = small[cc]
    if not mask.any():
        break
    lab2, moved = border_vote(lab, mask, allowed)
    if it == 0:
        print(f"4. specks under 3 mm2: {int(small.sum())} islands, {area[mask].sum():.1f} mm2")
    if (lab2 == lab).all():
        break
    lab = lab2
np.save(H / "labels_clean.npy", lab.astype(np.uint8))
np.save(H / "views" / "clean_protect.npy", prot)
# exact straight lines for the next steps (snap_and_cut): mom's stripe edges and grandma's hem top
import json
edges = [58.5 + a0 * 0.1 for a0, a1, v in runs[1:]]
(H / "views" / "straight_cuts.json").write_text(json.dumps({"mom_stripes": edges, "mom_stripe_runs": [[58.5 + a0 * 0.1, 58.5 + a1 * 0.1, bool(v)] for a0, a1, v in runs], "grandma_hem_top": float(top)}))
print("wrote labels_clean.npy")
