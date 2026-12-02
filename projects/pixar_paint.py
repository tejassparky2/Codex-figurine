"""Final paint for the pixar couples: 1:1 with the approved art (user, 2026-11-18).

Run inside <job>/print_pixar:  python ../../pixar_paint.py ../pixar/views
Inputs: bust_r.npz (repaired mesh with Tripo's per-vertex texture colours), color.json, the 4 view images.

Two sources, each used where it is reliable:
  A. Tripo texture, classified per face with the SAME per-pixel rules as the art label maps
     (pixar_project.label_image). Tripo built its texture from these 4 views, so it is already registered
     to the geometry; classifying it with the art's rules (not k-means routing) removes shading leaks.
  B. Direct projection of front.png / back.png (the exact views) onto faces they see squarely (cos > 0.55),
     after registering each image to the mesh silhouette against A.
Final = B where B applies, else A; then neighbour-majority smoothing and speckle merge; then the printed-eye
face pass (pixar_face_pass.py) is run separately.
Prints per-view agreement of the final labels with each art view, so the match is measured, not assumed.
"""
import sys, os, json, argparse, numpy as np
from PIL import Image
from scipy import ndimage
from collections import deque
sys.path.insert(0, '../../../scripts'); import meshutil, colorspace

ap = argparse.ArgumentParser(); ap.add_argument('views')
ap.add_argument('--art-paint', type=float, default=0.0, help='paint faces from the projected art where cos > 0.3, only below this height '
               'fraction (0 = never: the Tripo texture is already registered to the geometry; art projection misses by ~1 mm '
               'and smeared eyes, lips and borders - 2026-11-18)')
a = ap.parse_args()
d = np.load('bust_r.npz'); v, f, vc = d['v'], d['f'], d['c'].astype(float)
pal = json.load(open('color.json'))['palette']; ix = {h.upper(): i for i, h in enumerate(pal)}
W, K, R, S, G = ix['#F1ECE1'], ix['#0E0E10'], ix['#BB1E10'], ix['#DEA485'], ix['#FFCC33']
n = len(f); cen = v[f].mean(1); area = meshutil.face_areas(v, f)
fn = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]); fn /= np.linalg.norm(fn, axis=1)[:, None] + 1e-12
P = colorspace.srgb_to_lab(np.array([[int(h[i:i+2], 16) for i in (1, 3, 5)] for h in pal], float))

def classify(lab):
    """Lab array (..., 3) -> filament index, the same rules as the art label maps."""
    L, A, B = lab[..., 0], lab[..., 1], lab[..., 2]; C = np.hypot(A, B); h = np.degrees(np.arctan2(B, A)) % 360
    out = (((lab[..., None, :] - P) * np.array([0.4, 1, 1])) ** 2).sum(-1).argmin(-1)
    out[(C < 22) & (L >= 62)] = W
    out[((h >= 60) & (h <= 110)) & (C < 58) & (L >= 66)] = W      # cream / shaded white (texture C 47-52 was going gold)
    out[((L < 45) & (C < 24)) | ((L < 22) & (C < 34))] = K      # neutral dark only: shaded red folds keep chroma > 30
    out[((h >= 62) & (h <= 110)) & (C >= 58) & (L >= 48)] = G      # real gold: texture C 68-77, art C ~80
    out[((h < 45) | (h > 340)) & (C >= 38) & (A >= 28) & (L >= 25)] = R
    out[(h < 50) & (C >= 45) & (A >= 30) & (L >= 25)] = R           # lipstick: art lips h 44-49, C 50-75
    # skin is hue 52-59, C 25-36 in the art (cream cloth is hue 68-80); eye whites and teeth are L 85-92 with a warm cast C 6-20 -> must stay white
    out[((h >= 42) & (h < 64)) & (C >= 21) & (C < 48) & (L >= 50) & (L < 90) & (A >= 9)] = S
    out[(L >= 78) & (C < 21)] = W
    # brown irises (art L 18-36, C 23-40, hue 45-56) print solid black; shaded red folds sit at hue 30-40
    out[(L < 40) & (C < 42) & (h >= 42) & (h <= 80)] = K
    return out

