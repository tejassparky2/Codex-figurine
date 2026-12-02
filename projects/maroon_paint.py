"""Colour the maroon-groom garland couple from Tripo's own texture (6 filaments), fast and vectorised.

Run inside <job>/print_maroon:  python ../../maroon_paint.py
Inputs: bust_r.npz (repaired 150 mm mesh with Tripo per-vertex texture colours).
Writes labels_true.npy (6 filaments, the art) and color_true.json.

Why the texture and not the art: Tripo's texture is wrapped on this exact mesh, so eyes, lips, teeth and borders
sit where the geometry has them. Projecting the flat ChatGPT art misses by ~1 mm and smeared faces (2026-11-18).
Maroon vs red: in this texture the groom's maroon reads L 10-28, the bride's red L 36-52 (measured), so lightness
splits them; small islands of one inside the other are fold shading and are merged afterwards.
"""
import sys, os, json, numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
sys.path.insert(0, '../../../scripts'); import meshutil, colorspace

PAL = ['#F1ECE1', '#0E0E10', '#BB1E10', '#6E0B05', '#DEA485', '#FFCC33']
NAMES = ['Pure White', 'Black', 'Nuclear Red', 'Imperial Red (maroon)', 'Apricot (skin)', 'Bahama Yellow (gold)']
W, K, R, M, S, G = range(6); NP = 6
d = np.load('bust_r.npz'); v, f, vc = d['v'], d['f'], d['c'].astype(float)
n = len(f); cen = v[f].mean(1); z = cen[:, 2]; area = meshutil.face_areas(v, f); Hz = v[:, 2].max()
fn = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]); fn /= np.linalg.norm(fn, axis=1)[:, None] + 1e-12
P = colorspace.srgb_to_lab(np.array([[int(h[i:i + 2], 16) for i in (1, 3, 5)] for h in PAL], float))


def classify(lab):
    L, A, B = lab[..., 0], lab[..., 1], lab[..., 2]; C = np.hypot(A, B); h = np.degrees(np.arctan2(B, A)) % 360
    out = (((lab[..., None, :] - P) * np.array([0.4, 1, 1])) ** 2).sum(-1).argmin(-1)
    out[(C < 22) & (L >= 62)] = W
    out[((h >= 60) & (h <= 110)) & (C < 58) & (L >= 66)] = W                  # cream / shaded white
    out[((h >= 62) & (h <= 110)) & (C >= 58) & (L >= 48)] = G                 # gold
    red = ((h < 50) | (h > 340)) & (C >= 30) & (A >= 22)
    out[red & (L >= 31)] = R
    out[red & (L < 31) & (L >= 6)] = M
    out[((h >= 42) & (h < 64)) & (C >= 21) & (C < 48) & (L >= 50) & (L < 90) & (A >= 9)] = S   # skin hue 52-59
    out[(L >= 78) & (C < 21)] = W                                            # eye whites, teeth
    out[(L >= 66) & (C < 24) & (z_for_class > 85)] = W                     # teeth in the heads: C 16-22 (skin C 29-32)
    out[(C < 20) & (L < 45)] = K                                             # hair, beard, lashes (neutral dark)
    out[(L < 18) & (C < 26)] = K
    out[(L < 40) & (C < 42) & (h >= 45) & (h <= 80) & (z_for_class > 85)] = K  # brown irises (heads only)
    return out


# per-vertex classification -> face majority (ties: face-mean colour)
vz = v[:, 2]
z_for_class = vz; vl = classify(colorspace.srgb_to_lab(vc))
z_for_class = z; fm = classify(colorspace.srgb_to_lab(vc[f].mean(1)))
fl = vl[f]
lab = np.where(fl[:, 0] == fl[:, 1], fl[:, 0], np.where(fl[:, 1] == fl[:, 2], fl[:, 1], np.where(fl[:, 0] == fl[:, 2], fl[:, 0], fm)))
tex = colorspace.srgb_to_lab(vc[f].mean(1))
# flat underside: colour of the wall just above
from scipy.spatial import cKDTree
capm = (z < 0.5) & (fn[:, 2] < -0.9); wall = ~capm & (z < 3.0) & (np.abs(fn[:, 2]) < 0.7)
if capm.any() and wall.any():
    _, j = cKDTree(cen[wall][:, :2]).query(cen[capm][:, :2]); lab[capm] = lab[wall][j]

