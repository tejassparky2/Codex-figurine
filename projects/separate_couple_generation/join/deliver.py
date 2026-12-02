"""Write the coloured couple as 3MF (colorgroup -- what the U1's Orca fork
imports with colour intact, EXP-036) and OBJ+MTL, then report per-layer
filament use for the four-toolhead question."""
from pathlib import Path
import sys, json
import numpy as np
ROOT = Path(__file__).resolve().parents[3]; J = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT/'scripts'))
import mesh3mf, meshutil
OUT = J.parent/'output'; OUT.mkdir(exist_ok=True)
d = np.load(J/'couple_fused.npz'); v, f = d['v'], d['f']
lab = np.load(J/'labels.npy').astype(np.int32); cfg = json.loads((J/'color.json').read_text())
PAL, NAMES = cfg['palette'], cfg['names']
name = 'couple_separate_joined_150mm'
mesh3mf.write_colorgroup_3mf(OUT/(name+'.3mf'), v, f, lab, PAL, name='Wedding couple, separately generated and joined, 6 filaments, 150mm')
mesh3mf.write_obj_mtl(OUT/(name+'.obj'), v, f, lab, PAL)
print('wrote', OUT/(name+'.3mf'), flush=True)
# per-layer use
LAYER = 0.2; area = meshutil.face_areas(v, f)
zmin = v[f][:,:,2].min(1); zmax = v[f][:,:,2].max(1)
nL = int(np.ceil(v[:,2].max()/LAYER)); use = np.zeros((nL, 6))
for i in range(6):
    m = lab == i
    lo = np.floor(zmin[m]/LAYER).astype(int); hi = np.ceil(zmax[m]/LAYER).astype(int)
    for l, h, a in zip(lo, hi, area[m]): use[max(l,0):min(max(h,l+1), nL), i] += a
live = use > 0
print('\nfilament       area     first..last mm')
for i in range(6):
    nz = np.nonzero(live[:,i])[0]
    print('  %-13s %5.2f%%   %6.1f .. %-6.1f' % (NAMES[i], 100*area[lab==i].sum()/area.sum(), nz[0]*LAYER, (nz[-1]+1)*LAYER))
cnt = live.sum(1)
print('\nlayers by number of live filaments:')
for k in range(1, 7):
    m = cnt == k
    if m.any(): print('  %d: %4d layers  (z %.1f .. %.1f)' % (k, m.sum(), np.nonzero(m)[0][0]*LAYER, (np.nonzero(m)[0][-1]+1)*LAYER))
pairs = [(NAMES[i], NAMES[j]) for i in range(6) for j in range(i+1, 6) if not (live[:,i] & live[:,j]).any()]
print('\npairs that never share a layer (could share a toolhead behind one M600):', pairs or 'none')
json.dump({'file': name, 'palette': PAL, 'names': NAMES,
           'max_live_per_layer': int(cnt.max()), 'layers_over_4': int((cnt > 4).sum()), 'disjoint_pairs': pairs},
          open(J/'deliver.json','w'), indent=2)
