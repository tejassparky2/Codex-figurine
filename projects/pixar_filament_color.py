"""Pixar couples (2026-11-18), copied from couple_standing_v2/filament_color.py with two fixes:
  * gold needs chroma >= 45: shaded cream (pants, sherwani) and jasmine shading (hue 62-115, chroma 30-45)
    went to Bahama Yellow -> they now go to Pure White;
  * white islands on skin that touch only skin (forehead shine in the art) -> skin; eye whites and teeth touch
    black/red so they stay white.
couple_standing_v2 palette: blue swapped for Grass Green (garland leaves); no maroon on the shelf.
Colour a Tripo bust (bust_r.npz in the cwd) with the six Numakers spools.
The art was drawn in these spools, so Tripo's texture tones are routed automatically:
area-weighted k-means on the texture, each centre sent to the nearest spool with
lightness down-weighted (baked shading must not change the spool), then the same
face-protected graph cut and clean-up as the earlier busts."""
import sys, json, numpy as np, maxflow, trimesh
from collections import deque
sys.path.insert(0, '../../../scripts'); import mesh3mf, meshutil, colorspace
PAL   = ['#F1ECE1', '#0E0E10', '#BB1E10', '#00B51B', '#DEA485', '#FFCC33']   # skin = Apricot as it actually prints (measured 2026-11-17)
NAMES = ['Pure White', 'Black', 'Nuclear Red', 'Grass Green', 'Apricot (skin)', 'Bahama Yellow (gold)']
WHITE, BLACK, RED, GREEN, SKIN, GOLD = range(6)
hx = lambda hs: np.array([[int(h[i:i+2],16) for i in (1,3,5)] for h in hs], float)
d = np.load('bust_r.npz'); v, f, vc = d['v'], d['f'], d['c']; n = len(f)
fc = vc[f].mean(1); cen = v[f].mean(1); area = meshutil.face_areas(v, f)
Lab = colorspace.srgb_to_lab(fc); P = colorspace.srgb_to_lab(hx(PAL))
# k-means tone centres
rng = np.random.default_rng(3); K = 28
S = Lab[rng.choice(n, K, replace=False, p=area/area.sum())].copy()
samp = rng.choice(n, 300000, replace=False, p=area/area.sum()); X = Lab[samp]; A = area[samp]
for _ in range(40):
    g = ((X[:,None]-S[None])**2).sum(2).argmin(1)
    for q in range(K):
        m = g == q
        if m.any(): S[q] = (X[m]*A[m,None]).sum(0)/A[m].sum()
w = np.array([0.35, 1, 1])
# route by hue/chroma: Apricot (L80 a13 b14) is pale enough to sit next to the cream whites,
# so a plain nearest-colour match sends white highlights to skin
chroma = np.hypot(S[:,1], S[:,2]); hue = np.degrees(np.arctan2(S[:,2], S[:,1])) % 360; Ls = S[:,0]
near = (((S[:,None]-P[None])*w)**2).sum(2)
route = np.empty(K, int)
for q in range(K):
    c, h, L_ = chroma[q], hue[q], Ls[q]
    if c < 12:                    route[q] = WHITE if L_ >= 45 else BLACK
    elif L_ >= 82 and c < 25:     route[q] = WHITE
    elif 100 <= h <= 200 and c >= 15: route[q] = GREEN
    elif L_ < 30 and c < 25:      route[q] = BLACK
    elif 62 <= h <= 115 and c >= 58 and L_ >= 50: route[q] = GOLD      # real gold texture C 68-77; shaded cream / jasmine 47-52
    elif 62 <= h <= 115 and c < 58 and L_ >= 55: route[q] = WHITE      # cream / shaded white, not gold
    elif h < 45 and (c >= 55 or (c >= 40 and L_ < 45)): route[q] = RED
    # warm skin shading (hue 45-72, moderate chroma) is skin, not red: Tripo's semi-realistic faces carry
    # orange-brown cheek/jaw shadows that nearest-colour sent to Nuclear Red (red-blotched faces)
    # cream fabric shading (white sherwani in shadow) is nearly neutral in a*: skin has a* 16-31, cream 2-9
    elif S[q,1] < 12 and c < 30 and L_ >= 55: route[q] = WHITE
    elif 45 <= h < 72 and c < 70 and L_ >= 35 and S[q,1] >= 12: route[q] = SKIN
    else:
        cand = [SKIN, RED, GOLD, WHITE] if S[q,1] >= 12 else [RED, GOLD, WHITE]; route[q] = cand[int(np.argmin(near[q, cand]))]
for q in np.argsort(-np.bincount(g, weights=A, minlength=K)):
    rgb = colorspace.lab_to_srgb(S[q][None])[0] if hasattr(colorspace, 'lab_to_srgb') else None
    print('  tone L%5.1f a%6.1f b%6.1f (C%4.1f h%4.0f) %4.1f%%  -> %s' % (*S[q], chroma[q], hue[q], 100*A[g==q].sum()/A.sum(), NAMES[route[q]]))