# ---- A: texture classified per vertex, face = majority of its 3 vertices (ties -> centre colour)
vl = classify(colorspace.srgb_to_lab(vc))
fl = vl[f]; A_lab = classify(colorspace.srgb_to_lab(vc[f].mean(1)))
maj = np.where(fl[:, 0] == fl[:, 1], fl[:, 0], np.where(fl[:, 1] == fl[:, 2], fl[:, 1], np.where(fl[:, 0] == fl[:, 2], fl[:, 0], A_lab)))
A_lab = maj

def label_image(path):
    im = np.asarray(Image.open(path).convert('RGB')).astype(float); Hh, Ww = im.shape[:2]
    bg = np.median(np.concatenate([im[:6].reshape(-1, 3), im[:, :6].reshape(-1, 3), im[:, -6:].reshape(-1, 3)]), 0)
    fg = np.abs(im - bg).sum(2) > 18; fg = ndimage.binary_opening(fg, iterations=2); fg = ndimage.binary_fill_holes(fg)
    out = classify(colorspace.srgb_to_lab(im.reshape(-1, 3)).reshape(Hh, Ww, 3))
    m = np.stack([ndimage.uniform_filter((out == k).astype(float), 5) for k in range(len(pal))])
    clean = m.argmax(0); clean[~fg] = -1
    # 2D speckle merge: any single-colour patch under 20 px (~0.3 mm2) takes its border's majority colour;
    # specular glints inside gold jewellery (white patches under 150 px ringed >= 90% by gold) are gold
    for it in range(2):
        for k in range(len(pal)):
            cc, nc = ndimage.label(clean == k)
            if not nc: continue
            sz = np.bincount(cc.ravel(), minlength=nc + 1)[1:]
            objs = ndimage.find_objects(cc)
            for ci in np.nonzero(sz < (150 if k == W else 20))[0] + 1:
                sy, sx = objs[ci - 1]
                y0_, y1_ = max(sy.start - 1, 0), sy.stop + 1; x0_, x1_ = max(sx.start - 1, 0), sx.stop + 1
                sub = clean[y0_:y1_, x0_:x1_]; comp = cc[y0_:y1_, x0_:x1_] == ci
                ring = ndimage.binary_dilation(comp) & ~comp
                bl = sub[ring]; bl = bl[bl >= 0]
                if not len(bl): continue
                maj = np.bincount(bl, minlength=len(pal))
                if sz[ci - 1] < 20: sub[comp] = maj.argmax()
                elif k == W and maj[G] >= 0.9 * len(bl): sub[comp] = G
    # peach shadows on ivory (turban feather, garland flowers): skin patches < 1500 px ringed >= 70% by white
    cc, nc = ndimage.label(clean == S); sz = np.bincount(cc.ravel(), minlength=nc + 1)[1:]; objs = ndimage.find_objects(cc)
    for ci in np.nonzero(sz < 1500)[0] + 1:
        sy, sx = objs[ci - 1]
        y0_, y1_ = max(sy.start - 1, 0), sy.stop + 1; x0_, x1_ = max(sx.start - 1, 0), sx.stop + 1
        sub = clean[y0_:y1_, x0_:x1_]; comp = cc[y0_:y1_, x0_:x1_] == ci
        bl = sub[ndimage.binary_dilation(comp) & ~comp]; bl = bl[bl >= 0]
        if len(bl) and (bl == W).mean() >= 0.7: sub[comp] = W
    ys, xs = np.nonzero(fg)
    # no bare skin in the lowest quarter of the figure (legs, hems, shoes): shaded cream/gold there
    lab_im = colorspace.srgb_to_lab(im.reshape(-1, 3)).reshape(Hh, Ww, 3); Ci = np.hypot(lab_im[..., 1], lab_im[..., 2])
    low = (clean == S) & (np.arange(Hh)[:, None] > ys.min() + 0.75 * (ys.max() - ys.min()))
    cc, nc = ndimage.label(low)
    for ci, (sy, sx) in enumerate(ndimage.find_objects(cc), 1):
        y0_, y1_ = max(sy.start - 2, 0), sy.stop + 2; x0_, x1_ = max(sx.start - 2, 0), sx.stop + 2
        sub = clean[y0_:y1_, x0_:x1_]; comp = cc[y0_:y1_, x0_:x1_] == ci
        bl = sub[ndimage.binary_dilation(comp, iterations=2) & ~comp]; bl = bl[(bl >= 0) & (bl != S)]
        sub[comp] = np.bincount(bl, minlength=len(pal)).argmax() if len(bl) else W
    # pinholes of white inside red cloth (sheen) -> red
    cc, nc = ndimage.label(clean == W); sz = np.bincount(cc.ravel(), minlength=nc + 1)[1:]; objs = ndimage.find_objects(cc)
    for ci in np.nonzero(sz < 60)[0] + 1:
        sy, sx = objs[ci - 1]
        y0_, y1_ = max(sy.start - 1, 0), sy.stop + 1; x0_, x1_ = max(sx.start - 1, 0), sx.stop + 1
        sub = clean[y0_:y1_, x0_:x1_]; comp = cc[y0_:y1_, x0_:x1_] == ci
        bl = sub[ndimage.binary_dilation(comp) & ~comp]; bl = bl[bl >= 0]
        if len(bl) and (bl == R).mean() >= 0.9: sub[comp] = R
    # per-job overrides for colour-identical regions the rules cannot separate (e.g. shaded cream sherwani
    # that is exactly skin-coloured in the art): <views>/paint_overrides.json {"back.png": [[x0,y0,x1,y1,"S","W"], ...]}
    ov = os.path.join(os.path.dirname(path), 'paint_overrides.json')
    if os.path.exists(ov):
        names = {'W': W, 'K': K, 'R': R, 'S': S, 'G': G}
        for x0_, y0_, x1_, y1_, fr, to in json.load(open(ov)).get(os.path.basename(path), []):
            sub = clean[y0_:y1_, x0_:x1_]; sub[sub == names[fr]] = names[to]
    return clean, (xs.min(), xs.max(), ys.min(), ys.max())

