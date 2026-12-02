"""Fold small dark-brown islands that are not features into their neighbours.
Brows and lash lines are dark islands bordered by skin (kept); the streaks in the
crease between the bride's saree, blouse and chest are dark islands bordered by
blue/white/gold/skin mixes -- texture shadow, not hair."""
import numpy as np, trimesh, json, sys
from collections import deque
sys.path.insert(0, '../../../scripts'); import mesh3mf, meshutil
WHITE, DARK, RED, BLUE, SKIN, GOLD = range(6)
d = np.load('bust_r.npz'); v, f = d['v'], d['f']; lab = np.load('labels.npy').astype(np.int32)
area = meshutil.face_areas(v, f); n = len(f)
ei, ej = trimesh.Trimesh(v, f, process=False).face_adjacency.T
nb = [[] for _ in range(n)]
for a, b in zip(ei, ej): nb[a].append(b); nb[b].append(a)
seen = np.zeros(n, bool); moved = kept = 0
for st in np.nonzero(lab == DARK)[0]:
    if seen[st]: continue
    comp = [st]; seen[st] = True; q = deque([st]); bnd = []
    while q:
        x = q.popleft()
        for y in nb[x]:
            if lab[y] == DARK:
                if not seen[y]: seen[y] = True; comp.append(y); q.append(y)
            else: bnd.append(lab[y])
    A = area[comp].sum()
    if not bnd or A > 60: continue
    cnt = np.bincount(bnd, minlength=6)
    if cnt[SKIN] >= 0.6*len(bnd): kept += 1; continue           # brow / lash / beard edge
    k = int(np.argmax(np.where(np.arange(6) == DARK, -1, cnt)))
    lab[comp] = k; moved += len(comp)
print('moved %d dark faces, kept %d skin-bordered features' % (moved, kept))
np.save('labels.npy', lab)
PAL = json.load(open('color.json'))['palette']
pct = {PAL[i]: round(float(100*area[lab==i].sum()/area.sum()), 2) for i in range(6)}
C = json.load(open('color.json')); C['area_percent'] = pct; json.dump(C, open('color.json','w'), indent=2); print(pct)
mesh3mf.write_colorgroup_3mf('output/couple_bust_120mm.3mf', v, f, lab, PAL, name='Wedding couple bust (Tripo H3.0 from 4 ChatGPT views), 6 filaments, 120mm')
mesh3mf.write_obj_mtl('output/couple_bust_120mm.obj', v, f, lab, PAL)
