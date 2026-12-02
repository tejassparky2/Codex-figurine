"""Paint brows, lids, lashes and lips explicitly, anchored on the eyes.

Detector-only passes kept failing in two opposite ways: loose thresholds merged
the brow into the hairline and smeared dark over the whole face, tight ones
dropped the brow and the lips entirely.  The fix is to stop asking a global
detector to find features and instead ANCHOR on each eye, then read the
texture's own brow and lash shape inside a small sphere around it.  The hairline
and the beard are outside that sphere, so they cannot contaminate it.

Eyes are located as the dark islands sitting on skin -- the lid line is the one
feature that survives every threshold -- and the two largest are taken as the
anchors, one per figure.
"""
from pathlib import Path
import sys, json
import numpy as np
from scipy.spatial import cKDTree
import scipy.sparse as sp
import scipy.sparse.csgraph as csg
JOB = Path(__file__).resolve().parent
sys.path.insert(0, 'scripts'); sys.path.insert(0, str(JOB))
import mesh3mf, meshutil
from colorspace import srgb_to_lab
from cutfield import r as rfield

DIFFUSE, EYE_R, PAINT_CONTRAST, DILATE = 26, 6.0, 2.5, 1
SKIN, DARK, RED = 4, 5, 0

t = mesh3mf.read_3mf(JOB/'output/couple_tripo_heads_joined_150mm.3mf')
ci = np.asarray(t.mesh.face_color_index, np.int32).copy()
a = np.load(JOB/'joined_repaired.npz'); v, f = a['vertices'], a['triangles']
b = np.load(JOB/'conformed.npz'); sv, sc = b['tripo_v'], b['tripo_c']
c = v[f].mean(1); head = rfield(c) > 3.0
_, j = cKDTree(sv).query(c); lab = srgb_to_lab(sc[j])
area = meshutil.face_areas(v, f)

hf = np.flatnonzero(head); sub = f[hf]
E = np.sort(np.vstack([sub[:,[0,1]], sub[:,[1,2]], sub[:,[2,0]]]), axis=1)
o = np.lexsort((E[:,1], E[:,0])); Es = E[o]; own = np.tile(np.arange(len(sub)),3)[o]
same = np.all(Es[1:] == Es[:-1], axis=1)
A = np.concatenate([own[:-1][same], own[1:][same]])
B = np.concatenate([own[1:][same], own[:-1][same]])
deg = np.bincount(A, minlength=len(sub)).astype(float); deg[deg==0] = 1
nbr = sp.csr_matrix((np.ones(len(A)), (A, B)), shape=(len(sub), len(sub)))
lh, ah, cur, ch = lab[hf], area[hf], ci[hf], c[hf]

sm = lh.copy()
for _ in range(DIFFUSE):
    acc = np.zeros_like(sm); np.add.at(acc, A, sm[B])
    sm = 0.35*sm + 0.65*(acc/deg[:,None])
dL = sm[:,0] - lh[:,0]; dA = lh[:,1] - sm[:,1]

# --- locate the eyes: dark islands on skin, not touching the hair mass -------
hair = cur == DARK
mask = (cur == SKIN) & (dL > 6.0)
idx = np.flatnonzero(mask)
n, lc = csg.connected_components(nbr[idx][:, idx], directed=False)
cands = []
for k in range(n):
    m = np.zeros(len(sub), bool); m[idx[lc == k]] = True
    aa = ah[m].sum()
    if aa < 0.2 or aa > 15: continue
    if (nbr.dot(m.astype(np.int8)) > 0)[hair].any(): continue
    cands.append((aa, (ch[m]*ah[m,None]).sum(0)/aa))
cands.sort(key=lambda r: -r[0])
eyes = [p for _, p in cands[:2]]
print('eye anchors found: %d' % len(eyes), flush=True)
for p in eyes: print('   x %7.2f  y %7.2f  z %7.2f' % tuple(p), flush=True)
assert len(eyes) == 2, 'expected one eye island per figure'

# --- paint inside a sphere around each eye ----------------------------------
near = np.zeros(len(sub), bool)
for p in eyes:
    near |= np.linalg.norm(ch - p, axis=1) < EYE_R
print('faces within %.0f mm of an eye: %d  (%.2f mm2)' % (EYE_R, near.sum(), ah[near].sum()), flush=True)

feat = near & (cur == SKIN) & (dL > PAINT_CONTRAST)
for _ in range(DILATE):
    feat = (feat | (nbr.dot(feat.astype(np.int8)) > 0)) & near & (cur == SKIN)
lips = (cur == SKIN) & (dA > 4.0) & (lh[:,0] > 35) & (dL <= PAINT_CONTRAST) & ~near
for _ in range(DILATE):
    lips = (lips | (nbr.dot(lips.astype(np.int8)) > 0)) & (cur == SKIN) & ~feat
print('  brows+lids -> dark: %6d faces %7.2f mm2' % (feat.sum(), ah[feat].sum()), flush=True)
print('  lips       -> red : %6d faces %7.2f mm2' % (lips.sum(), ah[lips].sum()), flush=True)

new = cur.copy(); new[feat] = DARK; new[lips] = RED
ci[hf] = new
pal = ['#931D1B','#123C9C','#D8A13B','#F0DCBC','#E9AC70','#211913']
vv = v.copy(); vv[:,0] = -vv[:,0]; ff = f[:, [0,2,1]]
vv[:,:2] -= (vv[:,:2].min(0)+vv[:,:2].max(0))/2; vv[:,2] -= vv[:,2].min()
rep = meshutil.topology_report(vv, ff); assert rep['body_count'] == 1 and rep['open_edges'] == 0, rep
dst = JOB/'output/couple_tripo_final_150mm.3mf'
mesh3mf.write_colorgroup_3mf(dst, vv, ff, ci, pal, name='Tripo heads joined, painted features, 150mm')
mesh3mf.write_obj_mtl(dst.with_suffix('.obj'), vv, ff, ci, pal)
(JOB/'face_features.json').write_text(json.dumps({'eye_anchors': [p.tolist() for p in eyes],
    'eye_radius_mm': EYE_R, 'paint_contrast': PAINT_CONTRAST, 'dilate': DILATE,
    'brow_mm2': float(ah[feat].sum()), 'lip_mm2': float(ah[lips].sum())}, indent=2))
print('\n%s %s' % (dst.name, rep), flush=True)
