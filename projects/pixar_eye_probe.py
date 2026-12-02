import sys, json, numpy as np
from collections import deque
sys.path.insert(0, '../../../scripts'); import meshutil, colorspace
d = np.load('bust_r.npz'); v, f, vc = d['v'], d['f'], d['c']; lab = np.load('labels.npy')
pal = json.load(open('color.json'))['palette']; idx = {h: i for i, h in enumerate(pal)}
W, K, R, S, G = idx['#F1ECE1'], idx['#0E0E10'], idx['#BB1E10'], idx['#DEA485'], idx['#FFCC33']
n = len(f); cen = v[f].mean(1); area = meshutil.face_areas(v, f)
fn = np.cross(v[f[:,1]]-v[f[:,0]], v[f[:,2]]-v[f[:,0]]); fn /= np.linalg.norm(fn, axis=1)[:,None]+1e-12
e = np.concatenate([f[:,[0,1]], f[:,[1,2]], f[:,[2,0]]]); key = np.sort(e, 1); fid = np.tile(np.arange(n), 3)
o = np.lexsort((key[:,1], key[:,0])); k2 = key[o]; same = (k2[1:] == k2[:-1]).all(1)
a_, b_ = fid[o][:-1][same], fid[o][1:][same]
nb = [[] for _ in range(n)]
for p, q in zip(a_, b_): nb[p].append(q); nb[q].append(p)
H = v[:,2].max()
seen = np.zeros(n, bool); rows = []
for st in np.nonzero((lab == W) & (cen[:,2] > 0.55*H))[0]:
    if seen[st]: continue
    comp = [st]; seen[st] = True; dq = deque([st]); bnd = []
    while dq:
        x = dq.popleft()
        for y in nb[x]:
            if lab[y] == W:
                if not seen[y]: seen[y] = True; comp.append(y); dq.append(y)
            else: bnd.append(lab[y])
    comp = np.array(comp); ar = area[comp].sum()
    if ar < 0.5 or ar > 120: continue
    bnd = np.array(bnd); kb = (bnd == K).mean() if len(bnd) else 0
    rows.append((ar, kb, *cen[comp].mean(0), fn[comp,1].mean(), len(comp)))
rows.sort(key=lambda r: -r[4])
for r in rows[:25]: print('area %6.1f  black-border %.2f  at x %6.1f y %6.1f z %6.1f  fn_y %.2f  n %d' % r)
