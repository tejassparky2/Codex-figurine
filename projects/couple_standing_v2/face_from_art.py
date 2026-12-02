"""Paint the facial features from the APPROVED front image instead of Tripo's blurry texture.

Tripo's texture keeps the face shape but blurs eyes/liner/brows; thresholding it turned the
bride's big dark eyes into slits (user: "bride face not matching"). Here the approved front
view (the image Tripo was given as 'front') is projected orthographically along -Y onto the
front-facing, visible vertices of each face:
  1. global fit: the image foreground bbox is matched to the mesh's -Y silhouette bbox;
  2. per face: the art's darkness map is slid +-3 mm onto Tripo's darkness map (NCC), so the
     art's eyes land on the sculpted lids;
  3. inside each face box: art dark & neutral -> black (eyes, liner, brows), art light & neutral ->
     white (eye whites, teeth), art red -> red for the bride (lips, bindi), skin for the groom
     (except the tilak on his forehead midline); everything else in the face -> skin.
Run inside print_<X>/ on labels from face_features.py:
    python ../face_from_art.py ../views_bust4/front.png [--diag x.3mf]
"""
import sys, json, argparse
import numpy as np
from PIL import Image
from scipy import ndimage
from collections import deque
sys.path.insert(0, '../../../scripts'); import colorspace, mesh3mf

ap = argparse.ArgumentParser(); ap.add_argument('art'); ap.add_argument('--diag'); ap.add_argument('--shift', type=float, default=3.0); ap.add_argument('--only', choices=['groom', 'bride']); ap.add_argument('--single', action='store_true', help='one person only (the bride)')
a = ap.parse_args()
WHITE, BLACK, RED, GREEN, SKIN, GOLD = range(6)
d = np.load('bust_r.npz'); v, f, c0 = d['v'], d['f'], d['c'].astype(float)
lab = np.load('labels.npy').copy(); np.save('labels_preart.npy', lab)
cen = v[f].mean(1); n = len(f)
area = np.linalg.norm(np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]), axis=1) / 2
fn = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]); fn /= np.linalg.norm(fn, axis=1)[:, None] + 1e-12
vn = np.zeros_like(v); [np.add.at(vn, f[:, k], fn) for k in range(3)]; vn /= np.linalg.norm(vn, axis=1)[:, None] + 1e-12

# ---- art image, foreground bbox
art = np.asarray(Image.open(a.art).convert('RGB')).astype(float); H, W = art.shape[:2]
bg = np.median(np.concatenate([art[:8].reshape(-1, 3), art[:, :8].reshape(-1, 3), art[:, -8:].reshape(-1, 3)]), 0)
fg = np.abs(art - bg).sum(2) > 40; fg = ndimage.binary_opening(fg, iterations=2)
ys, xs = np.nonzero(fg); iy0, iy1, ix0, ix1 = ys.min(), ys.max(), xs.min(), xs.max()
artLab = colorspace.srgb_to_lab(art.reshape(-1, 3)).reshape(H, W, 3)

# ---- mesh silhouette from -Y (right = +X, up = +Z)
X, Z = v[:, 0], v[:, 2]
mx0, mx1, mz0, mz1 = X.min(), X.max(), Z.min(), Z.max()
s = ((ix1 - ix0) / (mx1 - mx0) + (iy1 - iy0) / (mz1 - mz0)) / 2           # px per mm
def to_px(x, z, dx=0.0, dz=0.0):
    return ix0 + (x + dx - mx0) * s, iy1 - (z + dz - mz0) * s
# visibility from -Y: z-buffer at 0.15 mm
PX = 0.15
gx = ((X - mx0) / PX).astype(int); gz = ((Z - mz0) / PX).astype(int)
depth = np.full((gz.max() + 1, gx.max() + 1), np.inf); np.minimum.at(depth, (gz, gx), v[:, 1])
depth = ndimage.minimum_filter(depth, size=3)
vis = (v[:, 1] <= depth[gz, gx] + 0.4) & (vn[:, 1] < -0.25)

def sample(px, py):
    px = np.clip(px, 0, W - 1.001); py = np.clip(py, 0, H - 1.001)
    x0, y0 = px.astype(int), py.astype(int); fx, fy = px - x0, py - y0
    A = artLab
    return (A[y0, x0] * ((1 - fx) * (1 - fy))[:, None] + A[y0, x0 + 1] * (fx * (1 - fy))[:, None]
            + A[y0 + 1, x0] * ((1 - fx) * fy)[:, None] + A[y0 + 1, x0 + 1] * (fx * fy)[:, None])

# ---- faces (same rule as face_features.py)
e = np.concatenate([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]]); key = np.sort(e, 1); fid = np.tile(np.arange(n), 3)
o = np.lexsort((key[:, 1], key[:, 0])); k2 = key[o]; same = (k2[1:] == k2[:-1]).all(1)
nb = [[] for _ in range(n)]
for p, q in zip(fid[o][:-1][same], fid[o][1:][same]): nb[p].append(q); nb[q].append(p)
def comps(mask):
    seen = np.zeros(n, bool)
    for st in np.nonzero(mask)[0]:
        if seen[st]: continue
        comp = [st]; seen[st] = True; dq = deque([st])
        while dq:
            x = dq.popleft()
            for y in nb[x]:
                if mask[y] and not seen[y]: seen[y] = True; comp.append(y); dq.append(y)
        yield np.array(comp)
cand = (np.isin(lab, [SKIN])) & (cen[:, 2] > 0.35 * v[:, 2].max()) & (fn[:, 1] < -0.35)
xs_ = cen[cand, 0]; split = np.median(xs_)
for _ in range(20):
    split = (xs_[xs_ < split].mean() + xs_[xs_ >= split].mean()) / 2
