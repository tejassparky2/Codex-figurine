"""Diagnostic/fix: Tripo paints the trimmed beard as stubble (dark dots on skin), so per-face
routing calls it skin. Smooth vertex lightness over the surface, then grow black from the
existing beard strokes (moustache/chin) into skin faces whose smoothed lightness is dark.
usage: beard_band.py <print_dir> <L_thresh> [diag|apply]"""
import sys, json, numpy as np
from scipy.sparse import coo_matrix, diags
from collections import deque
sys.path.insert(0, '../../scripts'); import colorspace, mesh3mf
D, T, mode = sys.argv[1], float(sys.argv[2]), sys.argv[3]
d = np.load(f'{D}/bust_r.npz'); v, f, c = d['v'], d['f'], d['c']; lab = np.load(f'{D}/labels.npy').copy()
SKIN, BLACK = 4, 1
nv = len(v); L = colorspace.srgb_to_lab(c.astype(float))[:, 0]
e = np.concatenate([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]])
A = coo_matrix((np.ones(len(e)), (e[:, 0], e[:, 1])), shape=(nv, nv)).tocsr(); A = ((A + A.T) > 0).astype(float)
W = diags(1/np.asarray(A.sum(1)).ravel()) @ A
Ls = L.copy()
for _ in range(int(sys.argv[4]) if len(sys.argv) > 4 else 25): Ls = 0.5*Ls + 0.5*(W @ Ls)
fL = Ls[f].mean(1); cen = v[f].mean(1)
# face adjacency via shared edges
key = np.sort(e, 1); fid = np.tile(np.arange(len(f)), 3)
o = np.lexsort((key[:, 1], key[:, 0])); k2 = key[o]; same = (k2[1:] == k2[:-1]).all(1)
fa, fb = fid[o][:-1][same], fid[o][1:][same]
nb = [[] for _ in range(len(f))]
for a_, b_ in zip(fa, fb): nb[a_].append(b_); nb[b_].append(a_)
cand = (lab == SKIN) & (fL < T)
# seeds: black faces touching candidate skin faces, in the groom's lower-face height band
seeds = [x for x in np.nonzero((lab == BLACK))[0] if any(cand[y] for y in nb[x])]
grow = np.zeros(len(f), bool); q = deque()
for s in seeds:
    for y in nb[s]:
        if cand[y] and not grow[y]: grow[y] = True; q.append(y)
while q:
    x = q.popleft()
    for y in nb[x]:
        if cand[y] and not grow[y]: grow[y] = True; q.append(y)
# keep only connected grown regions that are big enough to be beard (drop thin hair-border rims)
area = np.linalg.norm(np.cross(v[f[:,1]]-v[f[:,0]], v[f[:,2]]-v[f[:,0]]), axis=1)/2
print('grown faces', grow.sum(), 'area mm2 %.1f' % area[grow].sum())
seen = np.zeros(len(f), bool); keep = np.zeros(len(f), bool)
for st in np.nonzero(grow)[0]:
    if seen[st]: continue
    comp = [st]; seen[st] = True; qq = deque([st])
    while qq:
        x = qq.popleft()
        for y in nb[x]:
            if grow[y] and not seen[y]: seen[y] = True; comp.append(y); qq.append(y)
    comp = np.array(comp); a_ = area[comp].sum()
    cz = cen[comp, 2].mean()
    if a_ >= 100 and 50 < cz < 80:
        keep[comp] = True; print('  beard region %.1f mm2  centre %s' % (a_, np.round(cen[comp].mean(0), 1)))
out = lab.copy()
if mode == 'diag':
    out[keep] = 6; pal = json.load(open(f'{D}/color.json'))['palette'] + ['#FF00FF']
    mesh3mf.write_colorgroup_3mf(f'{D}/beard_diag.3mf', v, f, out, pal)
else:
    out[keep] = BLACK; np.save(f'{D}/labels_beard.npy', out.astype(np.int32)); print('saved', keep.sum())
