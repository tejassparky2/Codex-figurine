#!/bin/bash
# Re-colour an already repaired pixar model (print_pixar/bust_r.npz): colour, export, verify, render.
# Usage (from projects/): bash pixar_recolor.sh <job_dir> <name>
set -e
J=$1; N=$2; D=$J/print_pixar; mkdir -p $D/output; cd $D
python -E ../../pixar_filament_color.py | tail -5
rm -f labels_preface.npy
python -E ../../pixar_face_pass.py | tail -6
# drop palette slots the art does not use (green) so the file carries only real filaments
python -E - <<PY
import numpy as np, json, sys
sys.path.insert(0, '../../../scripts'); import mesh3mf, meshutil
d = np.load('bust_r.npz'); v, f = d['v'], d['f']; lab = np.load('labels.npy'); c = json.load(open('color.json'))
pal, names = c['palette'], c['names']; area = meshutil.face_areas(v, f)
pct = np.array([area[lab == i].sum() for i in range(len(pal))]) / area.sum() * 100
keep = [i for i in range(len(pal)) if pct[i] >= 0.05]
for i in range(len(pal)):
    if i not in keep and (lab == i).any():
        print('slot %s %.3f%% -> merged into neighbours' % (names[i], pct[i]))
        lab[lab == i] = keep[0]       # tiny strays only; reported above
remap = {k: j for j, k in enumerate(keep)}; lab = np.array([remap[x] for x in lab], np.int32)
pal = [pal[k] for k in keep]; names = [names[k] for k in keep]
np.save('labels_final.npy', lab); np.save('labels.npy', lab)
c = {'palette': pal, 'names': names, 'area_percent': {pal[i]: round(float(100*area[lab==i].sum()/area.sum()), 2) for i in range(len(pal))}}
json.dump(c, open('color.json', 'w'), indent=2); print(c['area_percent'])
mesh3mf.write_colorgroup_3mf('output/${N}_150mm.3mf', v, f, lab, pal, name='${N}')
mesh3mf.write_obj_mtl('output/${N}_150mm.obj', v, f, lab, pal, name='${N}')
np.savez_compressed('render_mesh.npz', v=v, f=f)
PY
python -E ../../../scripts/verify_3mf.py --expect-height 150 output/${N}_150mm.3mf
python -E ../../../scripts/render_3mf.py output/${N}_150mm.3mf -o output/${N}_150mm_views.png
cd ../..
B="/c/Program Files/Blender Foundation/Blender 5.3/blender.exe"; P=$(cygpath -m "$PWD")/$D
HERO_SAMPLES=192 "$B" -b -P barista/hero.py -- $P/render_mesh.npz $P/labels.npy $P/color.json $P/output/${N}_hero.png 2>&1 | grep -iE "^wrote|error" | head -2
HERO_SAMPLES=128 "$B" -b -P barista/sheet.py -- $P/render_mesh.npz $P/labels.npy $P/color.json $P/output/turnaround 2>&1 | grep -ciE "^wrote"