# face adjacency (shared edges)
e = np.concatenate([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]]); key = np.sort(e, 1); fid = np.tile(np.arange(n), 3)
o = np.lexsort((key[:, 1], key[:, 0])); k2 = key[o]; same = (k2[1:] == k2[:-1]).all(1)
ea, eb = fid[o][:-1][same], fid[o][1:][same]


def comps():
    m = lab[ea] == lab[eb]
    nc, cid = connected_components(coo_matrix((np.ones(m.sum()), (ea[m], eb[m])), shape=(n, n)), directed=False)
    carea = np.bincount(cid, area, nc); cnt = np.bincount(cid, minlength=nc)
    clab = np.zeros(nc, int); clab[cid] = lab
    dd = ~m
    bc = np.bincount(np.r_[cid[ea[dd]] * NP + lab[eb[dd]], cid[eb[dd]] * NP + lab[ea[dd]]], minlength=nc * NP).reshape(nc, NP).astype(float)
    zmin = np.full(nc, np.inf); np.minimum.at(zmin, cid, z); zmax = np.full(nc, -np.inf); np.maximum.at(zmax, cid, z)
    fr = bc / np.maximum(bc.sum(1, keepdims=True), 1)
    return cid, nc, carea, clab, bc, fr, zmin, zmax


def relabel(cid, sel, tgt):
    hit = sel[cid]; lab[hit] = tgt[cid[hit]]; return int(hit.sum())


def report(msg, k): print('%-58s %8d faces' % (msg, k), flush=True)


# eye shine dots: small white islands inside black in the heads, as Tripo painted them -> kept to the end
cid, nc, carea, clab, bc, fr, zmin, zmax = comps()
shine = ((clab == W) & (carea >= 0.04) & (carea < 4) & (fr[:, K] >= 0.6) & (zmin > 85))[cid]
cid_shine = cid.copy(); print('eye shine dots found: %d components' % len(np.unique(cid[shine])))
cid, nc, carea, clab, bc, fr, zmin, zmax = comps()
report('speckles < 0.3 mm2 -> border majority', relabel(cid, (carea < 0.3) & (bc.sum(1) > 0), bc.argmax(1)))
# texture highlights: glints on gold beads read white; forehead / cheek shine reads white
cid, nc, carea, clab, bc, fr, zmin, zmax = comps()
sw = (clab == W) & (carea < 40) & (bc.sum(1) > 0)
report('white glints on gold -> gold', relabel(cid, sw & (fr[:, G] >= 0.6), np.full(nc, G)))
# teeth touch the lips (red) and sit below the eyes: never shine. Shine beside a tilak / bindi is above the eyes.
_cx = np.bincount(cid, area * cen[:, 0], nc) / np.maximum(carea, 1e-9)
above_eyes = np.where(_cx > 0, zmin > 104, zmin > 96)          # groom eyes ~108 mm, bride eyes ~100 mm
# teeth: white below the eyes within 4 mm of lip red -> never shine
_lip = (lab == R) & (z > 85); _near = np.zeros(n, bool)
if _lip.any():
    _dd, _ = cKDTree(cen[_lip]).query(cen, distance_upper_bound=4.0); _near = np.isfinite(_dd)
