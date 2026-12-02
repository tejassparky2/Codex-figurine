"""Quantise the user's own couple bust (regen/v5_user, 'ponytail' turban tail) to the six spools the full couple uses.
Tones measured on THIS texture (measure.py). Creams split from golds on b* (~40 vs ~80);
Tripo paints skin saturated orange (#F08F33), routed to Apricot Skin."""
import sys, json, numpy as np, maxflow, trimesh
from collections import deque
sys.path.insert(0, '../../../scripts'); import mesh3mf, meshutil, colorspace
PAL   = ['#F4F2ED', '#3B281D', '#B5212B', '#1E3A9E', '#E8A87C', '#D4A72C']
NAMES = ['white', 'dark brown', 'red', 'blue', 'apricot skin', 'gold']
WHITE, DARK, RED, BLUE, SKIN, GOLD = range(6)
TONES = [('#700D0E', RED), ('#6B0C0D', RED), ('#770E10', RED), ('#620B0B', RED), ('#580A0A', RED), ('#480E0B', RED),
         ('#EECF8E', WHITE), ('#F6DC9D', WHITE), ('#E7C380', WHITE), ('#D4AF70', WHITE),
         ('#D79E3D', GOLD), ('#E4B24C', GOLD), ('#C78A3A', GOLD), ('#DCAB5B', GOLD),
         ('#DE9055', SKIN), ('#C07741', SKIN),
         ('#231104', DARK), ('#3B1F1A', DARK), ('#5B351A', DARK),
         ('#10176E', BLUE), ('#C8323A', RED)]
d = np.load('bust_r.npz'); v, f, vc = d['v'], d['f'], d['c']
n = len(f); fc = vc[f].mean(1); cen = v[f].mean(1)
hx = lambda hs: np.array([[int(h[i:i+2],16) for i in (1,3,5)] for h in hs], float)
feat = colorspace.srgb_to_lab(fc)*[.5,1,1]
seed = colorspace.srgb_to_lab(hx([t[0] for t in TONES]))*[.5,1,1]; route = np.array([t[1] for t in TONES])
cost = np.stack([np.linalg.norm(feat[:,None]-seed[route==s][None], axis=2).min(1) for s in range(6)], 1)
area = meshutil.face_areas(v, f); U = cost*area[:,None]
mesh = trimesh.Trimesh(v, f, process=False)
ei, ej = mesh.face_adjacency.T
length = np.linalg.norm(v[mesh.face_adjacency_edges[:,0]] - v[mesh.face_adjacency_edges[:,1]], axis=1)
angle = np.degrees(mesh.face_adjacency_angles)
weight = 1.4*length*np.exp(-(angle/35)**2)            # lighter smoothing than the 150 mm couple: faces are bigger here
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
nb = [[] for _ in range(n)]
for a, b in zip(ei, ej): nb[a].append(b); nb[b].append(a)
seen = np.zeros(n, bool); moved = 0
for st in np.argsort(area):
    if seen[st]: continue
    cur = lab[st]; comp = [st]; seen[st] = True; q = deque([st]); bnd = []
    while q:
        x = q.popleft()
        for y in nb[x]:
            if lab[y] == cur:
                if not seen[y]: seen[y] = True; comp.append(y); q.append(y)
            else: bnd.append(lab[y])
    if not bnd or area[comp].sum() > 1.5: continue      # keep lash lines and brows (thin, but > 1.5 mm2)
    cnt = np.bincount(bnd, minlength=6); k = int(cnt.argmax())
    if cnt[k] >= 0.7*len(bnd): lab[comp] = k; moved += len(comp)
print('speckle moved %d faces' % moved)
np.save('labels.npy', lab.astype(np.int32))
pct = {PAL[i]: round(float(100*area[lab==i].sum()/area.sum()), 2) for i in range(6)}
json.dump({'palette': PAL, 'names': NAMES, 'area_percent': pct}, open('color.json','w'), indent=2)
for i in range(6): print('  %-13s %s %5.2f%%' % (NAMES[i], PAL[i], pct[PAL[i]]))
