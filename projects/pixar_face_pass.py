"""Pixar couples: printed-figurine faces (user, 2026-11-18: "Eyes like pixar style").
Run inside <job>/print_pixar after pixar_filament_color.py; rewrites labels.npy.

Target look (projects/style_reference/printed_eyes_example*.jpg): white eye, big SOLID BLACK iris + pupil,
small white shine dot, black lash line, solid black brows. Tripo's texture paints the iris brown; the colour
cut sent it to Apricot, so the eye printed as a skin disc in a black ring.

  eyes   = white components bordered >=30% by black, 2-30 mm2, in the top 45% of the figure; a candidate with
           another candidate >=5 mm higher within 7 mm sideways is a mouth (teeth), not an eye. Pieces of one
           eye closer than 4 mm are merged.
  iris   = inside each eye's radius: skin faces whose texture is dark (L < 52) -> black; texture highlights
           (L > 86, chroma < 14) inside the dark disc -> white shine.
  brows  = a band 0.6-2.6 eye radii above each eye: skin faces with dark texture -> black.
  forehead shine = white components above the eyes, not bordering black much, mostly bordered by skin -> skin.
  jewellery flecks = skin or white components < 3 mm2 bordered >=70% by gold -> gold.
  teeth specks = black components < 0.5 mm2 bordered >=70% by white -> white.
"""
import sys, json, numpy as np
from collections import deque
sys.path.insert(0, '../../../scripts'); import meshutil, colorspace
d = np.load('bust_r.npz'); v, f, vc = d['v'], d['f'], d['c'].astype(float)
import os
if not os.path.exists('labels_preface.npy'): np.save('labels_preface.npy', np.load('labels.npy'))
lab = np.load('labels_preface.npy').copy()        # always start from the plain colour cut
pal = json.load(open('color.json'))['palette']; ix = {h.upper(): i for i, h in enumerate(pal)}
W, K, R, S, G = ix['#F1ECE1'], ix['#0E0E10'], ix['#BB1E10'], ix['#DEA485'], ix['#FFCC33']
n = len(f); cen = v[f].mean(1); area = meshutil.face_areas(v, f); H = v[:, 2].max()
Lab = colorspace.srgb_to_lab(vc[f].mean(1)); L = Lab[:, 0]; C = np.hypot(Lab[:, 1], Lab[:, 2])
e = np.concatenate([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]]); key = np.sort(e, 1); fid = np.tile(np.arange(n), 3)
o = np.lexsort((key[:, 1], key[:, 0])); k2 = key[o]; same = (k2[1:] == k2[:-1]).all(1)
nb = [[] for _ in range(n)]
for p, q in zip(fid[o][:-1][same], fid[o][1:][same]): nb[p].append(q); nb[q].append(p)

def comps(mask):
    seen = np.zeros(n, bool)
    for st in np.nonzero(mask)[0]:
        if seen[st]: continue
        cur = lab[st]; comp = [st]; seen[st] = True; dq = deque([st]); bnd = []
        while dq:
            x = dq.popleft()
            for y in nb[x]:
                if lab[y] == cur and mask[y]:
                    if not seen[y]: seen[y] = True; comp.append(y); dq.append(y)
                elif lab[y] != cur: bnd.append(lab[y])
        yield np.array(comp), np.array(bnd, int)

head = cen[:, 2] > 0.55 * H
# ---- eyes
prim, sec = [], []
for comp, bnd in comps((lab == W) & head):
    ar = area[comp].sum()
    if not (1.5 <= ar <= 30 and len(bnd)): continue
    kb = (bnd == K).mean(); ctr = (cen[comp] * area[comp, None]).sum(0) / ar
    if kb >= 0.3: prim.append((comp, ctr))          # an eye white: bordered by lash line / iris outline
    elif kb >= 0.15: sec.append((comp, ctr))        # may be the other half of an eye white (iris splits it)
# teeth: another primary sits >=5 mm higher at the same x (a forehead shine patch is never primary: kb < 0.3)
eyes = [c for c in prim if not any(abs(c[1][0] - o_[1][0]) < 8 and o_[1][2] - c[1][2] >= 5 for o_ in prim)]
merged = []
for comp, ctr in eyes:
    for m in merged:
        if abs(m['ctr'][0] - ctr[0]) < 7 and abs(m['ctr'][2] - ctr[2]) < 4: m['faces'] = np.concatenate([m['faces'], comp]); m['ctr'] = cen[m['faces']].mean(0); break
    else: merged.append({'faces': comp, 'ctr': ctr})
for comp, ctr in sec:                                # attach weak halves only to an existing eye
    for m in merged:
        if abs(m['ctr'][0] - ctr[0]) < 7 and abs(m['ctr'][2] - ctr[2]) < 3: m['faces'] = np.concatenate([m['faces'], comp]); m['ctr'] = cen[m['faces']].mean(0); break
