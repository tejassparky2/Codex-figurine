"""sign.py : the Y3D wall sign as printable plates (owner 2026-12-25: "Dark").  Millimetres, seen from the FRONT: X right, Y up; Z = out of the wall, plate at Z 0.
Every colour starts at its own height, so a plate needs only 3 colour changes (one per height), not 2 on every layer:
  black 0-6.8 backer | dark brown 6.8-8 (side faces of the Y end here) | gold 8-11.8 (also the letters) | light beige 11.8-13.2 (the two top faces).
Y = 3 pieces: left arm, right arm, stem; cut in the gap between two gold bars.  The stem carries 4 flat tabs (3 mm) that go under the arms (slot 3.4 mm, 0.2 mm room
around): super glue.  Word = 3 pieces, joined the same way, cut between letters.  Hanging: a screw in the wall through a 20 mm printed tube, its head in a keyhole in the back.
Output: w/s/<piece>_<colour>.npz (each piece centred on its plate) + w/s/sign.json (outlines, holes) ."""
import re, json, sys, numpy as np, trimesh
from pathlib import Path
from shapely.geometry import Polygon, Point, box, LineString
from shapely.ops import unary_union, split
from shapely import affinity as A, set_precision
from svgpathtools import parse_path
D = Path('projects/studio_wall/w/s'); D.mkdir(parents=True, exist_ok=True)
SVG = open('C:/Users/tejas/website/yourideas3d/public/brand/header-logo-gold.svg', encoding='utf8').read()
MARK_H, WORD_W, RIM, BACK, BRO, GOL, LIT = 330., 500., 5., 6.8, 8., 11.8, 13.2          # mark height, word width, black rim round everything, backer thickness
WORD_BACK = False       # owner 2026-12-25: "For yours3d i don't want white background let the wall be it's background" -> loose gold letters straight on the wall (True = the first version on a black plate)
LT = 12.                # thickness of a loose letter
EDGE = 2.               # black edge round every loose letter, for a light wall (owner 2026-12-25: "No i don't want to paint"); 0 = all gold, for a dark wall
TAB, SLOT, GAP, TW, TL = 3.0, 3.4, .2, 28., 15.         # tab thickness, slot height, room round the tab, tab width, tab length
HEAD, NECK, LIP, CAV, RISE = 10.5, 5.2, 2.0, 5.4, 11.   # keyhole: hole for the screw head, slot for its neck, lip, top of the pocket, way up
# ---- the drawing -----------------------------------------------------------------------------------------------------------
P = [(c, Polygon([tuple(map(float, q.split(','))) for q in p.split()]).buffer(0)) for c, p in re.findall(r'<polygon fill="([^"]+)" points="([^"]+)"', SVG)]
k = MARK_H / 119.; T = lambda g: A.scale(A.translate(g, -64.9, -63.5), k, -k, origin=(0, 0))
gold = unary_union([T(p) for c, p in P if c == '#C9A96E']); light = unary_union([T(p) for c, p in P if c == '#E6CD98']).difference(gold); dark = unary_union([T(p) for c, p in P if c == '#7E6638']).difference(gold.union(light))
clean = lambda g, r=.35: g.buffer(-r, join_style=2).buffer(r, join_style=2)
gold, light, dark = clean(gold), clean(light), clean(dark); sil = unary_union([gold, light, dark]).buffer(3).buffer(-3); back = Polygon(sil.buffer(RIM, join_style=2, mitre_limit=1.6).exterior)
W = Polygon(); sub = []
for s in parse_path(re.search(r'<path[^>]* d="([^"]+)"', SVG).group(1)).continuous_subpaths():
    q = []
    for g in s: q += [g.point(t) for t in np.linspace(0, 1, 2 if type(g).__name__ == 'Line' else 13)[:-1]]
    sub.append(Polygon([(z.real, z.imag) for z in q]).buffer(0))
for p in sorted(sub, key=lambda p: -p.area): W = W.symmetric_difference(p)
b = W.bounds; kw = WORD_W / (b[2] - b[0]); word = A.scale(A.translate(W, -(b[0] + b[2]) / 2, -(b[1] + b[3]) / 2), kw, -kw, origin=(0, 0)); letters = sorted(word.geoms, key=lambda g: g.bounds[0])
wb = word.buffer(16).buffer(-11); wb = unary_union([Polygon(g.exterior) for g in (wb.geoms if hasattr(wb, 'geoms') else [wb])])
# ---- cuts --------------------------------------------------------------------------------------------------------------------
u = lambda x, y: T(Point(x, y)).coords[0]
yc = u(0, 46.56)[1]; c0, ap = u(64.14, 46.56), u(68.05, 40.47)      # up the edge of the right arm to the bottom of the V, then straight up through the opening
stem = back.intersection(box(-999, -999, 999, yc)); up = back.intersection(box(-999, yc, 999, 999)); Lz = Polygon([c0, ap, (ap[0], 999), (-999, 999), (-999, c0[1])])
PIECE = {'arm_left': up.intersection(Lz), 'arm_right': up.difference(Lz), 'stem': stem}
tabs = {n: [] for n in PIECE}
def seam_tabs(host, guest, line, n, width=TW):      # n tabs on the host, reaching TL under the guest, along the seam line
    for i in range(n):
        m = line.interpolate((i + .5) / n, normalized=True); a, b_ = line.coords[0], line.coords[-1]; ang = np.degrees(np.arctan2(b_[1] - a[1], b_[0] - a[0]))
        t = A.translate(A.rotate(box(-width / 2, -TL, width / 2, TL), ang, origin=(0, 0)), m.x, m.y); tabs[host].append((guest, t))