VIEWS = {'front.png': (0, +1, 1, -1), 'back.png': (0, -1, 1, +1), 'faces_right.png': (1, -1, 0, -1), 'faces_left.png': (1, +1, 0, +1)}
def register(fname, ref):
    ax, sgn, dax, dsg = VIEWS[fname]
    img, (x0, x1, y0, y1) = label_image(f'{a.views}/{fname}'); Hh, Ww = img.shape
    Uc = sgn * cen[:, ax]; Zc = cen[:, 2]; Dc = dsg * cen[:, dax]
    PX = 0.15; gu = ((Uc - Uc.min()) / PX).astype(int); gz = ((Zc - Zc.min()) / PX).astype(int)
    buf = np.full((gz.max() + 1, gu.max() + 1), -np.inf); np.maximum.at(buf, (gz, gu), Dc)
    vis = Dc >= ndimage.maximum_filter(buf, size=3)[gz, gu] - 0.35
    vd = np.zeros(3); vd[dax] = dsg; cosw = np.clip(fn @ vd, 0, 1); vis &= cosw > 0.15
    s0 = (y1 - y0) / (Zc.max() - Zc.min())
    def project(s, du, dz):
        px = x0 + ((x1 - x0) - s * (Uc.max() - Uc.min())) / 2 + (Uc - Uc.min() + du) * s
        py = y1 - (Zc - Zc.min() + dz) * s
        return np.clip(px.astype(int), 0, Ww - 1), np.clip(py.astype(int), 0, Hh - 1)
    idx = np.nonzero(vis)[0]; samp = idx[np.random.default_rng(0).choice(len(idx), min(40000, len(idx)), replace=False)]
    def score(s, du, dz):
        px, py = project(s, du, dz); lv = img[py[samp], px[samp]]; ok = lv >= 0
        return (lv[ok] == ref[samp][ok]).mean() * ok.mean() if ok.any() else 0
    best = (-1, s0, 0, 0)
    for ds in np.linspace(0.94, 1.06, 7):
        for du in np.arange(-6, 6.01, 1.0):
            for dz in np.arange(-6, 6.01, 1.0):
                sc = score(s0 * ds, du, dz)
                if sc > best[0]: best = (sc, s0 * ds, du, dz)
    _, sb, ub, zb = best
    for ds in np.linspace(0.985, 1.015, 5):
        for du in np.arange(ub - 1, ub + 1.01, 0.25):
            for dz in np.arange(zb - 1, zb + 1.01, 0.25):
                sc = score(sb * ds, du, dz)
                if sc > best[0]: best = (sc, sb * ds, du, dz)
    px, py = project(*best[1:]); lv = img[py, px]
    return lv, vis & (lv >= 0), cosw, best

