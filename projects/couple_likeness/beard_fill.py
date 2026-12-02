"""Fill the groom's trimmed beard solid black. Tripo paints it as stubble, which face-by-face routing calls skin.
Beard = skin faces with dense dark dots (stubble_density from beard_density.py) inside the groom's
lower face box, then holes closed and specks removed.
usage: beard_fill.py <print_dir> <zlo> <zhi> <xlo> <xhi> <thresh> diag|apply"""
import sys, json, numpy as np
from collections import deque
sys.path.insert(0, '../../scripts'); import mesh3mf
D = sys.argv[1]; zlo, zhi, xlo, xhi, th = map(float, sys.argv[2:7]); mode = sys.argv[7]
d = np.load(f'{D}/bust_r.npz'); v, f = d['v'], d['f']; lab = np.load(f'{D}/labels.npy').copy()
fd = np.load(f'{D}/stubble_density.npy'); cen = v[f].mean(1)
area = np.linalg.norm(np.cross(v[f[:,1]]-v[f[:,0]], v[f[:,2]]-v[f[:,0]]), axis=1)/2
SKIN, BLACK = 4, 1
box = (cen[:,0] > xlo) & (cen[:,0] < xhi) & (cen[:,2] > zlo) & (cen[:,2] < zhi)
new = box & (lab == SKIN) & (fd > th)
e = np.concatenate([f[:, [0,1]], f[:, [1,2]], f[:, [2,0]]]); key = np.sort(e, 1); fid = np.tile(np.arange(len(f)), 3)
o = np.lexsort((key[:,1], key[:,0])); k2 = key[o]; same = (k2[1:] == k2[:-1]).all(1)
fa, fb = fid[o][:-1][same], fid[o][1:][same]
nb = [[] for _ in range(len(f))]
for a_, b_ in zip(fa, fb): nb[a_].append(b_); nb[b_].append(a_)
out = lab.copy(); out[new] = BLACK
def comps(mask):
    seen = np.zeros(len(f), bool)
    for st in np.nonzero(mask)[0]:
        if seen[st]: continue
        comp = [st]; seen[st] = True; q = deque([st]); bnd = []
        while q:
            x = q.popleft()
            for y in nb[x]:
                if mask[y]:
                    if not seen[y]: seen[y] = True; comp.append(y); q.append(y)
                else: bnd.append(y)
        yield np.array(comp), np.array(bnd, int)
# close skin holes inside the beard, drop black specks the fill created
for comp, bnd in comps(box & (out == SKIN)):
    if area[comp].sum() < 6 and len(bnd) and (out[bnd] == BLACK).mean() > 0.6: out[comp] = BLACK
for comp, bnd in comps(box & (out == BLACK) & new):
    if area[comp].sum() < 3 and not (out[bnd] == BLACK).any(): out[comp] = SKIN
added = (out == BLACK) & (lab != BLACK)
print('%s beard added %.1f mm2' % (D, area[added].sum()))
if mode == 'diag':
    o2 = lab.copy(); o2[added] = 6; pal = json.load(open(f'{D}/color.json'))['palette'] + ['#FF00FF']
    mesh3mf.write_colorgroup_3mf(f'{D}/beard_diag.3mf', v, f, o2, pal)
else:
    np.save(f'{D}/labels_pre_beard.npy', lab); np.save(f'{D}/labels.npy', out.astype(np.int32)); print('labels.npy updated (previous kept in labels_pre_beard.npy)')
