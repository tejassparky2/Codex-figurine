"""Facial features from the art, everything else from the clean Tripo-based labels.
Projecting the whole art (color3.py) baked its painted highlights into white
patches on the foreheads, so only the face zones are redrawn: Tripo's own brow /
lash strokes there are erased to skin, then dark (lash, brow) and red (lips)
are painted wherever the projected art shows them."""
import numpy as np, trimesh, json, sys
from collections import deque
sys.path.insert(0, '../../../scripts'); import mesh3mf, meshutil
from colorspace import srgb_to_lab
WHITE, DARK, RED, BLUE, SKIN, GOLD = range(6)
d = np.load('bust_photo.npz'); v, f, c, got = d['v'], d['f'], d['c'], d['got']
lab = np.load('labels.npy').astype(np.int32).copy(); FACE = np.load('face_mask.npy')
n = len(f); area = meshutil.face_areas(v, f)
fgot = got[f].all(1); L = srgb_to_lab(c[f].mean(1))
ei, ej = trimesh.Trimesh(v, f, process=False).face_adjacency.T
nb = [[] for _ in range(n)]
for a, b in zip(ei, ej): nb[a].append(b); nb[b].append(a)
def comps(mask):
    seen = np.zeros(n, bool)
    for st in np.nonzero(mask)[0]:
        if seen[st]: continue
        comp = [st]; seen[st] = True; q = deque([st])
        while q:
            x = q.popleft()
            for y in nb[x]:
                if mask[y] and not seen[y]: seen[y] = True; comp.append(y); q.append(y)
        yield np.array(comp)
# 1. erase Tripo's strokes (small dark islands) inside the faces
erased = 0
for comp in comps((lab == DARK) & FACE):
    if area[comp].sum() < 60: lab[comp] = SKIN; erased += len(comp)
# 2. redraw from the art, on skin only
cand = FACE & (lab == SKIN) & fgot
dark = cand & (L[:,0] < 40)
red = cand & ~dark & (L[:,1] > 32) & (L[:,0] < 62)
lab[dark] = DARK; lab[red] = RED
# 3. tidy: majority vote twice inside the redrawn area, then drop specks
for _ in range(2):
    new = lab.copy()
    for i in np.nonzero(cand)[0]:
        nbl = lab[nb[i]]; vals, cnt = np.unique(nbl, return_counts=True)
        if cnt.max() >= 2 and vals[cnt.argmax()] != lab[i] and cnt.max() > (nbl == lab[i]).sum(): new[i] = vals[cnt.argmax()]
    lab = np.where(cand, new, lab)
dropped = 0
for k, lim in ((DARK, 0.25), (RED, 0.4)):
    for comp in comps((lab == k) & cand):
        if area[comp].sum() < lim: lab[comp] = SKIN; dropped += len(comp)
print('erased %d Tripo stroke faces; painted dark %d, red %d; dropped %d specks' % (erased, (lab[cand] == DARK).sum(), (lab[cand] == RED).sum(), dropped))
for name, k in (('dark', DARK), ('red', RED)):
    for comp in comps((lab == k) & FACE & cand):
        A = area[comp].sum()
        if A > 0.5: print('   %s stroke %.2f mm2 at %s' % (name, A, np.round(v[f[comp]].reshape(-1,3).mean(0), 1)))
np.save('labels_face.npy', lab)
PAL = json.load(open('color.json'))['palette']
pct = {PAL[i]: round(float(100*area[lab==i].sum()/area.sum()), 2) for i in range(6)}
C = json.load(open('color.json')); C['area_percent'] = pct; json.dump(C, open('color_face.json','w'), indent=2); print(pct)