# underside (flat bottom): colour of the wall just above, as the routing colourer did
from scipy.spatial import cKDTree
capm = (cen[:, 2] < 0.5) & (fn[:, 2] < -0.9); wall = ~capm & (cen[:, 2] < 3.0) & (np.abs(fn[:, 2]) < 0.7)
if capm.any() and wall.any():
    _, j = cKDTree(cen[wall][:, :2]).query(cen[capm][:, :2]); A_lab[capm] = A_lab[wall][j]
final = A_lab.copy(); report = {}; art_votes = np.zeros((n, len(pal)))
for fname in ('front.png', 'back.png'):
    lv, good, cosw, best = register(fname, A_lab)
    use = good & (cosw > 0.3) & (cen[:, 2] < a.art_paint * v[:, 2].max())
    final[use] = lv[use]
    art_votes[np.nonzero(good)[0], lv[good]] += cosw[good] + 0.05
    report[fname] = best
    print('%-10s registered: scale %.3f px/mm shift u %+.2f z %+.2f mm; painted from art %.1f%% of area' % (fname, best[1], best[2], best[3], 100 * area[use].sum() / area.sum()), flush=True)

# smoothing + speckle merge
e = np.concatenate([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]]); key = np.sort(e, 1); fid = np.tile(np.arange(n), 3)
o = np.lexsort((key[:, 1], key[:, 0])); k2 = key[o]; same = (k2[1:] == k2[:-1]).all(1)
ea, eb = fid[o][:-1][same], fid[o][1:][same]
lab = final
for _ in range(2):
    cnt = np.zeros((n, len(pal))); np.add.at(cnt, (ea, lab[eb]), 1); np.add.at(cnt, (eb, lab[ea]), 1); cnt[np.arange(n), lab] += 1
    nl = cnt.argmax(1); flip = (cnt.max(1) >= 3) & (nl != lab); lab[flip] = nl[flip]
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
NP = len(pal)
def comps():
    """Same-colour connected components (vectorised): id per face, area, label, boundary label counts, z stats."""
    m = lab[ea] == lab[eb]
    nc, cid = connected_components(coo_matrix((np.ones(m.sum()), (ea[m], eb[m])), shape=(n, n)), directed=False)
    carea = np.bincount(cid, area, nc); cnt = np.bincount(cid, minlength=nc)
    clab = np.zeros(nc, int); clab[cid] = lab
    d = ~m
    bc = np.bincount(np.r_[cid[ea[d]] * NP + lab[eb[d]], cid[eb[d]] * NP + lab[ea[d]]], minlength=nc * NP).reshape(nc, NP).astype(float)
    zmean = np.bincount(cid, cen[:, 2], nc) / cnt
    zmin = np.full(nc, np.inf); np.minimum.at(zmin, cid, cen[:, 2])
    return cid, nc, carea, clab, bc, zmean, zmin, cnt
def relabel(cid, sel, tgt):
    """faces of components sel (bool per component) -> tgt (int per component)"""
    hit = sel[cid]; lab[hit] = tgt[cid[hit]]; return int(hit.sum())
