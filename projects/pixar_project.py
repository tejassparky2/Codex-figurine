"""Paint the model 1:1 from the approved 4-view art (user, 2026-11-18: "use all side photo as reference, colors 1:1").

Run inside <job>/print_pixar:  python ../../pixar_project.py ../pixar/views [--diag]
Needs bust_r.npz (repaired mesh, front = -Y, up = +Z), labels.npy (texture-routed colours, used only to
register the images and as fallback for faces no view sees) and color.json (the 5 shelf filaments).

1. Each view image -> a filament label map: every pixel is classed to Pure White / Black / Nuclear Red /
   Apricot / Bahama Yellow by hue-chroma-lightness rules (brown iris and dark hair -> black, cream -> white),
   then a 5x5 mode filter removes anti-aliased fringes.
2. Each view is an orthographic camera:  front.png from -Y (image x = +X), back.png from +Y (image x = -X),
   faces_right.png from -X (image x = -Y), faces_left.png from +X (image x = +Y). The image foreground
   box is fitted to the mesh silhouette, then refined by a small search over scale and shift that maximises
   agreement with the texture-routed labels on visible faces.
3. Each face takes a vote from every view that sees it (z-buffer), weighted by cos^2 of the view angle; the
   winning label is painted. Faces no view sees keep the texture-routed label.
4. Three passes of neighbour-majority smoothing and a speckle merge (< 0.3 mm2) remove projection noise.
Writes labels.npy (backup labels_texture.npy) and prints per-view registration and agreement.
"""
import sys, json, argparse, numpy as np
from PIL import Image
from scipy import ndimage
from collections import deque
sys.path.insert(0, '../../../scripts'); import meshutil, colorspace

ap = argparse.ArgumentParser(); ap.add_argument('views'); a = ap.parse_args()
d = np.load('bust_r.npz'); v, f = d['v'], d['f']
import os
if not os.path.exists('labels_texture.npy'): np.save('labels_texture.npy', np.load('labels.npy'))
tex = np.load('labels_texture.npy')
pal = json.load(open('color.json'))['palette']; ix = {h.upper(): i for i, h in enumerate(pal)}
W, K, R, S, G = ix['#F1ECE1'], ix['#0E0E10'], ix['#BB1E10'], ix['#DEA485'], ix['#FFCC33']
n = len(f); cen = v[f].mean(1); area = meshutil.face_areas(v, f)
fn = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]); fn /= np.linalg.norm(fn, axis=1)[:, None] + 1e-12
P = colorspace.srgb_to_lab(np.array([[int(h[i:i+2], 16) for i in (1, 3, 5)] for h in pal], float))

def label_image(path):
    im = np.asarray(Image.open(path).convert('RGB')).astype(float); Hh, Ww = im.shape[:2]
    bg = np.median(np.concatenate([im[:6].reshape(-1, 3), im[:, :6].reshape(-1, 3), im[:, -6:].reshape(-1, 3)]), 0)
    fg = np.abs(im - bg).sum(2) > 18; fg = ndimage.binary_opening(fg, iterations=2); fg = ndimage.binary_fill_holes(fg)
    lab = colorspace.srgb_to_lab(im.reshape(-1, 3)).reshape(Hh, Ww, 3)
    L, A, B = lab[..., 0], lab[..., 1], lab[..., 2]; C = np.hypot(A, B); h = np.degrees(np.arctan2(B, A)) % 360
    out = np.full((Hh, Ww), -1, int)
    near = (((lab[..., None, :] - P[None, None]) * np.array([0.4, 1, 1])) ** 2).sum(-1).argmin(-1)
    out[:] = near
    out[(C < 22) & (L >= 62)] = W                                   # white / cream / pearls / jasmine
    out[((h >= 60) & (h <= 110)) & (C < 45) & (L >= 66)] = W        # cream shading
    out[(L < 32) | ((L < 45) & (C < 32))] = K                       # hair, beard, brows, brown iris, mouth
    out[((h >= 62) & (h <= 110)) & (C >= 45) & (L >= 48)] = G       # gold
    out[((h < 45) | (h > 340)) & (C >= 38) & (A >= 28) & (L >= 25)] = R   # red cloth, lips, bindi
    out[((h >= 40) & (h < 75)) & (C >= 12) & (C < 48) & (L >= 50) & (L < 90) & (A >= 9)] = S  # skin
    out[~fg] = -1
    # 5x5 mode filter inside the figure
    m = np.zeros((len(pal),) + out.shape)
    for k in range(len(pal)): m[k] = ndimage.uniform_filter((out == k).astype(float), 5)
    clean = m.argmax(0); clean[~fg] = -1
    ys, xs = np.nonzero(fg)
    return clean, (xs.min(), xs.max(), ys.min(), ys.max())

