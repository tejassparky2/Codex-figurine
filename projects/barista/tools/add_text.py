"""Customer request 2026-11-21: write "all about coffee" on the apron. White (T1) on the dark-brown bib, between the
lower apron below the strap end (owner: "write here not there up"), two lines ("all about" / "coffee"), Arial Black so every stroke is >= ~0.5 mm (printable
with a 0.4 mm nozzle). Exact level-set cut (text SDF from a 40 px/mm raster, projected front-on along y) through the
triangles -- surface unchanged. in tools/r3.npz -> out tools/r4.npz.  env FONT, X0/X1/Z0/Z1 (text box, mm)."""
import os, numpy as np, trimesh
from PIL import Image, ImageDraw, ImageFont
from scipy.ndimage import distance_transform_edt, map_coordinates, binary_erosion
WHITE, BROWN = 0, 1
z = np.load('tools/r3.npz'); V, F, L = z['v'].astype(float), z['f'].astype(np.int64), z['l'].astype(int)
X0, X1, Z0, Z1 = [float(os.environ.get(k, d)) for k, d in [('X0', '-5.5'), ('X1', '18.5'), ('Z0', '43.6'), ('Z1', '54.0')]]
FONT = os.environ.get('FONT', 'C:/Windows/Fonts/ariblk.ttf'); PPM = 40
W, H = int((X1 - X0) * PPM), int((Z1 - Z0) * PPM)
lines = [('all about', 0.42), ('coffee', 0.58)]                         # share of box height per line
img = Image.new('L', (W, H), 0); dr = ImageDraw.Draw(img); y = 0
for text, share in lines:
    hmax = share * H * 0.86; size = 10
    while True:                                                      # biggest size that fits the box width and line height
        f = ImageFont.truetype(FONT, size + 2); bb = dr.textbbox((0, 0), text, font=f)
        if bb[2] - bb[0] > W * 0.98 or bb[3] - bb[1] > hmax: break
        size += 2
    f = ImageFont.truetype(FONT, size); bb = dr.textbbox((0, 0), text, font=f)
    lh = share * H; dr.text(((W - (bb[2] - bb[0])) / 2 - bb[0], y + (lh - (bb[3] - bb[1])) / 2 - bb[1]), text, font=f, fill=255)
    print('%-10s font %d px = cap-ish height %.2f mm, width %.1f mm' % (text, size, (bb[3] - bb[1]) / PPM, (bb[2] - bb[0]) / PPM)); y += lh
mask = np.asarray(img) > 127
thin = mask & ~binary_erosion(mask, iterations=int(0.25 * PPM)) ; lost = mask.sum() - binary_erosion(mask, iterations=int(0.25 * PPM)).sum()
print('text ink %.1f mm2; strokes thinner than 0.5 mm would vanish under a 0.25 mm erosion: %.0f%% of ink' % (mask.sum() / PPM**2, 100 * (1 - binary_erosion(mask, iterations=int(0.25 * PPM)).sum() / mask.sum())))
Image.fromarray((mask * 255).astype('u1')).save('tools/apron_text_mask.png')
sdf = (distance_transform_edt(~mask) - distance_transform_edt(mask)) / PPM       # mm, < 0 inside the letters
def refine(V, F, L, region, h, passes=40):
    """conforming longest-edge bisection of faces inside region (centroid box) until no edge there is > h mm."""
    for it in range(passes):
        P = V[F]; cen = P.mean(1); inr = region(cen)
        el = np.stack([np.linalg.norm(P[:, 1] - P[:, 0], axis=1), np.linalg.norm(P[:, 2] - P[:, 1], axis=1), np.linalg.norm(P[:, 0] - P[:, 2], axis=1)], 1)
        k = el.argmax(1); a = F[np.arange(len(F)), k]; b = F[np.arange(len(F)), (k + 1) % 3]
        want = inr & (el.max(1) > h)
        if not want.any(): break
        key = np.minimum(a, b) * len(V) + np.maximum(a, b)
        # an edge is split only if it is the longest edge of every face that wants it and its other face (if any) agrees
        allkeys = np.r_[np.minimum(F[:, [0, 1, 2]], F[:, [1, 2, 0]]).ravel() * len(V) + np.maximum(F[:, [0, 1, 2]], F[:, [1, 2, 0]]).ravel()]
        uk, cnt_all = np.unique(allkeys, return_counts=True)
        wk, cnt_w = np.unique(key[want], return_counts=True)
        tot = cnt_all[np.searchsorted(uk, wk)]; ok = wk[cnt_w == tot]          # both faces of the edge choose it
        sel = want & np.isin(key, ok)
        if not sel.any(): h *= 1.0; 
        ukey, inv = np.unique(key[sel], return_inverse=True)
        mid = len(V) + np.arange(len(ukey)); ea = ukey // len(V); eb = ukey % len(V)
        V = np.vstack([V, (V[ea] + V[eb]) / 2])
        fi = np.flatnonzero(sel); kk = k[fi]; m_ = mid[inv]
        v0 = F[fi, kk]; v1 = F[fi, (kk + 1) % 3]; v2 = F[fi, (kk + 2) % 3]
        keep = np.ones(len(F), bool); keep[fi] = False
        F = np.vstack([F[keep], np.c_[v0, m_, v2], np.c_[m_, v1, v2]]); L = np.r_[L[keep], L[fi], L[fi]]
        if not sel.any(): break
    return V, F, L
