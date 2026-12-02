#!/bin/bash
# Stage 3-5 for one trimmed-beard model: weld, 120 mm, repair, orient, Numakers colour, export, verify.
set -e
X=$1; D=print_$X; mkdir -p $D/output; cp ../couple_likeness/print_A/{prep_glb.py,repair.py,orient.py} $D/; cd $D
python -E prep_glb.py ../models/standing_${X}_h31.glb raw.npz | tail -1
python -E - <<'PY'
import numpy as np
d = dict(np.load('raw.npz')); v = d['v']; v = v*120.0/np.ptp(v[:,2])
v[:,0] -= v[:,0].mean(); v[:,1] -= v[:,1].mean(); v[:,2] -= v[:,2].min(); d['v'] = v
np.savez_compressed('bust_w.npz', **d); print('bbox mm', np.round(np.ptp(v, axis=0), 2))
PY
python -E repair.py | tail -1; python -E orient.py | tail -2
python -E - <<'PY'
import numpy as np, sys, manifold3d as mf
sys.path.insert(0, '../../../scripts'); import meshutil
d = np.load('bust_r.npz'); v, f = d['v'], d['f']
print(meshutil.topology_report(v, f))
m = mf.Manifold(mf.Mesh(vert_properties=v.astype(np.float32), tri_verts=f.astype(np.uint32)))
print('manifold', m.status(), 'volume %.0f mm3' % m.volume(), 'genus', m.genus())
PY
python -E ../filament_color.py
python -E - <<PY
import numpy as np, json, sys
sys.path.insert(0, '../../../scripts'); import mesh3mf
d = np.load('bust_r.npz'); lab = np.load('labels.npy'); pal = json.load(open('color.json'))['palette']
mesh3mf.write_colorgroup_3mf('output/couple_standing_${X}_120mm.3mf', d['v'], d['f'], lab, pal, name='couple_standing_${X}')
mesh3mf.write_obj_mtl('output/couple_standing_${X}_120mm.obj', d['v'], d['f'], lab, pal, name='couple_standing_${X}')
np.savez_compressed('render_mesh.npz', v=d['v'], f=d['f'])
print('exported')
PY
python -E ../../../scripts/verify_3mf.py --expect-height 120 output/couple_standing_${X}_120mm.3mf
python -E ../../../scripts/render_3mf.py output/couple_standing_${X}_120mm.3mf -o output/couple_standing_${X}_120mm_views.png
