"""Smooth the noisy patch on the bride's cheek.

The pale stripe down her profile is not a colour fault: the flat-grey render
shows the same band as fine striations, so it is high-frequency noise in the
Tripo surface itself.  Quantising shading over a rough patch is what turns it
into a stripe.  Smoothing is therefore confined to skin that is rough -- hair,
gajra, turban folds and fabric are rough by design and are never touched, and
the boundary of the patch is pinned so nothing shifts outside it.
"""
from pathlib import Path
import sys, json
import numpy as np
from scipy.spatial import cKDTree
JOB = Path(__file__).resolve().parent
sys.path.insert(0, 'scripts'); sys.path.insert(0, str(JOB))
from colorspace import srgb_to_lab
from cutfield import r as rfield

A_SKIN, ROUGH, ITERS, STEP = 18.0, 0.055, 12, 0.6
a = np.load(JOB/'joined_repaired.npz'); v, f = a['vertices'].copy(), a['triangles']
b = np.load(JOB/'conformed.npz')
sv, sc = b['tripo_v'], b['tripo_c']

c = v[f].mean(1)
head = rfield(c) > 1.0
d, j = cKDTree(sv).query(c)
lab = srgb_to_lab(sc[j])
skin_face = head & (lab[:,1] > A_SKIN) & (lab[:,0] > 25) & (lab[:,0] < 85)
print('head faces %d, skin faces %d' % (head.sum(), skin_face.sum()), flush=True)

tri = v[f]
n = np.cross(tri[:,1]-tri[:,0], tri[:,2]-tri[:,0])
ln = np.linalg.norm(n, axis=1); n = n/np.maximum(ln, 1e-12)[:,None]
vn = np.zeros_like(v); np.add.at(vn, f.ravel(), np.repeat(n, 3, axis=0))
vn /= np.maximum(np.linalg.norm(vn, axis=1), 1e-12)[:,None]

E = np.vstack([f[:,[0,1]], f[:,[1,2]], f[:,[2,0]]])
E = np.vstack([E, E[:,::-1]])
E = E[np.argsort(E[:,0], kind='stable')]
starts = np.searchsorted(E[:,0], np.arange(len(v)+1))
deg = np.diff(starts).astype(float); deg[deg == 0] = 1
dot = (vn[E[:,0]]*vn[E[:,1]]).sum(1)
acc = np.zeros(len(v)); np.add.at(acc, E[:,0], dot)
rough = 1.0 - acc/deg
print('roughness: median %.4f  p90 %.4f  p99 %.4f' % (np.median(rough), np.quantile(rough,.9), np.quantile(rough,.99)), flush=True)

skin_v = np.zeros(len(v), bool); skin_v[f[skin_face].ravel()] = True
mask = skin_v & (rough > ROUGH)
for _ in range(2):                      # grow a little so the patch is covered
    acc = np.zeros(len(v)); np.add.at(acc, E[:,0], mask[E[:,1]].astype(float))
    mask = mask | (skin_v & (acc > 1.5))
print('smoothing %d vertices (%.2f%% of the model)' % (mask.sum(), 100*mask.mean()), flush=True)

vs = v.copy()
for _ in range(ITERS):
    acc = np.zeros_like(vs); np.add.at(acc, E[:,0], vs[E[:,1]])
    nb = acc/deg[:,None]
    vs = np.where(mask[:,None], vs + STEP*(nb - vs), vs)
moved = np.linalg.norm(vs - v, axis=1)
print('moved: median %.4f  p95 %.4f  max %.4f mm' % (np.median(moved[mask]), np.quantile(moved,.95), moved.max()), flush=True)
print('max move outside the mask: %.6f mm' % moved[~mask].max(), flush=True)
np.savez_compressed(JOB/'joined_smoothed.npz', vertices=vs, triangles=f)
(JOB/'smooth.json').write_text(json.dumps({'a_skin':A_SKIN,'roughness_threshold':ROUGH,
    'iterations':ITERS,'step':STEP,'vertices_smoothed':int(mask.sum()),
    'max_move_mm':float(moved.max())}, indent=2))
print('saved joined_smoothed.npz', flush=True)