nF0 = len(F)
V, F, L = refine(V, F, L, lambda q: (q[:, 0] > X0 - 0.6) & (q[:, 0] < X1 + 0.6) & (q[:, 2] > Z0 - 0.6) & (q[:, 2] < Z1 + 0.6) & (q[:, 1] < 12), 0.1)
print('refined under the text: %d -> %d faces' % (nF0, len(F)))
m = trimesh.Trimesh(V, F, process=False); c = m.triangles_center; nr = m.face_normals
# eligible = brown faces on the front-most surface (z-buffer by rays along +y), so seams and creases inside a letter
# are painted too, whatever their normal
gx, gz = np.meshgrid(np.arange(X0 - 0.5, X1 + 0.5, 0.08), np.arange(Z0 - 0.5, Z1 + 0.5, 0.08))
org = np.c_[gx.ravel(), np.full(gx.size, -80.), gz.ravel()]
loc, ri, ti = m.ray.intersects_location(org, np.tile([0, 1., 0], (len(org), 1)), multiple_hits=False)
depth = np.full(gx.size, 1e9); depth[ri] = loc[:, 1]; depth = depth.reshape(gx.shape)
from scipy.ndimage import map_coordinates as mc
dfront = mc(depth, [(c[:, 2] - (Z0 - 0.5)) / 0.08, (c[:, 0] - (X0 - 0.5)) / 0.08], order=0, mode='nearest')
elig = (L == BROWN) & (c[:, 1] - dfront < float(os.environ.get("DEPTH", "1.5"))) & (nr[:, 1] < 0.5) & (c[:, 0] > X0 - 1) & (c[:, 0] < X1 + 1) & (c[:, 2] > Z0 - 1) & (c[:, 2] < Z1 + 1)
ev = np.unique(F[elig]); s = np.ones(len(V))
col = (V[ev, 0] - X0) * PPM; row = (Z1 - V[ev, 2]) * PPM
s[ev] = map_coordinates(sdf, [row, col], order=1, mode='constant', cval=1.0)
EPS = 0.006; s = np.where(np.abs(s) < EPS, np.where(s < 0, -EPS, EPS), s)
ins = s < 0; cand = np.flatnonzero(ins[F].any(1) & ~ins[F].all(1)); full = np.flatnonzero(ins[F].all(1))
L[full[elig[full]]] = WHITE
newV, key = [], {}
def cut(i, j):
    k = (min(i, j), max(i, j))
    if k not in key:
        t = s[i] / (s[i] - s[j]); key[k] = len(V) + len(newV); newV.append(V[i] + t * (V[j] - V[i]))
    return key[k]
keep = np.ones(len(F), bool); addF, addL = [], []
for fi in cand:
    tri = F[fi]; iv = ins[tri]; lab_in = WHITE if elig[fi] else L[fi]; keep[fi] = False
    lone = np.flatnonzero(iv) if iv.sum() == 1 else np.flatnonzero(~iv)
    k0 = int(lone[0]); v0, v1, v2 = tri[k0], tri[(k0 + 1) % 3], tri[(k0 + 2) % 3]
    p01, p02 = cut(v0, v1), cut(v0, v2); lone_in = bool(iv[k0])
    for t3, is_in in [((v0, p01, p02), lone_in), ((p01, v1, v2), not lone_in), ((p01, v2, p02), not lone_in)]:
        addF.append(t3); addL.append(lab_in if is_in else L[fi])
V2 = np.vstack([V, np.array(newV)]); F2 = np.vstack([F[keep], np.array(addF, np.int64)]); L2 = np.r_[L[keep], np.array(addL, int)]
# letters over a deep sculpted fold: brown faces whose centre lies inside the letter shape (front-on), within 3 mm of
# the front surface, are part of the letter too
_m = trimesh.Trimesh(V2, F2, process=False); c2 = _m.triangles_center
core = binary_erosion(mask, iterations=2).astype(float)
inl = map_coordinates(core, [(Z1 - c2[:, 2]) * PPM, (c2[:, 0] - X0) * PPM], order=0, mode='constant') > 0.5
d2 = mc(depth, [(c2[:, 2] - (Z0 - 0.5)) / 0.08, (c2[:, 0] - (X0 - 0.5)) / 0.08], order=0, mode='nearest')
fold = (L2 == BROWN) & inl & (c2[:, 1] - d2 < 1.5) & (_m.face_normals[:, 1] < 0.5); L2[fold] = WHITE
print('fold faces inside letters -> white: %d (%.2f mm2)' % (fold.sum(), _m.area_faces[fold].sum()))
m2 = trimesh.Trimesh(V2, F2, process=False); assert abs(m2.area - m.area) < 1e-6 * m.area
_, cnt = np.unique(np.sort(m2.edges, 1), axis=0, return_counts=True)
print('cut through %d faces; edges not shared by 2 faces: %d' % (len(cand), (cnt != 2).sum()))
np.savez('tools/r4.npz', v=V2, f=F2.astype(np.int32), l=L2.astype('u1'))
