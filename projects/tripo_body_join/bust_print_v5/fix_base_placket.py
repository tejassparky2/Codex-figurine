"""Two fixes on the ponytail bust:
1. the flat underside (z<0.5, facing down) takes the colour of the nearest side wall
   just above it -- Tripo painted it dark/red/skin, which would put stray colours in
   the first layers and show as a ragged edge;
2. the dark strip down the groom's sherwani front (a placket bordered only by white
   and gold, ~160 mm2) becomes white."""
import numpy as np, trimesh, json, sys
from collections import deque
from scipy.spatial import cKDTree
sys.path.insert(0, '../../../scripts'); import mesh3mf, meshutil
WHITE, DARK, RED, BLUE, SKIN, GOLD = range(6)
d = np.load('bust_r.npz'); v, f = d['v'], d['f']; lab = np.load('labels.npy').astype(np.int32); n = len(f)
cen = v[f].mean(1); area = meshutil.face_areas(v, f)
fn = np.cross(v[f[:,1]]-v[f[:,0]], v[f[:,2]]-v[f[:,0]]); fn /= np.linalg.norm(fn, axis=1)[:,None] + 1e-12
cap = (cen[:,2] < 0.5) & (fn[:,2] < -0.9)
wall = ~cap & (cen[:,2] < 3.0) & (np.abs(fn[:,2]) < 0.7)
_, j = cKDTree(cen[wall][:, :2]).query(cen[cap][:, :2]); lab[cap] = lab[wall][j]
print('underside: %d faces recoloured from the walls -> %s' % (cap.sum(), {k: int((lab[cap] == k).sum()) for k in range(6)}))
ei, ej = trimesh.Trimesh(v, f, process=False).face_adjacency.T
nb = [[] for _ in range(n)]
for a, b in zip(ei, ej): nb[a].append(b); nb[b].append(a)
seen = np.zeros(n, bool); fixed = 0
for st in np.nonzero(lab == DARK)[0]:
    if seen[st]: continue
    comp = [st]; seen[st] = True; q = deque([st]); bnd = []
    while q:
        x = q.popleft()
        for y in nb[x]:
            if lab[y] == DARK:
                if not seen[y]: seen[y] = True; comp.append(y); q.append(y)
            else: bnd.append(lab[y])
    bnd = np.array(bnd, int)
    if len(bnd) and area[comp].sum() < 400 and np.isin(bnd, [WHITE, GOLD]).mean() >= 0.95:
        lab[comp] = WHITE; fixed += len(comp)
print('placket: %d faces -> white' % fixed)
np.save('labels.npy', lab); C = json.load(open('color.json')); PAL = C['palette']
C['area_percent'] = {PAL[i]: round(float(100*area[lab==i].sum()/area.sum()), 2) for i in range(6)}; json.dump(C, open('color.json','w'), indent=2)
mesh3mf.write_colorgroup_3mf('output/couple_bust_ponytail_120mm.3mf', v, f, lab, PAL, name='Wedding couple bust (user Tripo bust, turban tail), 6 filaments, 120mm')
mesh3mf.write_obj_mtl('output/couple_bust_ponytail_120mm.obj', v, f, lab, PAL); print(C['area_percent'])