teeth_c = np.bincount(cid, (_near & (lab == W)).astype(float), nc) > 0
report('shine on skin -> skin', relabel(cid, sw & (fr[:, G] < 0.6) & (fr[:, S] >= 0.5) & (fr[:, S] + fr[:, R] >= 0.85) & (above_eyes | ~teeth_c), np.full(nc, S)))
# forehead shine beside a brow: warm skin highlight in the texture (C >= 12, hue 40-70); eye whites are neutral (C < 10)
_tC = np.hypot(tex[:, 1], tex[:, 2]); _th = np.degrees(np.arctan2(tex[:, 2], tex[:, 1])) % 360
cid, nc, carea, clab, bc, fr, zmin, zmax = comps()
_cnt = np.maximum(np.bincount(cid, minlength=nc), 1)
mC = np.bincount(cid, _tC, nc) / _cnt; mh = np.bincount(cid, _th, nc) / _cnt
teeth_c = np.bincount(cid, (_near & (lab == W)).astype(float), nc) > 0
report('warm shine beside brows -> skin', relabel(cid, (clab == W) & (zmin > 85) & (carea < 40) & (mC >= 12) & (mh >= 40) & (mh <= 70) & (fr[:, S] >= 0.4) & (fr[:, S] + fr[:, K] + fr[:, R] >= 0.85) & ~teeth_c, np.full(nc, S)))
# fold shading: small maroon islands inside the red saree are dark red folds, small red islands inside the
# sherwani / turban are lit maroon
# maroon is only on the groom (+x side). On the bride's side dark red reads as maroon: saree folds under the arm,
# the back of the blouse -> red; her hairline under the headband (z > 85) -> black (shaded hair)
bm = (lab == M) & (cen[:, 0] < -3)
lab[bm & (z <= 85)] = R; lab[bm & (z > 85)] = K
report('maroon on the bride side -> red (body) / black (hairline)', int(bm.sum()))
# old (red-groom) Tripo model: the groom's outfit is red in the texture. Big red regions centred on the groom's side
# (+x: sherwani, turban, shoes) -> maroon; garland flower bands are small separate regions and stay red.
if '--groom-red-to-maroon' in sys.argv:
    cid, nc, carea, clab, bc, fr, zmin, zmax = comps()
    _cx = np.bincount(cid, area * cen[:, 0], nc) / np.maximum(carea, 1e-9)
    _m = lab[ea] == lab[eb]; _dot = 1 - np.abs((fn[ea[_m]] * fn[eb[_m]]).sum(1))
    bump = np.bincount(cid[ea[_m]], _dot, nc) / np.maximum(np.bincount(cid[ea[_m]], minlength=nc), 1)
    cand = (clab == R) & (carea > 40) & (_cx > 2)
    for c in np.nonzero(cand)[0]:
        print('   red region area %7.1f cx %5.1f z %5.1f-%5.1f bump %.4f  S+K border %.2f' % (carea[c], _cx[c], zmin[c], zmax[c], bump[c], fr[c, S] + fr[c, K]))
    # measured: cloth bump 0.005-0.016, garland flowers 0.033-0.039; shoes (z < 10) are textured but are cloth
    report("groom's red outfit -> maroon (old model)", relabel(cid, cand & (((bump < 0.025) & (fr[:, S] + fr[:, K] < 0.5)) | (zmax < 10)), np.full(nc, M)))
cid, nc, carea, clab, bc, fr, zmin, zmax = comps()
report('maroon islands inside red -> red', relabel(cid, (clab == M) & (carea < 25) & (fr[:, R] >= 0.7), np.full(nc, R)))
report('red islands inside maroon -> maroon', relabel(cid, (clab == R) & (carea < 25) & (fr[:, M] >= 0.7), np.full(nc, M)))
# anatomy: no skin in the feather (above the groom's forehead) and no bare skin low down (shaded cream)
top_skin = float([x for x in sys.argv[1:] if not x.startswith('--')][0]) if [x for x in sys.argv[1:] if not x.startswith('--')] else 127.0
sk = (lab == S) & (z > top_skin); lab[sk] = W; report('skin above %.0f mm (feather) -> white' % top_skin, int(sk.sum()))
cid, nc, carea, clab, bc, fr, zmin, zmax = comps()
low = ((lab == S) & (z < 42)) | ((clab == S) & (zmax < 48))[cid]
lab[low] = W; report('skin below 42 mm / skin areas below 48 mm -> white', int(low.sum()))
lowk = (lab == K) & (z < 60)
tl = tex[lowk]; lab[lowk] = np.where(tl[:, 1] > 12, np.where(tl[:, 0] < 31, M, R), W)
report('black below 60 mm (hem shadows) -> cloth', int(lowk.sum()))