ls = stem.intersection(LineString([(-999, yc), (999, yc)])).bounds; xl, xr = ls[0] + RIM, ls[2] - RIM
seam_tabs('stem', 'arm_left', LineString([(xl, yc), (c0[0] - 3, yc)]), 2); seam_tabs('stem', 'arm_right', LineString([(c0[0] + 3, yc), (xr, yc)]), 2)
cuts = []
for i in (2, 4):                                    # after "You" .. : letters 0-2 | 3-4 | 5-6   (Yo u r s 3 D)
    cuts.append((letters[i].bounds[2] + letters[i + 1].bounds[0]) / 2)
B = [-999] + cuts + [999]
if not WORD_BACK: cuts = []
for i in range(3 if WORD_BACK else 0): PIECE[f'word{i + 1}'] = wb.intersection(box(B[i], -999, B[i + 1], 999)); tabs[f'word{i + 1}'] = []
for i, x in enumerate(cuts):
    s = wb.intersection(LineString([(x, -999), (x, 999)])).bounds; seam_tabs(f'word{i + 1}', f'word{i + 2}', LineString([(x, s[1] + 6), (x, s[3] - 6)]), 1, min(TW, s[3] - s[1] - 14))
# ---- keyholes: (x, y) = where the screw sits when the sign hangs -------------------------------------------------------------
SEAM = .15                                          # room between two glued pieces (black on black: not seen); without it the pieces do not close (saree couple 2026-12-18)
names = list(PIECE)
for i, n in enumerate(names):
    for q in names[:i]:
        if q.startswith('word') == n.startswith('word'): PIECE[n] = PIECE[n].difference(PIECE[q].buffer(SEAM, join_style=2))
HANG = {'arm_left': (-113, 104), 'arm_right': (87, 104), 'stem': (-13, -118), 'word1': (-140, -10), 'word3': (130, -10)}      # whole mm, pairs at one height: easy to drill
def keyhole(p):
    low = Point(p[0], p[1] - RISE); hi = Point(p); L = LineString([low, hi]); return low.buffer(HEAD / 2).union(L.buffer(NECK / 2)), L.buffer(HEAD / 2)
# ---- solids -------------------------------------------------------------------------------------------------------------------
def slab(g, z0, z1):
    gs = [q for q in (g.geoms if hasattr(g, 'geoms') else [g]) if isinstance(q, Polygon) and q.area > .3]; out = []
    for q in gs:
        q = set_precision(q.simplify(.02), .002); q = max(q.geoms, key=lambda x: x.area) if hasattr(q, 'geoms') else q; m = trimesh.creation.extrude_polygon(q, z1 - z0); m.apply_translation((0, 0, z0)); out.append(m)
    return out
def top(g, z0, z1, bev=.6):                         # last 0.6 mm steps back 0.2 per layer: a small bevel catches the light
    r = slab(g, z0, z1 - bev)
    for i in range(3): r += slab(g.buffer(-.2 * (i + 1), join_style=2), z1 - bev + .2 * i, z1 - bev + .2 * (i + 1))
    return r
info = {}; HANG = {n: h for n, h in HANG.items() if n in PIECE}
for n, g in PIECE.items():
    is_w = n.startswith('word'); own = unary_union([t for _, t in tabs[n]]) if tabs[n] else Polygon(); host = own.intersection(back if not is_w else wb).difference(g) if tabs[n] else Polygon()
    take = unary_union([t for h in tabs for gst, t in tabs[h] if gst == n]); cut = take.buffer(GAP, join_style=2) if not take.is_empty else Polygon()
    kh = keyhole(HANG[n]) if HANG.get(n) else (Polygon(), Polygon())
    lv = [0, LIP, TAB, SLOT, CAV, BACK]; M = {'black': [], 'brown': [], 'gold': [], 'light': []}
    for z0, z1 in zip(lv, lv[1:]):
        q = g
        if z1 <= TAB: q = q.union(host.buffer(.01))
        if z1 <= SLOT: q = q.difference(cut)
        q = q.difference(kh[0] if z1 <= LIP else kh[1] if z1 <= CAV else Polygon()); M['black'] += slab(q, z0, z1)
    if is_w: M['brown'] += slab(word.intersection(g), BACK, BRO); M['gold'] += top(word.intersection(g), BRO, GOL)
    else:
        G, Li, Da = (q.intersection(g) for q in (gold, light, dark)); al = unary_union([G, Li, Da]); M['brown'] += slab(al, BACK, BRO); M['gold'] += top(G, BRO, GOL) + slab(Li, BRO, GOL); M['light'] += top(Li, GOL, LIT)
    info[n] = dict(bounds=[round(x, 1) for x in unary_union([g, host]).bounds], screw=HANG.get(n) and [round(x, 1) for x in HANG[n]]); c = np.array([(unary_union([g, host]).bounds[0] + unary_union([g, host]).bounds[2]) / 2, (unary_union([g, host]).bounds[1] + unary_union([g, host]).bounds[3]) / 2, 0]); info[n]['centre'] = [round(x, 3) for x in c[:2]]
    for col, ms in M.items():
        if ms: m = trimesh.util.concatenate(ms); assert all(x.is_watertight for x in ms), (n, col); np.savez(D / f'{n}_{col}.npz', v=(m.vertices - c), f=m.faces)
    s = unary_union([g, host]).bounds; print(f"{n:10s} {s[2] - s[0]:.0f} x {s[3] - s[1]:.0f} mm", 'screw', info[n]['screw'], {q: len(ms) for q, ms in M.items() if ms})