cid, nc, carea, clab, bc, zmean, zmin, cnt = comps()
bsum = bc.sum(1)
merged = relabel(cid, (carea < 0.3) & (bsum > 0), bc.argmax(1))
print('speckles merged: %d faces' % merged)
# islands the art can see decide by the art (bodies only; heads/necks keep the texture, which is exact there)
cid, nc, carea, clab, bc, zmean, zmin, cnt = comps()
av = np.stack([np.bincount(cid, art_votes[:, k], nc) for k in range(NP)], 1)
visf = np.bincount(cid, (art_votes.sum(1) > 0).astype(float), nc) / cnt
tgt = av.argmax(1); cur_v = av[np.arange(nc), clab]
sel = (carea < 30) & (zmean <= 0.5 * v[:, 2].max()) & (visf >= 0.5) & (tgt != clab) & (av[np.arange(nc), tgt] > 1.5 * cur_v)
fixed = relabel(cid, sel, tgt)
print('art-decided islands: %d faces' % fixed)
# texture highlights: specular glints on gold beads read white; the forehead shine reads white
cid, nc, carea, clab, bc, zmean, zmin, cnt = comps()
fr = bc / np.maximum(bc.sum(1, keepdims=True), 1)
small_w = (clab == W) & (carea < 40) & (bc.sum(1) > 0)
selg = small_w & (fr[:, G] >= 0.6)
sels = small_w & ~selg & (fr[:, S] >= 0.5) & (fr[:, S] + fr[:, R] >= 0.85)
hg = relabel(cid, selg, np.full(nc, G)); hs = relabel(cid, sels, np.full(nc, S))
# nothing above the groom's forehead is skin: the turban feather's peach shading reads as skin
_sk = (lab == S) & (cen[:, 2] > 127.0); lab[_sk] = W
print('skin above 127 mm (feather shading) -> white: %d faces' % int(_sk.sum()))
print('highlights: white glints on gold -> gold %d faces, shine on skin -> skin %d faces' % (hg, hs))
# anatomy: no bare skin below 58 mm on either couple (lowest hands ~70 mm; shoes and saree cover the feet).
# Shaded cream on pants / sherwani skirt reads as skin in texture AND art -> nearest non-skin filament.
# whole connected skin areas decide: an area reaching above 58 mm (hands, arms, necks, faces) is kept intact;
# an area lying entirely below 58 mm is cloth shading; and nothing below 45 mm can be bare skin.
low = (lab == S) & (cen[:, 2] < 45)
_a, _b = ea, eb
_m = (lab[_a] == S) & (lab[_b] == S)
_, _cid = connected_components(coo_matrix((np.ones(_m.sum()), (_a[_m], _b[_m])), shape=(n, n)), directed=False)
_top = np.full(_cid.max() + 1, -1e9); np.maximum.at(_top, _cid[lab == S], cen[lab == S, 2])
low |= (lab == S) & (_top[_cid] < 50)
# ...unless the front/back art shows skin there (the bride's clasped hands sit below 58 mm)
art_skin = (art_votes.argmax(1) == S) & (art_votes[:, S] > 0) & (cen[:, 2] >= 45)
low &= ~art_skin
if low.any():
    tl = colorspace.srgb_to_lab(vc[f[low]].mean(1)); cand = [k for k in range(len(pal)) if k != S]
    dd = (((tl[:, None, :] - P[cand][None]) * np.array([0.4, 1, 1])) ** 2).sum(-1)
    pick = np.array(cand)[dd.argmin(1)]
    tC = np.hypot(tl[:, 1], tl[:, 2]); th = np.degrees(np.arctan2(tl[:, 2], tl[:, 1])) % 360
    pick[(pick == G) & (tC < 58)] = W                       # shaded cream is never gold (gold texture C 68-77)
    pick[(th >= 40) & (th <= 110) & (tC < 58) & (tl[:, 0] >= 45)] = W
    lab[low] = pick
print('low skin (< 58 mm) -> cloth: %d faces' % int(low.sum()))
# no black below 60 mm on either couple (hair starts ~70 mm): dark shadow on undersides of hems / pleats is
# shaded cloth -> red if the texture is reddish, else white
lowk = (lab == K) & (cen[:, 2] < 60)
if lowk.any():
    tlk = colorspace.srgb_to_lab(vc[f[lowk]].mean(1))
    lab[lowk] = np.where(tlk[:, 1] > 12, R, W)
