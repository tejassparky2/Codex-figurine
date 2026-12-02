"""Colour the front of the heads from the approved art, warped onto the model with dense optical flow.

Run inside <job>/print_maroon_old after maroon_paint.py:
    python ../../art_warp.py <art.png> [--zmin 80] [--out labels_true.npy]
1. Render the model's front (orthographic, Tripo texture colours) with a face-id buffer.
2. Align the art to that render: silhouette height + centre, then TV-L1 optical flow on lightness, so the art's
   eyes / lips / bindi / brows land exactly on the model's own (Tripo built its texture from this art).
3. Classify the warped art with pixar_paint's per-pixel rules (skin, white, black incl. brown irises, red, gold).
4. Every face seen squarely from the front (cos > 0.5) above --zmin takes the majority art label of its pixels.
   Red vs maroon stays as the model has it (body / turban logic); the art only decides features and boundaries.
Writes the updated labels to --out (default labels_true.npy) and output/art_warp_check.png.
"""
import sys, os, json, argparse, numpy as np
from PIL import Image
from scipy import ndimage
from skimage.registration import optical_flow_tvl1
sys.path.insert(0, '../../'); from zoomview import raster
sys.path.insert(0, '../../../scripts'); import colorspace

ap = argparse.ArgumentParser(); ap.add_argument('art'); ap.add_argument('--zmin', type=float, default=80)
ap.add_argument('--out', default='labels_true.npy'); ap.add_argument('--scale', type=float, default=10.0)
a = ap.parse_args()
d = np.load('bust_r.npz'); v, f = d['v'], d['f']; tex = d['c'].astype(float)[f].mean(1)
lab = np.load('labels_true.npy'); n = len(f); cen = v[f].mean(1)
W, K, R, M, S, G = range(6)
fn = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]); fn /= np.linalg.norm(fn, axis=1)[:, None] + 1e-12

# --- 1. model front render (texture) + face ids, orthographic, s px/mm
s = a.scale; xmin, xmax = v[:, 0].min(), v[:, 0].max(); zmax = v[:, 2].max()
Wmm = (xmax - xmin) * 1.04; Hmm = zmax * 1.02
PX = int(max(Wmm, Hmm) * s)
img, fb = raster(v, f, tex, 0, 0, (xmin + xmax) / 2, zmax / 2, max(Wmm, Hmm), PX)
mask_m = fb >= 0

# --- 2a. art: silhouette fit (height + centre) into the render frame
art = np.asarray(Image.open(a.art).convert('RGB')).astype(float)
bg = np.median(np.concatenate([art[:6].reshape(-1, 3), art[:, :6].reshape(-1, 3), art[:, -6:].reshape(-1, 3)]), 0)
fg = ndimage.binary_fill_holes(ndimage.binary_opening(np.abs(art - bg).sum(2) > 18, iterations=2))
ys, xs = np.nonzero(fg); my, mx = np.nonzero(mask_m)
sc = (my.max() - my.min()) / (ys.max() - ys.min())
# pixel (r, c) of the render <- art pixel ((r - my.min()) / sc + ys.min(), (c - mxc) / sc + xsc)
mxc = (mx.min() + mx.max()) / 2; xsc = (xs.min() + xs.max()) / 2
rr, cc = np.mgrid[0:PX, 0:PX].astype(float)
ar = (rr - my.min()) / sc + ys.min(); ac = (cc - mxc) / sc + xsc
def sample(im, r_, c_, order=1):
    return np.stack([ndimage.map_coordinates(im[..., k], [r_, c_], order=order, mode='nearest') for k in range(im.shape[2])], -1) if im.ndim == 3 else ndimage.map_coordinates(im, [r_, c_], order=order, mode='nearest')
art_g = sample(art, ar, ac)
# --- 2b. dense flow on lightness (model render as reference), only inside the model silhouette
Lm = colorspace.srgb_to_lab(img.reshape(-1, 3).astype(float)).reshape(PX, PX, 3)[..., 0]
La = colorspace.srgb_to_lab(art_g.reshape(-1, 3)).reshape(PX, PX, 3)[..., 0]
Lm = np.where(mask_m, Lm, 100.0)
fv, fu = optical_flow_tvl1(Lm / 100.0, La / 100.0, attachment=10, tightness=0.3, num_warp=8, num_iter=20)
print('flow |u,v| median %.1f px, 95%% %.1f px' % (np.median(np.hypot(fu, fv)[mask_m]), np.percentile(np.hypot(fu, fv)[mask_m], 95)))
art_w = sample(art_g, rr + fv, cc + fu)

# --- 3. classify the warped art (pixar_paint rules) with a light majority filter
src = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'pixar_paint.py')).read()
ns = {}; sys.argv = ['x', '.']
exec(src[src.index('import sys, os, json'):src.index('ap = argparse')], ns)
P5 = colorspace.srgb_to_lab(np.array([[int(h[i:i + 2], 16) for i in (1, 3, 5)] for h in ['#F1ECE1', '#0E0E10', '#BB1E10', '#DEA485', '#FFCC33']], float))
ns.update(P=P5, W=0, K=1, R=2, S=3, G=4)
exec(src[src.index('def classify(lab):'):src.index('# ---- A:')], ns)
c5 = ns['classify'](colorspace.srgb_to_lab(art_w.reshape(-1, 3)).reshape(PX, PX, 3))
m5 = np.stack([ndimage.uniform_filter((c5 == k).astype(float), 3) for k in range(5)]); c5 = m5.argmax(0)
to6 = np.array([W, K, R, S, G]); art_lab = to6[c5]

# --- 4. faces seen squarely from the front take the art's majority label
vis = np.zeros(n, bool); vis[np.unique(fb[mask_m])] = True
sq = vis & (-fn[:, 1] > 0.5) & (cen[:, 2] > a.zmin)
ids = fb[mask_m]; al = art_lab[mask_m]
cnt = np.zeros((n, 6)); np.add.at(cnt, (ids, al), 1)
votes = cnt.sum(1); best = cnt.argmax(1); conf = cnt.max(1) / np.maximum(votes, 1)
use = sq & (votes >= 2) & (conf >= 0.6)
new = lab.copy(); new[use] = best[use]
redfam = np.isin(lab, (R, M)) & np.isin(new, (R, M)); new[redfam] = lab[redfam]      # model keeps red vs maroon
print('front faces from the art: %d (changed %d)' % (use.sum(), int((new != lab).sum())))
np.save(a.out, new.astype(np.int32))
pal = np.array([(241, 236, 225), (14, 14, 16), (187, 30, 16), (110, 11, 5), (222, 164, 133), (255, 204, 51)], np.uint8)
chk = np.concatenate([np.clip(art_w, 0, 255).astype(np.uint8), np.where(mask_m[..., None], pal[art_lab], 236).astype(np.uint8), img.astype(np.uint8)], 1)
Image.fromarray(chk).save('output/art_warp_check.png'); print('wrote output/art_warp_check.png', chk.shape)