print('eyes found: %d (teeth/mouth dropped: %d)' % (len(merged), len(prim) - len(eyes)))
skinL = np.median(L[(lab == S) & head])
out = lab.copy()
for m in merged:
    c = m['ctr']; r = np.linalg.norm(cen[m['faces']] - c, axis=1).max()
    near = np.linalg.norm(cen - c, axis=1) < r
    iris = near & (out == S) & (L < 52)
    out[iris] = K
    shine = near & (L > 86) & (C < 14) & (np.linalg.norm(cen - c, axis=1) < 0.8 * r) & (out != W)
    out[shine] = W
    # brows: band above the eye
    rel = cen - c
    band = (rel[:, 2] > 0.6 * r) & (rel[:, 2] < 2.6 * r) & (np.hypot(rel[:, 0], rel[:, 1]) < 2.2 * r)
    brow = band & (out == S) & (L < skinL - 16)
    out[brow] = K
    # shine dot (printed-eye style): if the iris has no white highlight, add one upper-left of its centre
    # the iris disc only: dark-textured black inside 0.8 r of the eye centre (the lash line sits on the rim)
    core = near & (out == K) & (L < 52) & (np.linalg.norm(cen - c, axis=1) < 0.8 * r)
    added = 0
    if core.sum() > 20:
        ic = (cen[core] * area[core, None]).sum(0) / area[core].sum()
        ri = np.percentile(np.linalg.norm(cen[core] - ic, axis=1), 85)
        # an existing highlight = white faces inside the iris whose neighbours are mostly black (sclera neighbours are white)
        cw = np.nonzero(near & (out == W) & (np.linalg.norm(cen - ic, axis=1) < 0.9 * ri))[0]
        has = np.array([x for x in cw if np.mean([out[y] == K for y in nb[x]]) >= 0.34], int)
        if area[has].sum() < 0.01 * area[core].sum():
            sc = ic + np.array([-0.30 * ri, 0.0, 0.32 * ri])
            dot = core & (np.linalg.norm((cen - sc)[:, [0, 2]], axis=1) < 0.24 * ri)   # never outside the iris
            out[dot] = W; added = int(dot.sum())
    dbg = (int(core.sum()), float(area[has].sum()) if core.sum() > 20 else -1, float(area[core].sum()))
    print('  eye at x %6.1f z %6.1f r %.1f: iris->black %d, shine %d (+dot %d), brow->black %d faces  [core %d, white-in-iris %.2f mm2 of %.2f]' % (c[0], c[2], r, iris.sum(), shine.sum(), added, brow.sum(), *dbg))
lab = out
# ---- forehead shine
top_eye = max(m['ctr'][2] + 1.0 * np.linalg.norm(cen[m['faces']] - m['ctr'], axis=1).max() for m in merged) if merged else H
fixed = 0
for comp, bnd in comps((lab == W) & head):
    if not len(bnd) or cen[comp, 2].mean() < min(m['ctr'][2] for m in merged): continue
    ar = area[comp].sum()
    if ar < 60 and (bnd == K).mean() < 0.5 and (bnd == S).mean() >= 0.4 and (bnd == G).mean() < 0.3:
        near_eye = any(np.linalg.norm(cen[comp].mean(0) - m['ctr']) < 1.3 * np.linalg.norm(cen[m['faces']] - m['ctr'], axis=1).max() for m in merged)
        if not near_eye: lab[comp] = S; fixed += len(comp)
print('forehead shine -> skin: %d faces' % fixed)
# ---- jewellery flecks and teeth specks
jf = tf = 0
for k in (S, W):
    for comp, bnd in comps((lab == k) & head):
        if len(bnd) and area[comp].sum() < 3 and (bnd == G).mean() >= 0.7: lab[comp] = G; jf += len(comp)
for comp, bnd in comps((lab == K) & head):
    # teeth: dark gaps between teeth are white in the art (black slivers half-bordered by white, not near an eye)
    if len(bnd) and area[comp].sum() < 2 and (bnd == W).mean() >= 0.5 and \
       not any(np.linalg.norm(cen[comp].mean(0) - m['ctr']) < 1.5 * np.linalg.norm(cen[m['faces']] - m['ctr'], axis=1).max() for m in merged):
        lab[comp] = W; tf += len(comp)
# crease slivers: tiny black / gold bits sitting in skin (cheek and nose creases) -> skin. Red is left alone (bindi, tilak).
cs = 0
for k, lim in ((K, 1.0), (G, 3.0)):
    for comp, bnd in comps((lab == k) & head):
        if len(bnd) and area[comp].sum() < lim and (bnd == S).mean() >= 0.8: lab[comp] = S; cs += len(comp)
# teeth gaps: inside each detected teeth patch, black faces whose texture is grey (not the dark mouth) -> white
tg = 0
teeth = [c_ for c_ in prim if not any(c_ is e_ for e_ in eyes)]
for comp, ctr in teeth:
    lo, hi = cen[comp].min(0) - 0.3, cen[comp].max(0) + 0.3
    gap = np.all((cen >= lo) & (cen <= hi), 1) & (lab == K) & (L > 40)
    lab[gap] = W; tg += int(gap.sum())
print('teeth gaps -> white: %d faces' % tg)
print('jewellery flecks -> gold: %d faces; teeth specks -> white: %d faces; crease slivers -> skin: %d faces' % (jf, tf, cs))
np.save('labels.npy', lab.astype(np.int32))
print('changed faces:', int((lab != np.load('labels_preface.npy')).sum()))
