"""Trim the groom's beard from its cheek edge, cleanly.
1. skin specks inside the beard (texture noise) are filled to black first;
2. the cheek edge = beard faces touching the LARGE skin region above them;
3. beard faces within T mm (geodesic) of that edge become skin;
4. the new edge is smoothed by majority vote so it is one clean line.
usage (in a print_X dir): python ../beard_trim.py T_MM [labels_in] [labels_out]"""
import sys, numpy as np, trimesh
from collections import deque
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import dijkstra, connected_components
sys.path.insert(0, '../../../scripts'); import meshutil
T = float(sys.argv[1]); LIN = sys.argv[2] if len(sys.argv) > 2 else 'labels.npy'; LOUT = sys.argv[3] if len(sys.argv) > 3 else 'labels_beard.npy'
WHITE, BLACK, RED, BLUE, SKIN, GOLD = range(6)
d = np.load('bust_r.npz'); v, f = d['v'], d['f']; lab = np.load(LIN).astype(np.int32).copy(); n = len(f)
cen = v[f].mean(1); area = meshutil.face_areas(v, f); FACE = np.load('face_mask.npy')
mesh = trimesh.Trimesh(v, f, process=False); ei, ej = mesh.face_adjacency.T
nb = [[] for _ in range(n)]
for a_, b_ in zip(ei, ej): nb[a_].append(b_); nb[b_].append(a_)
zone_z = cen[FACE][:,2]; groom_zone = FACE & (cen[:,2] > np.median(zone_z))
gc = cen[groom_zone & (lab == SKIN)].mean(0)
near = np.linalg.norm(cen - gc, axis=1) < 24
# 1. fill skin specks inside black near his face
filled = 0
seen = np.zeros(n, bool)
for st in np.nonzero(near & (lab == SKIN))[0]:
    if seen[st]: continue
    comp = [st]; seen[st] = True; q = deque([st]); bnd = []
    while q:
        x = q.popleft()
        for y in nb[x]:
            if lab[y] == SKIN:
                if not seen[y]: seen[y] = True; comp.append(y); q.append(y)
            else: bnd.append(lab[y])
    if bnd and area[comp].sum() < 4.0 and (np.array(bnd) == BLACK).mean() > 0.8:
        lab[comp] = BLACK; filled += len(comp)
# beard = black near his face, below his eye line, connected to his large face skin
cand = (lab == BLACK) & near & (cen[:,2] < gc[2] + 1.0)
# his large face-skin region (the biggest skin component in the groom zone)
sk = (lab == SKIN) & near
sel = np.nonzero(sk)[0]; idx = -np.ones(n, np.int64); idx[sel] = np.arange(len(sel))
m = sk[ei] & sk[ej]
nc, cl = connected_components(coo_matrix((np.ones(m.sum()), (idx[ei[m]], idx[ej[m]])), shape=(len(sel), len(sel))), directed=False)
big = np.bincount(cl, weights=area[sel]).argmax(); bigskin = np.zeros(n, bool); bigskin[sel[cl == big]] = True
# 2. cheek edge seeds: beard faces touching the big face skin ABOVE them
seed = np.zeros(n, bool)
for a_, b_ in ((ei, ej), (ej, ei)):
    k = cand[a_] & bigskin[b_] & (cen[b_, 2] > cen[a_, 2] + 0.02); seed[a_[k]] = True
bsel = np.nonzero(cand)[0]; bidx = -np.ones(n, np.int64); bidx[bsel] = np.arange(len(bsel))
mb = cand[ei] & cand[ej]
GB = coo_matrix((np.linalg.norm(cen[ei[mb]] - cen[ej[mb]], axis=1), (bidx[ei[mb]], bidx[ej[mb]])), shape=(len(bsel), len(bsel))).tocsr()
dt = dijkstra(GB, directed=False, indices=bidx[seed], min_only=True, limit=T + 1)
trim = np.zeros(n, bool); trim[bsel[dt < T]] = True
lab[trim] = SKIN
# 4. smooth the new edge: majority vote among skin/black near the trimmed band
band = np.zeros(n, bool); band[np.nonzero(trim)[0]] = True
for _ in range(3):
    band = band | np.isin(np.arange(n), np.concatenate([np.array(nb[i]) for i in np.nonzero(band)[0]])) if band.sum() < 300000 else band
zone = band & np.isin(lab, [SKIN, BLACK])
for _ in range(6):
    new = lab.copy()
    for i in np.nonzero(zone)[0]:
        nl = lab[nb[i]]; s_ = (nl == SKIN).sum(); b_ = (nl == BLACK).sum()
        if s_ > b_ and lab[i] == BLACK: new[i] = SKIN
        elif b_ > s_ and lab[i] == SKIN: new[i] = BLACK
    lab = new
print('filled %d speck faces; seeds %d; trimmed %.1f mm2 of beard %.1f mm2 (T = %.1f mm)' % (filled, seed.sum(), area[trim].sum(), area[cand].sum(), T))
np.save(LOUT, lab)