heads = [max(comps(cand & side), key=lambda k: area[k].sum()) for side in (cen[:, 0] < split, cen[:, 0] >= split)]
heads.sort(key=lambda k: -cen[k, 2].max())
if a.single:
    heads = [None, max(comps(cand), key=lambda k: area[k].sum())]
L0 = colorspace.srgb_to_lab(c0)[:, 0]
out = lab.copy()
for who, hk in zip(['groom', 'bride'], heads):
    if hk is None: continue
    if a.only and who != a.only: continue
    lo, hi = cen[hk].min(0) - 1.0, cen[hk].max(0) + 1.0; lo[2] -= 6.0
    boxv = np.all((v >= lo) & (v <= hi), axis=1) & vis
    idx = np.nonzero(boxv)[0]
    # NCC: art darkness vs Tripo texture darkness over shifts
    t = -L0[idx]; t = (t - t.mean()) / (t.std() + 1e-9)
    best = (-9, 0, 0)
    for dx in np.arange(-a.shift, a.shift + 1e-6, 0.2):
        for dz in np.arange(-a.shift, a.shift + 1e-6, 0.2):
            px, py = to_px(X[idx], Z[idx], dx, dz); sl = -sample(px, py)[:, 0]
            sl = (sl - sl.mean()) / (sl.std() + 1e-9); r = float((sl * t).mean())
            if r > best[0]: best = (r, dx, dz)
    print('%s: NCC %.2f at shift dx %.1f dz %.1f mm over %d visible vertices' % (who, *best, len(idx)))
    px, py = to_px(X, Z, best[1], best[2]); VL = sample(px, py)            # all vertices (only used where visible)
    FL = VL[f].mean(1); fvis = vis[f].all(1)
    Lf, Af, Bf = FL[:, 0], FL[:, 1], FL[:, 2]; Cf = np.hypot(Af, Bf); Hf = np.degrees(np.arctan2(Bf, Af)) % 360
    boxf = np.all((cen >= lo) & (cen <= hi), axis=1) & fvis & np.isin(lab, [SKIN, BLACK, RED, WHITE]) & (fn[:, 1] < -0.25)
    boxf &= ~np.isin(lab, [GOLD])
    skinL = np.median(Lf[boxf & (lab == SKIN)])
    dark = boxf & (Lf < skinL - 30) & (Cf < 32)
    # eye whites and teeth are slightly grey in the art: near-skin lightness but almost no chroma (skin C ~25)
    white = boxf & (Lf > skinL - 12) & (Cf < 11) & ~((Lf < skinL - 30))
    red = boxf & (Hf < 40) & (Cf > 30) & (Af > 25)
    zc = cen[hk, 2]; zbot, hgt = zc.min(), np.ptp(zc); xc = np.median(cen[hk, 0]); wid = np.ptp(cen[hk, 0])
    mark = red & (cen[:, 2] > zbot + 0.6 * hgt) & (np.abs(cen[:, 0] - xc) < 0.12 * wid)   # tilak / bindi
    # only repaint the facial area (keep hair: black faces outside the skin region stay black)
    face = boxf & ((lab != BLACK) | dark)
    out[face] = SKIN
    out[dark] = BLACK; out[white & ~dark] = WHITE
    out[mark] = RED
    if who == 'bride': out[red] = RED
    print('  %s: skin L(art) %.1f; black %.1f mm2, white %.1f mm2, red %.1f mm2 (%s)' % (
        who, skinL, area[dark].sum(), area[white].sum(), area[red].sum(), 'lips+bindi' if who == 'bride' else 'tilak only'))
    # majority smoothing inside the face: the per-face art samples are noisy, so whites come out fragmented
    fidx = np.nonzero(boxf)[0]
    for _ in range(3):
        new = out.copy()
        for x in fidx:
            cnt = np.bincount([out[y] for y in nb[x]] + [out[x]], minlength=6)
            k = cnt.argmax()
            if cnt[k] >= 3 and k != out[x] and k in (WHITE, BLACK, RED, SKIN): new[x] = k
        out = new
    print('  %s after smoothing: black %.1f, white %.1f, red %.1f mm2' % (who, area[boxf & (out == BLACK)].sum(), area[boxf & (out == WHITE)].sum(), area[boxf & (out == RED)].sum()))
    # eye whites: inside each eye-sized dark island at eye height, the art's lighter part is the sclera
    eyez0, eyez1 = zbot + 0.40 * hgt, zbot + 0.85 * hgt
    for comp in comps(boxf & (out == BLACK)):
        ar = area[comp].sum(); cz = cen[comp, 2].mean()
        if 2 < ar < 45 and eyez0 < cz < eyez1:
            w = comp[(Lf[comp] > 52) & (Cf[comp] < 22)]
            out[w] = WHITE
    # teeth: bright, low-chroma faces inside/around the mouth (warm white, C up to ~22)
    mouthz = (cen[:, 2] < zbot + 0.40 * hgt)
    out[boxf & mouthz & (Lf > 80) & (Cf < 24) & (np.abs(cen[:, 0] - xc) < 0.3 * wid)] = WHITE
    print('  %s with eye whites + teeth: white %.1f mm2' % (who, area[boxf & (out == WHITE)].sum()))
    # drop specks
    for k in (BLACK, WHITE, RED):
        for comp in comps(boxf & (out == k)):
            if area[comp].sum() < 0.25:
                nbl = [out[y] for x in comp for y in nb[x] if out[y] != k]
                out[comp] = np.bincount(nbl, minlength=6).argmax() if nbl else SKIN
np.save('labels_art.npy', out.astype(np.int32))
if a.diag: mesh3mf.write_colorgroup_3mf(a.diag, v, f, out, json.load(open('color.json'))['palette'])
print('changed faces:', int((out != lab).sum()))