# graph-cut smoothing (alpha expansion): unary = area if the label changes, pairwise = edge length,
# weakened across sharp creases. lambda 0.35 on bodies, 0.08 on heads (keeps eyes, bindi, teeth, jewellery)
import maxflow, trimesh
mesh = trimesh.Trimesh(v, f, process=False); ei, ej = mesh.face_adjacency.T
elen = np.linalg.norm(v[mesh.face_adjacency_edges[:, 0]] - v[mesh.face_adjacency_edges[:, 1]], axis=1)
ang = np.degrees(mesh.face_adjacency_angles)
lam = np.where((cen[ei, 2] > 0.55 * Hz) & (cen[ej, 2] > 0.55 * Hz), 0.08, 0.35)
weight = lam * elen * np.exp(-(ang / 35) ** 2)
U = area[:, None] * (lab[:, None] != np.arange(NP)[None]).astype(float)
cur = lab.copy()
for it in range(3):
    changed = 0
    for alpha in range(NP):
        li, lj = cur[ei], cur[ej]
        e00 = weight * (li != lj); e01 = weight * (li != alpha); e10 = weight * (lj != alpha)
        edge = (e01 + e10 - e00) / 2
        lin = U[:, alpha] - U[np.arange(n), cur]
        np.add.at(lin, ei, e10 - e00 - edge); np.add.at(lin, ej, e01 - e00 - edge)
        g_ = maxflow.Graph[float](n, len(ei)); g_.add_nodes(n); g_.add_edges(ei, ej, np.maximum(edge, 0), np.maximum(edge, 0))
        g_.add_grid_tedges(np.arange(n), np.maximum(lin, 0), np.maximum(-lin, 0)); g_.maxflow()
        new = np.where(g_.get_grid_segments(np.arange(n)), alpha, cur)
        changed += int((new != cur).sum()); cur = new
    report('graph cut pass %d' % (it + 1), changed)
    if changed == 0: break
lab = cur
# clothing islands: below the heads skin exists only as hands / arms / neck (each > 60 mm2)
cid, nc, carea, clab, bc, fr, zmin, zmax = comps()
report('small skin patches on clothing -> clothing', relabel(cid, (clab == S) & (zmin < 0.6 * Hz) & (carea < 60) & (bc.sum(1) > 0) & (fr[:, S] < 0.05), bc.argmax(1)))
report('last speckles < 0.3 mm2', relabel(cid, (carea < 0.3) & (bc.sum(1) > 0), bc.argmax(1)))
# body specks after smoothing (2026-11-18 zoom check)
cid, nc, carea, clab, bc, fr, zmin, zmax = comps()
cxm = np.bincount(cid, area * cen[:, 0], nc) / np.maximum(carea, 1e-9)
report('gold flecks on white (pants, veni) -> white', relabel(cid, (clab == G) & (carea < 25) & (fr[:, W] >= 0.85), np.full(nc, W)))
report('red streaks on the groom (collar) -> maroon', relabel(cid, (clab == R) & (cxm > 3) & (carea < 60) & (zmax < 93) & (fr[:, M] >= 0.4) & (fr[:, M] + fr[:, K] >= 0.6), np.full(nc, M)))
report('black blobs on the sherwani -> maroon', relabel(cid, (clab == K) & (zmax < 90) & (carea < 30) & (fr[:, M] >= 0.6), np.full(nc, M)))
report('white specks on red / maroon cloth -> cloth', relabel(cid, (clab == W) & (zmax < 85) & (carea < 5) & (fr[:, M] + fr[:, R] >= 0.85), bc.argmax(1)))
# the groom's collar behind the bride's chin (x > -2, z 76-93, behind the lip plane y > -12) is maroon in shadow;
# the texture reads it lit red with white glints
col = ((cen[:, 0] > -2) & (z > 76) & (z < 89) & (cen[:, 1] > -12)) | ((cen[:, 0] > 2) & (z > 76) & (z < 89))   # groom's lower lip is at 91.5 mm
cid, nc, carea, clab, bc, fr, zmin, zmax = comps()
cm = col & (((lab == R)) | ((lab == W) & (carea < 8)[cid]))
lab[cm] = M; report("groom's collar behind the bride's chin -> maroon", int(cm.sum()))
# red inside ears / behind the ears (touching hair): skin. Bindi and tilak touch only skin, so they stay red.
cid, nc, carea, clab, bc, fr, zmin, zmax = comps()
report('red in ears (touching hair) -> skin', relabel(cid, (clab == R) & (zmin > 85) & (carea < 10) & (fr[:, K] >= 0.3), np.full(nc, S)))
# the groom's lips: shaded lip reads maroon -> red (maroon on his face only belongs to the turban, above 112 mm)
cid, nc, carea, clab, bc, fr, zmin, zmax = comps()
report("maroon on the groom's lips -> red", relabel(cid, (clab == M) & (zmin > 93) & (zmax < 112) & (fr[:, R] + fr[:, S] + fr[:, W] >= 0.5) & (carea < 40), np.full(nc, R)))
# maroon islands on the neck under the beard (collar rule overreach) -> what surrounds them
cid, nc, carea, clab, bc, fr, zmin, zmax = comps()
report('maroon islands on the neck -> surroundings', relabel(cid, (clab == M) & (zmin > 76) & (zmax < 100) & (carea < 30) & (fr[:, M] == 0) & (fr[:, S] + fr[:, K] + fr[:, W] >= 0.7), bc.argmax(1)))
# mouth: skin left between moustache and teeth is the upper lip (red); skin specks among the teeth are teeth
cid, nc, carea, clab, bc, fr, zmin, zmax = comps()
_lip = (lab == R) & (z > 85); _near = np.zeros(n, bool)
if _lip.any():
    _dd, _ = cKDTree(cen[_lip]).query(cen, distance_upper_bound=4.0); _near = np.isfinite(_dd)
