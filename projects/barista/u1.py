"""The four-toolhead version.

layers.py settled what is possible: six filaments need five toolheads, because
only one pair -- blue (9-67 mm) and skin (70-142 mm) -- never shares a layer,
so only that pair can share a slot behind an M600. Reaching four means losing
one colour outright.

Of the two candidates, tan goes and silver stays. Tan is costume: the apron
straps, belt, rivets and the crema on the cup, and it merges into the apron's
own dark brown without inventing anything. Silver is the man: grey hair, grey
moustache, grey brows. Printing those white would change who he is, and the
likeness is the job.
"""
from pathlib import Path
import sys, json
import numpy as np
ROOT = Path(__file__).resolve().parents[2]; JOB = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT/'scripts'))
import mesh3mf, meshutil

d = np.load(JOB/'mesh_tripo_fixed.npz'); v, f = d['v'], d['f']
lab = np.load(JOB/'labels.npy').copy()
cfg = json.loads((JOB/'color.json').read_text())
# old slots: 0 white 1 dark 2 tan 3 blue 4 skin 5 silver
lab[lab == 2] = 1                                  # tan -> dark brown
remap = {0:0, 1:1, 3:2, 4:3, 5:4}
lab = np.vectorize(remap.get)(lab).astype(np.int32)
PAL   = ['#F4F2ED','#3B281D','#1C1C1C','#E8A87C','#A5AAAE']
NAMES = ['white','dark brown','black','apricot skin','silver']
area = meshutil.face_areas(v, f)
mesh3mf.write_colorgroup_3mf(JOB/'barista_150mm_u1.3mf', v, f, lab, PAL,
                             name='Barista, 5 filaments for a 4-toolhead U1, 150mm')
mesh3mf.write_obj_mtl(JOB/'barista_150mm_u1.obj', v, f, lab, PAL)
np.save(JOB/'labels_u1.npy', lab)
pct = {PAL[i]: round(100*area[lab==i].sum()/area.sum(), 2) for i in range(5)}
for i in range(5):
    m = lab == i
    z = v[f[m]][:,:,2]
    print('  %-13s %-8s %5.2f%%  z %6.1f..%-6.1f' % (NAMES[i], PAL[i],
          100*area[m].sum()/area.sum(), z.min(), z.max()), flush=True)
json.dump({'palette': PAL, 'names': NAMES, 'area_percent': pct,
           'merged': 'tan -> dark brown',
           'toolheads': {'1': 'white', '2': 'dark brown', '4': 'silver',
                         '3': 'black below the M600, apricot skin above it'},
           'm600_mm': 68.0}, open(JOB/'u1.json','w'), indent=2)
print('\nM600: load blue in slot 3, change to apricot skin at z = 68.0 mm')