print('low black (< 60 mm) -> cloth: %d faces' % int(lowk.sum()))
# graph-cut smoothing (same alpha-expansion as the routing colourer): unary = area where the label differs from the
# art paint, pairwise = shared-edge length, weakened across sharp creases. lambda 0.35 on the bodies removes
# streaks thinner than ~0.7 mm (projection jaggies) but keeps 1-2 mm gold borders; 0.08 on the heads keeps
# eyes, bindi, teeth and jewellery. The printed-eye face pass runs after this.
import maxflow, trimesh
mesh = trimesh.Trimesh(v, f, process=False); ei, ej = mesh.face_adjacency.T
elen = np.linalg.norm(v[mesh.face_adjacency_edges[:, 0]] - v[mesh.face_adjacency_edges[:, 1]], axis=1)
ang = np.degrees(mesh.face_adjacency_angles)
Hz = v[:, 2].max(); lam = np.where((cen[ei, 2] > 0.5 * Hz) & (cen[ej, 2] > 0.5 * Hz), 0.08, 0.35)
weight = lam * elen * np.exp(-(ang / 35) ** 2)
U = area[:, None] * (lab[:, None] != np.arange(len(pal))[None]).astype(float)
cur = lab.copy()
for it in range(3):
    changed = 0
    for alpha in range(len(pal)):
        li, lj = cur[ei], cur[ej]
        e00 = weight * (li != lj); e01 = weight * (li != alpha); e10 = weight * (lj != alpha)
        edge = (e01 + e10 - e00) / 2
        lin = U[:, alpha] - U[np.arange(n), cur]
        np.add.at(lin, ei, e10 - e00 - edge); np.add.at(lin, ej, e01 - e00 - edge)
        g_ = maxflow.Graph[float](n, len(ei)); g_.add_nodes(n); g_.add_edges(ei, ej, np.maximum(edge, 0), np.maximum(edge, 0))
        g_.add_grid_tedges(np.arange(n), np.maximum(lin, 0), np.maximum(-lin, 0)); g_.maxflow()
        new = np.where(g_.get_grid_segments(np.arange(n)), alpha, cur)
        changed += int((new != cur).sum()); cur = new
    print('graph cut pass %d: %d faces changed' % (it + 1, changed), flush=True)
    if changed == 0: break
lab = cur
# clothing islands (anatomy rule): below the heads, skin exists only as hands / arms / neck (each > 60 mm2).
# Smaller skin patches surrounded by clothing are shaded cream read as skin -> surrounding colour. Red patches
# on the lower legs (below every garland, z < 45 mm) surrounded by white are saree/shoe projection spill -> white.
cid, nc, carea, clab, bc, zmean, zmin, cnt = comps()
fr = bc / np.maximum(bc.sum(1, keepdims=True), 1)
sk = relabel(cid, (clab == S) & (zmin < 0.6 * Hz) & (carea < 60) & (bc.sum(1) > 0) & (fr[:, S] < 0.05), bc.argmax(1))
rd = relabel(cid, (clab == R) & (zmin < 45) & (carea < 40) & (bc.sum(1) > 0) & (fr[:, W] >= 0.6), np.full(nc, W))
print('clothing islands: skin patches -> cloth %d faces, red spill on legs -> white %d faces' % (sk, rd))
np.save('labels.npy', lab.astype(np.int32)); np.save('labels_paint.npy', lab.astype(np.int32))
if os.path.exists('labels_preface.npy'): os.remove('labels_preface.npy')     # face pass must start from this
# measured match with every art view (agreement on faces each view sees squarely)
for fname in VIEWS:
    lv, good, cosw, best = register(fname, lab)
    sq = good & (cosw > 0.55)
    print('match with %-16s %.1f%% of squarely-seen area agrees' % (fname, 100 * area[sq & (lv == lab)].sum() / max(area[sq].sum(), 1e-9)), flush=True)
print('area %:', {pal[i]: round(float(100 * area[lab == i].sum() / area.sum()), 2) for i in range(len(pal))})
