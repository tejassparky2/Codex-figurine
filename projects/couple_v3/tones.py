"""Sample colour for the joined mesh from BOTH sources, then measure its tones.

The previous build took colour from the bust's texture above the cut and from
the body's fixed six-slot labels below it; where those disagreed the cut line
showed as a hard break. Here both sources are textures, so each face simply
takes the colour of whichever source surface is nearer -- the bust wins above
the cut because the body is gone there, the body wins below, and the handover
is continuous because both describe the same garment.
"""
from pathlib import Path
import sys, json
import numpy as np
from scipy.spatial import cKDTree
JOB = Path(__file__).resolve().parent
sys.path.insert(0, str(JOB.parents[1]/'scripts'))
sys.path.insert(0, str(JOB))
import meshutil
from colorspace import srgb_to_lab

a = np.load(JOB/'joined_repaired.npz'); v, f = a['vertices'], a['triangles']
s = 150.0/np.ptp(v[:,2]); v = v*s
v[:,2] -= v[:,2].min(); v[:,:2] -= (v[:,:2].min(0)+v[:,:2].max(0))/2
src = np.load(JOB/'conformed.npz')
hv, hc = src['head_v']*s, src['head_c']
bv, bc = src['body_v']*s, src['body_c']
for arr in (hv, bv):
    arr[:,2] -= (src['body_v']*s)[:,2].min()
c = v[f].mean(1)
dh, jh = cKDTree(hv).query(c)
db, jb = cKDTree(bv).query(c)
use_head = dh < db
col = np.where(use_head[:,None], hc[jh], bc[jb])
print('faces %d: %.1f%% coloured from the bust, %.1f%% from the body'
      % (len(f), 100*use_head.mean(), 100*(~use_head).mean()), flush=True)
print('nearest-source distance: median %.3f mm  p99 %.3f mm'
      % (np.median(np.minimum(dh, db)), np.quantile(np.minimum(dh, db), .99)), flush=True)
np.savez_compressed(JOB/'facecolor.npz', v=v, f=f, col=col)

area = meshutil.face_areas(v, f)
lab = srgb_to_lab(col)
rng = np.random.default_rng(5); K = 12
C = lab[rng.choice(len(lab), K, replace=False, p=area/area.sum())].copy()
for _ in range(70):
    g = ((lab[:,None,:]-C[None])**2).sum(2).argmin(1)
    for k in range(K):
        m = g == k
        if m.any(): C[k] = (lab[m]*area[m,None]).sum(0)/area[m].sum()
g = ((lab[:,None,:]-C[None])**2).sum(2).argmin(1)
print('\nmeasured tones (area-weighted):', flush=True)
rows = sorted(range(K), key=lambda k: -area[g==k].sum())
for k in rows:
    m = g == k
    rgb = (col[m]*area[m,None]).sum(0)/area[m].sum()
    print('   #%02X%02X%02X  L %5.1f a %6.1f b %6.1f   %5.1f%%'
          % (int(rgb[0]), int(rgb[1]), int(rgb[2]), C[k,0], C[k,1], C[k,2],
             100*area[m].sum()/area.sum()), flush=True)
