"""Stubble = dense dark dots on skin. Map the local fraction of dark vertices over the groom's head.
usage: beard_density.py <print_dir> <Ldark> <iters> <thresh>"""
import sys, json, numpy as np
from scipy.sparse import coo_matrix, diags
sys.path.insert(0, '../../scripts'); import colorspace, mesh3mf
D, Ld, it, th = sys.argv[1], float(sys.argv[2]), int(sys.argv[3]), float(sys.argv[4])
d = np.load(f'{D}/bust_r.npz'); v, f, c = d['v'], d['f'], d['c']; lab = np.load(f'{D}/labels.npy')
nv = len(v); L = colorspace.srgb_to_lab(c.astype(float))[:, 0]
e = np.concatenate([f[:, [0,1]], f[:, [1,2]], f[:, [2,0]]])
A = coo_matrix((np.ones(len(e)), (e[:,0], e[:,1])), shape=(nv, nv)).tocsr(); A = ((A + A.T) > 0).astype(float)
W = diags(1/np.asarray(A.sum(1)).ravel()) @ A
x = (L < Ld).astype(float)
for _ in range(it): x = 0.5*x + 0.5*(W @ x)
fd = x[f].mean(1); cen = v[f].mean(1)
skin = lab == 4
head = skin & (cen[:,2] > 50) & (cen[:,2] < 85)
print('skin head faces', head.sum(), 'density pct 50/75/90/97', np.percentile(fd[head], [50,75,90,97]).round(3))
np.save(f'{D}/stubble_density.npy', fd.astype(np.float32))
out = lab.copy(); out[head & (fd > th)] = 6
pal = json.load(open(f'{D}/color.json'))['palette'] + ['#FF00FF']
mesh3mf.write_colorgroup_3mf(f'{D}/beard_diag.3mf', v, f, out, pal)
