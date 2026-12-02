"""Second colour pass for the couple bust (user: "please fix the colors").
1. stronger graph-cut smoothing everywhere (ragged collar / beard / necklace edges),
   but only a third as strong inside the two faces, which are located from the
   brow + lash strokes (dark islands bordered by skin) of the first pass;
2. speckle clean, 3 mm2 outside faces, 0.8 mm2 inside;
3. dark islands that are not bordered by skin -> neighbour (texture shadow in creases);
4. skin islands inside hair/jewellery (the bride's headband) -> gold."""
import sys, json, numpy as np, maxflow, trimesh
from collections import deque
sys.path.insert(0, '../../../scripts'); import mesh3mf, meshutil, colorspace
exec(open('color.py').read().split("d = np.load('bust_r.npz')")[0].split("import sys")[1].join(['import sys','']) if False else '')
PAL   = ['#F4F2ED', '#3B281D', '#B5212B', '#1E3A9E', '#E8A87C', '#D4A72C']
WHITE, DARK, RED, BLUE, SKIN, GOLD = range(6)
src = open('color.py').read(); TONES = eval(src.split('TONES = ')[1].split('\nd = ')[0])
d = np.load('bust_r.npz'); v, f, vc = d['v'], d['f'], d['c']; n = len(f)
fc = vc[f].mean(1); cen = v[f].mean(1); area = meshutil.face_areas(v, f)
hx = lambda hs: np.array([[int(h[i:i+2],16) for i in (1,3,5)] for h in hs], float)
feat = colorspace.srgb_to_lab(fc)*[.5,1,1]
seed = colorspace.srgb_to_lab(hx([t[0] for t in TONES]))*[.5,1,1]; route = np.array([t[1] for t in TONES])
cost = np.stack([np.linalg.norm(feat[:,None]-seed[route==s][None], axis=2).min(1) for s in range(6)], 1)
mesh = trimesh.Trimesh(v, f, process=False); ei, ej = mesh.face_adjacency.T
nb = [[] for _ in range(n)]
for a, b in zip(ei, ej): nb[a].append(b); nb[b].append(a)
def comps(lab, ok):
    seen = np.zeros(n, bool)
    for st in np.nonzero(ok(lab))[0]:
        if seen[st]: continue
        cur = lab[st]; comp = [st]; seen[st] = True; q = deque([st]); bnd = []
        while q:
            x = q.popleft()
            for y in nb[x]:
                if lab[y] == cur:
                    if not seen[y]: seen[y] = True; comp.append(y); q.append(y)
                else: bnd.append(lab[y])
        yield cur, np.array(comp), np.array(bnd, int)
# faces: brow/lash strokes from pass 1 = dark islands < 60 mm2 bordered >= 60% by skin
lab1 = np.load('labels_pass1.npy') if __import__('os').path.exists('labels_pass1.npy') else np.load('labels.npy')
pts = []
for cur, comp, bnd in comps(lab1, lambda l: l == DARK):
    if len(bnd) and area[comp].sum() < 60 and (bnd == SKIN).mean() >= 0.6: pts.append(cen[comp].mean(0))
pts = np.array(pts); print('feature strokes:', len(pts))
# two faces, split at the largest height gap between strokes; drop strays near the base
pts = pts[pts[:,2] > 0.33*v[:,2].max()]
zs = np.sort(pts[:,2]); cut = zs[np.argmax(np.diff(zs))] + 0.5*np.max(np.diff(zs))
FACE = np.zeros(n, bool)
for name, P in (('lower face', pts[pts[:,2] < cut]), ('upper face', pts[pts[:,2] >= cut])):
    c = P.mean(0); r = max(10.0, np.linalg.norm(P - c, axis=1).max() + 5.0)
    FACE |= np.linalg.norm(cen - c, axis=1) < r
    print('%s: %d strokes, centre %s, radius %.1f' % (name, len(P), np.round(c, 1), r))
U = cost*area[:,None]
length = np.linalg.norm(v[mesh.face_adjacency_edges[:,0]] - v[mesh.face_adjacency_edges[:,1]], axis=1)
angle = np.degrees(mesh.face_adjacency_angles)
weight = 3.2*length*np.exp(-(angle/35)**2)
weight[FACE[ei] & FACE[ej]] *= 0.3
lab = cost.argmin(1)
for it in range(3):
    changed = 0
    for alpha in range(6):
        li, lj = lab[ei], lab[ej]
        e00 = weight*(li!=lj); e01 = weight*(li!=alpha); e10 = weight*(lj!=alpha)
        edge = (e01 + e10 - e00)/2
        lin = U[:,alpha] - U[np.arange(n), lab]
        np.add.at(lin, ei, e10 - e00 - edge); np.add.at(lin, ej, e01 - e00 - edge)
        g = maxflow.Graph[float](n, len(ei)); g.add_nodes(n); g.add_edges(ei, ej, edge, edge)
        g.add_grid_tedges(np.arange(n), np.maximum(lin,0), np.maximum(-lin,0)); g.maxflow()
        new = np.where(g.get_grid_segments(np.arange(n)), alpha, lab)
        changed += int((new != lab).sum()); lab = new
    print('pass %d changed %d' % (it+1, changed), flush=True)
    if changed == 0: break
m1 = m2 = m3 = 0
for cur, comp, bnd in list(comps(lab, lambda l: np.ones(n, bool))):
    if not len(bnd): continue
    A = area[comp].sum(); inface = FACE[comp].mean() > 0.5
    if A > (0.8 if inface else 3.0): continue
    cnt = np.bincount(bnd, minlength=6); k = int(cnt.argmax())
    if cnt[k] >= 0.7*len(bnd): lab[comp] = k; m1 += len(comp)
for cur, comp, bnd in list(comps(lab, lambda l: l == DARK)):
    if not len(bnd) or area[comp].sum() > 100: continue   # hair/beard regions are all >= 300 mm2
    if (bnd == SKIN).mean() >= 0.6: continue
    cnt = np.bincount(bnd, minlength=6); cnt[DARK] = -1; lab[comp] = int(cnt.argmax()); m2 += len(comp)
for cur, comp, bnd in list(comps(lab, lambda l: l == SKIN)):
    if not len(bnd) or area[comp].sum() > 150: continue
    share = np.isin(bnd, [DARK, GOLD]).mean()
    if share >= 0.85 and (bnd == GOLD).mean() >= 0.08: lab[comp] = GOLD; m3 += len(comp)
print('speckle %d, dark shadow islands %d, skin-in-hair -> gold %d faces' % (m1, m2, m3))
np.save('labels.npy', lab.astype(np.int32)); np.save('face_mask.npy', FACE)
pct = {PAL[i]: round(float(100*area[lab==i].sum()/area.sum()), 2) for i in range(6)}
C = json.load(open('color.json')); C['area_percent'] = pct; json.dump(C, open('color.json','w'), indent=2); print(pct)
mesh3mf.write_colorgroup_3mf('output/couple_bust_ponytail_120mm.3mf', v, f, lab.astype(np.int32), PAL, name='Wedding couple bust (user Tripo bust, turban tail), 6 filaments, 120mm')
mesh3mf.write_obj_mtl('output/couple_bust_ponytail_120mm.obj', v, f, lab.astype(np.int32), PAL)
