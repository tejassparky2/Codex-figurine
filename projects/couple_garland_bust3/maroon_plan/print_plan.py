"""Print plan picture for the maroon garland couple on the 4-toolhead U1 (estimated on the red-groom model).
Panels: what prints (filament colours, swap heights drawn) | what to paint after printing."""
import sys, json, numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
sys.path.insert(0, '../../'); from zoomview import raster
d = np.load('bust_r.npz'); v, f = d['v'], d['f']; lab = np.load('labels.npy'); pal = json.load(open('color.json'))['palette']
W, K, R, S, G = [pal.index(h) for h in ['#F1ECE1', '#0E0E10', '#BB1E10', '#DEA485', '#FFCC33']]; M = 5
cen = v[f].mean(1); n = len(f); A = np.linalg.norm(np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]), axis=1) / 2
Z1, Z2 = float(sys.argv[1]), float(sys.argv[2])
# groom's red -> maroon: large red regions whose centre is on the groom's side (+x); garland flowers stay red
e = np.concatenate([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]]); key = np.sort(e, 1); fid = np.tile(np.arange(n), 3)
o = np.lexsort((key[:, 1], key[:, 0])); k2 = key[o]; same = (k2[1:] == k2[:-1]).all(1); ea, eb = fid[o][:-1][same], fid[o][1:][same]
m = (lab[ea] == R) & (lab[eb] == R)
nc, cid = connected_components(coo_matrix((np.ones(m.sum()), (ea[m], eb[m])), shape=(n, n)), directed=False)
ca = np.bincount(cid, A, nc); cx = np.bincount(cid, A * cen[:, 0], nc) / np.maximum(ca, 1e-9)
art = lab.copy(); big = (ca > 40) & (cx > 0); art[(lab == R) & big[cid]] = M
z = cen[:, 2]
prt = art.copy(); paint = np.full(n, -1)
gold_up = (art == G) & (z >= Z1); prt[gold_up] = W; paint[gold_up] = G          # printed white, painted gold
red_up = (art == R) & (z >= Z2); prt[red_up] = M; paint[red_up] = R             # printed maroon (optional: paint red)
print('gold printed: %.0f mm2, gold painted: %.0f mm2, red above swap 2: %.0f mm2' % (A[(art == G) & (z < Z1)].sum(), A[gold_up].sum(), A[red_up].sum()))
cols = {W: (241, 236, 225), K: (14, 14, 16), R: (187, 30, 16), S: (222, 164, 133), G: (255, 204, 51), M: (110, 11, 5)}
fc_print = np.array([cols[i] for i in range(6)], float)[prt]
fade = np.array([cols[i] for i in range(6)], float)[art] * 0.25 + 255 * 0.75
fc_paint = fade.copy(); fc_paint[paint == G] = (255, 190, 0); fc_paint[paint == R] = (220, 0, 40)
font = ImageFont.truetype('arialbd.ttf', 22); small = ImageFont.truetype('arial.ttf', 19)
PX, WMM, CZ = 620, 170, 76
def panel(fc, az, title, lines=True):
    img, _ = raster(v, f, fc, az, 0, 0, CZ, WMM, PX); im = Image.fromarray(img); dr = ImageDraw.Draw(im)
    if lines:
        for zz, txt in ((Z1, 'PAUSE 1  %.0f mm: gold -> skin' % Z1), (Z2, 'PAUSE 2  %.0f mm: red -> black' % Z2)):
            y = PX / 2 - (zz - CZ) * PX / WMM; dr.line([(0, y), (PX, y)], fill=(0, 90, 255), width=3); dr.text((6, y - 24), txt, fill=(0, 60, 200), font=small)
    dr.text((8, 6), title, fill='black', font=font); return im
rows = [[panel(fc_print, a, 'PRINTS  (%s)' % t) for a, t in ((0, 'front'), (90, 'side'), (180, 'back'))],
        [panel(fc_paint, a, 'PAINT  (%s)' % t, False) for a, t in ((0, 'front'), (90, 'side'), (180, 'back'))]]
leg_h = 230; sheet = Image.new('RGB', (3 * PX + 20, 2 * PX + 10 + leg_h), 'white')
for r, row in enumerate(rows):
    for c, im in enumerate(row): sheet.paste(im, (c * (PX + 10), r * (PX + 10)))
dr = ImageDraw.Draw(sheet); y0 = 2 * PX + 20
tbl = [('0 - %.0f mm' % Z1, ['White', 'Red', 'Imperial Red', 'Gold']),
       ('%.0f - %.0f mm' % (Z1, Z2), ['White', 'Red', 'Imperial Red', 'Skin']),
       ('%.0f mm - top' % Z2, ['White', 'Black', 'Imperial Red', 'Skin'])]
dr.text((10, y0), 'Toolhead:', fill='black', font=font)
for j in range(4): dr.text((200 + j * 190, y0), 'T%d' % (j + 1), fill='black', font=font)
sw = {'White': cols[W], 'Red': cols[R], 'Imperial Red': cols[M], 'Gold': cols[G], 'Skin': cols[S], 'Black': cols[K]}
for i, (h, fl) in enumerate(tbl):
    yy = y0 + 34 + i * 34; dr.text((10, yy), h, fill='black', font=small)
    for j, nm in enumerate(fl):
        dr.rectangle([200 + j * 190, yy + 2, 222 + j * 190, yy + 22], fill=sw[nm], outline='black'); dr.text((230 + j * 190, yy), nm, fill='black', font=small)
lx = 1000
dr.text((lx, y0), 'Paint after printing:', fill='black', font=font)
dr.rectangle([lx, y0 + 38, lx + 22, y0 + 60], fill=(255, 190, 0), outline='black'); dr.text((lx + 30, y0 + 36), 'GOLD paint - prints white (all gold above %.0f mm)' % Z1, fill='black', font=small)
dr.rectangle([lx, y0 + 72, lx + 22, y0 + 94], fill=(220, 0, 40), outline='black'); dr.text((lx + 30, y0 + 70), 'RED paint, optional - prints Imperial Red (lips, bindi,', fill='black', font=small)
dr.text((lx + 30, y0 + 92), 'tilak, top garland flowers above %.0f mm)' % Z2, fill='black', font=small)
dr.text((lx, y0 + 130), 'Estimate on the current model; exact pause layers are set', fill=(90, 90, 90), font=small)
dr.text((lx, y0 + 152), 'from the new maroon model before slicing.', fill=(90, 90, 90), font=small)
sheet.save(sys.argv[3]); print('wrote', sys.argv[3], sheet.size)
