"""Cluster the HEAD region only, and say where each tone lives, so face and
cream can be told apart instead of sharing one gathering tone."""
from pathlib import Path
import sys, numpy as np
JOB = Path(__file__).resolve().parent
sys.path.insert(0, 'scripts'); sys.path.insert(0, str(JOB))
from colorspace import srgb_to_lab
from cutfield import r as rfield
a = np.load(JOB/'conformed.npz')
v, f, col = a['tripo_v'], a['tripo_f'], a['tripo_c']
c = v[f].mean(1)
m = rfield(c) > 3.0
tri = v[f][m]
area = 0.5*np.linalg.norm(np.cross(tri[:,1]-tri[:,0], tri[:,2]-tri[:,0]), axis=1)
fc = col[f].mean(1)[m]; cc = c[m]
lab = srgb_to_lab(fc)
rng = np.random.default_rng(3); K = 14
C = lab[rng.choice(len(lab), K, replace=False, p=area/area.sum())].copy()
for _ in range(80):
    g = ((lab[:,None,:]-C[None])**2).sum(2).argmin(1)
    for k in range(K):
        s = g == k
        if s.any(): C[k] = (lab[s]*area[s,None]).sum(0)/area[s].sum()
g = ((lab[:,None,:]-C[None])**2).sum(2).argmin(1)
split = 4.62
print('head-region tones (groom x<%.2f, bride x>=%.2f):' % (split, split))
rows = sorted(range(K), key=lambda k: -area[g==k].sum())
for k in rows:
    s = g == k
    rgb = (fc[s]*area[s,None]).sum(0)/area[s].sum()
    P = cc[s]; w = area[s]
    frac_bride = 100*w[P[:,0] >= split].sum()/w.sum()
    print('  #%02X%02X%02X  L %5.1f a %5.1f b %5.1f  %5.1f%% of head   bride %4.0f%%  z %5.1f..%5.1f'
          % (int(rgb[0]),int(rgb[1]),int(rgb[2]), C[k,0], C[k,1], C[k,2],
             100*area[s].sum()/area.sum(), frac_bride, P[:,2].min(), P[:,2].max()))
