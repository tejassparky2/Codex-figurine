#!/bin/bash
# bride-only busts: colour pipeline + art face pass + Blender hero/turnaround in filament colours
set -e
X=$1
bash run_print.sh $X > print_$X.log 2>&1
cd print_$X
python -E ../face_from_art.py ${ART:-../views_bride/front.png} --single
cp labels.npy labels_base.npy; cp labels_art.npy labels.npy
python -E - <<PY
import numpy as np, json, sys
sys.path.insert(0, '../../../scripts'); import mesh3mf
d = np.load('bust_r.npz'); lab = np.load('labels.npy'); pal = json.load(open('color.json'))['palette']
a = np.linalg.norm(np.cross(d['v'][d['f'][:,1]]-d['v'][d['f'][:,0]], d['v'][d['f'][:,2]]-d['v'][d['f'][:,0]]), axis=1)
c = json.load(open('color.json')); c['area_percent'] = {pal[i]: round(float(100*a[lab==i].sum()/a.sum()), 2) for i in range(len(pal))}; json.dump(c, open('color.json','w'), indent=2); print(c['area_percent'])
mesh3mf.write_colorgroup_3mf('output/bride_${X}_120mm.3mf', d['v'], d['f'], lab, pal, name='bride_${X}')
np.savez_compressed('render_mesh.npz', v=d['v'], f=d['f'])
PY
python -E ../../../scripts/verify_3mf.py --expect-height 120 output/bride_${X}_120mm.3mf | grep -E "passed|watertight|W x D"
cd ..
B="/c/Program Files/Blender Foundation/Blender 5.3/blender.exe"; D=$(cygpath -m "$PWD")/print_$X
HERO_SAMPLES=192 "$B" -b -P ../barista/hero.py -- $D/render_mesh.npz $D/labels.npy $D/color.json $D/output/bride_${X}_hero.png 2>&1 | grep -iE "^wrote|error" | head -2
HERO_SAMPLES=128 "$B" -b -P ../barista/sheet.py -- $D/render_mesh.npz $D/labels.npy $D/color.json $D/output/turnaround 2>&1 | grep -ciE "^wrote"
