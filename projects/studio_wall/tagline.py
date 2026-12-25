"""tagline.py : "Printing Layer By Layer" under Yours3D (owner 2026-12-26 "Also make tagline for wall yours3d one").  Lora italic 700 (the hand of the logo letters), exactly as wide as Yours3D (500 mm).
Four words, each ONE piece: 1.6 mm black foot under every letter + two black rails and dot links behind (not seen on the black film), 5.4 mm gold on it = one colour change by height, no 20 loose letters to line up.
Output: w/s/tag{i}_{black,gold}.npz (centred), sign.json 'tagline' (positions in the frame of the word Yours3D), Y3D-Sign-5-tagline-A1.3mf, new paper guide with both lines.   PYTHONPATH = shapely, svgpathtools, uharfbuzz"""
import json, subprocess, sys, numpy as np, trimesh
from pathlib import Path
sys.path.insert(0, 'projects/packaging'); import tag
from shapely.geometry import Polygon, box, LineString; from shapely.ops import unary_union; from shapely import affinity as A, set_precision
D = Path('projects/studio_wall/w/s'); J = json.load(open(D / 'sign.json')); T = 'Printing Layer By Layer'; WID, FOOT, H, GAPV = 500., 1.6, 7., 28.
def geoms(g): return [q for q in getattr(g, 'geoms', [g]) if q.geom_type == 'Polygon' and q.area > .05]
def slab(g, z0, z1):
    out = []
    for q in geoms(g):
        q = set_precision(q.simplify(.015), .005)
        for r in geoms(q): m = trimesh.creation.extrude_polygon(r, z1 - z0); m.apply_translation((0, 0, z0)); assert m.is_watertight; out.append(m)
    return out
g = tag.text(T, 'Lora-Italic_wght.ttf', 700, 40.); b = g.bounds; k = WID / (b[2] - b[0]); g = A.scale(A.translate(g, -(b[0] + b[2]) / 2, 0), k, k, origin=(0, 0))
low = min(p[1] for q in J['letters'] for p in q[0]); base = low - GAPV - g.bounds[3]; g = A.translate(g, 0, base)        # base line of the tagline in the frame of the word
xh = tag.text('x', 'Lora-Italic_wght.ttf', 700, 40. * k).bounds[3]; L = sorted(geoms(g), key=lambda q: q.bounds[0]); W = [[L[0]]]
for q in L[1:]:
    right = max(r.bounds[2] for r in W[-1])
    if q.bounds[0] - right > 5.5: W.append([q])
    else: W[-1].append(q)
print('scale em %.1f mm, x height %.1f, words %s' % (40 * k, xh, [len(w) for w in W])); assert len(W) == 4
info = []
for i, w in enumerate(W):
    G = unary_union(w); rail = []
    for y0, y1 in ((1.2, 5.4), (xh - 6., xh - 1.8)):          # two rails: at the feet and under the x height; each ends inside its first and last letter
        band = box(-999, base + y0, 999, base + y1); q = G.intersection(band).bounds; rail.append(box(q[0] + 1.2, base + y0, q[2] - 1.2, base + y1))
    for q in w:                                                # i dots: a link down along the slant into the stem
        if q.bounds[1] > base + xh:
            c = q.centroid; s = min((r for r in w if r is not q and r.bounds[1] < base + 5), key=lambda r: LineString([(c.x, c.y), (c.x - .2 * 12, c.y - 12)]).distance(r)); link = LineString([(c.x, c.y), (c.x - .2 * (c.y - base - xh + 5), base + xh - 5)]).buffer(1.6); rail.append(link)
    foot = unary_union([G] + rail); foot = foot.buffer(.2, join_style=2).buffer(-.2, join_style=2); foot = unary_union([Polygon(q.exterior, [h for h in q.interiors if Polygon(h).area > 1]) for q in geoms(foot)]); n = len(geoms(foot)); assert n == 1, (i, n)
    thin = G.difference(G.buffer(-.5).buffer(.52)).area; bb = foot.bounds; c = np.array([(bb[0] + bb[2]) / 2, (bb[1] + bb[3]) / 2, 0])
    gold = slab(G, FOOT, H - .6)
    for j in range(3): gold += slab(G.buffer(-.2 * (j + 1), join_style=2), H - .6 + .2 * j, H - .6 + .2 * (j + 1))
    for n_, ms in (('black', slab(foot, 0, FOOT)), ('gold', gold)): m = trimesh.util.concatenate(ms); np.savez(D / f'tag{i}_{n_}.npz', v=m.vertices - c, f=m.faces)
    info.append(dict(centre=c[:2].round(3).tolist(), bounds=[round(v, 2) for v in bb], outline=[[np.array(q.exterior.coords).round(2).tolist()] + [np.array(h.coords).round(2).tolist() for h in q.interiors] for q in geoms(G)]))
    print(f"{T.split()[i]:9s} {bb[2] - bb[0]:.0f} x {bb[3] - bb[1]:.0f} mm, left edge {bb[0] + 250:.1f} mm from the start, gold {G.area:.0f} mm2, thinner than 1 mm {thin:.1f}, rail only {foot.area - G.area:.0f} mm2")
J['tagline'] = dict(base=round(base, 2), words=info); json.dump(J, open(D / 'sign.json', 'w'))
# ---- plate: Printing / Layer Layer / By; never turned (silk shines along its lines) -------------------------------------------
sz = [(w['bounds'][2] - w['bounds'][0], w['bounds'][3] - w['bounds'][1]) for w in info]; rows = [[0], [1, 3], [2]]; hs = [max(sz[i][1] for i in r) for r in rows]; y = (sum(hs) + 24) / 2; a = []; n = 0
for r, h in zip(rows, hs):
    x = -(sum(sz[i][0] for i in r) + 8 * (len(r) - 1)) / 2; y -= h
    for i in r:
        n += 1
        for col, e in (('black', 1), ('gold', 3)): z = np.load(D / f'tag{i}_{col}.npz'); v = z['v'] + np.array([x + sz[i][0] / 2, y + h / 2, 0]); assert abs(v[:, :2]).max() < 122, abs(v[:, :2]).max(); o = D / f'pl5_{n}tag{i}_{col}.npz'; np.savez(o, v=v, f=z['f']); a.append(f'{o}:{e}:{n}')
        x += sz[i][0] + 8
    y -= 12
if __name__ == '__main__':
    r = subprocess.run([sys.executable, 'scripts/a1_volumes_project.py', 'projects/coder_six_arms_order55/models/print_ready/Coder-Console-Screen-Bag-A1-v6.3mf', 'projects/studio_wall/Y3D-Sign-5-tagline-A1.3mf', str(D / 'work5'), *a, 'colour1=#0E0E10', 'colour2=#4C2C21', 'colour3=#EFC304', 'colour4=#D7CAAB', 'layer_height=0.2', 'wall_loops=3',
        'sparse_infill_density=12%', 'top_shell_layers=5', 'bottom_shell_layers=4', 'enable_support=0', 'enable_prime_tower=0', 'brim_type=outer_only', 'brim_width=3', 'top_surface_pattern=monotonicline', 'wall_generator=classic', 'detect_thin_wall=0', 'flush=' + ','.join('0' if i == j else '900' for i in range(4) for j in range(4)), 'filament3.filament_max_volumetric_speed=9'], capture_output=True, text=True, encoding='utf8', errors='replace', timeout=110)
    print((r.stdout + r.stderr)[-1800:])