if not WORD_BACK:
    for i, g in enumerate(letters):                 # one gold solid per letter, flat back, small bevel in front; x0 = its left edge from the middle of the word, y0 = its foot from the line the letters stand on
        g = clean(g, .2); bb = g.bounds; c = np.array([(bb[0] + bb[2]) / 2, (bb[1] + bb[3]) / 2, 0]); (D / f'letter{i}_black.npz').unlink(missing_ok=True)
        for col, ms in (('gold', top(g, BACK if EDGE else 0, LT)), ('black', slab(g.buffer(EDGE, join_style=2, mitre_limit=2), 0, BACK) if EDGE else [])):
            if ms: assert all(m.is_watertight for m in ms); m = trimesh.util.concatenate(ms); np.savez(D / f'letter{i}_{col}.npz', v=(m.vertices - c), f=m.faces)
        thin = g.difference(g.buffer(-.8).buffer(.85)); info[f'letter{i}'] = dict(bounds=[round(x, 2) for x in bb], centre=[round(x, 3) for x in c[:2]], screw=None, area=round(g.area)); print('letter', 'Yours3D'[i], 'left %.1f right %.1f foot %.1f top %.1f' % (bb[0], bb[2], bb[1], bb[3]), 'area', round(g.area), 'thinner than 1.6 mm:', round(thin.area, 1), 'mm2')
tube = Point(0, 0).buffer(8, 48).difference(Point(0, 0).buffer(2.4, 32)); foot = {c: trimesh.util.concatenate(slab(tube, *z)) for c, z in (('black', (0, BACK)), ('brown', (BACK, BRO)), ('gold', (BRO, 20)))}
for c, m in foot.items(): np.savez(D / f'tube_{c}.npz', v=m.vertices, f=m.faces)
led = {'Y': back.buffer(-14), 'word': wb.buffer(-14)}; print('LED strip on the back, 14 mm inside the edge:', {q: round(sum(x.exterior.length for x in (g.geoms if hasattr(g, 'geoms') else [g])) / 10) for q, g in led.items()}, 'cm')
json.dump(dict(letters=[[list(map(list, clean(g, .2).exterior.coords))] + [list(map(list, h.coords)) for h in clean(g, .2).interiors] for g in letters], pieces=info, back=[list(map(list, back.exterior.coords))], word=[list(map(list, wb.exterior.coords))], cuts=cuts, yc=yc), open(D / 'sign.json', 'w'))
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
fig, ax = plt.subplots(1, 2, figsize=(17, 8))
def fill(a, g, c, z=1, dy=0):
    for q in (g.geoms if hasattr(g, 'geoms') else [g]):
        if q.is_empty or q.geom_type != 'Polygon': continue
        a.fill(*np.array(q.exterior.coords).T + np.array([[0], [dy]]), color=c, zorder=z)
        for h in q.interiors: a.fill(*np.array(h.coords).T + np.array([[0], [dy]]), color='#1a1a1c', zorder=z)
cs = dict(arm_left='#33343a', arm_right='#4a3f55', stem='#2f4a45', word1='#33343a', word2='#4a3f55', word3='#2f4a45')
for a, wrd in ((ax[0], 0), (ax[1], 1)):
    for n, g in PIECE.items():
        if n.startswith('word') == bool(wrd): fill(a, g, cs[n])
        for _, t in tabs[n]:
            if n.startswith('word') == bool(wrd): a.plot(*t.exterior.xy, 'c', lw=1, zorder=5)
        if HANG.get(n) and n.startswith('word') == bool(wrd):
            for q in keyhole(HANG[n]): a.plot(*q.exterior.xy, 'r', lw=1, zorder=6)
    for g, c in ([(word, '#d8b04a')] if wrd else [(gold, '#d8b04a'), (light, '#e8dcc0'), (dark, '#5a3a28')]): fill(a, g, c, 2)
    a.set_aspect('equal'); a.grid(alpha=.2)
plt.tight_layout(); plt.savefig(D / 'plan.png', dpi=70)
