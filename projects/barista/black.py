"""SUPERSEDED by variants.py (2026-11-17): this predates the black-straps decision and maps tan to brown.
Running it overwrites barista_150mm_black*.3mf with the wrong straps. Use variants.py.

The black-haired variant, so the customer can choose.

Silver does two unrelated jobs on this model and they are cleanly separated in
height: hair, brows and moustache sit above z 117, the steel milk jug between
z 66 and 90, and 0.08% of strays sit low down. Turning "the hair" black
therefore means recolouring the head band only -- the jug stays steel.

Hair joins the jeans' black rather than taking a seventh slot, and that changes
the printing arithmetic for the better. In the silver build, black (9-67 mm)
and skin (70-142 mm) were the one pair that never shared a layer, so they could
share a toolhead behind an M600. Here black also occupies 117-150 mm, so that
pair is gone -- but merging tan into the apron and the jug into white leaves
exactly four filaments and NO filament change at all.
"""
from pathlib import Path
import sys, json
import numpy as np
ROOT = Path(__file__).resolve().parents[2]; JOB = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT/'scripts'))
import mesh3mf, meshutil

Z_HAIR = 117.0
d = np.load(JOB/'mesh_tripo_fixed.npz'); v, f = d['v'], d['f']
area = meshutil.face_areas(v, f); cen = v[f].mean(1)
base = np.load(JOB/'labels.npy')          # 0 white 1 dark 2 tan 3 black 4 skin 5 silver

# --- full palette: six filaments, black hair, steel jug -------------------
lab = base.copy()
head_silver = (lab == 5) & (cen[:,2] > Z_HAIR)
lab[head_silver] = 3                                   # hair/brows/moustache -> black
stray = (lab == 5) & (cen[:,2] < 60)
lab[stray] = 0                                         # 0.08% of flecks low down -> white
PAL   = ['#F4F2ED','#3B281D','#A0683C','#1C1C1C','#E8A87C','#A5AAAE']
NAMES = ['white','dark brown','tan','black','apricot skin','silver']
mesh3mf.write_colorgroup_3mf(JOB/'barista_150mm_black.3mf', v, f, lab.astype(np.int32), PAL,
                             name='Barista, black hair, 6 filaments, 150mm')
mesh3mf.write_obj_mtl(JOB/'barista_150mm_black.obj', v, f, lab.astype(np.int32), PAL)
np.save(JOB/'labels_black.npy', lab.astype(np.int32))
print('black hair, 6 filaments:')
for i in range(6):
    m = lab == i
    if not m.any(): continue
    z = v[f[m]][:,:,2]
    print('  %-13s %-8s %5.2f%%  z %6.1f..%-6.1f' % (NAMES[i], PAL[i],
          100*area[m].sum()/area.sum(), z.min(), z.max()), flush=True)

# --- the U1 cut: tan into the apron, jug into white -----------------------
u = lab.copy()
u[u == 2] = 1                                          # tan -> dark brown
u[u == 5] = 0                                          # steel jug -> white
u = np.array([{0:0,1:1,3:2,4:3}[x] for x in u], np.int32)
UPAL   = ['#F4F2ED','#3B281D','#1C1C1C','#E8A87C']
UNAMES = ['white','dark brown','black','apricot skin']
mesh3mf.write_colorgroup_3mf(JOB/'barista_150mm_black_u1.3mf', v, f, u, UPAL,
                             name='Barista, black hair, 4 filaments, no filament change, 150mm')
mesh3mf.write_obj_mtl(JOB/'barista_150mm_black_u1.obj', v, f, u, UPAL)
np.save(JOB/'labels_black_u1.npy', u)
print('\nblack hair, 4 filaments (U1, no M600):')
for i in range(4):
    m = u == i
    print('  %-13s %-8s %5.2f%%' % (UNAMES[i], UPAL[i], 100*area[m].sum()/area.sum()), flush=True)
json.dump({'palette': PAL, 'names': NAMES,
           'area_percent': {PAL[i]: round(100*area[lab==i].sum()/area.sum(),2) for i in range(6)}},
          open(JOB/'black.json','w'), indent=2)
json.dump({'palette': UPAL, 'names': UNAMES, 'm600_mm': None,
           'toolheads': {'1':'white','2':'dark brown','3':'black','4':'apricot skin'},
           'area_percent': {UPAL[i]: round(100*area[u==i].sum()/area.sum(),2) for i in range(4)}},
          open(JOB/'black_u1.json','w'), indent=2)
