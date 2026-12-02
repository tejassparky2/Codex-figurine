"""Face pass for semi-realistic Tripo busts: brows, lash lines, pupils, eye whites and lips.

Why: the global routing + speckle clean-up turns thin brows into skin and eyes into black blobs
(user, 2026-11-17: "eyes and eyebrows not colored properly"). Here each face is judged against
its OWN skin lightness, at a much smaller island size, and lips follow a per-person rule
(user: "Don't paint groom lips red only bride lips").

Run inside print_<X>/ after filament_color.py:
    python ../face_features.py [--groom-left] [--diag face_diag.3mf]
Writes labels.npy in place, after saving labels_preface.npy.
"""
import sys, json, argparse
import numpy as np
from collections import deque
sys.path.insert(0, '../../../scripts')
import colorspace, mesh3mf

WHITE, BLACK, RED, GREEN, SKIN, GOLD = range(6)
ap = argparse.ArgumentParser()
ap.add_argument('--diag')
ap.add_argument('--dark', type=float, default=26, help='L below the face skin median to count as a stroke')
ap.add_argument('--brow', type=float, default=15, help='darkness below skin for brow strokes (upper face)')
ap.add_argument('--min-island', type=float, default=0.3, help='mm2; smaller painted islands are dropped')
a = ap.parse_args()

d = np.load('bust_r.npz'); v, f, c = d['v'], d['f'], d['c'].astype(float)
lab = np.load('labels.npy'); np.save('labels_preface.npy', lab)
cen = v[f].mean(1)
area = np.linalg.norm(np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]), axis=1) / 2
Lab = colorspace.srgb_to_lab(c[f].mean(1)); L = Lab[:, 0]; A = Lab[:, 1]; Bb = Lab[:, 2]
C = np.hypot(A, Bb); H = np.degrees(np.arctan2(Bb, A)) % 360

e = np.concatenate([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]]); key = np.sort(e, 1); fid = np.tile(np.arange(len(f)), 3)
o = np.lexsort((key[:, 1], key[:, 0])); k2 = key[o]; same = (k2[1:] == k2[:-1]).all(1)
nb = [[] for _ in range(len(f))]
for p, q in zip(fid[o][:-1][same], fid[o][1:][same]): nb[p].append(q); nb[q].append(p)

def comps(mask):
    seen = np.zeros(len(f), bool)
    for st in np.nonzero(mask)[0]:
        if seen[st]: continue
        comp = [st]; seen[st] = True; dq = deque([st])
        while dq:
            x = dq.popleft()
            for y in nb[x]:
                if mask[y] and not seen[y]: seen[y] = True; comp.append(y); dq.append(y)
        yield np.array(comp)

# the two faces = the largest FORWARD-FACING skin patch on each side of the couple.
# Plain "largest skin component" picked the groom's neck/ear: his beard splits the face skin.
# Front is -Y (the camera side in every view sheet).
zmax = v[:, 2].max()
fn = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]); fn /= np.linalg.norm(fn, axis=1)[:, None] + 1e-12
cand = (lab == SKIN) & (cen[:, 2] > 0.35 * zmax) & (fn[:, 1] < -0.35)
xs = cen[cand, 0]; split = np.median(xs)
for _ in range(20):                                   # 2-means on x
    lft, rgt = xs[xs < split].mean(), xs[xs >= split].mean(); split = (lft + rgt) / 2
heads = []
for side in (cen[:, 0] < split, cen[:, 0] >= split):
    best = max(comps(cand & side), key=lambda k: area[k].sum())
    heads.append(best)
heads.sort(key=lambda k: -cen[k, 2].max())          # groom (turban, taller) first
names = ['groom', 'bride']
# red the face pass may touch: small islands only (lips, make-up, tilak, bindi) -- never the turban/saree
red_small = np.zeros(len(f), bool)
for comp in comps(lab == RED):
    if area[comp].sum() < 80: red_small[comp] = True
out = lab.copy()
for who, hk in zip(names, heads):
    lo, hi = cen[hk].min(0) - 1.0, cen[hk].max(0) + 1.0
    lo[2] -= 6.0     # mouth/chin sit at or below the skin component's lower edge (beard)
    print('  %s box lo %s hi %s' % (who, np.round(lo,1), np.round(hi,1)))
    box = np.all((cen >= lo) & (cen <= hi), axis=1)
    # facial area only: inside the skin component's box, faces currently skin/black/red/white (not gold jewellery, not big hair)
    R = box & (np.isin(lab, [SKIN, BLACK]) | red_small)  # never touch white (garland, collar), gold, or big red (turban)
    Rw = box & np.isin(lab, [SKIN, WHITE])              # whites may only be added on skin-ish faces
    Ls = np.median(L[hk]); zc = cen[hk, 2]
    ztop, zbot = zc.max(), zc.min(); hgt = ztop - zbot
    # stroke = clearly darker than this face's skin, near-neutral (not red lips, not brown shading)
    # brows are thin and only mid-dark in the texture: a gentler threshold in the upper half of the face
    upper = cen[:, 2] > zbot + 0.5 * hgt
    dark = R & (C < 30) & ((L < Ls - a.dark) | (upper & (L < Ls - a.brow)))
    # eye white / teeth = lighter than skin and neutral
    light = (R | Rw) & (lab != WHITE) & (L > Ls + 6) & (C < 18) & (A < 10)
    xc = np.median(cen[hk, 0]); wid = np.ptp(cen[hk, 0])
    # lips = saturated red below the eyes (lower 45% of the face box)
    lips = R & (H < 42) & (C > 32) & (A > 22) & (cen[:, 2] < zbot + 0.45 * hgt)
    # tilak / bindi = red in the upper forehead; keep them red
    # only on the midline: pink eye make-up sits at the same height but off-centre
    mark = R & (H < 42) & (C > 32) & (A > 22) & (cen[:, 2] >= zbot + 0.55 * hgt) & (np.abs(cen[:, 0] - xc) < 0.10 * wid)
    out[R & (out != BLACK) & ~dark & ~light & ~mark] = SKIN   # reset the facial area to skin first
    out[dark] = BLACK
    out[light] = WHITE
    out[mark] = RED
    out[lips] = RED if who == 'bride' else SKIN
    print('%s: skin L %.1f, face height %.1f mm, strokes %.1f mm2, whites %.1f mm2, lips %.1f mm2 -> %s'
          % (who, Ls, hgt, area[dark].sum(), area[light].sum(), area[lips].sum(), 'red' if who == 'bride' else 'skin'))
    # drop specks inside the face (nostril dots, texture noise) but keep strokes
    Rm = box & np.isin(lab, [SKIN, BLACK, RED, WHITE]) & np.isin(out, [BLACK, WHITE, RED])
    Rm = box
    for k in (BLACK, WHITE, RED):
        for comp in comps(Rm & (out == k)):
            if area[comp].sum() < a.min_island:
                nbl = [out[y] for x in comp for y in nb[x] if out[y] != k]
                out[comp] = np.bincount(nbl, minlength=6).argmax() if nbl else SKIN

np.save('labels.npy', out.astype(np.int32))
pal = json.load(open('color.json'))['palette']
if a.diag:
    mesh3mf.write_colorgroup_3mf(a.diag, v, f, out, pal)
print('changed faces:', int((out != lab).sum()))