feat = Lab*w; seed = S*w
cost = np.stack([np.linalg.norm(feat[:,None]-seed[route==s][None], axis=2).min(1) if (route==s).any() else np.full(n, 1e3) for s in range(6)], 1)
U = cost*area[:,None]
mesh = trimesh.Trimesh(v, f, process=False); ei, ej = mesh.face_adjacency.T
length = np.linalg.norm(v[mesh.face_adjacency_edges[:,0]] - v[mesh.face_adjacency_edges[:,1]], axis=1)
angle = np.degrees(mesh.face_adjacency_angles)
nb = [[] for _ in range(n)]
for a_, b_ in zip(ei, ej): nb[a_].append(b_); nb[b_].append(a_)
def comps(lab, ok):
    seen = np.zeros(n, bool)
    for st in np.nonzero(ok)[0]:
        if seen[st]: continue
        cur = lab[st]; comp = [st]; seen[st] = True; q = deque([st]); bnd = []
        while q:
            x = q.popleft()
            for y in nb[x]:
                if lab[y] == cur:
                    if not seen[y]: seen[y] = True; comp.append(y); q.append(y)
                else: bnd.append(lab[y])
        yield cur, np.array(comp), np.array(bnd, int)
def cut(weight):
    lab = cost.argmin(1)
    for it in range(3):
        changed = 0
        for alpha in range(6):
            li, lj = lab[ei], lab[ej]
            e00 = weight*(li!=lj); e01 = weight*(li!=alpha); e10 = weight*(lj!=alpha)
            edge = (e01 + e10 - e00)/2
            lin = U[:,alpha] - U[np.arange(n), lab]
            np.add.at(lin, ei, e10 - e00 - edge); np.add.at(lin, ej, e01 - e00 - edge)
            g_ = maxflow.Graph[float](n, len(ei)); g_.add_nodes(n); g_.add_edges(ei, ej, edge, edge)
            g_.add_grid_tedges(np.arange(n), np.maximum(lin,0), np.maximum(-lin,0)); g_.maxflow()
            new = np.where(g_.get_grid_segments(np.arange(n)), alpha, lab)
            changed += int((new != lab).sum()); lab = new
        if changed == 0: break
    return lab
base = 1.6*length*np.exp(-(angle/35)**2)
lab1 = cut(base)
# face zones from brow/lash strokes (dark islands bordered by skin), split by the largest height gap
pts = np.array([cen[c].mean(0) for cur, c, b in comps(lab1, lab1 == BLACK) if len(b) and area[c].sum() < 60 and (b == SKIN).mean() >= 0.6])
pts = pts[pts[:,2] > 0.33*v[:,2].max()]
FACE = np.zeros(n, bool)
if len(pts) >= 2:
    zs = np.sort(pts[:,2]); gap = np.argmax(np.diff(zs)); cutz = zs[gap] + 0.5*np.diff(zs)[gap]
    for P_ in (pts[pts[:,2] < cutz], pts[pts[:,2] >= cutz]):
        c = P_.mean(0); r = max(10.0, np.linalg.norm(P_ - c, axis=1).max() + 5.0); FACE |= np.linalg.norm(cen - c, axis=1) < r
        print('face zone centre %s r %.1f (%d strokes)' % (np.round(c, 1), r, len(P_)))
wgt = 3.2*length*np.exp(-(angle/35)**2); wgt[FACE[ei] & FACE[ej]] *= 0.3
lab = cut(wgt)
m1 = 0
for cur, comp, bnd in list(comps(lab, np.ones(n, bool))):
    if not len(bnd): continue
    if area[comp].sum() > (0.8 if FACE[comp].mean() > 0.5 else 3.0): continue
    cnt = np.bincount(bnd, minlength=6); k = int(cnt.argmax())
    if cnt[k] >= 0.7*len(bnd): lab[comp] = k; m1 += len(comp)
# underside: colour of the wall just above
fn = np.cross(v[f[:,1]]-v[f[:,0]], v[f[:,2]]-v[f[:,0]]); fn /= np.linalg.norm(fn, axis=1)[:,None] + 1e-12
capm = (cen[:,2] < 0.5) & (fn[:,2] < -0.9); wall = ~capm & (cen[:,2] < 3.0) & (np.abs(fn[:,2]) < 0.7)
from scipy.spatial import cKDTree
if capm.any() and wall.any():
    _, j = cKDTree(cen[wall][:, :2]).query(cen[capm][:, :2]); lab[capm] = lab[wall][j]
print('speckle %d faces' % m1)
# forehead shine: white islands that touch only skin -> skin (eye whites touch black, teeth touch red)
fixed = 0
for cur, comp, bnd in list(comps(lab, lab == WHITE)):
    if len(bnd) and area[comp].sum() < 40 and (bnd == SKIN).mean() >= 0.9:
        lab[comp] = SKIN; fixed += len(comp)
print('white-on-skin islands -> skin: %d faces' % fixed)
np.save('labels.npy', lab.astype(np.int32)); np.save('face_mask.npy', FACE)
pct = {PAL[i]: round(float(100*area[lab==i].sum()/area.sum()), 2) for i in range(6)}
json.dump({'palette': PAL, 'names': NAMES, 'area_percent': pct}, open('color.json','w'), indent=2)
print({NAMES[i]: pct[PAL[i]] for i in range(6)})