nearc = np.bincount(cid, _near.astype(float), nc) / np.maximum(np.bincount(cid, minlength=nc), 1) > 0.5
mouth_s = (clab == S) & (zmin > 85) & nearc & (fr[:, K] + fr[:, W] + fr[:, R] >= 0.9) & (fr[:, W] >= 0.15)
report('teeth specks (skin) -> white', relabel(cid, mouth_s & (carea < 1.5), np.full(nc, W)))
# the groom's upper lip is a thin skin band joined to his cheeks, so decide per face: skin within 1.3 mm of both
# teeth (white, BELOW it) and moustache (black, ABOVE it), close to his lips (red, 88-100 mm, groom side)
_glip = (lab == R) & (cen[:, 0] > 0) & (z > 88) & (z < 100)
_gn = np.isfinite(cKDTree(cen[_glip]).query(cen, distance_upper_bound=4.0)[0]) if _glip.any() else np.zeros(n, bool)
_g = np.nonzero((lab == S) & _gn & (cen[:, 0] > 0))[0]
_Wi = np.nonzero((lab == W) & _gn)[0]; _Ki = np.nonzero((lab == K) & (z > 85) & (cen[:, 0] > 0))[0]
_dw, _jw = cKDTree(cen[_Wi]).query(cen[_g], distance_upper_bound=1.3)
_dk, _jk = cKDTree(cen[_Ki]).query(cen[_g], distance_upper_bound=1.3)
ok = np.isfinite(_dw) & np.isfinite(_dk)
ok[ok] &= (z[_Wi[_jw[ok]]] < z[_g[ok]]) & (z[_Ki[_jk[ok]]] > z[_g[ok]])
_ul = _g[ok]
lab[_ul] = R; report('upper lip under the moustache -> red', len(_ul))
# skin specks among the lower teeth (between teeth and lower lip) -> white
_g2 = np.nonzero((lab == S) & _gn & (cen[:, 0] > 0))[0]
_dw2 = cKDTree(cen[(lab == W) & _gn]).query(cen[_g2], distance_upper_bound=0.9)[0]
_dr2 = cKDTree(cen[_glip | ((lab == R) & _gn)]).query(cen[_g2], distance_upper_bound=0.9)[0]
_ts = _g2[np.isfinite(_dw2) & np.isfinite(_dr2)]; lab[_ts] = W; report('skin specks among the teeth -> white', len(_ts))
# veni / garland shadows: small skin blobs ringed by white jasmine -> white
cid, nc, carea, clab, bc, fr, zmin, zmax = comps()
report('skin blobs inside jasmine -> white', relabel(cid, (clab == S) & (carea < 40) & (fr[:, W] >= 0.7), np.full(nc, W)))
# white slivers on the face ringed mostly by skin (above the upper lip): skin. Teeth sit between lips / mouth dark.
cid, nc, carea, clab, bc, fr, zmin, zmax = comps()
report('white slivers ringed by skin -> skin', relabel(cid, (clab == W) & (zmin > 80) & (carea < 6) & (fr[:, S] >= 0.6), np.full(nc, S)))
# red flecks on faces (eyelids, brows): small red patches in the heads that are not a bindi / tilak / lip
cid, nc, carea, clab, bc, fr, zmin, zmax = comps()
report('red flecks < 1.5 mm2 on faces -> border majority', relabel(cid, (clab == R) & (carea < 1.5) & (zmin > 85) & (bc.sum(1) > 0) & (fr[:, R] == 0), bc.argmax(1)))
report('red inside irises -> black', relabel(cid, (clab == R) & (carea < 5) & (zmin > 85) & (fr[:, K] >= 0.5), np.full(nc, K)))
cid, nc, carea, clab, bc, fr, zmin, zmax = comps()
report('red streaks on the turban edge -> maroon', relabel(cid, (clab == R) & (carea < 12) & (zmin > 100) & (cen[:, 0][np.argsort(cid)][np.searchsorted(np.sort(cid), np.arange(nc))] > 0) & (fr[:, M] >= 0.3), np.full(nc, M)))
# maroon islands on the faces (iris rims, eyelid creases): not touching the turban / sherwani -> surroundings
cid, nc, carea, clab, bc, fr, zmin, zmax = comps()
report('maroon flecks on faces -> surroundings', relabel(cid, (clab == M) & (carea < 15) & (zmin > 85) & (fr[:, M] == 0) & (fr[:, K] + fr[:, W] + fr[:, S] >= 0.8), bc.argmax(1)))
# red flecks at eye corners (touch the lash line / eye white), away from the lips
cid, nc, carea, clab, bc, fr, zmin, zmax = comps()
_bigred = ((clab == R) & (carea >= 10) & (zmin > 80))[cid]
_nl = np.isfinite(cKDTree(cen[_bigred]).query(cen, distance_upper_bound=3.0)[0]) if _bigred.any() else np.zeros(n, bool)
_nlc = np.bincount(cid, _nl.astype(float), nc) > 0
report('red flecks at eye corners -> surroundings', relabel(cid, (clab == R) & (carea < 2.5) & (zmin > 85) & (fr[:, K] + fr[:, W] >= 0.2) & ~_nlc, bc.argmax(1)))
_rcx = np.bincount(cid, area * cen[:, 0], nc) / np.maximum(carea, 1e-9)
_eyez = np.where(_rcx > 0, zmin > 100, zmin > 92)        # above both mouths
report('reddish iris rims -> black', relabel(cid, (clab == R) & (carea < 8) & _eyez & (fr[:, K] + fr[:, W] >= 0.6) & (fr[:, S] < 0.4), np.full(nc, K)))
# eye shine: one round dot per Tripo highlight, radius from its area (min 0.35 mm), on the iris only
from scipy.sparse.csgraph import connected_components as _cc
sh = np.nonzero(shine)[0]; dots = 0; dots_faces = []
if len(sh):
    _, scid = np.unique(cid_shine[sh], return_inverse=True)
    tree = cKDTree(cen)
    for k in range(scid.max() + 1):
        fs = sh[scid == k]; c0 = (cen[fs] * area[fs, None]).sum(0) / area[fs].sum()
        r = max(0.35, np.sqrt(area[fs].sum() / np.pi))
        idx = np.array(tree.query_ball_point(c0, r)); idx = idx[(lab[idx] == K) | np.isin(idx, fs)]
        lab[idx] = W; dots += 1; dots_faces.extend(idx.tolist())
