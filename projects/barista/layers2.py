"""Per-layer filament use for a finished variant."""
from pathlib import Path
import sys, json
import numpy as np
ROOT = Path(__file__).resolve().parents[2]; JOB = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT/'scripts'))
import meshutil
LAYER = 0.2
name = sys.argv[1]
d = np.load(JOB/'mesh_tripo_fixed.npz'); v, f = d['v'], d['f']
key = name.replace('barista_150mm','x').strip('_')
lab = np.load(JOB/('labels_%s.npy' % key)); cfg = json.loads((JOB/(name+'.json')).read_text())
PAL, NAMES = cfg['palette'], cfg['names']
K = len(PAL); area = meshutil.face_areas(v, f)
zmin = v[f][:,:,2].min(1); zmax = v[f][:,:,2].max(1)
nL = int(np.ceil(v[:,2].max()/LAYER)); use = np.zeros((nL, K), float)
for i in range(K):
    m = lab == i
    lo = np.floor(zmin[m]/LAYER).astype(int); hi = np.ceil(zmax[m]/LAYER).astype(int)
    for l, h, aa in zip(lo, hi, area[m]):
        use[max(l,0):min(max(h,l+1), nL), i] += aa
print('%s -- %d filaments' % (name, K))
rng = {}
for i in range(K):
    nz = np.nonzero(use[:,i] > 0.02*use[:,i].max())[0]
    rng[i] = (nz[0]*LAYER, (nz[-1]+1)*LAYER)
    print('  %-13s %-8s %7.1f .. %-7.1f mm' % (NAMES[i], PAL[i], *rng[i]))
cnt = (use > 0).sum(1)
print('  max filaments in one layer: %d' % cnt.max())
print('  pairs that never share a layer:')
any_ = False
for i in range(K):
    for j in range(i+1, K):
        if not ((use[:,i] > 0) & (use[:,j] > 0)).any():
            gap = (min(rng[i][0], rng[j][0]), max(rng[i][1], rng[j][1]))
            swap = rng[i][1] if rng[i][0] < rng[j][0] else rng[j][1]
            lo2 = rng[j][0] if rng[i][0] < rng[j][0] else rng[i][0]
            print('    %s + %s  -> one toolhead, swap anywhere in %.1f .. %.1f mm'
                  % (NAMES[i], NAMES[j], swap, lo2)); any_ = True
if not any_: print('    none')
