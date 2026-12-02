#!/bin/bash
# Re-run Stage 4-5 on an already repaired bust_r.npz: colour, (full only) leg-gold fix, export, verify, slicer render.
set -e
X=$1; cd print_$X
python -E ../filament_color.py | tail -3
[ "$X" = full ] && python -E ../fix_leg_gold.py
python -E - <<PY
import numpy as np, json, sys
sys.path.insert(0, '../../../scripts'); import mesh3mf
d = np.load('bust_r.npz'); lab = np.load('labels.npy'); pal = json.load(open('color.json'))['palette']
a = np.linalg.norm(np.cross(d['v'][d['f'][:,1]]-d['v'][d['f'][:,0]], d['v'][d['f'][:,2]]-d['v'][d['f'][:,0]]), axis=1)
used = [i for i in range(len(pal)) if (lab == i).any()]
print('area %:', {pal[i]: round(100*a[lab==i].sum()/a.sum(), 2) for i in range(len(pal))})
mesh3mf.write_colorgroup_3mf('output/couple_standing_${X}_120mm.3mf', d['v'], d['f'], lab, pal, name='couple_standing_${X}')
mesh3mf.write_obj_mtl('output/couple_standing_${X}_120mm.obj', d['v'], d['f'], lab, pal, name='couple_standing_${X}')
PY
python -E ../../../scripts/verify_3mf.py --expect-height 120 output/couple_standing_${X}_120mm.3mf | grep -E "passed|FAIL|watertight|W x D"
python -E ../../../scripts/render_3mf.py output/couple_standing_${X}_120mm.3mf -o output/couple_standing_${X}_120mm_views.png > /dev/null
