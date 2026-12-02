"""Which filaments each 0.2 mm layer needs -- the U1 has four toolheads and this
model wants six, so the question is not 'can it print' but 'where do the swaps
go'. A filament whose layer range does not overlap another's can share a slot
with one M600; one that overlaps everything cannot.
"""
from pathlib import Path
import sys, json
import numpy as np
ROOT = Path(__file__).resolve().parents[2]; JOB = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT/'scripts'))
import meshutil
LAYER = 0.2
d = np.load(JOB/'mesh_tripo_fixed.npz'); v, f = d['v'], d['f']
lab = np.load(JOB/'labels.npy'); cfg = json.loads((JOB/'color.json').read_text())
PAL, NAMES = cfg['palette'], cfg['names']
area = meshutil.face_areas(v, f)
zmin = v[f][:,:,2].min(1); zmax = v[f][:,:,2].max(1)
nL = int(np.ceil(v[:,2].max()/LAYER))
use = np.zeros((nL, 6), float)
for i in range(6):
    m = lab == i
    lo = np.floor(zmin[m]/LAYER).astype(int); hi = np.ceil(zmax[m]/LAYER).astype(int)
    a = area[m]
    for l, h, aa in zip(lo, hi, a):
        use[max(l,0):min(max(h,l+1), nL), i] += aa
print('%-14s %-9s %8s %8s   %s' % ('filament','hex','first mm','last mm','layers'))
rng = {}
for i in range(6):
    nz = np.nonzero(use[:,i] > 0.02*use[:,i].max())[0]
    rng[i] = (nz[0]*LAYER, (nz[-1]+1)*LAYER, len(nz))
    print('%-14s %-9s %8.1f %8.1f   %d' % (NAMES[i], PAL[i], rng[i][0], rng[i][1], rng[i][2]))
print('\noverlap matrix (1 = these two are live in the same layer somewhere):')
print('      ' + ' '.join('%-6s' % n[:6] for n in NAMES))
ov = np.zeros((6,6), int)
for i in range(6):
    row = []
    for j in range(6):
        o = int(((use[:,i] > 0) & (use[:,j] > 0)).sum())
        ov[i,j] = o; row.append('%-6d' % o)
    print('%-6s' % NAMES[i][:6] + ' '.join(row))
print('\npairs that never share a layer -- these can share one toolhead:')
found = False
for i in range(6):
    for j in range(i+1, 6):
        if ov[i,j] == 0:
            print('  %s (%.1f-%.1f mm)  +  %s (%.1f-%.1f mm)   swap at %.1f mm'
                  % (NAMES[i], rng[i][0], rng[i][1], NAMES[j], rng[j][0], rng[j][1],
                     max(rng[i][1], rng[j][1]) if rng[i][0] > rng[j][0] else rng[i][1]))
            found = True
if not found: print('  none -- every pair overlaps somewhere')
print('\nlayers needing N filaments:')
cnt = (use > 0).sum(1)
for k in range(1, 7):
    n = int((cnt == k).sum())
    if n: print('  %d filaments: %4d layers (%.1f mm)  z %.1f..%.1f' % (
        k, n, n*LAYER, np.nonzero(cnt==k)[0][0]*LAYER, (np.nonzero(cnt==k)[0][-1]+1)*LAYER))
json.dump({'layer_mm': LAYER, 'ranges': {NAMES[i]: rng[i][:2] for i in range(6)},
           'overlap': ov.tolist()}, open(JOB/'layers.json','w'), indent=2)
