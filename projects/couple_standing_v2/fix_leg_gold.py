"""Full figure only: Tripo bled the saree's gold teardrops onto the groom's white churidar (legs).
Gold islands bordered only by white, below 40 mm, become white. Gold buttons sit higher on the sherwani."""
import numpy as np, sys
from collections import deque
d = np.load('bust_r.npz'); v, f = d['v'], d['f']; lab = np.load('labels.npy'); cen = v[f].mean(1)
area = np.linalg.norm(np.cross(v[f[:,1]]-v[f[:,0]], v[f[:,2]]-v[f[:,0]]), axis=1)/2
e = np.concatenate([f[:,[0,1]], f[:,[1,2]], f[:,[2,0]]]); key = np.sort(e,1); fid = np.tile(np.arange(len(f)),3)
o = np.lexsort((key[:,1], key[:,0])); k2 = key[o]; same = (k2[1:]==k2[:-1]).all(1)
nb = [[] for _ in range(len(f))]
for a_, b_ in zip(fid[o][:-1][same], fid[o][1:][same]): nb[a_].append(b_); nb[b_].append(a_)
WHITE, GOLD = 0, 5; seen = np.zeros(len(f), bool); n = 0
for st in np.nonzero((lab == GOLD) & (cen[:,2] < 40))[0]:
    if seen[st]: continue
    comp = [st]; seen[st] = True; q = deque([st]); bnd = []
    while q:
        x = q.popleft()
        for y in nb[x]:
            if lab[y] == GOLD:
                if not seen[y]: seen[y] = True; comp.append(y); q.append(y)
            else: bnd.append(lab[y])
    if len(bnd) and (np.array(bnd) == WHITE).mean() > 0.9 and area[comp].sum() < 40 and cen[comp,2].max() < 40:
        lab[comp] = WHITE; n += 1
np.save('labels.npy', lab); print('gold drops on legs cleared:', n)