report('round eye shine dots', dots)
# boundary smoothing ("lock" clean shapes): each filament's indicator is averaged over the surface (vertex 1-ring,
# ITER passes ~ 0.07 mm each) and every face takes the filament with the highest smoothed share. Removes the per-
# triangle sawtooth along brows, lash lines, lips, borders; features wider than ~0.6 mm survive. Shine dots are
# re-applied afterwards so they stay round.
ITER = int(os.environ.get('SMOOTH_ITER', '6'))
if ITER:
    from scipy.sparse import csr_matrix, diags
    nv = len(v); ev = np.concatenate([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]])
    Av = csr_matrix((np.ones(2 * len(ev)), (np.r_[ev[:, 0], ev[:, 1]], np.r_[ev[:, 1], ev[:, 0]])), shape=(nv, nv))
    Av.data[:] = 1.0; Av = Av + diags(np.ones(nv)); Av = diags(1.0 / np.asarray(Av.sum(1)).ravel()) @ Av
    Fv = csr_matrix((np.repeat(area, 3), (f.ravel(), np.repeat(np.arange(n), 3))), shape=(nv, n))
    Fv = diags(1.0 / np.maximum(np.asarray(Fv.sum(1)).ravel(), 1e-12)) @ Fv
    X = np.zeros((nv, NP))
    for k in range(NP): X[:, k] = Fv @ (lab == k).astype(float)
    for _ in range(ITER): X = Av @ X
    newlab = X[f].mean(1).argmax(1)
    keep_shine = lab == W
    changed = int((newlab != lab).sum()); lab = newlab
    report('boundary smoothing (%d passes)' % ITER, changed)
    if 'dots_faces' in globals() and len(dots_faces): lab[dots_faces] = W