# view: (file, axis index for image-x, sign, depth axis, depth sign toward camera)
VIEWS = [('front.png', 0, +1, 1, -1), ('back.png', 0, -1, 1, +1), ('faces_right.png', 1, -1, 0, -1), ('faces_left.png', 1, +1, 0, +1)]
votes = np.zeros((n, len(pal)))
for fname, ax, sgn, dax, dsg in VIEWS:
    img, (x0, x1, y0, y1) = label_image(f'{a.views}/{fname}')
    Hh, Ww = img.shape
    U = sgn * v[:, ax]; Z = v[:, 2]; Dp = dsg * v[:, dax]                 # Dp: larger = closer to the camera
    Uc = sgn * cen[:, ax]; Zc = cen[:, 2]; Dc = dsg * cen[:, dax]
    # visibility: max-depth buffer of FACE CENTRES on a 0.15 mm grid (vertex buffers hid curved surfaces)
    PX = 0.15; gu = ((Uc - Uc.min()) / PX).astype(int); gz = ((Zc - Zc.min()) / PX).astype(int)
    buf = np.full((gz.max() + 1, gu.max() + 1), -np.inf); np.maximum.at(buf, (gz, gu), Dc)
    buf = ndimage.maximum_filter(buf, size=3)
    vis = Dc >= buf[gz, gu] - 0.35
    view_dir = np.zeros(3); view_dir[dax] = dsg                          # from object toward camera
    cosw = np.clip(fn @ view_dir, 0, 1)
    vis &= cosw > 0.15
    # initial fit: image foreground box <- mesh silhouette box (uniform scale from height)
    s0 = (y1 - y0) / (Z.max() - Z.min())
    def project(s, du, dz):
        px = x0 + ((x1 - x0) - s * (U.max() - U.min())) / 2 + (Uc - U.min() + du) * s
        py = y1 - (Zc - Z.min() + dz) * s
        return np.clip(px.astype(int), 0, Ww - 1), np.clip(py.astype(int), 0, Hh - 1)
    idx = np.nonzero(vis)[0]; samp = idx[np.random.default_rng(0).choice(len(idx), min(60000, len(idx)), replace=False)]
    def score(s, du, dz):
        px, py = project(s, du, dz); lv = img[py[samp], px[samp]]; ok = lv >= 0
        return (lv[ok] == tex[samp][ok]).mean() * ok.mean() if ok.any() else 0
    best = (-1, s0, 0, 0)
    for ds in np.linspace(0.92, 1.08, 9):                      # coarse: +-8 % scale, +-8 mm shift
        for du in np.arange(-8, 8.01, 1.0):
            for dz in np.arange(-8, 8.01, 1.0):
                sc = score(s0 * ds, du, dz)
                if sc > best[0]: best = (sc, s0 * ds, du, dz)
    _, sb, ub, zb = best
    for ds in np.linspace(0.985, 1.015, 5):                     # fine around the best
        for du in np.arange(ub - 1, ub + 1.01, 0.25):
            for dz in np.arange(zb - 1, zb + 1.01, 0.25):
                sc = score(sb * ds, du, dz)
                if sc > best[0]: best = (sc, sb * ds, du, dz)
    agree, s, du, dz = best
    px, py = project(s, du, dz); lv = img[py, px]
    good = vis & (lv >= 0)
    wv = 1.0 if fname in ('front.png', 'back.png') else 0.6   # ChatGPT side views are less exact
    votes[np.nonzero(good)[0], lv[good]] += wv * (cosw[good] ** 2) * area[good]
    print('%-16s scale %.3f px/mm  shift u %+.1f z %+.1f mm  agreement x coverage %.1f%%  faces voted %d' % (fname, s, du, dz, 100 * agree, good.sum()), flush=True)

lab = tex.copy(); seen = votes.sum(1) > 0
lab[seen] = votes[seen].argmax(1)
print('faces painted from art: %.1f%% of area' % (100 * area[seen].sum() / area.sum()))
# smoothing + speckle merge
e = np.concatenate([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]]); key = np.sort(e, 1); fid = np.tile(np.arange(n), 3)
o = np.lexsort((key[:, 1], key[:, 0])); k2 = key[o]; same = (k2[1:] == k2[:-1]).all(1)
ea, eb = fid[o][:-1][same], fid[o][1:][same]
for _ in range(3):
    cnt = np.zeros((n, len(pal))); np.add.at(cnt, (ea, lab[eb]), 1); np.add.at(cnt, (eb, lab[ea]), 1)
    cnt[np.arange(n), lab] += 1
    newl = cnt.argmax(1); flip = (cnt.max(1) >= 3) & (newl != lab); lab[flip] = newl[flip]
nb = [[] for _ in range(n)]
for p, q in zip(ea, eb): nb[p].append(q); nb[q].append(p)
seen2 = np.zeros(n, bool); merged = 0
for st in range(n):
    if seen2[st]: continue
    cur = lab[st]; comp = [st]; seen2[st] = True; dq = deque([st]); bnd = []
    while dq:
        x = dq.popleft()
        for y in nb[x]:
            if lab[y] == cur:
                if not seen2[y]: seen2[y] = True; comp.append(y); dq.append(y)
            else: bnd.append(lab[y])
    if bnd and area[comp].sum() < 0.3:
        lab[comp] = np.bincount(bnd, minlength=len(pal)).argmax(); merged += len(comp)
print('speckles merged: %d faces' % merged)
np.save('labels.npy', lab.astype(np.int32))
pct = {pal[i]: round(float(100 * area[lab == i].sum() / area.sum()), 2) for i in range(len(pal))}
print('area %:', pct)
