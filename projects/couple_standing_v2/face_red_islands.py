"""List / fix small red islands on the faces. Eye makeup (pink lids) routes to Nuclear Red and prints as red-rimmed eyes.
usage: face_red_islands.py list|fix [ids...]"""
import numpy as np, sys
from collections import deque
from scipy.spatial import cKDTree
d = np.load('bust_r.npz'); v, f = d['v'], d['f']; lab = np.load('labels.npy'); cen = v[f].mean(1)
area = np.linalg.norm(np.cross(v[f[:,1]]-v[f[:,0]], v[f[:,2]]-v[f[:,0]]), axis=1)/2
e = np.concatenate([f[:,[0,1]], f[:,[1,2]], f[:,[2,0]]]); key = np.sort(e,1); fid = np.tile(np.arange(len(f)),3)
o = np.lexsort((key[:,1], key[:,0])); k2 = key[o]; same = (k2[1:]==k2[:-1]).all(1)
nb = [[] for _ in range(len(f))]
for a_, b_ in zip(fid[o][:-1][same], fid[o][1:][same]): nb[a_].append(b_); nb[b_].append(a_)
WHITE, BLACK, RED, GREEN, SKIN, GOLD = range(6)
def comps(k):
    seen = np.zeros(len(f), bool)
    for st in np.nonzero(lab == k)[0]:
        if seen[st]: continue
        comp = [st]; seen[st] = True; q = deque([st]); bnd = []
        while q:
            x = q.popleft()
            for y in nb[x]:
                if lab[y] == k:
                    if not seen[y]: seen[y] = True; comp.append(y); q.append(y)
                else: bnd.append(lab[y])
        yield np.array(comp), np.array(bnd, int)
isl = []
for comp, bnd in comps(RED):
    if not len(bnd) or area[comp].sum() > 40: continue
    cnt = np.bincount(bnd, minlength=6)/len(bnd)
    if cnt[SKIN] < 0.4: continue
    isl.append((comp, cnt))
for i, (comp, cnt) in enumerate(isl):
    c = cen[comp].mean(0)
    print('%2d area %5.1f  centre %s  border skin %.2f black %.2f white %.2f gold %.2f' % (i, area[comp].sum(), np.round(c,1), cnt[SKIN], cnt[BLACK], cnt[WHITE], cnt[GOLD]))
if sys.argv[1] == 'fix':
    for i in map(int, sys.argv[2:]): lab[isl[i][0]] = SKIN
    np.save('labels.npy', lab); print('fixed', sys.argv[2:])