# bride's hairline under the headband: shaded hair reads red -> black (bindi / lips touch skin, these do not)
cid, nc, carea, clab, bc, fr, zmin, zmax = comps()
_hcx = np.bincount(cid, area * cen[:, 0], nc) / np.maximum(carea, 1e-9)
report('red along the bride headband -> headband / hair', relabel(cid, (clab == R) & (_hcx < 3) & (zmin > 100) & (carea < 40) & (fr[:, K] + fr[:, G] >= 0.6), bc.argmax(1)))
# no black inside the mouths (user): black within 1 mm of both teeth (white) and lips (red) -> red (inner lip)
_hd = z > 80
_lipf = np.nonzero((lab == R) & _hd)[0]; _thf = np.nonzero((lab == W) & _hd)[0]; _kf = np.nonzero((lab == K) & _hd)[0]
if len(_lipf) and len(_thf) and len(_kf):
    _a = np.isfinite(cKDTree(cen[_thf]).query(cen[_kf], distance_upper_bound=1.0)[0])
    _b = np.isfinite(cKDTree(cen[_lipf]).query(cen[_kf], distance_upper_bound=1.0)[0])
    lab[_kf[_a & _b]] = R; report('black inside mouths -> red', int((_a & _b).sum()))
cid, nc, carea, clab, bc, fr, zmin, zmax = comps()
report('small black bits touching lips -> red', relabel(cid, (clab == K) & (zmin > 80) & (carea < 15) & (fr[:, R] >= 0.2), np.full(nc, R)))
# clean hair / beard / brow edges against skin: stronger K-vs-S smoothing on the heads, eyes / teeth / lips protected
ITER2 = int(os.environ.get('HAIR_SMOOTH_ITER', '25'))
if ITER2:
    prot = np.zeros(n, bool)
    for lbl, r in ((W, 1.5), (R, 1.0), (G, 0.6)):
        src = np.nonzero((lab == lbl) & _hd)[0]
        if len(src): prot |= np.isfinite(cKDTree(cen[src]).query(cen, distance_upper_bound=r)[0])
    zone = _hd & ((lab == K) | (lab == S)) & ~prot
    Xk = Fv @ ((lab == K) & zone).astype(float); Xs = Fv @ ((lab == S) & zone).astype(float)
    for _ in range(ITER2): Xk = Av @ Xk; Xs = Av @ Xs
    vk = Xk[f].mean(1); vs = Xs[f].mean(1)
    nl = np.where(vk > vs, K, S)
    ch = zone & (nl != lab); lab[ch] = nl[ch]; report('hair / beard / brow edge smoothing (%d passes)' % ITER2, int(ch.sum()))
np.save('labels_true.npy', lab.astype(np.int32))
json.dump({'palette': PAL, 'names': NAMES}, open('color_true.json', 'w'), indent=2)
print('area %:', {NAMES[i]: round(float(100 * area[lab == i].sum() / area.sum()), 2) for i in range(NP)})
for i in range(NP):
    m = lab == i
    if m.any(): print('  %-24s z %5.1f - %5.1f mm' % (NAMES[i], z[m].min(), z[m].max()))
