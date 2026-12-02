"""Remove Tripo's striated patch from the bride's cheek -- properly this time.

The first attempt failed for two reasons, both fixed here:

  1. It ran on the JOINED mesh, where the patch is hemmed in by already-welded
     geometry, so smoothing collapsed it into a hard-edged plateau.  This runs
     on the bust, before the join.  The cheek sits at r > 3 and the conform band
     is r < 3, so the two never interact.
  2. It used a binary mask and a plain Laplacian.  A binary mask puts a crease
     at its edge, and a Laplacian shrinks whatever it touches -- together that
     is exactly how a noisy patch becomes a slab.  This uses a decaying halo so
     the correction fades out, and Taubin (lambda/mu) smoothing, which removes
     high frequencies without pulling the surface in.

Only skin is eligible: hair, gajra, turban folds and fabric are meant to be
rough and are never touched.
"""
from pathlib import Path
import sys, json
import numpy as np
JOB = Path(__file__).resolve().parent
sys.path.insert(0, 'scripts'); sys.path.insert(0, str(JOB))
from colorspace import srgb_to_lab
from cutfield import r as rfield

A_SKIN, ROUGH = 18.0, 0.055
HALO, DECAY = 7, 0.80
LAM, MU, PAIRS = 0.60, -0.63, 120

a = np.load(JOB/'conformed_raw.npz')
v, f, col = a['tripo_v'].copy(), a['tripo_f'], a['tripo_c']
lab = srgb_to_lab(col)
skin_v = (lab[:,1] > A_SKIN) & (lab[:,0] > 25) & (lab[:,0] < 85) & (rfield(v) > 2.0)
print('skin vertices in the head: %d' % skin_v.sum(), flush=True)

E = np.vstack([f[:,[0,1]], f[:,[1,2]], f[:,[2,0]]])
E = np.vstack([E, E[:,::-1]])
E = E[np.argsort(E[:,0], kind='stable')]
deg = np.bincount(E[:,0], minlength=len(v)).astype(float); deg[deg == 0] = 1

def nbr_mean(x):
    acc = np.zeros_like(x); np.add.at(acc, E[:,0], x[E[:,1]])
    return acc/deg[:, None] if x.ndim > 1 else acc/deg

tri = v[f]
n = np.cross(tri[:,1]-tri[:,0], tri[:,2]-tri[:,0])
n = n/np.maximum(np.linalg.norm(n, axis=1), 1e-12)[:,None]
vn = np.zeros_like(v); np.add.at(vn, f.ravel(), np.repeat(n, 3, axis=0))
vn /= np.maximum(np.linalg.norm(vn, axis=1), 1e-12)[:,None]
acc = np.zeros(len(v)); np.add.at(acc, E[:,0], (vn[E[:,0]]*vn[E[:,1]]).sum(1))
rough = 1.0 - acc/deg

core = skin_v & (rough > ROUGH)
print('rough-skin core: %d vertices' % core.sum(), flush=True)

# decaying halo instead of a hard edge
w = core.astype(float)
for _ in range(HALO):
    m = np.zeros(len(v)); np.maximum.at(m, E[:,0], w[E[:,1]])
    w = np.maximum(w, m*DECAY)
w *= skin_v                                    # never bleed into hair or fabric
print('weighted vertices: %d  (mean w %.3f)' % ((w > 0.01).sum(), w[w > 0.01].mean()), flush=True)

for _ in range(PAIRS):
    v += (LAM*w)[:,None]*(nbr_mean(v) - v)     # shrink
    v += (MU *w)[:,None]*(nbr_mean(v) - v)     # un-shrink
moved = np.linalg.norm(v - a['tripo_v'], axis=1)
print('moved: median %.4f  p95 %.4f  max %.4f mm' % (np.median(moved[w>0.01]), np.quantile(moved,.95), moved.max()), flush=True)
print('max move where w==0: %.6f mm' % moved[w <= 0].max(), flush=True)

tri = v[f]
n2 = np.cross(tri[:,1]-tri[:,0], tri[:,2]-tri[:,0])
n2 = n2/np.maximum(np.linalg.norm(n2, axis=1), 1e-12)[:,None]
vn2 = np.zeros_like(v); np.add.at(vn2, f.ravel(), np.repeat(n2, 3, axis=0))
vn2 /= np.maximum(np.linalg.norm(vn2, axis=1), 1e-12)[:,None]
acc = np.zeros(len(v)); np.add.at(acc, E[:,0], (vn2[E[:,0]]*vn2[E[:,1]]).sum(1))
r2 = 1.0 - acc/deg
print('roughness on the core: %.4f -> %.4f' % (rough[core].mean(), r2[core].mean()), flush=True)

np.savez_compressed(JOB/'conformed.npz', tripo_v=v, tripo_f=f, tripo_c=col,
                    body_v=a['body_v'], body_f=a['body_f'], body_labels=a['body_labels'])
(JOB/'cheek_fix.json').write_text(json.dumps({'a_skin':A_SKIN,'rough':ROUGH,'halo':HALO,
    'decay':DECAY,'lambda':LAM,'mu':MU,'pairs':PAIRS,'core_vertices':int(core.sum()),
    'max_move_mm':float(moved.max()),
    'core_roughness_before':float(rough[core].mean()),
    'core_roughness_after':float(r2[core].mean())}, indent=2))
print('saved conformed.npz (original kept as conformed_raw.npz)', flush=True)
